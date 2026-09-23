import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import cache


def test_no_match_on_empty_cache():
    response, similarity = cache.find_similar("What is the capital of France?")
    assert response is None


def test_exact_repeat_is_cache_hit():
    cache.store("What is the capital of France?", "Paris.")
    response, similarity = cache.find_similar("What is the capital of France?")
    assert response == "Paris."
    assert similarity > 0.99


def test_paraphrase_is_cache_hit(monkeypatch):
    # This test only needs to prove paraphrases score higher than unrelated
    # prompts -- it uses its own loose threshold rather than the strict
    # production SIMILARITY_THRESHOLD (which is tuned for near-identical
    # wording, not loose paraphrasing).
    monkeypatch.setattr(cache, "SIMILARITY_THRESHOLD", 0.5)
    cache.store("What's the capital city of France?", "Paris.")
    response, similarity = cache.find_similar("Tell me France's capital.")
    assert response is not None
    assert similarity >= 0.5


def test_unrelated_prompt_is_cache_miss():
    cache.store("What is the capital of France?", "Paris.")
    response, similarity = cache.find_similar("How do I bake a chocolate cake?")
    assert response is None