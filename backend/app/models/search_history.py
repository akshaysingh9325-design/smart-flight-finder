from datetime import datetime
from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    origin_iata = Column(String(3), nullable=False)
    destination_iata = Column(String(3), nullable=False)
    origin_city = Column(String(255), nullable=True)
    destination_city = Column(String(255), nullable=True)
    departure_date = Column(Date, nullable=False)
    return_date = Column(Date, nullable=True)
    passengers = Column(Integer, default=1)
    cabin_class = Column(String(50), default="economy")
    real_time = Column(String(50), nullable=True)
    searched_at = Column(DateTime, default=datetime.now, index=True)

    user = relationship("User", back_populates="search_histories")
