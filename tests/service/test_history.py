from tests.fake_llm import get_message_with_n_tokens

from docextract.service.context import truncate_history
from docextract.service.history import History

max_context_tokens = 100
threshold_max_context_tokens = 1
SYSTEM_MESSAGE = get_message_with_n_tokens(n_tokens=27, role="system")
USER_MESSAGE = get_message_with_n_tokens(n_tokens=30, role="user")
ASSISTANT_MESSAGE = get_message_with_n_tokens(n_tokens=20, role="assistant")


def test_history_stable_while_under_limit():
    history = History("c1", SYSTEM_MESSAGE, 1000, 0.6)
    for i in range(3):
        user = get_message_with_n_tokens(n_tokens=20, role="user", tag=f"u{i}")
        before = history.get_messages(user)

        (_, n_removed) = truncate_history(history, user)
        assert n_removed == 0

        history.apply_round(user, get_message_with_n_tokens(n_tokens=20, role="assistant", tag=f"b{i}"), n_removed)
        after = history.get_messages(get_message_with_n_tokens(n_tokens=20, role="user", tag="next"))
        assert after[: len(before)] == before


def test_index_adances_after_truncation():
    history = History("c1", SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
    history.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u1"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a1"),
        0,
    )
    history.apply_round(
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u2"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a2"),
        0,
    )

    (_, n_removed) = truncate_history(history, USER_MESSAGE)
    assert n_removed == 2
    history.apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, n_removed)

    next_user = get_message_with_n_tokens(n_tokens=20, role="user", tag="next")
    assert history.get_messages(next_user) == [
        SYSTEM_MESSAGE,
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u2"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a2"),
        USER_MESSAGE,
        ASSISTANT_MESSAGE,
        next_user,
    ]
