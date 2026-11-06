import { beforeEach, expect, it, vi } from 'vitest';
import { chatStream } from '../../api/ChatStream';
import { ChatMessageTypeEnumValue } from '../../enums/ChatMessageTypeEnum';
import { renderHook, waitFor } from '@testing-library/react';
import { useChat } from '../../hook/useChat';
import { act } from 'react';
import { RoleEnumValue } from '../../enums/RoleEnum';

vi.mock('../../api/ChatStream', () => ({
  chatStream: vi.fn(),
}));
const mockedChatStream = vi.mocked(chatStream);

const getUserMessage = (content: string) => ({
  id: 'test',
  role: RoleEnumValue.USER,
  content,
});

beforeEach(() => {
  mockedChatStream.mockReset();
});

it('Doit répondre correctement au message si tout est valide', async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' });
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ id: 'user-test', role: RoleEnumValue.USER, content: 'Salut' }),
  );

  expect(result.current.messages.length).toBe(2);
  expect(result.current.messages).toEqual([
    expect.objectContaining({ role: RoleEnumValue.USER, content: 'Salut' }),
    expect.objectContaining({ role: RoleEnumValue.ASSISTANT, content: 'Bonjour' }),
  ]);
});

it('Doit faire passer isStreaming à true puis à false', async () => {
  let finishStream: () => void;
  mockedChatStream.mockImplementation(
    () =>
      new Promise<void>((resolve) => {
        finishStream = resolve;
      }),
  );

  const { result } = renderHook(() => useChat());
  expect(result.current.isStreaming).toBe(false);

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });

  expect(result.current.isStreaming).toBe(true);

  await act(async () => {
    finishStream();
    await sending;
  });

  expect(result.current.isStreaming).toBe(false); // après
});
