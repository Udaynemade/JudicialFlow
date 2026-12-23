# JudicialFlow — Judicial Case Prioritization System

A full-stack research prototype that combines transparent fuzzy-style scoring with a Genetic Algorithm (GA) to propose a hearing sequence. It is a scheduling-support demonstration only, not a legal decision system.

## What is included

- **React + Vite + JavaScript** responsive web interface
- **Tailwind CSS**, Lucide icons and Recharts
- **Python + FastAPI** backend and interactive API documentation
- Explainable 0–100 score using case age, severity, complexity, public interest and vulnerability
- Genetic Algorithm scheduler (tournament selection, order crossover, swap mutation and elitism)
- Baseline comparisons against priority sorting, FIFO and shortest-hearing-first
- Optional OpenAI-powered plain-language explanations, with deterministic fallback if no API key is configured
- MongoDB persistence when available; in-memory demo mode otherwise
- Pytest tests and Docker Compose configuration

## Easiest setup on Windows

### Requirements

1. Install **Python 3.11 or newer** from https://www.python.org/downloads/ and enable **Add Python to PATH** during installation.
2. Install **Node.js 20 or newer** from https://nodejs.org/ (npm is included).
3. Internet access is needed the first time to install packages.

### Run

1. Extract the ZIP to a normal writable folder (not inside the ZIP preview).
2. Double-click **`START_WINDOWS.bat`**.
3. Wait for package installation and the two terminal windows to open.
4. Open **http://localhost:5173** if the browser does not open automatically.
5. API documentation is at **http://localhost:8000/docs**.

Keep the backend and frontend terminal windows open while using the app. The application can run in demo mode without MongoDB and without an AI key. If setup stops with an error, check that Python and Node.js are installed correctly and run `START_WINDOWS.bat` again.

## Run on macOS/Linux

Install Python 3.11+, Node.js 20+, and npm. In a terminal, run:

```bash
chmod +x START_MAC_LINUX.sh
./START_MAC_LINUX.sh
```

Open http://localhost:5173. Stop the processes with Ctrl+C.

## Run with Docker (optional)

Install Docker Desktop and make sure Docker Compose is enabled. From this folder run:

```bash
docker compose up --build
```

Then open http://localhost:5173. API docs: http://localhost:8000/docs. Stop with `docker compose down`; use `docker compose down -v` only if you also intend to remove the database volume.

## Optional AI setup

AI explanations work with a rule-based fallback by default. To enable OpenAI explanations:

1. Copy `backend/.env.example` to `backend/.env`.
2. Put your key in `OPENAI_API_KEY` and optionally change `OPENAI_MODEL`.
3. Restart the backend.

**Never put the API key in frontend code or commit `backend/.env` to GitHub.** The app does not require an API key to start or demonstrate its core algorithms.

## Run tests

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
```

## API endpoints

- `GET /api/health`
- `GET /api/cases`
- `POST /api/cases`
- `GET /api/cases/{case_id}`
- `DELETE /api/cases/{case_id}`
- `POST /api/optimize`
- `POST /api/ai/explain`

## Important limitations and responsible use

- The initial case records are synthetic examples, not real judicial records.
- The score is a transparent research-prototype formula, not an officially approved court policy.
- The scheduler models a simplified weighted waiting-time objective. It does not model all real constraints such as judge availability, jurisdiction, statutory deadlines, adjournments, party availability, accessibility or court-specific rules.
- AI explanations can be inaccurate and must be reviewed. Do not use this prototype to predict legal outcomes or replace judicial discretion.
- Do not enter personal, confidential or live case information into the demo.
- Before making research claims, run repeatable experiments, preserve the outputs, and report the actual results and limitations.
