import type {
  ContractTypeEnum,
  CurrencyEnum,
  RemotePolicy,
  Salary,
} from '@/contract/events.generated';
import {
  CONTRACT_TYPE_LABELS,
  FIRST_JOB_ONLY,
  NO_EXPERIENCE_REQUIRED,
  NOT_SPECIFIED,
  SALARY_PERIOD_LABELS,
  WORK_MODE_LABELS,
} from './JobPostingService.label';

export function formatText(value: string | null): string {
  const trimmed = value?.trim() ?? '';
  return trimmed === '' ? NOT_SPECIFIED : trimmed;
}

export function formatContract(contractType: ContractTypeEnum | null): string {
  return contractType === null ? NOT_SPECIFIED : CONTRACT_TYPE_LABELS[contractType];
}

export function formatRemote(remotePolicy: RemotePolicy | null): string {
  if (remotePolicy === null) return NOT_SPECIFIED;
  const label = WORK_MODE_LABELS[remotePolicy.work_mode];
  if (remotePolicy.remote_days_per_week === null) return label;
  return `${label} (${remotePolicy.remote_days_per_week} j/semaine)`;
}

function formatAmount(amount: number, currency: CurrencyEnum | null): string {
  const options: Intl.NumberFormatOptions =
    currency === null
      ? { maximumFractionDigits: 0 }
      : { style: 'currency', currency, maximumFractionDigits: 0 };
  return new Intl.NumberFormat('fr-FR', options).format(amount);
}

function formatSalaryRange(salary: Salary): string | null {
  const { min_salary: min, max_salary: max, salary_currency: currency } = salary;
  if (min !== null && max !== null) {
    if (min === max) return formatAmount(min, currency);
    return `${formatAmount(min, currency)} – ${formatAmount(max, currency)}`;
  }
  if (min !== null) return `À partir de ${formatAmount(min, currency)}`;
  if (max !== null) return `Jusqu'à ${formatAmount(max, currency)}`;
  return null;
}

export function formatSalary(salary: Salary | null): string {
  if (salary === null) return NOT_SPECIFIED;
  const range = formatSalaryRange(salary);
  if (range === null) return NOT_SPECIFIED;
  if (salary.salary_period === null) return range;
  return `${range} / ${SALARY_PERIOD_LABELS[salary.salary_period]}`;
}

function years(value: number): string {
  return value > 1 ? 'ans' : 'an';
}

export function formatExperience(min: number | null, max: number | null): string {
  if (max === 0) return FIRST_JOB_ONLY;
  if (min === 0 && max === null) return NO_EXPERIENCE_REQUIRED;
  if (min !== null && max !== null) {
    if (min === max) return `${min} ${years(min)}`;
    return `${min} à ${max} ${years(max)}`;
  }
  if (min !== null) return `${min} ${years(min)} minimum`;
  if (max !== null) return `Jusqu'à ${max} ${years(max)}`;
  return NOT_SPECIFIED;
}
