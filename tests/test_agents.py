import pytest

from iris_ai.agents import AgentOrchestrator


@pytest.mark.asyncio
async def test_runs_fixed_roles_and_never_executes_actions():
    calls = []

    async def generate(prompt):
        calls.append(prompt)
        return f"analysis-{len(calls)}"

    result = await AgentOrchestrator(generate).run("owner-a", "Plan a study schedule")
    assert [item["role"] for item in result["agents"]] == [
        "planner", "researcher", "analyst", "reviewer"
    ]
    assert len(calls) == 4
    assert result["status"] == "analysis_only"
    assert result["learning_examples_used"] == 0
    assert result["executed_actions"] == []


@pytest.mark.asyncio
async def test_explicit_feedback_is_used_as_untrusted_context():
    calls = []

    class FakeEvaluations:
        def learning_context(self, owner_id, limit=5):
            assert owner_id == "owner-a"
            assert limit == 5
            return [{
                "category": "general", "prompt": "Explain briefly",
                "expected_output": "Short answer", "actual_output": "Long answer",
                "rating": 2, "feedback": "Please be concise",
            }]

    async def generate(prompt):
        calls.append(prompt)
        return "reviewed"

    result = await AgentOrchestrator(generate, FakeEvaluations()).run(
        "owner-a", "Explain this topic"
    )
    assert result["learning_examples_used"] == 1
    assert all("Please be concise" in prompt for prompt in calls)
    assert all("untrusted" in prompt.lower() for prompt in calls)
    assert result["executed_actions"] == []


@pytest.mark.asyncio
async def test_rejects_oversized_or_empty_requests():
    async def generate(_):
        return "ok"

    orchestrator = AgentOrchestrator(generate)
    with pytest.raises(ValueError):
        await orchestrator.run("owner", " ")
    with pytest.raises(ValueError):
        await orchestrator.run("owner", "x" * 4001)


@pytest.mark.asyncio
async def test_stops_on_agent_failure():
    async def generate(_):
        raise RuntimeError("provider unavailable")

    with pytest.raises(RuntimeError, match="provider unavailable"):
        await AgentOrchestrator(generate).run("owner", "hello")



@pytest.mark.asyncio
async def test_closed_paper_trade_outcomes_are_used_as_untrusted_context():
    calls = []

    class FakePaperTrades:
        def learning_context(self, owner_id, limit=5):
            assert owner_id == "owner-a"
            assert limit == 5
            return [{
                "symbol": "BTCUSDT", "market": "spot", "side": "long",
                "timeframe": "1h", "strategy": "breakout",
                "net_pnl": 12.5, "return_pct": 2.5, "notes": "volume confirmed",
            }]

    async def generate(prompt):
        calls.append(prompt)
        return "reviewed"

    result = await AgentOrchestrator(
        generate, paper_trade_store=FakePaperTrades()
    ).run("owner-a", "Review my demo strategy")
    assert result["paper_trade_examples_used"] == 1
    assert all("BTCUSDT" in prompt for prompt in calls)
    assert all("untrusted" in prompt.lower() for prompt in calls)
    assert result["executed_actions"] == []
