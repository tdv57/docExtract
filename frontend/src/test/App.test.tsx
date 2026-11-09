import { render } from '@testing-library/react';
import { expect, it, vi, beforeEach } from 'vitest';
import App from '../App';

const scrollIntoView = vi.fn();

beforeEach(() => {
  scrollIntoView.mockReset();
  Element.prototype.scrollIntoView = scrollIntoView;
});

it("affiche l'application", () => {
  render(<App />);
  expect(document.body).toBeInTheDocument();
});
