from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from docextract.models.debug_log import LlmExchangeLog

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class ConversationJournal:
    def __init__(self, ttl: timedelta, clock: Clock) -> None:
        self._ttl = ttl
        self._clock = clock
        self._logs: list[LlmExchangeLog] = []
        self._expires_at = clock() + ttl

    def add(self, log: LlmExchangeLog) -> None:
        self._logs.append(log)
        self.renew()

    def get_logs(self) -> list[LlmExchangeLog]:
        return list(self._logs)

    def renew(self) -> None:
        self._expires_at = self._clock() + self._ttl

    def is_expired(self) -> bool:
        return self._clock() >= self._expires_at


class ConversationJournalStore:
    def __init__(self, ttl: timedelta, clock: Clock = utc_now) -> None:
        self._ttl = ttl
        self._clock = clock
        self._journals: dict[str, ConversationJournal] = {}

    def get_or_create(self, conversation_id: str) -> ConversationJournal:
        self._remove_expired()
        if conversation_id not in self._journals:
            self._journals[conversation_id] = ConversationJournal(self._ttl, self._clock)
        journal = self._journals[conversation_id]
        journal.renew()
        return journal

    def get_logs(self, conversation_id: str) -> list[LlmExchangeLog]:
        self._remove_expired()
        journal = self._journals.get(conversation_id)
        return [] if journal is None else journal.get_logs()

    def delete(self, conversation_id: str) -> None:
        self._journals.pop(conversation_id, None)

    def _remove_expired(self) -> None:
        self._journals = {
            conversation_id: journal for conversation_id, journal in self._journals.items() if not journal.is_expired()
        }
