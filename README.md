# Digital Signer

A web application for applying real, cryptographic PDF digital signatures — not a handwritten
signature image pasted onto a page. Signing is done with [pyHanko](https://github.com/MatthisSeuffert/pyHanko)
against a certificate/private key, and the visible "signed by ..." stamp is embedded as part of
the same cryptographic operation.

```
UPLOAD → VIEW → PLACE SIGNATURE → SIGN → SIGNED PDF → VERIFY → DOWNLOAD → SHARE
```

## Table of contents

1. [Installation](#1-installation)
2. [Development setup](#2-development-setup)
3. [Environment variables](#3-environment-variables)
4. [Certificate generation](#4-certificate-generation)
5. [Running the backend](#5-running-the-backend)
6. [Running the frontend](#6-running-the-frontend)
7. [Running tests](#7-running-tests)
8. [Docker setup](#8-docker-setup)
9. [How PDF signing works](#9-how-pdf-signing-works)
10. [Cryptographically valid vs. trusted](#10-cryptographically-valid-vs-trusted)
11. [Integrating a future eSign provider](#11-integrating-a-future-esign-provider)
12. [Production security considerations](#12-production-security-considerations)

---

## 1. Installation

Requirements:

- Python 3.12+
- Node.js 20+
- (Optional) Docker + Docker Compose

Clone/unzip the project, then follow either [Development setup](#2-development-setup) (native)
or [Docker setup](#8-docker-setup) (containerized).

## 2. Development setup

```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Development certificate (see section 4)
cd ..
python scripts/create_dev_certificate.py

# 3. Database migrations
cd backend
alembic upgrade head

# 4. Run the backend (see section 5)
uvicorn app.main:app --reload

# 5. In a second terminal: frontend (see section 6)
cd ../frontend
npm install
npm run dev
```

Then open http://localhost:5173.

## 3. Environment variables

Copy `.env.example` to `backend/.env` and adjust as needed:

```bash
cp .env.example backend/.env
```

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `development` / `production` / `test` |
| `DATABASE_URL` | SQLite file under `storage/` | SQLAlchemy connection string. Swap for a `postgresql+psycopg://...` URL in production — the models are dialect-agnostic. |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Allowed frontend origins |
| `STORAGE_BACKEND` | `local` | `local` today; `s3` is a documented placeholder (`app/services/storage/s3.py`) |
| `STORAGE_ROOT` | `../storage` | Root folder for original/signed/temp files |
| `MAX_UPLOAD_SIZE_MB` | `25` | Upload size limit |
| `SIGNING_PROVIDER` | `local` | `local` (pyHanko + dev cert) or `esign` (not implemented — see section 11) |
| `DEV_CERT_PATH` / `DEV_KEY_PATH` | `../certificates/development-*.pem` | Local signing certificate/key |
| `SHARE_LINK_BASE_URL` | `http://localhost:5173/shared` | Base URL used to build share links |
| `SHARE_LINK_EXPIRY_HOURS` | `72` | Share link lifetime |
| `SECRET_KEY` | dev placeholder | Set a real random value in production |

**Never commit a real `.env` file.** `.gitignore` already excludes it.

## 4. Certificate generation

```bash
python scripts/create_dev_certificate.py
```

This creates `certificates/development-cert.pem` and `certificates/development-key.pem`: a
self-signed RSA-2048 certificate whose subject is literally
`Digital Signature Development Certificate`. It is used by
`LocalCertificateSigningProvider` (`backend/app/services/signing/local_provider.py`).

**This is a development/test certificate.** See [section 10](#10-cryptographically-valid-vs-trusted)
for what that means in practice. Re-run with `--force` to rotate it (this invalidates
verification against previously-signed documents unless you keep the old cert around too).

## 5. Running the backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

- API base: `http://localhost:8000/api`
- Interactive docs: `http://localhost:8000/docs`
- Health check: `GET /api/health`

On startup the app also runs `Base.metadata.create_all()` as a development convenience. In any
environment where you care about migration history (i.e. production), use Alembic instead:

```bash
alembic upgrade head
```

## 6. Running the frontend

```bash
cd frontend
npm install
npm run dev
```

Runs on `http://localhost:5173` with `/api/*` proxied to `http://localhost:8000` (see
`vite.config.ts`). Production build: `npm run build` → static output in `frontend/dist/`.

## 7. Running tests

```bash
cd backend
source .venv/bin/activate
pytest tests/ -v
```

The suite (30 tests) covers:

- **Upload** — valid PDF, invalid file, oversized file, fake-extension rejection
- **Signature placement** — coordinate conversion math, portrait/landscape, multi-page, out-of-bounds rejection
- **Signing** — full sign flow, original file left untouched, signed PDF downloadable and well-formed
- **Verification** — valid signature, tampered/modified PDF is detected as `document_intact: False`, unsigned PDF, malformed PDF, untrusted dev certificate never reports as trusted
- **Security** — path traversal, unauthorized/nonexistent document access, invalid and expired share tokens

Each test run uses an isolated temp SQLite DB and storage directory (see `tests/conftest.py`), so
it never touches your real `storage/` folder.

## 8. Docker setup

```bash
docker compose up --build
```

Starts:

- `backend` — FastAPI on `http://localhost:8000` (auto-generates the dev certificate on first
  boot if one isn't already present under `./certificates`)
- `frontend` — Vite dev server on `http://localhost:5173`

`./storage` and `./certificates` are bind-mounted so signed documents and the dev key persist
across container restarts, and so you can inspect/regenerate them from the host.

A Postgres service is commented out in `docker-compose.yml` for when you outgrow SQLite — set
`DATABASE_URL` to point at it; nothing else in the app needs to change.

To run just the backend container standalone (no compose):

```bash
docker build -t digital-signer-backend .
docker run -p 8000:8000 -v $(pwd)/storage:/app/storage -v $(pwd)/certificates:/app/certificates digital-signer-backend
```

## 9. How PDF signing works

1. The frontend renders the PDF client-side with PDF.js and lets the user drag a box on a page.
   The box is converted to **normalized `[0,1]` coordinates** relative to the rendered page size
   (`frontend/src/utils/coordinates.ts`), so it survives any zoom level.
2. `POST /api/documents/{id}/signature-fields` sends those normalized coordinates to the backend,
   which looks up the page's true PDF `MediaBox` size (via PyMuPDF) and converts to absolute PDF
   points with a bottom-left origin (`backend/app/utils/coordinates.py`) — this is what pyHanko
   needs and what actually gets stored.
3. `POST /api/documents/{id}/sign` calls the configured `SigningProvider`
   (`backend/app/services/signing/base.py`). The default, `LocalCertificateSigningProvider`
   (`.../local_provider.py`), uses pyHanko's `PdfSigner` with an `IncrementalPdfFileWriter`,
   a `SigFieldSpec` at the chosen location, and a `TextStampStyle` for the visible appearance —
   **all applied in a single `sign_pdf()` call**. The visible stamp is therefore part of the
   signed byte range from the start; nothing is drawn on top afterward, which is what would
   invalidate a real digital signature.
4. The signed PDF is written to `storage/signed/<document-id>.pdf`; the original in
   `storage/original/` is never modified.

## 10. Cryptographically valid vs. trusted

These are two different questions, and the API/UI keep them visibly separate everywhere:

- **Cryptographically valid** — does the signature's math check out, and does the document's
  content still match what was signed? This is answered by pyHanko's `validate_pdf_signature()`
  independent of who issued the certificate. A tampered PDF will correctly show
  `document_intact: false` here even if untouched fields still "look" fine.
- **Certificate trusted** — is the signing certificate part of a chain anchored in a trust store
  Adobe Acrobat (or your OS) actually trusts? The bundled development certificate is
  **self-signed**, so it is cryptographically valid but **never reports as trusted** — the
  verification service validates against an explicitly empty trust-root list by default
  (`backend/app/services/verification/verify.py`), and the UI shows an amber "untrusted
  (development)" badge rather than a false green checkmark.

In short: the development certificate proves the document wasn't altered after signing, but it
does **not** prove who signed it in any way Acrobat, a court, or a counterparty would accept
without additional out-of-band trust. It is **not** an Aadhaar eSign certificate and **not**
issued by a CCA-licensed Certifying Authority.

## 11. Integrating a future eSign provider

The whole app talks to signing through one interface:

```python
class SigningProvider(ABC):
    def sign_pdf(self, input_pdf, output_pdf, signing_config) -> SigningResult: ...
    def get_certificate_info(self) -> dict: ...
```

(`backend/app/services/signing/base.py`)

`LocalCertificateSigningProvider` is one implementation. To add eMudhra, Protean/NSDL, C-DAC, or
another CCA-empanelled Indian eSign provider:

1. Implement `ESignProvider` in `backend/app/services/signing/esign_provider.py` (a stub with a
   detailed docstring is already there) — typically: collect signer consent via the provider's
   hosted flow, send the document/hash to their eSign API, and either receive a fully-signed PDF
   back or a detached CMS/PKCS#7 signature to embed via pyHanko's external-signer support.
2. Set `SIGNING_PROVIDER=esign` in the environment.
3. That's it — `app/services/signing/factory.py` is the only place that branches on this setting.
   The API routes, database models, signature placement UI, verification endpoint, and sharing
   flow never need to change, because they all depend on the `SigningProvider` interface and
   `SigningResult`/`SigningConfig` dataclasses, not on pyHanko specifically.

The same pattern applies to storage (`StorageProvider` → `LocalStorageProvider` today,
`S3StorageProvider` placeholder for later) and notifications (`EmailService` / `WhatsAppService`
interfaces with no-op implementations today).

## 12. Production security considerations

This project implements development-grade security suitable for a local/demo deployment. Before
running this in production, at minimum:

- **Certificates**: replace the local dev certificate with a real signing identity — either a
  CCA-empanelled eSign provider (see section 11) or a properly issued, securely stored
  organizational signing certificate (HSM-backed if possible). Never ship the dev key.
- **Authentication**: the data model (`User`, `Document.user_id`) and route structure are
  authentication-ready, but no auth/session layer is wired up yet — add one (e.g. OAuth2/OIDC)
  and enforce per-user authorization on every document route before exposing this publicly.
- **Storage**: switch `STORAGE_BACKEND=s3` (once implemented) or another durable, access-controlled
  store instead of local disk; enable encryption at rest.
- **Database**: use PostgreSQL (`DATABASE_URL=postgresql+psycopg://...`) with regular backups and
  connection pooling instead of SQLite.
- **Secrets**: set a real, random `SECRET_KEY`; use a secrets manager rather than a `.env` file in
  production hosts.
- **Rate limiting & abuse prevention**: add rate limiting on upload/verify/sign endpoints and on
  share-link resolution.
- **TLS**: terminate HTTPS in front of both the frontend and backend; set `CORS_ORIGINS` to the
  real production origin only.
- **Audit log retention**: `AuditLog` records are written but have no retention/export policy —
  define one that matches your compliance requirements.
- **Dependency scanning**: pin and regularly update `pyHanko`, `cryptography`, and other
  security-sensitive dependencies; subscribe to their security advisories.

---

## Project structure

```
digital-signature-app/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (documents, signing, verification, sharing, health)
│   │   ├── core/            # Settings (env-driven config)
│   │   ├── db/               # SQLAlchemy engine/session
│   │   ├── models/          # ORM models + enums
│   │   ├── schemas/         # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── signing/      # SigningProvider interface, local (pyHanko) + eSign stub
│   │   │   ├── storage/      # StorageProvider interface, local + S3 stub
│   │   │   ├── sharing/      # Share links, email/WhatsApp placeholders
│   │   │   └── verification/ # pyHanko-based signature validation
│   │   └── utils/            # Coordinate conversion, PDF inspection, filename/hash security helpers
│   ├── tests/                # pytest suite (30 tests)
│   └── alembic/               # DB migrations
├── frontend/
│   └── src/
│       ├── components/       # PdfSignaturePlacer, AppShell, UI primitives
│       ├── pages/            # Landing, Upload, DocumentViewer, SignConfirm, SignResult, Verify, SharedDocument
│       ├── services/          # Typed API client
│       └── utils/             # Pixel <-> normalized coordinate conversion
├── certificates/               # Dev cert/key (generated, gitignored)
├── storage/                    # original / signed / temp files (gitignored)
├── scripts/create_dev_certificate.py
├── docker-compose.yml
├── Dockerfile
└── .env.example
```
