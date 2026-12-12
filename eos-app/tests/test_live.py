"""The live run of the first slice (fixes plan D1, stage 5), against a fake provider: nothing leaves this machine.
It needs a cap, stops at every gate until the Author approves it, moves down the line of experts when a call fails,
holds to the cap, keeps keys out of every file, and takes the Author's alternative."""
import json
import socket

import pytest

from eos_app import live
from eos_app.library import import_folder, load_map, source_path

from test_dryrun import AUTHOR, FAKE_KEY
from test_library import VAULT

ENV = {"CONCENTRATE_API_KEY": FAKE_KEY, "OPENROUTER_API_KEY": FAKE_KEY, "FEATHERLESS_API_KEY": FAKE_KEY}
ANSWER = {"manuscript_type": "Novel", "pen_name": "Sample Pen", "adapted_premise": "A keeper's log goes missing.",
          "genre_path": {"primary_genre": "Literary Fiction", "secondary_genre": "Contemporary Literary Fiction",
                         "major_subgenre": "Mystery", "minor_subgenre": "Harbour Mystery"}}


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    M = load_map()
    root = tmp_path_factory.mktemp("lib") / "library"
    for pool, cfg in M.pools.items():
        import_folder(source_path(VAULT, cfg), pool, root, M)
    return root


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("the test opened a network connection")
    monkeypatch.setattr(socket.socket, "connect", refuse)


class Provider:
    """A fake provider: answers every call with the JSON the prompt asks for, and records what it was sent."""

    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, url, headers, body):
        self.calls.append({"url": url, "headers": headers, "body": body})
        if body["model"] in self.fail:
            raise live.SendError("HTTP 503: overloaded")
        return {"choices": [{"message": {"content": "```json\n" + json.dumps(ANSWER) + "\n```"}}],
                "usage": {"prompt_tokens": 900, "completion_tokens": 300}}


def _start(project, lib, cap=5.0):
    return live.start(project, library_root=lib, author=AUTHOR, cap_usd=cap)


def _go(project, provider):
    return live.run(project, transport=provider, env=ENV)


def test_a_live_run_needs_a_cap(tmp_path, lib):
    live.start(tmp_path, library_root=lib, author=AUTHOR)
    with pytest.raises(live.LiveError, match="spending cap"):
        _go(tmp_path, Provider())
    with pytest.raises(live.LiveError, match="above zero"):
        _start(tmp_path, lib, cap=0)


def test_it_stops_at_each_gate_until_the_author_approves(tmp_path, lib):
    _start(tmp_path, lib)
    fake = Provider()
    out = _go(tmp_path, fake)
    assert out["state"] == "waiting" and out["done"] == ["1", "2"]
    assert out["gate"]["gate"] == "Author confirms manuscript type"
    assert set(out["gate"]["decides"]) == {"manuscript_type", "genre_path"}
    assert _go(tmp_path, fake)["done"] == ["1", "2"]               # nothing more runs without approval
    live.approve(tmp_path, "2")                                     # both decisions come from Story Setup's answer
    stops = []
    for _ in range(6):
        out = _go(tmp_path, fake)
        if out["state"] != "waiting":
            break
        stops.append(out["gate"]["gate"])
        live.approve(tmp_path, out["gate"]["step"])
    assert stops == ["Author approves the genre", "Author picks the pen name", "Author approves the adapted premise"]
    assert out["state"] == "finished" and out["done"] == ["1", "2", "4.1", "3", "NEW-13", "3.5", "5"]
    state = live.load_state(tmp_path)
    assert state["decisions"]["pen_name"] == "Sample Pen" and state["decisions"]["genre_path"] == ANSWER["genre_path"]
    assert 0 < state["spent_usd"] <= 5.0
    page = (tmp_path / "live.html").read_text(encoding="utf-8")
    assert "Live run · finished" in page and page.count('action="/alternative"') == 7


def test_every_call_has_a_record_and_the_full_tier_is_cross_checked(tmp_path, lib):
    _start(tmp_path, lib)
    fake = Provider()
    _go(tmp_path, fake)
    records = [json.loads(x) for f in (tmp_path / "runs").glob("*/runs.jsonl") for x in f.read_text().splitlines()]
    assert len(records) == len(fake.calls) and {r["status"] for r in records} == {"ok"}
    intake = [r for r in records if r["step"] == "1"]
    assert [(r["call"], r["model"]) for r in intake] == [("writer", "Claude Fable 5.2"), ("cross-check", "Qwen4-Max")]
    assert all(r["tokens_in"] == 900 and r["tokens_out"] == 300 and r["cost_usd"] > 0 and r["route"] for r in records)
    assert live.load_state(tmp_path)["results"]["1"]["second"]["model"] == "Qwen4-Max"


def test_a_failed_call_moves_down_the_line_of_experts(tmp_path, lib):
    _start(tmp_path, lib)
    first = Provider()
    _go(tmp_path, first)
    writer_id = first.calls[0]["body"]["model"]
    tmp = tmp_path / "second"
    _start(tmp, lib)
    out = _go(tmp, Provider(fail={writer_id}))
    assert out["done"] == ["1", "2"]
    r = live.load_state(tmp)["results"]["1"]
    assert r["model"] != "Claude Fable 5.2" and any("HTTP 503" in n for n in r["notes"])
    records = [json.loads(x) for f in (tmp / "runs").glob("*/runs.jsonl") for x in f.read_text().splitlines()]
    assert records[0]["status"] == "failed" and records[0]["model"] == "Claude Fable 5.2"


