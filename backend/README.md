# COVID-19 AI Chatbot backend

From the project root, install the backend dependencies into the same Python
interpreter selected in VS Code. For Python 3.13:

```powershell
py -3.13 -m pip install -r requirements.txt
```

Put `MONGODB_URI=...` and `GEMINI_API_KEY=...` in `backend/.env`. The backend
loads this file relative to its source location, regardless of the current
working directory. Existing process environment variables take precedence.
Do not leave template placeholders in the URI or commit `.env`; Git ignores it.
The cluster hostname shown in the supplied guide is `cluster0.174prf0.mongodb.net`.
Clear any stale `MONGODB_URI` from the current PowerShell session if you want
the value in `backend/.env` to take effect, then start the API from the project root:

```powershell
Remove-Item Env:MONGODB_URI -ErrorAction SilentlyContinue
py -3.13 -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/ping-db`. A successful
connection returns HTTP 200 and `{"ok": true, "message": "Connection established"}`.
Connection errors return HTTP 503.

The API contract health endpoint is available at
`http://127.0.0.1:8000/api/v1/health`.

Configure Gemini for chat on the backend with `GEMINI_API_KEY`. The optional
`GEMINI_MODEL` setting defaults to `gemini-2.0-flash`; `GEMINI_TIMEOUT_MS`
defaults to `20000` milliseconds and applies to chat and OCR provider requests.
`MONGODB_SERVER_SELECTION_TIMEOUT_MS` defaults to `5000`. Keep these values in
the backend environment, never in frontend configuration. Missing credentials
and provider outages return a safe service-unavailable error; provider timeouts
return HTTP 504.

## Deploy the backend to Render

The root `render.yaml` defines the Python web service, health check, start
command, and a Standard instance suitable for the in-process PyTorch models.
This plan is paid; review Render's current pricing or change the plan before
creating the service if needed. Create the service from the repository's
Blueprint. Set the prompted
`MONGODB_URI`, `GEMINI_API_KEY`, and `CORS_ORIGINS` values in Render. For
`CORS_ORIGINS`, enter comma-separated origins including the Vercel production
domain, for example `https://your-app.vercel.app`; do not include URL paths or
use `*`. Add any Vercel preview origins that need browser access. Keep secrets
in Render environment variables; never commit them.

Render's health check uses `/api/v1/health`. MongoDB and Gemini credentials are
needed for their respective features, but not for the health check. After the
backend is live, set Vercel's `NEXT_PUBLIC_API_BASE_URL` to the Render HTTPS
service origin and redeploy.

Initialize the MongoDB collections using the same `backend/.env` file:

```powershell
py -3.13 -m backend.database.setup
```

Run the unit tests with:

```powershell
py -3.13 -m unittest discover -v
```

## Test-report OCR and document extraction

The `POST /api/v1/documents/extract` endpoint accepts PDF, JPEG, PNG, and WebP
documents up to 15 MB by default. PDFs with embedded text are extracted locally
with `pypdf`.

Image OCR and scanned-PDF OCR first use Tesseract when it is installed and
available in `PATH`. If Tesseract is unavailable, configure `GEMINI_API_KEY` in
the backend environment to use Gemini OCR fallback. The OCR fallback must not
produce or alter medical predictions.

Override limits with `MAX_DOCUMENT_SIZE_BYTES`. Document extraction does not
run a COVID-19 model and should be treated only as text extraction; extracted
text requires user review and must not be presented as a diagnosis.

The MongoDB password appears in the supplied installation guide. Rotate that credential
before using it outside this local connectivity check.
