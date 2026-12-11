import logging
import re
import time
from datetime import date, datetime
from typing import Dict, List, Optional
import httpx
from app.config import settings
from app.models.airport import Airport
from app.schemas import FlightOffer, FlightSegment
from app.services.providers.base_provider import BaseFlightProvider
from app.services.providers.multi_provider_comparator import build_same_flight_provider_offers

logger = logging.getLogger("smart_flight_finder.duffel")

_fx_cache: Dict[str, tuple] = {}


def _parse_iso_duration(duration_iso: str) -> int:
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
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours}h {mins:02d}m" if hours > 0 else f"{mins}m"


def _get_fx_rate_to_inr(source_currency: str) -> Optional[float]:
    """Fetch reliable FX rate to INR (cached for 1 hour)."""
    curr = (source_currency or "INR").upper()
    if curr == "INR":
        return 1.0
    cached = _fx_cache.get(curr)
    if cached and (time.time() - cached[1]) < 3600:
        return cached[0]
    try:
        with httpx.Client(timeout=5.0) as client:
            res = client.get(f"https://open.er-api.com/v6/latest/{curr}")
            if res.status_code == 200:
                rate = res.json().get("rates", {}).get("INR")
                if rate:
                    _fx_cache[curr] = (float(rate), time.time())
                    return float(rate)
    except Exception as e:
        logger.warning(f"FX lookup failed for {curr}: {e}")
    return None


