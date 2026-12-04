# TariffFlow AI v4

**TariffFlow AI v4** is an end-to-end Hierarchical Customs RAG and Agentic Tariff Intelligence platform for the Indian Trade Classification (ITC-HS 2022) schedule.

This serves as the **Main Orchestrator GitHub Repository** (`TariffFlow_AI`). It hosts the persisted **ChromaDB v0.80** vector database, the active research notebooks (`v0.80`, `V1.7`, `V2.0`), the CAAR Advance Rulings scraper, the ATLAS/India benchmarking suite, and the local multi-server supervisor (`local.bat` + `scripts/local_runner.py`). The three application servers live in **three separate GitHub repositories** that are cloned into this root directory for unified local execution.

---

## Contributors

<table>
  <tr>
    <td align="center" width="140">
      <a href="https://github.com/sanketsaurav2411">
        <img src="https://github.com/sanketsaurav2411.png?size=100" width="80" height="80" alt="Sanket Saurav" /><br />
        <sub><b>Sanket Saurav</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="mailto:aggarwal.rishabh945@gmail.com">
        <img src="https://ui-avatars.com/api/?name=Rishabh+Aggarwal&background=2563EB&color=fff&size=100&rounded=true&bold=true&format=png" width="80" height="80" alt="Rishabh Aggarwal" /><br />
        <sub><b>Rishabh Aggarwal</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/StochasticSpirit">
        <img src="https://github.com/StochasticSpirit.png?size=100" width="80" height="80" alt="Ashwini Joshi" /><br />
        <sub><b>Ashwini Joshi</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="https://github.com/kshitiz-saxena">
        <img src="https://github.com/kshitiz-saxena.png?size=100" width="80" height="80" alt="Kshitiz Saxena" /><br />
        <sub><b>Kshitiz Saxena</b></sub>
      </a>
    </td>
    <td align="center" width="140">
      <a href="mailto:tiwariprashant1697@gmail.com">
        <img src="https://ui-avatars.com/api/?name=Prashant+Tiwari&background=2563EB&color=fff&size=100&rounded=true&bold=true&format=png" width="80" height="80" alt="Prashant Tiwari" /><br />
        <sub><b>Prashant Tiwari</b></sub>
      </a>
    </td>
  </tr>
</table>

---

## 4-Repository Architecture

