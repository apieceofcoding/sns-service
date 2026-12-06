from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from random import Random

from . import simulator
from .db import connection, source_connection
from .event_worker import drain
from .feed import read_feed
from .measurement import record_served
from .registry import active, newest_candidate, promote, reject
from .seed import advance_identity, post_fields

ARMS = ("control", "treatment")
NEW_POSTS = 12
LIKE_TOLERANCE = 0.95


def publish_posts(count: int) -> int:
    now = datetime.now(UTC)
    with source_connection() as conn:
        first = conn.execute("SELECT max(id)+1 AS next FROM posts").fetchone()["next"]
        for post_id in range(first, first + count):
            author_id, body = post_fields(post_id)
            conn.execute(
                """INSERT INTO posts(id,user_id,content,like_count,repost_count,reply_count,
                view_count,created_at,modified_at) VALUES (%s,%s,%s,0,0,0,0,%s,%s)""",
                (post_id, author_id, body, now, now),
            )
        advance_identity(conn, "posts")
    return count


def arm(user_id: int, name: str) -> str:
    digest = hashlib.sha256(f"{name}:{user_id}".encode()).digest()
    return ARMS[digest[0] % 2]


def running() -> dict | None:
    with connection() as conn:
        return conn.execute("SELECT * FROM experiments WHERE stopped_at IS NULL").fetchone()


def assigned(user_id: int) -> dict | None:
    current = running()
    if current is None:
        return None
    group = arm(user_id, current["name"])
    return {"experiment": current["name"], "arm": group, "model": current[f"{group}_model"]}


def start(name: str, min_impressions: int = 3000) -> dict:
    if running():
        raise ValueError("another experiment is running")
    candidate = newest_candidate()
    if candidate is None:
        raise ValueError("nothing to compare: train a candidate first")
    with connection() as conn:
        return conn.execute(
            """INSERT INTO experiments(name,control_model,treatment_model,min_impressions)
            VALUES (%s,%s,%s,%s) RETURNING *""",
            (name, (active() or {}).get("id"), candidate["id"], min_impressions),
        ).fetchone()


def simulate_feed(rounds: int = 3, users: int = 300) -> dict:
    from .generation import generate

    if running() is None:
        raise LookupError("start an experiment first")
    rnd = Random(f"feed:{datetime.now(UTC):%Y%m%d%H%M}")
    tastes = {u: simulator.taste(u) for u in simulator.readers(users)}
    moods = {u: max(t, key=t.get) for u, t in tastes.items()}
    cost = simulator.age_cost()
    for _ in range(rounds):
        publish_posts(NEW_POSTS)
        drain()
        posts = {p["id"]: p for p in simulator.visible_posts()}
        rows: tuple[list, list, list] = ([], [], [])
        for user_id, taste in tastes.items():
            generate(user_id)
            feed = read_feed(user_id)
            feed["post_ids"] = feed["post_ids"][: simulator.SHOWN]
            record_served(user_id, feed)
            moods[user_id] = simulator.drift(rnd, taste, moods[user_id])
            shown = [posts[i] for i in feed["post_ids"] if i in posts]
            now = datetime.now(UTC)
            simulator.visit(rnd, user_id, shown, now, taste, moods[user_id], cost, rows)
        simulator.write(*rows)
    drain()
    return {"rounds": rounds, **report()}


def compare_readers(control: list[tuple[int, int]], treatment: list[tuple[int, int]]) -> dict:
    readers = control + treatment
    labels = [0] * len(control) + [1] * len(treatment)

    def gap() -> float:
        clicks, shown = [0, 0], [0, 0]
        for (c, n), g in zip(readers, labels, strict=True):
            clicks[g] += c
            shown[g] += n
        return clicks[1] / shown[1] - clicks[0] / shown[0]

    base_shown = sum(n for _, n in control)
    if not base_shown or not sum(n for _, n in treatment):
        return {"lift": None, "p_value": None}
    observed, rnd, trials, extreme = gap(), Random(0), 2000, 0
    for _ in range(trials):
        rnd.shuffle(labels)
        extreme += abs(gap()) >= abs(observed)
    base = sum(c for c, _ in control) / base_shown
    return {
        "lift": round(observed / base, 3) if base else None,
        "p_value": round((extreme + 1) / (trials + 1), 4),
    }


def report() -> dict:
    with connection() as conn:
        exp = conn.execute("SELECT * FROM experiments ORDER BY started_at DESC LIMIT 1").fetchone()
        if exp is None:
            raise LookupError("no experiment")
        rows = conn.execute(
            """SELECT s.arm,s.user_id,count(*) FILTER (WHERE e.action='impression') AS shown,
            count(*) FILTER (WHERE e.action='click') AS clicks,
            count(*) FILTER (WHERE e.action='like') AS likes
            FROM served_posts s JOIN user_events e ON e.user_id=s.user_id AND e.post_id=s.post_id
            AND e.action IN ('impression','click','like') AND e.deleted_at IS NULL
            AND e.occurred_at>=%s
            WHERE s.experiment=%s GROUP BY s.arm,s.user_id HAVING count(*) FILTER
            (WHERE e.action='impression')>0""",
            (exp["started_at"], exp["name"]),
        ).fetchall()
    arms, readers = {}, {}
    for group in ARMS:
        mine = [r for r in rows if r["arm"] == group]
        shown = sum(r["shown"] for r in mine)
        readers[group] = [(r["clicks"], r["shown"]) for r in mine]
        arms[group] = {
            "model": exp[f"{group}_model"],
            "readers": len(mine),
            "impressions": shown,
            "click_rate": round(sum(r["clicks"] for r in mine) / shown, 4) if shown else None,
            "like_rate": round(sum(r["likes"] for r in mine) / shown, 4) if shown else None,
        }
    clicks = compare_readers(readers["control"], readers["treatment"])
    ready = all(a["impressions"] >= exp["min_impressions"] for a in arms.values())
    return {
        "experiment": exp["name"],
        "arms": arms,
        "click_rate": clicks,
        "ready": ready,
        "verdict": exp["decision"] or verdict(arms, clicks, ready),
    }


def verdict(arms: dict, clicks: dict, ready: bool) -> str:
    if not ready or clicks["p_value"] is None:
        return "inconclusive: planned impressions not reached"
    if clicks["p_value"] >= 0.05:
        return "no clear difference"
    if clicks["lift"] < 0:
        return "control wins"
    if arms["treatment"]["like_rate"] < arms["control"]["like_rate"] * LIKE_TOLERANCE:
        return "control wins: treatment lowers the like rate"
    return "treatment wins"


def stop() -> dict:
    current = running()
    if current is None:
        raise LookupError("no running experiment")
    result = report()
    decision = result["verdict"]
    if decision == "treatment wins":
        promote(current["treatment_model"])
    elif not decision.startswith("inconclusive"):
        reject(current["treatment_model"])
    with connection() as conn:
        conn.execute(
            "UPDATE experiments SET stopped_at=now(),decision=%s WHERE name=%s",
            (decision, current["name"]),
        )
    return {**result, "active_model": (active() or {}).get("id")}
