from sqlalchemy import Column, Integer, String, Float, Boolean, Index
from app.database import Base

class Airport(Base):
    __tablename__ = "airports"

    id = Column(Integer, primary_key=True, index=True)
    openflights_id = Column(Integer, nullable=True)
    name = Column(String(255), nullable=False, index=True)
    iata_code = Column(String(3), nullable=False, unique=True, index=True)
    icao_code = Column(String(4), nullable=True, index=True)
    city = Column(String(255), nullable=False, index=True)
    country = Column(String(255), nullable=False, index=True)
    country_code = Column(String(2), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    altitude = Column(Integer, nullable=True)
    timezone = Column(String(100), nullable=True)
    is_commercial = Column(Boolean, default=True)

    __table_args__ = (
        Index("idx_airport_search", "iata_code", "city", "name"),
    )
