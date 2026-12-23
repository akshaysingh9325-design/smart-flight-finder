import sys
import os
import csv
import io
from pathlib import Path
import requests

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal, engine, Base
from app.models.airport import Airport
from app.models.airline import Airline

OPENFLIGHTS_AIRPORTS_URL = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airports.dat"
DATA_DIR = backend_dir / "data"
AIRPORTS_FILE = DATA_DIR / "airports.dat"

# Common country name to ISO 2-letter country code map for major aviation countries
COUNTRY_TO_ISO = {
    "United States": "US", "United Kingdom": "GB", "Canada": "CA", "Germany": "DE",
    "France": "FR", "Japan": "JP", "Australia": "AU", "India": "IN", "China": "CN",
    "United Arab Emirates": "AE", "Singapore": "SG", "Spain": "ES", "Italy": "IT",
    "Netherlands": "NL", "Switzerland": "CH", "Turkey": "TR", "Qatar": "QA",
    "Brazil": "BR", "Mexico": "MX", "South Africa": "ZA", "Thailand": "TH",
    "Malaysia": "MY", "Indonesia": "ID", "Saudi Arabia": "SA", "South Korea": "KR",
    "Ireland": "IE", "New Zealand": "NZ", "Sweden": "SE", "Norway": "NO",
    "Denmark": "DK", "Finland": "FI", "Austria": "AT", "Belgium": "BE",
    "Portugal": "PT", "Greece": "GR", "Poland": "PL", "Czech Republic": "CZ",
    "Hungary": "HU", "Egypt": "EG", "Kenya": "KE", "Nigeria": "NG",
    "Morocco": "MA", "Vietnam": "VN", "Philippines": "PH", "Hong Kong": "HK",
    "Taiwan": "TW", "Argentina": "AR", "Chile": "CL", "Colombia": "CO",
    "Peru": "PE", "Israel": "IL", "Iceland": "IS"
}

