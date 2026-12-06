from __future__ import annotations

import hashlib
from random import Random

from .db import connection
from .registry import active, newest_candidate, promote, reject

ARMS = ("control", "treatment")
LIKE_TOLERANCE = 0.95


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
