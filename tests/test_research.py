from unittest.mock import MagicMock

from research import research
from schema import ResearchBundle


def _fake_response(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    response = MagicMock()
    response.content = [block]
    return response


def test_research_calls_web_search(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("AI coding agents in 2026", client=fake_client)

    fake_client.messages.create.assert_called_once()
    kwargs = fake_client.messages.create.call_args.kwargs
    tools = kwargs.get("tools") or []
    assert any(
        isinstance(t, dict) and str(t.get("type", "")).startswith("web_search")
        for t in tools
    ), f"expected a web_search tool in the API call, got tools={tools!r}"


def test_research_returns_validated_bundle(sample_research_json: str, sample_research_dict: dict):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    bundle = research("AI coding agents in 2026", client=fake_client)

    assert isinstance(bundle, ResearchBundle)
    assert bundle.headline == sample_research_dict["headline"]
    assert bundle.slug == sample_research_dict["slug"]
    assert len(bundle.sources) == len(sample_research_dict["sources"])


def _web_search_tool(call_kwargs: dict) -> dict:
    tools = call_kwargs.get("tools") or []
    for t in tools:
        if isinstance(t, dict) and str(t.get("type", "")).startswith("web_search"):
            return t
    raise AssertionError(f"no web_search tool in call: tools={tools!r}")


def test_research_shallow_depth_limits_search_uses(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", depth="shallow", client=fake_client)

    tool = _web_search_tool(fake_client.messages.create.call_args.kwargs)
    assert tool.get("max_uses") == 3, f"shallow should cap at 3, got {tool.get('max_uses')!r}"


def test_research_deep_depth_allows_more_search_uses(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", depth="deep", client=fake_client)

    tool = _web_search_tool(fake_client.messages.create.call_args.kwargs)
    assert tool.get("max_uses") == 15, f"deep should allow 15, got {tool.get('max_uses')!r}"


def test_research_caches_system_prompt(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", client=fake_client)

    system = fake_client.messages.create.call_args.kwargs.get("system")
    assert isinstance(system, list), f"system should be a list of blocks, got {type(system).__name__}"
    has_cache = any(
        isinstance(b, dict) and b.get("cache_control") == {"type": "ephemeral"}
        for b in system
    )
    assert has_cache, f"no ephemeral cache_control found in system blocks: {system!r}"


def test_research_default_model_is_sonnet(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", client=fake_client)

    model = fake_client.messages.create.call_args.kwargs.get("model")
    assert model == "claude-sonnet-4-6", (
        f"default should be claude-sonnet-4-6 (cheaper sweet spot), got {model!r}"
    )


def test_research_accepts_model_override(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", model="claude-opus-4-7", client=fake_client)

    model = fake_client.messages.create.call_args.kwargs.get("model")
    assert model == "claude-opus-4-7", f"explicit model not passed through, got {model!r}"


def test_research_passes_effort_when_set(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", effort="high", client=fake_client)

    kwargs = fake_client.messages.create.call_args.kwargs
    output_config = kwargs.get("output_config")
    assert isinstance(output_config, dict), (
        f"output_config should be a dict when effort is set, got {output_config!r}"
    )
    assert output_config.get("effort") == "high", (
        f"effort should be 'high', got {output_config.get('effort')!r}"
    )


def test_research_omits_output_config_when_effort_none(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", client=fake_client)  # no effort

    kwargs = fake_client.messages.create.call_args.kwargs
    assert "output_config" not in kwargs, (
        f"output_config should be absent when effort is not set, got {kwargs.get('output_config')!r}"
    )


def test_research_uses_adaptive_thinking(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", client=fake_client)

    thinking = fake_client.messages.create.call_args.kwargs.get("thinking")
    assert isinstance(thinking, dict), f"thinking should be a dict, got {thinking!r}"
    assert thinking.get("type") == "adaptive", (
        f"Opus 4.7 uses adaptive thinking; got {thinking!r}"
    )


def test_research_retries_on_validation_error(sample_research_json: str):
    # First response is valid JSON but missing required fields (validation fails).
    # Second response is the full sample bundle.
    bad_json = '{"topic": "incomplete bundle"}'  # missing headline, sections, etc.
    fake_client = MagicMock()
    fake_client.messages.create.side_effect = [
        _fake_response(bad_json),
        _fake_response(sample_research_json),
    ]

    bundle = research("topic", client=fake_client)

    from schema import ResearchBundle  # local import to avoid top-level test churn
    assert isinstance(bundle, ResearchBundle)
    assert fake_client.messages.create.call_count == 2, "should have retried once"

    # Second call's messages should include the bad assistant content + a correction message
    second_call_messages = fake_client.messages.create.call_args_list[1].kwargs["messages"]
    assert len(second_call_messages) >= 3, (
        f"retry should send original user + bad assistant + correction user, "
        f"got {len(second_call_messages)} messages"
    )
    correction = second_call_messages[-1]
    assert correction["role"] == "user"
    correction_text = correction["content"] if isinstance(correction["content"], str) else ""
    assert "schema" in correction_text.lower() or "valid" in correction_text.lower(), (
        f"correction message should mention validation/schema; got: {correction_text[:200]}"
    )


def test_research_system_prompt_includes_schema(sample_research_json: str):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = _fake_response(sample_research_json)

    research("topic", client=fake_client)

    system_blocks = fake_client.messages.create.call_args.kwargs["system"]
    system_text = "\n".join(
        b["text"] for b in system_blocks if isinstance(b, dict) and b.get("type") == "text"
    )
    # Every required ResearchBundle field name should appear in the system prompt
    # (the JSON schema embeds them).
    for field in ("topic", "slug", "headline", "deck", "tldr_bullets", "sections", "sources"):
        assert field in system_text, f"system prompt missing schema field: {field!r}"
    # And the citation contract should be explicit.
    assert "source_index" in system_text, "system prompt should explain source_index citations"
