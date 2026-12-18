import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.dont_write_bytecode = True

import pytest  # noqa: E402

import verify_request  # noqa: E402
from helpers import World  # noqa: E402

verify_request.RETRY_PAUSES = (0, 0)          # the tests do not wait between repeated chain questions


@pytest.fixture
def w():
    return World()
