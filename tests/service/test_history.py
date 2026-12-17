import pytest
from tests.llm.fake_provider import FakeProvider
from tests.llm_helper import get_message_with_n_tokens

from docextract.service.context import prepare_context, prepare_messages
from docextract.service.history import _HISTORY, History, delete_history

max_context_tokens = 1000
recent_messages_target_ratio = 1
summary_target_ratio = 1


@pytest.fixture
def system_message():
    return get_message_with_n_tokens(n_tokens=97, role="system")


@pytest.fixture
def user_message():
    return get_message_with_n_tokens(n_tokens=100, role="user")


@pytest.fixture
def assistant_message():
    return get_message_with_n_tokens(n_tokens=100, role="assistant")


async def test_history_stable_while_under_limit(system_message):
    history = History("c1", system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
    for i in range(3):
        user = get_message_with_n_tokens(n_tokens=20, role="user", tag=f"u{i}")
        before = prepare_messages(
            history.get_system_message(), history.get_resume(), user, history.get_recent_messages()
        )

        context = await prepare_context(history, user, FakeProvider(["Res", "umé"]))
        assert context.message_removed == 0

        history.apply_round(
            user,
            get_message_with_n_tokens(n_tokens=20, role="assistant", tag=f"b{i}"),
            context.message_removed,
            context.resume,
        )
        after = prepare_messages(
            history.get_system_message(), history.get_resume(), user, history.get_recent_messages()
        )
        assert after[: len(before)] == before


async def test_index_avances_if_recent_messages_too_large(system_message, user_message, assistant_message):
    history = History("c1", system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
    history.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=200, tag="u1"),
        get_message_with_n_tokens(role="assistant", n_tokens=200, tag="a1"),
        0,
        "",
    )
    history.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=200, tag="u2"),
        get_message_with_n_tokens(role="assistant", n_tokens=200, tag="a2"),
        0,
        "",
    )

    context = await prepare_context(history, user_message, FakeProvider(["Res", "umé"]))
    assert context.message_removed == 2
    history.apply_round(user_message, assistant_message, context.message_removed, "")

    next_user = get_message_with_n_tokens(n_tokens=200, role="user", tag="next")
    assert prepare_messages(
        history.get_system_message(), history.get_resume(), next_user, history.get_recent_messages()
    ) == [
        system_message,
        get_message_with_n_tokens(role="user", n_tokens=200, tag="u2"),
        get_message_with_n_tokens(role="assistant", n_tokens=200, tag="a2"),
        user_message,
        assistant_message,
        next_user,
    ]


def test_delete_an_history(system_message):
    history = History("c1", system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
    history.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u1"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a1"),
        0,
        "",
    )
    history2 = History("c2", system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
    history2.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u1"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a1"),
        0,
        "",
    )
    _HISTORY["c1"] = history
    _HISTORY["c2"] = history2
    delete_history("c1")
    assert "c1" not in _HISTORY
    assert _HISTORY["c2"] == history2


def test_delete_history_not_existing_doesnt_trigger_error():
    delete_history("c1")
    delete_history("c1")
