from datetime import date, datetime
from typing import Any, List, Optional, Dict
from pydantic import BaseModel, EmailStr, Field

# ----------------- AIRPORT SCHEMAS -----------------
class AirportBase(BaseModel):
    name: str
    iata_code: str
    icao_code: Optional[str] = None
    city: str
    country: str
    country_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None

class AirportResponse(AirportBase):
    id: int
    is_commercial: bool = True

    class Config:
        from_attributes = True

# ----------------- BOOKING SCHEMAS -----------------
class BookingCreate(BaseModel):
    # Flight details snapshot
    flight_id: Optional[str] = None
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int = 0
    cabin_class: str = "economy"
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str = "INR"
    passengers: int = 1

    # Passenger details
    passenger_title: str = "Mr"
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: EmailStr
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None

    # Flight preferences
    seat_preference: str = "no_preference"
    meal_preference: str = "standard"

    # Payment info
    payment_method: str = "card"
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None

    is_demo: bool = False

class BookingResponse(BaseModel):
    id: int
    pnr_code: str
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int
    cabin_class: str
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str
    passengers: int
    passenger_title: str
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: str
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    seat_preference: str
    meal_preference: str
    payment_method: str
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None
    status: str
    is_demo: bool
    user_id: Optional[int] = None
    booked_at: datetime

    class Config:
        from_attributes = True


# ----------------- FLIGHT SCHEMAS -----------------
class FlightSearchRequest(BaseModel):
    origin: str = Field(..., description="Origin 3-letter IATA code or city name")
    destination: str = Field(..., description="Destination 3-letter IATA code or city name")
    departure_date: date = Field(..., description="Departure date (YYYY-MM-DD)")
    return_date: Optional[date] = Field(None, description="Return date for round-trip (optional)")
    passengers: int = Field(1, ge=1, le=100, description="Total number of passengers")
    adults: int = Field(1, ge=1, le=50, description="Adult passengers (12+ yrs)")
    children: int = Field(0, ge=0, le=50, description="Child passengers (2-11 yrs)")
    infants: int = Field(0, ge=0, le=50, description="Infant passengers (under 2 yrs)")
    cabin_class: str = Field("economy", description="Cabin class: economy, premium_economy, business, first")
    currency: str = Field("INR", min_length=3, max_length=3, description="3-letter currency code: INR, USD, EUR, GBP")
    provider: str = Field("both", description="Flight API provider selector: both, serpapi, amadeus")
    use_demo: bool = Field(False, description="Explicitly request simulated demo data instead of live API data")

class FlightSegment(BaseModel):
    airline: str
    airline_code: str
    airline_logo: Optional[str] = None
    flight_number: str
    departure_airport: str
    departure_airport_name: str
    departure_city: str
    departure_time: str
    arrival_airport: str
    arrival_airport_name: str
    arrival_city: str
    arrival_time: str
    duration_minutes: int
    duration_formatted: str
    aircraft: Optional[str] = None

class ProviderPriceOffer(BaseModel):
    provider_id: str
    provider_name: str
    provider_type: str = "ota"  # 'airline_direct', 'gds', 'ota', 'metasearch'
    provider_logo: Optional[str] = None
    base_fare: Optional[float] = None
    taxes_and_fees: Optional[float] = None
    total_price: Optional[float] = None
    currency: str = "INR"
    baggage_included: Optional[str] = None
    refund_policy: str = "Standard Airline Policy"
    change_policy: str = "Date change allowed with fee"
    booking_url: Optional[str] = None
    is_verified: bool = False
    is_cheapest: bool = False
    price_difference: Optional[float] = None
    last_verified_at: Optional[str] = None
    api_source: str = "Official Carrier Inventory"
    offer_expiry: Optional[str] = None
    status: str = "available"  # 'available' or 'price_unavailable'
    status_message: Optional[str] = None

