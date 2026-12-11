from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_optional_user
from app.models.user import User
from app.models.flight_offer import FarePriceHistory
from app.schemas import (
    FlightSearchRequest,
    FlightSearchResponse,
    CheapestFlightResponse,
    FlightOffer,
    RevalidateRequest,
    RevalidateResponse,
    FareProviderResponse,
    ApiStatusResponse
)
from app.services.flight_service import flight_service

router = APIRouter(prefix="/flights", tags=["Flights"])
api_router = APIRouter(prefix="/api/flights", tags=["Flights API"])


def _execute_search(req: FlightSearchRequest, db: Session, current_user: Optional[User]) -> FlightSearchResponse:
    user_id = current_user.id if current_user else None
    try:
        return flight_service.search_and_compare(db, req, user_id=user_id)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception:
        raise HTTPException(status_code=500, detail="Flight search failed due to an internal error.")


@router.post("/search", response_model=FlightSearchResponse)
@api_router.post("/search", response_model=FlightSearchResponse)
def search_flights_post(
    request: FlightSearchRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Search and compare flights across providers (POST)."""
    return _execute_search(request, db, current_user)


@router.get("/search", response_model=FlightSearchResponse)
@api_router.get("/search", response_model=FlightSearchResponse)
def search_flights_get(
    origin: str = Query(..., description="Origin 3-letter IATA code or city"),
    destination: str = Query(..., description="Destination 3-letter IATA code or city"),
    departure_date: date = Query(..., description="Departure date (YYYY-MM-DD)"),
    return_date: Optional[date] = Query(None, description="Return date (optional)"),
    passengers: int = Query(1, ge=1, le=100),
    adults: int = Query(1, ge=1, le=50),
    children: int = Query(0, ge=0, le=50),
    infants: int = Query(0, ge=0, le=50),
    cabin_class: str = Query("economy"),
    currency: str = Query("INR", min_length=3, max_length=3),
    provider: str = Query("both", description="Provider selector: both, serpapi, amadeus"),
    use_demo: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Search and compare flights across providers (GET)."""
    req = FlightSearchRequest(
        origin=origin,
        destination=destination,
        departure_date=departure_date,
        return_date=return_date,
        passengers=passengers,
        adults=adults,
        children=children,
        infants=infants,
        cabin_class=cabin_class,
        currency=currency,
        provider=provider,
        use_demo=use_demo
    )
    return _execute_search(req, db, current_user)


@router.get("/cheapest", response_model=CheapestFlightResponse)
def get_cheapest_flight(
    origin: str = Query(..., description="Origin 3-letter IATA code or city"),
    destination: str = Query(..., description="Destination 3-letter IATA code or city"),
    departure_date: date = Query(..., description="Departure date (YYYY-MM-DD)"),
    return_date: Optional[date] = Query(None, description="Return date (optional)"),
    passengers: int = Query(1, ge=1, le=100),
    cabin_class: str = Query("economy"),
    use_demo: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Retrieve the cheapest genuine flight offer for a route and date."""
    req = FlightSearchRequest(
        origin=origin,
        destination=destination,
        departure_date=departure_date,
        return_date=return_date,
        passengers=passengers,
        cabin_class=cabin_class,
        use_demo=use_demo
    )
    user_id = current_user.id if current_user else None
    try:
        return flight_service.get_cheapest_flight(db, req, user_id=user_id)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception:
        raise HTTPException(status_code=500, detail="Cheapest flight lookup failed.")


@router.post("/revalidate", response_model=RevalidateResponse)
def revalidate_flight(
    request: RevalidateRequest,
    db: Session = Depends(get_db)
):
    """Re-check live price and availability with the provider."""
    try:
        return flight_service.revalidate_offer(db, request)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception:
        raise HTTPException(status_code=500, detail="Price revalidation failed.")


@api_router.get("/health")
def get_flights_health(db: Session = Depends(get_db)):
    """Check DB health and real-time flight API provider auth/search verification status."""
    db_status = "connected"
    airport_count = 0
    try:
        airport_count = db.execute(text("SELECT count(*) FROM airports;")).scalar() or 0
    except Exception:
        db_status = "error"

    api_status = flight_service.get_api_status()
    return {
        "status": api_status.status,
        "database": {"status": db_status, "airports_indexed": airport_count},
        "is_live_ready": api_status.is_live_ready,
        "configured_mode": api_status.configured_mode,
        "message": api_status.message,
        "providers": [p.model_dump() for p in api_status.providers],
        "tested_at": api_status.tested_at,
    }


@router.get("/api-status", response_model=ApiStatusResponse)
@api_router.get("/providers", response_model=ApiStatusResponse)
def get_api_status():
    """Read-only check of configured backend flight API providers (never returns secret keys)."""
    return flight_service.get_api_status()


@router.get("/providers", response_model=List[FareProviderResponse])
def get_fare_providers(db: Session = Depends(get_db)):
    """Retrieve list of registered fare providers."""
    return flight_service.get_fare_providers(db)


@router.get("/fare-history")
def get_fare_history(
    origin: str = Query(..., min_length=3, max_length=3),
    destination: str = Query(..., min_length=3, max_length=3),
    db: Session = Depends(get_db)
):
    """Aggregated observed fares recorded from previous live searches."""
    records = (
        db.query(FarePriceHistory)
        .filter(
            FarePriceHistory.origin_iata == origin.upper(),
            FarePriceHistory.destination_iata == destination.upper()
        )
        .order_by(FarePriceHistory.observed_at.desc())
        .limit(30)
        .all()
    )

    if not records:
        return {
            "origin": origin.upper(),
            "destination": destination.upper(),
            "has_history": False,
            "message": f"No previous live fare history recorded yet for {origin.upper()} -> {destination.upper()}.",
            "lowest_observed": None,
            "highest_observed": None,
            "average_observed": None,
            "observations": []
        }

    prices = [r.observed_price for r in records]
    return {
        "origin": origin.upper(),
        "destination": destination.upper(),
        "has_history": True,
        "lowest_observed": min(prices),
        "highest_observed": max(prices),
        "average_observed": round(sum(prices) / len(prices), 2),
        "total_observations": len(records),
        "observations": [
            {
                "flight_number": r.flight_number,
                "airline_code": r.airline_code,
                "price": r.observed_price,
                "currency": r.currency,
                "provider_name": r.provider_name,
                "departure_date": r.departure_date.isoformat(),
                "observed_at": r.observed_at.strftime("%Y-%m-%d %H:%M")
            }
            for r in reversed(records)
        ]
    }


@router.get("/{flight_id}", response_model=FlightOffer)
def get_flight_details(flight_id: str):
    """Retrieve full details of an offer by its flight_id."""
    offer = flight_service.get_flight_by_id(flight_id)
    if not offer:
        raise HTTPException(
            status_code=404,
            detail=f"Flight offer '{flight_id}' not found or session has expired."
        )
    return offer
