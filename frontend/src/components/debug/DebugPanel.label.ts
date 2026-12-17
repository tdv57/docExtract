import type { LlmAgentEnum, LlmExchangeEndReasonEnum } from '@/contract/debug';

export const DEBUG_PANEL_LABELS = {
  title: 'Échanges avec le LLM',
  refresh: 'Rafraîchir',
  resize: 'Redimensionner le panneau',
  empty: 'Aucun échange enregistré pour cette conversation.',
  request: 'Requête',
  response: 'Réponse',
};

export const LLM_AGENT_LABELS: Record<LlmAgentEnum, string> = {
  assistant: 'Assistant',
  resume: 'Résumé',
};

export const LLM_EXCHANGE_END_REASON_LABELS: Record<LlmExchangeEndReasonEnum, string> = {
  completed: 'terminé',
  failed: 'échec',
  interrupted: 'interrompu',
};
