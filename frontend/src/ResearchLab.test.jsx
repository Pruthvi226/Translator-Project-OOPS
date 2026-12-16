import React from 'react';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import ResearchLab from './ResearchLab';
import results from './research-results.json';
import flores from './flores-results.json';

afterEach(cleanup);

test('shows measured held-out QE evidence and keeps routing status explicit', () => {
  render(<ResearchLab />);
  const table = within(screen.getByRole('table', { name: 'Historical QE comparison' }));
  expect(within(table.getByRole('row', { name: /Classical/ }))
    .getByText(results.comparison.classical.ap.toFixed(3))).toBeInTheDocument();
  expect(within(table.getByRole('row', { name: /XLM-R/ }))
    .getByText(results.comparison.neural.ap.toFixed(3))).toBeInTheDocument();
  expect(screen.getByText(/Routing evaluation awaits/)).toBeInTheDocument();
  expect(screen.getByRole('img', { name: /Observed risk by Coverage/ })).toBeInTheDocument();
});

test('explores measured shift settings and a routing policy with no latency', () => {
  render(<ResearchLab />);
  const sandbox = within(screen.getByRole('region', { name: 'SARR research sandbox' }));
  fireEvent.change(sandbox.getByLabelText('Target low-DA prevalence'), { target: { value: '0.500' } });
  expect(sandbox.getByLabelText('Target low-DA prevalence')).toHaveValue('0.500');
  fireEvent.change(sandbox.getByLabelText('Routing policy'), { target: { value: 'oracle_quality_ceiling' } });
  expect(sandbox.getByText('Generation p95').nextElementSibling).toHaveTextContent('Unavailable');
});

test('renders the measured FLORES-200 baseline aggregate', () => {
  render(<ResearchLab />);
  const comparison = within(screen.getByRole('table', { name: 'FLORES-200 baselines' }));
  const result = flores.baselines.find(row => row.alias === 'nllb' && row.direction === 'en-hi');
  expect(within(comparison.getByRole('row', { name: /NLLB en → hi/ }))
    .getByText(result.chrf_pp.toFixed(3))).toBeInTheDocument();
});
