"""The app's own router (requirements D22, P8, P10; config/routing.yaml).

Every component has a line of experts (a Mixture of Experts, the Author's design, 2026-10-22): its Primary, its
Comparable and, where one is given, a Fallback (the component's own, else the Primary's in the roster). The router
tries them in that order. A model listed in the roster under more than one provider has more than one route: when a
provider is down the router tries the model's next route before it moves to the next expert.

Three lanes. Building Blocks, Sales & Marketing, the editing tools and the evaluation components use the general
lane: the experts above. Prose Writing components that write prose use the prose lane: the register's writers for
the book's subgenre (the models the catalogs tag for it; pen-name fits only once a correct source exists, read from
outside the app, D10), then then the component's own experts as the safety net (never for mature
text). Media components use the media lane: their experts, each making what the component makes (image, video,
speech, music, sound). Each lane lists its providers in routing.yaml; a model on a provider outside its lane is
never called for that lane.

Checks the router enforces:
- P8: an evaluation component never runs on the same model that wrote what it judges, whatever provider serves it.
- P10, D33: mature text is written only by the mature tier: an uncensored model served by an inference provider or an
  aggregator (Featherless AI, OpenRouter). A text component whose experts include none tries its own Mature Fallback
  (the Author's dark lane, 2026-12-05), keeping only the models that may write mature text, then hands the mature
  passage to the mature tier for the book's pen name and subgenre. Mature media only by an open model on Comfy Cloud, the one
  media provider whose terms allow lawful mature content (fal.ai and OpenRouter don't), or Chatterbox on Featherless.
  An evaluation component tries its own experts first; if they refuse mature text, its Mature Fallback (a database
  column) takes over.
- A model with no provider model ID cannot be called, and a fine-tune base (a GGUF kept to fine-tune later) is not
  served for inference, so neither is ever chosen.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .registry import Registry, RegistryError

ROUTING_PATH = Path(__file__).resolve().parent.parent / "config" / "routing.yaml"
CATEGORIES_PATH = Path(__file__).resolve().parent.parent / "config" / "prose_categories.yaml"


class RoutingError(ValueError):
    """No model may take this call under the routing rules."""


@dataclass(frozen=True)
class Routing:
    providers: dict
    general_providers: list
    prose_providers: list
    media_providers: list
    mature_writer_providers: list
    mature_media_providers: list


def load_routing(path=ROUTING_PATH) -> Routing:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    lanes = raw["lanes"]
    return Routing(raw["providers"], lanes["general"]["providers"], lanes["prose"]["providers"],
                   lanes["media"]["providers"], raw["mature"]["writer_providers"], raw["mature"]["media_providers"])


def route(model, routing: Routing) -> str:
    """Where the call goes: the route for the model's provider."""
    try:
        return routing.providers[model.provider]
    except KeyError:
        raise RoutingError(f"{model.name}: no route for provider {model.provider!r}") from None


def experts(c, reg: Registry) -> list:
    """[(slot, model)] for a component: Primary, Comparable, then its Fallback (the component's own, or the
    Primary's roster Fallback when that is empty), each model once. A cell that lists several models gives each
    of them, in the cell's order, under that cell's slot."""
    cand = c.candidates or {}
    try:
        line, seen = [], set()
        for s in ("primary", "comparable"):
            for m in reg.resolve_all(cand.get(s)):
                if m.ident not in seen:
                    seen.add(m.ident)
                    line.append((s, m))
        if line:
            if cand.get("fallback"):
                fbs = reg.resolve_all(cand["fallback"])                      # the component's own
            else:
                try:
                    fbs = [reg.resolve(line[0][1].fallback)]                 # else the Primary's, from the catalogs
                except RegistryError:
                    fbs = []                        # a pairing the registry cannot name (reported by the build)
                if fbs and fbs[0] and c.makes_media and fbs[0].modality != c.modality:
                    fbs = []                        # the Primary's pairing makes another kind of media
            for fb in fbs:
                if fb and fb.ident not in seen:
                    seen.add(fb.ident)
                    line.append(("fallback", fb))
    except RegistryError as e:
        raise RoutingError(f"{c.name}: {e}") from None
    return line


def with_routes(models, reg: Registry, order=()) -> list:
    """Each model followed by the same model on its other providers, so an outage is met by another route first.
    With order (a list of providers), a model's routes are tried in that order; providers not in it come last."""
    rank = {p: i for i, p in enumerate(order)}
    out, seen = [], set()
    for m in models:
        for r in sorted(reg.routes(m), key=lambda x: rank.get(x.provider, len(rank))) if order else reg.routes(m):
            if r.key not in seen:
                seen.add(r.key)
                out.append(r)
    return out


def lane_providers(c, routing: Routing, mature: bool = False) -> list:
    """The providers this component's calls may go to (routing.yaml)."""
    if c.makes_media:
        return routing.mature_media_providers if mature else routing.media_providers
    return routing.mature_writer_providers if mature else routing.general_providers


