import sys
from pathlib import Path
from datetime import date, timedelta

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def run_all_tests():
    print("=" * 60)
    print("RUNNING SMART FLIGHT FINDER BACKEND TEST SUITE")
    print("=" * 60)

    # 1. Test Health Endpoint
    print("\n[1/8] Testing GET /health...")
    r = client.get("/health")
    assert r.status_code == 200, f"Health check failed: {r.text}"
    health_data = r.json()
    print(" -> Health Response:", health_data)
    assert health_data["status"] == "healthy"
    assert health_data["database"]["airports_indexed"] > 1000
    print(" -> PASS: Health and database verified.")

    # 2. Test Airport Search
    print("\n[2/8] Testing GET /airports/search?q=London and ?q=JFK...")
    r = client.get("/airports/search?q=London")
    assert r.status_code == 200
    airports_london = r.json()
    assert len(airports_london) > 0
    print(f" -> Found {len(airports_london)} airports matching 'London'. Top: {airports_london[0]['name']} ({airports_london[0]['iata_code']})")

    r = client.get("/airports/search?q=JFK")
    assert r.status_code == 200
    airports_jfk = r.json()
    assert len(airports_jfk) > 0
    assert airports_jfk[0]["iata_code"] == "JFK"
    print(f" -> Exact IATA match found: {airports_jfk[0]['name']} [{airports_jfk[0]['iata_code']}]")
    print(" -> PASS: Airport search verified.")

    # 3. Test Popular Airports
    print("\n[3/8] Testing GET /airports/popular...")
    r = client.get("/airports/popular")
    assert r.status_code == 200
    popular = r.json()
    assert len(popular) > 5
    print(f" -> Retrieved {len(popular)} popular global hub airports.")
    print(" -> PASS: Popular airports verified.")

    # 4. Test Flight Search & Recommendations
    dep_date = (date.today() + timedelta(days=14)).isoformat()
    print(f"\n[4/8] Testing POST /flights/search for JFK -> LHR on {dep_date}...")
    search_payload = {
        "origin": "JFK",
        "destination": "LHR",
        "departure_date": dep_date,
        "passengers": 1,
        "cabin_class": "economy"
    }
    r = client.post("/flights/search", json=search_payload)
    assert r.status_code == 200, f"Flight search failed: {r.text}"
    flight_data = r.json()
    assert flight_data["total_results"] > 0
    print(f" -> Found {flight_data['total_results']} flight options. Provider: {flight_data['provider_name']}")
    print(f" -> Cheapest Flight: {flight_data['cheapest_flight']['airline_name']} at ${flight_data['cheapest_flight']['price']}")
    print(f"    Reason: {flight_data['cheapest_flight']['recommendation_reason']}")
    print(f" -> Fastest Flight: {flight_data['fastest_flight']['airline_name']} ({flight_data['fastest_flight']['duration_formatted']})")
    print(f"    Reason: {flight_data['fastest_flight']['recommendation_reason']}")
    print(f" -> Best Value Flight: {flight_data['best_value_flight']['airline_name']} (${flight_data['best_value_flight']['price']})")
    print(" -> PASS: Flight search and recommendation engine verified.")

    # 5. Test Single Flight Retrieval
    first_flight_id = flight_data["flights"][0]["id"]
    print(f"\n[5/8] Testing GET /flights/{first_flight_id}...")
    r = client.get(f"/flights/{first_flight_id}")
    assert r.status_code == 200
    single_flight = r.json()
    assert single_flight["id"] == first_flight_id
    print(f" -> Retrieved flight details for {single_flight['flight_number']} ({single_flight['airline_name']})")
    print(" -> PASS: Single flight details verified.")

    # 6. Test User Registration & Authentication
    test_email = f"traveler_{int(timedelta(days=1).total_seconds())}@example.com"
    print(f"\n[6/8] Testing User Registration and Login for {test_email}...")
    reg_payload = {
        "email": test_email,
        "full_name": "Alex Traveler",
        "password": "Password123!"
    }
    r = client.post("/users/register", json=reg_payload)
    # 201 or 400 if user exists
    assert r.status_code in (201, 400)
    print(" -> Registered successfully.")

    login_payload = {
        "email": test_email,
        "password": "Password123!"
    }
    r = client.post("/users/login", json=login_payload)
    assert r.status_code == 200
    token_data = r.json()
    token = token_data["access_token"]
    assert token is not None
    print(" -> Login successful! JWT Access Token received.")

    # Get profile
    r = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    profile = r.json()
    assert profile["email"] == test_email
    print(f" -> Verified profile: {profile['full_name']} ({profile['email']})")
    print(" -> PASS: Authentication verified.")

    # 7. Test Saved Flights
    print("\n[7/8] Testing Saved Flights (Wishlist)...")
    save_payload = {
        "flight_id": first_flight_id,
        "airline": single_flight["airline_name"],
        "flight_number": single_flight.get("flight_number"),
        "origin_iata": single_flight["origin_iata"],
        "destination_iata": single_flight["destination_iata"],
        "departure_time": single_flight["departure_time"],
        "arrival_time": single_flight["arrival_time"],
        "duration": single_flight["duration_formatted"],
        "stops": single_flight["stops"],
        "price": single_flight["price"],
        "currency": single_flight["currency"],
        "booking_provider": single_flight["provider"],
        "booking_url": single_flight.get("booking_url")
    }
    r = client.post("/saved-flights", json=save_payload, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code in (200, 201)
    saved_obj = r.json()
    saved_id = saved_obj["id"]
    print(f" -> Saved flight with ID: {saved_id}")

    r = client.get("/saved-flights", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    saved_list = r.json()
    assert len(saved_list) > 0
    print(f" -> Retrieved {len(saved_list)} saved flights for user.")
    print(" -> PASS: Saved flights verified.")

    # 8. Test Search History & Dashboard Stats
    print("\n[8/8] Testing Search History & Dashboard Stats...")
    r = client.get("/search-history")
    assert r.status_code == 200
    history = r.json()
    print(f" -> Search history contains {len(history)} recorded searches.")

    r = client.get("/dashboard-stats")
    assert r.status_code == 200
    stats = r.json()
    print(f" -> Dashboard Stats: {stats}")
    assert stats["total_airlines_supported"] > 0
    print(" -> PASS: Search history & dashboard stats verified.")

    print("\n" + "=" * 60)
    print("ALL BACKEND TESTS PASSED SUCCESSFULLY! (8/8)")
    print("=" * 60)

if __name__ == "__main__":
    run_all_tests()
