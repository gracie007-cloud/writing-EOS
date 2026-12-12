"""Order of work (requirements v0.10, FR-FLOW-1 to FR-FLOW-6, D17, D18).

The app follows the Notion database *Narrative Components*: `config/components.yaml` is its copy. Each component
has a plain name the writer sees, its database name and Step (shown in Engine view), a place in the Flow Order,
how it runs, the inputs it needs, and how many models work on it (Swarm Tier) and what Jev may do (Jev role).

Code decides what runs next, refuses an order that would run a component before an input it needs, and stops at
every Author gate until it is approved (FR-FLOW-3). Chapters keep their own progress: planning may run ahead, and
drafting a chapter waits for the lock of the one before it (FR-GEN-5). The Author's final calls stay the Author's:
Jev settles only the routing agents may settle (blueprint tables).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .blueprint import who_decides

COMPONENTS_PATH = Path(__file__).resolve().parent.parent / "config" / "components.yaml"
PHASES = "ABCDEFGHIJKLMN"
RUNS = ("sequence", "per_chapter", "on_failure", "on_demand", "cross_cutting", "when_flagged")
QUEUED = ("sequence", "per_chapter")          # what the engine queues by itself
# when_flagged: an optional check in the book's sequence that runs only when the component it reads flags the
# need for it (D65); otherwise it is passed over, and its gate, if it has one, is still the Author's.
SWARM = {"full": 2, "light": 1, "none": 0}    # models working on one run of the component
JEV = ("settles", "advises", "none")
SLOTS = ("primary", "comparable", "fallback")   # a component's line of experts (a Mixture of Experts, D27)
MODALITIES = ("Image", "Video", "Speech", "Music", "Sound")   # what a media component makes


class OrderError(ValueError):
    """The component registry or its order is not usable."""


@dataclass
class Component:
    step: str
    name: str
    database_name: str
    flow_order: int | None
    phase: str
    runs: str
    task_type: str
    swarm: str
    jev: str
    needs: list
    gate_after: str | None = None
    code: list | None = None
    candidates: dict | None = None
    category: str = "Building Blocks"     # the database's Category: Building Blocks, Prose Writing, Sales & Marketing
    judges: list | None = None            # an evaluation component: the components whose output it judges (P8)
    mature_fallback: str | None = None    # the models for mature text its experts refuse or may not write (a cell
                                          # may list several); None on an evaluation component: left open
    modality: str | None = None           # a media component: what it makes (Image, Video, Speech, Music, Sound)
    gate_when_run: bool = False           # its gate applies only when the component was run (an optional tool)

    @property
    def is_evaluation(self) -> bool:
        return bool(self.judges)

    @property
    def writes_prose(self) -> bool:
        """A Prose Writing component that writes prose (not a checker or an editing tool): it uses the genre
        fine-tunes."""
        return self.category == "Prose Writing" and not self.judges and self.task_type in ("prose", "prose_verdict")

    @property
    def makes_media(self) -> bool:
        """A component that generates images, video, speech, music or sound."""
        return self.task_type == "media"


@dataclass
class Workflow:
    version: str
    components: list
    by_step: dict
    by_name: dict
    jev_model: str = ""

    def ordered(self):
        return sorted((c for c in self.components if c.flow_order is not None), key=lambda c: c.flow_order)


def validate(raw: dict) -> Workflow:
    comps, steps, names = [], set(), set()
    for d in raw["components"]:
        c = Component(**d)
        if c.step in steps:
            raise OrderError(f"duplicate step {c.step}")
        if c.name in names:
            raise OrderError(f"duplicate name {c.name!r}: every component needs its own name")
        if c.phase not in PHASES and c.phase != "All":
            raise OrderError(f"{c.name}: unknown phase {c.phase!r}")
        if c.runs not in RUNS:
            raise OrderError(f"{c.name}: unknown runs value {c.runs!r}")
        if c.swarm not in SWARM:
            raise OrderError(f"{c.name}: unknown swarm tier {c.swarm!r}")
        if c.jev not in JEV:
            raise OrderError(f"{c.name}: unknown Jev role {c.jev!r}")
        steps.add(c.step)
        names.add(c.name)
        comps.append(c)
    for c in comps:
        for n in c.needs:
            if n not in steps:
                raise OrderError(f"{c.name} needs step {n}, which is not in the registry")
        if c.mature_fallback and c.modality:
            raise OrderError(f"{c.name}: a media component has no Mature Fallback (mature media is P10, D33)")
        for n in c.judges or []:
            if n not in steps or n == c.step:
                raise OrderError(f"{c.name} judges step {n}, which is not another component in the registry")
        if set(c.candidates or {}) - set(SLOTS):
            raise OrderError(f"{c.name}: its experts are primary, comparable and fallback, not "
                             f"{', '.join(sorted(set(c.candidates) - set(SLOTS)))}")
        if c.makes_media != bool(c.modality) or (c.modality and c.modality not in MODALITIES):
            raise OrderError(f"{c.name}: a media component names what it makes ({', '.join(MODALITIES)}), "
                             f"and no other component does")
        if c.gate_when_run and not c.gate_after:
            raise OrderError(f"{c.name}: gate_when_run is set, but it has no gate")
        if c.runs == "when_flagged" and (len(c.needs) != 1 or c.gate_when_run):
            raise OrderError(f"{c.name}: a check that runs when flagged reads the one component that flags it, "
                             f"and its gate holds whether it ran or not")
    orders = sorted(c.flow_order for c in comps if c.flow_order is not None)
    if orders != list(range(1, len(orders) + 1)):
        raise OrderError("Flow Order must run 1, 2, 3 … with no gaps or repeats")
    return Workflow(raw.get("version", ""), comps, {c.step: c for c in comps}, {c.name: c for c in comps},
                    raw.get("jev_model", ""))


def load_components(path=COMPONENTS_PATH) -> Workflow:
    return validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


def check_order(w: Workflow) -> list:
    """Every place a component runs before an input it needs, in plain words. Empty means the order works."""
    problems = []
    for c in w.ordered():
        for n in c.needs:
            need = w.by_step[n]
            if need.flow_order is not None and need.flow_order > c.flow_order:
                problems.append(f"{c.name} runs before {need.name}, which it needs.")
    return problems


def display_name(c: Component, view="writer") -> str:
    """Writer view shows the plain name; Engine view shows the database row (NFR-12)."""
    return c.name if view == "writer" else f"{c.step} · {c.database_name}"


def chapter_loop(w: Workflow) -> list:
    """The components that run inside every chapter, including the ones that run only on a failed check."""
    return [c for c in w.ordered() if c.phase == "K" and c.runs in ("per_chapter", "on_failure")]


def is_chapter_gate(w: Workflow, c: Component) -> bool:
    """A gate that falls inside the chapter loop is approved chapter by chapter (the chapter lock)."""
    loop = chapter_loop(w)
    return bool(c.gate_after) and loop[0].flow_order <= c.flow_order <= loop[-1].flow_order


def waiting_on(w: Workflow, c: Component, done: set, approved=(), chapter: int | None = None) -> list:
    """The gates that hold this component back, as (gate component, chapter or None), in Flow Order.

    Every Author gate before it in the Flow Order must be approved. `approved` holds a step for a gate approved
    once for the book, and (step, chapter) for a chapter's own gate; a chapter gate's bare step means every chapter
    is locked. A gate marked gate_when_run holds nothing back unless its component was run. Inside a chapter,
    drafting and everything after it also wait for the previous chapter's lock; planning may run ahead."""
    held = []
    for g in w.ordered():
        if not g.gate_after or g.flow_order >= c.flow_order or (g.gate_when_run and g.step not in done):
            continue
        if g.step in approved:
            continue
        if chapter is not None and is_chapter_gate(w, g):
            if (g.step, chapter) not in approved:
                held.append((g, chapter))
        else:
            held.append((g, None))
    if chapter is not None and chapter > 1 and c.runs in ("per_chapter", "on_failure"):
        drafting = next((x for x in chapter_loop(w) if x.writes_prose), None)
        if drafting and c.flow_order >= drafting.flow_order:
            held += [(g, chapter - 1) for g in w.ordered()
                     if is_chapter_gate(w, g) and g.step not in approved and (g.step, chapter - 1) not in approved]
    return held


def next_to_run(w: Workflow, done: set, approved=(), chapter: int | None = None, flagged=()) -> list:
    """What the engine may start now, in Flow Order: components whose inputs are done and whose earlier gates are
    approved. Tools and loops are not queued; a check that runs when flagged is queued only when its step is in
    `flagged` (see passed_over for the rest).

    Without `chapter`: the work done once for the book. `done` holds a step for finished work; a per-chapter step
    in it means that step is finished for every chapter. With `chapter`: that chapter's own work, where `done` also
    holds (step, chapter) for work finished in that chapter."""
    kind = "sequence" if chapter is None else "per_chapter"

    def finished(step):
        return step in done or (chapter is not None and (step, chapter) in done)

    def queued(c):
        return c.runs == kind or (chapter is None and c.runs == "when_flagged" and c.step in flagged)

    return [c for c in w.ordered()
            if queued(c) and not finished(c.step) and all(finished(n) for n in c.needs)
            and not waiting_on(w, c, done, approved, chapter)]


def passed_over(w: Workflow, done: set, approved=(), flagged=()) -> list:
    """The checks that run when flagged whose turn has come without a flag: the component they read is done and
    did not ask for them. The engine counts them as done (passed over), so the queue moves on to their gate."""
    return [c for c in w.ordered()
            if c.runs == "when_flagged" and c.step not in done and c.step not in flagged
            and all(n in done for n in c.needs) and not waiting_on(w, c, done, approved)]


