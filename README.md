# NIFTY 50 Algorithm Trading Decision System

A research-driven **algorithmic trading decision-support web application** for the NIFTY 50 index. The project brings historical market data, six rule-based trading strategies, backtesting results, and the latest available strategy signals into one dashboard.

This repository contains **Part 2 — the web application**. The original strategy research and backtesting work is available in [Part 1 — NIFTY 50 Algorithm Backtesting Project](https://github.com/KartikMangalpalli/NIFTY-50-Algorithm-Backtesting-Project).

> **Project scope:** This application analyses market data and presents research signals. It does not place orders, manage trading positions with a broker, or predict prices using machine learning. Strategy signals are not investment advice.

---

## Contents

- [Project overview](#project-overview)
- [What the application does](#what-the-application-does)
- [Trading strategies](#trading-strategies)
- [Data and backtesting methodology](#data-and-backtesting-methodology)
- [Technology stack](#technology-stack)
- [Application architecture](#application-architecture)
- [Getting started](#getting-started)
  - [Run with Docker](#option-1-run-with-docker-recommended)
  - [Run locally](#option-2-run-locally)
- [Angel One SmartAPI configuration](#angel-one-smartapi-configuration-optional)
- [API reference](#api-reference)
- [Project structure](#project-structure)
- [Testing and production build](#testing-and-production-build)
- [Limitations and responsible use](#limitations-and-responsible-use)

---

## Project overview

The system combines a Python-based quantitative research engine with a web interface.

The backend loads the bundled NIFTY 50 historical dataset, calculates technical indicators, generates strategy signals, runs backtests, and exposes the results through REST API endpoints. The React frontend consumes these endpoints and presents the information through dashboard views and charts.

When valid Angel One SmartAPI credentials and instrument configuration are supplied, the backend can also request live market quotes and daily candle data. Historical analysis remains available without broker credentials.

## What the application does

| Area | Functionality |
|---|---|
| **Overview dashboard** | Displays the NIFTY 50 market overview, data status, and key system information |
| **Strategy analysis** | Compares the six implemented strategies using backtesting metrics and equity curves |
| **Latest strategy signals** | Shows the latest calculated BUY, SELL, or HOLD state, active position state, indicators, and market regime |
| **Historical data explorer** | Displays historical OHLCV data, date-filtered records, and a close-price chart |
| **Historical data service** | Uses the bundled Excel dataset and incorporates Angel One daily candles when available |
| **Market data integration** | Provides read-only Angel One SmartAPI quote and candle-data access |
| **API documentation** | Exposes interactive endpoint documentation through FastAPI |

The dashboard is intended to make the research and decision process easier to inspect. It does not submit trades to Angel One.

## Trading strategies

The web application implements the same six strategy systems developed in Part 1.

| Strategy | Core approach |
|---|---|
| **Trend Following Momentum** | 12-month momentum, 200-day SMA trend filter, and ADX trend-strength filter |
| **Mean Reversion** | Bollinger z-score and RSI-based oversold entries, with trend and exit conditions |
| **Multi-Factor Momentum** | Weighted 1-month, 3-month, 6-month, and 12-month momentum confirmed by MACD |
| **Breakout** | Donchian Channel breakout with volume and ADX confirmation, ATR-based stop, and exit conditions |
| **MA Crossover** | EMA crossover with MACD histogram confirmation; evaluates short-, medium-, and long-term systems |
| **Adaptive Strategy Selection** | Classifies market regimes and routes to a suitable strategy signal |

### Adaptive strategy selection

The adaptive system classifies the market into five regimes:

- Bull Trend
- Mean-Reverting
- High Volatility
- Bear/Volatile
- Transitional

Regime classification uses ADX, historical volatility, and the 200-day SMA. Thresholds are calculated from the training period, and a persistence filter is applied to reduce frequent regime switching.

### Strategy signal interpretation

The latest-signal endpoint reports:

- **BUY** — the strategy has changed from flat to an active long position.
- **SELL** — the strategy has changed from an active long position to flat.
- **HOLD** — there is no new entry or exit transition.

Signals are calculated using the latest available **daily close**. They are research states, not intraday alerts or instructions to place an order.

## Data and backtesting methodology

### Historical dataset

The repository includes the NIFTY 50 historical workbook:

`backend/data/NIFTY_50_Historical_01012016_to_01012026.xlsx`

| Attribute | Description |
|---|---|
| Instrument | NIFTY 50 |
| Frequency | Daily |
| Period covered by bundled file | 1 January 2016 – 1 January 2026 |
| Data fields | Date, Open, High, Low, Close, Shares Traded, Turnover |
| File format | Excel workbook (`.xlsx`) |

The data loader validates and prepares the dataset and derives fields used by the research engine, including previous close, daily return, log return, true range, typical price, and next trading-day open.

### Backtesting assumptions

The strategy engine uses the shared backtesting implementation from Part 1.

| Parameter | Configuration |
|---|---|
| Initial capital | ₹1,00,000 |
| Transaction cost | 10 basis points round-trip (5 bps per side) |
| Execution model | Signal generated at daily close; execution at next trading-day open |
| Trading direction | Long-only |
| Risk-free rate | 6.5% per annum |
| Benchmark | NIFTY 50 Buy & Hold |

The moving-average crossover system is selected from the tested MA configurations using the highest Sharpe ratio on the validation period.

### Time-based evaluation

The research workflow uses chronological data partitions:

| Dataset segment | Period |
|---|---|
| Training | 1 January 2016 – 31 December 2021 |
| Validation | 1 January 2022 – 30 June 2023 |
| Test | 1 July 2023 – 1 January 2026 |

Chronological splitting helps keep strategy selection separate from the later evaluation period. The adaptive regime thresholds are derived from the training data rather than the full dataset.

**Important:** Backtesting is a historical simulation. Results depend on the dataset, assumptions, costs, and execution model; they do not guarantee future performance.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| Charts | Recharts |
| Backend API | Python, FastAPI, Uvicorn |
| Data processing | Pandas, NumPy |
| Quantitative indicators and backtesting | Reused Python modules from Part 1 |
| Broker market-data integration | Angel One SmartAPI, PyOTP |
| Deployment and local environment | Docker, Docker Compose, Nginx |

## Application architecture

```text
                 ┌───────────────────────────┐
                 │       React Dashboard     │
                 │  Overview / Strategies   │
                 │  Signals / Historical    │
                 └─────────────┬─────────────┘
                               │ HTTP REST API
                               ▼
                 ┌───────────────────────────┐
                 │       FastAPI Backend     │
                 │       API Routes          │
                 └─────────────┬─────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
      ┌──────────────┐ ┌──────────────┐ ┌────────────────┐
      │ Historical   │ │ Strategy     │ │ Market Data    │
      │ Data Service │ │ Engine       │ │ Service        │
      └──────┬───────┘ └──────┬───────┘ └───────┬────────┘
             │                │                 │
             ▼                ▼                 ▼
      ┌──────────────┐ ┌──────────────┐ ┌────────────────┐
      │ Excel Dataset│ │ Indicators & │ │ Angel One      │
      │              │ │ Backtester   │ │ SmartAPI       │
      └──────────────┘ └──────────────┘ └────────────────┘
```

The frontend communicates with the backend API. Broker credentials are kept on the backend and are not required by the browser client.

## Getting started

### Prerequisites

- Git
- Docker Desktop with Docker Compose **(recommended)**, or Python 3.10+ and Node.js with npm for local development
- Angel One SmartAPI credentials only if live market-data functionality is required

### Option 1: Run with Docker (recommended)

1. Clone the repository:

   ```bash
   git clone https://github.com/KartikMangalpalli/NIFTY-50-Algorithm-Trading-Web.git
   cd NIFTY-50-Algorithm-Trading-Web
   ```

2. Start Docker Desktop.

3. (Optional) To enable Angel One live market data, copy `.env.example` to `.env` in the repository root and add your own credentials. Leave the values blank to use historical analysis without broker access.

4. Build and start the application:

   ```bash
   docker compose up --build
   ```

5. Open the application:

   | Service | Local URL |
   |---|---|
   | Web dashboard | http://localhost:5173 |
   | Backend health check | http://localhost:8000/api/health |
   | Interactive API documentation | http://localhost:8000/docs |

To stop the containers:

```bash
docker compose down
```

To rebuild after code changes:

```bash
docker compose up --build
```

### Option 2: Run locally

#### 1. Backend

From the repository root, create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install dependencies and start FastAPI:

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

Backend endpoints are available at http://127.0.0.1:8000 and the interactive API documentation is at http://127.0.0.1:8000/docs.

#### 2. Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL printed in the terminal (normally http://localhost:5173).

The frontend uses the local backend URL by default. If a different API address is required, create a local `frontend/.env` file:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Angel One SmartAPI configuration (optional)

Angel One integration is used only for read-only market-data requests.

1. Copy the root `.env.example` file to `.env`.
2. Add your Angel One API key, client code, PIN, and TOTP secret to the local `.env` file.
3. Verify the configured NIFTY 50 exchange and instrument token against Angel One's current instrument master before requesting live data.
4. Restart the backend after changing environment variables.

The following settings are provided in `.env.example`:

- `ANGEL_API_KEY`
- `ANGEL_CLIENT_CODE`
- `ANGEL_PIN`
- `ANGEL_TOTP_SECRET`
- `ANGEL_EXCHANGE`
- `NIFTY50_SYMBOL_TOKEN`
- `NIFTY50_TRADING_SYMBOL`

**Never commit `.env`, publish API credentials, or place broker secrets in frontend environment variables.** The repository tracks only the placeholder `.env.example`.

Historical dataset access, backtesting, strategy comparison, and historical-only signals do not require Angel One credentials. Live quote and candle requests do.

## API reference

The backend exposes the following read-only endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check backend service status |
| GET | `/api/market/nifty50` | Fetch the latest NIFTY 50 market snapshot through Angel One |
| GET | `/api/market/nifty50/candles` | Fetch Angel One candle data; supports `interval` and `days` query parameters |
| GET | `/api/historical/nifty50/summary` | Retrieve dataset summary, coverage, missing-value information, and data refresh status |
| GET | `/api/historical/nifty50/prices` | Retrieve historical OHLCV rows; supports `start_date`, `end_date`, and `limit` |
| GET | `/api/strategies/comparison` | Run and return the six-strategy comparison, metrics, assumptions, and equity curve |
| GET | `/api/strategies/signals` | Return the latest calculated strategy states and supporting indicators |

Interactive request and response schemas are available at:

**http://localhost:8000/docs**

Market-data endpoints require valid Angel One configuration. The historical and strategy research endpoints can operate using the bundled dataset, with historical fallback when live daily candles are unavailable.

## Project structure

```text
NIFTY-50-Algorithm-Trading-Web/
│
├── backend/
│   ├── data/
│   │   └── NIFTY_50_Historical_01012016_to_01012026.xlsx
│   ├── integrations/
│   │   └── angel_one.py
│   ├── modules/
│   │   ├── backtester.py
│   │   ├── data_loader.py
│   │   ├── indicators.py
│   │   └── performance.py
│   ├── routes/
│   │   ├── historical.py
│   │   ├── market.py
│   │   ├── strategies.py
│   │   └── strategy_signals.py
│   ├── services/
│   │   ├── historical_data.py
│   │   ├── market_data.py
│   │   ├── strategy_engine.py
│   │   └── strategy_signals.py
│   ├── tests/
│   ├── config.py
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── package.json
│   ├── vite.config.js
│   ├── nginx.conf
│   └── Dockerfile
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Testing and production build

Run backend tests from the repository root:

```bash
pytest backend/tests -v
```

Create a production frontend build:

```bash
cd frontend
npm run build
```

The Docker setup builds the frontend for production and serves it through Nginx. Docker Compose starts the frontend and backend together and uses a backend health check before starting the frontend service.

## Limitations and responsible use

- The system is designed for research, analysis, and educational demonstration.
- It does **not** place, modify, or cancel orders.
- It does **not** use machine learning to predict future prices.
- Strategy signals are based on daily data and the latest available completed daily close; they are not intraday trading signals.
- Live data availability depends on Angel One credentials, API access, network availability, and a correctly verified instrument token.
- Historical backtest performance is not a guarantee of future returns and does not account for every real-world trading constraint.

---

## Related repository

**Part 1 — Strategy Research and Backtesting:**  
https://github.com/KartikMangalpalli/NIFTY-50-Algorithm-Backtesting-Project

**Part 2 — Web Application (this repository):**  
https://github.com/KartikMangalpalli/NIFTY-50-Algorithm-Trading-Web

