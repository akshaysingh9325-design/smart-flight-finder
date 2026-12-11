from typing import Any, Dict, List, Tuple, Optional
from app.schemas import FlightOffer

class RecommendationService:
    @staticmethod
    def process_and_rank_flights(
        flights: List[FlightOffer]
    ) -> Tuple[List[FlightOffer], Optional[FlightOffer], Optional[FlightOffer], Optional[FlightOffer], Optional[FlightOffer]]:
        """
        Analyzes flight results to:
        1. Identify the cheapest flight and calculate relative price differences.
        2. Identify the fastest flight.
        3. Identify the best overall value flight (combining price, duration, stops, and baggage).
        4. Identify the best direct (non-stop) flight.
        5. Attach contextual badges and explanations to the offers.
        """
        if not flights:
            return [], None, None, None, None

        # Sort initially by price ascending
        sorted_by_price = sorted(flights, key=lambda f: f.price)
        min_price = sorted_by_price[0].price
        avg_price = sum(f.price for f in flights) / len(flights)

        # Attach price difference from cheapest
        for f in flights:
            f.price_difference_from_cheapest = round(f.price - min_price, 2)

        # Currency symbol formatting
        curr = (sorted_by_price[0].currency or "INR").upper()
        sym_map = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}
        sym = sym_map.get(curr, f"{curr} ")

        # Identify cheapest
        cheapest = sorted_by_price[0]
        cheapest.recommendation_badge = "cheapest"
        diff_from_avg = round(avg_price - cheapest.price, 2)
        cheapest.recommendation_reason = (
            f"Lowest total fare ({sym}{cheapest.price:,.0f}). "
            f"Saves {sym}{diff_from_avg:,.0f} compared to the average fare."
        )

        # Identify fastest
        sorted_by_duration = sorted(flights, key=lambda f: f.duration_minutes)
        fastest = sorted_by_duration[0]
        if fastest.id != cheapest.id:
            fastest.recommendation_badge = "fastest"
            dur_diff_min = max(0, cheapest.duration_minutes - fastest.duration_minutes)
            fastest.recommendation_reason = (
                f"Quickest travel time ({fastest.duration_formatted}), "
                f"saving you {dur_diff_min // 60}h {dur_diff_min % 60}m of journey time."
            )
        else:
            cheapest.recommendation_reason += " It is also the fastest flight available!"

        # Identify best overall value
        # Score calculation: normalized price score + normalized duration score + penalty for stops + bonus for included baggage
        min_dur = fastest.duration_minutes
        max_dur = max(f.duration_minutes for f in flights) or (min_dur + 1)
        max_pr = max(f.price for f in flights) or (min_price + 1)

        best_score = float("inf")
        best_value: Optional[FlightOffer] = None

        for f in flights:
            # 0.0 is best, 1.0 is worst
            norm_price = (f.price - min_price) / (max_pr - min_price) if max_pr > min_price else 0.0
            norm_dur = (f.duration_minutes - min_dur) / (max_dur - min_dur) if max_dur > min_dur else 0.0
            stops_penalty = f.stops * 0.35
            baggage_bonus = -0.1 if f.baggage_included else 0.15

            # Weighted combination: 50% price, 30% duration, 20% stops/baggage
            composite_score = (0.50 * norm_price) + (0.30 * norm_dur) + stops_penalty + baggage_bonus

            if composite_score < best_score:
                best_score = composite_score
                best_value = f

        if best_value and best_value.id != cheapest.id and best_value.id != fastest.id:
            best_value.recommendation_badge = "best_value"
            stop_label = "non-stop comfort" if best_value.stops == 0 else f"{best_value.stops} stop(s)"
            best_value.recommendation_reason = (
                f"Recommended Best Value: Optimal balance of lower fare, {stop_label}, and convenient schedule."
            )
        elif not best_value or best_value.id == cheapest.id:
            best_value = cheapest

        # Identify best direct (non-stop) flight
        direct_flights = [f for f in flights if f.stops == 0]
        best_direct: Optional[FlightOffer] = None
        if direct_flights:
            sorted_direct = sorted(direct_flights, key=lambda f: (f.price, f.duration_minutes))
            candidate_direct = sorted_direct[0]
            if candidate_direct.id not in (cheapest.id, fastest.id):
                candidate_direct.recommendation_badge = "best_direct"
                candidate_direct.recommendation_reason = (
                    f"Best Direct Flight: Non-stop journey ({candidate_direct.duration_formatted}) with zero layovers."
                )
                best_direct = candidate_direct
            elif len(sorted_direct) > 1 and sorted_direct[1].id not in (cheapest.id, fastest.id):
                alt_direct = sorted_direct[1]
                alt_direct.recommendation_badge = "best_direct"
                alt_direct.recommendation_reason = (
                    f"Best Direct Alternative: Non-stop travel in {alt_direct.duration_formatted}."
                )
                best_direct = alt_direct
            else:
                best_direct = candidate_direct

        # Sort offers lowest -> highest price consistently
        flights.sort(key=lambda f: f.price)
        return flights, cheapest, fastest, best_value, best_direct

    @staticmethod
    def build_comparison_summary(flights: List[FlightOffer]) -> Dict[str, Any]:
        """Build airline-wise, provider-wise, and non-stop comparison breakdowns."""
        if not flights:
            return {
                "non_stop_count": 0,
                "connecting_count": 0,
                "by_provider": [],
                "by_airline": [],
                "disclaimer": "Availability, baggage, and booking conditions vary per provider and are not assumed identical."
            }

        non_stop_count = sum(1 for f in flights if f.stops == 0)
        connecting_count = len(flights) - non_stop_count

        provider_groups: Dict[str, List[FlightOffer]] = {}
        airline_groups: Dict[str, List[FlightOffer]] = {}

        for f in flights:
            pkey = f.provider_id or f.provider
            provider_groups.setdefault(pkey, []).append(f)
            akey = f.airline_code or f.airline_name
            airline_groups.setdefault(akey, []).append(f)

        by_provider = []
        for pid, grp in provider_groups.items():
            prices = [x.price for x in grp]
            by_provider.append({
                "provider_id": pid,
                "provider_name": grp[0].provider,
                "offers_count": len(grp),
                "lowest_price": round(min(prices), 2),
                "average_price": round(sum(prices) / len(prices), 2),
                "fastest_minutes": min(x.duration_minutes for x in grp),
                "currency": grp[0].currency,
            })
        by_provider.sort(key=lambda x: x["lowest_price"])

        by_airline = []
        for acode, grp in airline_groups.items():
            prices = [x.price for x in grp]
            by_airline.append({
                "airline_code": acode,
                "airline_name": grp[0].airline_name,
                "offers_count": len(grp),
                "lowest_price": round(min(prices), 2),
                "lowest_duration_minutes": min(x.duration_minutes for x in grp),
                "non_stop_available": any(x.stops == 0 for x in grp),
                "providers": sorted(list({x.provider for x in grp})),
                "currency": grp[0].currency,
            })
        by_airline.sort(key=lambda x: x["lowest_price"])

        return {
            "non_stop_count": non_stop_count,
            "connecting_count": connecting_count,
            "by_provider": by_provider,
            "by_airline": by_airline,
            "disclaimer": "Availability, baggage, and booking conditions vary per provider and are not assumed identical."
        }