def mature_ok(model, routing: Routing) -> bool:
    """May write mature text: a route the catalog Abliterated & Uncensored Models lists (the mature tier draws from that
    database only, the Author 2026-12-05), on a mature-writer provider, and served (not a fine-tune base). The roster's
    Uncensored box alone, or a second route to a catalog model, is not enough."""
    return (model.mature_catalog and model.uncensored and model.provider in routing.mature_writer_providers
            and not model.fine_tune_base)


def load_prose_categories(path=CATEGORIES_PATH) -> dict:
    """The page's Genre-Category matrix (D75): category letter -> {name, models in the Author's order}."""
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))["categories"]


def category_writers(reg: Registry, routing: Routing, category: str | None, mature: bool = False,
                     categories: dict | None = None) -> list:
    """The specialists the Author routes the book's genre category to, in order, each followed by its other
    routes; only those a prose or general lane may call (never a fine-tune base). Mature: only the mature tier."""
    if not category:
        return []
    table = categories if categories is not None else load_prose_categories()
    if category not in table:
        raise RoutingError(f"genre category {category!r} is not one of {', '.join(sorted(table))}")
    allowed = set(routing.prose_providers) | set(routing.general_providers)
    named = [reg.resolve(n) for n in table[category]["models"]]
    out = [m for m in with_routes(named, reg) if not m.fine_tune_base and m.provider in allowed]
    return [m for m in out if mature_ok(m, routing)] if mature else out


def genre_writers(reg: Registry, genre: str | None, pen_name: str | None = None) -> list:
    """The models fitted to the book: the register's writers for this pen name and subgenre first, then every model
    tagged for the subgenre, each followed by its other routes. Fine-tune bases are left out."""
    if not genre:
        return []
    fitted = reg.fit_writers(pen_name, genre) if pen_name else []
    tagged = [m for m in reg.for_genre(genre) if m.ident not in {f.ident for f in fitted}]
    home = sorted(fitted + tagged, key=lambda m: bool(m.same_as))     # a model's own row before a second route to it
    return [m for m in with_routes(home, reg) if not m.fine_tune_base]


def mature_tier(reg: Registry, routing: Routing, genre: str | None, pen_name: str | None = None) -> list:
    """The mature tier for the book: its fitted models that may write mature text (P10, D33)."""
    return [m for m in genre_writers(reg, genre, pen_name) if mature_ok(m, routing)]


def dark_lane(experts_, c, reg: Registry, routing: Routing, genre: str | None = None,
              pen_name: str | None = None) -> list:
    """Every model that may take mature text for a non-prose component, in the order the router tries them (D52).
    Each model is used for what the Abliterated & Uncensored database says it fits, never as a blind stand-in:
    1. its experts and its own Mature Fallback (the Author's dark lane), where callable;
    2. for a named model that is not callable (Hugging Face only, say), its own Comparable and Fallback from the
       database, where callable: the 40B Deckard is met by the 21B Deckard on Featherless AI;
    3. the database's models fitted to the book's subgenre and pen name (its Genres, the register)."""
    named = with_routes(experts_, reg) + with_routes(reg.resolve_all(c.mature_fallback), reg)
    pairs = []
    for m in named:
        if mature_ok(m, routing) or not m.mature_catalog:
            continue
        for ref in (m.comparable, m.fallback):
            try:
                p = reg.resolve(ref)
            except RegistryError:
                p = None                    # a pairing the registry cannot name is left out, not guessed
            if p is not None:
                pairs += reg.routes(p)
    out, seen = [], set()
    for m in named + pairs + mature_tier(reg, routing, genre, pen_name):
        if m.key not in seen and mature_ok(m, routing):
            seen.add(m.key)
            out.append(m)
    return out


def writer_models(c, reg: Registry, routing: Routing, genre: str | None = None, mature: bool = False,
                  pen_name: str | None = None, category: str | None = None) -> list:
    """The models that may write for this component, in the order the router tries them. genre is the book's
    subgenre (its minor subgenre, or major where its path has none); pen_name selects the register's writers;
    category is the book's genre category (A to H), whose specialists a prose writer tries first (D75)."""
    if c.is_evaluation:
        raise RoutingError(f"{c.name} is an evaluation component; use choose_checker")
    line = [m for _, m in experts(c, reg)]
    if c.makes_media:
        wrong = [f"{m.name} makes {(m.modality or 'text').lower()}" for m in line if m.modality != c.modality]
        if wrong:
            raise RoutingError(f"{c.name} makes {c.modality.lower()}, but {'; '.join(wrong)}")
        allowed = lane_providers(c, routing, mature)
        models = [m for m in with_routes(line, reg, routing.media_providers)    # Comfy Cloud first (Author, 2026-11-25)
                  if m.provider in allowed and (m.open_weights or not mature)]
        if not models:          # mature: only open models on a provider whose terms allow lawful mature media
            raise RoutingError(f"{c.name}: no {'open ' if mature else ''}model on {', '.join(allowed)} among its "
                               f"experts{' for mature media' if mature else ''}")
        return models
    if c.writes_prose:
        if mature:
            first = category_writers(reg, routing, category, mature=True)
            tuned = first + [m for m in mature_tier(reg, routing, genre, pen_name)
                             if m.key not in {f.key for f in first}]
            if not tuned:
                raise RoutingError(f"{c.name}: no mature-tier model is fitted to {genre or 'this genre'} "
                                   f"(uncensored, on {', '.join(routing.mature_writer_providers)})")
            return tuned
        first = category_writers(reg, routing, category)
        tuned = first + [m for m in genre_writers(reg, genre, pen_name)
                         if m.provider in routing.prose_providers and m.key not in {f.key for f in first}]
        stand_ins = [m for m in with_routes(line, reg) if m.provider in routing.general_providers]
        return tuned + [m for m in stand_ins if m.key not in {t.key for t in tuned}]   # the safety net stays
    models = with_routes(line, reg)
    if mature:     # the whole Abliterated & Uncensored database stands behind every dark lane (D52)
        models = dark_lane(models, c, reg, routing, genre, pen_name)
        if not models:
            raise RoutingError(f"{c.name}: mature text needs a mature-tier model: none of its experts is one, and "
                               f"none is fitted to {genre or 'the book (give its subgenre)'}")
        return models
    models = [m for m in models if m.provider in routing.general_providers]
    if not models:
        raise RoutingError(f"{c.name}: none of its experts is on a general-lane provider "
                           f"({', '.join(routing.general_providers)})")
    return models


