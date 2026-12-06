import os
import sys

import mongomock
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from emotionai.db import Database  # noqa: E402


@pytest.fixture
def db():
    return Database(mongomock.MongoClient(tz_aware=True)["test"])
