import { parseStreamEvent } from '@/contract/events';
import type { ChatEventData } from '@/contract/events';
import { afterEach, describe, expect, it, vi } from 'vitest';

describe('parseStreamEvent', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('accepte un tool_result en succès avec une fiche de poste complète', () => {
    const event: ChatEventData = {
      type: 'tool_result',
      success: true,
      tool_identifier: { id: 'call_1', name: 'extract_job_posting' },
      tool_reply: {
        type: 'job_posting',
        content: {
          title: 'Développeur Full Stack',
          company_name: 'Entreprise Exemple',
          location: 'Lyon',
          contract_type: 'CDI',
          remote_policy: { work_mode: 'HYBRID', remote_days_per_week: 2 },
          salary: {
            min_salary: 42000,
            max_salary: 50000,
            salary_period: 'YEAR',
            salary_currency: 'EUR',
          },
          experience_min_years: 3,
          experience_max_years: 5,
          required_skills: ['TypeScript', 'React', 'Python'],
          nice_to_have_skills: ['Docker'],
          benefits: ['Mutuelle', 'Tickets restaurant'],
          summary: 'CDI de développeur Full Stack à Lyon, en hybride.',
          required_languages: ['Anglais (courant)'],
          deadline: '2027-01-31',
          start_date: '2027-03-01',
          source_url: 'https://example.com/jobs/123',
        },
      },
    };

    expect(parseStreamEvent(event)).toEqual(event);
  });

  it('rejette un événement avec un type inconnu', () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});

    expect(parseStreamEvent({ type: 'inconnu' })).toBeUndefined();
    expect(consoleError).toHaveBeenCalledWith(expect.stringContaining('Événement hors contrat'));
  });

  it("accepte un tool_call dont le nom d'outil est hors contrat", () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
    const event = { type: 'tool_call', tool_calls: [{ id: 'call_1', name: 'search_company' }] };

    expect(parseStreamEvent(event)).toEqual(event);
    expect(consoleError).not.toHaveBeenCalled();
  });

  it("accepte un tool_result dont le nom d'outil est hors contrat", () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
    const event = {
      type: 'tool_result',
      success: false,
      tool_identifier: { id: 'call_1', name: 'search_company' },
      message: 'Erreur',
    };

    expect(parseStreamEvent(event)).toEqual(event);
    expect(consoleError).not.toHaveBeenCalled();
  });

  it("rejette toujours un tool_call sans nom d'outil", () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});

    expect(parseStreamEvent({ type: 'tool_call', tool_calls: [{ id: 'call_1' }] })).toBeUndefined();
    expect(consoleError).toHaveBeenCalledWith(expect.stringContaining('Événement hors contrat'));
  });
});
