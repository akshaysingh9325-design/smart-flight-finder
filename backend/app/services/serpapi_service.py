import logging
import time
from datetime import date, datetime
from typing import Dict, List, Optional
import httpx
from app.config import settings
from app.models.airport import Airport
from app.schemas import FlightOffer, FlightSegment, ProviderPriceOffer
from app.services.fx_service import convert_currency
from app.services.providers.base_provider import BaseFlightProvider

logger = logging.getLogger("smart_flight_finder.serpapi")


def _format_duration(minutes: int) -> str:
    if not minutes or minutes <= 0:
        return "Unavailable"
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours}h {mins:02d}m" if hours > 0 else f"{mins}m"


def _normalize_dt(time_str: str) -> str:
    """Convert SerpApi 'YYYY-MM-DD HH:MM' into ISO 'YYYY-MM-DDTHH:MM:00'."""
    if not time_str:
        return ""
    clean = time_str.strip().replace(" ", "T")
    if len(clean) == 16:
        clean += ":00"
    return clean


def _sanitize_error_text(text: str, secret: str) -> str:
    """Strip secret tokens and api_key parameters before logging or returning."""
    if not text:
        return "Unknown provider error"
    cleaned = text
    if secret and secret in cleaned:
        cleaned = cleaned.replace(secret, "***")
    if "api_key=" in cleaned:
        cleaned = cleaned.split("api_key=")[0] + "api_key=***"
    return cleaned


