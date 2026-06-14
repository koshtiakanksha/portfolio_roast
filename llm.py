"""
llm.py
Calls the Anthropic Claude API to generate a portfolio roast.
Returns structured output: roast_summary, red_flags, hidden_bets, safer_direction.
"""

from __future__ import annotations
import json
import anthropic


def generate_roast(risk_result: dict) -> dict:
    """
    Takes the output of risk_engine.calculate_risk() and calls Claude to
    produce humorous but educational portfolio analysis.

    Returns:
        {
            "roast_summary": str,
            "red_flags": list[str],
            "hidden_bets": list[str],
            "safer_direction": list[str],
        }
    or raises an exception if the API call fails.
    """
    holdings = risk_result.get("holdings", [])
    score = risk_result.get("score", 0)
    band = risk_result.get("band", "Unknown")
    largest = risk_result.get("largest_pos", {})
    num_holdings = risk_result.get("num_holdings", 0)
    crypto_pct = risk_result.get("crypto_pct", 0)
    cash_pct = risk_result.get("cash_pct", 0)
    dominant_sector = risk_result.get("dominant_sector")
    sector_pct = risk_result.get("sector_pct")

    holdings_str = "\n".join(
        f"  • {h['ticker']}: {h['allocation']:.1f}%" for h in holdings
    )

    sector_note = (
        f"Dominant sector: {dominant_sector} at {sector_pct}% of portfolio."
        if dominant_sector and sector_pct
        else "No single sector dominates."
    )

    prompt = f"""You are a brutally honest, witty financial commentator who roasts investment portfolios.
You are NOT giving financial advice — this is entertainment with educational value.

Here is the portfolio to roast:

HOLDINGS:
{holdings_str}

RISK METRICS:
- Risk Score: {score}/100 ({band})
- Largest position: {largest.get('ticker', 'N/A')} at {largest.get('allocation', 0):.1f}%
- Number of holdings: {num_holdings}
- Crypto exposure: {crypto_pct}%
- Cash exposure: {cash_pct}%
- {sector_note}

Generate a portfolio roast in the following JSON format. Be specific — reference the actual tickers and percentages. Be funny but also genuinely insightful. Do NOT give buy/sell advice. Do not use markdown inside the JSON strings.

Respond with ONLY valid JSON, no other text:

{{
  "roast_summary": "A 2-3 sentence roast of the overall portfolio. Be witty and specific to the holdings. End with a punchy observation.",
  "red_flags": [
    "Specific risk #1 with the actual ticker/percentage",
    "Specific risk #2",
    "Specific risk #3"
  ],
  "hidden_bets": [
    "Implicit macro or thematic bet #1",
    "Implicit macro or thematic bet #2",
    "Implicit macro or thematic bet #3"
  ],
  "safer_direction": [
    "Actionable general suggestion #1 (no specific buy/sell advice)",
    "Actionable general suggestion #2",
    "Actionable general suggestion #3"
  ]
}}"""

    client = anthropic.Anthropic()

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Strip possible markdown code fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    parsed = json.loads(raw)

    # Normalise — ensure all expected keys exist
    return {
        "roast_summary": parsed.get("roast_summary", "No roast generated."),
        "red_flags": parsed.get("red_flags", []),
        "hidden_bets": parsed.get("hidden_bets", []),
        "safer_direction": parsed.get("safer_direction", []),
    }
