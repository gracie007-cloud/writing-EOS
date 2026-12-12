"""The live run of the first slice (fixes plan D1, stage 5; requirements FR-PP-2, FR-GEN-2).

    python -m eos_app.live run --project ../projects/<book> --library ../library --braindump braindump.md \\
        [--brainstorm brainstorm.md] [--manuscript-type Novel] --cap 2.00
    python -m eos_app.live approve --project ../projects/<book> --gate 2 [--set genre_path="A > B > C > D"]
    python -m eos_app.live alternative --project ../projects/<book> --step 5 --file my-pitch.md
    python -m eos_app.live serve --project ../projects/<book>

The same walk as the dry run, Story Pitch and the six components it needs in Flow Order, but each call is sent.
It runs until the next Author gate and stops there; `approve` (or the page) takes the gate's decisions, and the next
`run` carries on. Every result is a card with Proceed and My alternative: an alternative replaces that step's
output and everything after it runs again.

Safeguards, enforced in code:
- **A spending cap is required** (decision 6). Before every call the worst case (the prompt plus the step's full
  answer budget) is priced; a call that could take the run past the cap is not sent. A model with no price is never
  sent to, except on Featherless AI's flat subscription, because its cost could not be held to the cap.
- **Keys stay in .env.** The key is read only at the moment of sending, from the environment or the app's .env, and
  goes into the HTTP header and nowhere else: requests, run records, outputs and the page show `${NAME}`.
- **Answer keys and key-shaped text never reach a prompt** (prompts.guard_path, prompts.build_prompt).
- **A failed call moves down the component's line of experts** (its other routes first, D52's order otherwise), and
  every attempt has a run record: model, route, tokens, cost, time, status.

Files, inside the project folder (outside the app, never committed, D10): `live/state.json` (outputs, approvals,
decisions, spend), `live/outputs/<step>-<agent>.md`, `runs/<date>/runs.jsonl` and `live.html`.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .clients import build_request, load_endpoints
from .dryrun import FLAT_RATE, POOLS, DECISION_NAMES, load_prices, parse_path, plain, slice_for
from .library import load_map, load_pool
from .prompts import DECISIONS, PromptError, build_prompt, check_agent, guard_path, load_agents, show_prompt
from .registry import load_models
from .router import RoutingError, load_routing, route, unusable, writer_models
from .workflow import audit_chain, decision_queue, impact_of, load_components, run_plan, waiting_on

FLAG = "possible_exception"   # the answer key with which a check asks for the check that runs when flagged (D65)

APP = Path(__file__).resolve().parent.parent
ENV_FILES = (APP / ".env", APP.parent / ".env")
TIMEOUT_S = 300
CAP_MARGIN = 1.25      # the prompt size is an estimate; the cap check assumes it runs a quarter over


class LiveError(Exception):
    """The run cannot start or carry on as asked."""


class SendError(Exception):
    """One call failed: the provider refused it, timed out or sent something unreadable."""


# --- keys ---------------------------------------------------------------------------------------------------------

def _dotenv(paths=ENV_FILES) -> dict:
    found = {}
    for p in paths:
        if Path(p).is_file():
            for line in Path(p).read_text(encoding="utf-8").splitlines():
                m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", line)
                if m and m.group(1) not in found:
                    found[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return found


def resolve_key(name: str, env=None) -> str | None:
    """The key named by a header placeholder, from the environment first, then .env. Never stored or logged."""
    env = os.environ if env is None else env
    return env.get(name) or _dotenv().get(name)


# --- sending ------------------------------------------------------------------------------------------------------

def http_transport(url: str, headers: dict, body: dict, timeout: float = TIMEOUT_S) -> dict:
    """POST one request; the parsed JSON reply. Honours HTTPS_PROXY like any urllib call."""
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        raise SendError(f"HTTP {e.code}: {detail}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise SendError(f"no answer: {e}") from None
    except json.JSONDecodeError as e:
        raise SendError(f"the reply is not JSON: {e}") from None


def _with_key(headers: dict, env=None) -> dict:
    out = {}
    for k, v in headers.items():
        m = re.search(r"\$\{([A-Z0-9_]+)\}", v)
        if m:
            key = resolve_key(m.group(1), env)
            if not key:
                raise SendError(f"{m.group(1)} is not set in the environment or .env")
            v = v.replace(m.group(0), key)
        out[k] = v
    return out


def read_reply(reply: dict) -> tuple:
    """(text, tokens in, tokens out) from a chat completions or Responses API reply."""
    if "choices" in reply:
        try:
            text = reply["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise SendError("the reply has no message") from None
        u = reply.get("usage") or {}
        return text or "", u.get("prompt_tokens"), u.get("completion_tokens")
    if "output" in reply or "output_text" in reply:
        text = reply.get("output_text") or "".join(
            c.get("text", "") for o in reply.get("output") or [] if o.get("type") == "message"
            for c in o.get("content") or [])
        u = reply.get("usage") or {}
        return text, u.get("input_tokens"), u.get("output_tokens")
    if "error" in reply:
        raise SendError(f"the provider answered with an error: {str(reply['error'])[:300]}")
    raise SendError("the reply is in no format the app reads")


def parse_output(text: str, keys) -> tuple:
    """(object or None, notes): the JSON answer the prompt asked for, with any keys it left out."""
    t = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", t, re.S)
    if fence:
        t = fence.group(1)
    try:
        obj = json.loads(t)
    except json.JSONDecodeError:
        return None, ["the answer is not the JSON object the prompt asked for; it is kept as text"]
    if not isinstance(obj, dict):
        return None, ["the answer is JSON but not an object; it is kept as text"]
    missing = [k for k in keys if k not in obj]
    return obj, ([f"keys left out: {', '.join(missing)}"] if missing else [])


# --- state --------------------------------------------------------------------------------------------------------

def _state_path(project: Path) -> Path:
    return Path(project) / "live" / "state.json"


def load_state(project) -> dict:
    p = _state_path(project)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"author": {}, "author_paths": [], "library": None, "cap_usd": None, "spent_usd": 0.0, "outputs": {},
            "parsed": {}, "results": {}, "approved": [], "decisions": {}, "alternatives": [], "last": "5"}


def save_state(project, state: dict) -> None:
    p = _state_path(project)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


# --- the walk -----------------------------------------------------------------------------------------------------

def _worst_cost(model, prices, tokens_in, tokens_out):
    if model.provider in FLAT_RATE:
        return 0.0
    p = prices.get(model.key)
    if not p:
        return None
    return (tokens_in * p["input"] + tokens_out * p["output"]) / 1_000_000


def _cost(model, prices, tokens_in, tokens_out):
    c = _worst_cost(model, prices, tokens_in or 0, tokens_out or 0)
    return None if c is None else round(c, 6)


def _send_one(c, agent, built, m, routing, endpoints, prices, state, transport, env, now, records):
    """Send one call to one model. Returns (text, record) or raises SendError; the record is kept either way."""
    r = route(m, routing)
    req = build_request(endpoints.get(r), r, m.model_id, built.text, agent.temperature, agent.max_tokens,
                        step=c.step)
    rec = {"time": now().isoformat(), "mode": "live", "step": c.step, "component": c.name, "agent": agent.id,
           "model": m.name, "model_key": m.key, "provider": m.provider, "route": r, "jev": c.jev,
           "template": agent.prompt, "template_version": built.template_version, "template_sha": built.template_sha,
           "prompt_tokens_estimated": built.tokens, "max_output_tokens": agent.max_tokens}
    records.append(rec)
    if req["problem"]:
        rec.update(status="not sent", error=req["problem"])
        raise SendError(req["problem"])
    worst = _worst_cost(m, prices, built.tokens * CAP_MARGIN, agent.max_tokens)
    if worst is None:
        rec.update(status="not sent", error="no price in config/prices.yaml, so the cap could not hold")
        raise SendError(rec["error"])
    if state["spent_usd"] + worst > state["cap_usd"]:
        rec.update(status="not sent", error=f"the cap: ${state['spent_usd']:.4f} spent, this call could cost "
                                            f"${worst:.4f}, cap ${state['cap_usd']:.2f}")
        raise CapReached(rec["error"])
    t0 = time.monotonic()
    try:
        reply = transport(req["url"], _with_key(req["headers"], env), req["body"])
        text, tin, tout = read_reply(reply)
    except SendError as e:
        rec.update(status="failed", error=str(e), seconds=round(time.monotonic() - t0, 2))
        raise
    cost = _cost(m, prices, tin if tin is not None else built.tokens, tout if tout is not None else agent.max_tokens)
    state["spent_usd"] = round(state["spent_usd"] + (cost or 0.0), 6)
    rec.update(status="ok", seconds=round(time.monotonic() - t0, 2), tokens_in=tin, tokens_out=tout, cost_usd=cost)
    return text, rec


class CapReached(SendError):
    """The next call could take the run past the Author's cap."""


