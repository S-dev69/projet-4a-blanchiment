import os

os.environ["GRAPH_BACKEND"] = "memory"

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.deps import get_context, reset_context
from app.main import app
from app.services.ingestion import ingest
from app.services.synthetic import generate_synthetic


@pytest.fixture
def ctx():
    get_settings.cache_clear()
    reset_context()
    c = get_context()
    ingest(c.repo, generate_synthetic())
    yield c
    reset_context()


@pytest.fixture
def client(ctx):
    with TestClient(app) as c:
        yield c
