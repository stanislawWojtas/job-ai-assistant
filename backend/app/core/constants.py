from pathlib import Path

# Embedding vector size used by every pgvector column.
# It depends on the chosen embedding model (e.g. 384 for MiniLM-class models, 300 for spaCy vectors),
# so change it here only. Changing it also requires a migration for the existing Vector columns.
EMBEDDING_DIM = 384

# backend/Dockerfile downloads this model into the image, so a new name must be changed there too
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
# The model reads 128 tokens at most and silently cuts the rest, so documents are encoded in chunks of this size
EMBEDDING_CHUNK_MAX_WORDS = 80

# Single source of truth for the skill dictionary, loaded into the skills table by app.services.skill_seed
SKILLS_SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "skills.json"

# Largest value of the PostgreSQL INTEGER type, used by the skills primary key
POSTGRES_INTEGER_MAX = 2_147_483_647

# ---------- PDF text extraction ----------

# A gap between two characters larger than this fraction of the font size starts a new word. The gap between
# words is about 0.25-0.33 of the font size and the gap between letters is close to zero, so a relative
# threshold works for every font size. pdfplumber's default fixed 3 pt glues words together in PDFs that
# have no space characters and a small font (about 2.8 pt gap at 10 pt)
PDF_WORD_GAP_FONT_RATIO = 0.15
# A vertical strip without characters at least this wide (in points) separates two columns. The gap between the
# columns of a CV is about 30-40 pt, while one-column text has no strip without characters over the whole page height
PDF_COLUMN_GUTTER_MIN_WIDTH = 20
# The gap between columns is searched only in this part of the page width, so the margins are not taken for it
PDF_COLUMN_SEARCH_RANGE = (0.3, 0.7)

# ---------- Skill extractor: spaCy ----------

SPACY_MODEL_NAME = "en_core_web_sm"
SPACY_EXCLUDED_COMPONENTS = ["parser", "lemmatizer", "ner"]
# Without this rule "C#/.NET" and "C++/Java" stay single tokens and never match the dictionary
SKILL_TOKEN_INFIX = r"[/#]"
# PDF text uses this hyphen in names like scikit-learn, which then do not match the dictionary
NON_BREAKING_HYPHEN = "‑"
# Terms this short are ordinary text in other letter cases ("go", "ai"), so their case must match
CASE_SENSITIVE_MAX_LENGTH = 2
# These terms are also ordinary English words ("the rest of the team", "react quickly"). A false skill
# undermines the extractor more than a missed one, so they count only in the spelling of the dictionary
CASE_SENSITIVE_TERMS = {
    "REST",
    "SOLID",
    "React",
    "Spring",
    "Rust",
    "Swift",
    "Spark",
    "Unity",
    "Chef",
    "Puppet",
    "Jest",
    "Helm",
    "Bootstrap",
    "Electron",
    "Eclipse",
    "Flask",
    "Mocha",
    "Dart",
    "Ruby",
    "Assembly",
    "Rails",
    "Mongoose",
    "Doctrine",
    "Twig",
    "Beautiful Soup",
    "Presto",
    "Parquet",
    "Kinesis",
    "Bicep",
    "Application Insights",
    "Consul",
    "Sentry",
    "Jasmine",
    "Puppeteer",
    "Allure",
    "Yarn",
    "Storybook",
    "Confluent",
    "Excel",
}

# ---------- Skill extractor: lines and sections ----------

BULLET_CHARS = "-*•–·"
MAX_HEADING_WORDS = 4
MAX_EVIDENCE_PER_SKILL = 3
MAX_SNIPPET_LENGTH = 200

# The first section with a matching keyword wins, so the order of the sections matters
CV_SECTION_KEYWORDS = {
    "experience": ["experience", "employment", "work history", "doświadczenie", "praca", "zatrudnienie"],
    "projects": ["projects", "portfolio", "projekty"],
    "education": [
        "education",
        "courses",
        "certificates",
        "certifications",
        "edukacja",
        "wykształcenie",
        "kursy",
        "certyfikaty"
    ],
    "skills": ["skills", "technologies", "tech stack", "umiejętności", "technologie", "kompetencje"],
}
OFFER_SECTION_KEYWORDS = {
    # Goes first because "Preferred qualifications" also contains a keyword of requirements
    "nice_to_have": [
        "nice to have",
        "nice-to-have",
        "bonus",
        "preferred",
        "desirable",
        "mile widziane",
        "dodatkowym atutem"
    ],
    # Phrases with an apostrophe use the straight one; a typographic apostrophe (’) does not match them
    "requirements": [
        "requirements",
        "qualifications",
        "must have",
        "must-have",
        "what we expect",
        "you have",
        "skills",
        "essential",
        "what you'll bring",
        "what you will bring",
        "wymagania",
        "oczekujemy"
    ],
    "responsibilities": [
        "responsibilities",
        "your tasks",
        "what you will do",
        "what you'll do",
        "tech stack",
        "technologies",
        "obowiązki",
        "zadania",
        "zakres obowiązków"
    ],
    "about": ["about us", "about the job", "about the project", "about the company", "o nas", "o projekcie", "o firmie"],
    "benefits": ["benefits", "we offer", "perks", "oferujemy", "benefity"],
}
SECTION_KEYWORDS = {"cv": CV_SECTION_KEYWORDS, "offer": OFFER_SECTION_KEYWORDS}
# Section of the text before the first heading
DEFAULT_SECTION = {"cv": "other", "offer": "unknown"}

