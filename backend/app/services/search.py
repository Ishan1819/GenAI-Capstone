"""Module 2: natural-language community search with structured filters.

"beginner cybersecurity events in Pune" -> {entity_type: event, domain: Cybersecurity, level: Beginner, chapter: Pune}
plus a semantic query, executed as a filtered vector search over ChromaDB. Date filters (report FR4) come from phrases
such as "upcoming", "this month", "next week", "in March" or "past events", or from the date fields in the interface.
"""
import calendar
import re
from datetime import date, timedelta

from app.core import llm
from app.database import community, vectorstore

TYPE_ALIASES = {
    "event": ["event", "events", "workshop", "workshops", "session", "sessions", "hackathon", "hackathons", "webinar",
              "webinars", "lab", "labs", "sprint", "competition", "ctf", "meetup"],
    "member": ["member", "members", "people", "person", "student", "students", "peer", "peers", "mentor", "mentors",
               "someone", "who"],
    "page": ["page", "pages", "curriculum", "information", "info", "about"],
}
UPCOMING_WORDS = ["upcoming", "next", "future", "coming", "soon", "scheduled"]
PAST_WORDS = ["past", "previous", "completed", "finished", "earlier", "already happened"]
FIELDS = ("entity_type", "domain", "chapter", "level")
DATE_FIELDS = ("date_from", "date_to")
MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name and name.lower() != "may"})


