import React, { useEffect, useRef, useState } from 'react';
import { api } from './api';

export default function QualityReview({ source, translation }) {
  const [enabled, setEnabled] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    api('/quality/capabilities', { signal: controller.signal })
      .then(value => { if (!controller.signal.aborted) setEnabled(value.enabled); })
      .catch(() => {});
    return () => {
      controller.abort();
      pending.current?.abort();
    };
  }, []);

  async function estimate() {
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    try {
      const payload = { source, translation, source_lang: 'en', target_lang: 'hi' };
      const response = await api('/quality/estimate', {
        method: 'POST', body: JSON.stringify(payload),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(2500)]),
      });
      if (!controller.signal.aborted) setResult(response);
    } catch {
      if (!controller.signal.aborted) setResult({ status: 'unavailable' });
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  if (!enabled) return null;
  if (result?.status === 'scored') {
    return <p role="status" className="quality-review">
      {result.decision === 'review' ? 'Review this translation for possible errors.'
        : 'Quality check completed. Review important translations before use.'}
    </p>;
  }
  return <div className="quality-review">
    <button type="button" className="text-button" disabled={busy} onClick={estimate}>
      {busy ? 'Checking…' : 'Check translation quality'}
    </button>
    {result && <span role="status"> Quality check unavailable.</span>}
  </div>;
}
