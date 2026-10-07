from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.routes.deps import get_db_session

from datetime import datetime, UTC
from time import perf_counter
import asyncio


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

@router.get('/')
async def health_check():
    return JSONResponse(
        content={"status": "healthy"},
        status_code=200
    )


@router.get('/detailed')
async def health_check_detailed(
    db_session: Session = Depends(get_db_session)
):
    # esqueleto para quando adicionar mais depedências
     
    db_healthy, = await asyncio.gather(
        check_db(db_session)
    )

    checks = {
        "database": db_healthy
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