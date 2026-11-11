import { DocExtractError } from '@/error/DocExtractError';

export async function deleteChat(conversationId: string) {
  const response = await fetch(`/api/chat/${conversationId}`, { method: 'DELETE' });
  if (response.status !== 204) {
    throw new DocExtractError('Erreur lors de la suppression de la conversation', 'deleteChat');
  }
}
