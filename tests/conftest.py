import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import cache  # noqa: E402


@pytest.fixture(autouse=True)
def clean_store():
    # Tests use an in-memory vector store (no disk writes at all), and get a
    # brand-new empty one before and after every test.
    cache.PERSIST_DIR = None
    cache.reset()
    yield
    cache.reset()