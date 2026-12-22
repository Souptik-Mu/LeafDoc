<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=174B37&height=190&section=header&text=LEAFDOC&fontSize=68&fontColor=fff8e9&animation=twinkling&fontAlignY=38&desc=ROOTED%20IN%20CARE.%20GROWING%20WITH%20KNOWLEDGE.&descAlignY=68&descAlign=50" width="100%" alt="LeafDoc — rooted in care, growing with knowledge">
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=20&duration=3200&pause=1200&color=39734B&center=true&vCenter=true&width=760&lines=Every+leaf+has+a+story;Understand+your+plants;Grow+with+care" alt="Typing banner: every leaf has a story, understand your plants, grow with care">
</p>

<p align="center">
  <a href="https://github.com/Souptik-Mu/LeafDoc"><img src="https://img.shields.io/badge/GitHub-Souptik--Mu%2FLeafDoc-174B37?logo=github&logoColor=fff8e9" alt="GitHub repository"></a>
  <img src="https://img.shields.io/badge/status-in%20progress-E99B67" alt="Status: in progress">
  <img src="https://img.shields.io/badge/React-19-39734B?logo=react&logoColor=fff8e9" alt="React 19">
  <img src="https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&logoColor=fff8e9" alt="TypeScript">
  <img src="https://img.shields.io/badge/Vite-8-765B91?logo=vite&logoColor=fff8e9" alt="Vite 8">
  <img src="https://img.shields.io/badge/Spring%20Boot-4.1-6DB33F?logo=springboot&logoColor=fff8e9" alt="Spring Boot 4.1">
  <img src="https://img.shields.io/badge/Java-21-BD654F?logo=openjdk&logoColor=fff8e9" alt="Java 21">
  <img src="https://img.shields.io/badge/MySQL-8-39734B?logo=mysql&logoColor=fff8e9" alt="MySQL">
  <img src="https://img.shields.io/badge/FastAPI-ML%20service-009688?logo=fastapi&logoColor=fff8e9" alt="FastAPI ML service">
  <img src="https://img.shields.io/badge/PyTorch-MobileNetV2-EE4C2C?logo=pytorch&logoColor=fff8e9" alt="PyTorch MobileNetV2">
  <img src="https://img.shields.io/badge/Supabase-Storage-3FCF8E?logo=supabase&logoColor=174B37" alt="Supabase Storage">
</p>

<p align="center">
  <em>A little more green. A lot more life.</em><br>
  LeafDoc is a full-stack plant companion: upload a leaf photo to explore what it may be telling you, keep a personal garden, and revisit every check-up along the way.
</p>

---

## About LeafDoc

Growing plants is easy — understanding them is where LeafDoc begins. The app pairs a warm, botanical React interface with a Spring Boot API and a dedicated Python ML service:

- **Leaf Analysis** sends an image through a MobileNetV2 classifier and turns the top prediction into plain-language guidance from a curated disease catalog.
- **My Garden** keeps your plants, crop types, and photos together, scoped to your account.
- **Analysis History** remembers each result with a clear status badge and a detailed view.
- **Accounts** use email verification and a cookie-based JWT session, with rate limiting on sensitive auth routes.

> This repository describes the code that is actually present. See [`LeafDocBackend/README.md`](LeafDocBackend/README.md) and [`LeafDocBackend/API.md`](LeafDocBackend/API.md) for backend scope and endpoint-level detail.

## App flow & architecture

