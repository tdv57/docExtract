from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from typing import cast

from openai import AsyncOpenAI, AsyncStream, OpenAIError
from openai.types.chat import ChatCompletion, ChatCompletionChunk, ChatCompletionMessageParam

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import LlmResponse, Message
from docextract.mapper.llm import map_chat_completion_to_llm_response


def _to_openai_sdk(messages: Sequence[Message]) -> list[ChatCompletionMessageParam]:
    return cast(list[ChatCompletionMessageParam], list(messages))


class OpenAIProvider:
    def __init__(self, llm_client: AsyncOpenAI, model: str):
        self._client = llm_client
        self._model = model

    async def stream(self, messages: Sequence[Message], temperature: float = 0) -> AsyncGenerator[str, None]:
        try:
            chunks: AsyncStream[ChatCompletionChunk] = await self._client.chat.completions.create(
                model=self._model, messages=_to_openai_sdk(messages), temperature=temperature, stream=True
            )
            async with aclosing(chunks) as stream:
                async for chunk in stream:
                    if chunk.choices and (delta := chunk.choices[0].delta.content):
                        yield delta
        except OpenAIError as e:
            raise DocExtractError(ErrorCode.LLM_ERROR, str(e)) from e

    async def complete(self, messages: Sequence[Message], temperature: float = 0) -> LlmResponse:
        try:
            chat_completion: ChatCompletion = await self._client.chat.completions.create(
                model=self._model,
                messages=_to_openai_sdk(messages),
                temperature=temperature,
            )
            return map_chat_completion_to_llm_response(chat_completion)
        except OpenAIError as e:
            raise DocExtractError(ErrorCode.LLM_ERROR, str(e)) from e

    async def aclose(self) -> None:
        await self._client.close()
