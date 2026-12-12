"""The arithmetic checks of canon and continuity (D65): dates, ages, elapsed time, travel math and entity IDs.

Code, not a model, does the sums (the deterministic validator of *Canon and Continuity Verification*, Stages 1b
and 3). Canon Check runs them on the Story Bible; Timeline Check runs them on a chapter's scene briefs and
Continuity Check on its draft. A model reads the text into a canon record; this module checks the record:

    entities  [{id, name, born?, died?}]                                  dates as YYYY-MM-DD or YYYY-MM-DDTHH:MM
    events    [{id, date, scene_id?, quote?, participants?: [id], ages?: {id: years}, after?: [event id]}]
    elapsed   [{from, to, days, scene_id?, quote?}]                       the text says `days` passed between two events
    travel    [{who, from, to, distance_km, max_kmh, scene_id?, quote?}]  a journey between two events

Every finding carries the page's finding schema. Code cannot test an intentional exception (a flashback, an
unreliable narrator, a disguise, a mistaken belief, a deliberate retcon), so it never confirms an error: a finding
is Probable, with high confidence in the sum, and the checkers and the Author decide what it means. No finding is
repaired here (no silent repairs).
"""

from __future__ import annotations

from datetime import datetime

LABEL = "dates, ages, elapsed time, travel math and entity IDs"   # the code part, as component_inputs.yaml names it
FIELDS = ("finding_id", "domain", "canon_rule", "manuscript_evidence", "conflict_description",
          "intentional_exception_test", "classification", "severity", "confidence", "dependencies")


def _when(value):
    return datetime.fromisoformat(value) if value else None


def _years(born: datetime, on: datetime) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def check_canon(record: dict, source: str = "Story Bible") -> list:
    """Every arithmetic contradiction in a canon record, as findings in the page's schema, in a stable order."""
    findings = []

    def find(domain, rule, item, conflict, severity, deps):
        findings.append({
            "finding_id": f"MATH-{len(findings) + 1:03d}",
            "domain": domain,
            "canon_rule": {"rule_text": rule, "source_artifact": source, "governance_tier": "ESTABLISHED"},
            "manuscript_evidence": {"scene_id": item.get("scene_id", ""), "exact_quote": item.get("quote", "")},
            "conflict_description": conflict,
            "intentional_exception_test": "NONE_DETECTED",
            "classification": "Probable",
            "severity": severity,
            "confidence": "HIGH",
            "dependencies": sorted(set(deps)),
        })

    entities, events = record.get("entities", []), record.get("events", [])
    for kind, items in (("entity", entities), ("event", events)):
        seen = set()
        for x in items:
            if x["id"] in seen:
                find("document_consistency", f"each {kind} ID names one {kind}", x,
                     f"{kind} ID {x['id']} is used twice", "Major", [x["id"]])
            seen.add(x["id"])
    who, when = {}, {}
    for pool, items in ((who, entities), (when, events)):
        for x in items:
            pool.setdefault(x["id"], x)                  # a repeated ID is a finding; the first entry stands

    def known(item, ids, kind, pool):
        missing = [i for i in ids if i not in pool]
        for i in missing:
            find("document_consistency", f"every {kind} named is on record", item,
                 f"{item.get('id', 'an entry')} names {kind} {i}, which is not on record", "Major", [i])
        return not missing

    for ev in events:
        on = _when(ev["date"])
        people = ev.get("participants", [])
        known(ev, people + list(ev.get("ages", {})), "entity", who)
        known(ev, ev.get("after", []), "event", when)
        for p in (p for p in people if p in who):
            born, died = _when(who[p].get("born")), _when(who[p].get("died"))
            if born and on < born:
                find("chronology", f"{p} is born {who[p]['born']}", ev,
                     f"{p} takes part in {ev['id']} on {ev['date']}, before being born", "Critical", [p, ev["id"]])
            if died and on > died:
                find("character_canon", f"{p} dies {who[p]['died']}", ev,
                     f"{p} takes part in {ev['id']} on {ev['date']}, after dying", "Critical", [p, ev["id"]])
        for p, stated in ev.get("ages", {}).items():
            born = _when(who.get(p, {}).get("born"))
            if born and _years(born, on) != stated:
                find("character_canon", f"{p} is born {who[p]['born']}", ev,
                     f"{p} is given as {stated} at {ev['id']} ({ev['date']}); the dates make {_years(born, on)}",
                     "Major", [p, ev["id"]])
        for prior in (a for a in ev.get("after", []) if a in when):
            if _when(when[prior]["date"]) > on:
                find("chronology", f"{ev['id']} comes after {prior}", ev,
                     f"{ev['id']} ({ev['date']}) is dated before {prior} ({when[prior]['date']})", "Major",
                     [ev["id"], prior])

    for gap in record.get("elapsed", []):
        if known(gap, [gap["from"], gap["to"]], "event", when):
            days = (_when(when[gap["to"]]["date"]) - _when(when[gap["from"]]["date"])).days
            if days != gap["days"]:
                find("chronology", f"{gap['from']} and {gap['to']} are dated", gap,
                     f"the text says {gap['days']} days pass from {gap['from']} to {gap['to']}; the dates make {days}",
                     "Major", [gap["from"], gap["to"]])

    for leg in record.get("travel", []):
        if known(leg, [leg["who"]], "entity", who) and known(leg, [leg["from"], leg["to"]], "event", when):
            hours = (_when(when[leg["to"]]["date"]) - _when(when[leg["from"]]["date"])).total_seconds() / 3600
            need = leg["distance_km"] / hours if hours > 0 else None
            if need is None or need > leg["max_kmh"]:
                conflict = (f"{leg['who']} reaches {leg['to']} no later than leaving {leg['from']}, so the "
                            f"{leg['distance_km']} km take no time" if need is None else
                            f"{leg['who']} covers {leg['distance_km']} km from {leg['from']} to {leg['to']} in "
                            f"{hours:.0f} hours: {need:.0f} km/h, above the {leg['max_kmh']} km/h the canon allows")
                find("world_canon", f"{leg['who']} travels at most {leg['max_kmh']} km/h", leg, conflict, "Major",
                     [leg["who"], leg["from"], leg["to"]])
    return findings
