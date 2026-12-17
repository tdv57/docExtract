import { afterEach, expect, it, vi } from 'vitest';
import { isDebugEnabled } from '@/lib/debugFlag';

afterEach(() => {
  vi.unstubAllEnvs();
});

it('Est actif en dev quand VITE_DEBUG_ENABLED vaut true', () => {
  vi.stubEnv('DEV', true);
  vi.stubEnv('VITE_DEBUG_ENABLED', 'true');

  expect(isDebugEnabled()).toBe(true);
});

it('Est inactif en dev sans VITE_DEBUG_ENABLED', () => {
  vi.stubEnv('DEV', true);
  vi.stubEnv('VITE_DEBUG_ENABLED', '');

  expect(isDebugEnabled()).toBe(false);
});

it('Est inactif hors dev même avec VITE_DEBUG_ENABLED à true', () => {
  vi.stubEnv('DEV', false);
  vi.stubEnv('VITE_DEBUG_ENABLED', 'true');

  expect(isDebugEnabled()).toBe(false);
});
