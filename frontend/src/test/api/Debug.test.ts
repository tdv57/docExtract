import { beforeEach, expect, it, vi } from 'vitest';
import { getChatDebug } from '@/api/Debug';
import { DocExtractError } from '@/error/DocExtractError';

const fetchMock = vi.fn();
vi.stubGlobal('fetch', fetchMock);

beforeEach(() => {
  vi.clearAllMocks();
});

it('Contacte la route debug de la conversation avec le signal', async () => {
  fetchMock.mockImplementation(() => Response.json([]));
  const signal = new AbortController().signal;

  await getChatDebug('c1', signal);

  expect(fetchMock).toHaveBeenCalledWith('/api/chat/c1/debug', { signal });
});

it('Renvoie le journal reçu', async () => {
  const logs = [{ event: 'llm_exchange' }];
  fetchMock.mockImplementation(() => Response.json(logs));

  await expect(getChatDebug('c1')).resolves.toEqual(logs);
});

it('Lance un DocExtractError sur une 404', async () => {
  fetchMock.mockImplementation(() => new Response(null, { status: 404 }));

  await expect(getChatDebug('c1')).rejects.toThrow(
    new DocExtractError('Le mode debug est désactivé côté serveur', 'getChatDebug'),
  );
});
