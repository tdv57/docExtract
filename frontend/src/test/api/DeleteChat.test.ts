import { DocExtractError } from '@/error/DocExtractError';
import { deleteChat } from '../../api/Chat';
import { expect, it, vi, beforeEach } from 'vitest';

const fetchMock = vi.fn();
vi.stubGlobal('fetch', fetchMock);

beforeEach(() => {
  vi.clearAllMocks();
});

it("Contacte la bonne url lorsqu'on appelle deleteChat", async () => {
  fetchMock.mockImplementation(() => new Response(null, { status: 204 }));
  await deleteChat('c1');
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(fetchMock).toHaveBeenCalledWith(
    '/api/chat/c1',
    expect.objectContaining({ method: 'DELETE' }),
  );
});

it('Lance un docExtractError en cas de soucis', async () => {
  fetchMock.mockImplementation(() => new Response(null, { status: 500 }));
  await expect(deleteChat('c1')).rejects.toThrow(DocExtractError);
});
