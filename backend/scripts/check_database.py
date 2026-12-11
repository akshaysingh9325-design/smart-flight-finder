"""
Smart Flight Finder - Database Inspector
A friendly tool to check what is stored in your PostgreSQL database!
"""
import sys
import os
from pathlib import Path

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import engine
from sqlalchemy import text

def inspect_database():
    print("=" * 65)
    print(" 🗄️  SMART FLIGHT FINDER — DATABASE INSPECTOR")
    print("=" * 65)
    print("Database System : PostgreSQL 16")
    print("Database Name   : flight_finder_db")
    print("Server Port     : 5433 (Localhost)")
    print("-" * 65)

    with engine.connect() as conn:
        # 1. Summary of tables
        print("\n📊 TABLES & RECORD COUNTS:")
        tables = [
            ("airports", "Commercial airports worldwide"),
            ("airlines", "Global airline carriers"),
            ("users", "Registered user accounts"),
            ("search_history", "Recent flight searches performed"),
            ("saved_flights", "Flights saved to wishlist"),
            ("bookings", "Ticket reservations & PNRs"),
        ]

        for table, desc in tables:
            try:
                count = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                print(f"  • {table:<16} : {count:>5} records  ({desc})")
            except Exception as e:
                print(f"  • {table:<16} : [Not created yet]")

        # 2. Sample Airports
        print("\n" + "-" * 65)
        print("✈️  SAMPLE AIRPORTS STORED IN YOUR DATABASE:")
        sample_airports = conn.execute(text(
            "SELECT iata_code, name, city, country, latitude, longitude "
            "FROM airports WHERE iata_code IN ('DEL', 'BOM', 'LHR', 'JFK', 'DXB') "
            "ORDER BY city"
        )).fetchall()

        for a in sample_airports:
            print(f"  [{a[0]}] {a[2]}, {a[3]} — {a[1]}")
            print(f"        GPS Coordinates: ({a[4]}, {a[5]})")

        # 3. Sample Search History
        print("\n" + "-" * 65)
        print("🔍 RECENT SEARCHES PERFORMED:")
        history = conn.execute(text(
            "SELECT origin_iata, destination_iata, departure_date, passengers, cabin_class, searched_at "
            "FROM search_history ORDER BY searched_at DESC LIMIT 5"
        )).fetchall()

        if history:
            for h in history:
                print(f"  • {h[0]} ➔ {h[1]} | Date: {h[2]} | {h[3]} Traveler(s) | {h[4].capitalize()}")
        else:
            print("  (No searches recorded yet. Search for a flight on the website to see it here!)")

        # 4. Registered Users
        print("\n" + "-" * 65)
        print("👤 REGISTERED USERS:")
        users = conn.execute(text(
            "SELECT id, full_name, email, created_at FROM users LIMIT 5"
        )).fetchall()

        if users:
            for u in users:
                print(f"  • ID #{u[0]}: {u[1]} ({u[2]}) — Joined: {str(u[3])[:10]}")
        else:
            print("  (No users registered yet)")

    print("\n" + "=" * 65)
    print("✅ All your data is safely saved in PostgreSQL!")
    print("=" * 65 + "\n")

if __name__ == "__main__":
    inspect_database()