```mermaid
flowchart TD
    Gardener(["A gardener with a leaf photo"])

    subgraph SPA["React 19 · TypeScript · Vite · :5713"]
        direction TB
        Landing["Landing · Login · Register · Verify Email"]
        Guard{"ProtectedRoute<br/>valid session?"}
        Login["/login"]
        Shell["AppLayout<br/>Sidebar + Topbar"]
        Screens["Overview · My Garden · Leaf Analysis<br/>Analysis History · Plant Details<br/>Scan Detail · Profile · Settings"]
        Client["Axios · withCredentials<br/>VITE_API_URL"]

        Landing --> Guard
        Guard -- no --> Login
        Guard -- yes --> Shell
        Shell --> Screens
        Screens --> Client
    end

    Gardener --> Landing
    Login -.-> Landing

    subgraph API["Spring Boot 4 · Java 21 · /api · :8080"]
        direction TB
        Filters["CORS · RateLimitFilter · JwtAuthFilter"]
        Controllers["Auth · Plants · Scans · ML · Profile<br/>Swagger UI at /docs"]
        Services["AuthService · UserService · PlantService<br/>ScanService · EmailService"]

        Filters --> Controllers --> Services
    end

    Client -- "JSON + multipart<br/>HttpOnly accessToken cookie" --> Filters

    subgraph External["Persistence & external services"]
        direction TB
        DB[("MySQL<br/>users · plants · images · scans · diseases")]
        Storage[("Supabase Storage<br/>bucket Leafdoc_Image")]
        SMTP["SMTP<br/>verification + reset emails"]
        ML["FastAPI ML service · :8000<br/>LeafDoc-MobileNetV2 v3 · top-3 predictions"]
    end

    Services --> DB
    Services --> Storage
    Services --> SMTP
    Services -- "POST /ml/predict<br/>x-ml-service-key" --> ML

    Scan["Upload leaf → POST /scan → store image<br/>→ predict → catalog lookup → persist result"]
    Screens -.-> Scan
    Scan -.-> Services

    classDef ui fill:#FFF5ED,stroke:#BD654F,color:#39283C;
    classDef api fill:#E7F0E4,stroke:#39734B,color:#263C2D;
    classDef ext fill:#EEE6F5,stroke:#765B91,color:#39283C;

    class Landing,Guard,Login,Shell,Screens,Client ui;
    class Filters,Controllers,Services api;
    class DB,Storage,SMTP,ML ext;
```

**Screens at a glance:** public `Landing`, `Login`, `Register`, `VerifyEmail`; protected `Dashboard`, `Garden`, `PlantDetails`, `Analysis`, `History`, `ScanDetail`, `Profile`, `Settings` — all rendered inside the themed `AppLayout` shell.

## Features

| Feature | What it does | Where |
|---|---|---|
| 🔬 Leaf Analysis | JPG/PNG/WebP upload (≤ 2 MB), ML inference, catalog lookup, and results with symptoms, causes, treatment, prevention, and care tips | `/analysis` |
| 🩺 Honest result states | `HEALTHY`, `DISEASE_DETECTED`, `UNCERTAIN` (confidence < 0.75), or `UNSUPPORTED` — no confident-sounding guesses from weak predictions | `ScanResultCard`, `/history/:id` |
| 🪴 My Garden | Add plants by nickname and crop, upload photos, browse details, and remove plants — 7 catalogued crops (Tomato, Potato, Pepper, Apple, Peach, Soybean, Orange) | `/garden`, `/garden/:id` |
| 📚 Analysis History | Paginated timeline with status badges, saved results, and per-record deletion | `/history`, `/history/:id` |
| 🌿 Overview | A calm dashboard that routes into garden, analysis, and past check-ups | `/dashboard` |
| 🔐 Accounts | Register → email verify → automatic sign-in, login/logout, one-time password reset, HttpOnly JWT cookie, auth rate limits returning `429` | `/login`, `/register`, `/verify` |
| 🖼️ Image storage | Uploads validated by MIME type and file signature, then stored in the Supabase `Leafdoc_Image` bucket | Backend `ImageStorageClient` |
| 🤖 ML service | FastAPI endpoint with shared-key auth, image validation, and top-3 predictions from `LeafDoc-MobileNetV2` v3 (224 px input) | `:8000/ml/predict` |
| 📖 API docs | Endpoint reference and interactive Swagger UI | [`API.md`](LeafDocBackend/API.md), `/api/docs` |
| 📱 Responsive UI | Botanical palette, Cormorant Garamond headings, mobile navigation, and per-page theming | Landing + app shell |

## Project structure