def _line(c, reg, routing):
    try:
        line = writer_models(c, reg, routing)
    except RoutingError as e:
        raise LiveError(f"{c.name} ({c.step}): {e}") from None
    usable = [m for m in line if not unusable(m)]
    if not usable:
        raise LiveError(f"{c.name} ({c.step}) has no model it can call")
    return usable


def run(project, *, transport=http_transport, env=None, now=None, prices=None) -> dict:
    """Carry the run on from where it stopped, until the next gate, the cap, a failure or the end."""
    now = now or (lambda: datetime.now(timezone.utc))
    project = Path(project)
    state = load_state(project)
    if not state.get("cap_usd") or state["cap_usd"] <= 0:
        raise LiveError("a live run needs a spending cap (decision 6): give --cap in US dollars")
    if not state["author"].get("braindump"):
        raise LiveError("a live run needs the braindump: give --braindump")
    library_root = state["library"]
    for p in [library_root, *state["author_paths"]]:
        guard_path(p)
    w, reg, routing, lmap = load_components(), load_models(), load_routing(), load_map()
    agents, endpoints = load_agents(), load_endpoints()
    prices = load_prices() if prices is None else prices
    pools = {p: load_pool(p, library_root, lmap) for p in POOLS}
    order = slice_for(w, state.get("last", "5"))
    problems = [p for c in order for p in (check_agent(agents[c.step], w, lmap) if c.step in agents
                                            else [f"{c.name} ({c.step}) has no agent definition"])]
    if problems:
        raise PromptError("; ".join(problems))

    records, status, waiting = [], {"state": "finished"}, None
    decisions = {k: (parse_path(v) if k == "genre_path" and isinstance(v, str) else v)
                 for k, v in state["decisions"].items()}
    approved = set(state["approved"])
    try:
        for n, c in enumerate(order, 1):
            if c.step in state["outputs"]:
                continue
            if c.runs == "when_flagged" and not (state["parsed"].get(c.needs[0]) or {}).get(FLAG):
                state["outputs"][c.step] = ""                   # passed over: nothing asked for it
                state["parsed"][c.step] = {}
                state["results"][c.step] = {"n": n, "component": c.name, "passed_over": True,
                                            "notes": [f"{w.by_step[c.needs[0]].name} flagged nothing for it"],
                                            "gate_after": c.gate_after, "alternative": False}
                continue
            held = waiting_on(w, c, set(state["outputs"]), approved)
            if held:
                g = held[0][0]
                waiting = {"step": g.step, "component": g.name, "gate": g.gate_after,
                           "decides": [k for k, s in DECISIONS.items() if s == g.step]}
                status = {"state": "waiting", "gate": waiting}
                break
            agent = agents[c.step]
            built = build_prompt(agent, author=state["author"], outputs=state["outputs"], decisions=decisions,
                                 pools=pools, lmap=lmap, author_paths=state["author_paths"])
            line = _line(c, reg, routing)
            text, writer, wm, tried = None, None, None, []
            for m in line:
                try:
                    wm = m
                    text, writer = _send_one(c, agent, built, m, routing, endpoints, prices, state, transport, env,
                                             now, records)
                    break
                except CapReached:
                    raise
                except SendError as e:
                    tried.append(f"{m.name} on {m.provider}: {e}")
            if text is None:
                status = {"state": "failed", "step": c.step, "component": c.name, "tried": tried}
                break
            second = None
            if run_plan(c)["cross_check"]:
                for m in line:
                    if m.ident == wm.ident:
                        continue
                    try:
                        stext, srec = _send_one(c, agent, built, m, routing, endpoints, prices, state, transport,
                                                env, now, records)
                        srec["call"] = "cross-check"
                        second = {"model": m.name, "provider": m.provider, "text": stext}
                        break
                    except CapReached:
                        raise
                    except SendError as e:
                        tried.append(f"cross-check {m.name} on {m.provider}: {e}")
            writer["call"] = "writer"
            obj, notes = parse_output(text, agent.output)
            if run_plan(c)["cross_check"] and second is None:
                notes.append("no second expert answered, so nothing cross-checks this result")
            state["outputs"][c.step] = text
            state["parsed"][c.step] = obj
            state["results"][c.step] = {"n": n, "component": c.name, "agent": agent.id, "model": writer["model"],
                                        "provider": writer["provider"], "cost_usd": writer.get("cost_usd"),
                                        "notes": notes + [f"tried first: {t}" for t in tried],
                                        "second": second, "show_prompt": show_prompt(built),
                                        "gate_after": c.gate_after, "alternative": False}
            out = project / "live" / "outputs" / f"{c.step}-{agent.id}.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(f"# {c.name} · {writer['model']} on {writer['provider']}\n\n{text}\n"
                           + (f"\n## Cross-check · {second['model']}\n\n{second['text']}\n" if second else ""),
                           encoding="utf-8")
            save_state(project, state)
    except CapReached as e:
        status = {"state": "cap", "reason": str(e)}
    finally:
        _write_records(project, now(), records)
        save_state(project, state)
        (project / "live.html").write_text(render_html(project, state, order, status), encoding="utf-8")
    return {**status, "spent_usd": state["spent_usd"], "cap_usd": state["cap_usd"], "calls": len(records),
            "done": [s for s in (c.step for c in order) if s in state["outputs"]]}


