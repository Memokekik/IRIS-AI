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