```text
LeafDoc/
├── LeafDocFrontend/          # React 19 + TypeScript + Vite (:5713)
│   ├── public/
│   └── src/
│       ├── api/              # Axios instance, auth & plant clients
│       ├── assets/           # Screenshots and botanical imagery used in the UI
│       ├── components/       # Landing header/footer, sidebar, topbar, result card
│       ├── context/          # AuthContext (session state)
│       ├── data/             # Navigation definition
│       ├── hooks/            # Scan history hook
│       ├── layouts/          # AppLayout shell
│       ├── pages/            # Landing, auth, dashboard, garden, analysis, history, profile, settings
│       ├── routes/           # AppRoutes + ProtectedRoute
│       ├── services/         # Scan service
│       ├── types/            # Shared TypeScript types
│       └── main.tsx
├── LeafDocBackend/           # Spring Boot 4.1 + Java 21 (:8080/api)
│   ├── src/main/java/com/example/leafdoc/
│   │   ├── client/           # Supabase Storage + ML HTTP clients
│   │   ├── config/           # Security, CORS, RestClient, exception handling, Swagger
│   │   ├── controllers/      # Auth, plants, scans, ML, profile
│   │   ├── DTO/              # Request/response records
│   │   ├── entity/           # User, Plant, PlantImage, Scan, Disease, Crop, tokens
│   │   ├── enums/            # Role, ScanStatus
│   │   ├── exceptions/       # Domain and upstream-service errors
│   │   ├── repository/       # Spring Data JPA repositories
│   │   ├── schedulers/       # Expired-token cleanup
│   │   ├── security/         # JWT service, auth filter, rate limiting
│   │   ├── service/          # Auth, user, plant, scan, email use cases
│   │   └── util/             # Image validation, storage paths
│   └── src/main/resources/
│       ├── application.properties
│       ├── catalog/disease-catalog.json
│       └── templates/emails/
├── ml-service/               # FastAPI + PyTorch inference (:8000)
│   ├── app/
│   │   ├── api/
│   │   ├── ml/               # Model, image validator
│   │   ├── dto/
│   │   ├── config.py
│   │   ├── server.py         # Routes: /ml/predict, /ml/health, /ml
│   │   └── main.py           # Entry point
│   ├── models/               # Local model artifacts (weights are not committed)
│   ├── training/             # Dataset splitting, training, evaluation scripts
│   └── requirements.txt
└── README.md
```

## Getting started

### Prerequisites

| Tool | Notes |
|---|---|
| Node.js | `^20.19.0` or `>=22.12.0` (Vite 8 requirement), with npm |
| JDK | Java 21 |
| Maven | Or use the included `mvnw` / `mvnw.cmd` wrapper |
| MySQL | A database named `leafdoc` |
| Python | 3.11+ with `venv` (ML service) |
| External accounts | SMTP credentials, a Supabase project/bucket, and the ML service key |

### 1. Database

```sql
CREATE DATABASE leafdoc;
```

Hibernate runs with `ddl-auto=update`, so tables are created on first boot. For production, prefer managed migrations.

### 2. Backend configuration

From `LeafDocBackend/`, copy `.env.example` to `.env` (`copy .env.example .env` on Windows, `cp .env.example .env` on macOS/Linux) and fill in real values. Never commit it.

| Variable | Purpose |
|---|---|
| `PORT` | Backend port (default `8080`) |
| `DB_URL`, `DB_USER`, `DB_PASS` | MySQL connection |
| `JWT_SECRET` | Base64-encoded signing secret (≥ 256-bit for HS256) |
| `MAIL_HOST`, `MAIL_PORT`, `MAIL_SENDER_ADDRESS`, `MAIL_PASSWORD` | SMTP for verification and reset emails |
| `ML_SERVICE_KEY` | Shared secret sent as `x-ml-service-key`; must match the ML service |
| `SUPABASE_URL`, `SUPABASE_SECRET_KEY` | Supabase project and image-storage key |

Backend behaviour lives in `application.properties`: context path `/api`, CORS origin `http://localhost:5713`, ML URL `http://localhost:8000`, cookie flags, image limits (2 MB), token lifetimes (JWT `24h`, verification/reset `30m`), and auth rate limits. Adjust these for your deployment — set `leafdoc.cookie.secure=true` behind HTTPS and add an explicit CSRF strategy before production.

### 3. ML service

