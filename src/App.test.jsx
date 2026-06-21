import { expect, test } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from './App';

test('renders marketplace title', () => {
  render(<App />);
  const title = screen.getByRole('heading', { name: /brandglowdigital.com/i });
  expect(title).toBeDefined();
});

test('shows buy button in public storefront', () => {
  render(<App />);
  const buyButtons = screen.getAllByRole('link', { name: /buy instant access/i });
  expect(buyButtons.length).toBeGreaterThan(0);
});
