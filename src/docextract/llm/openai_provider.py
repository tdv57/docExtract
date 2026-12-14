from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing

from openai import AsyncOpenAI, AsyncStream, OpenAIError, omit
from openai.types.chat import ChatCompletion, ChatCompletionChunk

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import (
    LlmResponse,
    LlmStreamResponse,
    Message,
    TextStreamChunk,
    ToolCallChunk,
    ToolCallDeclarationStream,
    ToolCallStream,
    ToolChoice,
    ToolDefinition,
)
from docextract.mapper.llm.open_ai import (
    map_chat_completion_to_llm_response,
    map_messages_to_open_ai_messages,
    map_tool_choice_to_open_ai_tool,
    map_tool_definition_to_open_ai_tool,
)


class OpenAIProvider(LlmProvider):
    def __init__(self, llm_client: AsyncOpenAI, model: str):
        self._client = llm_client
        self._model = model

    async def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]:
        try:
            tool_calls: dict[int, ToolCallChunk] = {}
            announced: set[int] = set()
            chunks: AsyncStream[ChatCompletionChunk] = await self._client.chat.completions.create(
                model=self._model,
                messages=map_messages_to_open_ai_messages(messages),
                temperature=temperature,
                stream=True,
                tools=[map_tool_definition_to_open_ai_tool(t) for t in tools] if len(tools) > 0 else omit,
                tool_choice=map_tool_choice_to_open_ai_tool(tool_choice) if len(tools) > 0 else omit,
            )
            async with aclosing(chunks) as stream:
                async for chunk in stream:
                    if not chunk.choices or not chunk.choices[0].delta:
                        continue
                    delta = chunk.choices[0].delta

                    for part in delta.tool_calls or []:
                        if part.index not in tool_calls:
                            tool_calls[part.index] = ToolCallChunk(tool_call_id="", name="", arguments="")
                        tool_call = tool_calls[part.index]
                        if part.id:
                            tool_call.tool_call_id = part.id
                        if part.function:
                            if part.function.name:
                                tool_call.name = part.function.name
                            if part.function.arguments:
                                if new_announced := self._announce(part.index, announced, tool_calls):
                                    yield new_announced
                                tool_call.arguments += part.function.arguments
                        if tool_call.tool_call_id and tool_call.name and part.index not in announced:
                            announced.add(part.index)
                            yield ToolCallDeclarationStream(tool_call_id=tool_call.tool_call_id, name=tool_call.name)
                    if delta.content:
                        yield TextStreamChunk(text=delta.content)
            for index in tool_calls:
                yield ToolCallStream(
                    id=tool_calls[index].tool_call_id,
                    name=tool_calls[index].name,
                    arguments=tool_calls[index].arguments,
                )
        except OpenAIError as e:
            raise DocExtractError(ErrorCode.LLM_ERROR, str(e)) from e

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        try:
            chat_completion: ChatCompletion = await self._client.chat.completions.create(
                model=self._model,
                messages=map_messages_to_open_ai_messages(messages),
                temperature=temperature,
                tools=[map_tool_definition_to_open_ai_tool(t) for t in tools] if len(tools) > 0 else omit,
                tool_choice=map_tool_choice_to_open_ai_tool(tool_choice) if len(tools) > 0 else omit,
            )
            return map_chat_completion_to_llm_response(chat_completion)
        except OpenAIError as e:
            raise DocExtractError(ErrorCode.LLM_ERROR, str(e)) from e

    async def aclose(self) -> None:
        await self._client.close()

    def _announce(
        self, index: int, announced: set[int], tool_calls: dict[int, ToolCallChunk]
    ) -> ToolCallDeclarationStream | None:
        if index in announced:
            return None
        announced.add(index)
        return ToolCallDeclarationStream(tool_call_id=tool_calls[index].tool_call_id, name=tool_calls[index].name)
