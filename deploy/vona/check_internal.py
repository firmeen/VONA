"""Authenticated read-only checks. Never print environment values or provider data."""
import asyncio
import json
import os
import socket
import time
import urllib.request

import asyncpg
import redis
from minio import Minio


async def main():
    env = os.environ
    assert not any(k.lower() in ("http_proxy", "https_proxy", "all_proxy") and v
                   for k, v in env.items()), "Unexpected explicit proxy override"
    db = await asyncpg.connect(env["DATABASE_URL"].replace("postgresql+asyncpg:", "postgresql:"), timeout=12)
    try:
        assert await db.fetchval("SELECT 1") == 1
        print("Database OK, schema", await db.fetchval("SELECT version_num FROM alembic_version"))
        for table in ("users", "organizations", "workflows", "workflow_runs"):
            print(table, await db.fetchval("SELECT count(*) FROM " + table))
    finally:
        await db.close()

    assert redis.Redis.from_url(env["REDIS_URL"], socket_timeout=8).ping()
    print("Redis PING OK")
    age = time.time() - os.stat("/tmp/dograh-arq-worker.heartbeat").st_mtime
    assert 0 <= age < 120
    print("Worker heartbeat age (seconds)", round(age))
    client = Minio(env["MINIO_ENDPOINT"], access_key=env["MINIO_ACCESS_KEY"],
                   secret_key=env["MINIO_SECRET_KEY"], secure=False)
    assert client.bucket_exists(env["MINIO_BUCKET"])
    print("MinIO bucket accessible")
    with urllib.request.urlopen("http://127.0.0.1:8000/api/v1/health", timeout=10) as res:
        assert res.status == 200
        print("API health", res.status)
    with urllib.request.urlopen("http://127.0.0.1:8000/api/v1/openapi.json", timeout=30) as res:
        assert json.load(res)["info"]["title"] == "VONA API"
        print("VONA API identity OK")
    assert not any(row.split()[1] == "00000000" for row in open("/proc/net/route").readlines()[1:])
    print("No API default IPv4 route")
    for service in ("postgres", "redis", "minio", "ui"):
        assert socket.gethostbyname(service) != "10.254.73.2"
    print("Private DNS OK")


asyncio.run(main())
