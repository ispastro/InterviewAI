"""Tests that the interviewer never fabricates scores or hiring recommendations
when the LLM is unavailable."""

from app.modules.websocket import interview_conductor as conductor_module
from app.modules.websocket.conversation_memory import ConversationMemory
from app.modules.websocket.interview_conductor import InterviewConductor


async def _failing_completion(*args, **kwargs):
    raise RuntimeError("LLM unavailable")


async def test_failed_evaluation_returns_no_score(monkeypatch):
    monkeypatch.setattr(conductor_module.llm_gateway, "completion_json", _failing_completion)

    result = await InterviewConductor(use_compression=False).evaluate_response(
        {"question": "Tell me about a project."}, "I built an API.", {}
    )

    assert result["evaluation_status"] == "unavailable"
    assert result["overall_score"] is None
    assert result["strengths"] == []


async def test_failed_summary_makes_no_hiring_recommendation(monkeypatch):
    monkeypatch.setattr(conductor_module.llm_gateway, "completion_json", _failing_completion)

    history = [{"question": "Q", "response": "A", "evaluation": {"overall_score": None}}]
    summary = await InterviewConductor(use_compression=False).generate_interview_summary({}, history)

    assert summary["overall_score"] is None
    assert summary["recommendation"] == "needs_human_review"
    assert summary["key_strengths"] == []


def test_memory_ignores_unscored_answers():
    memory = ConversationMemory(cv_analysis={}, jd_analysis={})
    memory.add_turn({
        "turn_number": 1,
        "question": "Q",
        "response": "A short answer without specifics",
        "evaluation": {"evaluation_status": "unavailable", "overall_score": None},
    })

    assert memory.performance.recent_scores == []
    # Probing logic must not crash on a missing score.
    memory.should_probe_deeper(memory.full_history[-1])
