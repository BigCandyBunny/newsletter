import pytest
from pydantic import ValidationError

from schema import ResearchBundle, slugify


def test_slugify_basic():
    assert slugify("AI coding agents in 2026") == "ai-coding-agents-in-2026"


def test_sample_bundle_validates(sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    assert isinstance(bundle, ResearchBundle)


def test_bundle_rejects_missing_headline(sample_research_dict: dict):
    sample_research_dict.pop("headline")
    with pytest.raises(ValidationError) as exc_info:
        ResearchBundle.model_validate(sample_research_dict)
    assert any(err["loc"] == ("headline",) for err in exc_info.value.errors())
