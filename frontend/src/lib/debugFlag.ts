export function isDebugEnabled(): boolean {
  return import.meta.env.DEV && import.meta.env.VITE_DEBUG_ENABLED === 'true';
}
