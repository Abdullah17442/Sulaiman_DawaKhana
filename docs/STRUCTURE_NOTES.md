# GeneralDoctor AI: added folder structure (structure only, no implementation)

Drop these files into the repo root. No existing file is overwritten (checked: 0 collisions).
Existing code, tests, models/ artefact folders and docs are untouched.
Existing suite: 399 passed before and after. Gold set output identical.

## Notes
- Every .py file holds only a docstring (purpose, owner team, contract reference). No logic.
- backend/pyproject.toml is NOT changed. It is a shared file (Phase 0.2, dynamic extras) and needs the joint step.
- Existing model folders (models/dengue_text/ and so on) stay where they are. The new
  models/<pathway>/<model>/ folders are the plugin homes (B2.4). Their names are placeholders.
- Agent folders sit under orchestration/agents/ (Team B). Extraction and quality logic stays in
  reports/ and imaging/ (Team A); the agent folders only wrap those facades.
