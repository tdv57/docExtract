from datetime import UTC, datetime, timedelta

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum
from docextract.llm.types import TextMessage
from docextract.models.debug_log import LlmExchangeLog
from docextract.models.llm_exchange import LlmExchange, LlmExchangeRequest, LlmExchangeResponse
from docextract.observability.conversation_journal import ConversationJournalStore

START = datetime(2026, 12, 14, 10, 30, tzinfo=UTC)
TTL = timedelta(minutes=60)


class FakeClock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, minutes: int) -> None:
        self.now += timedelta(minutes=minutes)


def make_log(exchange_id: str) -> LlmExchangeLog:
    return LlmExchangeLog(
        created_at=START,
        value=LlmExchange(
            id=exchange_id,
            agent=LlmAgentEnum.ASSISTANT,
            system_prompt_name="assistant_emploi/v2",
            end_reason=LlmExchangeEndReasonEnum.COMPLETED,
            request=LlmExchangeRequest(
                model="mymodel",
                temperature=0,
                messages=[TextMessage(role="user", content="Bonjour")],
                tools=[],
                tool_choice="auto",
            ),
            response=LlmExchangeResponse(text="Salut", tool_calls=[]),
        ),
    )


def get_exchange_ids(store: ConversationJournalStore, conversation_id: str) -> list[str]:
    return [log.value.id for log in store.get_logs(conversation_id)]


def test_logs_are_returned_in_order_of_arrival():
    store = ConversationJournalStore(TTL)
    store.get_or_create("c1").add(make_log("e1"))
    store.get_or_create("c1").add(make_log("e2"))
    assert get_exchange_ids(store, "c1") == ["e1", "e2"]


def test_conversations_do_not_share_their_logs():
    store = ConversationJournalStore(TTL)
    store.get_or_create("c1").add(make_log("e1"))
    store.get_or_create("c2").add(make_log("e2"))
    assert get_exchange_ids(store, "c1") == ["e1"]
    assert get_exchange_ids(store, "c2") == ["e2"]


def test_unknown_conversation_has_no_log():
    assert ConversationJournalStore(TTL).get_logs("unknown") == []


def test_delete_only_removes_the_given_conversation():
    store = ConversationJournalStore(TTL)
    store.get_or_create("c1").add(make_log("e1"))
    store.get_or_create("c2").add(make_log("e2"))
    store.delete("c1")
    store.delete("unknown")
    assert store.get_logs("c1") == []
    assert get_exchange_ids(store, "c2") == ["e2"]


def test_write_after_delete_does_not_restore_the_conversation():
    store = ConversationJournalStore(TTL)
    journal = store.get_or_create("c1")
    store.delete("c1")
    journal.add(make_log("late"))
    assert store.get_logs("c1") == []


def test_journal_expires_when_ttl_is_reached():
    clock = FakeClock()
    store = ConversationJournalStore(TTL, clock)
    store.get_or_create("c1").add(make_log("e1"))
    clock.advance(minutes=59)
    assert get_exchange_ids(store, "c1") == ["e1"]
    clock.advance(minutes=1)
    assert store.get_logs("c1") == []


def test_adding_a_log_renews_the_ttl():
    clock = FakeClock()
    store = ConversationJournalStore(TTL, clock)
    journal = store.get_or_create("c1")
    clock.advance(minutes=59)
    journal.add(make_log("e1"))
    clock.advance(minutes=59)
    assert get_exchange_ids(store, "c1") == ["e1"]


def test_only_inactive_conversation_expires():
    clock = FakeClock()
    store = ConversationJournalStore(TTL, clock)
    store.get_or_create("c1").add(make_log("e1"))
    clock.advance(minutes=30)
    store.get_or_create("c2").add(make_log("e2"))
    clock.advance(minutes=30)
    assert store.get_logs("c1") == []
    assert get_exchange_ids(store, "c2") == ["e2"]
