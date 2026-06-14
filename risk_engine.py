"""
risk_engine.py
Calculates a portfolio risk score (0-100) based on concentration,
diversification, crypto exposure, cash exposure, and sector dominance.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Known sector classifications (ticker → sector).
# This is intentionally small for the MVP — unknown tickers are skipped
# for the sector-dominance check.
# ---------------------------------------------------------------------------
TICKER_SECTOR: dict[str, str] = {
    # Technology
    "NVDA": "Technology", "MSFT": "Technology", "AAPL": "Technology",
    "GOOGL": "Technology", "GOOG": "Technology", "META": "Technology",
    "AMZN": "Technology", "TSMC": "Technology", "AVGO": "Technology",
    "AMD": "Technology", "INTC": "Technology", "CRM": "Technology",
    "ORCL": "Technology", "ADBE": "Technology", "NOW": "Technology",
    "SNOW": "Technology", "PLTR": "Technology", "UBER": "Technology",
    "LYFT": "Technology", "NET": "Technology", "CRWD": "Technology",
    # Finance
    "JPM": "Finance", "BAC": "Finance", "WFC": "Finance", "GS": "Finance",
    "MS": "Finance", "BLK": "Finance", "AXP": "Finance", "V": "Finance",
    "MA": "Finance", "PYPL": "Finance",
    # Healthcare
    "JNJ": "Healthcare", "PFE": "Healthcare", "UNH": "Healthcare",
    "ABBV": "Healthcare", "MRK": "Healthcare", "LLY": "Healthcare",
    "ABT": "Healthcare", "TMO": "Healthcare", "DHR": "Healthcare",
    # Energy
    "XOM": "Energy", "CVX": "Energy", "COP": "Energy", "SLB": "Energy",
    "EOG": "Energy", "PSX": "Energy",
    # Consumer
    "TSLA": "Consumer", "NKE": "Consumer", "MCD": "Consumer",
    "SBUX": "Consumer", "WMT": "Consumer", "TGT": "Consumer",
    "COST": "Consumer", "AMZN": "Consumer", "HD": "Consumer",
    # Industrials
    "BA": "Industrials", "CAT": "Industrials", "GE": "Industrials",
    "UPS": "Industrials", "HON": "Industrials", "RTX": "Industrials",
    # ETFs / Broad market (treated as "Diversified" — neutral)
    "SPY": "Diversified", "QQQ": "Diversified", "VTI": "Diversified",
    "VOO": "Diversified", "IWM": "Diversified", "DIA": "Diversified",
    "VT": "Diversified", "SCHB": "Diversified", "VEA": "Diversified",
    "VWO": "Diversified", "AGG": "Diversified", "BND": "Diversified",
    "GLD": "Diversified", "SLV": "Diversified", "TLT": "Diversified",
}

# Crypto keywords (case-insensitive substring match)
CRYPTO_KEYWORDS = [
    "btc", "bitcoin", "eth", "ethereum", "sol", "solana", "xrp", "ripple",
    "bnb", "ada", "cardano", "doge", "dogecoin", "matic", "polygon",
    "avax", "avalanche", "dot", "polkadot", "shib", "crypto",
]

# Cash keywords (case-insensitive substring match)
CASH_KEYWORDS = [
    "cash", "usd", "money market", "mmf", "t-bill", "tbill", "treasury",
    "hysa", "savings", "sgov", "bil",
]


def _is_crypto(ticker: str) -> bool:
    t = ticker.lower()
    return any(kw in t for kw in CRYPTO_KEYWORDS)


def _is_cash(ticker: str) -> bool:
    t = ticker.lower()
    return any(kw in t for kw in CASH_KEYWORDS)


def _sector(ticker: str) -> str | None:
    return TICKER_SECTOR.get(ticker.upper())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_risk(holdings: list[dict]) -> dict:
    """
    holdings: list of {"ticker": str, "allocation": float}
              allocations should sum to 100.

    Returns a dict with:
        score          int   0-100
        band           str   Conservative / Balanced / Aggressive / Chaos Mode
        breakdown      dict  per-component scores
        largest_pos    dict  {"ticker": str, "allocation": float}
        num_holdings   int
        crypto_pct     float
        cash_pct       float
        dominant_sector str | None
        sector_pct     float | None
    """
    if not holdings:
        return _empty_result()

    # Normalise: strip empty rows, convert allocations to float
    clean = [
        {"ticker": h["ticker"].strip(), "allocation": float(h["allocation"])}
        for h in holdings
        if h.get("ticker", "").strip() and h.get("allocation") not in (None, "", 0)
    ]

    if not clean:
        return _empty_result()

    allocations = [h["allocation"] for h in clean]
    total = sum(allocations)

    # Normalise to 100 (guard against rounding quirks)
    if total != 100:
        clean = [
            {"ticker": h["ticker"], "allocation": h["allocation"] / total * 100}
            for h in clean
        ]

    # Sort descending by allocation
    clean.sort(key=lambda h: h["allocation"], reverse=True)

    largest = clean[0]
    num = len(clean)

    # ── Crypto & cash exposure ──────────────────────────────────────────────
    crypto_pct = sum(h["allocation"] for h in clean if _is_crypto(h["ticker"]))
    cash_pct = sum(h["allocation"] for h in clean if _is_cash(h["ticker"]))

    # ── Sector dominance ────────────────────────────────────────────────────
    sector_totals: dict[str, float] = {}
    for h in clean:
        s = _sector(h["ticker"])
        if s and s != "Diversified":
            sector_totals[s] = sector_totals.get(s, 0) + h["allocation"]

    dominant_sector: str | None = None
    sector_pct: float = 0.0
    if sector_totals:
        dominant_sector = max(sector_totals, key=sector_totals.__getitem__)
        sector_pct = sector_totals[dominant_sector]

    # ── Score components ────────────────────────────────────────────────────
    score = 20  # base

    # Concentration — largest position
    lp = largest["allocation"]
    if lp >= 40:
        conc_score = 25
    elif lp >= 25:
        conc_score = 15
    elif lp >= 15:
        conc_score = 5
    else:
        conc_score = 0

    # Number of holdings
    if num <= 3:
        div_score = 25
    elif num <= 7:
        div_score = 15
    elif num <= 15:
        div_score = 5
    else:
        div_score = 0

    # Crypto exposure
    if crypto_pct >= 20:
        crypto_score = 20
    elif crypto_pct >= 10:
        crypto_score = 10
    else:
        crypto_score = 0

    # Cash (high cash = slightly lower risk but odd)
    if cash_pct >= 50:
        cash_score = 10
    else:
        cash_score = 0

    # Sector dominance
    if sector_pct >= 60:
        sector_score = 15
    else:
        sector_score = 0

    score += conc_score + div_score + crypto_score + cash_score + sector_score
    score = min(score, 100)

    # ── Risk band ───────────────────────────────────────────────────────────
    if score <= 30:
        band = "Conservative"
    elif score <= 60:
        band = "Balanced"
    elif score <= 80:
        band = "Aggressive"
    else:
        band = "Chaos Mode"

    return {
        "score": score,
        "band": band,
        "breakdown": {
            "base": 20,
            "concentration": conc_score,
            "diversification": div_score,
            "crypto": crypto_score,
            "cash": cash_score,
            "sector": sector_score,
        },
        "largest_pos": largest,
        "num_holdings": num,
        "crypto_pct": round(crypto_pct, 1),
        "cash_pct": round(cash_pct, 1),
        "dominant_sector": dominant_sector,
        "sector_pct": round(sector_pct, 1) if sector_pct else None,
        "holdings": clean,
    }


def _empty_result() -> dict:
    return {
        "score": 0,
        "band": "Unknown",
        "breakdown": {},
        "largest_pos": {"ticker": "N/A", "allocation": 0},
        "num_holdings": 0,
        "crypto_pct": 0.0,
        "cash_pct": 0.0,
        "dominant_sector": None,
        "sector_pct": None,
        "holdings": [],
    }
