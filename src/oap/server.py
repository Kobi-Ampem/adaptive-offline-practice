"""Sync server: stores answer events from the app and shows a class's mastery to the teacher.

    uvicorn oap.server:create_app --factory    # OAP_DB=path.sqlite3 (default: oap.sqlite3)

POST /api/events is idempotent: every event carries a UUID made on the device, the server stores
each UUID once and answers with the UUIDs from the request that it now holds. A device that
never hears back sends the same events again and nothing is counted twice.
"""

import html
import os
import sqlite3
from contextlib import closing

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    student TEXT NOT NULL,
    class_code TEXT NOT NULL,
    item TEXT NOT NULL,
    skill TEXT NOT NULL,
    correct INTEGER NOT NULL,
    mastery REAL NOT NULL,
    at TEXT NOT NULL,
    received TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS events_class ON events (class_code, student, skill, at);
"""
MAX_BATCH = 500


class Event(BaseModel):
    id: str = Field(min_length=8, max_length=64)
    student: str = Field(min_length=1, max_length=64)
    classCode: str = Field(min_length=1, max_length=32)
    item: str = Field(max_length=64)
    skill: str = Field(max_length=64)
    correct: bool
    mastery: float = Field(ge=0, le=1)
    at: str = Field(max_length=40)


class Batch(BaseModel):
    events: list[Event] = Field(max_length=MAX_BATCH)


def connect(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript(SCHEMA)
    return db


def create_app(db_path: str | None = None) -> FastAPI:
    app = FastAPI(title="offline-adaptive-practice sync")
    # The app may be served from another origin (GitHub Pages); it sends no cookies.
    origins = os.environ.get("OAP_ORIGINS", "*").split(",")
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["content-type"])
    db = connect(db_path or os.environ.get("OAP_DB", "oap.sqlite3"))

    @app.post("/api/events")
    def post_events(batch: Batch):
        rows = [(e.id, e.student, e.classCode, e.item, e.skill, int(e.correct), e.mastery, e.at)
                for e in batch.events]
        with db:
            db.executemany("INSERT OR IGNORE INTO events (id, student, class_code, item, skill, correct, "
                           "mastery, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        ids = [e.id for e in batch.events]
        if not ids:
            return {"held": []}
        marks = ",".join("?" * len(ids))
        with closing(db.execute(f"SELECT id FROM events WHERE id IN ({marks})", ids)) as cur:
            held = {r[0] for r in cur}
        return {"held": [i for i in ids if i in held]}

    def class_mastery(code: str) -> dict:
        """Latest P(learned) per student and skill, from each student's most recent answer."""
        q = """
        SELECT student, skill, mastery, n, correct_n FROM (
            SELECT student, skill, mastery,
                   COUNT(*) OVER (PARTITION BY student, skill) AS n,
                   SUM(correct) OVER (PARTITION BY student, skill) AS correct_n,
                   ROW_NUMBER() OVER (PARTITION BY student, skill ORDER BY at DESC, id DESC) AS r
            FROM events WHERE class_code = ?)
        WHERE r = 1 ORDER BY student, skill"""
        students: dict = {}
        with closing(db.execute(q, (code,))) as cur:
            for student, skill, mastery, n, correct_n in cur:
                students.setdefault(student, {})[skill] = {"mastery": mastery, "answers": n, "correct": correct_n}
        return {"class": code, "students": students}

    @app.get("/api/class/{code}")
    def get_class(code: str):
        return class_mastery(code)

    @app.get("/teacher", response_class=HTMLResponse)
    def teacher(code: str = "", threshold: float = 0.95):
        data = class_mastery(code) if code else {"students": {}}
        skills = sorted({s for v in data["students"].values() for s in v})
        head = "".join(f"<th>{html.escape(s)}</th>" for s in skills)
        body = []
        for student, per in data["students"].items():
            cells = []
            for s in skills:
                if s not in per:
                    cells.append("<td></td>")
                    continue
                m = per[s]["mastery"]
                cls = "ok" if m >= threshold else "low" if m < 0.5 else "mid"
                cells.append(f'<td class="{cls}">{m:.2f}<small> ({per[s]["correct"]}/{per[s]["answers"]})</small></td>')
            body.append(f"<tr><th>{html.escape(student)}</th>{''.join(cells)}</tr>")
        not_mastered = {s: sum(1 for per in data["students"].values() if s in per and per[s]["mastery"] < threshold)
                        for s in skills}
        summary = "".join(f"<li>{html.escape(s)}: {n} of {len(data['students'])} not yet mastered</li>"
                          for s, n in sorted(not_mastered.items(), key=lambda kv: -kv[1]))
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Class mastery</title>
<style>body{{font-family:system-ui,sans-serif;margin:1rem;color:#1d2a24}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:.3rem .5rem;text-align:left}}.ok{{background:#d8f0dc}}
.mid{{background:#fff3c4}}.low{{background:#f8d7d3}}small{{color:#555}}</style></head><body>
<h1>Class {html.escape(code) or "(enter a class code)"}</h1>
<form><label>Class code <input name="code" value="{html.escape(code)}"></label> <button>Show</button></form>
<p>Mastered means P(learned) of at least {threshold:.2f}. In brackets: correct answers out of answers.</p>
<ul>{summary}</ul>
<table><tr><th>Student</th>{head}</tr>{''.join(body)}</table></body></html>"""

    return app