# ---------- Skill extractor: weights ----------

CV_SECTION_WEIGHTS = {"experience": 1.0, "projects": 0.9, "education": 0.7, "other": 0.7, "skills": 0.6}
# "unknown" counts as required: it is better to show the candidate a gap than to hide it
OFFER_SECTION_WEIGHTS = {
    "requirements": 2.0,
    "responsibilities": 1.5,
    "nice_to_have": 1.0,
    "about": 0.5,
    "benefits": 0.0,
    "unknown": 2.0,
}
OFFER_OPTIONAL_PHRASES = ["nice to have", "is a plus", "is an advantage", "mile widziane", "atutem"]
OFFER_OPTIONAL_WEIGHT = 1.0
OFFER_REQUIRED_PHRASES = ["required", "must have", "wymagane", "wymagana", "wymagany"]
OFFER_REQUIRED_WEIGHT = 2.0
INFERRED_SKILL_FACTOR = 0.8
WEIGHT_DECIMALS = 2

# ---------- Match analysis ----------

# Match strength of a required skill confirmed only in the skill profile. Without evidence in the CV
# it counts less than any skill written in the CV (the weakest CV section weight is 0.6)
PROFILE_ONLY_MATCH_STRENGTH = 0.5
# Weight α of the skill score in the final score; the semantic score gets 1 - α. Cosine similarity has
# no absolute scale and hardly tells technology stacks apart, so it gets the smaller weight
SKILL_SCORE_WEIGHT = 0.7
MATCH_METHOD_VERSION = "v1"

# ---------- Cover letter: LLM ----------

# OpenAI's replacement for gpt-4o-mini, which shuts down on 14.01.2027. The model actually used
# is saved with every letter, so changing it here does not blur the evaluation
LLM_MODEL = "gpt-6-luna"
# Low and fixed, so letters for the same analysis differ little between runs
LLM_TEMPERATURE = 0.2
# Writing a letter needs no reasoning; reasoning tokens would only add cost and latency
LLM_REASONING_EFFORT = "none"
LLM_TIMEOUT_SECONDS = 30
# Change it whenever the prompt or the response schema changes, so evaluated letters stay comparable
COVER_LETTER_PROMPT_VERSION = "v1"

# ---------- Cover letter: anonymization ----------

EMAIL_PATTERN = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
# Only explicit links and known profile hosts: a general "domain/path" rule would also remove "Node.js/Express".
# A link ends at a comma or semicolon, which separate items in contact lines of a CV
URL_PATTERN = r"(?:https?://|www\.)[^\s,;]+|\b(?:linkedin|github|gitlab)\.com/[^\s,;]*"
# 9-15 digits with single separators; date ranges such as "2019 - 2021" stay untouched
PHONE_PATTERN = r"\(?\+?\d(?:[ ()-]{0,2}\d){8,14}"
EMAIL_PLACEHOLDER = "[EMAIL]"
URL_PLACEHOLDER = "[URL]"
PHONE_PLACEHOLDER = "[PHONE]"

# ---------- Auth: refresh tokens ----------

REFRESH_TOKEN_COOKIE_NAME = "refresh_token"
# Path "/" and not "/auth": the frontend may reach the API through a proxy prefix, and a cookie with a
# narrower path would then never be sent. httpOnly + SameSite=Strict keep it safe on the other endpoints
REFRESH_TOKEN_COOKIE_PATH = "/"
REFRESH_TOKEN_BYTES = 32

# ---------- Rate limiting ----------

# Per client IP and email, so guessing one account's password is slowed down, while users behind
# the same proxy (e.g. the Vite dev server) don't block each other
LOGIN_RATE_LIMIT = 5
LOGIN_RATE_WINDOW_SECONDS = 60
# Per user: every letter is a paid call to the LLM API
COVER_LETTER_RATE_LIMIT = 10
COVER_LETTER_RATE_WINDOW_SECONDS = 3600
