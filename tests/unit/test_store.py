import pytest

from my_agent.core.session import Session
from my_agent.core.types import Message, TextBlock
from my_agent.persistence.store import InMemorySessionStore, StatusUpdate


@pytest.mark.asyncio
async def test_checkpoints_are_independent_snapshots():
    store = InMemorySessionStore()
    session = Session("session", ext={"todo": {"items": ["first"]}})
    session.messages.append(Message("user", [TextBlock("one")]))

    await store.checkpoint(session)
    session.messages.append(Message("user", [TextBlock("two")]))
    session.ext["todo"]["items"].append("second")
    session.turn = 1

    snapshot = store.checkpoints[0]
    assert snapshot is not session
    assert snapshot.turn == 0
    assert [block.text for block in snapshot.messages[0].blocks] == ["one"]
    assert snapshot.messages is not session.messages
    assert snapshot.ext == {"todo": {"items": ["first"]}}

    snapshot.messages.clear()
    assert len(session.messages) == 2


@pytest.mark.asyncio
async def test_status_updates_record_the_closed_turn():
    store = InMemorySessionStore()
    session = Session("session")
    session.turn = 3
    session.status = "deferred"

    await store.save_status(session)

    assert store.status_updates == [StatusUpdate("session", 3, "deferred")]
