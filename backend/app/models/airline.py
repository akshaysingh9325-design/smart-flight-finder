from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base

class Airline(Base):
    __tablename__ = "airlines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    iata_code = Column(String(3), nullable=True, index=True)
    icao_code = Column(String(4), nullable=True)
    country = Column(String(255), nullable=True)
    logo_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