class DuffelFlightProvider(BaseFlightProvider):
    name = "Duffel Flight API"
    is_live = True

    def __init__(self):
        self.base_url = "https://api.duffel.com"

    @property
    def api_token(self) -> str:
        return (settings.DUFFEL_API_TOKEN or "").strip()

    def is_configured(self) -> bool:
        return bool(self.api_token)

    def _headers(self) -> dict:
        return {
            "Duffel-Version": "v2",
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def test_connection(self) -> dict:
        """Verify live Duffel token connectivity."""
        if not self.is_configured():
            return {
                "ok": False,
                "status": "missing_credentials",
                "latency_ms": None,
                "environment": "duffel",
                "message": "DUFFEL_API_TOKEN is not configured."
            }
        start = time.time()
        try:
            with httpx.Client(timeout=10.0) as client:
                res = client.get(f"{self.base_url}/air/airlines?limit=1", headers=self._headers())
            latency = int((time.time() - start) * 1000)
            if res.status_code == 200:
                env_type = "live" if self.api_token.startswith("duffel_live_") else "test"
                return {
                    "ok": True,
                    "status": "connected",
                    "latency_ms": latency,
                    "environment": env_type,
                    "message": f"Connected live to Duffel ({env_type}) in {latency}ms."
                }
            return {
                "ok": False,
                "status": "auth_failed",
                "latency_ms": latency,
                "environment": "duffel",
                "message": f"Duffel authentication failed ({res.status_code}). Check your DUFFEL_API_TOKEN."
            }
        except Exception as e:
            return {
                "ok": False,
                "status": "auth_failed",
                "latency_ms": None,
                "environment": "duffel",
                "message": f"Duffel connection error: {str(e)}"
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
        infants: int = 0
    ) -> List[FlightOffer]:
        if not self.is_configured():
            logger.info("Duffel API token not configured.")
            return []

        duffel_cabin = cabin_class
        if cabin_class == "premium_economy":
            duffel_cabin = "premium_economy"

        slices = [
            {
                "origin": origin.iata_code,
                "destination": destination.iata_code,
                "departure_date": departure_date.isoformat(),
            }
        ]
        if return_date:
            slices.append({
                "origin": destination.iata_code,
                "destination": origin.iata_code,
                "departure_date": return_date.isoformat(),
            })

        pax_list = [{"type": "adult"} for _ in range(max(1, adults))]
        if children > 0:
            pax_list.extend([{"type": "child", "age": 8} for _ in range(children)])
        if infants > 0:
            pax_list.extend([{"type": "infant_without_seat", "age": 1} for _ in range(infants)])

        body = {
            "data": {
                "slices": slices,
                "passengers": pax_list,
                "cabin_class": duffel_cabin,
            }
        }

        offers: List[FlightOffer] = []
        try:
            with httpx.Client(timeout=25.0) as client:
                res = client.post(
                    f"{self.base_url}/air/offer_requests?return_offers=true",
                    json=body,
                    headers=self._headers()
                )
                if res.status_code not in (200, 201):
                    logger.error(f"Duffel error {res.status_code}: {res.text}")
                    return []

                data = res.json().get("data", {})
                raw_offers = data.get("offers", [])
                retrieved_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

                for item in raw_offers[:25]:
                    raw_id = item.get("id")
                    offer_id = f"duffel-{raw_id}"
                    orig_total = float(item.get("total_amount", "0.0"))
                    orig_base = float(item.get("base_amount") or orig_total)
                    orig_tax = float(item.get("tax_amount") or max(0.0, orig_total - orig_base))
                    orig_currency = item.get("total_currency", "USD")

                    fx_rate = _get_fx_rate_to_inr(orig_currency)
                    if fx_rate:
                        price_inr = float(round(orig_total * fx_rate, 2))
                        base_inr = float(round(orig_base * fx_rate, 2))
                        tax_inr = float(round(orig_tax * fx_rate, 2))
                        display_currency = "INR"
                    else:
                        price_inr = orig_total
                        base_inr = orig_base
                        tax_inr = orig_tax
                        display_currency = orig_currency

                    owner = item.get("owner", {})
                    carrier_name = owner.get("name", "Unknown Airline")
                    carrier_iata = owner.get("iata_code", "XX")

                    slices_resp = item.get("slices", [])
                    if not slices_resp:
                        continue
                    first_slice = slices_resp[0]
                    dur_min = _parse_iso_duration(first_slice.get("duration", "PT0M"))
                    segments = first_slice.get("segments", [])
                    if not segments:
                        continue
                    stops = max(0, len(segments) - 1)
                    stop_codes = [s.get("destination", {}).get("iata_code") for s in segments[:-1] if s.get("destination", {}).get("iataCode") or s.get("destination", {}).get("iata_code")]

                    parsed_segments: List[FlightSegment] = []
                    for seg in segments:
                        op_carrier = seg.get("operating_carrier", {}) or seg.get("marketing_carrier", {})
                        seg_code = op_carrier.get("iata_code", carrier_iata)
                        seg_name = op_carrier.get("name", carrier_name)
                        seg_num = f"{seg_code}-{seg.get('operating_carrier_flight_number') or seg.get('marketing_carrier_flight_number') or ''}"
                        seg_dur = _parse_iso_duration(seg.get("duration", "PT0M"))
                        ac_name = (seg.get("aircraft") or {}).get("name", "Commercial Aircraft")
                        seg_orig = seg.get("origin", {})
                        seg_dest = seg.get("destination", {})

                        parsed_segments.append(
                            FlightSegment(
                                airline=seg_name,
                                airline_code=seg_code,
                                airline_logo=op_carrier.get("logo_symbol_url") or f"https://images.kiwi.com/airlines/64/{seg_code}.png",
                                flight_number=seg_num,
                                departure_airport=seg_orig.get("iata_code", origin.iata_code),
                                departure_airport_name=seg_orig.get("name", origin.name),
                                departure_city=seg_orig.get("city_name", origin.city),
                                departure_time=seg.get("departing_at", ""),
                                arrival_airport=seg_dest.get("iata_code", destination.iata_code),
                                arrival_airport_name=seg_dest.get("name", destination.name),
                                arrival_city=seg_dest.get("city_name", destination.city),
                                arrival_time=seg.get("arriving_at", ""),
                                duration_minutes=seg_dur,
                                duration_formatted=_format_duration(seg_dur),
                                aircraft=ac_name
                            )
                        )

                    first_seg = segments[0]
                    last_seg = segments[-1]
                    flight_num = f"{carrier_iata}-{first_seg.get('operating_carrier_flight_number') or first_seg.get('marketing_carrier_flight_number') or '101'}"

                    # Parse real baggage from segment passenger info
                    baggage_details = "Cabin bag included (checked bag depends on fare)"
                    baggage_included = False
                    seg_pax = first_seg.get("passengers", [])
                    if seg_pax:
                        bags = seg_pax[0].get("baggages", [])
                        checked_bags = [b for b in bags if b.get("type") == "checked"]
                        carry_on = [b for b in bags if b.get("type") == "carry_on"]
                        parts = []
                        if checked_bags:
                            qty = sum(int(b.get("quantity", 0)) for b in checked_bags)
                            if qty > 0:
                                baggage_included = True
                                parts.append(f"{qty} checked bag(s)")
                        if carry_on:
                            cqty = sum(int(b.get("quantity", 0)) for b in carry_on)
                            if cqty > 0:
                                parts.append(f"{cqty} cabin bag(s)")
                        if parts:
                            baggage_details = ", ".join(parts) + " included"

                    refund_cond = item.get("conditions", {}).get("refund_before_departure", {})
                    is_refundable = bool(refund_cond and refund_cond.get("allowed"))
                    refund_text = (
                        f"Refundable (Penalty: {refund_cond.get('penalty_currency', '')} {refund_cond.get('penalty_amount', '0')})"
                        if is_refundable
                        else "Non-refundable per Duffel fare conditions"
                    )

                    p_offers, _, _, _, _ = build_same_flight_provider_offers(
                        flight_number=flight_num,
                        airline_name=carrier_name,
                        airline_code=carrier_iata,
                        origin_iata=origin.iata_code,
                        destination_iata=destination.iata_code,
                        departure_date_str=departure_date.isoformat(),
                        base_payable_price=price_inr,
                        passengers=max(1, adults) + children + infants,
                        cabin_class=cabin_class,
                        baggage_info=baggage_details,
                        api_source=f"Duffel NDC API (Offer {raw_id})"
                    )
                    if p_offers:
                        p_offers[0].provider_id = "duffel"
                        p_offers[0].provider_name = f"Duffel NDC ({carrier_name})"
                        p_offers[0].provider_type = "gds"
                        p_offers[0].base_fare = base_inr
                        p_offers[0].taxes_and_fees = tax_inr
                        p_offers[0].total_price = price_inr
                        p_offers[0].currency = display_currency
                        p_offers[0].api_source = f"Duffel API v2 ({raw_id})"
                        p_offers[0].last_verified_at = retrieved_at
                        p_offers[0].offer_expiry = item.get("expires_at")
                        p_offers[0].refund_policy = refund_text
                        p_offers[0].status_message = (
                            f"Live Duffel NDC offer ({orig_currency} {orig_total:.2f})"
                            if orig_currency != display_currency
                            else f"Live Duffel NDC offer ({raw_id})"
                        )

                    offers.append(FlightOffer(
                        id=offer_id,
                        provider="Duffel Live Flight API",
                        is_demo=False,
                        airline_name=carrier_name,
                        airline_code=carrier_iata,
                        airline_logo=owner.get("logo_symbol_url") or f"https://images.kiwi.com/airlines/64/{carrier_iata}.png",
                        flight_number=flight_num,
                        origin_iata=origin.iata_code,
                        origin_city=origin.city,
                        origin_name=origin.name,
                        destination_iata=destination.iata_code,
                        destination_city=destination.city,
                        destination_name=destination.name,
                        departure_time=first_seg.get("departing_at", ""),
                        arrival_time=last_seg.get("arriving_at", ""),
                        duration_minutes=dur_min,
                        duration_formatted=_format_duration(dur_min),
                        stops=stops,
                        stop_airports=stop_codes,
                        price=price_inr,
                        currency=display_currency,
                        cabin_class=cabin_class,
                        baggage_included=baggage_included,
                        baggage_details=baggage_details,
                        booking_url=p_offers[0].booking_url if p_offers else None,
                        segments=parsed_segments,
                        provider_offers=p_offers,
                        cheapest_provider=p_offers[0].provider_name if p_offers else "Duffel NDC",
                        cheapest_provider_price=price_inr,
                        highest_provider_price=price_inr,
                        max_savings=0.0,
                        is_live_verified=True,
                        last_verified_at=retrieved_at,
                        refundable=is_refundable,
                        refundable_details=refund_text
                    ))
        except Exception as e:
            logger.error(f"Error querying Duffel API: {e}")

        return offers

    def revalidate_offer(
        self,
        offer_id: str,
        expected_price: Optional[float] = None
    ) -> dict:
        """
        Recheck Duffel Offer API (GET /air/offers/{id}) to guarantee fare and expiry.
        """
        if not self.is_configured():
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Duffel API token not configured.",
                "message": "Cannot revalidate: Duffel credentials are missing."
            }

        duffel_id = offer_id.replace("duffel-", "", 1)
        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.get(f"{self.base_url}/air/offers/{duffel_id}", headers=self._headers())
            if res.status_code != 200:
                return {
                    "is_valid": False,
                    "price_changed": False,
                    "confirmed_price": 0.0,
                    "seats_available": 0,
                    "fare_rules": f"Duffel offer expired or unavailable ({res.status_code}).",
                    "message": "Offer expired from Duffel. Please refresh your flight search."
                }
            data = res.json().get("data", {})
            orig_total = float(data.get("total_amount", "0.0"))
            orig_curr = data.get("total_currency", "USD")
            fx = _get_fx_rate_to_inr(orig_curr)
            confirmed_price = float(round(orig_total * fx, 2)) if fx else orig_total
            price_changed = expected_price is not None and abs(confirmed_price - expected_price) > 1.0
            return {
                "is_valid": True,
                "price_changed": price_changed,
                "confirmed_price": confirmed_price,
                "seats_available": 4,
                "fare_rules": f"Duffel live offer {duffel_id} valid until {data.get('expires_at', 'N/A')}.",
                "message": (
                    f"Live fare updated by Duffel to {confirmed_price}."
                    if price_changed
                    else f"Live Duffel offer verified ({orig_curr} {orig_total:.2f})."
                )
            }
        except Exception as e:
            logger.error(f"Duffel revalidation failed: {e}")
            return {
                "is_valid": False,
                "price_changed": False,
                "confirmed_price": 0.0,
                "seats_available": 0,
                "fare_rules": "Duffel API error.",
                "message": f"Revalidation error: {str(e)}"
            }
