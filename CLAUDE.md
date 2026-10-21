Always communicate with the user, explain concepts, and answer questions in Polish. However, all generated code, variables, and code comments must remain strictly in English.

# Project Context
- **Name**: job-ai-assistant.
- **Goal**: A web application acting as a personal career assistant that automates and optimizes the job application process.
- **Core Workflow**:
  - Users can upload and manage multiple versions of their CVs.
  - Users manually paste job offer descriptions (Manual Data Injection) to completely avoid scraping and legal issues.
  - **Hybrid Architecture (NLP + LLM)**: 
    1. Before using an LLM, a classical NLP module (e.g., Word2Vec/spaCy) vectorizes the CV and the job offer.
    2. The system calculates cosine similarity directly in PostgreSQL to evaluate the candidate's fit.
    3. Only then, an LLM (GPT-4o-mini for now) is used to identify missing skills and generate highly personalized cover letters that hide weaknesses and highlight strengths.
  - **Optional Feature**: LLM-based interview simulation based on the analyzed missing skills.

# Technology Stack
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0 (ORM), Pydantic v2 (DTO), Alembic.
- **Package Management**: `uv` (instead of pip/poetry).
- **Database**: PostgreSQL with the `pgvector` extension for storing and querying text vectors (cosine similarity).
- **Frontend**: React, TypeScript, Vite, Tailwind CSS.
- **Infrastructure**: Monorepo with 3 separate containers (db, backend, frontend) orchestrated by `docker-compose.yml`.
- **AI Integration**: OpenAI API utilizing Structured Outputs (JSON)

# Architectural Rules
- **Selective UUIDs Strategy**: 
  - Business entities (`users`, `cv_documents`, `job_offers`, `match_analyses`, `cover_letters`, `interview_simulations`) must use UUIDs as primary keys to prevent IDOR attacks.
  - Dictionary tables (`skills`, `user_skills`) must use Integer primary keys for maximum performance.
- **Database Relations**: The `match_analyses` table is the central junction of the system. Cover letters and interview simulations must be linked directly to a specific match analysis (`match_analysis_id`), not just the job offer, to maintain full algorithmic context.
- **Data Modeling (SQLAlchemy 2.0)**: Use `DeclarativeBase` with strict typing using `Mapped` and `mapped_column`.
- **Validation (Pydantic v2)**: Strict separation between ORM Entity models (in `app/models/`) and Pydantic DTOs (in `app/schemas/`). Schemas must follow the `Base` / `Create` / `Response` inheritance pattern. Always use `model_config = ConfigDict(from_attributes=True)` in Response schemas.
- **Directory Structure**: 
  - `app/api/`: Only HTTP REST routers.
  - `app/services/`: All business logic, NLP vectorization, and LLM integrations must be isolated here.

# Main Commands
- Run infrastructure: `docker compose up --build`.
- Create a migration: `uv run alembic revision --autogenerate -m "name"`.
- Apply migrations: `uv run alembic upgrade head`.