def _month_range(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def parse_dates(q: str, today: date | None = None) -> tuple[str | None, str | None]:
    """Date range named in the text, as ISO strings (either end may be open); (None, None) if there is none."""
    today = today or date.today()
    span = None
    if _has(q, "today"):
        span = (today, today)
    elif _has(q, "this week"):
        start = today - timedelta(days=today.weekday())
        span = (start, start + timedelta(days=6))
    elif _has(q, "next week"):
        start = today - timedelta(days=today.weekday()) + timedelta(days=7)
        span = (start, start + timedelta(days=6))
    elif _has(q, "last week") or _has(q, "past week"):
        start = today - timedelta(days=today.weekday()) - timedelta(days=7)
        span = (start, start + timedelta(days=6))
    elif _has(q, "this month"):
        span = _month_range(today.year, today.month)
    elif _has(q, "next month"):
        y, m = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        span = _month_range(y, m)
    elif _has(q, "last month") or _has(q, "past month"):
        y, m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
        span = _month_range(y, m)
    else:
        names = "|".join(sorted(MONTHS, key=len, reverse=True))
        # "in March", "during oct", "March 2027"; a bare "may" is ignored because it is usually a verb
        m = re.search(rf"\b(?:in|during|on|for)\s+({names})\b(?:\s+(\d{{4}}))?", q) or \
            re.search(rf"\b({names})\s+(\d{{4}})\b", q)
        if m:
            month = MONTHS[m.group(1)]
            year = int(m.group(2)) if m.group(2) else today.year
            if not m.group(2) and any(_has(q, w) for w in UPCOMING_WORDS) and month < today.month:
                year += 1  # "upcoming events in February" asked in October means next February
            span = _month_range(year, month)
        elif any(_has(q, w) for w in PAST_WORDS):
            span = (None, today - timedelta(days=1))
    if not span:
        return None, None
    return tuple(d.isoformat() if d else None for d in span)


def _has(q: str, phrase: str) -> bool:
    return re.search(rf"\b{re.escape(phrase)}\b", q) is not None


def parse_rules(query: str) -> dict:
    """Keyword parser: always available, no LLM call."""
    q = query.lower()
    vocab = community.vocabulary()
    pick = lambda options: next((k for k, aliases in options.items() if any(_has(q, a) for a in aliases)), None)
    return {
        "entity_type": pick(TYPE_ALIASES),
        "domain": pick({d: info["aliases"] for d, info in community.DOMAINS.items()}),
        "chapter": pick({c: [c.lower()] for c in vocab["chapters"]}),
        "level": pick(community.LEVEL_ALIASES),
        "upcoming": any(_has(q, w) for w in UPCOMING_WORDS),
        **dict(zip(DATE_FIELDS, parse_dates(q))),
        "semantic_query": query,
    }


def parse_llm(query: str) -> dict:
    v = community.vocabulary()
    system = (
        "Convert a search request for the ISDIC community platform into filters.\n"
        f"entity_type: one of {v['entity_types']} or null; domain: one of {v['domains']} or null; "
        f"chapter: one of {v['chapters']} or null; level: one of {v['levels']} or null; "
        "upcoming: true only if the user wants future events.\n"
        f"date_from / date_to: ISO dates (YYYY-MM-DD) bounding the event date, or null. Today is {date.today()}.\n"
        "semantic_query: the remaining topic words (skills, interests, subject), or \"\".\n"
        "Only set a filter when the request clearly asks for it. Reply with JSON only:\n"
        '{"entity_type": null, "domain": null, "chapter": null, "level": null, "upcoming": false, '
        '"date_from": null, "date_to": null, "semantic_query": ""}'
    )
    return llm.chat_json([{"role": "system", "content": system}, {"role": "user", "content": query}], max_tokens=800)


def understand(query: str) -> dict:
    """LLM parse validated against the vocabulary; keyword parse fills gaps or replaces it on failure."""
    rules = parse_rules(query)
    if any(rules[f] for f in FIELDS + DATE_FIELDS):  # keywords already gave filters: skip the slow LLM call
        return {**rules, "parser": "rules"}
    try:
        out = parse_llm(query)
    except Exception:
        return {**rules, "parser": "rules"}
    v = community.vocabulary()
    allowed = {"entity_type": v["entity_types"], "domain": v["domains"], "chapter": v["chapters"], "level": v["levels"]}
    parsed = {f: out.get(f) if out.get(f) in allowed[f] else rules[f] for f in FIELDS}
    parsed["upcoming"] = bool(out.get("upcoming")) or rules["upcoming"]
    for f in DATE_FIELDS:  # keep only real ISO dates from the LLM
        parsed[f] = _iso(out.get(f)) or rules[f]
    parsed["semantic_query"] = str(out.get("semantic_query") or "").strip()
    parsed["parser"] = "llm"
    return parsed


def _iso(value) -> str | None:
    try:
        return date.fromisoformat(str(value)).isoformat() if value else None
    except ValueError:
        return None


def _date_int(iso: str) -> int:
    return int(iso.replace("-", ""))


def build_where(f: dict) -> dict | None:
    conds = []
    if f.get("entity_type") == "page":
        conds.append({"source": {"$in": ["web", "faq"]}})
    elif f.get("entity_type"):
        conds.append({"source": f["entity_type"]})
    else:
        conds.append({"source": {"$in": ["member", "event", "web", "faq"]}})
    for field in ("domain", "chapter", "level"):
        if f.get(field):
            conds.append({field: f[field]})
    if f.get("upcoming"):
        conds.append({"date_int": {"$gte": int(date.today().strftime("%Y%m%d"))}})
    if f.get("date_from"):
        conds.append({"date_int": {"$gte": _date_int(f["date_from"])}})
    if f.get("date_to"):
        conds.append({"date_int": {"$lte": _date_int(f["date_to"])}})
    return conds[0] if len(conds) == 1 else {"$and": conds}


def _why(meta: dict, f: dict, semantic: str) -> list[str]:
    reasons = [f"{field.capitalize()}: {meta[field]}" for field in ("domain", "chapter", "level") if f.get(field)]
    if f.get("upcoming") and meta.get("date"):
        reasons.append(f"Upcoming on {meta['date']}")
    elif (f.get("date_from") or f.get("date_to")) and meta.get("date"):
        reasons.append(f"Date: {meta['date']}")
    words = {w for w in re.findall(r"[a-z0-9+#.]+", semantic.lower()) if len(w) > 1}
    skills = [s for s in meta.get("skills", "").split(", ") if s and set(s.lower().split()) & words]
    if skills:
        reasons.append(f"Mentions {', '.join(skills)}")
    return reasons


def search(query: str, overrides: dict | None = None, k: int = 10, use_llm: bool = True) -> dict:
    query = query.strip()
    if query:
        f = understand(query) if use_llm else {**parse_rules(query), "parser": "rules"}
    else:
        f = {"entity_type": None, "domain": None, "chapter": None, "level": None, "upcoming": False,
             "date_from": None, "date_to": None, "semantic_query": "", "parser": "none"}
    for key, val in (overrides or {}).items():  # filters chosen in the UI win over parsed ones
        if val not in (None, ""):
            f[key] = val
    if (f.get("date_from") or f.get("date_to")) and not f.get("entity_type"):
        f["entity_type"] = "event"  # only events have dates

    text = f["semantic_query"] or query or " ".join(str(f[x]) for x in FIELDS if f.get(x)) or "ISDIC community"
    hits = vectorstore.search(text, k=k, where=build_where(f))
    results = []
    for h in hits:
        m = h["metadata"]
        source = m.get("source", "web")
        subtitle = {
            "member": f"{m.get('level')} · {m.get('domain')} · {m.get('chapter')}",
            "event": f"{m.get('event_type')} · {m.get('date')} · {m.get('level')} · {m.get('chapter')}",
        }.get(source, m.get("url", ""))
        results.append({
            "type": "page" if source in ("web", "faq") else source,
            "id": m.get("entity_id") or h["id"],
            "title": m.get("title", ""),
            "subtitle": subtitle,
            "url": m.get("url", ""),
            "snippet": h["text"][:240],
            "relevance": round(1 - h["distance"], 2),
            "why": _why(m, f, f["semantic_query"]),
        })
    return {"understood": f, "results": results}
