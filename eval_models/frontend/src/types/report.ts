export interface LlmUsage {
  prompt_tokens: number;
  completion_tokens: number;
  reasoning_tokens: number | null;
  total_tokens: number;
}

export interface ToolCall {
  id: string;
  name: string;
  arguments: string;
}

export type TurnMessage =
  | { role: 'assistant'; content: string }
  | { role: 'assistant_tool_calls'; content: string | null; tool_calls: ToolCall[] }
  | { role: 'tool'; content: string; tool_call_id: string };

export interface AgentTurn {
  messages: TurnMessage[];
  error: string | null;
  total_seconds: number;
  llm_calls: { duration_seconds: number; usage: LlmUsage | null }[];
}

export interface JudgeAttempt {
  verdict: { explanation: string; result: '1' | '2' | 'tie' } | null;
  error: string | null;
  usage?: LlmUsage | null;
}

export interface Judgement {
  metric: string;
  first_then_second: JudgeAttempt;
  second_then_first: JudgeAttempt;
  winner: string | null;
}

export interface SampleComparison {
  sample_name: string;
  first_agent_turn: AgentTurn;
  second_agent_turn: AgentTurn;
  judgements: Judgement[];
}

export interface Report {
  created_at: string;
  dataset: string;
  first_model: string;
  second_model: string;
  judge_model: string;
  agent_prompt_name: string;
  judge_prompt_name: string;
  comparisons: SampleComparison[];
}
