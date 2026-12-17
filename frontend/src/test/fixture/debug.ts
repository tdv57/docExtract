import type { LlmExchange, LlmExchangeLog } from '@/contract/debug';

export const makeLog = (id: string, value: Partial<LlmExchange> = {}): LlmExchangeLog => ({
  created_at: '2026-12-17T10:00:00+01:00',
  event: 'llm_exchange',
  value: {
    id,
    agent: 'assistant',
    system_prompt_name: 'assistant_emploi',
    end_reason: 'completed',
    request: { model: 'm', temperature: 0, messages: [], tools: [], tool_choice: 'auto' },
    response: { text: '', tool_calls: [] },
    ...value,
  },
});
