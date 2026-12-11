import logging
import time
from typing import Dict, Optional, Tuple
import httpx

logger = logging.getLogger("smart_flight_finder.fx")

# Cache keyed by source currency -> (rates_dict, fetched_epoch)
_fx_cache: Dict[str, Tuple[Dict[str, float], float]] = {}
FX_TTL_SECONDS = 3600
FX_SOURCE_NAME = "ExchangeRate-API (open.er-api.com)"


def get_fx_rate(source_currency: str, target_currency: str) -> Optional[float]:
    """Fetch a live FX conversion rate between two ISO currency codes (cached 1h)."""
    src = (source_currency or "").strip().upper()
    dst = (target_currency or "").strip().upper()
    if not src or not dst:
        return None
    if src == dst:
        return 1.0

    cached = _fx_cache.get(src)
    if cached and (time.time() - cached[1]) < FX_TTL_SECONDS:
        rate = cached[0].get(dst)
        return float(rate) if rate else None

    try:
        with httpx.Client(timeout=6.0) as client:
            res = client.get(f"https://open.er-api.com/v6/latest/{src}")
        if res.status_code == 200:
            data = res.json()
            rates = data.get("rates") if isinstance(data, dict) else None
            if isinstance(rates, dict) and rates:
                _fx_cache[src] = (rates, time.time())
                rate = rates.get(dst)
                return float(rate) if rate else None
    except Exception as exc:
        logger.warning(f"Live FX lookup failed ({src}->{dst}): {exc}")

    return None


def convert_currency(
    amount: float,
    source_currency: str,
    target_currency: str,
) -> Tuple[float, str, Optional[str]]:
    """
    Convert an amount using the live FX feed when currencies differ.
    If conversion is unavailable, returns the original amount and source currency honestly.
    """
    src = (source_currency or "INR").strip().upper()
    dst = (target_currency or src).strip().upper()
    if src == dst:
        return round(float(amount), 2), src, None

    rate = get_fx_rate(src, dst)
    if rate is None:
        return round(float(amount), 2), src, None

    converted = round(float(amount) * rate, 2)
    note = f"Converted {src} {amount:,.2f} -> {dst} {converted:,.2f} (1 {src} = {rate:.4f} {dst} via {FX_SOURCE_NAME})"
    return converted, dst, note
