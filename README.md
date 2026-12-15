# LeafDoc

LeafDoc is a full-stack web application with a React + TypeScript frontend and a Spring Boot backend. It uses MySQL for persistence, JWT cookie authentication, email verification/password reset flows, Supabase image storage, and a separate ML service for plant-disease prediction.

## Project Structure

```text
LeafDoc/
├── LeafDocFrontend/      # React + TypeScript + Vite
├── LeafDocBackend/       # Spring Boot (Java 21, Maven)
├── README.md
└── .gitignore
```

## Prerequisites

- Java 21
- Node.js + npm
- MySQL Server
- Git
- Maven (or use the included Maven wrapper)

## Database Setup

1. Start MySQL.
2. Create the database:

```sql
CREATE DATABASE leafdoc;
```

3. Configure backend DB credentials via `LeafDocBackend/.env` or environment variables (see `LeafDocBackend/.env.example`). Do not commit secrets.

## Backend Setup

```bash
cd LeafDocBackend
```

Windows:

```bash
mvnw.cmd spring-boot:run
```

Linux/macOS:

```bash
./mvnw spring-boot:run
```

Backend defaults:
- Base URL: `http://localhost:8080/api`
- Context path: `/api`
- Port: `${PORT:8080}` (default 8080)
- ML service: `http://localhost:8000` (configurable)

> If port `8080` is already in use on your machine (common on Windows), start the backend with `PORT=8081` (or another free port) and point the frontend to `VITE_API_URL=http://localhost:8081/api`. Keep frontend port as `5713`.

## Frontend Setup

```bash
cd LeafDocFrontend
npm install
npm run dev
```

Frontend default URL: `http://localhost:5713`

Set the API base URL (prefer `LeafDocFrontend/.env.local` for machine-specific values):

```env
VITE_API_URL=http://localhost:8080/api
```

## Configuration (backend)

Backend configuration lives in `LeafDocBackend/src/main/resources/application.properties` and reads secrets from environment variables / `.env`.

| Property | Purpose |
|---|---|
| `leafdoc.jwt.secret` | Base64 secret used to sign JWTs (`JWT_SECRET`) |
| `leafdoc.jwt.expiration` | JWT/session cookie lifetime (default `24h`) |
| `leafdoc.verification-token.expiration` | Email verification / password-reset token lifetime (default `30m`) |
| `leafdoc.cors.allowed-origin` | Allowed frontend origin (default `http://localhost:5713`) |
| `leafdoc.cookie.secure` | Set `true` for HTTPS cookies in production |
| `leafdoc.cookie.same-site` | Cookie SameSite policy (default `Lax`) |
| `leafdoc.ml.service.url` | ML service base URL |
| `leafdoc.ml.service.key` | ML service key (`ML_SERVICE_KEY`, sent as `x-ml-service-key`) |
| `leafdoc.image.max-size` | Max upload size (default `2MB`) |
| `leafdoc.image.allowed-types` | Allowed image MIME types |
| `leafdoc.mail.sender-name` | Sender display name |
| `leafdoc.ratelimit.*` | Auth endpoint rate limits (see properties) |

Notes:
- Do not commit real credentials. Use `LeafDocBackend/.env.example` as the template.
- Auth is cookie-based (`accessToken`, HttpOnly). Login/verify set the cookie; clients should use credentialed requests.
- Auth rate limiting returns `429 Too Many Requests` with `Retry-After` when exceeded.

## Useful Commands

Frontend:

```bash
npm run dev
npm run build
npm run lint
npm run preview
```

Backend:

```bash
mvnw.cmd spring-boot:run
mvnw.cmd clean package
mvnw.cmd test
```

For Linux/macOS, replace `mvnw.cmd` with `./mvnw`.

## Common Issues

- **MySQL connection error:** check MySQL is running, DB exists, and `DB_*` values are correct.
- **Frontend cannot connect:** confirm backend port and `VITE_API_URL` match (`/api` context path included).
- **Port 8080 in use:** run backend on another port (`PORT=8081`) and update frontend `VITE_API_URL`.
- **Auth issues:** clear stale cookies and confirm `leafdoc.jwt.secret` / token expirations are configured.
- **ML unavailable:** ensure ML service is running at `leafdoc.ml.service.url`.

## Project Info

- Backend: Spring Boot + Java 21
- Frontend: React + TypeScript + Vite
- Database: MySQL
- Default backend URL: `http://localhost:8080/api`
- Default frontend URL: `http://localhost:5713`
