import { act, renderHook } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { getChatDebug } from '@/api/Debug';
import type { LlmExchangeLog } from '@/contract/debug';
import { DocExtractError } from '@/error/DocExtractError';
import { useDebug } from '@/hook/useDebug';

vi.mock('@/api/Debug', () => ({
  getChatDebug: vi.fn(),
}));
const mockedGetChatDebug = vi.mocked(getChatDebug);

const makeLog = (id: string): LlmExchangeLog => ({
  created_at: '2026-12-17T10:00:00+01:00',
  event: 'llm_exchange',
  value: {
    id,
    agent: 'assistant',
    system_prompt_name: 'assistant_emploi',
    end_reason: 'completed',
    request: { model: 'm', temperature: 0, messages: [], tools: [], tool_choice: 'auto' },
    response: { text: '', tool_calls: [] },
  },
});

const deferred = () => {
  let resolve!: (logs: LlmExchangeLog[]) => void;
  const promise = new Promise<LlmExchangeLog[]>((r) => {
    resolve = r;
  });
  return { promise, resolve };
};

const renderDebug = (conversationId = 'c1', isStreaming = false) =>
  renderHook((props) => useDebug(props.conversationId, props.isStreaming), {
    initialProps: { conversationId, isStreaming },
  });

beforeEach(() => {
  mockedGetChatDebug.mockReset();
  mockedGetChatDebug.mockResolvedValue([]);
});

it("Charge le journal à l'ouverture du panneau", async () => {
  mockedGetChatDebug.mockResolvedValue([makeLog('e1')]);
  const { result } = renderDebug();

  await act(async () => result.current.toggle());

  expect(result.current.isOpen).toBe(true);
  expect(mockedGetChatDebug).toHaveBeenCalledWith('c1', expect.any(AbortSignal));
  expect(result.current.logs).toEqual([makeLog('e1')]);
});

it('Ne charge pas à la fermeture du panneau', async () => {
  const { result } = renderDebug();
  await act(async () => result.current.toggle());

  await act(async () => result.current.toggle());

  expect(result.current.isOpen).toBe(false);
  expect(mockedGetChatDebug).toHaveBeenCalledTimes(1);
});

it('Recharge à la fin d’un tour quand le panneau est ouvert', async () => {
  const { result, rerender } = renderDebug();
  await act(async () => result.current.toggle());
  mockedGetChatDebug.mockResolvedValue([makeLog('e1')]);

  rerender({ conversationId: 'c1', isStreaming: true });
  expect(mockedGetChatDebug).toHaveBeenCalledTimes(1);
  await act(async () => rerender({ conversationId: 'c1', isStreaming: false }));

  expect(mockedGetChatDebug).toHaveBeenCalledTimes(2);
  expect(result.current.logs).toEqual([makeLog('e1')]);
});

it('Ne charge rien à la fin d’un tour quand le panneau est fermé', async () => {
  const { rerender } = renderDebug('c1', true);

  await act(async () => rerender({ conversationId: 'c1', isStreaming: false }));

  expect(mockedGetChatDebug).not.toHaveBeenCalled();
});

it('Une réponse arrivée après un nouveau chargement est ignorée', async () => {
  const first = deferred();
  const second = deferred();
  mockedGetChatDebug.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
  const { result } = renderDebug();
  act(() => result.current.toggle());
  act(() => void result.current.refresh());

  await act(async () => second.resolve([makeLog('recent')]));
  await act(async () => first.resolve([makeLog('ancien')]));

  expect(mockedGetChatDebug.mock.calls[0][1]?.aborted).toBe(true);
  expect(result.current.logs).toEqual([makeLog('recent')]);
});

it('Reste en chargement tant que le dernier chargement n’est pas terminé', async () => {
  const first = deferred();
  const second = deferred();
  mockedGetChatDebug.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
  const { result } = renderDebug();
  act(() => result.current.toggle());
  act(() => void result.current.refresh());

  await act(async () => first.resolve([]));
  expect(result.current.isLoading).toBe(true);
  await act(async () => second.resolve([]));

  expect(result.current.isLoading).toBe(false);
});

it('Changer de conversation annule le chargement et vide le journal', async () => {
  mockedGetChatDebug.mockResolvedValueOnce([makeLog('e1')]);
  const { result, rerender } = renderDebug();
  await act(async () => result.current.toggle());
  const pending = deferred();
  mockedGetChatDebug.mockReturnValueOnce(pending.promise);
  act(() => void result.current.refresh());

  rerender({ conversationId: 'c2', isStreaming: false });
  await act(async () => pending.resolve([makeLog('e2')]));

  expect(mockedGetChatDebug.mock.calls[1][1]?.aborted).toBe(true);
  expect(result.current.logs).toEqual([]);
});

it("Affiche le message d'erreur du chargement", async () => {
  mockedGetChatDebug.mockRejectedValue(new DocExtractError('Panne', 'getChatDebug'));
  const { result } = renderDebug();

  await act(async () => result.current.toggle());

  expect(result.current.error).toBe('Panne');
  expect(result.current.logs).toEqual([]);
});

it('Garde le journal affiché quand un rechargement échoue', async () => {
  mockedGetChatDebug.mockResolvedValueOnce([makeLog('e1')]);
  mockedGetChatDebug.mockRejectedValueOnce(new DocExtractError('Panne', 'getChatDebug'));
  const { result } = renderDebug();
  await act(async () => result.current.toggle());

  await act(async () => result.current.refresh());

  expect(result.current.error).toBe('Panne');
  expect(result.current.logs).toEqual([makeLog('e1')]);
});

it("Efface l'erreur quand un rechargement réussit", async () => {
  mockedGetChatDebug.mockRejectedValueOnce(new DocExtractError('Panne', 'getChatDebug'));
  mockedGetChatDebug.mockResolvedValueOnce([makeLog('e1')]);
  const { result } = renderDebug();
  await act(async () => result.current.toggle());

  await act(async () => result.current.refresh());

  expect(result.current.error).toBeUndefined();
  expect(result.current.logs).toEqual([makeLog('e1')]);
});

it("N'affiche pas d'erreur pour un chargement annulé", async () => {
  mockedGetChatDebug.mockImplementationOnce(
    (_id, signal) =>
      new Promise((_resolve, reject) =>
        signal?.addEventListener('abort', () => reject(new DOMException('', 'AbortError'))),
      ),
  );
  mockedGetChatDebug.mockResolvedValueOnce([makeLog('e1')]);
  const { result } = renderDebug();
  act(() => result.current.toggle());

  await act(async () => result.current.refresh());

  expect(result.current.error).toBeUndefined();
  expect(result.current.logs).toEqual([makeLog('e1')]);
});
