"""
Smart Flight Finder - Terminal Flight Search Tool
Search and display flight comparisons directly from the command line!
"""
import sys
from pathlib import Path
from datetime import date, timedelta

# Add backend directory to Python path
backend_dir = Path(__file__).resolve().parent / "backend"
if not backend_dir.exists():
    backend_dir = Path(__file__).resolve().parent.parent / "backend"

sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal
from app.services.flight_service import FlightService
from app.schemas import FlightSearchRequest

def search_and_display(origin_code="DEL", dest_code="BOM"):
    print("=" * 80)
    print(f" ✈️  SMART FLIGHT FINDER — FLIGHT SEARCH: [{origin_code.upper()}] ➔ [{dest_code.upper()}]")
    print("=" * 80)

    db = SessionLocal()
    flight_service = FlightService()

    # Search for flights 7 days from now
    dep_date = date.today() + timedelta(days=7)

    req = FlightSearchRequest(
        origin=origin_code.strip().upper(),
        destination=dest_code.strip().upper(),
        departure_date=dep_date,
        passengers=1,
        cabin_class="economy"
    )

    try:
        res = flight_service.search_and_compare(db, req)
        print(f"\nRoute       : {origin_code.upper()} ➔ {dest_code.upper()}")
        print(f"Date        : {dep_date.strftime('%d %b %Y')} (Economy, 1 Passenger)")
        print(f"Total Found : {res.total_results} flight options\n")

        print("-" * 80)
        print(f"{'AIRLINE':<20} | {'FLIGHT #':<10} | {'DEPARTS':<8} | {'ARRIVES':<8} | {'DURATION':<10} | {'PRICE (INR)':<12}")
        print("-" * 80)

        for f in res.flights:
            dep_t = f.departure_time.split("T")[1][:5]
            arr_t = f.arrival_time.split("T")[1][:5]
            badge = ""
            if f.recommendation_badge == "cheapest":
                badge = " 🏆 (Cheapest)"
            elif f.recommendation_badge == "fastest":
                badge = " ⚡ (Fastest)"
            elif f.recommendation_badge == "best_value":
                badge = " ⭐ (Best Value)"

            price_str = f"₹{f.price:,.0f}{badge}"
            print(f"{f.airline_name:<20} | {f.flight_number or 'Sched':<10} | {dep_t:<8} | {arr_t:<8} | {f.duration_formatted:<10} | {price_str}")

        print("-" * 80)
        if res.cheapest_flight:
            print(f"\n💡 Best Deal Recommendation: {res.cheapest_flight.airline_name} at ₹{res.cheapest_flight.price:,.0f}!")
            print(f"   Reason: {res.cheapest_flight.recommendation_reason}")
        print("=" * 80 + "\n")

    except Exception as e:
        print(f"Search Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    orig = sys.argv[1] if len(sys.argv) > 1 else "DEL"
    dest = sys.argv[2] if len(sys.argv) > 2 else "BOM"
    search_and_display(orig, dest)
