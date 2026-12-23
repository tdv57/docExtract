import type { AgentTurn, JudgeAttempt, Judgement, LlmUsage, Report } from '@/types/report';

export type Side = 'first' | 'second';
export type Outcome = Side | 'tie' | 'disagreement' | 'unjudged';

export interface ModelStats {
  model: string;
  wins: number;
  failures: number;
  medianSeconds: number | null;
  medianOutputTokens: number | null;
  medianReasoningTokens: number | null;
}

export interface UsageTotals {
  calls: number;
  callsWithoutUsage: number;
  prompt: number | null;
  completion: number | null;
  reasoning: number | null;
  total: number | null;
}

export function getOutcome(report: Report, judgement: Judgement): Outcome {
  if (judgement.winner === null) return 'unjudged';
  if (judgement.winner === 'first' || judgement.winner === report.first_model) return 'first';
  if (judgement.winner === 'second' || judgement.winner === report.second_model) return 'second';
  const bothOrdersSayTie =
    getPreferredSide(judgement.first_then_second, 'first') === 'tie' &&
    getPreferredSide(judgement.second_then_first, 'second') === 'tie';
  return bothOrdersSayTie ? 'tie' : 'disagreement';
}

export function getPreferredSide(attempt: JudgeAttempt, shownFirst: Side): Side | 'tie' | null {
  if (attempt.verdict === null) return null;
  if (attempt.verdict.result === 'tie') return 'tie';
  return attempt.verdict.result === '1' ? shownFirst : getOtherSide(shownFirst);
}

export function getOtherSide(side: Side): Side {
  return side === 'first' ? 'second' : 'first';
}

export function getMetrics(report: Report): string[] {
  const metrics = report.comparisons.flatMap(({ judgements }) =>
    judgements.map(({ metric }) => metric),
  );
  return [...new Set(metrics)];
}

export function countOutcomes(report: Report): Record<Outcome, number> {
  const counts = { first: 0, second: 0, tie: 0, disagreement: 0, unjudged: 0 };
  for (const { judgements } of report.comparisons) {
    for (const judgement of judgements) {
      counts[getOutcome(report, judgement)] += 1;
    }
  }
  return counts;
}

export function getModelStats(report: Report, side: Side): ModelStats {
  const turns = report.comparisons.map((comparison) =>
    side === 'first' ? comparison.first_agent_turn : comparison.second_agent_turn,
  );
  const successfulTurns = turns.filter(({ error }) => error === null);
  return {
    model: side === 'first' ? report.first_model : report.second_model,
    wins: countOutcomes(report)[side],
    failures: turns.length - successfulTurns.length,
    medianSeconds: getMedian(successfulTurns.map(({ total_seconds }) => total_seconds)),
    medianOutputTokens: getMedian(
      successfulTurns.map((turn) => sumTokens(turn, 'completion_tokens')),
    ),
    medianReasoningTokens: getMedian(
      successfulTurns.map((turn) => sumTokens(turn, 'reasoning_tokens')),
    ),
  };
}

export function getAgentUsage(report: Report, side: Side): UsageTotals {
  const turns = report.comparisons.map((comparison) =>
    side === 'first' ? comparison.first_agent_turn : comparison.second_agent_turn,
  );
  return sumUsages(turns.flatMap(({ llm_calls }) => llm_calls.map(({ usage }) => usage)));
}

export function getJudgeUsage(report: Report): UsageTotals {
  const attempts = report.comparisons.flatMap(({ judgements }) =>
    judgements.flatMap((judgement) => [judgement.first_then_second, judgement.second_then_first]),
  );
  return sumUsages(attempts.map(({ usage }) => usage ?? null));
}

export function sumTokens(
  turn: AgentTurn,
  kind: 'prompt_tokens' | 'completion_tokens' | 'reasoning_tokens',
): number {
  return turn.llm_calls.reduce((total, { usage }) => total + (usage?.[kind] ?? 0), 0);
}

function sumUsages(usages: (LlmUsage | null)[]): UsageTotals {
  const known = usages.filter((usage) => usage !== null);
  const sum = (kind: keyof LlmUsage): number | null =>
    known.length === 0 ? null : known.reduce((total, usage) => total + (usage[kind] ?? 0), 0);
  return {
    calls: usages.length,
    callsWithoutUsage: usages.length - known.length,
    prompt: sum('prompt_tokens'),
    completion: sum('completion_tokens'),
    reasoning: sum('reasoning_tokens'),
    total: sum('total_tokens'),
  };
}

function getMedian(values: number[]): number | null {
  if (values.length === 0) return null;
  const sorted = values.toSorted((left, right) => left - right);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}
