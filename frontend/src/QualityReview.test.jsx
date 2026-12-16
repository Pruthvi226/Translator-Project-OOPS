import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { beforeEach, expect, test, vi } from 'vitest';
import QualityReview from './QualityReview';
import { api } from './api';

vi.mock('./api', () => ({ api: vi.fn() }));

beforeEach(() => vi.resetAllMocks());

test('requests a score after user action and renders a review suggestion', async () => {
  api.mockResolvedValueOnce({ enabled: true });
  api.mockResolvedValueOnce({ status: 'scored', decision: 'review' });
  render(<QualityReview source="Hello" translation="नमस्ते"/>);
  const button = await screen.findByRole('button', { name: 'Check translation quality' });
  expect(api).toHaveBeenCalledTimes(1);
  fireEvent.click(button);
  expect(await screen.findByRole('status')).toHaveTextContent('Review this translation');
  expect(JSON.parse(api.mock.calls[1][1].body)).toEqual({
    source: 'Hello', translation: 'नमस्ते', source_lang: 'en', target_lang: 'hi',
  });
});

test('keeps the review control hidden when the capability is disabled', async () => {
  api.mockResolvedValueOnce({ enabled: false });
  const view = render(<QualityReview source="Hello" translation="नमस्ते"/>);
  await Promise.resolve();
  expect(view.container).toBeEmptyDOMElement();
});
