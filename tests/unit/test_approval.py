import pytest

from my_agent.core.approval import DefaultApprovalBroker
from my_agent.core.types import ToolCall


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("reason", "expected_reason"),
    [
        ("", "No approval handler is configured."),
        ("remote approval is unavailable", "remote approval is unavailable"),
    ],
)
async def test_default_broker_denies_with_actionable_reason(reason, expected_reason):
    broker = DefaultApprovalBroker()

    result = await broker.request_approval(
        session_id="session",
        tool_call=ToolCall("id", "bash", {"command": "rm sample.txt"}),
        reason=reason,
        source="permission",
        is_interactive=True,
    )

    assert result.choice == "deny"
    assert result.reason == expected_reason
