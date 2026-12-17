import type { ChatDebugResponse } from '@/contract/debug';
import { DocExtractError } from '@/error/DocExtractError';

export async function getChatDebug(
  conversationId: string,
  signal?: AbortSignal,
): Promise<ChatDebugResponse> {
  const response = await fetch(`/api/chat/${conversationId}/debug`, { signal });
  if (response.status === 404) {
    throw new DocExtractError('Le mode debug est désactivé côté serveur', 'getChatDebug');
  }
  if (!response.ok) {
    throw new DocExtractError('Erreur lors du chargement du journal debug', 'getChatDebug');
  }
  return response.json();
}
