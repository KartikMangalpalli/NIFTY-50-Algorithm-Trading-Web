# NIFTY 50 Algorithm Trading Decision System — Web Application

Part 2 of the NIFTY 50 Algo Trading Decision System. This repository contains the React dashboard and Python API that will reuse the research/backtesting engine from [Part 1](https://github.com/KartikMangalpalli/NIFTY-50-Algorithm-Backtesting-Project).

## Current implementation

- FastAPI backend foundation
- Angel One SmartAPI read-only market-data adapter
- Existing Part 1 Python modules copied into `backend/modules/`
- Bundled NIFTY 50 historical dataset in `backend/data/` (2016–2026)
- Historical summary and OHLCV API endpoints
- No automatic order placement and no ML price prediction

## Backend setup

From the repository root:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r backend/requirements.txt
```

Copy `.env.example` to `.env` and fill in your Angel One SmartAPI credentials locally. Never commit `.env`.

The historical workbook is included in the repository under `backend/data/`; no manual dataset copy is needed.

Start the API:

```bash
uvicorn backend.main:app --reload
```

- Health check: http://127.0.0.1:8000/api/health
- API documentation: http://127.0.0.1:8000/docs
- NIFTY 50 live snapshot (Angel One credentials required): http://127.0.0.1:8000/api/market/nifty50
- Historical dataset summary: http://127.0.0.1:8000/api/historical/nifty50/summary
- Historical OHLCV prices: http://127.0.0.1:8000/api/historical/nifty50/prices?limit=500
- Strategy comparison: http://127.0.0.1:8000/api/strategies/comparison

Market-data endpoints require valid Angel One SmartAPI credentials. The configured NIFTY 50 instrument token must be verified against Angel One's current instrument master before live testing.

## Project structure

```
frontend/                 React application (next development phase)
backend/
  main.py                 FastAPI entry point
  config.py               Environment configuration
  routes/                 HTTP endpoints
  services/               Application services
  integrations/           Angel One SmartAPI adapter
  modules/                Reused Part 1 Python modules
  tests/                  Backend tests
  data/                   Historical NIFTY 50 dataset
.env.example
```

## Security

Credentials and session tokens must remain local in environment variables. Do not send them through chat, commit them to Git, or expose them to the React browser client. All SmartAPI requests are made by the Python backend.


## Frontend dashboard

The React + Vite dashboard is located in `frontend/`. It includes an Overview page, a Strategy Analysis page with individual strategy metrics and cross-strategy comparison, and a Historical Data explorer with date filters, a close-price chart, and OHLCV records. It reads data from the FastAPI backend.

### Run the dashboard locally

Keep the backend running in one terminal:

```bash
uvicorn backend.main:app --reload
```

Open a second terminal from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally http://127.0.0.1:5173).

### Production build

From the `frontend/` directory:

```bash
npm run build
```

The frontend uses `http://127.0.0.1:8000` as its default API base URL. To use another backend URL, create a local `.env` file in `frontend/` with:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The live quote area is optional and depends on valid Angel One API configuration. Historical backtests and strategy comparisons do not require Angel One credentials.

## Run the complete application with Docker

Docker and the Docker Compose plugin are required. Docker Desktop is recommended on Windows.

1. Make sure Docker Desktop is running.
2. From the repository root, copy `.env.example` to `.env` if you want to enable Angel One live quotes.
3. Add your own Angel One credentials to the local `.env` file. Leave the values blank if you only want to use historical data. Never commit this file.
4. Build and start both containers:

```bash
docker compose up --build
```

5. Open the application:
   - Frontend: http://localhost:5173
   - Backend health: http://localhost:8000/api/health
   - Backend API documentation: http://localhost:8000/docs

To stop the application, press `Ctrl+C` in the terminal and run:

```bash
docker compose down
```

To rebuild after code changes:

```bash
docker compose up --build
```

### Docker files

- `backend/Dockerfile`: builds the FastAPI backend image and includes the bundled historical dataset.
- `frontend/Dockerfile`: builds the React application and serves its production files using Nginx.
- `frontend/nginx.conf`: configures frontend routing and the internal API proxy.
- `docker-compose.yml`: starts the backend and frontend together, publishes their local ports, and waits for the backend health check.
- `.dockerignore`: excludes local environments, credentials, caches and generated frontend files from Docker build contexts.

The application remains a research and decision-support system. Docker does not enable automatic order placement. Angel One credentials are optional for historical analysis and required only for live quote functionality.
