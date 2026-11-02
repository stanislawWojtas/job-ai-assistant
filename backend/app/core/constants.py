from pathlib import Path

# Embedding vector size used by every pgvector column.
# It depends on the chosen embedding model (e.g. 384 for MiniLM-class models, 300 for spaCy vectors),
# so change it here only. Changing it also requires a migration for the existing Vector columns.
EMBEDDING_DIM = 384

# Single source of truth for the skill dictionary, loaded into the skills table by app.services.skill_seed
SKILLS_SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "skills.json"
