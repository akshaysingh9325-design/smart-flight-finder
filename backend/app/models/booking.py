from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    pnr_code = Column(String(10), unique=True, nullable=False, index=True)

    # Flight info snapshot (stored permanently for the e-ticket)
    flight_id = Column(String(100), nullable=True)
    airline_name = Column(String(200), nullable=False)
    airline_logo = Column(String(500), nullable=True)
    flight_number = Column(String(20), nullable=True)
    origin_iata = Column(String(3), nullable=False)
    origin_name = Column(String(200), nullable=False)
    origin_city = Column(String(100), nullable=False)
    destination_iata = Column(String(3), nullable=False)
    destination_name = Column(String(200), nullable=False)
    destination_city = Column(String(100), nullable=False)
    departure_time = Column(String(50), nullable=False)
    arrival_time = Column(String(50), nullable=False)
    duration_formatted = Column(String(20), nullable=True)
    stops = Column(Integer, default=0)
    cabin_class = Column(String(50), default="economy")
    baggage_details = Column(Text, nullable=True)

    # Pricing
    total_amount = Column(Float, nullable=False)
    currency = Column(String(5), default="INR")
    passengers = Column(Integer, default=1)

    # Passenger details
    passenger_title = Column(String(10), default="Mr")
    passenger_first_name = Column(String(100), nullable=False)
    passenger_last_name = Column(String(100), nullable=False)
    passenger_email = Column(String(200), nullable=False)
    passenger_phone = Column(String(20), nullable=False)
    passenger_dob = Column(String(20), nullable=True)
    passport_number = Column(String(30), nullable=True)
    nationality = Column(String(100), nullable=True)

    # Flight preferences
    seat_preference = Column(String(20), default="no_preference")
    meal_preference = Column(String(30), default="standard")

    # Payment info (masked)
    payment_method = Column(String(20), default="card")
    payment_last4 = Column(String(4), nullable=True)
    payment_name = Column(String(100), nullable=True)

    # Booking status & mode
    status = Column(String(20), default="confirmed")
    is_demo = Column(Boolean, default=False)

    # Optional user association
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user = relationship("User", backref="bookings")

    booked_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
