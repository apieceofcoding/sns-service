import hashlib
from random import Random

from ..db import connection
from ..ranker.model_store import CHALLENGER, CHAMPION, set_alias, version_of

ARMS = ("control", "treatment")
SHUFFLES = 2000


def arm(user_id: int, name: str) -> str:
    digest = hashlib.sha256(f"{name}:{user_id}".encode()).digest()
    return ARMS[digest[0] % 2]


def running() -> dict | None:
    with connection() as conn:
        return conn.execute("SELECT * FROM experiments WHERE stopped_at IS NULL").fetchone()


def assigned(user_id: int) -> dict:
    current = running()
    if current is None:
        return {"model_version": version_of(CHAMPION), "experiment": None, "arm": None}
    group = arm(user_id, current["name"])
    return {
        "model_version": current[f"{group}_model"],
        "experiment": current["name"],
        "arm": group,
    }


def start(name: str) -> dict:
    champion, challenger = version_of(CHAMPION), version_of(CHALLENGER)
    if running():
        raise ValueError("another experiment is running")
    if challenger is None or challenger == champion:
        raise ValueError("nothing to compare: train a new model first")
    with connection() as conn:
        return conn.execute(
            """INSERT INTO experiments(name,control_model,treatment_model)
            VALUES (%s,%s,%s) RETURNING *""",
            (name, champion, challenger),
        ).fetchone()


def click_rate(readers: list[dict]) -> float:
    return sum(r["clicks"] for r in readers) / max(1, sum(r["shown"] for r in readers))


def p_value(control: list[dict], treatment: list[dict]) -> float:
    observed = abs(click_rate(treatment) - click_rate(control))
    readers, cut, rnd = control + treatment, len(control), Random(0)
    extreme = 0
    for _ in range(SHUFFLES):
        rnd.shuffle(readers)
        extreme += abs(click_rate(readers[cut:]) - click_rate(readers[:cut])) >= observed
    return round((extreme + 1) / (SHUFFLES + 1), 4)


def report() -> dict:
    with connection() as conn:
        exp = conn.execute("SELECT * FROM experiments ORDER BY started_at DESC LIMIT 1").fetchone()
        rows = conn.execute(
            """SELECT s.arm,s.user_id,count(*) FILTER (WHERE e.action='impression') AS shown,
            count(*) FILTER (WHERE e.action='click') AS clicks
            FROM served_posts s JOIN user_events e USING (user_id,post_id)
            WHERE s.experiment=%s AND e.occurred_at>=%s
            GROUP BY s.arm,s.user_id ORDER BY s.user_id""",
            (exp["name"], exp["started_at"]),
        ).fetchall()
    readers = {group: [r for r in rows if r["arm"] == group] for group in ARMS}
    rates = {group: click_rate(readers[group]) for group in ARMS}
    p = p_value(readers["control"], readers["treatment"])
    if p >= 0.05:
        verdict = "no clear difference"
    else:
        verdict = "treatment wins" if rates["treatment"] > rates["control"] else "control wins"
    return {
        "experiment": exp["name"],
        "arms": {
            group: {
                "model_version": exp[f"{group}_model"],
                "readers": len(readers[group]),
                "impressions": sum(r["shown"] for r in readers[group]),
                "click_rate": round(rates[group], 4),
            }
            for group in ARMS
        },
        "p_value": p,
        "verdict": verdict,
    }


def stop() -> dict:
    current = running()
    if current is None:
        raise LookupError("no running experiment")
    result = report()
    if result["verdict"] == "treatment wins":
        set_alias(CHAMPION, current["treatment_model"])
    with connection() as conn:
        conn.execute(
            "UPDATE experiments SET stopped_at=now(),decision=%s WHERE name=%s",
            (result["verdict"], current["name"]),
        )
    return {**result, "champion": version_of(CHAMPION)}
