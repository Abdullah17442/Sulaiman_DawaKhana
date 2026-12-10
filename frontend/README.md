# Next.js frontend

The frontend uses the App Router and calls the FastAPI service through `services/api-client.ts`. It does not connect to MongoDB or load model files. Until each FastAPI endpoint is available, the corresponding UI action will show a service error.

## Start locally

```powershell
Copy-Item .env.example .env.local
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` to the FastAPI origin. The current backend exposes only its root and `/ping-db` checks; the `/api/v1` routes in the client follow `API-Contract.md` and require the backend implementation and matching CORS configuration. The text prediction wrapper follows the draft contract's string input, but the model catalogue describes structured age, sex, and blood-count features. Align that request schema with the backend before exposing text prediction in the UI.

## Mock mode (Phase 0 fixtures)

Set `NEXT_PUBLIC_USE_MOCK_API=true` in `.env.local` to run the UI without the backend. Components import `api` from `services/index.ts`, which then uses `services/mock-api-client.ts`: an in-memory client seeded from `fixtures/phase0.ts` (the `API-Contract.md` examples). It supports every endpoint, including 400/404/415 errors, and resets on page reload. Open `/chat/conv_abc123` for the seeded conversation. Set the flag to `false` once the FastAPI endpoints exist; no component changes are needed.

Run `npm test` for the service-layer tests.

## Routes

- `/` — landing page
- `/chat` — start a conversation
- `/chat/[id]` — load and continue a conversation

Run `npm run lint` for ESLint and `npm run typecheck` for TypeScript checks.
