import { readdir, readFile } from 'node:fs/promises';
import type { ServerResponse } from 'node:http';
import path from 'node:path';
import type { Plugin } from 'vite';

export function reportsPlugin(resultsDir: string): Plugin {
  return {
    name: 'eval-reports',
    apply: 'serve',
    configureServer(server) {
      server.middlewares.use('/api/reports', (request, response) => {
        const requestedName = decodeURIComponent((request.url ?? '/').split('?')[0].slice(1));
        sendReports(resultsDir, requestedName, response).catch((error: unknown) => {
          sendJson(response, 500, JSON.stringify({ error: String(error) }));
        });
      });
    },
  };
}

async function sendReports(
  resultsDir: string,
  requestedName: string,
  response: ServerResponse,
): Promise<void> {
  const names = await listReportNames(resultsDir);
  if (requestedName === '') {
    sendJson(response, 200, JSON.stringify(names));
    return;
  }
  if (!names.includes(requestedName)) {
    sendJson(response, 404, JSON.stringify({ error: `Rapport introuvable : ${requestedName}` }));
    return;
  }
  sendJson(response, 200, await readFile(path.join(resultsDir, requestedName), 'utf-8'));
}

async function listReportNames(resultsDir: string): Promise<string[]> {
  const files = await readdir(resultsDir);
  return files
    .filter((file) => file.endsWith('.json'))
    .sort()
    .reverse();
}

function sendJson(response: ServerResponse, status: number, body: string): void {
  response.statusCode = status;
  response.setHeader('Content-Type', 'application/json; charset=utf-8');
  response.setHeader('Cache-Control', 'no-store');
  response.end(body);
}
