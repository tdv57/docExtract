import type { JobPostingReply, RemotePolicy, Salary } from '@/contract/events.generated';

export const makeJobPostingReply = (
  overrides: Partial<JobPostingReply['content']> = {},
): JobPostingReply => ({
  type: 'job_posting',
  content: {
    title: 'Développeur Full Stack',
    company_name: 'Acme',
    location: 'Paris',
    contract_type: null,
    remote_policy: null,
    salary: null,
    experience_min_years: 2,
    experience_max_years: 5,
    required_skills: ['TypeScript', 'React', 'Node.js'],
    nice_to_have_skills: ['Docker', 'GraphQL'],
    benefits: ['Tickets restaurant', 'Mutuelle'],
    summary: 'Nous recherchons un développeur full stack pour renforcer notre équipe produit.',
    required_languages: ['Français', 'Anglais'],
    deadline: '2027-01-31',
    start_date: '2027-03-01',
    source_url: 'https://example.com/jobs/123',
    ...overrides,
  },
});

export const makeSalary = (overrides: Partial<Salary> = {}): Salary => ({
  min_salary: null,
  max_salary: null,
  salary_period: null,
  salary_currency: null,
  ...overrides,
});

export const makeRemotePolicy = (overrides: Partial<RemotePolicy> = {}): RemotePolicy => ({
  work_mode: 'ON_SITE',
  remote_days_per_week: null,
  ...overrides,
});
