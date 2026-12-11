# Smart Flight Finder – Global Flight Comparison Platform

**Smart Flight Finder** is a modern, full-stack travel comparison platform designed to help travelers search, compare, and discover the cheapest and best flight tickets across airlines and flight data providers worldwide.

---

## 🌟 Key Features

1. **Global Airport Autocomplete (6,071 Verified Hubs)**:
   - Search by **Airport Name** (e.g., *Heathrow*), **City** (e.g., *London*, *Dubai*, *Tokyo*), or **IATA code** (e.g., `JFK`, `LHR`, `DEL`).
   - Powered by the real, verified **OpenFlights** global dataset.
   - Intelligent relevance ranking prioritizing exact IATA and city matches.

2. **Multi-Carrier Price Comparison**:
   - Compare flight prices across major international and regional airlines.
   - Supports **one-way** and **round-trip** flights.
   - Supports **economy**, **premium economy**, **business**, and **first class**.
   - Filter by max price slider, number of stops (direct non-stop vs 1-stop), specific airlines, and departure time windows.
   - Sort by **Cheapest first**, **Fastest first**, **Earliest departure**, or **Latest departure**.

3. **Intelligent Recommendation Engine**:
   - 🏆 **Cheapest Flight**: Highlights the lowest fare and calculates price savings compared to the average.
   - ⚡ **Fastest Journey**: Highlights the quickest travel duration and hours saved.
   - ⭐ **Best Overall Value**: Tri-factor scoring combining price, non-stop convenience, duration, and baggage allowances.
   - Shows relative price difference (e.g., `+$42 vs cheapest`) directly on flight cards.

4. **Interactive Fare Analytics & Dashboard**:
   - Live analytics on total searches, supported carriers, and global airports.
   - Visual **Airline Price Comparison Chart** powered by Recharts.
   - Popular route corridors with 1-click search execution.
   - Complete search history with re-search shortcuts.

5. **User Accounts & Saved Flights (Wishlist)**:
   - User registration and login with secure bcrypt password hashing and signed JWT authentication tokens.
   - Save favorite flight offers to your wishlist with a single click.

6. **Provider Integration & Demo Mode**:
   - Clean, modular provider architecture for **Amadeus API**, **Duffel API**, and **Demo Provider**.
   - If live API credentials are not supplied, the platform runs in a clearly marked **DEMO mode** using physics-consistent great-circle calculations and realistic airline schedules.

---

## 🏗️ Technology Stack

- **Frontend**: React 18, Vite, React Router v6, Tailwind CSS, Lucide React icons, Axios, Recharts.
- **Backend**: Python 3.10+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Uvicorn, Jose JWT, Bcrypt.
- **Database**: PostgreSQL 16 (with connection pooling and indexes).
- **Deployment**: Docker, Docker Compose, Unified Single-Port Hosting, Render.

---

## 🚀 Deployment Options

### Option 1: Unified Local Production (Recommended for Windows)

In this mode, FastAPI directly serves the compiled React production frontend as static assets with client-side SPA routing on a single port (`http://localhost:8000`).

1. **One-Click Run (Double-Click)**:
   - Double-click `start_production.bat` in the project folder.
   
   *Or run via PowerShell:*
   ```powershell
   .\deploy_local.ps1
   ```

2. **Access the application**:
   - **Full Web Application**: [http://localhost:8000](http://localhost:8000)
   - **Interactive API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)
   - **API Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

---

### Option 2: Containerized Deployment (Docker Compose)

Runs the entire stack (PostgreSQL 16 + Multi-Stage Built Full-Stack Application) in isolated Docker containers:

1. Start Docker Desktop on your system.
2. Run:
   ```bash
   docker compose up --build
   ```
3. Open [http://localhost:8000](http://localhost:8000).

---

### Option 3: Cloud Deployment (Render.com)

The project includes an Infrastructure-as-Code specification (`render.yaml`):

1. Push your repository to GitHub or GitLab.
2. Sign in to [Render](https://render.com) and click **New > Blueprint**.
3. Select your repository. Render will automatically:
   - Provision a managed PostgreSQL database.
   - Build the Docker container (compiling React and installing FastAPI).
   - Automatically execute database migrations and seed 6,071 airports.
   - Issue a free SSL certificate (`https://your-app.onrender.com`).

---

### Option 4: Development Mode (Dual Hot-Reload Servers)

If you are developing and modifying code with live hot-reloading:

**Terminal 1 (FastAPI Backend):**
```powershell
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 (React Vite Dev Server):**
```powershell
cd frontend
npm run dev
```
Open [http://localhost:5173](http://localhost:5173).

---

## ⚙️ Connecting Live Flight APIs (Amadeus / Duffel)

By default, the backend runs in **DEMO mode** (`FLIGHT_API_PROVIDER=demo`). To connect live flight data providers:

1. Open `backend/.env`.
2. For **Amadeus**:
   ```ini
   FLIGHT_API_PROVIDER=amadeus
   AMADEUS_CLIENT_ID=your_amadeus_api_key
   AMADEUS_CLIENT_SECRET=your_amadeus_api_secret
   AMADEUS_ENV=test
   ```
3. For **Duffel**:
   ```ini
   FLIGHT_API_PROVIDER=duffel
   DUFFEL_API_TOKEN=your_duffel_token
   ```
4. Restart the backend. If live API credentials encounter rate limits or missing routes, the service automatically falls back gracefully.
