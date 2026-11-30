import React from 'react';
import results from './research-results.json';
import SarrSandbox from './SarrSandbox';

const format = (value) => typeof value === 'number' ? value.toFixed(3) : 'Unavailable';

function Curve({ title, x, y, xLabel, yLabel }) {
  const points = x.map((value, index) => `${42 + Number(value) * 246},${153 - Number(y[index]) * 126}`).join(' ');
  return <article>
    <h3>{title}</h3>
    <svg viewBox="0 0 312 181" role="img" aria-label={`${yLabel} by ${xLabel}, both on a 0 to 1 scale`}>
      <path d="M42 27V153H288" fill="none" stroke="currentColor" opacity=".45"/>
      <polyline points={points} fill="none" stroke="var(--research-line, #5976f2)" strokeWidth="3"/>
      <text x="27" y="32" fill="currentColor" fontSize="11">1</text>
      <text x="27" y="156" fill="currentColor" fontSize="11">0</text>
      <text x="285" y="169" fill="currentColor" fontSize="11">1</text>
      <text x="130" y="174" fill="currentColor" fontSize="11">{xLabel}</text>
    </svg>
  </article>;
}

export default function ResearchLab() {
  const { dataset, comparison, training, ablations, translation } = results;
  const selected = results.classical_validation.reduce((best, row) =>
    row.validation_ap > best.validation_ap ? row : best);
  return <section className="panel research-lab" aria-label="Research Lab">
    <h2>English → Hindi quality estimation</h2>
    <p>{dataset.scope === 'licensed_research' ? 'Human direct-assessment labels · IndicQE-APE' : 'Synthetic smoke test'}</p>
    <dl className="research-facts">
      {Object.entries(dataset.partitions).map(([key, count]) => <div key={key}><dt>{key}</dt><dd>{count.toLocaleString()}</dd></div>)}
    </dl>
    <h3>Classical validation</h3>
    <p>Selected {selected.model === 'char_tfidf' ? 'character TF–IDF with logistic regression' : 'structural logistic regression'}.
      AP {format(selected.validation_ap)} at prevalence {format(results.validation_prevalence_ap)}.</p>
    {comparison ? <>
      <h3>Held-out comparison</h3>
      <p>Historical replication on {comparison.n.toLocaleString()} candidates.
        Low-DA prevalence {format(comparison.prevalence)}.</p>
      <table aria-label="Historical QE comparison"><thead><tr><th>Model</th><th>AP</th><th>Brier</th><th>Coverage</th><th>Risk among accepted</th></tr></thead>
        <tbody>{[['Classical', comparison.classical], ['XLM-R', comparison.neural]].map(([name, row]) =>
          <tr key={name}><th scope="row">{name}</th><td>{format(row.ap)}</td><td>{format(row.brier)}</td><td>{format(row.coverage)}</td><td>{format(row.selective_risk)}</td></tr>)}</tbody>
      </table>
      <p>Paired ΔAP {format(comparison.delta_ap)} · 95% interval {comparison.paired_bootstrap.interval_95?.map(format).join(' to ') || 'unavailable'}.</p>
      <div className="research-charts">
        <Curve title="XLM-R risk–coverage" x={comparison.neural.risk_coverage.coverage} y={comparison.neural.risk_coverage.risk} xLabel="Coverage" yLabel="Observed risk"/>
        <Curve title="XLM-R reliability" x={comparison.neural.reliability_bins.map(bin => bin.mean_risk)}
          y={comparison.neural.reliability_bins.map(bin => bin.poor_fraction)} xLabel="Predicted risk" yLabel="Observed risk"/>
      </div>
    </> : <p>Held-out comparison awaiting a completed run.</p>}
    {training && <p>Validation AP by epoch: {training.history.map(item => format(item.validation_ap)).join(', ')}.
      Peak GPU allocation {(training.peak_cuda_bytes / 2 ** 30).toFixed(2)} GiB.</p>}
    {ablations && <p>Uncalibrated Brier {format(ablations.uncalibrated_brier)} · frozen encoder AP {format(ablations.frozen_encoder_ap)}.</p>}
    <h3>Translation and routing</h3>
    {translation ? <p>{translation.model} · {translation.n} reference pairs · BLEU {format(translation.bleu)} ·
        chrF++ {format(translation.chrf_pp)} · p50 {format(translation.p50_ms)} ms ·
        p95 {format(translation.p95_ms)} ms · p99 {format(translation.p99_ms)} ms</p>
      : <p>Reference-based translation benchmark unavailable.</p>}
    <p>Routing evaluation awaits source-matched light and strong candidates with human ratings. Experimental model promotion is disabled.</p>
    <SarrSandbox/>
    <p><a href="https://huggingface.co/datasets/surrey-nlp/IndicQE-APE">Dataset card</a>
      {' · '}<a href="https://huggingface.co/FacebookAI/xlm-roberta-base">Base model card</a></p>
  </section>;
}
