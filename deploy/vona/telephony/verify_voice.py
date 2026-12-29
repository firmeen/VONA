"""Read-only privacy check for the most recent dedicated lab run."""
import asyncio
import json
import os
import sys
from pathlib import Path
import asyncpg


async def main():
    route=json.loads(Path("/run/vona-lab/voice.json").read_text())
    db=await asyncpg.connect(os.environ["DATABASE_URL"].replace("postgresql+asyncpg:", "postgresql:"),timeout=10)
    try:
        async with db.transaction(readonly=True):
            row=await db.fetchrow("""
                SELECT r.id, r.is_completed, r.definition_id,
                       r.gathered_context->'vona_lab' AS m,
                       coalesce(r.recording_url,'')='' AND coalesce(r.transcript_url,'')='' AS private
                FROM workflow_runs r JOIN workflows w ON w.id=r.workflow_id
                WHERE w.id=$1 AND w.organization_id=$2 AND r.initial_context->>'called_number'='2001'
                ORDER BY r.id DESC LIMIT 1""",route["workflow"],route["org"])
            assert row and row["is_completed"] and row["private"] and row["m"]
            m=json.loads(row["m"])
            print("Voice run",row["id"],"definition",row["definition_id"],"no recording or transcript URL",row["private"])
            print({k:m.get(k) for k in ("in_samples","out_samples","matched","rejected","provider","first_input_ms")})
            assert m["matched"]>=5 and m["signal"] and m["provider"]==(sys.argv[1]=="thai-live")
    finally:
        await db.close()


asyncio.run(main())
