# Database, Atlas, and Neon Migration Guide

PostgreSQL is the single database for GeneralDoctor AI (Sulaiman DawaKhana).
Declarative SQL schemas live in [`database/schema/`](../database/schema/), versioned migrations live in [`database/migrations/`](../database/migrations/), and [Atlas](https://atlasgo.io/) manages diffs and applies them against [Neon](https://neon.tech/) branches.

---

## 1. Naming & Module Boundary Conventions

Every table belongs to one backend module and uses that module's prefix. **No module queries another module's tables or creates cross-module foreign keys.** Cross-module references store opaque prefixed IDs (`usr_...`, `case_...`, `turn_...`, `rpt_...`, `img_...`, `asm_...`, `sum_...`, `msg_...`, `fact_...`, `kb_...`) as `TEXT`.

| Schema File | Module | Table Prefix | Tables |
|---|---|---|---|
| `01_platform.sql` | `platform/` | `plat_` | `plat_users`, `plat_sessions`, `plat_idempotency_keys` |
| `02_cases.sql` | `cases/` | `cases_` | `cases_cases`, `cases_turns`, `cases_messages`, `cases_structured_inputs` |
| `03_context.sql` | `context/` | `ctx_` | `ctx_user_facts`, `ctx_case_summaries`, `ctx_agent_states` |
| `04_reports.sql` | `reports/` | `rpt_` | `rpt_reports`, `rpt_extracted_fields` |
| `05_imaging.sql` | `imaging/` | `img_` | `img_images` |
| `06_models.sql` | `models/` | `mdl_` | `mdl_registry_entries`, `mdl_shadow_runs` |
| `07_orchestration.sql` | `orchestration/` | `orch_` | `orch_assessments`, `orch_assessment_steps` |
| `08_knowledge.sql` | `knowledge/` | `kb_` | `kb_sources`, `kb_chunks` |
| `09_summary.sql` | `summary/` | `sum_` | `sum_doctor_summaries` |
| `10_audit.sql` | `audit/` | `audit_` | `audit_safety_events`, `audit_workflow_events`, `audit_access_log`, `audit_tombstones` |

**General SQL rules:**
- Identifiers: `snake_case` everywhere (`user_id`, `created_at`, `idx_<table>_<purpose>`).
- Timestamps: always `TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
- Flexible payloads/snapshots: `JSONB`.
- Enums: `TEXT` with explicit `CHECK (...)` constraints matching `docs/API_CONTRACT.md`.
- Safety & audit: `cases_messages` and `audit_safety_events` are append-only; deletions use `audit_tombstones`.

---

## 2. Prerequisites (One-Time Setup)

1. **Install Atlas CLI**
   - macOS / Linux: `curl -sSf https://atlasgo.sh | sh`
   - Windows (PowerShell):
     ```powershell
     $dir = "$env:LOCALAPPDATA\Programs\atlas"
     New-Item -ItemType Directory -Force -Path $dir | Out-Null
     Invoke-WebRequest -Uri "https://release.ariga.io/atlas/atlas-windows-amd64-latest.exe" -OutFile "$dir\atlas.exe"
     ```
     Add `$env:LOCALAPPDATA\Programs\atlas` to your `PATH` (or run via Docker: `docker compose run --rm atlas ...`).
   - Verify: `atlas version`
2. **Dev Database (for Atlas diffing)**
   - Default in `atlas.hcl`: `docker://postgres/16/dev?search_path=public` (requires Docker running).
   - **No Docker?** Create an empty Neon branch named `atlas-dev` (or a local Postgres DB) and set:
     ```bash
     export ATLAS_DEV_URL="postgres://<user>:<pass>@<direct-neon-host>/neondb?sslmode=require"
     ```
3. **Neon Connection String Rule (Important)**
   - Neon provides two hostnames: **Pooled** (`-pooler.` in host) and **Direct** (no `-pooler`).
   - **Atlas MUST use the Direct (non-pooled) connection string** because migrations require advisory locks and session-level DDL.
   - Your application runtime should use the Pooled URL.

---

## 3. Team Workflow: Schema Changes with Atlas + Neon

Never edit a Neon database manually in the SQL Editor for shared environments. Always go through `database/schema/*.sql` -> `atlas migrate diff` -> PR -> `atlas migrate apply`.

### Step 1: Create a Neon Branch for Your Feature
In the Neon Console or via `neonctl`:
```bash
neonctl branches create --name feat/my-schema-change --parent dev
neonctl connection-string feat/my-schema-change --role-name neondb_owner
```
Set your direct URL in your shell (never commit `.env` or secrets):
```bash
export DATABASE_URL="postgres://<user>:<pass>@<direct-branch-host>/neondb?sslmode=require"
```

### Step 2: Edit the Declarative Schema
Update the relevant module file in `database/schema/` (for example, `database/schema/02_cases.sql`).

### Step 3: Generate a Versioned Migration
Run Atlas to diff `database/schema/` against `database/migrations/`:
```bash
atlas migrate diff <descriptive_migration_name> --env neon_branch
```
This creates a timestamped `.sql` file in `database/migrations/` and updates `database/migrations/atlas.sum`.

### Step 4: Lint & Apply to Your Neon Branch
Check for destructive changes and apply the migration to your isolated Neon branch:
```bash
atlas migrate lint --env neon_branch --latest 1
atlas migrate apply --env neon_branch
```
Inspect the live branch schema if needed:
```bash
atlas schema inspect --env neon_branch
```

### Step 5: Commit & Open a PR
Commit both the updated `database/schema/*.sql` and the generated `database/migrations/*` files (including `atlas.sum`):
```bash
git add database/schema database/migrations
git commit -m "Add <change> schema migration"
```
Teammates reviewing your PR only need to read the `.sql` diff and migration file.

### Step 6: Promote to Shared `dev` / `main`
Once merged, apply pending versioned migrations to the target Neon branch:
```bash
# Shared dev
DATABASE_URL="<direct-neon-dev-url>" atlas migrate apply --env neon_dev

# Production (uses neon_prod env; destructive lint enabled)
DATABASE_URL="<direct-neon-prod-url>" atlas migrate apply --env neon_prod
```

---

## 4. Quick Reference Commands

| Task | Command |
|---|---|
| Check migration status | `atlas migrate status --env neon_branch` |
| Generate migration from schema edits | `atlas migrate diff <name> --env local` |
| Validate migration directory integrity | `atlas migrate validate --env local` |
| Apply pending migrations | `atlas migrate apply --env neon_branch` |
| Inspect live DB as SQL | `atlas schema inspect --env neon_branch --format "{{ sql . }}"` |
| Preview schema diff without writing | `atlas schema diff --from "$DATABASE_URL" --to "file://database/schema" --dev-url "$ATLAS_DEV_URL"` |

> [!WARNING]
> Never edit an already-applied migration file in `database/migrations/`. If you need a fix, update `database/schema/*.sql` and generate a new migration with `atlas migrate diff`.

---

## 5. Automatic Schema Checks & Migration (Docker & CI)

- **Local Docker (`docker compose up`):**
  1. `postgres` starts PostgreSQL 16.
  2. `postgres-init` ensures a clean `atlas_dev` database exists for Atlas diffing.
  3. `atlas` runs `atlas schema apply --env local --auto-approve` on every startup — checking `database/schema/*.sql` against local Postgres and applying any changes automatically.
  4. `atlas-neon` automatically checks and applies `database/schema/*.sql` to Neon if `DATABASE_URL` is set in `.env` (or skips cleanly if unset).
  5. `backend` starts only after both `atlas` and `atlas-neon` succeed.
- **GitHub Actions (`.github/workflows/database-migrations.yml`):**
  - Runs on every PR or push touching `database/**` or `atlas.hcl`.
  - Validates `database/schema/*.sql` against a clean Postgres 16 + `atlas_dev` instance and verifies `database/migrations/` integrity.
  - On push to `main`, if `NEON_DIRECT_DATABASE_URL` is set in repository secrets, automatically applies migrations to the Neon `dev` branch.