# Major airlines dataset with official IATA codes, names, countries, and clean high-res logos
MAJOR_AIRLINES = [
    {"name": "Delta Air Lines", "iata_code": "DL", "icao_code": "DAL", "country": "United States", "logo_url": "https://images.kiwi.com/airlines/64/DL.png"},
    {"name": "American Airlines", "iata_code": "AA", "icao_code": "AAL", "country": "United States", "logo_url": "https://images.kiwi.com/airlines/64/AA.png"},
    {"name": "United Airlines", "iata_code": "UA", "icao_code": "UAL", "country": "United States", "logo_url": "https://images.kiwi.com/airlines/64/UA.png"},
    {"name": "Emirates", "iata_code": "EK", "icao_code": "UAE", "country": "United Arab Emirates", "logo_url": "https://images.kiwi.com/airlines/64/EK.png"},
    {"name": "Qatar Airways", "iata_code": "QR", "icao_code": "QTR", "country": "Qatar", "logo_url": "https://images.kiwi.com/airlines/64/QR.png"},
    {"name": "Singapore Airlines", "iata_code": "SQ", "icao_code": "SIA", "country": "Singapore", "logo_url": "https://images.kiwi.com/airlines/64/SQ.png"},
    {"name": "British Airways", "iata_code": "BA", "icao_code": "BAW", "country": "United Kingdom", "logo_url": "https://images.kiwi.com/airlines/64/BA.png"},
    {"name": "Lufthansa", "iata_code": "LH", "icao_code": "DLH", "country": "Germany", "logo_url": "https://images.kiwi.com/airlines/64/LH.png"},
    {"name": "Air France", "iata_code": "AF", "icao_code": "AFR", "country": "France", "logo_url": "https://images.kiwi.com/airlines/64/AF.png"},
    {"name": "KLM Royal Dutch Airlines", "iata_code": "KL", "icao_code": "KLM", "country": "Netherlands", "logo_url": "https://images.kiwi.com/airlines/64/KL.png"},
    {"name": "Cathay Pacific", "iata_code": "CX", "icao_code": "CPA", "country": "Hong Kong", "logo_url": "https://images.kiwi.com/airlines/64/CX.png"},
    {"name": "Air India", "iata_code": "AI", "icao_code": "AIC", "country": "India", "logo_url": "https://images.kiwi.com/airlines/64/AI.png"},
    {"name": "IndiGo", "iata_code": "6E", "icao_code": "IGO", "country": "India", "logo_url": "https://images.kiwi.com/airlines/64/6E.png"},
    {"name": "Qantas", "iata_code": "QF", "icao_code": "QFA", "country": "Australia", "logo_url": "https://images.kiwi.com/airlines/64/QF.png"},
    {"name": "Air Canada", "iata_code": "AC", "icao_code": "ACA", "country": "Canada", "logo_url": "https://images.kiwi.com/airlines/64/AC.png"},
    {"name": "All Nippon Airways (ANA)", "iata_code": "NH", "icao_code": "ANA", "country": "Japan", "logo_url": "https://images.kiwi.com/airlines/64/NH.png"},
    {"name": "Japan Airlines (JAL)", "iata_code": "JL", "icao_code": "JAL", "country": "Japan", "logo_url": "https://images.kiwi.com/airlines/64/JL.png"},
    {"name": "Etihad Airways", "iata_code": "EY", "icao_code": "ETD", "country": "United Arab Emirates", "logo_url": "https://images.kiwi.com/airlines/64/EY.png"},
    {"name": "Turkish Airlines", "iata_code": "TK", "icao_code": "THY", "country": "Turkey", "logo_url": "https://images.kiwi.com/airlines/64/TK.png"},
    {"name": "Swiss International Air Lines", "iata_code": "LX", "icao_code": "SWR", "country": "Switzerland", "logo_url": "https://images.kiwi.com/airlines/64/LX.png"},
    {"name": "Virgin Atlantic", "iata_code": "VS", "icao_code": "VIR", "country": "United Kingdom", "logo_url": "https://images.kiwi.com/airlines/64/VS.png"},
    {"name": "Iberia", "iata_code": "IB", "icao_code": "IBE", "country": "Spain", "logo_url": "https://images.kiwi.com/airlines/64/IB.png"},
    {"name": "Ryanair", "iata_code": "FR", "icao_code": "RYR", "country": "Ireland", "logo_url": "https://images.kiwi.com/airlines/64/FR.png"},
    {"name": "easyJet", "iata_code": "U2", "icao_code": "EZY", "country": "United Kingdom", "logo_url": "https://images.kiwi.com/airlines/64/U2.png"},
    {"name": "Southwest Airlines", "iata_code": "WN", "icao_code": "SWA", "country": "United States", "logo_url": "https://images.kiwi.com/airlines/64/WN.png"}
]

# Fix known OpenFlights dataset typos so city search and UI display are accurate
CITY_CORRECTIONS = {
    "PAT": "Patna",
    "MAA": "Chennai",
    "BDQ": "Vadodara",
    "AJL": "Aizawl",
    "IXB": "Bagdogra",
    "BHU": "Bhavnagar",
    "DED": "Dehradun",
    "LUH": "Ludhiana",
    "MZU": "Muzaffarpur",
    "PNY": "Pondicherry",
    "TIR": "Tirupati",
    "ZER": "Ziro",
    "RTC": "Ratnagiri",
}

