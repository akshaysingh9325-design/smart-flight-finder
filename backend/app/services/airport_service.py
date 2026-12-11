from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, case, not_
from app.models.airport import Airport

POPULAR_IATA_CODES = [
    # Major global international hubs (multi-airport cities prioritize primary hub first)
    "JFK", "EWR", "LGA", "LHR", "LGW", "DXB", "AUH", "DOH", "HND", "NRT",
    "CDG", "SIN", "BKK", "KUL", "HKG", "ICN", "PEK", "PVG", "FRA", "MUC",
    "AMS", "IST", "FCO", "MXP", "MAD", "BCN", "ZRH", "VIE", "SYD", "MEL",
    "LAX", "SFO", "ORD", "ATL", "DFW", "MIA", "BOS", "IAD", "SEA", "YYZ", "YVR",
    "RUH", "JED", "KWI", "MCT", "BAH", "CAI", "GRU", "EZE", "JNB", "CPT",
    # Major Indian commercial hubs
    "DEL", "BOM", "BLR", "HYD", "MAA", "CCU", "GOI", "GOX", "PNQ", "AMD",
    "COK", "LKO", "PAT", "JAI", "ATQ", "GAU", "IXC", "TRV", "VNS", "SXR",
    "IXB", "BBI", "IDR", "NAG", "BDQ", "STV", "CJB", "VTZ", "RPR", "IXR",
    "UDR", "JDH", "IXJ", "IXL",
]

COUNTRY_ALIASES = {
    "uk": ["United Kingdom", "GB"],
    "britain": ["United Kingdom"],
    "england": ["United Kingdom"],
    "usa": ["United States", "US"],
    "us": ["United States", "US"],
    "america": ["United States"],
    "uae": ["United Arab Emirates", "AE"],
}

