"""Count only completed runs with measured audio in the bound lab workflow."""
import asyncio
import json
import os
from pathlib import Path

import asyncpg


async def main():
    route = json.loads(Path(os.environ["VONA_LOCAL_ARI"]).read_text())
    db = await asyncpg.connect(os.environ["DATABASE_URL"].replace("postgresql+asyncpg:", "postgresql:"), timeout=12)
    try:
        async with db.transaction(readonly=True):
            count = await db.fetchval("""
                SELECT count(*) FROM workflow_runs r
                JOIN workflows w ON w.id = r.workflow_id
                WHERE w.organization_id = $1 AND w.id = $2 AND r.definition_id IS NOT NULL
                AND r.is_completed AND r.initial_context->>'provider' = 'ari'
                AND r.initial_context->>'telephony_configuration_id' = $3
                AND r.initial_context->>'called_number' = '2000'
                AND r.gathered_context->'vona_lab'->>'signal' = 'true'
                AND (r.gathered_context->'vona_lab'->>'in_samples')::int > 0
                AND (r.gathered_context->'vona_lab'->>'out_samples')::int > 0
                """, route["org"], route["workflow"], str(route["config"]))
            print(count)
    finally:
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        raise SystemExit("Run check failed: "+type(exc).__name__) from None