def download_or_read_data() -> str:
    """Download OpenFlights dataset if not already present, or load from disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if AIRPORTS_FILE.exists():
        print(f"Loading airport data from cached file: {AIRPORTS_FILE}")
        with open(AIRPORTS_FILE, "r", encoding="utf-8") as f:
            return f.read()

    print(f"Downloading OpenFlights dataset from {OPENFLIGHTS_AIRPORTS_URL}...")
    try:
        resp = requests.get(OPENFLIGHTS_AIRPORTS_URL, timeout=15)
        resp.raise_for_status()
        with open(AIRPORTS_FILE, "w", encoding="utf-8") as f:
            f.write(resp.text)
        print(f"Saved raw dataset to {AIRPORTS_FILE}")
        return resp.text
    except Exception as e:
        print(f"Error downloading dataset: {e}")
        raise

def import_airports_and_airlines():
    print("Starting import of airports and airlines...")
    Base.metadata.create_all(bind=engine)
    raw_content = download_or_read_data()

    reader = csv.reader(io.StringIO(raw_content))
    db = SessionLocal()

    try:
        # Import Airlines first
        print("Importing major airlines...")
        for a_data in MAJOR_AIRLINES:
            existing_airline = db.query(Airline).filter(Airline.iata_code == a_data["iata_code"]).first()
            if not existing_airline:
                airline = Airline(
                    name=a_data["name"],
                    iata_code=a_data["iata_code"],
                    icao_code=a_data["icao_code"],
                    country=a_data["country"],
                    logo_url=a_data["logo_url"],
                    is_active=True
                )
                db.add(airline)
        db.commit()
        print(f"Major airlines successfully seeded ({len(MAJOR_AIRLINES)} airlines).")

        # Now import Airports
        seen_iata = set()
        airports_to_insert = []
        
        # Check existing IATAs in database to prevent duplicates
        existing_iatas = set(row[0] for row in db.query(Airport.iata_code).all())
        print(f"Found {len(existing_iatas)} existing airports in database.")

        for row in reader:
            if len(row) < 12:
                continue

            openflights_id = int(row[0]) if row[0].isdigit() else None
            name = row[1].strip()
            iata = row[4].strip().upper()
            city = CITY_CORRECTIONS.get(iata, row[2].strip())
            country = row[3].strip()
            icao = row[5].strip().upper()
            lat_str = row[6].strip()
            lon_str = row[7].strip()
            alt_str = row[8].strip()
            tz_str = row[11].strip()

            # Filter criteria: valid 3-character IATA code (not \\N)
            if not iata or iata == "\\N" or len(iata) != 3 or not iata.isalpha():
                continue
            
            if iata in seen_iata or iata in existing_iatas:
                continue

            seen_iata.add(iata)

            try:
                lat = float(lat_str) if lat_str and lat_str != "\\N" else None
            except ValueError:
                lat = None

            try:
                lon = float(lon_str) if lon_str and lon_str != "\\N" else None
            except ValueError:
                lon = None

            try:
                alt = int(alt_str) if alt_str and alt_str != "\\N" else None
            except ValueError:
                alt = None

            icao_val = icao if icao and icao != "\\N" and len(icao) == 4 else None
            tz_val = tz_str if tz_str and tz_str != "\\N" else None
            country_code = COUNTRY_TO_ISO.get(country)

            airports_to_insert.append(Airport(
                openflights_id=openflights_id,
                name=name,
                iata_code=iata,
                icao_code=icao_val,
                city=city,
                country=country,
                country_code=country_code,
                latitude=lat,
                longitude=lon,
                altitude=alt,
                timezone=tz_val,
                is_commercial=True
            ))

        print(f"Parsed {len(airports_to_insert)} new valid commercial airports to insert.")
        
        # Batch insert for high performance
        BATCH_SIZE = 500
        for i in range(0, len(airports_to_insert), BATCH_SIZE):
            batch = airports_to_insert[i:i + BATCH_SIZE]
            db.bulk_save_objects(batch)
            db.commit()
            print(f"  Inserted batch {i + 1} to {min(i + BATCH_SIZE, len(airports_to_insert))}")

        total_airports = db.query(Airport).count()
        print(f"\nSUCCESS! Total airports in database: {total_airports}")

        # Show sample records
        sample_codes = ["JFK", "LHR", "DXB", "HND", "DEL", "SIN", "SYD"]
        samples = db.query(Airport).filter(Airport.iata_code.in_(sample_codes)).all()
        print("\nSample verified airports:")
        for a in samples:
            print(f" - [{a.iata_code}] {a.name} | {a.city}, {a.country} ({a.timezone})")

    except Exception as e:
        db.rollback()
        print(f"Error during import: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    import_airports_and_airlines()
