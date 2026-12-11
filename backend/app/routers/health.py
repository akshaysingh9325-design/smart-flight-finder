from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.config import settings

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint confirming database status and active provider."""
    settings.reload_env()
    db_status = "unhealthy"
    airport_count = 0
    try:
        result = db.execute(text("SELECT count(*) FROM airports;")).scalar()
        airport_count = result or 0
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "service": "Smart Flight Finder API",
        "version": "1.0.0",
        "database": {
            "status": db_status,
            "airports_indexed": airport_count
        },
        "flight_provider": {
            "configured_mode": settings.FLIGHT_API_PROVIDER,
            "has_serpapi_key": bool(settings.SERPAPI_API_KEY),
            "has_duffel_keys": bool(settings.DUFFEL_API_TOKEN)
        }
    }
