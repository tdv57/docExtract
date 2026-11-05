import { render } from '@testing-library/react';
import { expect, it } from 'vitest';
import App from '../App';

it("affiche l'application", () => {
  render(<App />);
  expect(document.body).toBeInTheDocument();
});