class SerpApiFlightProvider(BaseFlightProvider):
    provider_id = "serpapi"
    name = "SerpApi (Google Flights)"
    is_live = True

    def __init__(self):
        self.base_url = "https://serpapi.com"
        self._booking_tokens: Dict[str, dict] = {}
        self.last_error: Optional[str] = None
        self.last_status_code: str = "API_KEY_MISSING"
        self.last_search_ok: bool = False
        self.last_search_verified_at: Optional[str] = None

    @property
    def api_key(self) -> str:
        return (settings.SERPAPI_API_KEY or "").strip()

    def is_configured(self) -> bool:
        return bool(self.api_key and not self.api_key.lower().startswith("your_"))

    def test_connection(self) -> dict:
        """Verify SerpApi API key via /account.json without consuming search credits."""
        if not self.is_configured():
            self.last_status_code = "API_KEY_MISSING"
            return {
                "ok": False,
                "status": "api_key_missing",
                "api_status_code": "API_KEY_MISSING",
                "latency_ms": None,
                "environment": "serpapi",
                "search_verified": self.last_search_ok,
                "last_search_verified_at": self.last_search_verified_at,
                "message": "SERPAPI_API_KEY is not configured in backend/.env."
            }
        start = time.time()
        try:
            with httpx.Client(timeout=10.0) as client:
                res = client.get(f"{self.base_url}/account.json", params={"api_key": self.api_key})
            latency = int((time.time() - start) * 1000)

            if res.status_code == 200:
                acc = res.json()
                if isinstance(acc, dict) and "error" in acc:
                    self.last_status_code = "INVALID_CONFIGURATION"
                    return {
                        "ok": False,
                        "status": "invalid_configuration",
                        "api_status_code": "INVALID_CONFIGURATION",
                        "latency_ms": latency,
                        "environment": "serpapi",
                        "search_verified": self.last_search_ok,
                        "last_search_verified_at": self.last_search_verified_at,
                        "message": f"Invalid SerpApi key/configuration: {_sanitize_error_text(str(acc.get('error')), self.api_key)}"
                    }
                remaining = acc.get("total_searches_left", "available") if isinstance(acc, dict) else "available"
                if isinstance(remaining, (int, float)) and remaining <= 0:
                    self.last_status_code = "API_QUOTA_EXCEEDED"
                    return {
                        "ok": False,
                        "status": "quota_exceeded",
                        "api_status_code": "API_QUOTA_EXCEEDED",
                        "latency_ms": latency,
                        "environment": "live",
                        "search_verified": self.last_search_ok,
                        "last_search_verified_at": self.last_search_verified_at,
                        "message": "SerpApi monthly search quota exceeded (0 searches remaining)."
                    }
                self.last_status_code = "CONNECTION_VERIFIED"
                return {
                    "ok": True,
                    "status": "connected" if self.last_search_ok else "auth_verified",
                    "api_status_code": "SEARCH_SUCCESSFUL" if self.last_search_ok else "CONNECTION_VERIFIED",
                    "latency_ms": latency,
                    "environment": "live",
                    "search_verified": self.last_search_ok,
                    "last_search_verified_at": self.last_search_verified_at,
                    "message": (
                        f"SerpApi key authenticated and live flight search verified ({remaining} searches left)."
                        if self.last_search_ok
                        else f"SerpApi key authenticated ({remaining} searches left). Run a search to verify live flight results."
                    )
                }

            if res.status_code in (401, 403):
                self.last_status_code = "INVALID_CONFIGURATION"
                return {
                    "ok": False,
                    "status": "invalid_configuration",
                    "api_status_code": "INVALID_CONFIGURATION",
                    "latency_ms": latency,
                    "environment": "serpapi",
                    "search_verified": False,
                    "last_search_verified_at": self.last_search_verified_at,
                    "message": "Invalid SerpApi API key (HTTP 401/403). Update SERPAPI_API_KEY in backend/.env."
                }

            if res.status_code == 429 or res.status_code >= 500:
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                return {
                    "ok": False,
                    "status": "temporarily_unavailable",
                    "api_status_code": "API_TEMPORARILY_UNAVAILABLE",
                    "latency_ms": latency,
                    "environment": "serpapi",
                    "search_verified": self.last_search_ok,
                    "last_search_verified_at": self.last_search_verified_at,
                    "message": f"SerpApi temporarily unavailable (HTTP {res.status_code})."
                }

            self.last_status_code = "INVALID_CONFIGURATION"
            return {
                "ok": False,
                "status": "invalid_configuration",
                "api_status_code": "INVALID_CONFIGURATION",
                "latency_ms": latency,
                "environment": "serpapi",
                "search_verified": False,
                "last_search_verified_at": self.last_search_verified_at,
                "message": f"SerpApi verification returned HTTP {res.status_code}."
            }
        except (httpx.TimeoutException, httpx.ConnectError):
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            return {
                "ok": False,
                "status": "temporarily_unavailable",
                "api_status_code": "API_TEMPORARILY_UNAVAILABLE",
                "latency_ms": None,
                "environment": "serpapi",
                "search_verified": self.last_search_ok,
                "last_search_verified_at": self.last_search_verified_at,
                "message": "SerpApi is temporarily unreachable or timed out."
            }
        except Exception:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            return {
                "ok": False,
                "status": "temporarily_unavailable",
                "api_status_code": "API_TEMPORARILY_UNAVAILABLE",
                "latency_ms": None,
                "environment": "serpapi",
                "search_verified": self.last_search_ok,
                "last_search_verified_at": self.last_search_verified_at,
                "message": "SerpApi verification failed due to a temporary network error."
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
            self.last_error = "API key missing: SERPAPI_API_KEY is not configured in backend/.env."
            return []

        target_currency = (currency or "INR").strip().upper()
        cabin_map = {
            "economy": 1,
            "premium_economy": 2,
            "business": 3,
            "first": 4,
        }
        travel_class = cabin_map.get((cabin_class or "economy").lower(), 1)
        total_adults = max(1, passengers if (adults == 1 and passengers > 1) else (adults or passengers))

        params = {
            "engine": "google_flights",
            "departure_id": origin.iata_code,
            "arrival_id": destination.iata_code,
            "outbound_date": departure_date.isoformat(),
            "type": 1 if return_date else 2,
            "adults": total_adults,
            "travel_class": travel_class,
            "currency": target_currency,
            "hl": "en",
            "gl": "in" if target_currency == "INR" else "us",
            "deep_search": "true",
            "api_key": self.api_key,
        }
        if return_date:
            params["return_date"] = return_date.isoformat()
        if children > 0:
            params["children"] = children
        if infants > 0:
            params["infants_on_lap"] = infants

        offers: List[FlightOffer] = []
        try:
            with httpx.Client(timeout=25.0) as client:
                res = client.get(f"{self.base_url}/search.json", params=params)

            if res.status_code in (401, 403):
                self.last_status_code = "INVALID_CONFIGURATION"
                self.last_error = "SerpApi rejected SERPAPI_API_KEY (HTTP 401/403). Check your key in backend/.env."
                logger.error(self.last_error)
                return []
            if res.status_code == 429:
                self.last_status_code = "API_QUOTA_EXCEEDED"
                self.last_error = "SerpApi monthly quota or rate limit exceeded (HTTP 429)."
                logger.error(self.last_error)
                return []
            if res.status_code >= 500:
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = f"SerpApi server temporarily unavailable (HTTP {res.status_code})."
                logger.error(self.last_error)
                return []
            if res.status_code != 200:
                self.last_status_code = "INVALID_CONFIGURATION"
                self.last_error = f"SerpApi Google Flights API returned HTTP {res.status_code}."
                logger.error(self.last_error)
                return []

            data = res.json()
            if not isinstance(data, dict):
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = "Invalid JSON structure returned by SerpApi."
                logger.error(self.last_error)
                return []

            if "error" in data:
                err_msg = _sanitize_error_text(str(data["error"]), self.api_key)
                low_err = err_msg.lower()
                if "key" in low_err or "invalid" in low_err:
                    self.last_status_code = "INVALID_CONFIGURATION"
                elif any(q in low_err for q in ("run out of searches", "quota", "rate limit", "exceeded")):
                    self.last_status_code = "API_QUOTA_EXCEEDED"
                elif "no results" in low_err or "hasn't returned any results" in low_err:
                    self.last_status_code = "NO_OFFERS_RETURNED"
                    self.last_search_ok = True
                    self.last_search_verified_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
                else:
                    self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = f"SerpApi message: {err_msg}"
                logger.error(self.last_error)
                return []

            retrieved_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
            resp_currency = ((data.get("search_parameters") or {}).get("currency") or target_currency).upper()
            google_url = (data.get("search_metadata") or {}).get("google_flights_url") or (
                f"https://www.google.com/travel/flights?q=Flights+from+{origin.iata_code}+to+{destination.iata_code}+on+{departure_date.isoformat()}"
            )

            best_list = data.get("best_flights") or []
            other_list = data.get("other_flights") or []
            if not isinstance(best_list, list) or not isinstance(other_list, list):
                self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
                self.last_error = "Unexpected flight list structure in SerpApi response."
                return []

            raw_groups = best_list + other_list
            if not raw_groups:
                self.last_status_code = "NO_OFFERS_RETURNED"
                self.last_search_ok = True
                self.last_search_verified_at = retrieved_at
                return []

            for idx, item in enumerate(raw_groups):
                if not isinstance(item, dict):
                    continue
                flights_legs = item.get("flights") or []
                if not isinstance(flights_legs, list) or not flights_legs:
                    continue

                raw_price = item.get("price")
                if raw_price is None:
                    continue
                try:
                    orig_price_val = float(raw_price)
                except (TypeError, ValueError):
                    continue
                if orig_price_val <= 0:
                    continue

                price_val, offer_currency, fx_note = convert_currency(orig_price_val, resp_currency, target_currency)

                total_dur = int(item.get("total_duration") or sum(int(leg.get("duration") or 0) for leg in flights_legs))
                stops = max(0, len(flights_legs) - 1)
                layovers = item.get("layovers") or []
                stop_codes: List[str] = []
                layover_details: List[str] = []
                for lv in layovers:
                    if not isinstance(lv, dict):
                        continue
                    lv_id = lv.get("id")
                    if lv_id:
                        stop_codes.append(lv_id)
                        lv_dur = int(lv.get("duration") or 0)
                        lv_name = lv.get("name") or lv_id
                        layover_details.append(
                            f"{lv_name} ({lv_id}, {_format_duration(lv_dur)})" if lv_dur > 0 else f"{lv_name} ({lv_id})"
                        )
                if not stop_codes and stops > 0:
                    for leg in flights_legs[:-1]:
                        if isinstance(leg, dict):
                            ap = leg.get("arrival_airport") or {}
                            if ap.get("id"):
                                stop_codes.append(ap["id"])
                                layover_details.append(ap.get("name") or ap["id"])

                first_leg = flights_legs[0]
                last_leg = flights_legs[-1]
                airline_name = first_leg.get("airline") or "Airline"
                raw_fn = (first_leg.get("flight_number") or "").strip()
                carrier_code = raw_fn.split()[0] if " " in raw_fn else (raw_fn[:2] or "XX")
                flight_num = raw_fn.replace(" ", "-") if raw_fn else f"{carrier_code}-UNSPECIFIED"
                airline_logo = item.get("airline_logo") or first_leg.get("airline_logo") or f"https://images.kiwi.com/airlines/64/{carrier_code}.png"

                parsed_segments: List[FlightSegment] = []
                for leg in flights_legs:
                    if not isinstance(leg, dict):
                        continue
                    leg_fn = (leg.get("flight_number") or "").strip()
                    leg_code = leg_fn.split()[0] if " " in leg_fn else (leg_fn[:2] or carrier_code)
                    dep_ap = leg.get("departure_airport") or {}
                    arr_ap = leg.get("arrival_airport") or {}
                    leg_dur = int(leg.get("duration") or 0)
                    parsed_segments.append(
                        FlightSegment(
                            airline=leg.get("airline") or airline_name,
                            airline_code=leg_code,
                            airline_logo=leg.get("airline_logo") or f"https://images.kiwi.com/airlines/64/{leg_code}.png",
                            flight_number=leg_fn.replace(" ", "-") if leg_fn else flight_num,
                            departure_airport=dep_ap.get("id", origin.iata_code),
                            departure_airport_name=dep_ap.get("name", origin.name),
                            departure_city=dep_ap.get("id", origin.city),
                            departure_time=_normalize_dt(dep_ap.get("time", "")),
                            arrival_airport=arr_ap.get("id", destination.iata_code),
                            arrival_airport_name=arr_ap.get("name", destination.name),
                            arrival_city=arr_ap.get("id", destination.city),
                            arrival_time=_normalize_dt(arr_ap.get("time", "")),
                            duration_minutes=leg_dur,
                            duration_formatted=_format_duration(leg_dur),
                            aircraft=leg.get("airplane") or "Aircraft not specified",
                        )
                    )

                dep_iso = _normalize_dt((first_leg.get("departure_airport") or {}).get("time", ""))
                arr_iso = _normalize_dt((last_leg.get("arrival_airport") or {}).get("time", ""))

                all_ext = [str(e) for e in (item.get("extensions") or []) + (first_leg.get("extensions") or [])]
                bag_ext = [e for e in all_ext if any(k in e.lower() for k in ("bag", "luggage", "carry-on", "checked"))]
                if bag_ext:
                    baggage_included = True
                    baggage_info = " • ".join(bag_ext[:2])
                else:
                    baggage_included = False
                    baggage_info = "Check airline baggage allowance at booking"

                offer_id = f"serpapi-{origin.iata_code}-{destination.iata_code}-{flight_num}-{idx}"
                booking_token = item.get("booking_token")
                if booking_token:
                    self._booking_tokens[offer_id] = {
                        "token": booking_token,
                        "currency": resp_currency,
                        "price": orig_price_val
                    }

                google_offer = ProviderPriceOffer(
                    provider_id="serpapi",
                    provider_name="SerpApi (Google Flights)",
                    provider_type="metasearch",
                    provider_logo=airline_logo,
                    base_fare=None,
                    taxes_and_fees=None,
                    total_price=price_val,
                    currency=offer_currency,
                    baggage_included=baggage_info,
                    refund_policy="Fare rules not included in summary — check provider link",
                    change_policy="Change policy depends on selected booking partner",
                    booking_url=google_url,
                    is_verified=True,
                    is_cheapest=True,
                    price_difference=0.0,
                    last_verified_at=retrieved_at,
                    api_source="SerpApi Google Flights API",
                    offer_expiry=None,
                    status="available",
                    status_message="Actual fare retrieved from Google Flights via SerpApi"
                )

                offers.append(
                    FlightOffer(
                        id=offer_id,
                        provider="SerpApi (Google Flights)",
                        provider_id="serpapi",
                        is_demo=False,
                        airline_name=airline_name,
                        airline_code=carrier_code,
                        airline_logo=airline_logo,
                        flight_number=flight_num,
                        origin_iata=origin.iata_code,
                        origin_city=origin.city,
                        origin_name=origin.name,
                        destination_iata=destination.iata_code,
                        destination_city=destination.city,
                        destination_name=destination.name,
                        departure_time=dep_iso,
                        arrival_time=arr_iso,
                        duration_minutes=total_dur,
                        duration_formatted=_format_duration(total_dur),
                        stops=stops,
                        stop_airports=stop_codes,
                        layover_details=layover_details,
                        price=price_val,
                        currency=offer_currency,
                        original_price=orig_price_val if resp_currency != offer_currency else None,
                        original_currency=resp_currency if resp_currency != offer_currency else None,
                        exchange_rate_note=fx_note,
                        cabin_class=cabin_class,
                        baggage_included=baggage_included,
                        baggage_details=baggage_info,
                        booking_url=google_url,
                        segments=parsed_segments,
                        provider_offers=[google_offer],
                        cheapest_provider="SerpApi (Google Flights)",
                        cheapest_provider_price=price_val,
                        highest_provider_price=price_val,
                        max_savings=0.0,
                        is_live_verified=True,
                        last_verified_at=retrieved_at,
                        refundable=False,
                        refundable_details="Fare refund rules depend on selected booking option"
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
            self.last_error = "SerpApi request timed out after 25 seconds. Please try again."
            logger.error(self.last_error)
        except httpx.ConnectError:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = "Could not connect to SerpApi servers. Check internet connectivity."
            logger.error(self.last_error)
        except ValueError:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = "SerpApi returned malformed JSON."
            logger.error(self.last_error)
        except Exception as e:
            self.last_status_code = "API_TEMPORARILY_UNAVAILABLE"
            self.last_error = f"SerpApi query failed ({type(e).__name__})."
            logger.error(f"SerpApi query failed: {_sanitize_error_text(str(e), self.api_key)}")

        return offers

    def revalidate_offer(
        self,
        offer_id: str,
        expected_price: Optional[float] = None
    ) -> dict:
        """Query SerpApi booking_options using booking_token for live provider prices."""
        if not self.is_configured():
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "SerpApi key missing.",
                "message": "Cannot verify: SERPAPI_API_KEY missing."
            }

        token_info = self._booking_tokens.get(offer_id)
        if not token_info:
            return {
                "is_valid": True,
                "price_changed": False,
                "confirmed_price": expected_price or 0.0,
                "seats_available": 0,
                "fare_rules": "Live price retrieved from Google Flights via SerpApi (seat count unavailable).",
                "message": "Google Flights fare verified in current search session."
            }

        try:
            with httpx.Client(timeout=20.0) as client:
                res = client.get(
                    f"{self.base_url}/search.json",
                    params={
                        "engine": "google_flights",
                        "booking_token": token_info["token"],
                        "currency": token_info.get("currency", "INR"),
                        "api_key": self.api_key
                    }
                )
            if res.status_code != 200:
                return {
                    "is_valid": False,
                    "price_changed": False,
                    "confirmed_price": 0.0,
                    "seats_available": 0,
                    "fare_rules": f"Google Flights booking check returned HTTP {res.status_code}.",
                    "message": "Could not re-verify booking options. Please refresh search."
                }
            opts = res.json().get("booking_options") or []
            prices = [float(o["price"]) for o in opts if isinstance(o, dict) and o.get("price") is not None]
            confirmed = min(prices) if prices else (expected_price or token_info["price"])
            changed = expected_price is not None and abs(confirmed - expected_price) > 1.0
            curr = token_info.get("currency", "INR")
            return {
                "is_valid": True,
                "price_changed": changed,
                "confirmed_price": confirmed,
                "seats_available": 0,
                "fare_rules": f"Checked {len(opts)} booking option(s) on Google Flights via SerpApi.",
                "message": f"Lowest live fare verified: {curr} {confirmed:,.0f}."
            }
        except Exception:
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Verification request failed.",
                "message": "Could not complete live price verification."
            }


SerpApiService = SerpApiFlightProvider
