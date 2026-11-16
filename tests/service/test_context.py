import pytest
from tests.fake_llm import FakeProvider, get_message_with_n_tokens

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import Message
from docextract.service.context import PREFIX_RESUME_MESSAGE, _token_estimate, prepare_context, prepare_messages
from docextract.service.history import History
from docextract.service.resume import NO_RESUME

SYSTEM_MESSAGE = get_message_with_n_tokens(role="system", n_tokens=100)
USER_MESSAGE = get_message_with_n_tokens(role="user", n_tokens=200)
ASSISTANT_MESSAGE = get_message_with_n_tokens(role="assistant", n_tokens=200)
USER_MESSAGE_2 = get_message_with_n_tokens(role="user", n_tokens=97)
max_context_tokens = 1000
summary_target_ratio = 1
recent_messages_target_ratio = 1
conversation_id = "c1"


async def test_nothing_to_remove_return_message():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    ).apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
    messages = prepare_messages(
        history.get_system_message(), history.get_resume(), USER_MESSAGE_2, history.get_recent_messages()
    )
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider(["Res", "umé"]))
    assert context.messages == messages
    assert context.message_removed == 0


async def test_remove_one_round_from_recent_messages():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
    )
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))
    assert context.messages == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert context.message_removed == 2


async def test_remove_to_be_under_threshold():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, 1700, 0.6, summary_target_ratio)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
    )
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))
    assert context.messages == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert context.message_removed == 4
    assert _token_estimate(context.messages) <= 1700 * 0.6


async def test_remove_three_round_from_recent_messages():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
    )

    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))
    assert context.message_removed == 6
    assert context.messages == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]


async def test_prepare_context_with_system_prompt_too_large():
    history = History(
        conversation_id,
        get_message_with_n_tokens(100_000, "system"),
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))

    assert exc.value.message == "Le system prompt et le nouveau user prompt dépassent la fenêtre de contexte autorisée"
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_odd_messages_for_recent_messages():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._history.append(USER_MESSAGE)
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))

    assert exc.value.message == "Il devrait y avoir un nombre pair de messages"
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_first_message_not_system():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._system_message = USER_MESSAGE
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, USER_MESSAGE_2, FakeProvider([""]))
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_last_message_not_user():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, ASSISTANT_MESSAGE, FakeProvider([""]))
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


def test_prepare_messages_give_good_order():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history.apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "resume")
    assert prepare_messages(
        history.get_system_message(), history.get_resume(), USER_MESSAGE_2, history.get_recent_messages()
    ) == [
        history.get_system_message(),
        Message(role="user", content=(PREFIX_RESUME_MESSAGE + "resume")),
        *history.get_recent_messages(),
        USER_MESSAGE_2,
    ]

    assert prepare_messages(history.get_system_message(), "", USER_MESSAGE_2, history.get_recent_messages()) == [
        history.get_system_message(),
        *history.get_recent_messages(),
        USER_MESSAGE_2,
    ]


async def test_tokenizer_doesnt_raise_error_on_special():
    history = History(
        conversation_id,
        get_message_with_n_tokens(role="system", n_tokens=30, tag="salut <|endoftext|>"),
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    await prepare_context(history, USER_MESSAGE_2, FakeProvider(["Res", "umé"]))


async def test_resume_resume_if_too_large():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._resume = " a" * int(max_context_tokens * History.RESUME_RATIO + 1)
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider(["Rés", "umé"]))
    assert context.resume == "Résumé"
    assert context.message_removed == 0
    assert context.messages == prepare_messages(SYSTEM_MESSAGE, "Résumé", USER_MESSAGE_2, [])


async def test_remove_resume_if_resume_fail():
    history = History(
        conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._resume = " a" * int(max_context_tokens * History.RESUME_RATIO + 1)
    error = DocExtractError(ErrorCode.LLM_ERROR, message="Boom")
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider(["Rés", "umé"], error=error))
    assert context.resume == ""
    assert context.messages == [SYSTEM_MESSAGE, USER_MESSAGE_2]


async def test_remove_recent_message_if_resume_fail():
    error = DocExtractError(ErrorCode.LLM_ERROR, message="Boom")
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
    )
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider(["Rés", "umé"], error=error))
    assert context.messages == [SYSTEM_MESSAGE, USER_MESSAGE, ASSISTANT_MESSAGE, USER_MESSAGE_2]
    assert context.message_removed == 2
    assert context.resume == ""


async def test_resume_failed_doesnt_update_resume():
    history = (
        History(conversation_id, SYSTEM_MESSAGE, max_context_tokens, recent_messages_target_ratio, summary_target_ratio)
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "")
        .apply_round(USER_MESSAGE, ASSISTANT_MESSAGE, 0, "Résumé")
    )
    context = await prepare_context(history, USER_MESSAGE_2, FakeProvider([NO_RESUME]))
    assert context.resume == "Résumé"
    assert context.message_removed == 6
    assert context.messages == prepare_messages(
        SYSTEM_MESSAGE, "Résumé", USER_MESSAGE_2, [USER_MESSAGE, ASSISTANT_MESSAGE]
    )
