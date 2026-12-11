from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from app.database import Base

class FlightSearch(Base):
    __tablename__ = "flight_searches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    origin_iata = Column(String(3), nullable=False, index=True)
    destination_iata = Column(String(3), nullable=False, index=True)
    origin_city = Column(String(255), nullable=True)
    destination_city = Column(String(255), nullable=True)
    departure_date = Column(Date, nullable=False, index=True)
    return_date = Column(Date, nullable=True)
    trip_type = Column(String(20), default="one_way")
    adults = Column(Integer, default=1)
    children = Column(Integer, default=0)
    infants = Column(Integer, default=0)
    total_passengers = Column(Integer, default=1)
    cabin_class = Column(String(50), default="economy")
    provider_name = Column(String(100), default="Amadeus Live GDS")
    results_count = Column(Integer, default=0)
    searched_at = Column(DateTime, default=datetime.utcnow, index=True)

    offers = relationship("FlightOfferRecord", back_populates="search", cascade="all, delete-orphan")


class FlightOfferRecord(Base):
    __tablename__ = "flight_offers"

    id = Column(Integer, primary_key=True, index=True)
    search_id = Column(Integer, ForeignKey("flight_searches.id", ondelete="CASCADE"), nullable=True, index=True)
    offer_id = Column(String(100), nullable=False, index=True)
    airline_code = Column(String(3), nullable=False, index=True)
    airline_name = Column(String(255), nullable=False)
    flight_number = Column(String(50), nullable=False, index=True)
    origin_iata = Column(String(3), nullable=False, index=True)
    destination_iata = Column(String(3), nullable=False, index=True)
    departure_time = Column(DateTime, nullable=False, index=True)
    arrival_time = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    stops = Column(Integer, default=0)
    cabin_class = Column(String(50), default="economy")
    base_price = Column(Float, nullable=False)
    currency = Column(String(3), default="INR")
    baggage_details = Column(String(255), nullable=True)
    is_live_verified = Column(Boolean, default=True)
    last_verified_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    search = relationship("FlightSearch", back_populates="offers")
    segments = relationship("FlightSegmentRecord", back_populates="offer", cascade="all, delete-orphan")
    provider_prices = relationship("ProviderPriceRecord", back_populates="offer", cascade="all, delete-orphan")


class FlightSegmentRecord(Base):
    __tablename__ = "flight_segments"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(Integer, ForeignKey("flight_offers.id", ondelete="CASCADE"), nullable=False, index=True)
    segment_order = Column(Integer, default=0)
    carrier_code = Column(String(3), nullable=False)
    carrier_name = Column(String(255), nullable=False)
    flight_number = Column(String(50), nullable=False)
    origin_iata = Column(String(3), nullable=False)
    destination_iata = Column(String(3), nullable=False)
    departure_time = Column(DateTime, nullable=False)
    arrival_time = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    aircraft_model = Column(String(100), nullable=True)

    offer = relationship("FlightOfferRecord", back_populates="segments")


class FareProvider(Base):
    __tablename__ = "fare_providers"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    provider_type = Column(String(50), default="ota")  # 'airline_direct', 'ota', 'metasearch'
    website_url = Column(String(500), nullable=True)
    logo_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)


class ProviderPriceRecord(Base):
    __tablename__ = "provider_prices"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(Integer, ForeignKey("flight_offers.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(String(50), nullable=False, index=True)
    provider_name = Column(String(255), nullable=False)
    base_fare = Column(Float, nullable=True)
    taxes_and_fees = Column(Float, nullable=True, default=0.0)
    total_price = Column(Float, nullable=True)
    currency = Column(String(3), default="INR")
    baggage_included = Column(String(255), nullable=True)
    refund_policy = Column(String(100), default="Standard Policy")
    change_policy = Column(String(255), default="Allowed with airline fee")
    booking_url = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=False)
    last_verified_at = Column(DateTime, default=datetime.utcnow)
    api_source = Column(String(255), nullable=True)
    offer_expiry = Column(DateTime, nullable=True)
    status = Column(String(50), default="available")
    status_message = Column(Text, nullable=True)

    offer = relationship("FlightOfferRecord", back_populates="provider_prices")


class FarePriceHistory(Base):
    __tablename__ = "fare_price_history"

    id = Column(Integer, primary_key=True, index=True)
    origin_iata = Column(String(3), nullable=False, index=True)
    destination_iata = Column(String(3), nullable=False, index=True)
    departure_date = Column(Date, nullable=False, index=True)
    flight_number = Column(String(50), nullable=False, index=True)
    airline_code = Column(String(3), nullable=False)
    observed_price = Column(Float, nullable=False)
    currency = Column(String(3), default="INR")
    provider_name = Column(String(255), nullable=False)
    observed_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index("idx_fare_history_route_date", "origin_iata", "destination_iata", "departure_date"),
    )
