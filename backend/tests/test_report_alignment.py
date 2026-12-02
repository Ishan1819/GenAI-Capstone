"""Unit tests for behaviour the report describes: date filters in search (FR4) and reproducible demo data
(Sections 6.2 and 7.6). No LLM calls."""
import random
from datetime import date

from app.services import search
from scripts import generate_demo_data as gen

TODAY = date(2026, 10, 15)  # a Thursday


def test_relative_date_phrases():
    assert search.parse_dates("workshops this month", TODAY) == ("2026-10-01", "2026-10-31")
    assert search.parse_dates("hackathons next month", TODAY) == ("2026-11-01", "2026-11-30")
    assert search.parse_dates("events last month", TODAY) == ("2026-09-01", "2026-09-30")
    assert search.parse_dates("sessions this week", TODAY) == ("2026-10-12", "2026-10-18")
    assert search.parse_dates("labs next week", TODAY) == ("2026-10-19", "2026-10-25")


def test_month_names_and_past():
    assert search.parse_dates("ctf in march", TODAY) == ("2026-03-01", "2026-03-31")
    assert search.parse_dates("upcoming events in february", TODAY) == ("2027-02-01", "2027-02-28")
    assert search.parse_dates("webinars december 2026", TODAY) == ("2026-12-01", "2026-12-31")
    assert search.parse_dates("past cloud events", TODAY) == (None, "2026-10-14")


def test_no_false_dates():
    for q in ["beginner pentest workshops in pune", "who may mentor me in ai", "intermediate ai and ml members"]:
        assert search.parse_dates(q, TODAY) == (None, None), q


def test_build_where_date_range():
    where = search.build_where({"entity_type": "event", "date_from": "2026-11-01", "date_to": "2026-11-30"})
    assert {"date_int": {"$gte": 20261101}} in where["$and"]
    assert {"date_int": {"$lte": 20261130}} in where["$and"]


def _records(today: date):
    rng = random.Random(42)
    events = gen.make_events(rng, today)
    members = gen.make_members(rng, 72, events)
    return events, members


def test_demo_records_do_not_depend_on_run_date():
    ev_a, mem_a = _records(date(2026, 1, 10))
    ev_b, mem_b = _records(date(2026, 11, 30))
    assert mem_a == mem_b, "same seed must give identical members on any day"
    strip = lambda evs: [{k: v for k, v in e.items() if k != "date"} for e in evs]
    assert strip(ev_a) == strip(ev_b), "only event dates may move with the generation day"
    assert len(mem_a) == 72 and len(ev_a) == 32
