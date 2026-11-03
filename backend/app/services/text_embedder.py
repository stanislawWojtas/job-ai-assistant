from functools import lru_cache

import torch
from sentence_transformers import SentenceTransformer

from app.core.constants import EMBEDDING_CHUNK_MAX_WORDS, EMBEDDING_DIM, EMBEDDING_MODEL_NAME


class EmbeddingDimensionMismatch(Exception):
    pass


@lru_cache(maxsize=1)
def load_embedding_model() -> SentenceTransformer:
    model = SentenceTransformer(EMBEDDING_MODEL_NAME, device="cpu")
    # Replacing the model without a migration of the Vector columns would otherwise break saving
    dimension = model.get_embedding_dimension()
    if dimension != EMBEDDING_DIM:
        raise EmbeddingDimensionMismatch(
            f"Model {EMBEDDING_MODEL_NAME} produces vectors of size {dimension}, but EMBEDDING_DIM is {EMBEDDING_DIM}. "
            "Update the constant and migrate the Vector columns."
        )
    return model


def split_into_chunks(text: str) -> list[str]:
    """
    Groups consecutive non-empty lines into chunks of at most EMBEDDING_CHUNK_MAX_WORDS words.
    Lines are never split, so a line over the limit becomes a chunk of its own.
    """
    chunks: list[str] = []
    current_lines: list[str] = []
    current_words = 0
    for line in text.splitlines():
        line_words = len(line.split())
        if line_words == 0:
            continue
        if current_lines and current_words + line_words > EMBEDDING_CHUNK_MAX_WORDS:
            chunks.append("\n".join(current_lines))
            current_lines = []
            current_words = 0
        current_lines.append(line)
        current_words += line_words
    if current_lines:
        chunks.append("\n".join(current_lines))
    return chunks


def embed_text(text: str) -> list[float]:
    """
    Returns one vector of length 1 for a whole document.

    The model reads only max_seq_length tokens and cuts the rest, so a CV or an offer encoded in one piece
    would be described by its beginning alone. The text is therefore encoded in chunks, and the document
    vector is the plain average of the chunk vectors, without weights. The average of unit vectors is
    shorter than 1, so it is normalized again.
    """
    chunk_vectors = load_embedding_model().encode(
        split_into_chunks(text),
        normalize_embeddings=True,
        convert_to_tensor=True
    )
    return torch.nn.functional.normalize(chunk_vectors.mean(dim=0), dim=0).tolist()
