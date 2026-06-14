# 🔥 Portfolio Roast

An AI-powered web app that analyzes your investment portfolio and delivers a humorous but insightful risk assessment.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

Or create a `.streamlit/secrets.toml` file:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
```

### 3. Run the app

```bash
streamlit run app.py
```

## Project Structure

```
portfolio_roast/
├── app.py              # Main Streamlit app (UI + flow)
├── risk_engine.py      # Risk score calculation logic
├── llm.py              # Claude API integration (roast generation)
├── style.css           # Custom dark-mode styling
├── requirements.txt    # Python dependencies
├── README.md
└── .streamlit/
    └── config.toml     # Streamlit theme configuration
```

## How It Works

1. **User enters holdings** — ticker/name + allocation %
2. **Risk Engine** calculates a 0–100 score based on:
   - Largest position concentration
   - Number of holdings (diversification)
   - Crypto exposure
   - Cash exposure
   - Single-sector dominance
3. **Claude API** generates a roast with:
   - Roast Summary (witty 2-3 sentence take)
   - Red Flags (specific risks)
   - Hidden Bets (implicit macro bets)
   - Safer Direction (general guidance)

## Risk Bands

| Score | Band |
|-------|------|
| 0–30  | Conservative |
| 31–60 | Balanced |
| 61–80 | Aggressive |
| 81–100 | Chaos Mode 🔥 |

## Deployment (Streamlit Community Cloud)

1. Push to a GitHub repo
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo, set `app.py` as entrypoint
4. Add `ANTHROPIC_API_KEY` in Secrets settings

## Disclaimer

For entertainment purposes only. Not financial advice.