class AirportService:
    @staticmethod
    def search_airports(db: Session, query: str, limit: int = 10) -> List[Airport]:
        """
        Search commercial airports by IATA code, city name, or airport name.
        Uses intelligent ranking so:
        1. Exact IATA match
        2. Exact city match (e.g. London -> LHR, LGW, STN, LTN, LCY before East London)
        3. IATA code starts with query
        4. City starts with query
        5. Name starts with query
        6. Substring match
        """
        import re
        # Remove numbers/integers - airports & cities only contain alphabetic letters
        clean_q = re.sub(r"[0-9]", "", query).strip()
        if not clean_q:
            return []

        upper_q = clean_q.upper()
        lower_q = clean_q.lower()

        # Split words (removes commas, dots, extra spaces) e.g. "lucknow , india" -> ["lucknow", "india"]
        words = [w.strip() for w in clean_q.replace(",", " ").replace(".", " ").split() if w.strip()]
        if not words:
            return []

        from sqlalchemy import and_

        # Every word typed must match in city, country, country_code, airport name, or IATA code
        word_filters = []
        for word in words:
            w_pat = f"%{word}%"
            sub_matches = [
                Airport.city.ilike(w_pat),
                Airport.country.ilike(w_pat),
                Airport.name.ilike(w_pat),
                func.upper(Airport.iata_code) == word.upper(),
                func.upper(Airport.country_code) == word.upper()
            ]

            # Expand common aliases like "uk" -> United Kingdom
            for alias in COUNTRY_ALIASES.get(word.lower(), []):
                sub_matches.append(Airport.country.ilike(f"%{alias}%"))
                sub_matches.append(func.upper(Airport.country_code) == alias.upper())

            word_filters.append(or_(*sub_matches))

        # Relevance scoring:
        # 1. Exact IATA code match (e.g. LKO, DEL, BOM)
        # 2. Exact city match (e.g. Lucknow, Delhi, Mumbai)
        # 3. Major popular hub whose IATA starts with query (e.g. "DE" -> DEL)
        # 4. Major popular hub whose city starts with query (e.g. "DE" -> Delhi)
        # 5. Any IATA code starts with query
        # 6. Any city starts with first word
        # 7. Airport name starts with first word
        first_word = words[0].lower()
        is_popular = Airport.iata_code.in_(POPULAR_IATA_CODES)
        is_heliport = or_(
            Airport.name.ilike("%heliport%"),
            Airport.name.ilike("%seaplane%"),
            Airport.name.ilike("%magee field%")
        )
        not_heliport = not_(is_heliport)

        relevance = case(
            (and_(func.upper(Airport.iata_code) == upper_q, is_popular, not_heliport), 1),
            (and_(func.lower(Airport.city) == lower_q, is_popular, not_heliport), 2),
            (and_(func.upper(Airport.iata_code) == upper_q, not_heliport), 3),
            (and_(func.lower(Airport.city) == lower_q, not_heliport), 4),
            (and_(func.lower(Airport.city).like(f"{first_word}%"), is_popular, not_heliport), 5),
            (and_(func.upper(Airport.iata_code).like(f"{upper_q}%"), is_popular, not_heliport), 6),
            (and_(func.lower(Airport.city).like(f"{first_word}%"), not_heliport), 7),
            (and_(func.upper(Airport.iata_code).like(f"{upper_q}%"), not_heliport), 8),
            (and_(func.lower(Airport.name).like(f"{first_word}%"), not_heliport), 9),
            (not_heliport, 10),
            else_=11
        )

        results = (
            db.query(Airport)
            .filter(
                Airport.is_commercial == True,
                and_(*word_filters)
            )
            .order_by(relevance, Airport.name)
            .limit(limit)
            .all()
        )
        return results

    @staticmethod
    def get_city_hub_alternatives(db: Session, origin: Airport, destination: Airport, limit: int = 4) -> List[dict]:
        """Suggest alternate commercial hub airports in the same city when a route has 0 offers."""
        suggestions: List[dict] = []

        def _find_city_alts(ap: Airport) -> List[Airport]:
            if not ap or not ap.city:
                return []
            is_popular = Airport.iata_code.in_(POPULAR_IATA_CODES)
            is_heliport = or_(Airport.name.ilike("%heliport%"), Airport.name.ilike("%seaplane%"))
            return (
                db.query(Airport)
                .filter(
                    Airport.is_commercial == True,
                    func.lower(Airport.city) == ap.city.strip().lower(),
                    Airport.iata_code != ap.iata_code,
                    not_(is_heliport)
                )
                .order_by(case((is_popular, 0), else_=1), Airport.name)
                .limit(limit)
                .all()
            )

        for alt_dest in _find_city_alts(destination):
            suggestions.append({
                "origin_iata": origin.iata_code,
                "destination_iata": alt_dest.iata_code,
                "label": f"{origin.city} ({origin.iata_code}) → {alt_dest.city} ({alt_dest.iata_code})",
                "airport_name": alt_dest.name,
                "reason": f"Alternate airport in {alt_dest.city}"
            })

        for alt_orig in _find_city_alts(origin):
            suggestions.append({
                "origin_iata": alt_orig.iata_code,
                "destination_iata": destination.iata_code,
                "label": f"{alt_orig.city} ({alt_orig.iata_code}) → {destination.city} ({destination.iata_code})",
                "airport_name": alt_orig.name,
                "reason": f"Alternate departure airport in {alt_orig.city}"
            })

        return suggestions[:limit]

    @staticmethod
    def get_by_iata(db: Session, iata_code: str) -> Optional[Airport]:
        """Fetch airport by 3-letter IATA code."""
        return db.query(Airport).filter(
            func.upper(Airport.iata_code) == iata_code.strip().upper(),
            Airport.is_commercial == True
        ).first()

    @staticmethod
    def get_by_id(db: Session, airport_id: int) -> Optional[Airport]:
        return db.query(Airport).filter(Airport.id == airport_id).first()

    @staticmethod
    def list_airports(db: Session, skip: int = 0, limit: int = 50) -> List[Airport]:
        return db.query(Airport).filter(Airport.is_commercial == True).offset(skip).limit(limit).all()

    @staticmethod
    def get_popular_airports(db: Session) -> List[Airport]:
        """Return a curated list of globally prominent airports for home page destination cards."""
        airports = db.query(Airport).filter(Airport.iata_code.in_(POPULAR_IATA_CODES)).all()
        code_order = {code: i for i, code in enumerate(POPULAR_IATA_CODES)}
        airports.sort(key=lambda a: code_order.get(a.iata_code, 999))
        return airports
