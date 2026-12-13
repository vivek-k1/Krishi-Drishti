# KrishiDrishti

Hyperlocal climate, crop contingency, fertilizer stoichiometry, and harvest timing for Dhanbad (NARP BI-4), with templates for other agro-climatic zones.

Agronomic numbers come from the Python engines. Claude 5.5 normalizes dialect, reads a Soil Health Card photo, and phrases replies under 350 characters. It does not compute bags, rupees, GDD, or pesticide legality.

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy the repo-root `.env.example` to `backend/.env`:

```
ANTHROPIC_API_KEY=
SARVAM_API_KEY=
DEMO_MOCK_AI=true
```

`DEMO_MOCK_AI=true` runs every screen without API keys. Set it to `false` and add keys when you want Claude 5.5 and Sarvam speech.

```bash
cd backend
.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8001
```

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The workbench calls the API through `/backend`.

## Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest
```

The golden file checks 45 kg urea and 50 kg DAP/SSP/MOP bags, the ₹4,028 / ₹4,209 Baid case, the 2.25× kattha/laggi error, BAU furrow lime, the 16.1% harvest breakeven, FAO-56 depletion, and the CIBRC block list.

## Layout

- `backend/engines` — eight deterministic engines
- `backend/ai` — Claude 5.5 client, MCP tool registry, Sarvam proxy
- `backend/main.py` — FastAPI
- `frontend` — Next.js workbench, MapLibre with OpenFreeMap, ten charts

The map uses OpenFreeMap (`https://tiles.openfreemap.org/styles/liberty`). No tile key is required.
