import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date
from typing import Any, Optional, Dict, List
from sqlalchemy.orm import Session
from app.config import settings
from app.models.airport import Airport
from app.models.search_history import SearchHistory
from app.models.flight_offer import (
    FlightSearch,
    FlightOfferRecord,
    FareProvider,
    ProviderPriceRecord,
    FarePriceHistory
)
from app.schemas import (
    FlightSearchRequest,
    FlightSearchResponse,
    CheapestFlightResponse,
    AirportResponse,
    FlightOffer,
    RevalidateRequest,
    RevalidateResponse,
    ApiProviderStatus,
    ApiStatusResponse
)
from app.services.airport_service import AirportService
from app.services.recommendation_service import RecommendationService
from app.services.providers.live_market_provider import LiveMarketFlightProvider
from app.services.serpapi_service import SerpApiFlightProvider
from app.services.providers.duffel_provider import DuffelFlightProvider
from app.services.amadeus_service import AmadeusFlightProvider

logger = logging.getLogger("smart_flight_finder.flights")

# In-memory store for recently searched flight offers so GET /flights/{flight_id} can look them up
_recent_flight_cache: Dict[str, FlightOffer] = {}


def build_official_search_links(
    origin_iata: str,
    destination_iata: str,
    departure_date: date,
    return_date: Optional[date] = None,
    passengers: int = 1,
    cabin_class: str = "economy",
    adults: int = 1,
    children: int = 0,
    infants: int = 0,
    is_intl: bool = False
) -> List[Dict[str, str]]:
    """Generate direct pre-filled search links to official airline & OTA portals."""
    dep_iso = departure_date.isoformat()
    date_ddmmyyyy = departure_date.strftime("%d%m%Y")
    date_yyyymmdd = departure_date.strftime("%Y%m%d")
    date_yymmdd = departure_date.strftime("%y%m%d")
    date_slash = departure_date.strftime("%d/%m/%Y")

    total_adults = max(1, passengers if (adults == 1 and passengers > 1) else (adults or passengers))
    cabin_lower = (cabin_class or "economy").lower()
    cabin_char = cabin_lower[0]
    cleartrip_cabin_map = {
        "economy": "Economy",
        "premium_economy": "Premium Economy",
        "business": "Business",
        "first": "First",
    }
    goibibo_cabin_map = {"economy": "E", "premium_economy": "W", "business": "B", "first": "F"}
    skyscanner_cabin_map = {
        "economy": "economy",
        "premium_economy": "premiumeconomy",
        "business": "business",
        "first": "first",
    }

    # Optional return date segments
    google_query = f"Flights from {origin_iata} to {destination_iata} on {dep_iso}"
    ixigo_ret = f"&returnDate={return_date.strftime('%d%m%Y')}" if return_date else ""
    cleartrip_ret = f"&return_date={return_date.strftime('%d/%m/%Y')}" if return_date else ""
    if return_date:
        google_query += f" returning {return_date.isoformat()}"
        mmt_itinerary = f"{origin_iata}-{destination_iata}-{date_slash}_{destination_iata}-{origin_iata}-{return_date.strftime('%d/%m/%Y')}"
        mmt_trip = "R"
        goibibo_ret = return_date.strftime("%Y%m%d")
        skyscanner_path = f"{origin_iata.lower()}/{destination_iata.lower()}/{date_yymmdd}/{return_date.strftime('%y%m%d')}/"
        kayak_path = f"{origin_iata}-{destination_iata}/{dep_iso}/{return_date.isoformat()}/{total_adults}adults"
    else:
        mmt_itinerary = f"{origin_iata}-{destination_iata}-{date_slash}"
        mmt_trip = "O"
        goibibo_ret = ""
        skyscanner_path = f"{origin_iata.lower()}/{destination_iata.lower()}/{date_yymmdd}/"
        kayak_path = f"{origin_iata}-{destination_iata}/{dep_iso}/{total_adults}adults"

    return [
        {
            "name": "Google Flights",
            "type": "External Website (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.google.com/travel/flights?q={google_query.replace(' ', '+')}"
        },
        {
            "name": "Ixigo",
            "type": "External OTA (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.ixigo.com/search/result/flight?from={origin_iata}&to={destination_iata}&date={date_ddmmyyyy}{ixigo_ret}&adults={total_adults}&children={children}&infants={infants}&class={cabin_char}"
        },
        {
            "name": "Cleartrip",
            "type": "External OTA (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.cleartrip.com/flights/results?from={origin_iata}&to={destination_iata}&depart_date={date_slash}{cleartrip_ret}&adults={total_adults}&childs={children}&infants={infants}&class={cleartrip_cabin_map.get(cabin_lower, 'Economy')}"
        },
        {
            "name": "MakeMyTrip",
            "type": "External OTA (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.makemytrip.com/flight/search?itinerary={mmt_itinerary}&tripType={mmt_trip}&paxType=A-{total_adults}_C-{children}_I-{infants}&intl={'true' if is_intl else 'false'}&cabinClass={cabin_lower.upper()}"
        },
        {
            "name": "Goibibo",
            "type": "External OTA (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.goibibo.com/flights/air-{origin_iata}-{destination_iata}-{date_yyyymmdd}-{goibibo_ret}--{total_adults}-{children}-{infants}-{goibibo_cabin_map.get(cabin_lower, 'E')}/"
        },
        {
            "name": "Skyscanner",
            "type": "External Metasearch (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.skyscanner.co.in/transport/flights/{skyscanner_path}?adults={total_adults}&cabinclass={skyscanner_cabin_map.get(cabin_lower, 'economy')}"
        },
        {
            "name": "Kayak",
            "type": "External Metasearch (Manual Check — Auto-filled)",
            "auto_filled": "true",
            "url": f"https://www.kayak.co.in/flights/{kayak_path}"
        },
        {
            "name": "EaseMyTrip",
            "type": "External OTA (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.easemytrip.com/flights.html"
        },
        {
            "name": "Yatra",
            "type": "External OTA (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.yatra.com/flights"
        },
        {
            "name": "IndiGo Official",
            "type": "Airline Direct (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.goindigo.in/"
        },
        {
            "name": "Air India Official",
            "type": "Airline Direct (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.airindia.com/"
        },
        {
            "name": "Akasa Air Official",
            "type": "Airline Direct (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.akasaair.com/"
        },
        {
            "name": "SpiceJet Official",
            "type": "Airline Direct (Manual Check — Copy Route)",
            "auto_filled": "false",
            "url": "https://www.spicejet.com/"
        }
    ]


