import logging
import re
import threading
import time
from datetime import date, datetime
from typing import Dict, List, Optional
import httpx
from app.config import settings
from app.models.airport import Airport
from app.schemas import FlightOffer, FlightSegment, ProviderPriceOffer
from app.services.fx_service import convert_currency
from app.services.providers.base_provider import BaseFlightProvider

logger = logging.getLogger("smart_flight_finder.amadeus")


def _parse_iso_duration(duration_iso: str) -> int:
    """Parse ISO 8601 duration strings like PT2H15M or P1DT1H30M into minutes."""
    if not duration_iso:
        return 0
    match = re.match(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", duration_iso)
    if not match:
        return 0
    days = int(match.group(1) or 0)
    hours = int(match.group(2) or 0)
    mins = int(match.group(3) or 0)
    return days * 1440 + hours * 60 + mins


def _format_duration(minutes: int) -> str:
    if not minutes or minutes <= 0:
        return "Unavailable"
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours}h {mins:02d}m" if hours > 0 else f"{mins}m"


def _sanitize_error_text(text: str, *secrets: str) -> str:
    """Redact any client ID, client secret, or bearer token from logs and messages."""
    cleaned = text or "Unknown provider error"
    for s in secrets:
        if s and s in cleaned:
            cleaned = cleaned.replace(s, "***")
    return cleaned


