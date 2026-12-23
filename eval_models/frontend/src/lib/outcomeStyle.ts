import type { Outcome } from '@/lib/reportStats';

export const OUTCOME_CLASS: Record<Outcome, string> = {
  first: 'border-blue-300 bg-blue-100 text-blue-900',
  second: 'border-orange-300 bg-orange-100 text-orange-900',
  tie: 'border-zinc-300 bg-zinc-100 text-zinc-700',
  disagreement: 'border-dashed border-zinc-400 bg-white text-zinc-700',
  unjudged: 'border-red-300 bg-red-50 text-red-800',
};

export const OUTCOME_LABEL: Record<Exclude<Outcome, 'first' | 'second'>, string> = {
  tie: 'Égalité',
  disagreement: 'Désaccord',
  unjudged: 'Non jugé',
};
