from .. import source
from ..db import connection
from .embeddings import embed_texts, vector_sql

BATCH_SIZE = 20


def index_changes():
    current = source.post_hashes()
    with connection() as conn:
        conn.execute("DELETE FROM post_embeddings WHERE NOT post_id=ANY(%s)", (list(current),))
        rows = conn.execute("SELECT post_id,content_hash FROM post_embeddings").fetchall()
    stored = {r["post_id"]: r["content_hash"] for r in rows}
    pending = [post_id for post_id, h in current.items() if stored.get(post_id) != h][:BATCH_SIZE]
    if pending:
        bodies = source.post_bodies(pending)
        vectors = embed_texts([bodies[post_id] for post_id in pending])
        with connection() as conn:
            for post_id, vector in zip(pending, vectors, strict=True):
                conn.execute(
                    """INSERT INTO post_embeddings(post_id,content_hash,embedding)
                    VALUES (%s,%s,%s::vector) ON CONFLICT(post_id) DO UPDATE SET
                    content_hash=EXCLUDED.content_hash,embedding=EXCLUDED.embedding""",
                    (post_id, current[post_id], vector_sql(vector)),
                )
    return len(pending)
