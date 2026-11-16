from functools import lru_cache

import tiktoken

from docextract.core.config.settings import get_settings


@lru_cache
def get_tokenizer() -> tiktoken.Encoding:
    return tiktoken.get_encoding(get_settings().llm.encoding_name)
