import asyncio

from fastapi import APIRouter, Depends, status, Request
from fastapi.responses import JSONResponse

from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.routes.deps import get_db_session

from datetime import datetime, UTC
from time import perf_counter
from redis.exceptions import RedisError


router = APIRouter(prefix="/health")

async def check_db(session: Session) -> dict:
    start = perf_counter()

    try:
        session.execute(text("SELECT 1"))

        latency_ms = round(
            (perf_counter() - start) * 1000, 
            2
        )

        return {
            "status": "healthy",
            "latency_ms": latency_ms
        }
    
    except Exception as e:
        latency_ms = round(
            (perf_counter() - start) * 1000,
            2
        ) 

        return {
            "status": "unhealthy",
            "latency_ms": latency_ms,
            "error": str(e)
        }

async def check_redis(redis_client):
    try:
        start = perf_counter()

        await asyncio.wait_for(
            redis_client.ping(),
            timeout=3.0
        )

        latency = (perf_counter() - start) * 1000

        return {
            "status": "healthy",
            "latency_ms": round(latency, 2)
        }

    except (RedisError, asyncio.TimeoutError):
        return {
            "status": "unhealthy"
        }


@router.get('/')
async def health_check():
    return JSONResponse(
        content={"status": "healthy"},
        status_code=200
    )


@router.get('/detailed')
async def health_check_detailed(
    request : Request,
    db_session: Session = Depends(get_db_session)
):
    # esqueleto para quando adicionar mais depedências
    redis_client = request.app.state.redis
     
    db_healthy, redis_healthy = await asyncio.gather(
        check_db(db_session),
        check_redis(redis_client)
    )

    checks = {
        "database": db_healthy,
        "redis": redis_healthy
    }

    all_healthy = all(
        check["status"] == "healthy"
        for check in checks.values()
    )

    return JSONResponse(
        content={
            "status": "healthy" if all_healthy else "unhealthy",
            "timestamp": datetime.now(UTC).isoformat(),
            "checks": checks
        },
        status_code=200 if all_healthy else 503
    )