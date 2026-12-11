from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.database import get_db
from app.auth import get_current_user, get_optional_user
from app.models.user import User
from app.models.airline import Airline
from app.models.search_history import SearchHistory
from app.models.saved_flight import SavedFlight
from app.schemas import SearchHistoryResponse, SavedFlightCreate, SavedFlightResponse

router = APIRouter(tags=["History & User Features"])

@router.get("/search-history", response_model=List[SearchHistoryResponse])
def get_search_history(
    limit: int = 15,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Retrieve recent searches. If user is logged in, filter to their searches, otherwise return recent searches."""
    query = db.query(SearchHistory)
    if current_user:
        query = query.filter(SearchHistory.user_id == current_user.id)
    
    return query.order_by(desc(SearchHistory.searched_at)).limit(limit).all()

@router.get("/saved-flights", response_model=List[SavedFlightResponse])
def get_saved_flights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve saved favorite flights for the authenticated user."""
    return db.query(SavedFlight).filter(SavedFlight.user_id == current_user.id).order_by(desc(SavedFlight.saved_at)).all()

@router.post("/saved-flights", response_model=SavedFlightResponse, status_code=status.HTTP_201_CREATED)
def save_flight(
    flight_in: SavedFlightCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Save a flight offer to the authenticated user's wishlist."""
    # Check if already saved
    existing = db.query(SavedFlight).filter(
        SavedFlight.user_id == current_user.id,
        SavedFlight.flight_id == flight_in.flight_id
    ).first()
    if existing:
        return existing

    saved = SavedFlight(
        user_id=current_user.id,
        flight_id=flight_in.flight_id,
        airline=flight_in.airline,
        flight_number=flight_in.flight_number,
        origin_iata=flight_in.origin_iata,
        destination_iata=flight_in.destination_iata,
        departure_time=flight_in.departure_time,
        arrival_time=flight_in.arrival_time,
        duration=flight_in.duration,
        stops=flight_in.stops,
        price=flight_in.price,
        currency=flight_in.currency,
        booking_provider=flight_in.booking_provider,
        booking_url=flight_in.booking_url
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return saved

@router.delete("/saved-flights/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_flight(
    saved_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a flight from the saved list."""
    saved = db.query(SavedFlight).filter(
        SavedFlight.id == saved_id,
        SavedFlight.user_id == current_user.id
    ).first()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved flight not found.")
    db.delete(saved)
    db.commit()
    return None

@router.get("/dashboard-stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Aggregate statistics for the comparison dashboard."""
    total_searches = db.query(SearchHistory).count()
    total_airlines = db.query(Airline).count()
    
    # Popular routes
    popular_routes = (
        db.query(
            SearchHistory.origin_iata,
            SearchHistory.destination_iata,
            SearchHistory.origin_city,
            SearchHistory.destination_city,
            func.count(SearchHistory.id).label("count")
        )
        .group_by(
            SearchHistory.origin_iata,
            SearchHistory.destination_iata,
            SearchHistory.origin_city,
            SearchHistory.destination_city
        )
        .order_by(desc("count"))
        .limit(6)
        .all()
    )

    routes_data = [
        {
            "route": f"{r.origin_iata} → {r.destination_iata}",
            "origin": r.origin_iata,
            "destination": r.destination_iata,
            "origin_city": r.origin_city or r.origin_iata,
            "destination_city": r.destination_city or r.destination_iata,
            "searches": r.count
        }
        for r in popular_routes
    ]

    return {
        "total_searches_recorded": total_searches,
        "total_airlines_supported": total_airlines,
        "popular_routes": routes_data
    }
