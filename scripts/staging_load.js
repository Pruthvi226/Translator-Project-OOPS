// k6. Use disposable staging users only. Provider traffic requires explicit opt-in.
import http from 'k6/http';
import { sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const origin = __ENV.FLOW_STAGING_ORIGIN || '';
const tokens = (__ENV.FLOW_STAGING_TOKENS || '').split(',').filter(Boolean);
const vus = Number(__ENV.FLOW_VUS || 1);
const paid = __ENV.FLOW_ALLOW_PROVIDER === 'yes';
if (!/^https:\/\/[^/@?#]+$/.test(origin) && !/^http:\/\/127\.0\.0\.1:\d+$/.test(origin)) {
  throw new Error('Set the authorized staging origin.');
}
if (!Number.isInteger(vus) || vus < 1 || vus > 250 || tokens.length < vus) {
  throw new Error('Use 1–250 VUs with one disposable account token per VU.');
}
const errors = new Rate('workflow_errors');
const cached = new Trend('cached_translation_ms', true);
export const options = {
  scenarios: { studio: { executor: 'per-vu-iterations', vus, iterations: 5, maxDuration: '5m' } },
  thresholds: {
    workflow_errors: ['rate<0.01'],
    'http_req_duration{name:history}': ['p(95)<300'],
    ...(paid ? {cached_translation_ms: ['p(95)<200']} : {}),
  },
};
export default function () {
  const headers = { Authorization: 'Bearer ' + tokens[__VU - 1], 'Content-Type': 'application/json' };
  const api = origin + '/api/v1';
  const history = http.get(api + '/history', { headers, redirects: 0, tags: {name: 'history'} });
  errors.add(history.status !== 200);
  if (paid) {
    const res = http.post(api + '/translate', JSON.stringify({
      text: 'Good morning', src_lang: 'en', target_lang: 'hi', provider: 'gemini', allow_fallback: false,
    }), {headers, redirects: 0, tags: {name: 'translation'}});
    let result = {};
    try { result = res.json(); } catch { /* Malformed responses count as failures. */ }
    const hit = result?.cache_hit === true;
    errors.add(res.status !== 200 || !result?.translated_text || (__ITER > 0 && !hit));
    if (hit) cached.add(res.timings.duration);
  }
  sleep(1);
}
