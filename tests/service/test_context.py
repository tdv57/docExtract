import pytest
from tests.fake_llm import get_message_with_n_tokens

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.service.context import _token_estimate, truncate_history
from docextract.service.history import History

SYSTEM_MESSAGE = get_message_with_n_tokens(role="system", n_tokens=30)
USER_MESSAGE = get_message_with_n_tokens(role="user", n_tokens=20)
ASSISTANT_MESSAGE = get_message_with_n_tokens(role="assistant", n_tokens=20)
USER_MESSAGE_2 = get_message_with_n_tokens(role="user", n_tokens=27)
max_context_tokens = 100
threshold_max_context_tokens = 1
conversation_id = "c1"


def test_nothing_to_truncate_return_message():
    history = History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens).apply_round(
        USER_MESSAGE, ASSISTANT_MESSAGE, 0
    )
    messages = history.get_messages(USER_MESSAGE_2)
    (messages_left, n_removed) = truncate_history(history, USER_MESSAGE_2)
    assert messages_left == messages
    assert n_removed == 0


def test_truncate_one_round():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
    )
    (messages_left, n_removed) = truncate_history(history, USER_MESSAGE_2)
    assert messages_left == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert n_removed == 2


def test_truncate_one_round_with_sytem_and_prompt_between_threshold_and_max():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, 90, threshold_max_context_tokens)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
    )
    (messages_left, n_removed) = truncate_history(history, USER_MESSAGE_2)
    assert messages_left == [SYSTEM_MESSAGE, USER_MESSAGE_2]
    assert n_removed == 4


def test_truncate_to_be_under_threshold():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, 170, 0.6)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
    )
    (messages_left, n_removed) = truncate_history(history, USER_MESSAGE_2)
    assert messages_left == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert n_removed == 4
    assert _token_estimate(messages_left) <= 170 * 0.6


def test_truncate_three_round():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0)
    )

    (messages_left, n_removed) = truncate_history(history, USER_MESSAGE_2)
    assert messages_left == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert n_removed == 6


def test_truncate_with_system_prompt_too_large():
    history = History(
        conversation_id, get_message_with_n_tokens(100_000, "system"), max_context_tokens, threshold_max_context_tokens
    )
    with pytest.raises(DocExtractError) as exc:
        truncate_history(history, USER_MESSAGE_2)

    assert exc.value.message == "Le system prompt et le nouveau user prompt dépassent la fenêtre de contexte autorisée"
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


def test_truncate_odd_messages():
    history = History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
    history._history.append(USER_MESSAGE)
    with pytest.raises(DocExtractError) as exc:
        truncate_history(history, USER_MESSAGE_2)

    assert exc.value.message == "Il devrait y avoir un nombre pair de messages"
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


def test_truncate_first_message_not_system():
    history = History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
    history._system_prompt = USER_MESSAGE
    with pytest.raises(DocExtractError) as exc:
        truncate_history(history, USER_MESSAGE_2)
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


def test_truncate_last_message_not_user():
    history = History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, threshold_max_context_tokens)
    with pytest.raises(DocExtractError) as exc:
        truncate_history(history, ASSISTANT_MESSAGE)
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR
