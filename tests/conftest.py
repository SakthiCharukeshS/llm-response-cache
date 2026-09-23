import shutil
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import cache  # noqa: E402

STORE_PATH = os.path.join(os.path.dirname(__file__), "..", "chroma_store")


@pytest.fixture(autouse=True)
def clean_store():
    cache.reset()
    if os.path.exists(STORE_PATH):
        shutil.rmtree(STORE_PATH)
    yield
    cache.reset()
    if os.path.exists(STORE_PATH):
        shutil.rmtree(STORE_PATH)