```bash
cd ml-service
python -m venv .venv
# Activate it — Windows PowerShell: .venv\Scripts\Activate.ps1
#                macOS / Linux:    source .venv/bin/activate
pip install -r requirements.txt
# Set ML_SERVICE_KEY in your shell or IDE to the same value used by the backend
cd app
python main.py
```

The service reads `ML_SERVICE_KEY` at startup and expects v3 artifacts in `ml-service/models/` (`plant_disease_model_v3.pth`, `class_names_v3.json`, `validator_profiles_v1.pth`). Model weights are intentionally ignored by Git, so supply your own trained files locally; the scripts in `training/` show how the dataset and metadata were prepared. Swagger UI is served at `http://localhost:8000/docs`.

### 4. Backend

```bash
cd LeafDocBackend
mvnw.cmd spring-boot:run    # Windows
# ./mvnw spring-boot:run    # macOS / Linux
```

Base URL: `http://localhost:8080/api` · Swagger UI: `http://localhost:8080/api/docs` · ML health proxy: `http://localhost:8080/api/ml/test`.

### 5. Frontend

```bash
cd LeafDocFrontend
npm install
```

Create `LeafDocFrontend/.env.local` (a local, ignored file):

```env
VITE_API_URL=http://localhost:8080/api
```

```bash
npm run dev
```

Open `http://localhost:5713`, register an account, follow the verification email, and start with **Analyse a leaf**.

> Port 8080 busy? Start the backend with `PORT=8081` and set `VITE_API_URL=http://localhost:8081/api`. Keep the frontend on `5713` so the configured CORS origin still matches.

### Useful commands

```bash
# Frontend
npm run dev
npm run build
npm run lint
npm run preview

# Backend (use ./mvnw on macOS/Linux)
mvnw.cmd test
mvnw.cmd clean package
```

## Demo

Captured screens live in `LeafDocFrontend/src/assets/`.

| 🌿 Overview | 🔬 Leaf Analysis |
|:---:|:---:|
| ![LeafDoc overview dashboard](LeafDocFrontend/src/assets/OVERVIEW%20PAGE%20IMAGE%201.jpg)<br>*Your garden journey at a glance* | ![Leaf analysis screen](LeafDocFrontend/src/assets/LEAF%20ANALYSIS%20PAGE%20IMAGE.jpg)<br>*Upload a leaf and review the findings* |

| 🪴 My Garden | 📚 Analysis History |
|:---:|:---:|
| ![My Garden screen](LeafDocFrontend/src/assets/MY%20GARDEN%20PAGE%20IMAGE.jpg)<br>*A home for every plant you care for* | ![Analysis history screen](LeafDocFrontend/src/assets/ANALYSIS%20HISTORY%20PAGE%20IMAGE.jpg)<br>*Every check-up, worth remembering* |

🎬 **Walkthrough GIF — placeholder:** record the upload → result → history flow and drop it at `docs/demo.gif`, then embed it here. No GIF is committed in this snapshot.

## Troubleshooting

| Symptom | Check |
|---|---|
| MySQL connection error | MySQL is running, `leafdoc` exists, and `DB_*` values are correct |
| Frontend cannot reach the API | `VITE_API_URL` includes the `/api` context path and points at the running backend port |
| Port 8080 in use | Run the backend with `PORT=8081` and update `VITE_API_URL` |
| Auth loops back to login | Clear stale `accessToken` cookies and confirm `JWT_SECRET` is configured |
| ML features return `503` / `502` | ML service is running, its v3 artifacts exist, and both sides use the same `ML_SERVICE_KEY` |
| Images fail to appear | Supabase bucket `Leafdoc_Image` exists and is publicly readable at the generated URL |
| `429 Too Many Requests` | An auth endpoint was rate-limited; wait for the `Retry-After` interval |

## Credits

> Idea & interface by Debastab Das; implementation/automation assistance by Claude Code (OpenCode).

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=39734B&height=140&section=footer&text=GROW%20WITH%20CARE%20%E2%80%A2%20GROW%20WITH%20LEAFDOC&fontSize=28&fontColor=e3f9a3&animation=twinkling" width="100%" alt="Grow with care — grow with LeafDoc">
</p>
