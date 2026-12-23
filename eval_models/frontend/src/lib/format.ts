const REPORT_NAME_PATTERN = /^(.+)_(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z\.json$/;

export function formatReportName(name: string): { dataset: string; date: string } {
  const match = REPORT_NAME_PATTERN.exec(name);
  if (match === null) return { dataset: name, date: '' };
  const [, dataset, year, month, day, hours, minutes, seconds] = match;
  return { dataset, date: formatDate(`${year}-${month}-${day}T${hours}:${minutes}:${seconds}Z`) };
}

export function formatDate(isoDate: string): string {
  return new Date(isoDate).toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' });
}

export function formatModel(model: string): string {
  return model.split('/').at(-1) ?? model;
}

export function formatSeconds(seconds: number | null): string {
  if (seconds === null) return '–';
  return `${seconds.toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`;
}

export function formatCount(count: number | null): string {
  return count === null ? '–' : Math.round(count).toLocaleString('fr-FR');
}

export function formatExplanation(
  explanation: string,
  firstShownModel: string,
  secondShownModel: string,
): string {
  return explanation
    .replaceAll('\\n', '\n')
    .replace(/(réponse) ([12])(?!\d)/gi, (_, word: string, position: string) => {
      const model = position === '1' ? firstShownModel : secondShownModel;
      return `${word} ${position} (**${formatModel(model)}**)`;
    });
}
