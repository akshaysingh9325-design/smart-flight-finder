import urllib.request
import json

payload = {
    "origin": "DEL",
    "destination": "PNQ",
    "departure_date": "2026-11-26",
    "passengers": 1,
    "cabin_class": "economy"
}

req = urllib.request.Request(
    "http://127.0.0.1:8000/flights/search",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

res = urllib.request.urlopen(req)
data = json.loads(res.read().decode("utf-8"))

spicejet = next((f for f in data["flights"] if "SpiceJet" in f["airline_name"]), None)

print("=" * 60)
print("FLIGHT SEARCH RESULT: DEL -> PNQ (26-Nov-2026)")
print("=" * 60)
if spicejet:
    print(f"Airline: {spicejet['airline_name']}")
    print(f"Flight Number: {spicejet['flight_number']}")
    print(f"Verified Carrier Price: Rs. {spicejet['price']}")
    print(f"Cheapest Provider: {spicejet['cheapest_provider']}")
    print(f"Calculated Max Savings: Rs. {spicejet['max_savings']}")
    print("-" * 60)
    print("SAME-FLIGHT PROVIDER BREAKDOWN:")
    print("-" * 60)
    for p in spicejet["provider_offers"]:
        print(f"Provider: {p['provider_name']} [{p['provider_type'].upper()}]")
        print(f"  Status        : {p['status']}")
        print(f"  API Source    : {p['api_source']}")
        print(f"  Base Fare     : {p['base_fare']}")
        print(f"  Taxes & Fees  : {p['taxes_and_fees']}")
        print(f"  Total Price   : {p['total_price']}")
        print(f"  Is Verified   : {p['is_verified']}")
        print(f"  Last Checked  : {p.get('last_verified_at')}")
        print(f"  Offer Expiry  : {p.get('offer_expiry')}")
        print(f"  Booking URL   : {p['booking_url']}")
        print(f"  Status Detail : {p.get('status_message')}")
        print("." * 40)
else:
    print("SpiceJet flight not found!")

# Test Revalidate Endpoint on SpiceJet Direct
print("=" * 60)
print("TESTING REVALIDATION: SpiceJet Direct")
print("=" * 60)
reval_req = {
    "flight_id": spicejet["id"],
    "provider_id": "airline_direct",
    "expected_price": spicejet["price"]
}
req2 = urllib.request.Request(
    "http://127.0.0.1:8000/flights/revalidate",
    data=json.dumps(reval_req).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res2 = urllib.request.urlopen(req2)
reval_data = json.loads(res2.read().decode("utf-8"))
print(f"Is Valid       : {reval_data['is_valid']}")
print(f"Confirmed Price: Rs. {reval_data['confirmed_price']}")
print(f"Provider Name  : {reval_data['provider_name']}")
print(f"Fare Rules     : {reval_data['fare_rules']}")
print(f"Message        : {reval_data['message']}")

# Test Revalidate Endpoint on Unconnected Provider (Ixigo)
print("=" * 60)
print("TESTING REVALIDATION: Ixigo Flights (Unconnected API)")
print("=" * 60)
reval_req3 = {
    "flight_id": spicejet["id"],
    "provider_id": "ixigo",
    "expected_price": 6888.0
}
req3 = urllib.request.Request(
    "http://127.0.0.1:8000/flights/revalidate",
    data=json.dumps(reval_req3).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res3 = urllib.request.urlopen(req3)
reval_data3 = json.loads(res3.read().decode("utf-8"))
print(f"Is Valid       : {reval_data3['is_valid']}")
print(f"Confirmed Price: Rs. {reval_data3['confirmed_price']}")
print(f"Provider Name  : {reval_data3['provider_name']}")
print(f"Fare Rules     : {reval_data3['fare_rules']}")
print(f"Message        : {reval_data3['message']}")
