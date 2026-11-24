import pytest
from tests.fake_llm import FakeProvider
from tests.llm_helper import get_message_with_n_tokens, make_assistant_tool_calls

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import TextMessage, ToolDefinition
from docextract.models.agent import JobPostingReply
from docextract.models.job_posting import JobPosting
from docextract.service.context import PREFIX_RESUME_MESSAGE, _token_estimate, prepare_context, prepare_messages
from docextract.service.history import History
from docextract.service.resume import NO_RESUME
from docextract.tools.extract_job_posting import extract_job_posting
from docextract.tools.types import Tool


@pytest.fixture
def system_message():
    return get_message_with_n_tokens(n_tokens=97, role="system")


@pytest.fixture
def user_message():
    return get_message_with_n_tokens(n_tokens=200, role="user")


@pytest.fixture
def user_message_2():
    return get_message_with_n_tokens(n_tokens=100, role="user")


@pytest.fixture
def assistant_message():
    return get_message_with_n_tokens(n_tokens=200, role="assistant")


max_context_tokens = 1000
summary_target_ratio = 1
recent_messages_target_ratio = 1
conversation_id = "c1"


async def test_nothing_to_remove_return_message(system_message, user_message, user_message_2, assistant_message):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    ).apply_round(user_message, assistant_message, 0, "")
    messages = prepare_messages(
        history.get_system_message(), history.get_resume(), user_message_2, history.get_recent_messages()
    )
    context = await prepare_context(history, user_message_2, FakeProvider(["Res", "umé"]))
    assert context.messages == messages
    assert context.message_removed == 0


async def test_remove_one_round_from_recent_messages(system_message, user_message, user_message_2, assistant_message):
    history = (
        History(
            conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
    )
    context = await prepare_context(history, user_message_2, FakeProvider([""]))
    assert context.messages == [system_message, user_message, assistant_message, user_message_2]
    assert context.message_removed == 2


async def test_remove_to_be_under_threshold(system_message, user_message, user_message_2, assistant_message):
    history = (
        History(conversation_id, system_message, [], 1700, 0.6, summary_target_ratio)
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
    )
    context = await prepare_context(history, user_message_2, FakeProvider([""]))
    assert context.messages == [system_message, user_message, assistant_message, user_message_2]
    assert context.message_removed == 4
    assert _token_estimate(context.messages) <= 1700 * 0.6


async def test_remove_three_round_from_recent_messages(system_message, user_message, user_message_2, assistant_message):
    history = (
        History(
            conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
    )

    context = await prepare_context(history, user_message_2, FakeProvider([""]))
    assert context.message_removed == 6
    assert context.messages == [system_message, user_message, assistant_message, user_message_2]


async def test_prepare_context_with_system_prompt_too_large(user_message_2):
    history = History(
        conversation_id,
        get_message_with_n_tokens(100_000, "system"),
        [],
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, user_message_2, FakeProvider([""]))

    assert exc.value.message == (
        "Le system prompt, les définitions d'outils et "
        "le nouveau user prompt dépassent la fenêtre de contexte autorisée"
    )
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_with_registry_too_large(user_message_2):
    tool = Tool(
        tool_definition=ToolDefinition(name="a" * 1_000, description="a" * 1_000, parameters=JobPosting),
        func=extract_job_posting,
        tool_reply=JobPostingReply,
    )
    history = History(
        conversation_id,
        get_message_with_n_tokens(7, "system"),
        [tool],
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, user_message_2, FakeProvider([""]))

    assert exc.value.message == (
        "Le system prompt, les définitions d'outils et le nouveau user prompt "
        "dépassent la fenêtre de contexte autorisée"
    )
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_first_message_not_system(system_message, user_message, user_message_2):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._system_message = user_message
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, user_message_2, FakeProvider([""]))
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


async def test_prepare_context_last_message_not_user(system_message, assistant_message):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    with pytest.raises(DocExtractError) as exc:
        await prepare_context(history, assistant_message, FakeProvider([""]))
    assert (exc.value.error_code) == ErrorCode.CONTEXT_ERROR


def test_prepare_messages_give_good_order(system_message, user_message, user_message_2, assistant_message):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history.apply_round(user_message, assistant_message, 0, "resume")
    assert prepare_messages(
        history.get_system_message(), history.get_resume(), user_message_2, history.get_recent_messages()
    ) == [
        history.get_system_message(),
        TextMessage(role="user", content=(PREFIX_RESUME_MESSAGE + "resume")),
        *history.get_recent_messages(),
        user_message_2,
    ]

    assert prepare_messages(history.get_system_message(), "", user_message_2, history.get_recent_messages()) == [
        history.get_system_message(),
        *history.get_recent_messages(),
        user_message_2,
    ]


async def test_tokenizer_doesnt_raise_error_on_special(user_message_2):
    history = History(
        conversation_id,
        get_message_with_n_tokens(role="system", n_tokens=30, tag="salut <|endoftext|>"),
        [],
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    await prepare_context(history, user_message_2, FakeProvider(["Res", "umé"]))


async def test_resume_resume_if_too_large(system_message, user_message_2):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._resume = " a" * int(max_context_tokens * History.RESUME_RATIO + 1)
    context = await prepare_context(history, user_message_2, FakeProvider(["Rés", "umé"]))
    assert context.resume == "Résumé"
    assert context.message_removed == 0
    assert context.messages == prepare_messages(system_message, "Résumé", user_message_2, [])


async def test_remove_resume_if_resume_fail(system_message, user_message_2):
    history = History(
        conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    history._resume = " a" * int(max_context_tokens * History.RESUME_RATIO + 1)
    error = DocExtractError(ErrorCode.LLM_ERROR, message="Boom")
    context = await prepare_context(history, user_message_2, FakeProvider(["Rés", "umé"], error=error))
    assert context.resume == ""
    assert context.messages == [system_message, user_message_2]


async def test_remove_recent_message_if_resume_fail(system_message, user_message, user_message_2, assistant_message):
    error = DocExtractError(ErrorCode.LLM_ERROR, message="Boom")
    history = (
        History(
            conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
    )
    context = await prepare_context(history, user_message_2, FakeProvider(["Rés", "umé"], error=error))
    assert context.messages == [system_message, user_message, assistant_message, user_message_2]
    assert context.message_removed == 2
    assert context.resume == ""


async def test_resume_failed_doesnt_update_resume(system_message, user_message, user_message_2, assistant_message):
    history = (
        History(
            conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "")
        .apply_round(user_message, assistant_message, 0, "Résumé")
    )
    context = await prepare_context(history, user_message_2, FakeProvider([NO_RESUME]))
    assert context.resume == "Résumé"
    assert context.message_removed == 6
    assert context.messages == prepare_messages(
        system_message, "Résumé", user_message_2, [user_message, assistant_message]
    )


async def test_prepare_context_cut_assistant_message_and_tools(
    system_message, user_message, assistant_message, user_message_2
):
    assistant_tool_call_message = make_assistant_tool_calls([" a"])
    tool = get_message_with_n_tokens(200, "tool")
    tools = [tool for _ in range(6)]
    history = (
        History(
            conversation_id, system_message, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        .apply_turn(user_message, [assistant_tool_call_message, *tools], 0, "")
        .apply_round(user_message, assistant_message, 0, "")
    )
    context = await prepare_context(history, user_message_2, FakeProvider(["Rés", "umé"]))
    assert context.resume == "Résumé"
    assert context.message_removed == 8
    assert context.messages == prepare_messages(
        system_message, "Résumé", user_message_2, [user_message, assistant_message]
    )
