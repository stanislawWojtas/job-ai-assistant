Always communicate with the user, explain concepts, and answer questions in Polish. However, all generated code, variables, and code comments must remain strictly in English.

# Project Context
- **Name**: job-ai-assistant. This is an engineering thesis project (deadline: 31.12.2026).
- **Goal**: A web application acting as a personal career assistant that automates and optimizes the job application process.
- **Core Workflow**:
  - Users upload and manage multiple versions of their CVs (pasted text or PDF).
  - Users manually paste job offer descriptions (Manual Data Injection) to avoid scraping and legal issues.
  - Users keep a confirmed skill profile (`user_skills`), chosen from the skill dictionary.
- **Hybrid Architecture (NLP + LLM)**. The custom NLP module is the core of the thesis; the LLM only interprets and writes:
  1. **Skill extraction** (same module for CVs and offers): a skill dictionary + spaCy `en_core_web_sm`, used for linguistics only: tokenization (with an extra split on `/` and `#`) and `PhraseMatcher` (`LOWER` and `ORTH` attributes) on the dictionary names and synonyms. The unit of context and evidence is a line of text. No lemmatization (a deliberate limitation): the `parser`, `lemmatizer` and `ner` components are excluded. Precision over recall: no guessing skills from interpretation. Each skill is stored with evidence (CV/offer section and snippet). Offer skills get a requirement weight `w_req` based on their section.
  2. **Embeddings**: one `sentence-transformers` model with 384-dimensional vectors (`EMBEDDING_DIM` in `app/core/constants.py`); the spaCy pipeline from point 1 is never used for vectors.
  3. **Scoring** in `match_analyses`: `score_semantic` = cosine similarity of the CV and offer embeddings, computed in PostgreSQL (pgvector); `score_skill` = weighted coverage of the offer's required skills by the candidate's skill set `C = CV skills ∪ profile skills`; `score_final` combines both. Missing skills are computed deterministically, never by the LLM.
  4. **LLM** (gpt-6-luna, OpenAI Structured Outputs; `LLM_MODEL` in `app/core/constants.py`): only generates the cover letter from the analysis. It may mention only skills from `C`; missing skills are forbidden. After generation the skill extractor checks the letter; skills outside the matched set are saved as `unsupported_skills` and returned as a warning (the letter is not blocked or regenerated).
- **Out of MVP scope**: interview simulation, import from a link, years of experience / seniority. Do not implement them unless explicitly asked.

# Keep It Simple
- Stick to the agreed scope and the simplest working solution. The thesis has a fixed deadline, and every extra mechanism is a risk that the app stops working correctly.
- Do not add fallbacks, extra validators, configuration options, or edge-case handling that the task does not ask for.
- Evaluate every change by the risk of breaking existing behavior. Prefer small, focused changes that match existing code.
- If you notice an improvement or an edge case outside the task, mention it in the summary as a limitation or future work instead of implementing it.

# Technology Stack
- **Backend**: Python 3.13, FastAPI, SQLAlchemy 2.x (ORM), Pydantic v2 (DTO), Alembic, pytest.
- **Package Management**: `uv` (never pip/poetry). Add dependencies with `uv add <package>`.
- **Database**: PostgreSQL with the `pgvector` extension.
- **Frontend**: React, TypeScript, Vite, Tailwind CSS.
- **Infrastructure**: Monorepo with 3 containers (db, backend, frontend) orchestrated by `docker-compose.yml`.

# Architectural Rules
- **Layers** (follow the existing job offer and auth code as the reference):
  - `app/api/`: HTTP routers only. Each endpoint declares `response_model`, `status_code` and `summary`. Routers translate domain exceptions into `HTTPException`.
  - `app/services/`: all business logic, NLP and LLM integrations. Services own the transaction (`commit`, `rollback`, `refresh`) and raise domain exceptions (e.g. `EmailAlreadyRegistered`).
  - `app/repositories/`: data access only. Repositories never commit; they use `add` + `flush`.
  - `app/api/deps.py`: dependency injection via `Annotated` aliases (`...RepositoryDep`, `...ServiceDep`, `CurrentUser`, `SessionDep`).
  - `app/core/`: configuration, database, security, constants.
- **Ownership / IDOR**: every read, update and delete of a user's resource filters by `user_id` in the database query (e.g. `get_for_user(id, user_id)`). Another user's resource returns 404, not 403.
- **Selective UUIDs**: business entities (`users`, `cv_documents`, `job_offers`, `match_analyses`, `cover_letters`, `interview_simulations`) use UUID primary keys. The dictionary table `skills` uses an Integer primary key; `user_skills` uses the composite key (`user_id`, `skill_id`).
- **Database Relations**: `match_analyses` is the central junction. Cover letters and interview simulations link to a specific `match_analysis_id`, not just the job offer. One CV/offer pair may have several analyses (`method_version`).
- **Data Modeling (SQLAlchemy 2.0)**: `DeclarativeBase` with strict typing via `Mapped` and `mapped_column`. Schema changes always go through an Alembic migration.
- **Validation (Pydantic v2)**: ORM models in `app/models/`, DTOs in `app/schemas/`. Schemas follow the `Base` / `Create` / `Update` / `Response` pattern. Response schemas use `model_config = ConfigDict(from_attributes=True)`.

# Python Style
- Type-hint every function signature, including return types. Use modern syntax: `str | None`, `list[str]`, `dict[str, int]` (not `Optional`/`List`).
- Imports at the top in three groups separated by a blank line: standard library, third-party, `app.*`. Use absolute imports (`from app.services.x import Y`).
- Naming: `snake_case` for functions and variables, `PascalCase` for classes, `UPPER_CASE` for constants (kept in `app/core/constants.py`). Domain exceptions are plain `Exception` subclasses named after the problem (`CVNotFound`).
- Keep functions short and synchronous (`def`, not `async def`), as in the existing code.
- Comments explain *why*, not *what*. Use a short docstring only where behavior is not obvious.
- No magic numbers in logic: name weights and thresholds as constants.
- No new linters or formatters unless asked; follow the formatting of the surrounding code (4 spaces, one argument per line in long calls).

# Tests
- pytest against a real PostgreSQL database (no mocks of the database). Reuse the fixtures in `tests/conftest.py`.
- Test users use the `pytest_` email prefix so cleanup never touches real data.
- One test file per router (`tests/test_<resource>.py`), tests grouped in classes. Cover the happy path, user isolation (404 for another user's resource), missing token (401) and validation (422).
- Run tests before finishing a task and report the result.

# Main Commands
- Run infrastructure: `docker compose up --build`.
- Run tests: `uv run pytest` (from `backend/`).
- Create a migration: `uv run alembic revision --autogenerate -m "name"`.
- Apply migrations: `uv run alembic upgrade head`.

# Commits
Do not add Co-Authored-By or Claude-Session in commit lines 