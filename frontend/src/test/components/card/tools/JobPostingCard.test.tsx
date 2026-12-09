import { JobPostingCard } from '@/components/card/tools/JobPostingCard';
import type { JobPosting } from '@/contract/events.generated';
import { NOT_SPECIFIED } from '@/service/tools/JobPostingService.label';
import { makeJobPostingReply, makeRemotePolicy, makeSalary } from '@/test/fixture/tools/jobPosting';
import { render, screen, within } from '@testing-library/react';
import { expect, it, vi } from 'vitest';

const makeJobPosting = (overrides: Partial<JobPosting> = {}): JobPosting =>
  makeJobPostingReply({
    contract_type: 'CDI',
    salary: makeSalary({
      min_salary: 45000,
      max_salary: 55000,
      salary_period: 'YEAR',
      salary_currency: 'EUR',
    }),
    remote_policy: makeRemotePolicy({ work_mode: 'HYBRID', remote_days_per_week: 2 }),
    ...overrides,
  }).content;

const definitionText = (name: string) =>
  (screen.getByRole('definition', { name }).textContent ?? '').replace(/\s/g, ' ');

it("affiche l'intitulé du poste comme titre de la carte", () => {
  render(<JobPostingCard jobPosting={makeJobPosting()} />);
  expect(screen.getByRole('heading', { name: 'Développeur Full Stack' })).toBeInTheDocument();
});

it.each([
  ['Entreprise', 'Acme'],
  ['Lieu', 'Paris'],
  ['Contrat', 'CDI'],
  ['Salaire', '45 000 € – 55 000 € / an'],
  ['Télétravail', 'Hybride (2 j/semaine)'],
  ['Expérience', '2 à 5 ans'],
])('affiche %s : %s', (name, expected) => {
  render(<JobPostingCard jobPosting={makeJobPosting()} />);
  expect(definitionText(name)).toBe(expected);
});

it('affiche chaque compétence de la stack', () => {
  render(<JobPostingCard jobPosting={makeJobPosting()} />);
  const skills = within(screen.getByRole('definition', { name: 'Stack' }))
    .getAllByRole('listitem')
    .map((item) => item.textContent);
  expect(skills).toEqual(['TypeScript', 'React', 'Node.js']);
});

it('affiche une compétence en double sans erreur de clé', () => {
  const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
  render(<JobPostingCard jobPosting={makeJobPosting({ required_skills: ['React', 'React'] })} />);
  const items = within(screen.getByRole('definition', { name: 'Stack' })).getAllByRole('listitem');
  expect(items).toHaveLength(2);
  expect(consoleError).not.toHaveBeenCalled();
  consoleError.mockRestore();
});

it.each<[string, Partial<JobPosting>]>([
  ['Entreprise', { company_name: null }],
  ['Lieu', { location: null }],
  ['Contrat', { contract_type: null }],
  ['Salaire', { salary: null }],
  ['Télétravail', { remote_policy: null }],
  ['Expérience', { experience_min_years: null, experience_max_years: null }],
  ['Stack', { required_skills: [] }],
])('affiche « non précisé » pour %s quand il est absent', (name, overrides) => {
  render(<JobPostingCard jobPosting={makeJobPosting(overrides)} />);
  expect(definitionText(name)).toBe(NOT_SPECIFIED);
});

it("n'affiche pas les champs hors périmètre", () => {
  const jobPosting = makeJobPosting();
  render(<JobPostingCard jobPosting={jobPosting} />);
  expect(screen.queryByText(jobPosting.summary)).not.toBeInTheDocument();
  expect(screen.queryByText('Mutuelle')).not.toBeInTheDocument();
  expect(screen.queryByText('Docker')).not.toBeInTheDocument();
});