def impact_of(w: Workflow, step: str) -> list:
    """Every component that reads the step's output, directly or through others, in Flow Order: what a change to
    that output reaches (the impact analysis of a Canon Change Event, D65)."""
    reach, grew = {step}, True
    while grew:
        more = {c.step for c in w.components if c.step not in reach and reach & set(c.needs)}
        reach |= more
        grew = bool(more)
    reach.discard(step)
    return [c for c in w.ordered() if c.step in reach] + [c for c in w.components
                                                           if c.step in reach and c.flow_order is None]


def audit_chain(w: Workflow, step: str) -> list:
    """The checks that judge the step, and the checks that judge those, in Flow Order: what a change to the step
    sends back for a fresh audit (a Canon Change Event re-runs Canon Check, its Second Opinion and Subtext Check)."""
    chain, grew = {step}, True
    while grew:
        more = {c.step for c in w.components if c.step not in chain and c.judges and chain & set(c.judges)
                and c.flow_order is not None and c.flow_order > (w.by_step[step].flow_order or 0)
                and c.phase == w.by_step[step].phase}
        chain |= more
        grew = bool(more)
    chain.discard(step)
    return [c for c in w.ordered() if c.step in chain]


def needs_author_run(w: Workflow, done: set, approved=(), chapter: int | None = None) -> list:
    """(component, on-demand input) for each component the queue cannot start until the Author runs a tool.

    An on-demand component is never queued, so a component that needs one would stop the queue without a word.
    This names the stop, so the Author is told which tool to run. Only components whose other inputs are done and whose earlier gates are approved are listed."""
    kind = "sequence" if chapter is None else "per_chapter"

    def finished(step):
        return step in done or (chapter is not None and (step, chapter) in done)

    held = []
    for c in w.ordered():
        if c.runs != kind or finished(c.step) or waiting_on(w, c, done, approved, chapter):
            continue
        missing = [n for n in c.needs if not finished(n)]
        if missing and all(w.by_step[n].runs == "on_demand" for n in missing):
            held += [(c, w.by_step[n]) for n in missing]
    return held


def decision_queue(w: Workflow, done: set, approved=()) -> list:
    """The Author Decision Queue (the Narrative Director page, D68): every call that is the Author's and holds the
    book's work now, in Flow Order. A gate whose step is done and not approved, with the components it holds back
    (their inputs are done; only the gate stops them); and an on-demand tool the queue cannot start without. Each is
    an UNRESOLVED_QUESTION until the Author answers: the engine recommends nothing and settles nothing here."""
    items = []
    for g in w.ordered():
        if not g.gate_after or is_chapter_gate(w, g) or g.step not in done or g.step in approved:
            continue
        held = [c.step for c in w.ordered() if c.runs == "sequence" and c.step not in done
                and all(n in done for n in c.needs)
                and any(x.step == g.step for x, _ in waiting_on(w, c, done, approved))]
        items.append({"kind": "gate", "step": g.step, "decision": g.gate_after, "label": "UNRESOLVED_QUESTION",
                      "blocking": held})
    tools = {}
    for c, tool in needs_author_run(w, done, approved):
        tools.setdefault(tool.step, []).append(c.step)
    items += [{"kind": "tool", "step": t, "decision": f"run {w.by_step[t].name}", "label": "UNRESOLVED_QUESTION",
               "blocking": b} for t, b in tools.items()]
    return items


def gates(w: Workflow) -> list:
    """(component, gate) for every Author gate, in Flow Order."""
    return [(c, c.gate_after) for c in w.ordered() if c.gate_after]


def run_plan(c: Component) -> dict:
    """How many models work on one run, whether a second model cross-checks, and Jev's role.

    Swarm full: the Primary plus a second, different expert from the component's own line; code compares the two.
    Swarm light: one model (the next expert only on failure). Swarm none: code only."""
    return {"models": SWARM[c.swarm], "cross_check": c.swarm == "full", "jev": c.jev}


def jev_role(c: Component, decision_kind: str, tables) -> str | None:
    """What Jev may do with one decision at this component.

    'settles' only where the component lets Jev settle and the decision is one agents may settle;
    otherwise Jev's pick is a recommendation, preselected in the pitch. Never for the Author's final calls."""
    if c.jev == "none":
        return None
    if c.jev == "settles" and who_decides(decision_kind, tables) == "agent_may_settle":
        return "settles"
    return "recommends"
