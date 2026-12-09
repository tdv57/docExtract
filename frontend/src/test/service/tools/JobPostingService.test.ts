import { describe, expect, it } from 'vitest';
import type { CurrencyEnum, Salary } from '@/contract/events.generated';
import {
  formatContract,
  formatExperience,
  formatRemote,
  formatSalary,
  formatText,
} from '@/service/tools/JobPostingService';
import { NOT_SPECIFIED } from '@/service/tools/JobPostingService.label';
import { makeRemotePolicy, makeSalary } from '@/test/fixture/tools/jobPosting';

const normalizeSpaces = (text: string) => text.replace(/\s/g, ' ');

const EXPECTED_AMOUNT_BY_CURRENCY: Record<CurrencyEnum, string> = {
  EUR: '55 000 €',
  USD: '55 000 $US',
  GBP: '55 000 £GB',
  CHF: '55 000 CHF',
  CAD: '55 000 $CA',
};

describe('formatText', () => {
  it('renvoie la valeur quand elle est renseignée', () => {
    expect(formatText('Acme')).toBe('Acme');
  });

  it('retire les espaces autour de la valeur', () => {
    expect(formatText('  Acme ')).toBe('Acme');
  });

  it.each([null, '', '   '])('renvoie « non précisé » pour %j', (value) => {
    expect(formatText(value)).toBe(NOT_SPECIFIED);
  });
});

describe('formatContract', () => {
  it('renvoie le libellé du contrat', () => {
    expect(formatContract('FREELANCE')).toBe('Freelance');
  });

  it('renvoie « non précisé » quand le contrat est absent', () => {
    expect(formatContract(null)).toBe(NOT_SPECIFIED);
  });
});

describe('formatRemote', () => {
  it('renvoie « non précisé » quand la politique est absente', () => {
    expect(formatRemote(null)).toBe(NOT_SPECIFIED);
  });

  it('renvoie le libellé du mode de travail', () => {
    expect(formatRemote(makeRemotePolicy({ work_mode: 'REMOTE' }))).toBe('Télétravail complet');
  });

  it('ajoute le nombre de jours quand il est renseigné', () => {
    expect(formatRemote(makeRemotePolicy({ work_mode: 'HYBRID', remote_days_per_week: 2 }))).toBe(
      'Hybride (2 j/semaine)',
    );
  });

  it('affiche Hybride seul quand le nombre de jours est absent', () => {
    expect(formatRemote(makeRemotePolicy({ work_mode: 'HYBRID' }))).toBe('Hybride');
  });
});

describe('formatSalary', () => {
  it('renvoie « non précisé » quand le salaire est absent', () => {
    expect(formatSalary(null)).toBe(NOT_SPECIFIED);
  });

  it("renvoie « non précisé » quand aucun montant n'est renseigné", () => {
    expect(formatSalary(makeSalary({ salary_period: 'YEAR', salary_currency: 'EUR' }))).toBe(
      NOT_SPECIFIED,
    );
  });

  it.each<[string, Partial<Salary>, string]>([
    [
      'une fourchette',
      { min_salary: 45000, max_salary: 55000, salary_period: 'YEAR', salary_currency: 'EUR' },
      '45 000 € – 55 000 € / an',
    ],
    [
      'un montant unique quand min = max',
      { min_salary: 55000, max_salary: 55000, salary_currency: 'EUR' },
      '55 000 €',
    ],
    [
      'un minimum seul',
      { min_salary: 45000, salary_period: 'YEAR', salary_currency: 'EUR' },
      'À partir de 45 000 € / an',
    ],
    [
      'un maximum seul',
      { max_salary: 600, salary_period: 'DAY', salary_currency: 'EUR' },
      "Jusqu'à 600 € / jour",
    ],
    [
      'des montants sans devise',
      { min_salary: 500, max_salary: 600, salary_period: 'DAY' },
      '500 – 600 / jour',
    ],
    ['un montant à 0', { min_salary: 0, max_salary: 0, salary_currency: 'EUR' }, '0 €'],
  ])('affiche %s', (_label, overrides, expected) => {
    expect(normalizeSpaces(formatSalary(makeSalary(overrides)))).toBe(expected);
  });

  it.each(Object.entries(EXPECTED_AMOUNT_BY_CURRENCY) as [CurrencyEnum, string][])(
    'affiche la devise %s',
    (currency, expected) => {
      const formatted = formatSalary(
        makeSalary({ min_salary: 55000, max_salary: 55000, salary_currency: currency }),
      );
      expect(normalizeSpaces(formatted)).toBe(expected);
    },
  );
});

describe('formatExperience', () => {
  it("renvoie « non précisé » quand aucune borne n'est renseignée", () => {
    expect(formatExperience(null, null)).toBe(NOT_SPECIFIED);
  });

  it.each<[string, number | null, number | null, string]>([
    ['une fourchette', 2, 5, '2 à 5 ans'],
    ['une durée unique quand min = max', 3, 3, '3 ans'],
    ['un minimum seul', 3, null, '3 ans minimum'],
    ['un maximum seul', null, 5, "Jusqu'à 5 ans"],
    ['le singulier', 1, 1, '1 an'],
    ['un minimum à 0 avec un maximum', 0, 2, '0 à 2 ans'],
    ['un minimum à 0 seul', 0, null, 'Premier emploi accepté'],
    ['0 comme minimum et maximum', 0, 0, 'Premier emploi uniquement'],
    ['un maximum à 0 seul', null, 0, 'Premier emploi uniquement'],
  ])('affiche %s', (_label, min, max, expected) => {
    expect(formatExperience(min, max)).toBe(expected);
  });
});
