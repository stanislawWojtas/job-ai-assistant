import math

import pytest

from app.core.constants import EMBEDDING_CHUNK_MAX_WORDS, EMBEDDING_DIM
from app.services import text_embedder
from app.services.text_embedder import (
    EmbeddingDimensionMismatch,
    embed_text,
    load_embedding_model,
    split_into_chunks,
)

SHORT_TEXT = "Python developer building REST APIs with FastAPI and PostgreSQL"
# Together far over the 128 tokens the model reads at once
LONG_TEXT_LINES = [f"Project {number}: built a backend service in Python for client {number}" for number in range(40)]


def similarity(first: list[float], second: list[float]) -> float:
    # The vectors have length 1, so their dot product is the cosine similarity
    return sum(a * b for a, b in zip(first, second))


def words(count: int) -> str:
    return " ".join(["word"] * count)


class TestEmbedText:
    def test_vector_has_model_size_and_unit_length(self):
        vector = embed_text(SHORT_TEXT)
        assert len(vector) == EMBEDDING_DIM
        assert math.hypot(*vector) == pytest.approx(1.0)

    def test_multiple_chunks_also_give_unit_length(self):
        vector = embed_text("\n".join(LONG_TEXT_LINES))
        assert len(vector) == EMBEDDING_DIM
        assert math.hypot(*vector) == pytest.approx(1.0)

    def test_same_text_gives_same_vector(self):
        assert embed_text(SHORT_TEXT) == embed_text(SHORT_TEXT)

    @pytest.mark.parametrize("text, same_meaning, other_meaning", [
        (
            "Experience building REST APIs in Python",
            "Developing web services with the Python language",
            "A recipe for cheesecake with strawberries",
        ),
        (
            "Doświadczenie w budowie REST API w Pythonie",
            "Experience building REST APIs in Python",
            "Przepis na sernik",
        ),
    ])
    def test_same_meaning_is_closer_than_other_topic(self, text, same_meaning, other_meaning):
        vector = embed_text(text)
        assert similarity(vector, embed_text(same_meaning)) > similarity(vector, embed_text(other_meaning))

    def test_change_at_the_end_of_long_text_changes_the_vector(self):
        first = "\n".join([*LONG_TEXT_LINES, "Finally: streaming data pipelines in Apache Kafka"])
        second = "\n".join([*LONG_TEXT_LINES, "Finally: baking cheesecakes in the home kitchen"])

        # Control: in one piece the model cuts both texts before their ends, so it sees no difference
        whole_first, whole_second = load_embedding_model().encode([first, second])
        assert whole_first.tolist() == pytest.approx(whole_second.tolist())

        assert embed_text(first) != pytest.approx(embed_text(second))


class TestLoadEmbeddingModel:
    def test_size_other_than_embedding_dim_is_rejected(self, monkeypatch):
        monkeypatch.setattr(text_embedder, "EMBEDDING_DIM", EMBEDDING_DIM + 1)
        # __wrapped__ skips the lru_cache, so the shared model stays in place
        with pytest.raises(EmbeddingDimensionMismatch, match="EMBEDDING_DIM"):
            load_embedding_model.__wrapped__()


class TestSplitIntoChunks:
    def test_lines_up_to_the_limit_share_a_chunk(self):
        half = words(EMBEDDING_CHUNK_MAX_WORDS // 2)
        assert split_into_chunks(f"{half}\n{half}") == [f"{half}\n{half}"]

    def test_line_over_the_remaining_limit_starts_a_new_chunk(self):
        half = words(EMBEDDING_CHUNK_MAX_WORDS // 2)
        longer = words(EMBEDDING_CHUNK_MAX_WORDS // 2 + 1)
        assert split_into_chunks(f"{half}\n{longer}") == [half, longer]

    def test_chunks_stay_within_the_limit_and_keep_all_lines(self):
        chunks = split_into_chunks("\n".join(LONG_TEXT_LINES))
        assert len(chunks) > 1
        assert all(len(chunk.split()) <= EMBEDDING_CHUNK_MAX_WORDS for chunk in chunks)
        assert "\n".join(chunks).splitlines() == LONG_TEXT_LINES

    def test_line_over_the_limit_is_a_chunk_of_its_own(self):
        long_line = words(EMBEDDING_CHUNK_MAX_WORDS + 1)
        assert split_into_chunks(f"Before\n{long_line}\nAfter") == ["Before", long_line, "After"]

    def test_blank_lines_are_skipped(self):
        assert split_into_chunks("First\n\n   \nSecond\n") == ["First\nSecond"]
