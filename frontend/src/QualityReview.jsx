import React, { useEffect, useRef, useState } from 'react';
import { api } from './api';

export default function QualityReview({ source, translation }) {
  const [enabled, setEnabled] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [routingEnabled, setRoutingEnabled] = useState(false);
  const [route, setRoute] = useState(null);
  const pending = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    api('/quality/capabilities', { signal: controller.signal })
      .then(value => {
        if (!controller.signal.aborted) {
          setEnabled(value.enabled);
          setRoutingEnabled(value.experimental_routing === true && source.trim().length <= 400 && !/[\r\n]/.test(source.trim()));
        }
      })
      .catch(() => {});
    return () => {
      controller.abort();
      pending.current?.abort();
    };
  }, [source]);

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

  async function routeTranslation(compare) {
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setRoute(null);
    try {
      const response = await api('/translation/route', {
        method: 'POST', body: JSON.stringify({ text: source, compare }),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(65000)]),
      });
      if (!controller.signal.aborted) setRoute(response);
    } catch (error) {
      if (!controller.signal.aborted) setRoute({ error: error.message });
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  if (!enabled && !routingEnabled) return null;
  return <div className="quality-review">
    {enabled && result?.status !== 'scored' && <button type="button" className="text-button" disabled={busy} onClick={estimate}>
      {busy ? 'Checking…' : 'Check translation quality'}
    </button>}
    {result?.status === 'scored' && <p role="status">
      {result.experimental ? `Experimental English–Hindi QE score ${result.raw_score.toFixed(3)}. Calibration is unverified for live traffic.`
        : result.decision === 'review' ? 'Review this translation for possible errors.'
        : 'Quality check completed. Review important translations before use.'}
    </p>}
    {result && result.status !== 'scored' && <span role="status"> Quality check unavailable.</span>}
    {routingEnabled && <>
      <p>Experimental routing sends this source to the configured providers.</p>
      <button type="button" className="text-button" disabled={busy} onClick={() => routeTranslation(false)}>Run experimental routing</button>
      <button type="button" className="text-button" disabled={busy} onClick={() => routeTranslation(true)}>Compare providers</button>
      {route?.error && <p role="status">{route.error}</p>}
      {route?.selected && <section aria-label="Live experimental routing result">
        <p role="status">Selected {route.selected.provider} · {route.latency_ms} ms. {route.warning}</p>
        {route.candidates.map(row => <p key={row.provider} dir="auto">{row.provider}: {row.translation}</p>)}
      </section>}
    </>}
  </div>;
}