def test_nothing_is_sent_past_the_cap(tmp_path, lib):
    _start(tmp_path, lib, cap=0.0001)
    fake = Provider()
    out = _go(tmp_path, fake)
    assert out["state"] == "cap" and fake.calls == [] and out["spent_usd"] == 0
    assert "Live run · stopped at your spending cap" in (tmp_path / "live.html").read_text(encoding="utf-8")


def test_a_model_with_no_price_is_never_sent_to(tmp_path, lib):
    _start(tmp_path, lib)
    fake = Provider()
    out = live.run(tmp_path, transport=fake, env=ENV, prices={})
    assert out["state"] == "failed" and fake.calls == []
    assert all("no price" in t for t in out["tried"])


def test_the_key_goes_in_the_header_and_nowhere_else(tmp_path, lib):
    _start(tmp_path, lib)
    fake = Provider()
    _go(tmp_path, fake)
    assert fake.calls[0]["headers"]["Authorization"] == f"Bearer {FAKE_KEY}"
    for f in tmp_path.rglob("*"):
        if f.is_file():
            assert FAKE_KEY not in f.read_text(encoding="utf-8")


def test_a_missing_key_fails_the_call_without_sending(tmp_path, lib, monkeypatch):
    monkeypatch.setattr(live, "_dotenv", lambda paths=live.ENV_FILES: {})
    _start(tmp_path, lib)
    fake = Provider()
    out = live.run(tmp_path, transport=fake, env={})
    assert out["state"] == "failed" and fake.calls == []
    assert any("CONCENTRATE_API_KEY is not set" in t for t in out["tried"])


def test_my_alternative_replaces_a_step_and_reruns_what_follows(tmp_path, lib):
    _start(tmp_path, lib)
    fake = Provider()
    _go(tmp_path, fake)
    live.approve(tmp_path, "2")
    _go(tmp_path, fake)                                             # runs 4.1, waits at the genre gate
    cleared = live.alternative(tmp_path, "1", json.dumps({"logline": "My own intake."}))
    assert cleared == ["2", "4.1"]
    state = live.load_state(tmp_path)
    assert state["results"]["1"]["alternative"] and state["approved"] == []
    out = _go(tmp_path, fake)
    assert out["state"] == "waiting" and out["done"] == ["1", "2"]
    assert "My own intake." in fake.calls[-1]["body"]["messages"][0]["content"]


def test_a_gate_needs_its_step_and_its_decisions(tmp_path, lib):
    _start(tmp_path, lib)
    with pytest.raises(live.LiveError, match="has not run yet"):
        live.approve(tmp_path, "2")
    with pytest.raises(live.LiveError, match="no Author gate"):
        live.approve(tmp_path, "1")


def test_replies_from_both_apis_are_read():
    assert live.read_reply({"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 3,
                                                                                    "completion_tokens": 1}}) \
        == ("hi", 3, 1)
    resp = {"output": [{"type": "web_search_call"}, {"type": "message", "content": [{"type": "output_text",
                                                                                      "text": "found"}]}],
            "usage": {"input_tokens": 5, "output_tokens": 2}}
    assert live.read_reply(resp) == ("found", 5, 2)
    with pytest.raises(live.SendError, match="error"):
        live.read_reply({"error": {"message": "refused"}})
    assert live.parse_output("not json", ["a"])[0] is None
    assert live.parse_output('{"a": 1}', ["a", "b"]) == ({"a": 1}, ["keys left out: b"])


def test_a_canon_change_reopens_the_audit_and_marks_what_it_reaches(tmp_path):
    # D65: an approved change to canon re-runs Canon Check, its Second Opinion and the Subtext Check, withdraws the
    # Story Bible lock, and keeps every later output that reads the Bible, marked for the Author's review
    state = live.load_state(tmp_path)
    for s in ("18", "19", "19.3", "19.4", "NEW-33", "20"):
        state["outputs"][s], state["parsed"][s], state["results"][s] = f"out {s}", {}, {"component": s}
    state["approved"] = ["2", "NEW-33"]
    live.save_state(tmp_path, state)
    with pytest.raises(live.LiveError, match="reason"):
        live.canon_change(tmp_path, "new bible", " ")
    ev = live.canon_change(tmp_path, "new bible", "the Author moved the wedding to spring")
    assert ev["reaudit"] == ["19.3", "19.4", "NEW-33"] and ev["stale"] == ["20"]
    state = live.load_state(tmp_path)
    assert state["outputs"]["19"] == "new bible" and state["outputs"]["20"] == "out 20"
    assert not {"19.3", "19.4", "NEW-33"} & set(state["outputs"]) and state["outputs"]["18"] == "out 18"
    assert state["approved"] == ["2"] and state["stale"] == ["20"]
    assert state["canon_changes"][0]["reason"] == "the Author moved the wedding to spring"


def test_a_canon_change_needs_the_canon_to_exist(tmp_path):
    with pytest.raises(live.LiveError, match="has not run yet"):
        live.canon_change(tmp_path, "new bible", "a reason")


def test_the_queue_lists_waiting_gates_and_what_a_canon_change_left_to_review(tmp_path):
    state = live.load_state(tmp_path)
    for s in ("18", "19", "19.3", "19.4", "NEW-33", "20"):
        state["outputs"][s], state["parsed"][s], state["results"][s] = f"out {s}", {}, {"component": s}
    live.save_state(tmp_path, state)
    live.canon_change(tmp_path, "new bible", "a reason")
    q = live.author_queue(tmp_path)
    assert {"kind": "review", "step": "20", "decision": "review Outline after a canon change",
            "label": "UNRESOLVED_QUESTION", "blocking": []} in q
    assert all(i["label"] == "UNRESOLVED_QUESTION" for i in q)
