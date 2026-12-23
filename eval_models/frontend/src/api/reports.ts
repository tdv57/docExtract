import type { Report } from '@/types/report';

export function fetchReportNames(signal: AbortSignal): Promise<string[]> {
  return fetchJson<string[]>('/api/reports', signal);
}

export function fetchReport(name: string, signal: AbortSignal): Promise<Report> {
  return fetchJson<Report>(`/api/reports/${encodeURIComponent(name)}`, signal);
}

async function fetchJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) {
    throw new Error(`${response.status} : ${await response.text()}`);
  }
  return (await response.json()) as T;
}
