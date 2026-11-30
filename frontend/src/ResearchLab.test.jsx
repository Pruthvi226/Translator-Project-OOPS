import React from 'react';
import { render, screen, within } from '@testing-library/react';
import { expect, test } from 'vitest';
import ResearchLab from './ResearchLab';
import results from './research-results.json';

test('shows measured held-out QE evidence and keeps routing status explicit', () => {
  render(<ResearchLab />);
  const table = within(screen.getByRole('table'));
  expect(within(table.getByRole('row', { name: /Classical/ }))
    .getByText(results.comparison.classical.ap.toFixed(3))).toBeInTheDocument();
  expect(within(table.getByRole('row', { name: /XLM-R/ }))
    .getByText(results.comparison.neural.ap.toFixed(3))).toBeInTheDocument();
  expect(screen.getByText(/Routing evaluation awaits/)).toBeInTheDocument();
  expect(screen.getByRole('img', { name: /Observed risk by Coverage/ })).toBeInTheDocument();
});