def _write_records(project: Path, now, records) -> None:
    if not records:
        return
    runs = project / "runs" / now.strftime("%Y-%m-%d")
    runs.mkdir(parents=True, exist_ok=True)
    with open(runs / "runs.jsonl", "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# --- the Author's answers -----------------------------------------------------------------------------------------

def start(project, *, library_root, author: dict, author_paths=(), cap_usd=None, last="5") -> dict:
    """Set up or update a project's live run: the Author's material, the library and the cap."""
    for p in [library_root, *author_paths]:
        guard_path(p)
    state = load_state(project)
    state["library"] = str(library_root)
    state["author"].update({k: v for k, v in author.items() if v})
    state["author_paths"] = sorted(set(state["author_paths"]) | {str(p) for p in author_paths})
    if cap_usd is not None:
        if cap_usd <= 0:
            raise LiveError("the cap must be above zero")
        state["cap_usd"] = float(cap_usd)
    state["last"] = last
    save_state(project, state)
    return state


def approve(project, gate: str, values: dict | None = None) -> dict:
    """Approve a gate with its decisions. A decision left out is taken from the step's own answer where it names it
    (the manuscript type Story Setup proposed, the pen name Pen Name and Style proposed, the adapted premise)."""
    state = load_state(project)
    w = load_components()
    if gate not in w.by_step or not w.by_step[gate].gate_after:
        raise LiveError(f"{gate} has no Author gate after it")
    if gate not in state["outputs"]:
        raise LiveError(f"{w.by_step[gate].name} has not run yet, so its gate cannot be approved")
    values = dict(values or {})
    parsed = state["parsed"].get(gate) or {}
    for k in (k for k, s in DECISIONS.items() if s == gate):
        if values.get(k):
            continue
        if parsed.get(k):
            values[k] = parsed[k]
        elif k == "adapted_premise":
            values[k] = state["outputs"][gate]
        else:
            raise LiveError(f"the gate after {w.by_step[gate].name} needs your {DECISION_NAMES.get(k, k)}: "
                            f"give --set {k}=...")
    if "genre_path" in values and isinstance(values["genre_path"], str):
        parse_path(values["genre_path"])                  # refuses a malformed path now, not at the next step
    state["decisions"].update(values)
    if gate not in state["approved"]:
        state["approved"].append(gate)
    save_state(project, state)
    return state


def alternative(project, step: str, text: str) -> list:
    """The Author's own answer for a step: it replaces the step's output, and every later step runs again.
    Returns the steps cleared. Gates after the step are withdrawn, since what they approved has changed."""
    if not text.strip():
        raise LiveError("an alternative cannot be empty")
    state = load_state(project)
    w = load_components()
    order = slice_for(w, state.get("last", "5"))
    steps = [c.step for c in order]
    if step not in steps:
        raise LiveError(f"{step} is not in this run")
    if step not in state["outputs"]:
        raise LiveError(f"{w.by_step[step].name} has not run yet")
    later = steps[steps.index(step) + 1:]
    cleared = [s for s in later if s in state["outputs"]]
    for s in cleared:
        for k in ("outputs", "parsed", "results"):
            state[k].pop(s, None)
    agent = load_agents()[step]
    state["outputs"][step] = text
    state["parsed"][step], notes = parse_output(text, agent.output)
    r = state["results"].setdefault(step, {"component": w.by_step[step].name, "agent": agent.id})
    r.update(alternative=True, model="the Author", provider="", second=None, notes=notes)
    reopened = {step, *later}
    state["approved"] = [g for g in state["approved"] if g not in reopened]
    state["alternatives"].append({"step": step, "time": datetime.now(timezone.utc).isoformat()})
    save_state(project, state)
    return cleared


def canon_change(project, text: str, reason: str, step: str = "19") -> dict:
    """A Canon Change Event (D65): the Author has approved a change to canon, given as the step's new text (by
    default the Story Bible). The checks that audit the step run again, and their gates are withdrawn. Every
    other output that reads the step, directly or not, is kept but marked stale for the Author to review: the
    impact analysis. Nothing is repaired silently. Returns the event recorded."""
    if not text.strip():
        raise LiveError("a canon change needs the changed canon")
    if not reason.strip():
        raise LiveError("a canon change needs its reason")
    state = load_state(project)
    w = load_components()
    if step not in w.by_step:
        raise LiveError(f"{step} is not a component")
    if step not in state["outputs"]:
        raise LiveError(f"{w.by_step[step].name} has not run yet, so there is no canon to change")
    reaudit = [c.step for c in audit_chain(w, step)]
    impact = [c.step for c in impact_of(w, step) if c.step in state["outputs"]]
    for s in reaudit:
        for k in ("outputs", "parsed", "results"):
            state[k].pop(s, None)
    stale = [s for s in impact if s not in reaudit]
    state["stale"] = sorted(set(state.get("stale", [])) | set(stale))
    state["outputs"][step] = text
    agents = load_agents()
    if step in agents:
        state["parsed"][step], _ = parse_output(text, agents[step].output)
    r = state["results"].setdefault(step, {"component": w.by_step[step].name})
    r.update(canon_change=True, model="the Author", provider="")
    state["approved"] = [g for g in state["approved"] if g not in {step, *reaudit}]
    event = {"step": step, "reason": reason, "time": datetime.now(timezone.utc).isoformat(), "reaudit": reaudit,
             "stale": stale}
    state.setdefault("canon_changes", []).append(event)
    save_state(project, state)
    return event


def author_queue(project) -> list:
    """The Author Decision Queue for a project (D68): the gates and tools that hold the work, then every output a
    Canon Change Event marked for review. Each item is labelled UNRESOLVED_QUESTION until the Author answers."""
    state = load_state(project)
    w = load_components()
    items = decision_queue(w, set(state["outputs"]), set(state["approved"]))
    items += [{"kind": "review", "step": s, "decision": f"review {w.by_step[s].name} after a canon change",
               "label": "UNRESOLVED_QUESTION", "blocking": []} for s in state.get("stale", [])]
    return items


# --- the page -----------------------------------------------------------------------------------------------------

def render_html(project, state, order, status) -> str:
    """One plain page: a card per result with Proceed and My alternative, and the stop at the gate."""
    e = html.escape
    cards, total = [], len(order)
    for c in order:
        r = state["results"].get(c.step)
        if not r:
            continue
        second = r.get("second")
        notes = "".join(f"<li>{e(n)}</li>" for n in r.get("notes") or [])
        by = "your alternative" if r.get("alternative") else f"{e(r['model'])} on {e(r['provider'])}"
        cost = f" · ${r['cost_usd']:.4f}" if r.get("cost_usd") is not None else ""
        cards.append(
            f'<section class="card"><p class="eyebrow">{c.flow_order} · component {e(c.step)}</p>'
            f'<h2>{e(c.name)}</h2><p class="by">{by}{cost}</p>'
            f'<pre>{e(state["outputs"][c.step])}</pre>'
            + (f'<details><summary>Cross-check · {e(second["model"])}</summary><pre>{e(second["text"])}</pre>'
               '</details>' if second else "")
            + (f'<ul class="notes">{notes}</ul>' if notes else "")
            + (f'<details><summary>Show prompt</summary><pre>{e(r["show_prompt"])}</pre></details>'
               if r.get("show_prompt") else "")
            + f'<form method="post" action="/alternative"><input type="hidden" name="step" value="{e(c.step)}">'
            f'<textarea name="text" rows="4" placeholder="My alternative"></textarea>'
            f'<p class="actions"><button name="do" value="alternative">My alternative</button></p></form>'
            '</section>')
    if status.get("state") == "waiting":
        g = status["gate"]
        fields = "".join(
            f'<label>{e(DECISION_NAMES.get(k, k))}<input name="{e(k)}" '
            f'value="{e(plain((state["parsed"].get(g["step"]) or {}).get(k) or ""))}"></label>' for k in g["decides"])
        cards.append(f'<section class="gate"><h2>Stop · {e(g["gate"])}</h2><p>The run waits here for you, after '
                     f'{e(g["component"])}.</p><form method="post" action="/approve">'
                     f'<input type="hidden" name="gate" value="{e(g["step"])}">{fields}'
                     f'<p class="actions"><button name="do" value="proceed">Proceed</button></p></form></section>')
    head = {"waiting": "waiting for you", "finished": "finished", "cap": "stopped at your spending cap",
            "failed": "stopped: no model answered"}.get(status.get("state"), status.get("state", ""))
    extra = ""
    if status.get("state") == "cap":
        extra = f"<p>{e(status['reason'])}</p>"
    if status.get("state") == "failed":
        extra = "<ul>" + "".join(f"<li>{e(t)}</li>" for t in status["tried"]) + "</ul>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Writing EOS · live run</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:880px;margin:2rem auto;padding:0 1rem;color:#1F2937}}
.card,.gate,.top{{border:1px solid #E3E8F0;border-radius:14px;padding:1rem 1.25rem;margin:1rem 0}}
.gate{{background:#FFF8E1;border-color:#F2C94C}}.eyebrow{{margin:0;font-size:12px;font-weight:700;letter-spacing:.12em;
text-transform:uppercase;color:#2E75B6}}h2{{margin:.2rem 0 .4rem;font-size:18px}}.notes{{color:#9A3412}}.by{{color:#475569}}
pre{{white-space:pre-wrap;background:#F8FAFC;padding:.75rem;border-radius:8px;font-size:12.5px}}
label{{display:block;margin:.5rem 0}}input,textarea{{width:100%;box-sizing:border-box;padding:.5rem;border:1px solid #CBD5E1;
border-radius:8px;font:inherit}}button{{min-height:40px;padding:0 16px;border-radius:9px;border:1px solid #CBD5E1;
background:#fff;font-weight:600}}</style></head><body><section class="top"><h1>Live run · {e(head)}</h1>
<p>{len(state["outputs"])} of {total} steps · ${state["spent_usd"]:.4f} spent of a ${state["cap_usd"] or 0:.2f} cap</p>
{extra}</section>{"".join(cards)}</body></html>
"""


def serve(project, host="127.0.0.1", port=8765, transport=http_transport):   # pragma: no cover - interactive
    """The page, served on this computer only. Proceed approves the gate and carries the run on; My alternative
    replaces a step's answer and carries the run on from there."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.parse import parse_qs

    project = Path(project)

    class Page(BaseHTTPRequestHandler):
        def _show(self, body, code=200):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            page = project / "live.html"
            self._show(page.read_text(encoding="utf-8") if page.exists() else "<p>No run yet.</p>")

        def do_POST(self):
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0)))
                                                 .decode("utf-8")).items()}
            try:
                if self.path == "/approve":
                    gate = form.pop("gate")
                    form.pop("do", None)
                    approve(project, gate, {k: v for k, v in form.items() if v})
                elif self.path == "/alternative":
                    alternative(project, form["step"], form.get("text", ""))
                run(project, transport=transport)
            except (LiveError, PromptError) as err:
                self._show(f"<p>{html.escape(str(err))}</p><p><a href='/'>Back</a></p>", 400)
                return
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    print(f"open http://{host}:{port}/  (this computer only; Ctrl+C stops it)")
    HTTPServer((host, port), Page).serve_forever()


def _sets(items) -> dict:
    out = {}
    for s in items or []:
        if "=" not in s:
            raise SystemExit(f"--set takes name=value, not {s!r}")
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def main(argv) -> int:
    a = argparse.ArgumentParser(prog="python -m eos_app.live", description=__doc__.split("\n\n")[0])
    sub = a.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="carry the run on until the next gate")
    r.add_argument("--project", required=True)
    r.add_argument("--library", help="the shared library folder (needed the first time)")
    r.add_argument("--braindump", help="the story braindump (needed the first time)")
    r.add_argument("--brainstorm")
    r.add_argument("--manuscript-type")
    r.add_argument("--cap", type=float, help="the spending cap for this run, in US dollars (needed the first time)")
    p = sub.add_parser("approve", help="approve a gate with its decisions")
    p.add_argument("--project", required=True)
    p.add_argument("--gate", required=True, help="the step the gate follows, such as 2")
    p.add_argument("--set", action="append", help="a decision, name=value (manuscript_type, genre_path, pen_name, "
                                                  "adapted_premise)")
    sub.add_parser("queue", help="what is waiting on you").add_argument("--project", required=True)
    k = sub.add_parser("canon-change", help="an approved change to canon: re-audit it and mark what it reaches")
    k.add_argument("--project", required=True)
    k.add_argument("--file", required=True, help="the changed canon (by default the Story Bible)")
    k.add_argument("--reason", required=True)
    k.add_argument("--step", default="19")
    t = sub.add_parser("alternative", help="your own answer for a step")
    t.add_argument("--project", required=True)
    t.add_argument("--step", required=True)
    t.add_argument("--file", required=True)
    s = sub.add_parser("serve", help="the page, with Proceed and My alternative")
    s.add_argument("--project", required=True)
    s.add_argument("--port", type=int, default=8765)
    x = a.parse_args(argv)
    try:
        if x.cmd == "run":
            paths = [q for q in (x.braindump, x.brainstorm) if q]
            for q in paths:
                guard_path(q)
            author = {"braindump": Path(x.braindump).read_text(encoding="utf-8") if x.braindump else None,
                      "brainstorm": Path(x.brainstorm).read_text(encoding="utf-8") if x.brainstorm else None,
                      "manuscript_type": x.manuscript_type}
            st = load_state(x.project)
            start(x.project, library_root=x.library or st["library"], author=author, author_paths=paths,
                  cap_usd=x.cap)
            out = run(x.project)
            print(f"live run · {out['state']} · {len(out['done'])} steps done · {out['calls']} calls this time · "
                  f"${out['spent_usd']:.4f} of ${out['cap_usd']:.2f}")
            if out["state"] == "waiting":
                g = out["gate"]
                print(f"waiting at: {g['gate']} (after {g['component']}); approve with "
                      f"python -m eos_app.live approve --project {x.project} --gate {g['step']}"
                      + "".join(f" --set {k}=..." for k in g["decides"]))
            print(f"see {Path(x.project) / 'live.html'}")
        elif x.cmd == "approve":
            approve(x.project, x.gate, _sets(x.set))
            print("approved; carry on with: python -m eos_app.live run --project", x.project)
        elif x.cmd == "alternative":
            guard_path(x.file)
            cleared = alternative(x.project, x.step, Path(x.file).read_text(encoding="utf-8"))
            print("taken; these run again:", ", ".join(cleared) or "nothing")
        elif x.cmd == "queue":
            for it in author_queue(x.project) or [{"decision": "nothing is waiting on you", "blocking": []}]:
                print("-", it["decision"], ("| holds: " + ", ".join(it["blocking"])) if it["blocking"] else "")
        elif x.cmd == "canon-change":
            guard_path(x.file)
            ev = canon_change(x.project, Path(x.file).read_text(encoding="utf-8"), x.reason, x.step)
            print("re-audit:", ", ".join(ev["reaudit"]) or "nothing", "| review:", ", ".join(ev["stale"]) or "nothing")
        else:
            serve(x.project, port=x.port)
    except (LiveError, PromptError) as err:
        print("stopped:", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
