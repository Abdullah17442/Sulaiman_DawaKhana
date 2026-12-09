# Project word guide

Use this page when a project word is unfamiliar. The team guides are in
`docs/team-a/` and `docs/team-b/`.

| Word | Simple meaning |
|---|---|
| **Backend** | The part of the app that runs behind the screen and handles requests. |
| **Case** | One conversation about one health concern. |
| **Team A** | Builds the app parts users use and the parts that receive and save their information. |
| **Team B** | Builds safety checks and the steps that prepare information for users or clinicians. |
| **Module** | A folder of code with one job. For example, `cases/` handles conversations. |
| **API** | The set of addresses the app uses to send and receive information. |
| **Route** | One API address that performs a task, such as saving a message. |
| **Router / `APIRouter`** | A FastAPI group of related API routes. A module exports it as `router`; the app mounts it under `/api/v1`. |
| **Interface / Protocol** | A typed agreement describing what operations a service provides, including its inputs and outputs. A Protocol is a Python way to express that agreement. |
| **`contracts/`** | The folder containing interfaces both teams use. |
| **Fake** | A small pretend version used in a test instead of a real service. |
| **Test** | A check that confirms the code behaves as expected; a passing test does not grant clinical or model approval. |
| **Stub** | A placeholder file that is waiting for its real code. |
| **Sentinel approval / review** | A required independent safety review. Do not claim it has passed unless the review is completed and recorded. |
| **M1 / M2** | Project-specific labels for interface roles. Their signatures, return types, or failure behavior are not final unless explicitly approved; authors cannot independently review their own work. |
| **Model promotion** | Approving and enabling a model for a specified use. It requires the project's model and clinical approvals; a model result is not a diagnosis. |
| **`pending_team_b`** | App status meaning a listed Team B route module has no exported `router` yet. The Team A app can start, but the Team B route is not mounted or considered delivered. |
| **Safety Gate** | The check that looks for signs of an emergency before other work continues. |
| **Emergency Safety Engine** | The rules that check messages for emergency signs. |
| **Orchestration** | The part that runs the safety check first and then manages any allowed next steps. |
| **`model_check/`** | An optional extra check. It may make a response more urgent, but never less urgent. |
| **`matched`** | An emergency sign was found; show the urgent message. |
| **`needs_clarification`** | The message is unclear; ask a question and do not continue yet. |
| **`engine_unavailable`** | The emergency check could not finish; show the safe urgent message. |
| **`no_match`** | The check finished and did not find an emergency sign. |
| **Fallback** | The safe, simpler response used when a more advanced step is unavailable. |
| **Model** | A program that finds patterns in information. Its result is not a diagnosis. |
| **Model registry** | The list of models the app knows about and how to use them. |
| **Knowledge search** | Finding information in approved health documents. |
| **OCR** | Software that reads words from a photo or scanned page. |
| **Audit log** | A record of important actions taken by the app. |
| **`null` / draft** | Empty or not yet approved. Never replace a missing medical value with a guess. |
| **Clinician** | A qualified health professional who approves medical rules and values. |
| **Approved** | Checked and accepted by the right person. Medical rules need a clinician's approval. |
| **Product owner** | The person who decides product choices, such as how long information is kept. |
| **Team lead** | The person to contact when teams disagree or a shared change is needed. |
| **Pytest** | The command-line tool used to run this project's Python tests. |
| **Commit** | A saved change in the project's history. |

## Safety reminder

This app offers guidance, not a diagnosis. It must not tell someone what
disease they have, recommend a medicine or dose, or change their treatment.
Only a clinician can approve medical rules, wording, or values.