class FlightOffer(BaseModel):
    id: str
    provider: str
    provider_id: Optional[str] = None
    is_demo: bool = False
    airline_name: str
    airline_code: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_city: str
    origin_name: str
    destination_iata: str
    destination_city: str
    destination_name: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    duration_formatted: str
    stops: int
    stop_airports: List[str] = []
    layover_details: List[str] = []
    price: float
    currency: str = "INR"
    original_price: Optional[float] = None
    original_currency: Optional[str] = None
    exchange_rate_note: Optional[str] = None
    cabin_class: str = "economy"
    baggage_included: bool = True
    baggage_details: Optional[str] = None
    booking_url: Optional[str] = None
    segments: List[FlightSegment] = []
    
    # Recommendation fields
    recommendation_badge: Optional[str] = None  # "cheapest", "fastest", "best_value", "best_direct"
    recommendation_reason: Optional[str] = None
    price_difference_from_cheapest: Optional[float] = 0.0

    # Same-Flight Multi-Provider Comparison
    provider_offers: List[ProviderPriceOffer] = []
    cheapest_provider: Optional[str] = None
    cheapest_provider_price: Optional[float] = None
    highest_provider_price: Optional[float] = None
    max_savings: Optional[float] = 0.0
    is_live_verified: bool = True
    last_verified_at: Optional[str] = None
    refundable: bool = False
    refundable_details: Optional[str] = None

class ApiProviderStatus(BaseModel):
    provider_id: str
    name: str
    is_configured: bool
    status: str  # "connected", "auth_verified", "api_key_missing", "invalid_configuration", "temporarily_unavailable"
    search_verified: bool = False
    last_search_verified_at: Optional[str] = None
    latency_ms: Optional[int] = None
    environment: Optional[str] = None
    message: str

class ApiStatusResponse(BaseModel):
    configured_mode: str
    is_live_ready: bool
    status: str  # "LIVE_CONNECTED", "AWAITING_CREDENTIALS", "AUTH_ERROR"
    message: str
    providers: List[ApiProviderStatus]
    tested_at: str

class CheapestFlightResponse(BaseModel):
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    provider_name: str
    live_api_configured: bool
    is_demo_data: bool
    status_message: Optional[str] = None
    cheapest_flight: Optional[FlightOffer] = None
    official_search_links: List[Dict[str, str]] = []

class RevalidateRequest(BaseModel):
    flight_id: str
    provider_id: Optional[str] = None
    expected_price: Optional[float] = None

class RevalidateResponse(BaseModel):
    is_valid: bool = True
    price_changed: bool = False
    original_price: float
    confirmed_price: float
    currency: str = "INR"
    provider_name: str
    verified_at: str
    seats_available: int = 7
    fare_rules: Optional[str] = "Instant confirmation available directly from authorized source"
    message: str
    flight: Optional[FlightOffer] = None

class FareProviderResponse(BaseModel):
    id: int
    provider_id: str
    name: str
    provider_type: str
    website_url: Optional[str] = None
    logo_url: Optional[str] = None
    is_active: bool = True

    class Config:
        from_attributes = True

class FlightSearchResponse(BaseModel):
    origin: AirportResponse
    destination: AirportResponse
    trip_type: str  # "one_way" or "return"
    departure_date: str
    return_date: Optional[str] = None
    passengers: int
    cabin_class: str
    currency: str = "INR"
    selected_provider: str = "both"
    is_demo_data: bool
    live_api_configured: bool = False
    api_status_code: str = "API_KEY_MISSING"
    provider_name: str
    status_message: Optional[str] = None
    retrieved_at: Optional[str] = None
    provider_results: Dict[str, Any] = {}
    comparison_summary: Optional[Dict[str, Any]] = None
    alternate_suggestions: List[Dict[str, str]] = []
    official_search_links: List[Dict[str, str]] = []
    total_results: int
    cheapest_flight: Optional[FlightOffer] = None
    fastest_flight: Optional[FlightOffer] = None
    best_value_flight: Optional[FlightOffer] = None
    best_direct_flight: Optional[FlightOffer] = None
    flights: List[FlightOffer]