class FlightService:
    def __init__(self):
        self.market_provider = LiveMarketFlightProvider()
        self.serpapi_provider = SerpApiFlightProvider()
        self.duffel_provider = DuffelFlightProvider()
        self.amadeus_provider = AmadeusFlightProvider()

    def _resolve_target_providers(self, selected_provider: str):
        mode = (selected_provider or settings.FLIGHT_API_PROVIDER or "both").lower().strip()
        if mode in ("both", "auto"):
            return [("serpapi", self.serpapi_provider), ("amadeus", self.amadeus_provider)]
        if mode == "serpapi":
            return [("serpapi", self.serpapi_provider)]
        if mode == "amadeus":
            return [("amadeus", self.amadeus_provider)]
        if mode == "duffel":
            return [("duffel", self.duffel_provider)]
        raise ValueError(f"Unsupported provider '{selected_provider}'. Choose 'both', 'serpapi', or 'amadeus'.")

    def resolve_airport(self, db: Session, query_or_code: str) -> Optional[Airport]:
        clean = query_or_code.strip()
        if len(clean) == 3:
            airport = AirportService.get_by_iata(db, clean)
            if airport:
                return airport
        matches = AirportService.search_airports(db, clean, limit=1)
        if matches:
            return matches[0]
        return None

    def search_and_compare(
        self,
        db: Session,
        request: FlightSearchRequest,
        user_id: Optional[int] = None
    ) -> FlightSearchResponse:
        origin_airport = self.resolve_airport(db, request.origin)
        if not origin_airport:
            raise ValueError(f"Origin airport '{request.origin}' could not be identified. Please select a valid airport or 3-letter IATA code.")

        destination_airport = self.resolve_airport(db, request.destination)
        if not destination_airport:
            raise ValueError(f"Destination airport '{request.destination}' could not be identified. Please select a valid airport or 3-letter IATA code.")

        if origin_airport.iata_code == destination_airport.iata_code:
            raise ValueError("Origin and destination airports cannot be identical.")

        settings.reload_env()
        target_currency = (request.currency or "INR").strip().upper()
        selected_provider = (request.provider or settings.FLIGHT_API_PROVIDER or "both").lower().strip()
        retrieved_at_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        is_intl = (origin_airport.country or "").strip().lower() != (destination_airport.country or "").strip().lower()
        official_links = build_official_search_links(
            origin_iata=origin_airport.iata_code,
            destination_iata=destination_airport.iata_code,
            departure_date=request.departure_date,
            return_date=request.return_date,
            passengers=request.passengers,
            cabin_class=request.cabin_class,
            adults=request.adults,
            children=request.children,
            infants=request.infants,
            is_intl=is_intl
        )

        # Explicit Demo Mode path (never entered silently)
        if request.use_demo or selected_provider == "demo":
            raw_offers = self.market_provider.search_flights(
                origin=origin_airport,
                destination=destination_airport,
                departure_date=request.departure_date,
                return_date=request.return_date,
                passengers=request.passengers,
                cabin_class=request.cabin_class,
                adults=request.adults,
                children=request.children,
                infants=request.infants
            )
            processed_flights, cheapest, fastest, best_value, best_direct = RecommendationService.process_and_rank_flights(raw_offers)
            for f in processed_flights:
                _recent_flight_cache[f.id] = f
            return FlightSearchResponse(
                origin=AirportResponse.from_orm(origin_airport),
                destination=AirportResponse.from_orm(destination_airport),
                trip_type="return" if request.return_date else "one_way",
                departure_date=request.departure_date.isoformat(),
                return_date=request.return_date.isoformat() if request.return_date else None,
                passengers=request.passengers,
                cabin_class=request.cabin_class,
                currency=target_currency,
                selected_provider="demo",
                is_demo_data=True,
                live_api_configured=False,
                api_status_code="DEMO_MODE",
                provider_name=self.market_provider.name,
                status_message="DEMO MODE ACTIVE: Showing simulated sample schedules and estimated prices for preview only — NOT real airline fares.",
                retrieved_at=retrieved_at_str,
                provider_results={"demo": {"provider_id": "demo", "provider_name": self.market_provider.name, "configured": True, "ok": True, "status_code": "DEMO_MODE", "offers_count": len(processed_flights), "error": None}},
                comparison_summary=RecommendationService.build_comparison_summary(processed_flights),
                official_search_links=official_links,
                total_results=len(processed_flights),
                cheapest_flight=cheapest,
                fastest_flight=fastest,
                best_value_flight=best_value,
                best_direct_flight=best_direct,
                flights=processed_flights
            )

        targets = self._resolve_target_providers(selected_provider)

        def _query_one(pid: str, prov) -> Dict[str, Any]:
            if not prov.is_configured():
                return {
                    "provider_id": pid,
                    "provider_name": prov.name,
                    "configured": False,
                    "ok": False,
                    "status_code": "API_KEY_MISSING",
                    "offers": [],
                    "offers_count": 0,
                    "error": f"{prov.name} credentials are not configured in backend/.env.",
                }
            try:
                kwargs = dict(
                    origin=origin_airport,
                    destination=destination_airport,
                    departure_date=request.departure_date,
                    return_date=request.return_date,
                    passengers=request.passengers,
                    cabin_class=request.cabin_class,
                    adults=request.adults,
                    children=request.children,
                    infants=request.infants,
                )
                if pid in ("serpapi", "amadeus"):
                    kwargs["currency"] = target_currency
                found = prov.search_flights(**kwargs)
                code = getattr(prov, "last_status_code", None) or ("SEARCH_SUCCESSFUL" if found else "NO_OFFERS_RETURNED")
                err = getattr(prov, "last_error", None)
                return {
                    "provider_id": pid,
                    "provider_name": prov.name,
                    "configured": True,
                    "ok": code in ("SEARCH_SUCCESSFUL", "NO_OFFERS_RETURNED"),
                    "status_code": code,
                    "offers": found,
                    "offers_count": len(found),
                    "error": err,
                }
            except Exception as exc:
                return {
                    "provider_id": pid,
                    "provider_name": prov.name,
                    "configured": True,
                    "ok": False,
                    "status_code": "API_TEMPORARILY_UNAVAILABLE",
                    "offers": [],
                    "offers_count": 0,
                    "error": f"{prov.name} failed ({type(exc).__name__}).",
                }

        provider_results: Dict[str, Dict[str, Any]] = {}
        raw_offers: List[FlightOffer] = []

        with ThreadPoolExecutor(max_workers=len(targets)) as pool:
            futures = [pool.submit(_query_one, pid, prov) for pid, prov in targets]
            for fut in futures:
                outcome = fut.result()
                pid = outcome["provider_id"]
                raw_offers.extend(outcome["offers"])
                provider_results[pid] = {k: v for k, v in outcome.items() if k != "offers"}

        any_configured = any(r["configured"] for r in provider_results.values())
        succeeding_names = [r["provider_name"] for r in provider_results.values() if r["ok"] and r["offers_count"] > 0]
        provider_name = " + ".join(succeeding_names) if succeeding_names else " + ".join(r["provider_name"] for r in provider_results.values())
        is_demo = False
        live_configured = any_configured

        if not raw_offers:
            codes = [r["status_code"] for r in provider_results.values()]
            if any(r["ok"] and r["status_code"] == "NO_OFFERS_RETURNED" for r in provider_results.values()):
                overall_code = "NO_OFFERS_RETURNED"
            elif "NO_OFFERS_RETURNED" in codes and not any(c in ("API_QUOTA_EXCEEDED", "INVALID_CONFIGURATION", "API_TEMPORARILY_UNAVAILABLE") for c in codes):
                overall_code = "NO_OFFERS_RETURNED"
            elif not any_configured:
                overall_code = "API_KEY_MISSING"
            elif "API_QUOTA_EXCEEDED" in codes:
                overall_code = "API_QUOTA_EXCEEDED"
            elif "INVALID_CONFIGURATION" in codes:
                overall_code = "INVALID_CONFIGURATION"
            else:
                overall_code = "API_TEMPORARILY_UNAVAILABLE"

            err_parts = [f"{r['provider_name']}: {r['error']}" for r in provider_results.values() if r.get("error")]
            msg = (
                " | ".join(err_parts)
                if err_parts
                else f"Connected, but no flight offers were returned for {origin_airport.iata_code} -> {destination_airport.iata_code} on {request.departure_date.isoformat()}."
            )
            alt_suggestions = AirportService.get_city_hub_alternatives(db, origin_airport, destination_airport)
            return FlightSearchResponse(
                origin=AirportResponse.from_orm(origin_airport),
                destination=AirportResponse.from_orm(destination_airport),
                trip_type="return" if request.return_date else "one_way",
                departure_date=request.departure_date.isoformat(),
                return_date=request.return_date.isoformat() if request.return_date else None,
                passengers=request.passengers,
                cabin_class=request.cabin_class,
                currency=target_currency,
                selected_provider=selected_provider,
                is_demo_data=False,
                live_api_configured=any_configured,
                api_status_code=overall_code,
                provider_name=provider_name,
                status_message=msg,
                retrieved_at=retrieved_at_str,
                provider_results=provider_results,
                comparison_summary=RecommendationService.build_comparison_summary([]),
                alternate_suggestions=alt_suggestions,
                official_search_links=official_links,
                total_results=0,
                cheapest_flight=None,
                fastest_flight=None,
                best_value_flight=None,
                best_direct_flight=None,
                flights=[]
            )

        processed_flights, cheapest, fastest, best_value, best_direct = RecommendationService.process_and_rank_flights(raw_offers)
        comparison_summary = RecommendationService.build_comparison_summary(processed_flights)

        for f in processed_flights:
            _recent_flight_cache[f.id] = f

        try:
            now = datetime.utcnow()
            history_entry = SearchHistory(
                user_id=user_id,
                origin_iata=origin_airport.iata_code,
                destination_iata=destination_airport.iata_code,
                origin_city=origin_airport.city,
                destination_city=destination_airport.city,
                departure_date=request.departure_date,
                return_date=request.return_date,
                passengers=request.passengers,
                cabin_class=request.cabin_class,
                real_time=now.strftime("%d %b %Y, %I:%M:%S %p"),
                searched_at=now
            )
            db.add(history_entry)

            flight_search_rec = FlightSearch(
                user_id=user_id,
                origin_iata=origin_airport.iata_code,
                destination_iata=destination_airport.iata_code,
                origin_city=origin_airport.city,
                destination_city=destination_airport.city,
                departure_date=request.departure_date,
                return_date=request.return_date,
                trip_type="return" if request.return_date else "one_way",
                adults=request.adults,
                children=request.children,
                infants=request.infants,
                total_passengers=request.passengers,
                cabin_class=request.cabin_class,
                provider_name=provider_name,
                results_count=len(processed_flights),
                searched_at=now
            )
            db.add(flight_search_rec)
            db.flush()

            for offer in processed_flights[:10]:
                offer_db = FlightOfferRecord(
                    search_id=flight_search_rec.id,
                    offer_id=offer.id,
                    airline_code=offer.airline_code,
                    airline_name=offer.airline_name,
                    flight_number=offer.flight_number or "Scheduled",
                    origin_iata=offer.origin_iata,
                    destination_iata=offer.destination_iata,
                    departure_time=datetime.fromisoformat(offer.departure_time),
                    arrival_time=datetime.fromisoformat(offer.arrival_time),
                    duration_minutes=offer.duration_minutes,
                    stops=offer.stops,
                    cabin_class=offer.cabin_class,
                    base_price=offer.price,
                    currency=offer.currency,
                    baggage_details=offer.baggage_details,
                    is_live_verified=not is_demo,
                    last_verified_at=now
                )
                db.add(offer_db)
                db.flush()

                for p in offer.provider_offers:
                    p_db = ProviderPriceRecord(
                        offer_id=offer_db.id,
                        provider_id=p.provider_id,
                        provider_name=p.provider_name,
                        base_fare=p.base_fare,
                        taxes_and_fees=p.taxes_and_fees,
                        total_price=p.total_price,
                        currency=p.currency,
                        baggage_included=p.baggage_included,
                        refund_policy=p.refund_policy,
                        change_policy=p.change_policy,
                        booking_url=p.booking_url,
                        is_verified=p.is_verified and (not is_demo),
                        last_verified_at=now,
                        api_source=p.api_source,
                        offer_expiry=datetime.fromisoformat(p.offer_expiry.replace("Z", "+00:00")) if p.offer_expiry else None,
                        status=p.status,
                        status_message=p.status_message
                    )
                    db.add(p_db)

                if not is_demo:
                    history_rec = FarePriceHistory(
                        origin_iata=offer.origin_iata,
                        destination_iata=offer.destination_iata,
                        departure_date=request.departure_date,
                        flight_number=offer.flight_number or "Scheduled",
                        airline_code=offer.airline_code,
                        observed_price=offer.price,
                        currency=offer.currency,
                        provider_name=offer.cheapest_provider or provider_name,
                        observed_at=now
                    )
                    db.add(history_rec)

            db.commit()
        except Exception as e:
            logger.warning(f"Could not record database search details: {e}")
            db.rollback()

        partial_notes = [
            f"{r['provider_name']}: {r['error']}"
            for r in provider_results.values()
            if not r["ok"] and r.get("error")
        ]
        status_msg = f"Real-time flight offers retrieved from {provider_name}."
        if partial_notes:
            status_msg += " (" + "; ".join(partial_notes) + ")"

        alt_suggestions = AirportService.get_city_hub_alternatives(db, origin_airport, destination_airport)

        return FlightSearchResponse(
            origin=AirportResponse.from_orm(origin_airport),
            destination=AirportResponse.from_orm(destination_airport),
            trip_type="return" if request.return_date else "one_way",
            departure_date=request.departure_date.isoformat(),
            return_date=request.return_date.isoformat() if request.return_date else None,
            passengers=request.passengers,
            cabin_class=request.cabin_class,
            currency=target_currency,
            selected_provider=selected_provider,
            is_demo_data=is_demo,
            live_api_configured=live_configured,
            api_status_code="SEARCH_SUCCESSFUL",
            provider_name=provider_name,
            status_message=status_msg,
            retrieved_at=retrieved_at_str,
            provider_results=provider_results,
            comparison_summary=comparison_summary,
            alternate_suggestions=alt_suggestions,
            official_search_links=official_links,
            total_results=len(processed_flights),
            cheapest_flight=cheapest,
            fastest_flight=fastest,
            best_value_flight=best_value,
            best_direct_flight=best_direct,
            flights=processed_flights
        )

    def get_cheapest_flight(
        self,
        db: Session,
        request: FlightSearchRequest,
        user_id: Optional[int] = None
    ) -> CheapestFlightResponse:
        search_res = self.search_and_compare(db, request, user_id=user_id)
        return CheapestFlightResponse(
            origin=search_res.origin.iata_code,
            destination=search_res.destination.iata_code,
            departure_date=search_res.departure_date,
            return_date=search_res.return_date,
            provider_name=search_res.provider_name,
            live_api_configured=search_res.live_api_configured,
            is_demo_data=search_res.is_demo_data,
            status_message=search_res.status_message,
            cheapest_flight=search_res.cheapest_flight,
            official_search_links=search_res.official_search_links
        )

    def get_flight_by_id(self, flight_id: str) -> Optional[FlightOffer]:
        return _recent_flight_cache.get(flight_id)

    def revalidate_offer(self, db: Session, req: RevalidateRequest) -> RevalidateResponse:
        offer = _recent_flight_cache.get(req.flight_id)
        now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        if req.flight_id.startswith("serpapi-"):
            res = self.serpapi_provider.revalidate_offer(req.flight_id, req.expected_price)
            return RevalidateResponse(
                is_valid=res["is_valid"],
                price_changed=res["price_changed"],
                original_price=req.expected_price or (offer.price if offer else 0.0),
                confirmed_price=res["confirmed_price"],
                currency=offer.currency if offer else "INR",
                provider_name=self.serpapi_provider.name,
                verified_at=now_str,
                seats_available=res["seats_available"],
                fare_rules=res["fare_rules"],
                message=res["message"],
                flight=offer
            )

        if req.flight_id.startswith("duffel-"):
            res = self.duffel_provider.revalidate_offer(req.flight_id, req.expected_price)
            return RevalidateResponse(
                is_valid=res["is_valid"],
                price_changed=res["price_changed"],
                original_price=req.expected_price or (offer.price if offer else 0.0),
                confirmed_price=res["confirmed_price"],
                currency=offer.currency if offer else "INR",
                provider_name=self.duffel_provider.name,
                verified_at=now_str,
                seats_available=res["seats_available"],
                fare_rules=res["fare_rules"],
                message=res["message"],
                flight=offer
            )

        if req.flight_id.startswith("amadeus-"):
            res = self.amadeus_provider.revalidate_offer(req.flight_id, req.expected_price)
            return RevalidateResponse(
                is_valid=res["is_valid"],
                price_changed=res["price_changed"],
                original_price=req.expected_price or (offer.price if offer else 0.0),
                confirmed_price=res["confirmed_price"],
                currency=offer.currency if offer else "INR",
                provider_name=self.amadeus_provider.name,
                verified_at=now_str,
                seats_available=res["seats_available"],
                fare_rules=res["fare_rules"],
                message=res["message"],
                flight=offer
            )

        if not offer:
            raise ValueError(f"Flight offer '{req.flight_id}' has expired or is invalid. Please refresh search.")

        confirmed_price = offer.price
        provider_name = offer.cheapest_provider or offer.provider
        if req.provider_id and offer.provider_offers:
            matched_p = next((p for p in offer.provider_offers if p.provider_id == req.provider_id), None)
            if matched_p:
                if matched_p.status == "price_unavailable" or matched_p.total_price is None:
                    return RevalidateResponse(
                        is_valid=False,
                        price_changed=False,
                        original_price=req.expected_price or 0.0,
                        confirmed_price=0.0,
                        currency=offer.currency,
                        provider_name=matched_p.provider_name,
                        verified_at=now_str,
                        seats_available=0,
                        fare_rules=f"API connection for {matched_p.provider_name} is unconfigured.",
                        message=f"Live API for {matched_p.provider_name} is unavailable. Visit their official site to confirm.",
                        flight=offer
                    )
                confirmed_price = matched_p.total_price
                provider_name = matched_p.provider_name

        return RevalidateResponse(
            is_valid=True,
            price_changed=False,
            original_price=req.expected_price if req.expected_price is not None else confirmed_price,
            confirmed_price=confirmed_price,
            currency=offer.currency,
            provider_name=provider_name,
            verified_at=now_str,
            seats_available=7,
            fare_rules="DEMO MODE: Simulated check (not connected to a live airline reservation system).",
            message="DEMO MODE: Simulated estimate confirmed for preview.",
            flight=offer
        )

    def get_api_status(self) -> ApiStatusResponse:
        """Read-only verification of backend API keys without ever exposing secret values."""
        settings.reload_env()
        now_str = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        serp_test = self.serpapi_provider.test_connection()
        amadeus_test = self.amadeus_provider.test_connection()

        providers = [
            ApiProviderStatus(
                provider_id="serpapi",
                name=self.serpapi_provider.name,
                is_configured=self.serpapi_provider.is_configured(),
                status=serp_test["status"],
                search_verified=bool(serp_test.get("search_verified", False)),
                last_search_verified_at=serp_test.get("last_search_verified_at"),
                latency_ms=serp_test["latency_ms"],
                environment=serp_test.get("environment"),
                message=serp_test["message"],
            ),
            ApiProviderStatus(
                provider_id="amadeus",
                name=self.amadeus_provider.name,
                is_configured=self.amadeus_provider.is_configured(),
                status=amadeus_test["status"],
                search_verified=bool(amadeus_test.get("search_verified", False)),
                last_search_verified_at=amadeus_test.get("last_search_verified_at"),
                latency_ms=amadeus_test["latency_ms"],
                environment=amadeus_test.get("environment"),
                message=amadeus_test["message"],
            )
        ]

        search_verified_any = any(p.search_verified for p in providers)
        auth_ok_any = serp_test["ok"] or amadeus_test["ok"]
        any_configured = self.serpapi_provider.is_configured() or self.amadeus_provider.is_configured()

        if search_verified_any:
            overall_status = "LIVE_CONNECTED"
            msg = "Authenticated and live flight search verified."
        elif auth_ok_any:
            overall_status = "AUTH_VERIFIED_SEARCH_PENDING"
            msg = "API credentials authenticated, but live flight search has not been verified yet in this session."
        elif any_configured:
            overall_status = "AUTH_ERROR"
            msg = "API credentials found in backend/.env, but authentication failed. Check credentials."
        else:
            overall_status = "AWAITING_CREDENTIALS"
            msg = "No SerpApi or Amadeus credentials configured in backend/.env."

        return ApiStatusResponse(
            configured_mode=settings.FLIGHT_API_PROVIDER,
            is_live_ready=auth_ok_any,
            status=overall_status,
            message=msg,
            providers=providers,
            tested_at=now_str
        )

    def get_fare_providers(self, db: Session) -> List[FareProvider]:
        return db.query(FareProvider).filter_by(is_active=True).all()


flight_service = FlightService()