class AmadeusFlightProvider(BaseFlightProvider):
    provider_id = "amadeus"
    name = "Amadeus Flight Offers API"
    is_live = True

    def __init__(self):
        self._raw_offers_cache: Dict[str, dict] = {}
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0.0
        self._token_base_url: Optional[str] = None
        self._token_lock = threading.Lock()
        self.last_error: Optional[str] = None
        self.last_status_code: str = "API_KEY_MISSING"
        self.last_search_ok: bool = False
        self.last_search_verified_at: Optional[str] = None

    @property
    def client_id(self) -> str:
        return (settings.AMADEUS_CLIENT_ID or "").strip()

    @property
    def client_secret(self) -> str:
        return (settings.AMADEUS_CLIENT_SECRET or "").strip()

    @property
    def base_url(self) -> str:
        custom = (getattr(settings, "AMADEUS_BASE_URL", "") or "").strip().rstrip("/")
        if custom:
            return custom
        return (
            "https://test.api.amadeus.com"
            if (settings.AMADEUS_ENV or "test").lower() == "test"
            else "https://api.amadeus.com"
        )

    @property
    def environment_label(self) -> str:
        return "test" if "test.api.amadeus.com" in self.base_url else "production"

    def is_configured(self) -> bool:
        return bool(
            self.client_id
            and self.client_secret
            and not self.client_id.lower().startswith("your_")
            and not self.client_secret.lower().startswith("your_")
        )

    def _get_access_token(self, force_refresh: bool = False) -> Optional[str]:
        """Obtain and safely reuse OAuth2 client-credentials bearer token."""
        if not self.is_configured():
            self.last_status_code = "API_KEY_MISSING"
            self.last_error = "AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET are not configured in backend/.env."
            return None

        current_base = self.base_url
        with self._token_lock:
            if (
                not force_refresh
                and self._access_token
                and self._token_base_url == current_base
                and time.time() < (self._token_expires_at - 30)
            ):
                return self._access_token

            token_url = f"{current_base}/v1/security/oauth2/token"
            payload = {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }
            try:
                with httpx.Client(timeout=12.0) as client:
                    res = client.post(
                        token_url,
                        data=payload,
                        headers={"Content-Type": "application/x-www-form-urlencoded"}
                    )
                if res.status_code in (401, 403):
                    self.last_status_code = "INVALID_CONFIGURATION"
                    self.last_error = (
                        f"Amadeus OAuth2 authentication failed (HTTP {res.status_code}). "
                        f"Verify AMADEUS_CLIENT_ID, AMADEUS_CLIENT_SECRET, and AMADEUS_BASE_URL ({self.environment_label})."
                    )
                    logger.error(self.last_error)
                    self._access_token = None
                    self._token_expires_at = 0.0
                    return None
                if res.status_code == 429 or res.status_code >= 500:
                    self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                    self.last_error = f"Amadeus OAuth2 service temporarily unavailable (HTTP {res.status_code})."
                    logger.error(self.last_error)
                    self._access_token = None
                    return None
                if res.status_code != 200:
                    self.last_status_code = "INVALID_CONFIGURATION"
                    self.last_error = f"Amadeus OAuth2 returned HTTP {res.status_code}."
                    logger.error(self.last_error)
                    self._access_token = None
                    return None

                token_data = res.json()
                access_token = token_data.get("access_token") if isinstance(token_data, dict) else None
                if not access_token:
                    self.last_status_code = "INVALID_CONFIGURATION"
                    self.last_error = "Amadeus OAuth2 response omitted access_token."
                    self._access_token = None
                    return None

                expires_in = int(token_data.get("expires_in", 1799))
                self._access_token = access_token
                self._token_expires_at = time.time() + max(60, expires_in)
                self._token_base_url = current_base
                return self._access_token
            except (httpx.TimeoutException, httpx.ConnectError):
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = "Amadeus OAuth2 endpoint timed out or is unreachable."
                logger.error(self.last_error)
                self._access_token = None
                return None
            except Exception as exc:
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = f"Amadeus OAuth2 error ({type(exc).__name__})."
                logger.error(
                    f"Amadeus OAuth2 error: {_sanitize_error_text(str(exc), self.client_id, self.client_secret)}"
                )
                self._access_token = None
                return None

    def test_connection(self) -> dict:
        """Verify live OAuth2 authentication with Amadeus API."""
        if not self.is_configured():
            self.last_status_code = "API_KEY_MISSING"
            return {
                "ok": False,
                "status": "api_key_missing",
                "api_status_code": "API_KEY_MISSING",
                "latency_ms": None,
                "environment": self.environment_label,
                "search_verified": self.last_search_ok,
                "last_search_verified_at": self.last_search_verified_at,
                "message": "AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET are not configured in backend/.env."
            }

        start = time.time()
        token = self._get_access_token(force_refresh=True)
        latency = int((time.time() - start) * 1000)

        if token:
            self.last_status_code = "CONNECTION_VERIFIED"
            return {
                "ok": True,
                "status": "connected" if self.last_search_ok else "auth_verified",
                "api_status_code": "SEARCH_SUCCESSFUL" if self.last_search_ok else "CONNECTION_VERIFIED",
                "latency_ms": latency,
                "environment": self.environment_label,
                "search_verified": self.last_search_ok,
                "last_search_verified_at": self.last_search_verified_at,
                "message": (
                    f"Amadeus OAuth2 authenticated ({self.environment_label}) and live search verified in {latency}ms."
                    if self.last_search_ok
                    else f"Amadeus OAuth2 token issued ({self.environment_label}) in {latency}ms. Run a search to verify live flight offers."
                )
            }

        code = self.last_status_code or "INVALID_CONFIGURATION"
        ui_status = "temporarily_unavailable" if code == "API_TEMPORARILY_UNAVAILABLE" else "invalid_configuration"
        return {
            "ok": False,
            "status": ui_status,
            "api_status_code": code,
            "latency_ms": latency,
            "environment": self.environment_label,
            "search_verified": False,
            "last_search_verified_at": self.last_search_verified_at,
            "message": self.last_error or "Amadeus OAuth2 authentication failed."
        }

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
        infants: int = 0,
        currency: str = "INR"
    ) -> List[FlightOffer]:
        self.last_error = None
        if not self.is_configured():
            self.last_status_code = "API_KEY_MISSING"
            self.last_error = "AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET are not configured in backend/.env."
            return []

        token = self._get_access_token()
        if not token:
            return []

        target_currency = (currency or "INR").strip().upper()
        amadeus_cabin = {
            "economy": "ECONOMY",
            "premium_economy": "PREMIUM_ECONOMY",
            "business": "BUSINESS",
            "first": "FIRST",
        }.get((cabin_class or "economy").lower(), "ECONOMY")

        total_adults = max(1, passengers if (adults == 1 and passengers > 1) else (adults or passengers))
        params = {
            "originLocationCode": origin.iata_code,
            "destinationLocationCode": destination.iata_code,
            "departureDate": departure_date.isoformat(),
            "adults": total_adults,
            "travelClass": amadeus_cabin,
            "max": 20,
            "currencyCode": target_currency,
        }
        if children > 0:
            params["children"] = children
        if infants > 0:
            params["infants"] = infants
        if return_date:
            params["returnDate"] = return_date.isoformat()

        offers: List[FlightOffer] = []
        try:
            with httpx.Client(timeout=20.0) as client:
                res = client.get(
                    f"{self.base_url}/v2/shopping/flight-offers",
                    params=params,
                    headers={"Authorization": f"Bearer {token}"}
                )
                # Handle expired cached OAuth2 token by refreshing once and retrying
                if res.status_code == 401:
                    logger.info("Amadeus returned HTTP 401; refreshing OAuth2 token once.")
                    refreshed = self._get_access_token(force_refresh=True)
                    if not refreshed:
                        return []
                    token = refreshed
                    res = client.get(
                        f"{self.base_url}/v2/shopping/flight-offers",
                        params=params,
                        headers={"Authorization": f"Bearer {token}"}
                    )

            if res.status_code in (401, 403):
                self.last_status_code = "INVALID_CONFIGURATION"
                self.last_error = "Amadeus rejected credentials or expired token (HTTP 401/403)."
                logger.error(self.last_error)
                return []
            if res.status_code == 429:
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = "Amadeus API rate limit reached (HTTP 429)."
                logger.error(self.last_error)
                return []
            if res.status_code >= 500:
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = f"Amadeus server temporarily unavailable (HTTP {res.status_code})."
                logger.error(self.last_error)
                return []
            if res.status_code != 200:
                err_detail = _sanitize_error_text(res.text[:250], self.client_id, self.client_secret, token or "")
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = f"Amadeus search returned HTTP {res.status_code}."
                logger.error(f"Amadeus search error HTTP {res.status_code}: {err_detail}")
                return []

            data = res.json()
            if not isinstance(data, dict):
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = "Amadeus returned unexpected JSON payload."
                return []

            dictionaries = data.get("dictionaries", {})
            carrier_dict = dictionaries.get("carriers", {})
            aircraft_dict = dictionaries.get("aircraft", {})
            raw_offers = data.get("data", [])
            retrieved_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

            if not raw_offers:
                self.last_status_code = "NO_OFFERS_RETURNED"
                self.last_search_ok = True
                self.last_search_verified_at = retrieved_at
                return []

            for item in raw_offers:
                if not isinstance(item, dict):
                    continue
                raw_id = item.get("id")
                offer_id = f"amadeus-{raw_id}"
                self._raw_offers_cache[offer_id] = item

                price_obj = item.get("price", {})
                try:
                    orig_price_val = float(price_obj.get("grandTotal") or price_obj.get("total") or "0.0")
                except (TypeError, ValueError):
                    continue
                if orig_price_val <= 0:
                    continue

                orig_base_raw = price_obj.get("base")
                try:
                    orig_base_val = float(orig_base_raw) if orig_base_raw is not None else orig_price_val
                except (TypeError, ValueError):
                    orig_base_val = orig_price_val
                orig_taxes_val = max(0.0, round(orig_price_val - orig_base_val, 2))
                orig_currency = (price_obj.get("currency") or target_currency).upper()

                price_val, final_currency, fx_note = convert_currency(orig_price_val, orig_currency, target_currency)
                if final_currency == orig_currency:
                    base_val: Optional[float] = orig_base_val
                    taxes_val: Optional[float] = orig_taxes_val
                else:
                    ratio = price_val / orig_price_val if orig_price_val > 0 else 1.0
                    base_val = round(orig_base_val * ratio, 2)
                    taxes_val = max(0.0, round(price_val - base_val, 2))

                itineraries = item.get("itineraries", [])
                if not itineraries:
                    continue
                first_itinerary = itineraries[0]
                segments_data = first_itinerary.get("segments", [])
                if not segments_data:
                    continue

                stops = max(0, len(segments_data) - 1)
                dur_min = _parse_iso_duration(first_itinerary.get("duration", "PT0M"))
                stop_codes: List[str] = []
                layover_details: List[str] = []
                for idx_s, seg in enumerate(segments_data[:-1]):
                    arr_ap = (seg.get("arrival") or {}).get("iataCode")
                    if arr_ap:
                        stop_codes.append(arr_ap)
                        next_dep = (segments_data[idx_s + 1].get("departure") or {}).get("at", "")
                        this_arr = (seg.get("arrival") or {}).get("at", "")
                        layover_label = arr_ap
                        try:
                            if this_arr and next_dep:
                                gap_min = int((datetime.fromisoformat(next_dep) - datetime.fromisoformat(this_arr)).total_seconds() // 60)
                                if gap_min > 0:
                                    layover_label = f"{arr_ap} ({_format_duration(gap_min)} layover)"
                        except Exception:
                            pass
                        layover_details.append(layover_label)

                valid_carrier_code = (item.get("validatingAirlineCodes") or [segments_data[0].get("carrierCode", "XX")])[0]
                airline_name = carrier_dict.get(valid_carrier_code, valid_carrier_code)

                parsed_segments: List[FlightSegment] = []
                for seg in segments_data:
                    seg_carrier = seg.get("carrierCode", valid_carrier_code)
                    seg_airline_name = carrier_dict.get(seg_carrier, airline_name)
                    seg_num = f"{seg_carrier}-{seg.get('number', '')}"
                    dep_info = seg.get("departure", {})
                    arr_info = seg.get("arrival", {})
                    seg_dur = _parse_iso_duration(seg.get("duration", "PT0M"))
                    ac_code = seg.get("aircraft", {}).get("code", "")
                    ac_name = aircraft_dict.get(ac_code, ac_code or "Aircraft not specified")

                    parsed_segments.append(
                        FlightSegment(
                            airline=seg_airline_name,
                            airline_code=seg_carrier,
                            airline_logo=f"https://images.kiwi.com/airlines/64/{seg_carrier}.png",
                            flight_number=seg_num,
                            departure_airport=dep_info.get("iataCode", origin.iata_code),
                            departure_airport_name=dep_info.get("iataCode", origin.name),
                            departure_city=dep_info.get("iataCode", origin.city),
                            departure_time=dep_info.get("at", ""),
                            arrival_airport=arr_info.get("iataCode", destination.iata_code),
                            arrival_airport_name=arr_info.get("iataCode", destination.name),
                            arrival_city=arr_info.get("iataCode", destination.city),
                            arrival_time=arr_info.get("at", ""),
                            duration_minutes=seg_dur,
                            duration_formatted=_format_duration(seg_dur),
                            aircraft=ac_name,
                        )
                    )

                first_seg = segments_data[0]
                last_seg = segments_data[-1]
                flight_num = f"{first_seg.get('carrierCode', '')}-{first_seg.get('number', '')}"
                dep_time_str = first_seg.get("departure", {}).get("at", "")
                arr_time_str = last_seg.get("arrival", {}).get("at", "")

                baggage_details = "Baggage allowance not provided in Amadeus offer"
                baggage_included = False
                traveler_pricings = item.get("travelerPricings", [])
                if traveler_pricings:
                    fare_details = traveler_pricings[0].get("fareDetailsBySegment", [])
                    if fare_details:
                        checked = fare_details[0].get("includedCheckedBags", {})
                        if "weight" in checked:
                            unit = checked.get("weightUnit", "KG").lower()
                            baggage_details = f"{checked['weight']} {unit} check-in included"
                            baggage_included = True
                        elif "quantity" in checked:
                            qty = int(checked["quantity"])
                            baggage_included = qty > 0
                            baggage_details = f"{qty} checked bag(s) included" if qty > 0 else "Cabin baggage only (0 checked bags)"

                refundable_tags = item.get("pricingOptions", {}).get("refundableFare", False)
                provider_label = f"Amadeus ({self.environment_label})"

                amadeus_offer = ProviderPriceOffer(
                    provider_id="amadeus",
                    provider_name=provider_label,
                    provider_type="gds",
                    provider_logo=f"https://images.kiwi.com/airlines/64/{valid_carrier_code}.png",
                    base_fare=base_val,
                    taxes_and_fees=taxes_val,
                    total_price=price_val,
                    currency=final_currency,
                    baggage_included=baggage_details,
                    refund_policy="Refundable fare per Amadeus pricing options" if refundable_tags else "Check airline fare rules for cancellation charges",
                    change_policy="Subject to airline fare conditions",
                    booking_url=None,
                    is_verified=True,
                    is_cheapest=True,
                    price_difference=0.0,
                    last_verified_at=retrieved_at,
                    api_source=f"Amadeus Flight Offers API v2 ({self.environment_label}, Offer #{raw_id})",
                    offer_expiry=item.get("lastTicketingDate"),
                    status="available",
                    status_message=f"Actual offer retrieved from Amadeus ({self.environment_label})"
                )

                offers.append(
                    FlightOffer(
                        id=offer_id,
                        provider=provider_label,
                        provider_id="amadeus",
                        is_demo=False,
                        airline_name=airline_name,
                        airline_code=valid_carrier_code,
                        airline_logo=f"https://images.kiwi.com/airlines/64/{valid_carrier_code}.png",
                        flight_number=flight_num,
                        origin_iata=origin.iata_code,
                        origin_city=origin.city,
                        origin_name=origin.name,
                        destination_iata=destination.iata_code,
                        destination_city=destination.city,
                        destination_name=destination.name,
                        departure_time=dep_time_str,
                        arrival_time=arr_time_str,
                        duration_minutes=dur_min,
                        duration_formatted=_format_duration(dur_min),
                        stops=stops,
                        stop_airports=stop_codes,
                        layover_details=layover_details,
                        price=price_val,
                        currency=final_currency,
                        original_price=orig_price_val if orig_currency != final_currency else None,
                        original_currency=orig_currency if orig_currency != final_currency else None,
                        exchange_rate_note=fx_note,
                        cabin_class=cabin_class,
                        baggage_included=baggage_included,
                        baggage_details=baggage_details,
                        booking_url=None,
                        segments=parsed_segments,
                        provider_offers=[amadeus_offer],
                        cheapest_provider=provider_label,
                        cheapest_provider_price=price_val,
                        highest_provider_price=price_val,
                        max_savings=0.0,
                        is_live_verified=True,
                        last_verified_at=retrieved_at,
                        refundable=bool(refundable_tags),
                        refundable_details="Refundable fare per Amadeus pricing options" if refundable_tags else "Check airline fare rules for cancellation charges"
                    )
                )

            if offers:
                self.last_status_code = "SEARCH_SUCCESSFUL"
                self.last_search_ok = True
                self.last_search_verified_at = retrieved_at
            else:
                self.last_status_code = "NO_OFFERS_RETURNED"
        except httpx.TimeoutException:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = "Amadeus Flight Offers API timed out after 20 seconds."
            logger.error(self.last_error)
        except httpx.ConnectError:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = "Could not reach Amadeus servers. Check network connectivity."
            logger.error(self.last_error)
        except ValueError:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = "Amadeus returned malformed JSON."
            logger.error(self.last_error)
        except Exception as exc:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = f"Amadeus query failed ({type(exc).__name__})."
            logger.error(
                f"Amadeus query failed: {_sanitize_error_text(str(exc), self.client_id, self.client_secret, token or '')}"
            )

        return offers

    def revalidate_offer(
        self,
        offer_id: str,
        expected_price: Optional[float] = None
    ) -> dict:
        """Live price and inventory check via Amadeus Flight Offers Pricing API."""
        if not self.is_configured():
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Amadeus API credentials not configured.",
                "message": "Cannot revalidate: Amadeus credentials are missing."
            }

        raw_offer = self._raw_offers_cache.get(offer_id)
        if not raw_offer:
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Cached Amadeus offer expired.",
                "message": "Offer expired from session cache. Please run a fresh flight search."
            }

        token = self._get_access_token()
        if not token:
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Authentication error.",
                "message": "Failed to authenticate with Amadeus Pricing API."
            }

        try:
            payload = {
                "data": {
                    "type": "flight-offers-pricing",
                    "flightOffers": [raw_offer]
                }
            }
            with httpx.Client(timeout=15.0) as client:
                res = client.post(
                    f"{self.base_url}/v1/shopping/flight-offers/pricing",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
                )
                if res.status_code == 401:
                    refreshed = self._get_access_token(force_refresh=True)
                    if not refreshed:
                        return {
                            "is_valid": False,
                            "price_changed": False,
                            "confirmed_price": 0.0,
                            "seats_available": 0,
                            "fare_rules": "Token refresh failed.",
                            "message": "Amadeus session expired; please search again."
                        }
                    res = client.post(
                        f"{self.base_url}/v1/shopping/flight-offers/pricing",
                        json=payload,
                        headers={"Authorization": f"Bearer {refreshed}", "Content-Type": "application/json"}
                    )

            if res.status_code != 200:
                return {
                    "is_valid": False,
                    "price_changed": False,
                    "confirmed_price": 0.0,
                    "seats_available": 0,
                    "fare_rules": f"Amadeus pricing check failed (HTTP {res.status_code}).",
                    "message": "Offer could not be confirmed with Amadeus. Please refresh search."
                }

            priced_offers = res.json().get("data", {}).get("flightOffers", [])
            if not priced_offers:
                return {
                    "is_valid": False,
                    "price_changed": False,
                    "confirmed_price": 0.0,
                    "seats_available": 0,
                    "fare_rules": "No bookable inventory returned.",
                    "message": "Flight offer sold out."
                }

            priced = priced_offers[0]
            confirmed_price = float(priced.get("price", {}).get("grandTotal") or priced.get("price", {}).get("total") or 0.0)
            seats = int(priced.get("numberOfBookableSeats", 0))
            price_changed = expected_price is not None and abs(confirmed_price - expected_price) > 0.01

            return {
                "is_valid": True,
                "price_changed": price_changed,
                "confirmed_price": confirmed_price,
                "seats_available": seats,
                "fare_rules": "Verified live via Amadeus Flight Offers Pricing API.",
                "message": (
                    f"Live fare updated by Amadeus from {expected_price} to {confirmed_price}."
                    if price_changed
                    else "Live fare and seat availability verified with Amadeus."
                )
            }
        except Exception:
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Pricing verification error.",
                "message": "Could not complete live price verification with Amadeus."
            }


AmadeusService = AmadeusFlightProvider