# ----------------- USER AUTH SCHEMAS -----------------
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# ----------------- SEARCH HISTORY SCHEMAS -----------------
class SearchHistoryCreate(BaseModel):
    origin_iata: str
    destination_iata: str
    origin_city: Optional[str] = None
    destination_city: Optional[str] = None
    departure_date: date
    return_date: Optional[date] = None
    passengers: int = 1
    cabin_class: str = "economy"

class SearchHistoryResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    origin_iata: str
    destination_iata: str
    origin_city: Optional[str] = None
    destination_city: Optional[str] = None
    departure_date: date
    return_date: Optional[date] = None
    passengers: int
    cabin_class: str
    real_time: Optional[str] = None
    searched_at: datetime

    class Config:
        from_attributes = True

# ----------------- BOOKING SCHEMAS -----------------
class BookingCreate(BaseModel):
    # Flight details snapshot
    flight_id: Optional[str] = None
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int = 0
    cabin_class: str = "economy"
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str = "INR"
    passengers: int = 1

    # Passenger details
    passenger_title: str = "Mr"
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: EmailStr
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None

    # Flight preferences
    seat_preference: str = "no_preference"
    meal_preference: str = "standard"

    # Payment info
    payment_method: str = "card"
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None

    is_demo: bool = False

class BookingResponse(BaseModel):
    id: int
    pnr_code: str
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int
    cabin_class: str
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str
    passengers: int
    passenger_title: str
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: str
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    seat_preference: str
    meal_preference: str
    payment_method: str
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None
    status: str
    is_demo: bool
    user_id: Optional[int] = None
    booked_at: datetime

    class Config:
        from_attributes = True


# ----------------- SAVED FLIGHT SCHEMAS -----------------
class SavedFlightCreate(BaseModel):
    flight_id: str
    airline: str
    flight_number: Optional[str] = None
    origin_iata: str
    destination_iata: str
    departure_time: str
    arrival_time: str
    duration: str
    stops: int = 0
    price: float
    currency: str = "INR"
    booking_provider: Optional[str] = None
    booking_url: Optional[str] = None

class SavedFlightResponse(BaseModel):
    id: int
    user_id: int
    flight_id: str
    airline: str
    flight_number: Optional[str] = None
    origin_iata: str
    destination_iata: str
    departure_time: str
    arrival_time: str
    duration: str
    stops: int
    price: float
    currency: str
    booking_provider: Optional[str] = None
    booking_url: Optional[str] = None
    saved_at: datetime

    class Config:
        from_attributes = True

# ----------------- BOOKING SCHEMAS -----------------
class BookingCreate(BaseModel):
    # Flight details snapshot
    flight_id: Optional[str] = None
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int = 0
    cabin_class: str = "economy"
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str = "INR"
    passengers: int = 1

    # Passenger details
    passenger_title: str = "Mr"
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: EmailStr
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None

    # Flight preferences
    seat_preference: str = "no_preference"
    meal_preference: str = "standard"

    # Payment info
    payment_method: str = "card"
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None

    is_demo: bool = False

class BookingResponse(BaseModel):
    id: int
    pnr_code: str
    airline_name: str
    airline_logo: Optional[str] = None
    flight_number: Optional[str] = None
    origin_iata: str
    origin_name: str
    origin_city: str
    destination_iata: str
    destination_name: str
    destination_city: str
    departure_time: str
    arrival_time: str
    duration_formatted: Optional[str] = None
    stops: int
    cabin_class: str
    baggage_details: Optional[str] = None
    total_amount: float
    currency: str
    passengers: int
    passenger_title: str
    passenger_first_name: str
    passenger_last_name: str
    passenger_email: str
    passenger_phone: str
    passenger_dob: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    seat_preference: str
    meal_preference: str
    payment_method: str
    payment_last4: Optional[str] = None
    payment_name: Optional[str] = None
    status: str
    is_demo: bool
    user_id: Optional[int] = None
    booked_at: datetime

    class Config:
        from_attributes = True

