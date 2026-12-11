from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class SavedFlight(Base):
    __tablename__ = "saved_flights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    flight_id = Column(String(255), nullable=False)
    airline = Column(String(255), nullable=False)
    flight_number = Column(String(50), nullable=True)
    origin_iata = Column(String(3), nullable=False)
    destination_iata = Column(String(3), nullable=False)
    departure_time = Column(String(50), nullable=False)
    arrival_time = Column(String(50), nullable=False)
    duration = Column(String(50), nullable=False)
    stops = Column(Integer, default=0)
    price = Column(Float, nullable=False)
    currency = Column(String(3), default="INR")
    booking_provider = Column(String(100), nullable=True)
    booking_url = Column(String(1000), nullable=True)
    saved_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="saved_flights")