| # | Repository Folder | GitHub Repository | Role | Tech Stack | Local Port |
|---|---|---|---|---|---|
| 1 | **`07_TariffFlow_AI/`** *(Main Orchestrator)* | [sanketsaurav2411/TariffFlow-AI-master_v4](https://github.com/sanketsaurav2411/TariffFlow-AI-master_v4) | ChromaDB v0.80 server, notebooks, scraper, benchmarks, local supervisor | Python, ChromaDB `1.5.9`, Playwright | `8000` |
| 2 | **`aiml_capstone-ai_v4/`** | [sanketsaurav2411/TariffFlow-AI-ai_v4](https://github.com/sanketsaurav2411/TariffFlow-AI-ai_v4) | Hierarchical RAG v0.80 & Stateful Customs Agent V1.7 API | Python, FastAPI, BGE-M3 (ONNX), Gemini | `8001` |
| 3 | **`aiml_capstone-backend_v4/`** | [sanketsaurav2411/TariffFlow-AI-backend_v4](https://github.com/sanketsaurav2411/TariffFlow-AI-backend_v4) | Auth, File Upload, Rate-Limiting & Chat API Gateway | Node.js, Express.js, JWT, Multer | `4000` |
| 4 | **`aiml_capstone-frontend_v4/`** | [sanketsaurav2411/TariffFlow-AI-frontend_v4](https://github.com/sanketsaurav2411/TariffFlow-AI-frontend_v4) | Web UI, Chat Workspace, Document Upload & Duty Calculator | React 19, Vite, Firebase Auth | `5173` |

> **Note for GitHub:** The orchestrator `.gitignore` intentionally ignores `aiml_capstone-ai_v4/`, `aiml_capstone-backend_v4/`, and `aiml_capstone-frontend_v4/` so each of the 4 repositories maintains independent version control.

---

## Directory Layout

```text
07_TariffFlow_AI/                       # Repo 1: Main Orchestrator
├── .env                                # Orchestrator / ChromaDB settings (placeholders)
├── .env.example                        # Template for orchestrator .env
├── .gitignore                          # Ignores .env, logs, venvs, and child repos
├── requirements.txt                    # Python dependencies for ChromaDB, scraper & AI runtime
├── local.bat                           # One-click Windows launcher for all 4 servers
├── demo_tunnel.bat                     # Cloudflare Quick Tunnel launcher for external demos
├── README.md                           # This guide
├── scripts/
│   └── local_runner.py                 # Unified supervisor, health checks & rolling logs
├── 02_processed_data/
│   └── chroma_db_m3_8_v0.80/           # Persisted ChromaDB v0.80 (3 collections, 2,515 vectors, 1024-dim)
├── 05_codebase/
│   ├── Hierarchical_Customs_RAG_v0.80_Table_Extraction_Integration_Approach_2.ipynb
│   ├── Agent_Customs_and_Tariff_V1.7.ipynb
│   ├── TariffFlow_AI_V2.0_Integrated_RAG_v0.80_and_Agent_V1.7.ipynb
│   └── custom_scrapper/                # Complete CAAR Advance Rulings scraper & deduplicator
├── Benchmarking/                       # ATLAS & India Multichapter 100 benchmarking suite
├── aiml_capstone-ai_v4/                # Repo 2: AI Engine v4 (separate GitHub repo)
├── aiml_capstone-backend_v4/           # Repo 3: Backend Gateway v4 (separate GitHub repo)
└── aiml_capstone-frontend_v4/          # Repo 4: Frontend UI v4 (separate GitHub repo)
```

---

## Request & Data Flow

```text
[Browser UI]
     │  http://localhost:5173
     ▼
[aiml_capstone-frontend_v4 :5173]  (React 19 + Vite, proxies /api & /health -> :4000)
     │  HTTP /api/*
     ▼
[aiml_capstone-backend_v4 :4000]   (Express.js | JWT + Firebase Google Sign-In + Multer uploads)
     │  POST /api/v1/query
     ▼
[aiml_capstone-ai_v4 :8001]        (FastAPI | Security Firewall, RAG v0.80, Agent V1.7)
     ├──► [ChromaDB v0.80 :8000]   (itc_document_chunks, itc_gris, itc_rulings | BGE-M3 1024-dim)
     ├──► [SQLite Session Store]   (aiml_capstone-ai_v4/data/chat_sessions.sqlite)
     ├──► [Gemini API]             (gemini-3.5-flash-lite primary, gemini-3.5-flash fallback)
     └──► [Live Customs Web Tool]  (ddgs search for CBIC/DGFT notifications & FX rates)
```

---

## Prerequisites

- **Python**: `3.11` – `3.13` (tested on `3.13.13`)
- **Node.js**: `18+` and **npm** `9+`
- **Google Gemini API Key**: Required in `aiml_capstone-ai_v4/.env` for live LLM adjudication and agent tools (obtain from [Google AI Studio](https://aistudio.google.com/apikey))
- **Firebase Project** *(optional, for Google Sign-In)*: Local email/password demo login works without Firebase
- **Optional**: `cloudflared` (only needed for `demo_tunnel.bat`)

---

## Local Setup (Cloning & Assembling All 4 Repositories)

### 1. Clone the 4 Repositories
Assemble the workspace locally as follows:

```bash
# 1. Clone the main orchestrator repository
git clone https://github.com/sanketsaurav2411/TariffFlow-AI-master_v4.git
cd TariffFlow-AI-master_v4

# 2. Clone the 3 separate server repositories inside the orchestrator root
git clone https://github.com/sanketsaurav2411/TariffFlow-AI-ai_v4.git aiml_capstone-ai_v4
git clone https://github.com/sanketsaurav2411/TariffFlow-AI-backend_v4.git aiml_capstone-backend_v4
git clone https://github.com/sanketsaurav2411/TariffFlow-AI-frontend_v4.git aiml_capstone-frontend_v4
```

### 2. Configure `.env` Files in Each Repository
Each repository ships with a `.env.example` template (and a safe placeholder `.env`). Replace placeholders with your own keys:

1. **Main Orchestrator (`.env`)** — ChromaDB host/port and child repo folder names (defaults work out of the box).
2. **AI Engine (`aiml_capstone-ai_v4/.env`)**:
   - Set `GEMINI_API_KEY=<your-gemini-api-key>`
3. **Backend Gateway (`aiml_capstone-backend_v4/.env`)**:
   - Set `JWT_SECRET=<strong-random-string>`
   - Set `FIREBASE_WEB_API_KEY=<your-firebase-web-api-key>` *(if enabling Google Sign-In)*
4. **Frontend UI (`aiml_capstone-frontend_v4/.env`)**:
   - Keep `VITE_API_BASE_URL=` empty for local Vite proxy (`:5173 -> :4000`)
   - Set `VITE_FIREBASE_*` keys *(if enabling Google Sign-In — see guide below)*

---

## Firebase & Google Auth Setup Guide (For Google Sign-In)

Local email/password login (`demo@example.com` / `Demo@123`) works immediately without Firebase. To enable **Sign in with Google**:

### Step A: Create & Configure the Firebase Project
1. Go to the [Firebase Console](https://console.firebase.google.com/) and click **Add project** (or select an existing project).
2. In the left sidebar, open **Build → Authentication** and click **Get started**.
3. Open the **Sign-in method** tab, click **Google**, toggle **Enable**, select a **Project support email**, and click **Save**.
4. Open **Authentication → Settings → Authorized domains** and verify `localhost` and `127.0.0.1` are listed (add any custom domain or tunnel URL you plan to use).

### Step B: Register the Web App & Configure Frontend (`aiml_capstone-frontend_v4/.env`)
1. Go to **Project Overview → Project settings** (gear icon) → **General → Your apps** → click the **Web (`</>`)** icon to register a web app.
2. Copy the `firebaseConfig` values from the SDK snippet into `aiml_capstone-frontend_v4/.env`:
   ```env
   VITE_FIREBASE_API_KEY=your-firebase-api-key
   VITE_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
   VITE_FIREBASE_PROJECT_ID=your-project-id
   VITE_FIREBASE_STORAGE_BUCKET=your-project-id.firebasestorage.app
   VITE_FIREBASE_MESSAGING_SENDER_ID=your-messaging-sender-id
   VITE_FIREBASE_APP_ID=your-web-app-id
   ```

### Step C: Configure Backend Token Verification (`aiml_capstone-backend_v4/.env`)
1. In **Firebase Console → Project settings → General**, copy the **Web API Key** (same value as `VITE_FIREBASE_API_KEY`).
2. Paste it into `aiml_capstone-backend_v4/.env`:
   ```env
   FIREBASE_WEB_API_KEY=your-firebase-web-api-key
   ```
   The backend uses this key to verify incoming Firebase ID tokens via Google Identity Toolkit (`identitytoolkit.googleapis.com/v1/accounts:lookup`) on `POST /api/auth/google` and `POST /api/auth/google-login`.
3. *(Optional — only if using Google OAuth authorization-code flow)*: Create an OAuth 2.0 Web Client in [Google Cloud Console](https://console.cloud.google.com/apis/credentials), add `http://localhost:5173` as an Authorized JavaScript Origin, and set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` (backend) and `VITE_GOOGLE_CLIENT_ID` (frontend).

---

## Quick Start (One-Click on Windows)

Run `local.bat` from the `07_TariffFlow_AI\` directory:

```bat
local.bat
```

`local.bat` + `scripts/local_runner.py` automatically:
1. Verifies all 3 child repositories (`aiml_capstone-ai_v4`, `aiml_capstone-backend_v4`, `aiml_capstone-frontend_v4`) exist.
2. Creates a Python `.venv` inside `aiml_capstone-ai_v4\` and installs `requirements.txt` if needed.
3. Runs `npm install` in `aiml_capstone-backend_v4` and `aiml_capstone-frontend_v4` if `node_modules` is missing.
4. Validates `02_processed_data\chroma_db_m3_8_v0.80\chroma.sqlite3` and each service's `.env`.
5. Cleans stale listeners on ports `8000`, `8001`, `4000`, `5173`, boots all 4 services, streams color-coded live logs to console (no log files saved to disk), and opens `http://localhost:5173`.

Pass `--no-open` (`local.bat --no-open`) to skip auto-opening the browser. Press `Ctrl+C` to cleanly stop all 4 servers.

**Demo Credentials (works without Firebase):**
- `demo@example.com` / `Demo@123`
- `business@tariff.ai` / `password123`

---

## Manual 4-Terminal Startup (Cross-Platform)

1. **Terminal 1 — ChromaDB v0.80 (`:8000`)**
   ```bash
   cd 02_processed_data
   chroma run --path chroma_db_m3_8_v0.80 --host 127.0.0.1 --port 8000
   ```
2. **Terminal 2 — AI Engine v4 (`:8001`)**
   ```bash
   cd aiml_capstone-ai_v4
   python -m venv .venv && .venv\Scripts\activate   # or: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --host 0.0.0.0 --port 8001
   ```
3. **Terminal 3 — Backend Gateway v4 (`:4000`)**
   ```bash
   cd aiml_capstone-backend_v4
   npm install
   npm run dev
   ```
4. **Terminal 4 — Frontend UI v4 (`:5173`)**
   ```bash
   cd aiml_capstone-frontend_v4
   npm install
   npm run dev -- --host
   ```

---

## Research Notebooks, Scraper & Benchmarking

- **ChromaDB v0.80 (`02_processed_data/chroma_db_m3_8_v0.80/`)**: 3 collections (`itc_document_chunks`, `itc_gris`, `itc_rulings`), **2,515 vectors**, 1024-dim `BAAI/bge-m3`.
- **Notebooks (`05_codebase/`)**:
  - `Hierarchical_Customs_RAG_v0.80_Table_Extraction_Integration_Approach_2.ipynb`
  - `Agent_Customs_and_Tariff_V1.7.ipynb`
  - `TariffFlow_AI_V2.0_Integrated_RAG_v0.80_and_Agent_V1.7.ipynb`
- **CAAR Rulings Scraper (`05_codebase/custom_scrapper/`)**: Playwright scraper (`run_scraper.py`), SHA deduplicator (`deduplicate_rulings.py`), and index builder (`rebuild_index.py`).
- **Benchmarking (`Benchmarking/`)**: ATLAS CROSS-rulings and India Multichapter 100 evaluation notebooks, ground-truth sheets, and three-way comparison outputs.
