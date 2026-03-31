# GoldenedgeAI Backend (FastAPI)

## Prerequisites

- **Python 3.11+**
- **MongoDB** running locally or **MongoDB Atlas** (connection string in `.env`)

### Install MongoDB locally (Windows)

With [winget](https://learn.microsoft.com/en-us/windows/package-manager/winget/) (run PowerShell **as Administrator** if the installer asks):

```powershell
winget install MongoDB.Server --accept-package-agreements --accept-source-agreements
```

The MSI is large (~750MB). After install, the **MongoDB** service should start automatically. Use in `.env`:

`MONGODB_URL=mongodb://127.0.0.1:27017`

To confirm the service: `Get-Service MongoDB` (should be *Running*).

## Run (Windows / PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open: `http://localhost:8000/docs`

### MongoDB on Windows (Atlas TLS errors)

If startup fails with `SSL: TLSV1_ALERT_INTERNAL_ERROR` to `*.mongodb.net`, Python’s OpenSSL often cannot complete TLS with Atlas on **Microsoft Store Python**. Fixes that usually work:

1. **Local MongoDB with Docker** (simplest for dev):

   ```powershell
   cd backend
   docker compose up -d
   ```

   In `.env` set `MONGODB_URL=mongodb://127.0.0.1:27017` (keep `MONGODB_DB_NAME` as needed).

2. **Or** install **Python from [python.org](https://www.python.org/downloads/)** (not Store), recreate `.venv`, `pip install -r requirements.txt`, and retry Atlas.

3. **Or** run the API under **WSL2** (Linux) with the same `.env`.

Optional in `.env` for Atlas only (if your stack allows it): `MONGODB_TLS_DISABLE_OCSP=true` or `MONGODB_TLS_INSECURE=true` (never use insecure in production).

## Production checklist

1. **HTTPS** — Terminate TLS in front of the app (Caddy, nginx, Traefik, Cloudflare). Uvicorn stays HTTP behind the proxy.
2. **Secrets** — Set `ENVIRONMENT=production`, `JWT_SECRET` (≥32 random bytes, e.g. `openssl rand -hex 32`), never commit `.env`.
3. **CORS** — Set `CORS_ORIGINS` to a comma-separated list of **https** web origins. No `*` in production (enforced at startup).
4. **Database** — Set `MONGODB_URL` and `MONGODB_DB_NAME` (e.g. Atlas `mongodb+srv://...`).
5. **Email** — Configure `SMTP_*` for `verify-email` and `resend-verification`. Without SMTP, verification emails are not sent.

## API overview

| Area | Endpoints |
|------|-----------|
| Auth | `POST /auth/signup`, `POST /auth/login` (rate limited), `POST /auth/verify-email`, `POST /auth/resend-verification` |
| User | `GET /me` |
| Health | `GET /health` |

`GET /me` returns `id` as a **MongoDB ObjectId hex string** (JWT `sub` uses the same value).

## Rate limits (per client IP)

- Signup: 10/min  
- Login: 20/min  
- Verify / resend: see OpenAPI docs  

## Environment

Copy `.env.example` → `.env`. See `.env.example` for all variables.