def unusable(m, down=(), down_providers=()) -> str:
    """Why this model cannot be called right now; '' when it can."""
    if not m.model_id:
        return f"{m.name} has no provider model ID yet"
    if m.fine_tune_base:
        return f"{m.name} is a fine-tune base, not served for inference"
    if m.provider in down_providers:
        return f"{m.name} is on {m.provider}, which is down"
    return f"{m.name} is down" if m.key in down else ""


def choose_writer(c, reg: Registry, routing: Routing, genre: str | None = None, mature: bool = False, down=(),
                  down_providers=(), pen_name: str | None = None, category: str | None = None):
    reasons = []
    for m in writer_models(c, reg, routing, genre, mature, pen_name, category):
        why = unusable(m, down, down_providers)
        if not why:
            return m
        reasons.append(why)
    raise RoutingError(f"{c.name}: no model that may write this can be called: " + "; ".join(reasons))


def checker_models(judge, reg: Registry, routing: Routing) -> list:
    """An evaluation component's experts, with their routes, on the general lane."""
    if not judge.is_evaluation:
        raise RoutingError(f"{judge.name} judges nothing; it is not an evaluation component")
    # a checker's model on both general providers is called on Concentrate AI first (the Author, 2026-11-25)
    return [m for m in with_routes([m for _, m in experts(judge, reg)], reg, routing.general_providers)
            if m.provider in routing.general_providers]


def choose_checker(judge, writer, reg: Registry, routing: Routing, mature: bool = False, refused=(), down=(),
                   down_providers=()):
    """The model an evaluation component runs on to judge work made by `writer`: its experts in order, then, for
    mature work they all refused, its Mature Fallback, then the writer's own Comparable and Fallback models (the
    catalogs, 2026-11-25) that may take mature text. A model is skipped if it is the writer's own model on any
    provider (P8), has refused, cannot be called, or is down."""
    tried = checker_models(judge, reg, routing)
    said_no = {reg.by_key[k].ident for k in refused if k in reg.by_key}       # a refusal is the model's, not a route's

    def why_not(m):
        if m.ident == writer.ident:
            return f"{m.name} wrote the text"
        return f"{m.name} is refusing" if m.ident in said_no else unusable(m, down, down_providers)

    if mature and all(why_not(m) for m in tried):
        extra = list(reg.resolve_all(judge.mature_fallback))
        for ref in (writer.comparable, writer.fallback):              # the writer's own pairing, never itself
            try:
                m = reg.resolve(ref)
            except RegistryError:
                m = None                    # a pairing the registry cannot name is left out, not guessed
            if m is not None:
                extra += [r for r in reg.routes(m) if mature_ok(r, routing)]
        if not extra:
            raise RoutingError(f"{judge.name}: its Mature Fallback is still open, and {writer.name} has no Comparable "
                               f"or Fallback that may judge mature text, so mature work can't be judged yet")
        tried = tried + extra
    reasons = []
    for m in tried:
        why = why_not(m)
        if not why:
            return m
        reasons.append(why)
    raise RoutingError(f"{judge.name} has no model to judge {writer.name}: " + "; ".join(reasons))


def same_model_report(w, reg: Registry) -> list:
    """Each checker whose Primary is the very model that is the Primary of a component it judges: the pairing that
    happens on every normal run. The router steps past it to the next expert at each call; this list shows where a
    checker would rarely run on its own Primary. Prose writers are shown with their stand-in experts; genre
    fine-tunes are checked at each call."""
    out = []
    for judge in w.ordered():
        if not judge.is_evaluation:
            continue
        line = experts(judge, reg)
        if not line:
            continue
        jm = line[0][1]
        for step in judge.judges:
            writer = w.by_step[step]
            wl = experts(writer, reg) if writer.task_type != "code" else []
            if wl and wl[0][1].ident == jm.ident:
                out.append(f"{judge.name} and {writer.name} both have {jm.name} as Primary")
    return out
