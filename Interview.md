# 🎤 Interview.md — SeismoHack: Seismic Link

> **Team Meow** · Full-Stack Earthquake Monitoring & Emergency Response Simulator
>
> A deep-dive documentation of our motivation, tech stack decisions, engineering process, technical challenges, and final results — everything you need to defend this project in an interview.

---

## 📑 Table of Contents

1. [Setting the Background](#-1-setting-the-background)
2. [Technologies Used](#-2-technologies-used)
3. [Action and Process (Technical Deep-Dive)](#-3-action-and-process-technical-deep-dive)
4. [Result](#-4-result)
5. [Appendix: Quick Reference](#-appendix-quick-reference)

---

# 🌍 1. Setting the Background

## 1.1 The Real-Life Problem We Set Out To Solve

**India is one of the most seismically active regions on Earth.** The Indian plate is colliding with the Eurasian plate at roughly 40–50 mm/year, creating the Himalayan arc — a zone responsible for some of the deadliest earthquakes in recorded history: the 2001 Bhuj earthquake (M7.7, ~20,000 deaths), the 2015 Nepal earthquake (M7.8, ~9,000 deaths), and countless smaller tremors throughout the Indo-Gangetic plain and the Andaman-Sunda subduction zone.

The **Indian Seismological Department** (through its real-time earthquake feed at `riseq.seismo.gov.in`) publishes raw seismic data — magnitude, depth, origin time, and epicenter coordinates — within minutes of a detected event. **But here is the gap:** raw seismic parameters alone tell a disaster manager very little about *what to actually do next*.

Consider the difference between these two messages:

```
❌ "Magnitude 6.2 earthquake at 28.61°N, 77.21°E, depth 10 km."
✅ "Magnitude 6.2 earthquake near Delhi. 3 hospitals, 2 schools, and 1 police
    station are within the STRONG impact zone. Urgency: HIGH. Dispatch EMS."
```

The second message is what emergency services actually need. **"Seismic Link"** exists to bridge exactly that gap — from *"an earthquake happened somewhere"* to *"here is precisely what infrastructure is at risk, how urgent each one is, and here is a protocol-compliant alert you can dispatch to the right services."*

## 1.2 The Motivation: Why This Hackathon Idea?

As a team, we asked ourselves: **"What is the most impactful thing we can build in 24-48 hours that is genuinely useful, not just a demo?"**

Three observations drove our decision:

### Observation 1: The data exists but is scattered
India's seismological department publishes live event data publicly. OpenStreetMap has *global* coverage of every hospital, school, police station, power substation, and shelter. Neither is connected to the other. A scraper + geospatial pipeline could fuse them in near-real-time.

### Observation 2: Emergency response follows standards — but nobody practices with real data
The **Common Alerting Protocol (CAP)** is an international standard (OASIS) for emergency alerts. It defines structured fields: `event`, `severity` (Extreme/Severe/Moderate/Minor/Unknown), `urgency` (Immediate/Expected/Future/Past/Unknown), and `target services`. However, there is no free, hackathon-friendly *simulator* where agencies can practice dispatching CAP alerts against *live* seismic events. We decided to build exactly that — a simulation layer layered on real scraped data.

### Observation 3: Machine learning can add genuine decision support
Raw earthquake data → impact zone calculation is pure physics/empirical formulas. But classifying *"which of the 50 nearby infrastructure assets needs attention FIRST?"* is a triage problem — a perfect fit for a lightweight ML classifier. We wanted to demonstrate a complete ML lifecycle: synthetic data generation → training → model export → in-production inference — all within a single coherent project.

### The "TL;DR" motivation statement
> **"Seismic Link turns raw earthquake telemetry into actionable emergency response intelligence — mapping impact zones, triaging critical infrastructure with ML, and simulating CAP alert dispatches — all in one Dockerized full-stack platform."**

## 1.3 What We Decided The System Must Do (Requirements We Set For Ourselves)

Before writing a single line of code, we defined an unambiguous scope:

| # | Capability | Why it matters |
|---|-----------|----------------|
| 1 | **Continuously scrape** real-time earthquake events from the official Indian Seismological Department (RISEQ) | Real data, not hardcoded demos |
| 2 | **Filter** to only *Reviewed* events (ignore preliminary/unverified blips) | Data quality |
| 3 | **Compute impact zones** (strong / moderate / weak radii + areas) using empirical seismic attenuation formulas with depth correction | Quantify the blast radius per event |
| 4 | **Discover critical infrastructure** nearby via OpenStreetMap (hospitals, schools, police, fire, airports, utilities, shelters) | Know what's in danger |
| 5 | **Predict urgency** (High / Medium / Low) per infrastructure asset using an ML model | Triage — prioritize response |
| 6 | **Persist** everything in PostgreSQL (events, infrastructure, system logs) | Auditable history |
| 7 | **Expose a REST API** with pagination + CAP alert dispatch endpoint | Integration surface |
| 8 | **Visualize** on an interactive map with concentric impact zones and color-coded markers | Human decision-making |
| 9 | **Simulate CAP alert dispatch** through a 4-step wizard | Practice emergency protocols |
| 10 | **Ship it in Docker Compose** so the whole stack runs with one command | Reproducible, demo-able |

---

# 🛠️ 2. Technologies Used

## 2.1 The Full Stack At A Glance

| Layer | Technology | Version |
|-------|-----------|---------|
| **Frontend** | React + Vite + Tailwind CSS + Leaflet | React 18, Vite 7, Tailwind 3.4, Leaflet 1.9 |
| **Backend** | FastAPI (Python 3.12) | FastAPI 0.104 |
| **Scraper** | Python async (aiohttp + BeautifulSoup) | Python 3.12 |
| **ML** | scikit-learn RandomForest | RandomForestClassifier (100 estimators) |
| **Geospatial** | OSMnx + Overpass API | osmnx 2.x |
| **Database** | PostgreSQL 15 | asyncpg (REST API) + SQLAlchemy async (Scraper) |
| **Deployment** | Docker Compose + GitHub Actions CI | Docker Compose v2 |

## 2.2 Justifying Every Choice (And What We Rejected)

### 🐍 Python 3.12 — Why Python for Everything Backend?

**Chosen because:**
- **Ecosystem density**: Python has the best libraries for *every* backend concern in this project — `aiohttp` (async HTTP), `BeautifulSoup` (HTML parsing), `osmnx` (OpenStreetMap), `scikit-learn` (ML), `pandas` (data wrangling), `joblib` (model serialization). Mixing these in one language eliminates cross-language boundary friction.
- **Async-native**: Both the scraper (I/O heavy — HTTP + DB) and API (DB-bound) benefit from `asyncio`, avoiding thread-per-request overhead.
- **ML model portability**: The `.pkl` model trained in our `training/` pipeline is *loaded directly by the scraper* in production. Zero serialization glue.

**What we rejected:**
- **Node.js for backend**: While Node is excellent for APIs, its geospatial/ML ecosystem (osmnx equivalent, scikit-learn equivalent) is far weaker. We didn't want to maintain a polyglot backend.
- **Go**: Fast and great concurrency, but no mature OSMnx-like geospatial or sklearn-like ML ecosystem. We'd have to reimplement too much.

### ⚡ FastAPI — Why It Over Flask / Django / Express

**Chosen because:**
- **Native `async/await`**: Our DB layer (asyncpg) and our scraper are both async. FastAPI is one of the few Python frameworks built *around* async from day one. Flask is synchronous by design.
- **Automatic OpenAPI docs**: `/docs` (Swagger UI) and `/redoc` come for free from type-annotated endpoints — a massive demo bonus during a hackathon and a huge DX win.
- **Pydantic validation everywhere**: Request/response schemas are enforced at the boundary. Our `AlertRequest` with enum-constrained fields (`TargetServicesEnum`, `SeverityEnum`, `UrgencyEnum`) means invalid CAP payloads are rejected with a 422 BEFORE touching the DB.
- **Lifespan context manager**: We manage a global async DB connection pool cleanly across app startup/shutdown (`@asynccontextmanager lifespan`).

**What we rejected:**
- **Django**: Batteries-included, but heavy. Admin panel, ORM, migrations, etc. — 90% of which we didn't need. Also synchronous by default (channels/async support is bolted on). Overkill for a focused microservice.
- **Flask**: Lightweight but synchronous. Would require `run_in_executor` hacks for every async DB call.
- **Express (Node)**: Runtime mismatch with the scraper/ML ecosystem as noted above.

### 🗄️ PostgreSQL 15 — Why Over MongoDB / SQLite / MySQL

**Chosen because:**
- **Relational integrity with JSON flexibility**: We model `earthquake_events`, `critical_infrastructures`, and `system_logs` as related tables, but store per-event infrastructure links as a `TEXT[]` array of JSON strings (`critical_structures`). That hybrid (structured core + flexible payload) is exactly what PostgreSQL is great at.
- **`TIMESTAMPTZ`**: Timezone-aware timestamps are essential — earthquake origin times are reported in IST (`Asia/Kolkata`) and we need correct ordering/comparison.
- **`ON CONFLICT DO UPDATE` (UPSERT)**: The scraper re-runs every 5 minutes; we need idempotent inserts keyed on `osm_id`. PostgreSQL native upsert is perfect for that.
- **`JSONB`**: Infrastructure tags (phone, website, operator…) stored as `JSONB` for flexible querying.
- **Proven concurrency**: HANDLES the scraper writing while the API reads without SQLite's "database is locked" problems.

**What we rejected:**
- **MongoDB**: No native joins, no typed enums, document modeling would've made the API's merged response awkward.
- **SQLite**: Single-writer, no network access, unsuitable for a scraper+API multi-process stack.
- **MySQL**: Works, but weaker `JSONB` support and no `TEXT[]` arrays; PostgreSQL's type system is strictly better for this workload.

### 📡 aiohttp + BeautifulSoup — Why For The Scraper

**Chosen because:**
- **aiohttp**: The gold-standard async HTTP client in Python. We reuse one `ClientSession` (with connection pooling, keep-alive, and shared headers) across all scrape cycles instead of opening a fresh TCP connection per request.
- **BeautifulSoup (lxml parser)**: The RISEQ site serves HTML with embedded `data-json` attributes on `.list-view-item.event_list` elements. BeautifulSoup's CSS selector support (`soup.select(...)`) plus robust handling of malformed HTML (typical of government sites) makes extraction trivial without heavy XPath machinery.
- **Browser-like headers**: We set `User-Agent`, `Accept`, `Accept-Language`, `Accept-Encoding`, `Connection: keep-alive`, and `Upgrade-Insecure-Requests` to mimic a real Chrome browser — many server-side scrapers get blocked without this.

**What we rejected:**
- **Selenium/Playwright**: Overkill — the site is server-rendered static HTML, no JS execution needed. Headless browsers are heavy (memory, startup time) and unnecessary.
- **Scrapy**: Powerful framework, but its emphasis on item pipelines / spiders / middleware is more structure than a focused single-page scraper needs. We only fetch ONE page repeatedly.
- **`requests` + `lxml` sync**: Would block the asyncio event loop.

### 🗺️ OSMnx + Overpass — Why For Geospatial Infrastructure Discovery

**Chosen because:**
- **OSMnx** wraps OpenStreetMap's Overpass API with a clean Python API: `ox.features_from_point((lat, lon), tags=tags, dist=radius)` returns a GeoDataFrame of all features matching our tag dictionary within a radius — exactly what we need.
- **No API keys, free, global coverage**: Unlike Google Places or Foursquare, OpenStreetMap needs no billing account and covers even rural India (where earthquakes matter most).
- **Rich tag vocabulary**: OSM's amenity model has `hospital`, `school`, `police`, `fire_station`, `university`, `power_station`, `shelter`, etc. — we map these into our own category enum (hospital / school / government / transport / utilities / emergency).

**The key engineering decision**: The default OSMnx endpoint (`overpass-api.de`) is **frequently slow or unreachable**. We set up a prioritized list of 4 mirrors (`maps.mail.ru`, `overpass-api.de`, `overpass.kumi.systems`, `overpass.osm.jp`) with automatic failover:
```python
_OVERPASS_MIRRORS = [
    'https://maps.mail.ru/osm/tools/overpass/api',
    'https://overpass-api.de/api',
    'https://overpass.kumi.systems/api',
    'https://overpass.osm.jp/api',
]
```
Each failed attempt logs a warning and falls through to the next. We also set a **45-second request timeout** so one dead endpoint can't hang the scrape loop.

**What we rejected:**
- **Google Places API**: Costs money, rate limits aggressively, requires API key management — unacceptable for a hackathon and for global coverage.
- **Mapbox / Bing**: Same key/billing problem.
- **Nominatim (reverse geocoding)**: Not designed for feature-within-radius queries; it's for geocoding addresses.

### 🌲 RandomForestClassifier — Why This ML Model?

**Chosen because:**
- **Handles mixed data natively**: Our features are a mix of continuous (`magnitude`, `depth_km`, `distance_km`), categorical (`category`, `amenity_type`), and binary (`inside_strong_radius`, `inside_empirical_radius`, `inside_max_radius`). RandomForest handles this without extensive scaling (unlike SVMs / kNN which need normalization).
- **Extremely robust on small data**: ~1,000 training rows is tiny. Tree ensembles are far less prone to overfitting than deep neural nets at this scale. 100 estimators + stratified 80/20 split + `random_state=42` gives reproducible ~86% accuracy.
- **Fast inference**: Prediction is O(depth × trees) — microseconds per row. Perfect for the scraper's per-infrastructure classification in the live loop.
- **Interpretable**: Feature importances can be extracted to defend decisions in a demo ("distance-based zone flags dominate the urgency signal").
- **Python ecosystem**: `joblib` serializes the whole pipeline (model + label encoders) into two small `.pkl` files that the production scraper loads in milliseconds.

**What we rejected:**
- **XGBoost / LightGBM**: More hyperparameters, more setup, marginal accuracy gain on 1,000 rows. Overkill.
- **Deep learning (PyTorch/TensorFlow)**: Needs orders of magnitude more data to beat RandomForest on tabular data, plus huge container sizes and slower inference.
- **Logistic Regression**: We tried conceptually — but the relationship between zone bonuses and urgency is non-linear (threshold effects at radius boundaries), and RF captures that naturally.
- **kNN**: Requires storing all training data + scaling; poor generalisation on sparse categoricals.

### 🌐 React 18 + Vite + Tailwind + Leaflet — Why This Frontend Stack?

**React 18** — Chosen because:
- Component model fits our page-per-feature architecture (Dashboard, ImpactMap, Simulation, Logs, Do's&Don'ts) perfectly.
- Rich ecosystem: `react-router-dom` v7, `react-leaflet` v4, `react-leaflet-cluster` v3, custom hooks.
- Hooks (`useState`, `useEffect`, `useCallback`) map naturally to data-fetching UIs.

**Vite 7** — Chosen because:
- **Instant HMR** — critical during hackathon development velocity.
- **Native ESM + tree-shaking** → lean production bundles.
- **Built-in dev proxy**: `/api` and `/health` proxied to `localhost:9001`, eliminating CORS pain in development.
- **Environment-var-driven API URL** (`import.meta.env.VITE_API_URL`) → same codebase works in dev (proxy) and production (Docker build arg `VITE_API_URL=http://localhost:9001`).

**What we rejected:**
- **Create React App**: Officially deprecated, slow, no proxy config without eject.
- **Next.js**: SSR/SSG is unnecessary for a dashboard SPA; adds server complexity to the frontend container.

**Tailwind CSS 3.4** — Chosen because:
- Utility-first classes let us prototype a polished UI in hours, not days.
- First-class **dark mode** support (`dark:` variant) and our `class`-based strategy via `document.body.classList.toggle('dark-mode', darkMode)`.
- Tree-shaking of unused styles at build → tiny CSS in production.
- Pairs with CSS custom properties (`--bg-color`, `--text-color`, `--card-bg`) for thematic theming.

**What we rejected:**
- **Bootstrap**: Opinionated, harder to customize to a dark "command center" aesthetic.
- **Material UI**: Heavy component library, boxy look, poor fit for a custom emergency-operations vibe.
- **Styled-components**: Runtime CSS-in-JS overhead; Tailwind's build-time generation is more performant.

**Leaflet 1.9 + react-leaflet 4** — Chosen because:
- **Lightweight** (~40KB core) vs. heavyweight mapping alternatives.
- **Free**: no API keys, no billing (tile layers from CARTO/Cartocdn).
- **Rich plugin ecosystem**: `react-leaflet-cluster` for marker clustering, `L.divIcon` for custom HTML markers (pulse animations, colored urgency dots, teardrop event pins).
- **Full control**: `<Circle>` components draw our concentric impact zones directly with radius in meters (`max_radius_adj * 1000`), `map.flyTo()` for smooth camera animation.

**What we rejected:**
- **Google Maps JS API**: Requires billing account, API key, and a watermark. Can't render custom cluster divIcons as freely.
- **Mapbox GL**: Brilliant but token-gated; the free tier is limiting.
- **Deck.gl / MapLibre**: More power than needed for zone circles + markers; steeper learning curve.

### 🐳 Docker Compose — Why This Deployment Strategy?

**Chosen because:**
- **Reproducibility**: `docker compose up --build` brings up PostgreSQL 15, the FastAPI REST API, the scraper daemon, and the frontend — with zero local setup beyond Docker itself. For hackathon judging, that's priceless.
- **Service isolation**: Each service has its own `Dockerfile` with `wait-for-it.sh` for startup ordering.
- **Networking**: Services communicate over a private bridge network (`app-network`); Postgres is exposed to the host on `:5432` for debugging; only the frontend (`:9000`) and API (`:9001`) are user-facing.
- **Healthchecks**: `pg_isready` for Postgres, `wget --spider /health` for the API, `wget --spider /` for the frontend — Compose waits for readiness, not just startup. This is a real production-grade pattern.

**What we rejected:**
- **Kubernetes**: Way too heavy for a 4-container hackathon project; no multi-node scaling need.
- **Manual venv setup**: Fragile, non-reproducible, version drift across judge machines.
- **Heroku-style platform**: Hackathon constraints — Docker Compose is self-contained and demoable offline.

### 🏗️ The "Two Async DB Layers" Decision (A Deliberate Trade-Off)

A sharp interviewer will notice we used **asyncpg with raw SQL** in the REST API and **SQLAlchemy async ORM** in the scraper. We did this **deliberately**:

- **REST API (asyncpg + raw SQL)**: Read-heavy, query-optimized. The `get_earthquake_events` method does a single paginated SQL SELECT, then a targeted infrastructure lookup, then merges + sorts in Python by urgency priority (High → Medium → Low). Raw SQL gives us precise control over the JOIN/aggregate behavior, and asyncpg is the *fastest* PostgreSQL driver for Python.
- **Scraper (SQLAlchemy async ORM)**: Write-heavy with complex upserts. The ORM's declarative models (`EarthquakeEvent`, `CriticalInfrastructure`, `SystemLog`) give us type-safe inserts, and we still drop to raw `text()` SQL for the `ON CONFLICT (osm_id) DO UPDATE` upsert and the array-linking query. Best of both worlds.

This also demonstrates two different PostgreSQL Python patterns — something we can discuss confidently in an interview.

### ⚙️ Supporting Ecosystem

| Piece | Role | Why |
|-------|------|-----|
| **GitHub Actions CI** (`.github/workflows/ci.yml`) | Automated pytest + lint on push/PR | Proof of engineering discipline; free for public repos |
| **pytest + FastAPI TestClient** | API unit tests with mocked DB layer | Test without a live database; coverage of pagination, validation, enums |
| **Postman collection** (`SeismoHack.postman_collection.json`) | Documented API calls | Demo + team testing |
| **`scripts/seed_data.py`** | Seeds sample events so the dashboard isn't empty pre-scrape | Instant demo data |
| **`scripts/start_all.bat`** | One-command Windows dev launcher (3 terminals) | Team DX |

---

# ⚙️ 3. Action and Process (Technical Deep-Dive)

## 3.1 System Architecture & Data Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                      DOCKER COMPOSE (app-network)                    │
│                                                                      │
│   ┌────────────┐     HTTP      ┌────────────┐     asyncpg     ┌────┐ │
│   │  Frontend  │ ────────────▶ │ REST API   │ ───────────────▶ │ DB │ │
│   │  (React)   │ ◀──────────── │ (FastAPI)  │ ◀─────────────── │    │ │
│   │  :9000     │   JSON:9001   │  :9001     │                  │:5432│ │
│   └────────────┘               └─────┬──────┘                  └────┘ │
│                                      │                                │
│                               SQLAlchemy async                        │
│                                      ▼                                │
│                               ┌────────────┐   HTTP (Overpass API)    │
│                               │  Scraper   │ ───────────────────────▶ │
│                               │   Bot      │ ◀─────────────────────── │
│                               │  (24/7)    │   GeoDataFrames (OSMnx)  │
│                               └─────┬──────┘                          │
│                                     │                                  │
│                          HTTP (aiohttp)                                │
│                                     ▼                                  │
│                        ┌─────────────────────────┐                     │
│                        │ riseq.seismo.gov.in     │                     │
│                        │ (India Seismo Dept)     │                     │
│                        └─────────────────────────┘                     │
│                                                                        │
│   ML model (.pkl) loaded by scraper for urgency prediction             │
│   Trained offline in /training pipeline, shipped in container image    │
└──────────────────────────────────────────────────────────────────────┘
```

**Full data lifecycle (end-to-end):**

```
RISEQ HTML page
      │  aiohttp GET (browser headers)
      ▼
BeautifulSoup parse .list-view-item.event_list → data-json
      │  filter event_type == "Reviewed"
      ▼
DataProcessor
      │  parse_magnitude_depth → (M, depth_km)
      │  parse_coordinates → (lat, lon)
      │  calculate_radii → empirical/strong/max radius + areas
      │  attach IST timezone (Asia/Kolkata)
      ▼
ScraperBot.run()
      │  filter_new_events (dedupe by event_id)
      │  insert_earthquake_data (SQLAlchemy ORM)
      ▼
For each NEW event:
      │  OSMnx features_from_point(lat, lon, max_radius*1000)
      │     ↳ Overpass mirror fallback (4 endpoints)
      ▼
Critical infrastructure list (hapversine distance, categories, tags)
      │  insert_critical_infrastructure (ON CONFLICT DO UPDATE)
      │  for each asset: ML predict_single({magnitude, depth, distance,
      │                                    category, amenity, zone flags})
      ▼
link_infrastructure_to_earthquake (UPDATE earthquake_events
                                   SET critical_structures = ARRAY[...])
      ▼
system_logs rows: "Seismic Event" + "Map Update"
      │
      ▼  (REST API reads merged data)
FastAPI /api/v1/earthquake-events → React Dashboard + ImpactMap
FastAPI /api/v1/system-logs      → React Logs page
FastAPI /api/v1/send-alert       → writes "Cap Alert" log entry
```

## 3.2 The Scraper Bot — Deep Dive

### The 24/7 Loop (`scrapper/bot/__main__.py`)

```python
SCRAPE_INTERVAL = int(os.getenv('SCRAPER_INTERVAL', '300'))  # default 5 minutes

while True:
    try:
        await bot.run()
    except Exception as e:
        logger.error(f"Unexpected error during scrape cycle: {e}")
    finally:
        # Recreate the bot each cycle so resources (DB/session) are fresh
        bot = ScraperBot()
        await asyncio.sleep(SCRAPE_INTERVAL)
```

**Key design insight — why we recreate the bot every cycle:**
Long-running daemons accumulate stale resources: DB connection pools silently die, aiohttp sessions hold dead sockets, OSMnx caches bloat. By recreating `ScraperBot()` in the `finally` block, every cycle starts with fresh connections. This is a deliberately simple "reap & replace" resilience pattern — no complex connection health monitoring needed. It costs ~100ms of object construction per 5 minutes.

### `ScraperBot.run()` — The Orchestration Pipeline

```python
async def run(self):
    # Step 1: Connect to database (fail fast)
    if not await self.db_manager.test_connection():
        raise Exception("Failed to connect to database")

    # Step 2: Ensure tables exist
    await self.db_manager.create_tables()

    # Step 3: Scrape raw events
    earthquake_events = await self.scraper.fetch_earthquake_data()

    # Step 4: Process → tuples for DB insertion
    processed_rows = await self.processor.process_earthquake_data(earthquake_events)

    # Step 5: Deduplicate & insert
    new_events = await self.db_manager.filter_new_events(processed_rows)
    await self.db_manager.insert_earthquake_data(processed_rows)

    # Step 6: Only NEW events trigger infrastructure discovery
    if new_events:
        await self._process_critical_infrastructure(new_events)
```

**The "only process new events" optimization** is important: OSMnx calls are the slowest operation in the entire pipeline (several seconds each). Re-processing infrastructure for every event on every 5-minute cycle would hammer the Overpass API and bloat the database with duplicate infrastructure rows. By relying on `filter_new_events` (which queries existing `event_id`s) we ensure OSM discovery happens *exactly once per event*.

### `EarthquakeScraper` — aiohttp + BeautifulSoup (`scrapper/bot/scraper.py`)

```python
self.headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ...',
    'Accept': 'text/html,application/xhtml+xml,...',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}
```

**Parsing strategy:**
```python
soup = BeautifulSoup(html_content, 'lxml')
all_data = soup.select(".list-view-item.event_list")
for element in all_data:
    event_data = json.loads(element['data-json'])   # RISEQ embeds event JSON
    if event_data['event_type'] != "Reviewed":
        continue
    earthquake_events.append(event_data)
```

We extract the `data-json` attribute from each `.list-view-item.event_list` DOM node — the site embeds structured JSON directly in HTML attributes, which is far more reliable than text scraping. We also **filter on `event_type == "Reviewed"`**, ignoring preliminary/unreviewed events that often appear and later get corrected.

**Session management:**
```python
async def _get_session(self):
    if self.session is None or self.session.closed:
        self.session = aiohttp.ClientSession(headers=self.headers, timeout=self.timeout)
    return self.session
```

Reusing one `ClientSession` per bot lifetime enables keep-alive, connection pooling, and cookie/header reuse — but we *don't* reuse it across cycles because of the fresh-bot pattern above. `close()` is always called in `ScraperBot.run()`'s `finally`:
```python
finally:
    await self.db_manager.close()
    await self.scraper.close()
```

### `DataProcessor` — The Physics & Parsing Layer (`scrapper/bot/processor.py`)

#### Empirical Seismic Impact Radius Formulas

We use three concentric damage/impact zones, each computed from empirical seismic attenuation formulas with a **depth correction factor**:

```python
depth_correction = math.sqrt(70 / (depth + 10))

empirical_radius_raw = 10 ** (0.43 * magnitude - 1.55)   # moderate damage zone
strong_radius_raw    = 10 ** ((magnitude - 5) / 2)        # strong shaking zone
max_radius_raw       = 10 ** (magnitude - 3)              # maximum perceptible zone
```

**Why these formulas?**
- `10^(0.43·M − 1.55)` is a standard empirical relationship between magnitude and the radius of *perceptible/structural* damage (the "modified Mercalli intensity ≥ V" zone).
- `10^((M − 5)/2)` grows more slowly — representing the *strong* shaking zone that only large quakes expand.
- `10^(M − 3)` grows fastest — the *maximum* radius where any effects can be felt.
- The **depth correction** `√(70 / (depth + 10))` encodes seismology's key insight: **shallow earthquakes cause far more surface damage than deep ones at the same magnitude**. A M6 at 10 km depth is devastating; the same M6 at 300 km depth is barely felt. The `+10` in the denominator prevents division by zero and caps the correction at `√7 ≈ 2.65` for a theoretical 0-km event, while deep events shrink toward a floor.

Then: `area = π × radius²` for each zone.

**Concrete worked example** (M6.2, depth 10 km):
```
depth_correction = √(70/20) = √3.5 ≈ 1.871
empirical_raw = 10^(0.43*6.2 − 1.55) = 10^(1.116) ≈ 13.06 km
strong_raw    = 10^((6.2−5)/2)      = 10^(0.6)   ≈  3.98 km
max_raw       = 10^(6.2−3)          = 10^(3.2)   ≈ 1584.9 km

empirical_adj = 13.06 × 1.871 ≈ 24.44 km   (area ≈ 1,876 km²)
strong_adj    =  3.98 × 1.871 ≈  7.45 km   (area ≈   174 km²)
max_adj       = 1584.9 × 1.871 ≈ 2965 km   (area ≈ 27.6M km²)
```

The `max_adj` for a M6+ is intentionally huge — "maximum perceptible" — so OSM infrastructure discovery uses a truncated version (capped at 50 km in OSMInfrastructureFinder) to keep Overpass queries tractable.

#### String Parsing Robustness

The RISEQ `data-json` gives magnitude/depth and coordinates as human-readable strings:

```python
def parse_magnitude_depth(self, magnitude_depth_str):
    # Input: "M:6.2, Depth:45.00km"
    parts = magnitude_depth_str.split(',')
    magnitude_str = parts[0].split(':')[1].strip()
    depth_str = parts[1].split(':')[1].strip().replace('km', '')
    return float(magnitude_str), float(depth_str)

def parse_coordinates(self, lat_long_str):
    # Input: "28.6139, 77.2090"
    parts = lat_long_str.split(',')
    return float(parts[0].strip()), float(parts[1].strip())
```

Both methods raise on malformed input with descriptive errors — and `process_earthquake_data` catches per-event exceptions so **one malformed event doesn't kill the whole batch**:
```python
except Exception as e:
    error_count += 1
    self.logger.warning(f"Error processing event {i} ...")
    continue
```

#### Timezone Handling

```python
dt_naive = datetime.strptime(origin_time.replace(' IST', ''), "%Y-%m-%d %H:%M:%S")
dt_with_tz = pytz.timezone('Asia/Kolkata').localize(dt_naive)
```

RISEQ reports times as `"2025-03-21 12:34:56 IST"`. We strip `" IST"`, parse, then *localize* with `pytz` to `Asia/Kolkata` — producing a proper `TIMESTAMPTZ`-compatible datetime. This prevents the classic ISO-8601 "naive datetime" bug where timezone-less timestamps get interpreted as UTC.

## 3.3 OpenStreetMap Infrastructure Discovery — The Hardest Technical Problem

**This was the single most challenging piece of the project.** Here's the full story:

### The Problem

1. **OSMnx 2.x is synchronous** — `ox.features_from_point()` blocks the event loop. Called from inside `async def find_critical_infrastructure()`, a slow OSM call would freeze the entire scraper.
2. **The default Overpass endpoint is unreliable** — `overpass-api.de` is notoriously overloaded; requests time out or return 406 (HTTP Not Acceptable) without a proper browser-like User-Agent.
3. **Huge radius queries** — a M7 event's `max_radius_adj` could be ~1,500 km. Querying that radius for *all* hospitals/schools/etc. would time out or return megabytes of data.
4. **Geometry heterogeneity** — OSM features come as Points, Polygons, MultiPolygons, and LineStrings. Extracting a representative lat/lon requires handling every case.
5. **OSM ID shape variance** — some IDs are scalars, some are tuples (when multi-geometry features collide); stringifying naively produces duplicate/colliding keys.

### The Solutions

#### Solution 1: Overpass Mirror Fallback Chain

```python
ox.settings.http_user_agent = os.getenv(
    'OVERPASS_USER_AGENT',
    'SeismoHack/1.0 (educational seismic monitoring; github.com/tejassvic/SeismoHack)',
)
ox.settings.http_referer = os.getenv('OVERPASS_REFERER', 'https://github.com/tejassvic/SeismoHack')
ox.settings.requests_timeout = int(os.getenv('OVERPASS_TIMEOUT', '45'))

_OVERPASS_MIRRORS = [
    'https://maps.mail.ru/osm/tools/overpass/api',   # fastest/most reliable first
    'https://overpass-api.de/api',
    'https://overpass.kumi.systems/api',
    'https://overpass.osm.jp/api',
]
```

```python
def _query_amenities(self, lat, lon, radius, tags):
    last_error = None
    for endpoint in _OVERPASS_MIRRORS:
        try:
            ox.settings.overpass_url = endpoint       # point OSMnx at this mirror
            gdf = ox.features_from_point((lat, lon), tags=tags, dist=radius)
            if not gdf.empty:
                return gdf
            return gdf
        except Exception as e:
            last_error = e
            self.logger.warning(f"Overpass endpoint {endpoint} failed: {e}")
            continue
    return pd.DataFrame()   # all 4 failed
```

We also set a **browser-like User-Agent and Referer globally** because Overpass 406-rejects requests without them. The `OVERPASS_URL` env var lets an operator force a priority endpoint.

#### Solution 2: Radius Capping

```python
max_radius = 50000  # 50km max
if radius > max_radius:
    self.logger.warning(f"Radius {radius}m exceeds maximum {max_radius}m, limiting")
    radius = max_radius
```

A 50 km cap keeps Overpass queries within server limits while still covering the realistic "strong + moderate" zones for nearly all events. Beyond 50 km, the infrastructure is too dispersed to triage anyway.

#### Solution 3: Handling Async Blocking

The blocking `osmnx` call inside an async method is managed by accepting it (the scraper has no other concurrent work during this phase — the loop is fundamentally sequential per event) and keeping the request timeout tight (45s). If we needed true concurrency, we'd wrap it in `asyncio.to_thread(ox.features_from_point, ...)`; we document that as a known optimization path rather than implementing it prematurely. (Interview honesty: "We knew a sync call was blocking; the scraper's per-cycle work is inherently serial, so we accepted it but bounded the damage with a 45s timeout and mirror failover.")

#### Solution 4: Geometry → Coordinate Extraction

```python
def _extract_coordinates(self, geometry, default_lat, default_lon):
    # Point
    if hasattr(geometry, 'x') and hasattr(geometry, 'y'):
        return {'latitude': geometry.y, 'longitude': geometry.x}
    # Polygon / MultiPolygon → centroid
    if hasattr(geometry, 'centroid'):
        c = geometry.centroid
        return {'latitude': c.y, 'longitude': c.x}
    # LineString etc → first coordinate (note: coords are (lon, lat)!)
    if hasattr(geometry, 'coords'):
        coords = list(geometry.coords)
        if coords:
            lon, lat = coords[0]
            return {'latitude': lat, 'longitude': lon}
    # Fallback to epicenter
    return {'latitude': default_lat, 'longitude': default_lon}
```

Note the **`(lon, lat)` ordering trap** in Shapely `coords` — a classic geospatial bug that silently swaps axes. We explicitly handle it.

#### Solution 5: OSM ID Normalization & Haversine Distance

```python
osmid = row.get('osmid', idx)
if isinstance(osmid, tuple):
    osm_id_str = f"{osmid[0]}_{osmid[1]}"   # tuple → "node_12345"
else:
    osm_id_str = str(osmid)
```

Two OSM features can collide on the same `osmid` scalar (e.g., a ways and a relation sharing an ID); the tuple form hashes both components so our `osm_id` remains unique in the DB (it's a `UNIQUE` column backing the upsert).

For distances, we implement the **haversine formula** ourselves:

```python
def _calculate_distance(self, lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return c * 6371000   # Earth radius in meters
```

We implemented haversine over pulling in `geopy` — it's 5 lines, zero dependencies, and we control edge cases (returns `0.0` on failure rather than crashing).

#### Solution 6: Category Mapping

The raw OSM `amenity` tag → our internal category enum:

```python
'hospital'/'clinic'/...      → 'hospital'
'school'/'university'/'college' → 'school'
'police'/'fire_station'/'government' → 'government'
'airport'/'railway_station'/'bus_station' → 'transport'
'power_station'/'water_treatment'/'gas_station' → 'utilities'
'emergency_phone'/'shelter'/'refuge' → 'emergency'
```

This normalization is what makes ML feature `category` a stable, low-cardinality enum shared between training and production.

## 3.4 The ML Pipeline — From Synthetic Data to Production Inference

### Why Synthetic Data?

Real-world reality: during a hackathon, the scraper might find 0–5 live events, *and* for each event the actual OSM infrastructure discovery may return few labeled samples. We'd have no labels for "urgency" anyway — there's no ground-truth urgency dataset publicly available. So we built a **generative model** of what urgency *should* be, encoded as a scoring formula, and used it to synthesize 1,000 training records.

### `training/producer.py` — The Synthetic Data Generator

**Config:**
```python
NUM_EVENTS = 20          # simulated earthquakes
INFRA_PER_EVENT = 50     # infrastructure assets per quake
# → 20 × 50 = 1,000 records
```

**Criticality scores per category:**
```python
infra_scores = {
    'hospital': 2.0,   'school': 1.0,
    'government': 1.5, 'transport': 1.8,
    'utilities': 1.2,  'emergency': 1.9,
}
```
Hospitals score highest because a damaged hospital during a quake is a double-disaster (healthcare loss compounds casualties). This is domain knowledge baked into the generative model.

**The urgency scoring formula:**
```python
def compute_zone_bonus(distance, strong_r, empirical_r, max_r):
    if distance < strong_r:    return 3.0
    elif distance < empirical_r: return 2.0
    elif distance < max_r:     return 1.0
    else:                      return 0.0

def compute_urgency_score(magnitude, depth_km, category_score, zone_bonus):
    return (1.5 * zone_bonus) + (1.2 * magnitude) + category_score - (0.01 * depth_km)
```

Breaking it down:
- `1.5 × zone_bonus` — **proximity tier dominates**: being in the strong zone is the single biggest driver.
- `1.2 × magnitude` — seismic strength linearly adds pressure.
- `category_score` — hospitals/emergency are inherently more urgent.
- `−0.01 × depth_km` — deeper quakes penalized: less surface damage.

**Classification thresholds:**
```python
def classify(score):
    if score >= 15:  return "High"
    elif score >= 10: return "Medium"
    else:            return "Low"
```

**Important design detail — the generator reuses the SAME radius formulas as the production scraper:**
```python
empirical_radius_raw = 10 ** (0.43 * magnitude - 1.55)
strong_radius_raw = 10 ** ((magnitude - 5) / 2)
max_radius_raw = 10 ** (magnitude - 3)
depth_correction = math.sqrt(70 / (depth_km + 10))
```
This guarantees **train/production feature consistency** — the same physics formulas generate both the training labels and the live features the inference code sees. A mismatch here would silently degrade production accuracy.

**Zone flags** are stored as 0/1 integers:
```python
inside_strong = 1 if distance_km < strong_radius else 0
inside_empirical = 1 if strong_radius <= distance_km < empirical_radius else 0
inside_max = 1 if empirical_radius <= distance_km < max_radius else 0
```

### `training/train.py` — The RandomForest Training

```python
# Encode categoricals
for col in ['category', 'amenity_type', 'urgency_level']:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col])
    label_encoders[col] = le

X = df.drop(columns=['urgency_score', 'urgency_level'])  # features
y = df['urgency_level']                                   # target

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y     # stratified!
)

clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)
```

Key decisions:
- **`stratify=y`**: Ensures the class distribution (High/Medium/Low) is preserved in train/test — critical with only 1,000 rows, or the test set could randomly miss a class.
- **`random_state=42`**: Reproducibility — the exact same model can be retrained by anyone.
- **Drop `urgency_score`**: The score is the *continuous* label that produced the discrete class; including it would be target leakage.
- **100 estimators**: Sweet spot of variance reduction vs. training time for 1,000 rows.

**Evaluation:** ~86% accuracy with a classification report and confusion matrix (printed to console, heatmap shown with seaborn).

**Serialization:**
```python
joblib.dump(clf, "./urgency_model.pkl")
joblib.dump(label_encoders, "./label_encoders.pkl")
```
Two tiny files. The label encoders are **mandatory** — the production inference path *must* transform categorical strings to the exact same integer codes as training, or predictions are garbage.

### Production Inference (`scrapper/bot/ml_model.py`)

```python
module_dir = os.path.dirname(os.path.abspath(__file__))
model = joblib.load(os.path.join(module_dir, "..", "urgency_model.pkl"))
label_encoders = joblib.load(os.path.join(module_dir, "..", "label_encoders.pkl"))

FEATURE_COLUMNS = [
    "magnitude", "depth_km", "distance_km",
    "category", "amenity_type",
    "inside_strong_radius", "inside_empirical_radius", "inside_max_radius"
]

def preprocess(record):
    category_enc = label_encoders['category'].transform([record['category']])[0]
    amenity_enc  = label_encoders['amenity_type'].transform([record['amenity_type']])[0]
    return [ record['magnitude'], record['depth_km'], record['distance_km'],
             category_enc, amenity_enc,
             record['inside_strong_radius'],
             record['inside_empirical_radius'],
             record['inside_max_radius'] ]

def predict_single(input_dict):
    row = preprocess(input_dict)
    df = pd.DataFrame([row], columns=FEATURE_COLUMNS)
    pred = model.predict(df)[0]
    return label_encoders['urgency_level'].inverse_transform([pred])[0]  # back to "High"
```

**Critical robustness concern we documented:** `LabelEncoder.transform` raises `ValueError` on *unseen categories*. If OSM returns an amenity type never seen in training (say a new tag), `predict_single` would crash. The production mitigation: category mapping in `osm.py` already buckets 17 amenities into 6 stable categories (`hospital`, `school`, `government`, `transport`, `utilities`, `emergency`, `other`) — so `category` is always within the training vocabulary. `amenity_type` could theoretically see a new value; we accept this as a known edge case (mitigated by the low cardinality of OSM amenity tags we query) and it's wrapped in the per-event try/except in `_process_critical_infrastructure`.

### How The Scraper Builds ML Features (`scrapper/bot/bot.py`)

```python
ml_input = {
    "magnitude": magnitude,
    "depth_km": depth,
    "distance_km": infra_data.get('distance_km', 'Unknown'),
    "category": infra_data.get('category', 'Unknown'),
    "amenity_type": infra_data.get('amenity_type', 'Unknown'),
    "inside_strong_radius": distance_km < strong_radius_adj,
    "inside_empirical_radius": strong_radius_adj <= distance_km < empirical_radius_adj,
    "inside_max_radius": empirical_radius_adj <= distance_km < max_radius_adj,
}
urgency = predict_single(ml_input)
```

Notice the zone flags are computed **exactly as in training**: `distance_km < strong_radius`, etc. — consistency preserved.

## 3.5 The Database Layer — Schema & Query Design

### Schema (`restapi/database.py` + `scrapper/bot/database.py`)

```sql
CREATE TABLE earthquake_events (
    event_id VARCHAR PRIMARY KEY,
    event_name TEXT,
    origin_time TIMESTAMPTZ,
    latitude FLOAT, longitude FLOAT,
    event_type VARCHAR,
    is_intensity BOOLEAN,
    magnitude FLOAT, depth_km FLOAT,
    empirical_radius_adj FLOAT, strong_radius_adj FLOAT, max_radius_adj FLOAT,
    empirical_area FLOAT, strong_area FLOAT, max_area FLOAT,
    critical_structures TEXT[],           -- array of JSON strings
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE critical_infrastructures (
    id SERIAL PRIMARY KEY,
    osm_id VARCHAR UNIQUE,                 -- unique → upsert target
    name TEXT, category VARCHAR, amenity_type VARCHAR,
    latitude FLOAT, longitude FLOAT,
    geometry_type VARCHAR, geometry_data TEXT,
    tags JSONB,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE system_logs (
    id SERIAL PRIMARY KEY,
    date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR CHECK (event_type IN ('Seismic Event', 'Map Update', 'Cap Alert')),
    description TEXT
);
```

**Why `critical_structures TEXT[]` instead of a proper join table?** This was a deliberate schema trade-off:
- Pro: single UPDATE statement links all infrastructure to an event; the events query is one table read; the API response shape is 1:1 with the model.
- Con: it's denormalized. But the payloads are small (~a few KB), and the scraper is the ONLY writer, so no concurrency anomalies.
For a hackathon, denormalized JSON-in-array was the right call; we'd normalize to a join table if we needed historical event↔infra relationships with an audit trail.

### The Critical UPSERT (`scrapper/bot/database.py`)

```python
INSERT INTO critical_infrastructures (
    osm_id, name, category, amenity_type, latitude, longitude,
    geometry_type, geometry_data, tags
) VALUES (..., :tags)
ON CONFLICT (osm_id) DO UPDATE SET
    name = EXCLUDED.name,
    category = EXCLUDED.category,
    ...
```

This makes infrastructure insertion **idempotent** — re-scraping the same OSM feature updates its metadata instead of creating a duplicate. The `osm_id UNIQUE` constraint backs the conflict detection.

### The API's "Merge & Sort" Query Flow (`restapi/database.py`)

```python
# 1. Count + paginated SELECT ordered by origin_time DESC
total_count = await self.connection.fetchval("SELECT COUNT(*) FROM earthquake_events")
events = await self.connection.fetch("""
    SELECT ... FROM earthquake_events
    ORDER BY origin_time DESC LIMIT $1 OFFSET $2
""", page_size, offset)

# 2. For each event, parse critical_structures (TEXT[] of JSON strings)
raw = event_dict['critical_structures']
critical_structures = [json.loads(s) if isinstance(s, str) else s for s in raw]

# 3. Collect all osm_ids → one targeted query (no N+1)
osm_ids = [e['osm_id'] for e in critical_structures]
infrastructure = await self.get_infrastructure_for_earthquake(osm_ids)  # WHERE osm_id = ANY($1)

# 4. Merge infra details with event link data, sort by urgency priority
urgency_order = {"High": 0, "Medium": 1, "Low": 2}
merged = [{**item, **infra_index.get(item['osm_id'], {})} for item in critical_structures]
sorted_data = sorted(merged, key=lambda x: urgency_order.get(x["urgency"], 99))
```

**The N+1 avoidance is a point of pride:** rather than querying infrastructure per-event (which would be `page_size` extra queries), we batch all `osm_id`s across the page into ONE `WHERE osm_id = ANY($1::text[])` query in `get_infrastructure_for_earthquake`, then merge in Python. Interviewers love this.

### Pagination Math

```python
'total_pages': (total_count + page_size - 1) // page_size
```
Ceiling division — page 1..N with the final page possibly partial. Validation caps `page_size` at 100 via `le=100` in both FastAPI's `Query` and Pydantic's `Field`.

## 3.6 The REST API — FastAPI Deep Dive (`restapi/main.py`)

### Lifespan Management

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_manager
    db_manager = DatabaseManager()
    if not await db_manager.connect():
        raise Exception("Failed to connect to database")
    await db_manager.create_table_if_not_exists()
    yield
    if db_manager:
        await db_manager.disconnect()
```

The app **fails fast at startup** if the DB is unreachable (raised inside lifespan aborts startup), then creates tables if missing, and cleanly disconnects on shutdown. No orphan connections when the container is killed.

### Request-ID Middleware & Structured Logging

```python
request_id_var: ContextVar[str] = ContextVar('request_id', default='')

@app.middleware("http")
async def request_logging_middleware(request, call_next):
    request_id = str(uuid.uuid4())[:8]
    request_id_var.set(request_id)
    # ... log request with method/path/query_params
    start_time = time.time()
    response = await call_next(request)
    # ... log status_code + duration_ms
    response.headers['X-Request-ID'] = request_id
    return response
```

**Why?** Distributed tracing — the request ID propagates through context variables into every log line from that request (thanks to `JSONFormatter` reading `request_id_var`), and is echoed back in the `X-Request-ID` response header. When the scraper, API, and frontend are all containerized, correlating a failing request across components is trivial.

The custom `JSONFormatter` produces machine-parseable JSON logs:
```python
log_entry = {
    'timestamp': datetime.utcnow().isoformat() + 'Z',
    'level': record.levelname,
    'logger': record.name,
    'message': record.getMessage(),
    'module': record.module,
    'function': record.funcName,
    'line': record.lineno,
    # + request_id (if set), exception info, and any custom `extra` fields
}
```

This is production-grade observability — each log line is a self-contained JSON object ready for ELK/Datadog-style aggregation.

### CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
`*` origins for hackathon simplicity. In production we'd lock this to the frontend origin. (We also eliminate CORS entirely in dev via Vite's proxy, so in practice the browser only hits same-origin.)

### Endpoint Inventory & Design Choices

| Endpoint | Method | Design notes |
|----------|--------|--------------|
| `/` | GET | API info + version + endpoint map |
| `/api/v1/earthquake-events` | GET | Pagination via `?page=&page_size=` (ge=1, le=100), ordered by origin_time DESC, infra merged+sorted by urgency |
| `/api/v1/system-logs` | GET | Paginated, plus `stats` object (seismic/map/cap counts) computed with 3 COUNT queries |
| `/api/v1/send-alert` | POST | Pydantic-enforced CAP payload; writes a `Cap Alert` system_log |
| `/health` | GET | Executes `SELECT 1` against the live connection; returns healthy/degraded states |
| `/docs`, `/redoc` | GET | Auto-generated Swagger/ReDoc |

### The CAP Alert Endpoint (`POST /api/v1/send-alert`)

**Pydantic-enforced payload:**
```python
class AlertRequest(BaseModel):
    event_id: str = Field(..., description="Unique identifier of the seismic event")
    area_description: str = Field(..., description="Description of the affected area")
    target_services: TargetServicesEnum  # Police | Fire Department | Hospitals | EMS | Public Broadcast
    severity: SeverityEnum               # Extreme | Severe | Moderate | Minor | Unknown
    urgency: UrgencyEnum                 # Immediate | Expected | Future | Past | Unknown
```

**Behavior:** formats a human-readable log description:
```
CAP Alert issued for event_id '...' | Affected Area: ... | Target Services: Police | Severity: Severe | Urgency: Immediate
```
then inserts a `system_logs` row with `event_type='Cap Alert'`. Returns `{"message": "Alert dispatched and logged successfully", "status": "success"}`. Invalid enums → automatic 422; missing fields → 422. This mirrors real CAP semantics (severity of impact vs. urgency of response are separate concepts — interviewers may probe that distinction!).

### The Global Exception Handler

```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(status_code=500, content={"error": "Internal server error", "detail": str(exc)})
```

Catches anything the explicit try/except blocks miss, logs the full traceback in JSON, and returns a structured error rather than a bare FastAPI stack trace.

## 3.7 The Frontend — React Deep Dive

### App Shell (`frontend/src/App.jsx`)

- **Router**: `BrowserRouter` with 6 routes: Dashboard (`/`), ImpactMap (`/impact/:eventId?`), CAP Simulation (`/simulate`), System Logs (`/logs`), Do's & Don'ts (`/dosanddonts`), and 404 catch-all.
- **Dark mode state**:
```js
const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem('darkMode');
    return saved ? JSON.parse(saved) : false;
});
useEffect(() => {
    document.body.classList.toggle('dark-mode', darkMode);
    localStorage.setItem('darkMode', JSON.stringify(darkMode));
}, [darkMode]);
```
Persisted to localStorage, applied via `body.dark-mode` class which flips all CSS custom properties defined in `App.css` (`--bg-color`, `--text-color`, `--card-bg`, etc.).
- **API health monitoring**: polls `${API_BASE_URL}/health` every 30 seconds, displays a pulsing status indicator (All Systems Operational / Degraded / API Offline). This makes a *visible* system-health check part of the UI — great for a demo.
- **Loading screen**: rendered until the first health check passes (min 500ms for animation), using a dedicated `LoadingScreen` component.
- **Responsive sidebar**: mobile overlay + `lg:static` drawer with slide transitions.

### Personalization via `useUsageTracker`

```js
const STORAGE_KEY = 'seismo_usage_tracker';
// tracks { page: { count, lastVisited, firstVisited } }
// exposes: trackPage(page), trackInteraction(key), getSortedPages(), getSortedInteractions()
```

The sidebar **sorts nav items by visit frequency** — frequently-used pages float to the top, with the top page badged "top". The ImpactMap additionally tracks `seismo_frequent_events` in localStorage, and frequently-viewed earthquakes get an amber ring in the event selector. This is a subtle, memorable product detail: *the app adapts to how the operator uses it.*

### Dashboard / Home (`frontend/src/pages/Home.jsx`)

- Fetches `/api/v1/earthquake-events?page=1&page_size=10` (+ pagination controls).
- **Skeleton loading states** via `EventCardSkeleton` with shimmer animation — no jarring blank page.
- **Stat cards** at the top: total events, max magnitude observed, etc. Computed client-side from the API response.
- **Expandable event cards**: click to expand `critical_infrastructure`, showing each asset with urgency color-coding and the "View on Map" link routing to `/impact/{event_id}`.
- **Auto-refresh toggle**: refetches on an interval (`APP_CONFIG.AUTO_REFRESH_INTERVAL = 30000` ms) when enabled — constant "live" feel.
- Pull-to-refresh style manual refresh button.

### Impact Map (`frontend/src/pages/ImpactMap.jsx`) — The Showpiece

**Leaflet default-icon fix** (the famous react-leaflet v4 gotcha):
```js
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: '.../marker-icon-2x.png',
  iconUrl: '.../marker-icon.png',
  shadowUrl: '.../marker-shadow.png',
})
```
Without this, Leaflet's markers render as broken-image icons in bundlers. We document it because it's a rite of passage for react-leaflet users.

**Custom `L.divIcon` markers:**

- **Event pins** — teardrop shape (border-radius `50% 50% 50% 0` + `rotate(-45deg)`), red gradient, white dot center; selected event animates with `pulse-glow` keyframes:
```js
animation: ${isSelected ? 'pulse-glow 1.5s ease-in-out infinite' : 'none'}
```
- **Infrastructure markers** — colored circles by urgency: `#ef4444` red = High, `#f59e0b` amber = Medium, `#10b981` emerald = Low (16/12/10 px sizes, white border + glow shadow).

**Concentric impact zones** via react-leaflet `<Circle>`:
```js
<Circle center={[lat, lon]} radius={event.max_radius_adj * 1000}
        pathOptions={{ color: '#eab308', fillOpacity: 0.08, dashArray: '8, 4' }} />
<Circle center={[lat, lon]} radius={event.empirical_radius_adj * 1000}
        pathOptions={{ color: '#f97316', fillOpacity: 0.12 }} />
<Circle center={[lat, lon]} radius={event.strong_radius_adj * 1000}
        pathOptions={{ color: '#ef4444', fillOpacity: 0.15, weight: 3 }} />
```
Yellow dashed = max (weakest), orange = moderate, red bold = strong. Radius in meters, converted from km (`* 1000`).

**Marker clustering** via `react-leaflet-cluster`:
```js
<MarkerClusterGroup chunkedLoading iconCreateFunction={(cluster) => {
    const count = cluster.getChildCount();
    let colorClass = 'cluster-small';
    if (count > 100) colorClass = 'cluster-large';
    else if (count > 50) colorClass = 'cluster-medium';
    return L.divIcon({ html: `<div class="custom-cluster-icon ${colorClass}">${count}</div>`, ... });
}}>
```
`chunkedLoading` prevents UI freeze when injecting thousands of markers; custom cluster icons show aggregate counts with size-threshold-dependent styling.

**Smooth camera navigation:**
```js
function MapController({ selectedEvent, flyTo }) {
    const map = useMap();
    useEffect(() => {
        if (selectedEvent && flyTo) {
            map.flyTo([selectedEvent.latitude, selectedEvent.longitude], 12, {
                duration: 1.2, easeLinearity: 0.25
            });
        }
    }, [selectedEvent, map, flyTo]);
    return null;
}
```
This sub-component uses `useMap()` (react-leaflet v4 context) — so we can `flyTo` declaratively from React state without refs.

**Event selector sidebar**: urgency filter badges (All/High/Med/Low), per-event cards with magnitude gradient (magnitude ≥7 red, ≥5 orange, ≥3 amber, else blue), infrastructure count, frequent-event amber ring, and a stats strip (Events / Max Mag / Avg Depth).

**Map legend**: impact-radius colors with live km values from `selectedEvent`, plus urgency color dots.

**Dark-mode-aware popups**: `EnhancedPopup` reads `darkMode` prop and switches text/border colors via inline styles.

**Empty/error/loading states**: spinner, error card with retry, "No events available" empty state.

### CAP Simulation Wizard (`frontend/src/pages/Simulation.jsx`)

4 steps, each with guarded progression:
1. **Event Details** — pick the target earthquake from the fetched events list.
2. **Affected Area** — free-text `area_description`.
3. **Alert Configuration** — choose `target_services` (5 options with emoji icons: 👮 Police, 🔥 Fire, 🏥 Hospitals, 🚑 EMS, 📢 Public Broadcast), `severity` (red/orange/amber/yellow chips with descriptions), and `urgency`.
4. **Review & Dispatch** — a read-only preview card showing every field, then POST to `/api/v1/send-alert`.

```js
const payload = { event_id, area_description, target_services, severity, urgency };
const res = await fetch(`${API_BASE_URL}/api/v1/send-alert`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
});
```
On success, shows a confirmation state with the API's message. Validation is front-end enforced (step gating) AND back-end enforced (Pydantic enums) — defense in depth.

### System Logs (`frontend/src/pages/Logs.jsx`)

- Fetches `/api/v1/system-logs` with pagination.
- **Stats cards**: total, Seismic Events, Map Updates, CAP Alerts (from the API `stats` object).
- **Event-type filter badges**: All / Seismic Event / Map Update / Cap Alert — client-side filtering over the fetched page.
- **Expandable description rows**: long CAP alert strings toggle between truncated and full with a Set of expanded IDs.
- **CSV export**: built client-side — the logs array is converted to CSV and downloaded via a Blob URL. No server dependency:
```js
// converts JSON logs to CSV string, Blob → URL.createObjectURL → <a download>
```

### Do's & Don'ts (`frontend/src/pages/DosAndDonts.jsx`)

Educational content with expandable phase cards (Before / During / After earthquake). Pure static React — no data fetching. Adds the "educational" dimension to the emergency platform.

## 3.8 Docker Compose Orchestration (`docker-compose.yml`)

### Service Graph & Startup Ordering

```
         ┌─────────┐
         │   db    │  postgres:15 + pgdata volume + pg_isready healthcheck
         └────┬────┘
              │ depends_on: db (service_healthy)
      ┌───────┴────────┐
      ▼                ▼
  restapi           scrapper
  :9001             (internal)
  wait-for-it db:5432 → uvicorn
  healthcheck: wget /health
      │
      │ depends_on: restapi (service_started)
      ▼
  frontend  :9000 (serve -s dist -l 9000)
```

**The dependency chain is health-aware:**
- `db` → `pg_isready -U postgres` every 5s (3s timeout, 5 retries).
- `restapi` → runs `./wait-for-it.sh db:5432 -- uvicorn main:app ...` so uvicorn doesn't start before Postgres accepts connections; then its own healthcheck hits `/health`.
- `scrapper` → same `wait-for-it.sh` gate before `python -m bot`.
- `frontend` → built with build-arg `VITE_API_URL=http://localhost:9001`, served as a static SPA by `serve -s dist -l 9000`.

**Why `wait-for-it.sh` AND healthchecks?** The script provides the *entry-point* gate (don't even try to boot the app); healthchecks let Compose report readiness to `depends_on: condition:` and restart unhealthy containers. Layer 1 = "process can start", Layer 2 = "process is actually serving".

### Environment Configuration

| Variable | Default | Used by |
|----------|---------|---------|
| `DB_NAME` | `earthquake_db` | restapi + scrapper |
| `DB_USER` / `DB_PASSWORD` | `postgres` / `mysecret` | restapi + scrapper |
| `DB_HOST` | `localhost` (dev) / `db` (Docker) | restapi + scrapper |
| `DB_PORT` | `5432` | restapi + scrapper |
| `SCRAPER_INTERVAL` | `300` (seconds) | scrapper |
| `OVERPASS_URL` (optional) | — forces endpoint | scrapper |
| `OVERPASS_TIMEOUT` | `45` (seconds) | scrapper |
| `VITE_API_URL` | empty (dev proxy) / `http://localhost:9001` (build) | frontend |

## 3.9 Testing & CI

### API Unit Tests (`restapi/tests/test_api.py`)

Using `pytest` + FastAPI `TestClient` with a **fully mocked database layer** — no live Postgres needed:

```python
def create_mock_db_manager():
    mock = MagicMock(spec=DatabaseManager)
    mock.connect = AsyncMock(return_value=True)
    mock.disconnect = AsyncMock()
    mock.create_table_if_not_exists = AsyncMock(return_value=True)
    # ... all async methods mocked
    return mock
```

Test coverage (from the test file + README):
- Root (`/`) returns endpoint map
- Health endpoint (`/health`) healthy state
- `GET /api/v1/earthquake-events` — success, pagination validation (page < 1 → 422, page_size > 100 → 422)
- `GET /api/v1/system-logs` — success + stats shape
- `POST /api/v1/send-alert` — success, missing fields → 422, invalid enums → 422
- `X-Request-ID` header presence
- `DataProcessor` unit tests: area calculation, radii formulas, magnitude/depth parsing, coordinate parsing, validation, statistics

### GitHub Actions CI

`.github/workflows/ci.yml` runs automated lint + pytest on every push/PR to the repository — external validation that the codebase is healthy.

## 3.10 Technical Challenges Master Table — Everything An Interviewer Might Probe

| # | Challenge | How We Solved It | What We Learned |
|---|-----------|------------------|-----------------|
| 1 | **Overpass API unreliability** (default endpoint times out / 406s) | 4-mirror fallback chain with automatic failover; browser-like UA/Referer; 45s timeout | Distributed systems need graceful degradation, not just retries |
| 2 | **OSMnx is synchronous inside async code** | Accepted & bounded: serial per-event work + tight timeout; documented `asyncio.to_thread` as the future opt-in path | Know when to accept a sync call vs. engineer concurrency |
| 3 | **Huge radius queries (M7+ → 1,500km radius)** | 50 km cap on OSM queries with warning logs | Cap expensive external calls by domain reasoning |
| 4 | **Duplicate events across 5-min scrape cycles** | `filter_new_events` dedupes by `event_id` BEFORE insert; only new events trigger OSM/ML work | Idempotency is non-negotiable for daemons |
| 5 | **Duplicate OSM features** | `osm_id UNIQUE` + `ON CONFLICT DO UPDATE` upsert | Use DB constraints rather than app-level checks for uniqueness |
| 6 | **Multi-geometry OSM objects (Polygon/LineString/Multi)** | Geometry-type dispatch: Point → x/y, Polygon → centroid, LineString → first coord (careful lon/lat ordering) | Geodata is messy; normalize at the boundary once |
| 7 | **OSM `osmid` collisions (tuple shapes)** | Normalize tuple IDs to `"type_id"` strings | Data-shape normalization early prevents key collision pain later |
| 8 | **Naive timestamps / IST awkwardness** | `pytz.timezone('Asia/Kolkata').localize(...)` on stripped `" IST"` strings | Always timezone-localize at the boundary |
| 9 | **Target leakage in ML** | Dropped `urgency_score` and `urgency_level` from features; trained only on `X` | ML hygiene: keep score/label out of the feature matrix |
| 10 | **Unseen categories breaking `LabelEncoder.transform`** | Bucketed 17 amenities → 6 stable categories in `osm.py`; try/except around per-event ML | Constrain model inputs to the training vocabulary |
| 11 | **Train/production feature drift** | Producer.py reuses the exact radar formulas + zone-flag logic as production processor | Mirror feature engineering exactly between train & infer |
| 12 | **N+1 query problem in events API** | `WHERE osm_id = ANY($1::text[])` batch lookup + Python-side merge/sort | Think in queries-per-page, not queries-per-row |
| 13 | **Broken Leaflet default icons in react-leaflet v4** | Manual `Icon.Default.mergeOptions` with CDN image URLs | The famous react-leaflet v4 gotcha |
| 14 | **1000+ markers freezing the map** | `MarkerClusterGroup` with `chunkedLoading` + custom cluster icons | Render strategies matter at scale |
| 15 | **Dark mode flash on load** | Theme class applied in `useEffect` + persisted on every toggle to localStorage | Acceptable for hackathon; production would inline the initial class in `<head>` |
| 16 | **CORS pain in dev** | Vite proxy (`/api`, `/health` → `localhost:9001`) so browser sees same-origin | Proxy beats middleware for dev ergonomics |
| 17 | **API startup race with DB** | `wait-for-it.sh` + `depends_on: condition: service_healthy` + `/health` probes | Health-gated startup ordering is the correct Compose pattern |
| 18 | **Scraper process stabilization over 24/7 uptime** | Recreate bot each cycle (fresh DB & HTTP sessions); per-event try/except so one bad event can't kill a batch | Simple "reap & replace" beats complex health-monitoring code |
| 19 | **Real data scarcity for ML labels** | Synthetic data generator with a defensible domain scoring formula | Data engineering skill: build generative models when labels are absent |
| 20 | **Small dataset overfitting risk** | RandomForest + stratified split + random_state seeding | Choose models appropriate to data scale |
| 21 | **Structured logging correlation** | `ContextVar` request IDs + custom JSONFormatter + `X-Request-ID` header | Observability design: logs that are machine-parseable AND traceable |
| 22 | **Pydantic enum validation for CAP** | `TargetServicesEnum`, `SeverityEnum`, `UrgencyEnum` on the request model → automatic 422s | Validate at the API boundary, not deep in business logic |

---

# 🏁 4. Result

## 4.1 What We Delivered

**Seismic Link** is a complete, Dockerized, full-stack earthquake monitoring and emergency response simulation platform. End-to-end, the system:

1. **Scrapes live earthquake events 24/7** from the official Indian Seismological Department (RISEQ) feed — magnitude, depth, epicenter, origin time, reviewed-status.
2. **Computes empirical impact zones** (strong / moderate / weak) with depth-corrected radii and areas — turning a magnitude into a spatial blast radius.
3. **Discovers critical infrastructure** within each impact zone via OpenStreetMap/OSMnx — hospitals, schools, police stations, fire stations, airports, utilities, shelters — with haversine distances and normalized categories.
4. **Triage with ML** — a RandomForest urgency classifier (≈86% accuracy on our synthetic benchmark) labels every infrastructure asset **High / Medium / Low**.
5. **Persists everything** in PostgreSQL — events, deduplicated infrastructure, and an audit trail of system logs.
6. **Serves it through a typed REST API** — paginated events + infrastructure (sorted by urgency), paginated logs + stats, and a CAP-alert dispatch endpoint with enum-validated payloads.
7. **Visualizes it beautifully** — an interactive Leaflet map with animated event pins, concentric impact circles, urgency-coded marker clusters, a dark-mode alert-system UI, live health status, skeleton loading, and accessiblity-conscious responsive layout.
8. **Simulates emergency protocols** — a 4-step CAP dispatch wizard targeting Police / Fire / Hospitals / EMS / Public Broadcast with severity and urgency semantics matching the real standard.
9. **Runs anywhere with one command** — `docker compose up --build`, gated by healthchecks and wait-for-it ordering.
10. **Is tested and CI'd** — pytest with mocked DB, GitHub Actions on every PR, Postman collection for API exploration.

## 4.2 Demo Flow (What You'd Show a Judge)

```
1.  Dashboard  → real events from RISEQ, skeleton loads, stat cards, expandable infra
2.  Impact Map → click event pin → flyTo animation → 3 concentric zones appear
                 → cluster markers → filter by urgency → popup shows name/category/distance/urgency
3.  Simulation → 4-step CAP wizard → dispatch → see "Cap Alert" appear instantly in System Logs
4.  Logs       → stats cards (seismic/map/cap counts), filter badges, CSV export
5.  Do's&Don'ts→ educational layer
6.  Dark mode  → one click transforms the entire command-center aesthetic
```

The **killer demo moment**: dispatch a CAP alert from the Simulation, then immediately open the System Logs page and click filter "Cap Alert" — the log appears instantly because both read/write hit the same PostgreSQL `system_logs` table. The full pipeline demo in 30 seconds.

## 4.3 What Worked Well

- **The architecture held up end-to-end.** Scraper → processor → OSM → ML → DB → API → React is a long chain, and every link worked under Docker Compose with health-gated startup.
- **Synthetic data + ML lifecycle.** We demonstrated a complete ML iteration loop (generate → train → evaluate → serialize → infer in production) — a genuinely rare thing to see in a hackathon.
- **Observability.** JSON structured logs + request IDs + `/health` endpoint + live status indicator in the UI.
- **"Personalization" memory.** The usage tracker sorting nav items and badge-ing frequent events is a memorable, humanizing detail.

## 4.4 What We'd Improve (Honest Self-Critique)

| Area | Current | Better |
|------|---------|--------|
| **Real-time updates** | Auto-refresh polling (30s interval) | WebSockets / SSE push from backend to frontend |
| **OSM blocking calls** | Serial sync OSMnx calls (bounded by timeout) | `asyncio.to_thread` or a dedicated worker queue; geospatial indexing in PostGIS |
| **ML data** | 1,000 synthetic rows, ~86% | Real labeled data from post-event damage assessments; cross-validation; calibration curves; class-wise precision/recall analysis |
| **Alerting** | Simulated CAP write to logs | Actual CAP XML generation + SMS/email dispatch via Twilio/NDMA-style gateways |
| **Denormalized `critical_structures` array** | Fast + simple | Proper join table once event↔infra history queries become a requirement |
| **Scale** | Single Postgres, single scraper | Queue (Redis/RabbitMQ), multiple scraper workers, read replicas |
| **Auth** | None | OAuth + role-based access for emergency operations centers |
| **Hardening** | `allow_origins=["*"]` | Locked CORS origin; rate limiting; API keys |
| **Test coverage** | API + processor only | Frontend component tests, scraper integration tests, load tests |

## 4.5 Key Numbers

| Metric | Value |
|--------|-------|
| Services in Docker Compose | 4 (db, restapi, scrapper, frontend) |
| API endpoints | 6 (+ auto docs) |
| Scrape interval | 300 s (configurable) |
| Overpass mirrors with fallback | 4 |
| OSM amenity tags queried | 17 |
| ML training samples | 1,000 (20 events × 50 infra) |
| ML accuracy (synthetic benchmark) | ~86% |
| Model estimators | 100 |
| Model artifacts | 2 × `.pkl` (~KB each) |
| Impact zones per event | 3 (strong / moderate / max) + areas |
| CAP enum dimensions | 3 (target service, severity, urgency) |
| System log types | 3 (Seismic Event / Map Update / Cap Alert) |
| Frontend pages | 5 + NotFound |
| Test files | `restapi/tests/test_api.py` (+ processor tests) |

## 4.6 Final Pitch (The One-Paragraph Answer)

> **SeismoHack's "Seismic Link" is a full-stack earthquake emergency response simulator that converts raw seismological data from India's official monitoring agency into actionable intelligence.** An async Python scraper continuously ingests live quake reports; a data processor computes depth-corrected empirical impact radii; OSMnx discovers critical infrastructure within those zones; a RandomForest classifier triages each asset's urgency; and a FastAPI-backed React dashboard lets emergency operators visualize impact maps, drill down into at-risk hospitals and schools, and practice dispatching CAP-standard alerts to Police, Fire, EMS, and Public Broadcast. The entire stack — PostgreSQL, scraper, API, and frontend — ships in Docker Compose with health-gated startup, JSON structured logging with request tracing, paginated APIs, and CI testing. **It's a complete demonstration of the entire data lifecycle: scrape → process → geolocate → model → store → serve → visualize → act.**

---

# 📎 Appendix: Quick Reference

## A. How To Run

### Docker (recommended)
```bash
git clone https://github.com/tejassvic/SeismoHack.git
cd SeismoHack
docker compose up --build
# Frontend: http://localhost:9000
# API:      http://localhost:9001/docs
```

Seed sample data:
```bash
docker compose exec restapi python -c "import sys; sys.path.insert(0, '/app'); from scripts.seed_data import seed; import asyncio; asyncio.run(seed())"
```

### Manual (Windows dev)
```bat
scripts\start_all.bat
```
Opens three terminals: REST API (:9001), Scraper Bot, Frontend (Vite).

## B. API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/earthquake-events?page=1&page_size=10` | Paginated events + infrastructure (sorted High→Low urgency) |
| GET | `/api/v1/system-logs?page=1&page_size=10` | Paginated logs + stats |
| POST | `/api/v1/send-alert` | CAP alert dispatch (enum validated) |
| GET | `/health` | DB + app health |
| GET | `/docs` / `/redoc` | Interactive API docs |

## C. Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | earthquake_db / postgres / mysecret / localhost / 5432 | Postgres config |
| `SCRAPER_URL` | `https://riseq.seismo.gov.in/riseq/earthquake` | Data source |
| `SCRAPER_INTERVAL` | `300` | Scrape cadence (seconds) |
| `OVERPASS_URL` | — | Force Overpass endpoint |
| `OVERPASS_TIMEOUT` | `45` | Overpass request timeout (s) |
| `VITE_API_URL` | empty → same-origin proxy | Frontend API base |

## D. Key Formulas (Memorize These)

```
depth_correction = √(70 / (depth_km + 10))

empirical_radius = 10^(0.43·M − 1.55) × depth_correction   # moderate zone
strong_radius    = 10^((M − 5) / 2)   × depth_correction   # strong zone
max_radius       = 10^(M − 3)         × depth_correction   # max zone

area = π × radius²

urgency_score = 1.5·zone_bonus + 1.2·magnitude + category_score − 0.01·depth_km
  zone_bonus: strong=3.0, moderate=2.0, weak=1.0, outside=0.0
  High ≥ 15, Medium ≥ 10, Low < 10

haversine: a = sin²(Δφ/2) + cos φ1 · cos φ2 · sin²(Δλ/2); c = 2·asin(√a); d = c·6371000
```

---

<div align="center">

**Built with ❤️ by Team Meow for SeismoHack**

*Interview-ready. Every decision defensible. Every line explained.*

</div>