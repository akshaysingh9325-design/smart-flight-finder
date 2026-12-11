import random
import string
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_optional_user
from app.models.user import User
from app.models.booking import Booking
from app.schemas import BookingCreate, BookingResponse

router = APIRouter(prefix="/bookings", tags=["Bookings"])

def generate_pnr() -> str:
    """Generate a unique 6-character airline booking reference PNR code."""
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choices(chars, k=6))
    return f"SFF-{code}"

@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def create_booking(
    booking_in: BookingCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    Direct in-app ticket booking:
    Saves confirmed booking directly to PostgreSQL and returns a verified PNR and E-Ticket.
    No redirection needed!
    """
    # Generate unique PNR
    pnr = generate_pnr()
    while db.query(Booking).filter(Booking.pnr_code == pnr).first():
        pnr = generate_pnr()

    user_id = current_user.id if current_user else None

    new_booking = Booking(
        pnr_code=pnr,
        flight_id=booking_in.flight_id,
        airline_name=booking_in.airline_name,
        airline_logo=booking_in.airline_logo,
        flight_number=booking_in.flight_number,
        origin_iata=booking_in.origin_iata,
        origin_name=booking_in.origin_name,
        origin_city=booking_in.origin_city,
        destination_iata=booking_in.destination_iata,
        destination_name=booking_in.destination_name,
        destination_city=booking_in.destination_city,
        departure_time=booking_in.departure_time,
        arrival_time=booking_in.arrival_time,
        duration_formatted=booking_in.duration_formatted,
        stops=booking_in.stops,
        cabin_class=booking_in.cabin_class,
        baggage_details=booking_in.baggage_details,
        total_amount=booking_in.total_amount,
        currency=booking_in.currency or "INR",
        passengers=booking_in.passengers,
        passenger_title=booking_in.passenger_title,
        passenger_first_name=booking_in.passenger_first_name,
        passenger_last_name=booking_in.passenger_last_name,
        passenger_email=booking_in.passenger_email,
        passenger_phone=booking_in.passenger_phone,
        passenger_dob=booking_in.passenger_dob,
        passport_number=booking_in.passport_number,
        nationality=booking_in.nationality,
        seat_preference=booking_in.seat_preference,
        meal_preference=booking_in.meal_preference,
        payment_method=booking_in.payment_method,
        payment_last4=booking_in.payment_last4 or "4242",
        payment_name=booking_in.payment_name or f"{booking_in.passenger_first_name} {booking_in.passenger_last_name}",
        status="confirmed",
        is_demo=booking_in.is_demo,
        user_id=user_id
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return new_booking

@router.get("/{pnr_code}", response_model=BookingResponse)
def get_booking_by_pnr(pnr_code: str, db: Session = Depends(get_db)):
    """Retrieve an e-ticket booking by its PNR code."""
    booking = db.query(Booking).filter(Booking.pnr_code == pnr_code.upper()).first()
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No confirmed booking found for PNR '{pnr_code}'."
        )
    return booking

@router.get("", response_model=List[BookingResponse])
def get_user_bookings(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user)
):
    """Retrieve all bookings for the logged-in user or recent confirmed bookings."""
    if current_user:
        return db.query(Booking).filter(Booking.user_id == current_user.id).order_by(Booking.booked_at.desc()).all()
    # If not logged in, return recent confirmed public bookings
    return db.query(Booking).order_by(Booking.booked_at.desc()).limit(10).all()
