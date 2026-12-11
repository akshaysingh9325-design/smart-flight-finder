from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import AirportResponse
from app.services.airport_service import AirportService

router = APIRouter(prefix="/airports", tags=["Airports"])

@router.get("", response_model=List[AirportResponse])
def get_airports(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """List commercial airports worldwide with pagination."""
    return AirportService.list_airports(db, skip=skip, limit=limit)

@router.get("/search", response_model=List[AirportResponse])
def search_airports(
    q: str = Query(..., min_length=1, description="Search query by IATA code, city, or airport name"),
    limit: int = Query(10, ge=1, le=25),
    db: Session = Depends(get_db)
):
    """Search airports for autocomplete suggestions."""
    results = AirportService.search_airports(db, query=q, limit=limit)
    return results

@router.get("/popular", response_model=List[AirportResponse])
def get_popular_destinations(db: Session = Depends(get_db)):
    """Get prominent global aviation hubs for landing page shortcuts."""
    return AirportService.get_popular_airports(db)

@router.get("/{iata_code}", response_model=AirportResponse)
def get_airport_by_iata(iata_code: str, db: Session = Depends(get_db)):
    """Get airport information by 3-letter IATA code."""
    airport = AirportService.get_by_iata(db, iata_code)
    if not airport:
        raise HTTPException(status_code=404, detail=f"Airport with IATA code '{iata_code.upper()}' not found.")
    return airport
