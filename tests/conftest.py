import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = PROJECT_ROOT / "samples"


@pytest.fixture
def sample_research_path() -> Path:
    return SAMPLES_DIR / "sample_research.json"


@pytest.fixture
def sample_research_json(sample_research_path: Path) -> str:
    return sample_research_path.read_text()


@pytest.fixture
def sample_research_dict(sample_research_json: str) -> dict:
    return json.loads(sample_research_json)
