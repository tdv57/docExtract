from datetime import timedelta
from functools import lru_cache

from docextract.core.config import get_settings
from docextract.observability.conversation_journal import ConversationJournalStore


@lru_cache
def get_conversation_journal_store() -> ConversationJournalStore:
    return ConversationJournalStore(timedelta(minutes=get_settings().debug.journal_ttl_minutes))
