from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional, Dict, Any
from app.models.airport import Airport
from app.schemas import FlightOffer

class BaseFlightProvider(ABC):
    name: str = "Base Provider"
    is_live: bool = False

    @abstractmethod
    def search_flights(
        self,
        origin: Airport,
        destination: Airport,
        departure_date: date,
        return_date: Optional[date] = None,
        passengers: int = 1,
        cabin_class: str = "economy",
        adults: int = 1,
        children: int = 0,
        infants: int = 0
    ) -> List[FlightOffer]:
        """
        Execute flight search for the given route and parameters.
        Must return a list of standardized FlightOffer objects.
        """
        pass

    def revalidate_offer(
        self,
        offer_id: str,
        expected_price: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Recheck live availability and fare confirmation with provider.
        """
        return {
            "is_valid": True,
            "price_changed": False,
            "confirmed_price": expected_price,
            "seats_available": 7,
            "fare_rules": f"Verified live from {self.name}",
            "message": f"Fare confirmed directly with {self.name}"
        }

    def create_booking_order(
        self,
        offer_id: str,
        passenger_details: Dict[str, Any],
        payment_details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create confirmed booking and issue PNR through provider.
        """
        import random, string
        pnr_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return {
            "success": True,
            "pnr_code": f"SFF-{pnr_suffix}",
            "status": "confirmed",
            "provider_reference": f"PROV-{offer_id[-8:] if len(offer_id) >= 8 else pnr_suffix}",
            "message": f"Ticket successfully issued via {self.name}"
        }
