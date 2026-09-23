import shutil
import os
import pytest

STORE_PATH = os.path.join(os.path.dirname(__file__), "..", "chroma_store")


@pytest.fixture(autouse=True)
def clean_store():
    if os.path.exists(STORE_PATH):
        shutil.rmtree(STORE_PATH)
    yield
    if os.path.exists(STORE_PATH):
        shutil.rmtree(STORE_PATH)
