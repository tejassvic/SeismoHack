# SeismoHack — Seismic Link: Earthquake Monitoring & Emergency Response Simulator

<div align="center">

**Team Meow** | Hackathon Project

[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://reactjs.org)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python)](https://python.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql)](https://postgresql.org)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?logo=leaflet)](https://leafletjs.com)
[![ML](https://img.shields.io/badge/ML-RandomForest-F7931E?logo=scikit-learn)](https://scikit-learn.org)

</div>

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Components](#-components)
  - [Scraper Bot](#scraper-bot)
  - [REST API](#rest-api)
  - [Frontend](#frontend)
  - [ML Training Pipeline](#ml-training-pipeline)
- [Quick Start](#-quick-start)
- [Manual Setup](#-manual-setup)
- [API Reference](#-api-reference)
- [Data Flow](#-data-flow)
- [ML Model Details](#-ml-model-details)
- [Configuration](#-configuration)
- [Testing](#-testing)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🌟 Overview

**Seismic Link** is a full-stack earthquake monitoring and emergency response simulation platform built for the SeismoHack hackathon. It scrapes real-time earthquake data from the Indian Seismological Department, analyzes impact zones using empirical seismic formulas, maps critical infrastructure (hospitals, schools, police stations, etc.) via OpenStreetMap, and predicts infrastructure urgency using a machine learning model.

The system simulates **CAP (Common Alerting Protocol)** dispatch workflows, enabling emergency services to practice coordinated disaster response.

## ✅ Key Features

- 🔄 **Real-time earthquake scraping** from the Indian Seismological Department (RISEQ)
- 🗺️ **Interactive impact maps** with concentric radius zones (strong/moderate/weak)
- 🏥 **Critical infrastructure detection** via OpenStreetMap (OSMnx)
- 🤖 **ML-powered urgency prediction** (High / Medium / Low) for affected infrastructure
- 📊 **Dashboard** with paginated event list and expandable infrastructure details
- 📋 **System logs** tracking seismic events, map updates, and CAP alerts
- 🚨 **CAP notification simulation** with target service, severity, and urgency configuration
- 🌗 **Dark mode** support throughout the UI
- 📖 **Educational** Do's and Don'ts page for earthquake safety
- 🐳 **Docker Compose** deployment for all services
- 📥 **CSV export** of system logs

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Docker Compose Stack                     │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐              │
│  │ Frontend │───▶│ REST API │───▶│PostgreSQL│              │
│  │  :9000   │◀───│  :9001   │◀───│  :5432   │              │
│  └──────────┘    └────┬─────┘    └──────────┘              │
│                       │                                     │
│                       │                                     │
│                ┌──────▼──────┐                              │
│                │Scraper Bot  │                              │
│                │  (Internal) │                              │
│                └──────┬──────┘                              │
│                       │                                     │
│                ┌──────▼──────┐                              │
│                │  RISEQ.gov  │  ◀── India Seismo Dept       │
│                └─────────────┘                              │
└─────────────────────────────────────────────────────────────┘
```

### Service Communication

| Service | Port | Protocol | Description |
|---------|------|----------|-------------|
| **Frontend** | 9000 | HTTP | React SPA (served by Vite / `serve`) |
| **REST API** | 9001 | HTTP | FastAPI backend |
| **PostgreSQL** | 5432 | TCP | Database (exposed to host) |
| **Scraper Bot** | — | Internal | Periodic scraping daemon |

---

## 📁 Project Structure

```
SeismoHack/
├── docker-compose.yml          # Multi-service orchestration
├── .gitignore                  # Root ignore patterns
├── README.md
├── scripts/
│   ├── seed_data.py            # Database seed script (sample data)
│   └── start_all.bat           # Launch all services in separate terminals (Windows)
│
├── frontend/                   # React SPA (Vite + Tailwind + Leaflet)
│   ├── src/
│   │   ├── App.jsx             # Router + sidebar layout + dark mode
│   │   ├── App.css             # Global styles & theme variables
│   │   ├── index.css           # Tailwind directives
│   │   ├── main.jsx            # React entry point
│   │   ├── config.js           # API URL + app config
│   │   ├── components/
│   │   │   └── NotificationToast.jsx   # Toast notification context
│   │   ├── hooks/
│   │   │   └── useUsageTracker.js      # Page-usage personalization
│   │   └── pages/
│   │       ├── Home.jsx        # Dashboard with event list
│   │       ├── ImpactMap.jsx   # Leaflet map with zones + markers
│   │       ├── Simulation.jsx  # CAP alert wizard
│   │       ├── Logs.jsx        # System logs viewer + CSV export
│   │       ├── DosAndDonts.jsx # Earthquake safety guide
│   │       ├── LoadingScreen.jsx
│   │       └── NotFound.jsx
│   ├── public/                 # Static assets (images, favicon)
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js          # Dev proxy to REST API (:9001)
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── .dockerignore / .gitignore
│
├── restapi/                    # FastAPI backend
│   ├── main.py                 # API routes + app setup
│   ├── database.py             # Async PostgreSQL (asyncpg)
│   ├── models.py               # Pydantic request/response schemas
│   ├── logger.py               # Structured JSON logging
│   ├── requirements.txt
│   ├── env_example.txt         # Example environment variables
│   ├── Dockerfile
│   ├── wait-for-it.sh
│   └── tests/                  # API + processor unit tests
│
├── scrapper/                   # Async scraping bot
│   ├── bot/
│   │   ├── bot.py              # ScraperBot orchestrator
│   │   ├── scraper.py          # HTTP scraper (aiohttp + BeautifulSoup)
│   │   ├── processor.py        # Data processing + radius calculations
│   │   ├── database.py         # SQLAlchemy async ORM
│   │   ├── osm.py              # OpenStreetMap integration (OSMnx)
│   │   ├── ml_model.py         # ML urgency prediction (RandomForest)
│   │   ├── logger.py           # Logging setup
│   │   └── __main__.py         # Entry point (python -m bot)
│   ├── requirements.txt
│   ├── urgency_model.pkl       # Trained ML model
│   ├── label_encoders.pkl      # Label encoders for categorical features
│   ├── Dockerfile
│   └── wait-for-it.sh
│
└── training/                   # ML model training pipeline
    ├── producer.py             # Synthetic data generator
    ├── train.py                # RandomForest training script
    ├── predict.py              # Standalone inference utility
    ├── validator.py            # Data visualization / validation
    ├── complex_synthetic_urgency.csv  # 1,000-row training dataset
    ├── urgency_model.pkl
    └── label_encoders.pkl
```

---

## 🧩 Components

### Scraper Bot

An **async Python application** that runs **24/7** in an infinite loop, scraping on a configurable interval (default 300 seconds) and recreating itself each cycle so database/session resources stay fresh. The entry point (`scrapper/bot/__main__.py`) uses a `while True` loop with `SCRAPER_INTERVAL` (seconds) between cycles.

**Workflow:**
1. **Scrape** — Fetches HTML from `riseq.seismo.gov.in/riseq/earthquake` using `aiohttp`, parses with BeautifulSoup, and extracts `data-json` attributes from `.list-view-item.event_list` elements
2. **Filter** — Only processes events with `event_type == "Reviewed"`
3. **Process** — Parses magnitude/depth and coordinates, calculates impact radii using empirical formulas:
   - `empirical_radius = 10^(0.43 × M − 1.55) × √(70 / (depth + 10))`
   - `strong_radius = 10^((M − 5) / 2) × √(70 / (depth + 10))`
   - `max_radius = 10^(M − 3) × √(70 / (depth + 10))`
   - Corresponding areas: `π × radius²`
4. **Store** — Inserts new events into PostgreSQL (deduplicated by `event_id`)
5. **Infrastructure** — For each new event, queries OpenStreetMap via OSMnx for critical infrastructure (hospitals, schools, police, fire stations, airports, utilities, shelters) within the calculated max radius
6. **Predict Urgency** — Runs the ML model on each infrastructure item to classify urgency (High / Medium / Low)
7. **Link** — Stores infrastructure-to-event relationships in the database's `critical_structures` array
8. **Log** — Logs seismic events and map updates to the `system_logs` table
9. **Repeat** — Retry logic with configurable attempts and delay

### REST API

Built with **FastAPI** with async PostgreSQL via `asyncpg`, JSON-structured logging, request-ID tracking for distributed tracing, and CORS enabled for the frontend.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info with available endpoints |
| `/api/v1/earthquake-events` | GET | Paginated earthquake events with infrastructure |
| `/api/v1/system-logs` | GET | Paginated system logs with stats |
| `/api/v1/send-alert` | POST | Simulate a CAP alert dispatch |
| `/health` | GET | Health check (DB connection status) |
| `/docs` | GET | Interactive Swagger documentation |
| `/redoc` | GET | ReDoc documentation |

**Query Parameters:**
- `page` (int, default=1) — Page number (1-based)
- `page_size` (int, default=10, max=100) — Items per page

### Frontend

Built with **React 18 + Vite + Tailwind CSS + Leaflet**, featuring dark mode support persisted to `localStorage`.

**Pages:**
1. **Dashboard** (`/`) — Paginated list of earthquake events with magnitude, depth, time, and expandable critical infrastructure details with urgency color-coding; auto-refresh toggle; skeleton loading states
2. **Impact Map** (`/impact/:eventId?`) — Interactive Leaflet map with:
   - Earthquake event pin markers with pulse animation on selection
   - Concentric impact-radius circles (yellow=weak, orange=moderate, red=strong)
   - Marker clustering for infrastructure points
   - Color-coded urgency markers (red/amber/green)
   - Event sidebar with urgency filter and usage-based sorting
   - Popup cards with full event/infrastructure metadata
3. **CAP Simulation** (`/simulate`) — 4-step wizard to dispatch CAP alerts with target service, severity, and urgency selection plus a review preview
4. **System Logs** (`/logs`) — Paginated log table with stats cards, event-type filter badges, expandable descriptions, and CSV export
5. **Do's and Don'ts** (`/dosanddonts`) — Earthquake safety educational content with expandable phase cards

### ML Training Pipeline

The ML model predicts **urgency level** (High / Medium / Low) for critical infrastructure from:

**Features:**
- `magnitude` — Earthquake strength
- `depth_km` — Earthquake depth
- `distance_km` — Distance from infrastructure to epicenter
- `category` — Infrastructure category (hospital, school, government, etc.)
- `amenity_type` — Specific amenity type
- `inside_strong_radius` / `inside_empirical_radius` / `inside_max_radius` — Boolean zone flags

**Model:** `RandomForestClassifier` (100 estimators), trained on 1,000 synthetic records (20 events × 50 infrastructure items). Achieves ~86% accuracy on the test set.

---

## 🚀 Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended) — simplest path
- **OR** Python 3.12+ and Node.js 18+ (manual, see below)
- **PostgreSQL 15** (for manual setup)

### Docker Deployment (Recommended)

```bash
# Clone the repository
git clone https://github.com/tejassvic/SeismoHack.git
cd SeismoHack

# Start all services (build first time)
docker compose up --build

# Access the application
# Frontend: http://localhost:9000
# API:      http://localhost:9001
# API Docs: http://localhost:9001/docs
```

To seed the database with sample data (before the scraper finds real events):

```bash
docker compose exec restapi python -c "import sys; sys.path.insert(0, '/app'); from scripts.seed_data import seed; import asyncio; asyncio.run(seed())"
```

---

## 🔧 Manual Setup

### 1. REST API (FastAPI)

```bash
cd restapi
pip install -r requirements.txt

# Windows (cmd)
set DB_NAME=earthquake_db
set DB_USER=postgres
set DB_PASSWORD=mysecret
set DB_HOST=localhost
set DB_PORT=5432

uvicorn main:app --host 0.0.0.0 --port 9001 --reload
```

### 2. Scraper Bot

```bash
cd scrapper
pip install -r requirements.txt

# Set the same DB environment variables as above
python -m bot
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite's dev server proxies `/api` and `/health` to `http://localhost:9001` automatically.

### 4. One-Command Windows Launch

From the repo root:

```bat
scripts\start_all.bat
```

This opens three separate terminal windows: REST API (port 9001), Scrapper Bot, and Frontend (Vite dev server).

---

## 📊 API Reference

### Earthquake Events

```http
GET /api/v1/earthquake-events?page=1&page_size=10
```

**Response:**
```json
{
  "events": [
    {
      "event_id": "20250321123456",
      "event_name": "EQ-2025-03-21-123456",
      "origin_time": "2025-03-21T12:34:56+05:30",
      "latitude": 28.6139,
      "longitude": 77.2090,
      "magnitude": 5.2,
      "depth_km": 10.0,
      "empirical_radius_adj": 45.67,
      "strong_radius_adj": 22.34,
      "max_radius_adj": 89.12,
      "critical_infrastructure": [
        {
          "osm_id": "node_12345",
          "name": "City Hospital",
          "category": "hospital",
          "urgency": "High",
          "distance_km": 3.5
        }
      ]
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 10,
    "total_count": 50,
    "total_pages": 5
  }
}
```

### System Logs

```http
GET /api/v1/system-logs?page=1&page_size=10
```

**Response includes:** `logs` array, `pagination` info, and `stats` (`seismic_event_count`, `map_update_count`, `cap_alert_count`).

### Send CAP Alert

```http
POST /api/v1/send-alert
Content-Type: application/json
```

**Request body:**
```json
{
  "event_id": "20250321123456",
  "area_description": "Delhi NCR, including Ghaziabad and Noida",
  "target_services": "Police",
  "severity": "Severe",
  "urgency": "Immediate"
}
```

Valid enums:
- `target_services`: `Police`, `Fire Department`, `Hospitals`, `Emergency Medical Services`, `Public Broadcast`
- `severity`: `Extreme`, `Severe`, `Moderate`, `Minor`, `Unknown`
- `urgency`: `Immediate`, `Expected`, `Future`, `Past`, `Unknown`

**Response:** `{"message": "Alert dispatched and logged successfully", "status": "success"}`

### Health Check

```http
GET /health
```

**Response:** `{"status": "healthy", "database": "connected"}`

---

## 🔄 Data Flow

```
RISEQ Website (riseq.seismo.gov.in)
        │
        ▼
┌─────────────────┐
│  Scraper Bot    │  (async loop)
│  - fetch HTML   │
│  - parse JSON   │
│  - filter events│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  DataProcessor  │
│  - calc radii   │
│  - calc areas   │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌─────────────────┐
│Postgres│ │ OSMnx           │
│Events  │ │ (critical infra)│
│Table   │ │                 │
└────────┘ └────────┬────────┘
                    │
                    ▼
           ┌─────────────────┐
           │ ML Model        │
           │ (urgency pred.) │
           └────────┬────────┘
                    │
                    ▼
           ┌─────────────────┐
           │ Postgres        │
           │ (infra linked)  │
           └────────┬────────┘
                    │
                    ▼
           ┌─────────────────┐
           │ REST API        │
           │ (serves frontend)│
           └────────┬────────┘
                    │
                    ▼
           ┌─────────────────┐
           │ React Frontend  │
           │ (Dashboard/Map) │
           └─────────────────┘
```

---

## 🤖 ML Model Details

### 1. Generate Synthetic Data (`training/producer.py`)

- 20 earthquake events with random magnitudes (4.5–9.0) and depths (5–300 km)
- 50 infrastructure items per event with random amenity types
- Urgency score: `(1.5 × zone_bonus) + (1.2 × magnitude) + category_score − (0.01 × depth_km)`
- Classified by thresholds: `≥15 = High`, `≥10 = Medium`, `<10 = Low`

### 2. Train Model (`training/train.py`)

1. Loads `complex_synthetic_urgency.csv`
2. Label-encodes categorical features (`category`, `amenity_type`, `urgency_level`)
3. Trains a `RandomForestClassifier` with 100 estimators
4. Reports ~86% accuracy with a confusion matrix
5. Exports `urgency_model.pkl` and `label_encoders.pkl`

### 3. Inference

- **In the scraper:** `scrapper/bot/ml_model.py` loads the model and provides `predict_single(input_dict)` / `predict_bulk(dict_list)`
- **Standalone:** `training/predict.py` for manual/testing predictions

---

## ⚙️ Configuration

### Environment Variables (REST API & Scraper)

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_NAME` | `earthquake_db` | PostgreSQL database name |
| `DB_USER` | `postgres` | PostgreSQL user |
| `DB_PASSWORD` | `mysecret` | PostgreSQL password |
| `DB_HOST` | `localhost` / `127.0.0.1` | Database host (use `db` in Docker) |
| `DB_PORT` | `5432` | Database port |
| `SCRAPER_URL` | `https://riseq.seismo.gov.in/riseq/earthquake` | Earthquake data source URL |
| `SCRAPER_INTERVAL` | `300` | Seconds between scrape cycles (bot runs 24/7) |
| `VITE_API_URL` | (empty → same-origin) | Frontend API URL (set at build time) |

---

## 🧪 Testing

The `restapi/tests` directory contains unit tests using `pytest` + FastAPI `TestClient` with a mocked database layer.

```bash
cd restapi
pytest -v
```

Test coverage includes:
- Root & health endpoints
- Earthquake events pagination (valid/invalid params)
- System logs pagination & stats
- CAP alert dispatch (success, missing fields, invalid enums)
- Request-ID header presence
- `DataProcessor` calculations (area, radii, magnitude/depth parsing, coordinates, validation, statistics)

---

## 🤝 Contributing

This is a hackathon project by **Team Meow**. For improvements, suggestions, or bug reports, please open an issue or pull request on GitHub.

### Development Tips

- Run the REST API with `--reload` for hot-reloading during development
- Use the Vite dev server (port 5173) which proxies API calls to `:9001`
- Keep the `training/` pipeline in sync with `scrapper/bot/ml_model.py` if you retrain the model
- Use `scripts\start_all.bat` on Windows to launch all Dev servers at once

---

## 📄 License

MIT License.

---

<div align="center">
Built with ❤️ by Team Meow for SeismoHack
</div>