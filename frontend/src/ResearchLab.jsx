import React from 'react';
import results from './research-results.json';
import flores from './flores-results.json';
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

function FloresEvidence() {
  const { baselines, routing, live } = flores;
  const policyNames = {
    always_marian: 'Always Marian',
    always_nllb: 'Always NLLB',
    matched_random_expectation: 'Matched random (expected)',
    matched_length: 'Matched source length',
    matched_no_uncertainty: 'Matched score without dispersion',
    development_frozen: 'Frozen cascade',
    matched_reference_oracle: 'Reference oracle (analysis only)',
  };
  return <section className="research-evidence" aria-labelledby="flores-evidence-heading">
    <h3 id="flores-evidence-heading">FLORES-200 translation benchmark</h3>
    <p>Local held-out reference scores. Batch p95 and throughput describe batched GPU inference.</p>
    <div className="research-table-scroll">
      <table aria-label="FLORES-200 baselines">
        <thead><tr><th>Model</th><th>Direction</th><th>Examples</th><th>BLEU</th><th>chrF++</th><th>Batch size</th>
          <th>Batch p95 (ms)</th><th>Examples/s</th></tr></thead>
        <tbody>{baselines.map(row => <tr key={`${row.alias}:${row.direction}`}>
          <th scope="row">{row.alias === 'nllb' ? 'NLLB' : 'Marian'}</th>
          <td>{row.direction.replace('-', ' → ')}</td><td>{row.examples.toLocaleString('en-US')}</td>
          <td>{format(row.bleu)}</td><td>{format(row.chrf_pp)}</td><td>{row.batch_size}</td>
          <td>{format(row.p95_batch_ms)}</td><td>{format(row.examples_per_second)}</td>
        </tr>)}</tbody>
      </table>
    </div>
    {routing && <>
      <h3>English → Hindi routing replay</h3>
      <p>{routing.examples.toLocaleString('en-US')} paired inputs. The target is a five-point chrF++ gain from NLLB.
        The model-call counts include both models on escalated inputs.</p>
      <div className="research-table-scroll">
        <table aria-label="FLORES-200 routing comparison">
          <thead><tr><th>Policy</th><th>Segment chrF++</th><th>NLLB fraction</th><th>Calls / input</th>
            <th>Difference vs. random (95% interval)</th></tr></thead>
          <tbody>{Object.entries(policyNames).map(([key, name]) => {
            const row = routing.policies[key];
            return <tr key={key}><th scope="row">{name}</th><td>{format(row.mean_segment_chrf_pp)}</td>
              <td>{format(row.escalation_fraction)}</td><td>{format(row.model_calls_per_input)}</td>
              <td>{row.delta_95_document_bootstrap
                ? `${format(row.delta_vs_matched_random)} (${row.delta_95_document_bootstrap.map(format).join(' to ')})`
                : 'Reference policy'}</td>
            </tr>;
          })}</tbody>
        </table>
      </div>
      <div className="research-charts">
        <Curve title="Escalation calibration" x={routing.reliability.map(row => row.mean_probability)}
          y={routing.reliability.map(row => row.observed_fraction)} xLabel="Predicted probability" yLabel="Observed benefit"/>
        <Curve title="Escalation risk–coverage" x={routing.risk_coverage.map(row => row.coverage)}
          y={routing.risk_coverage.map(row => row.observed_useful_escalation_rate_among_accepted)}
          xLabel="Marian coverage" yLabel="Observed useful escalation"/>
      </div>
    </>}
    {live && <>
      <h3>Measured sequential latency</h3>
      <p>{live.rows} English → Hindi inputs per policy on a warm local {live.gpu}.</p>
      <div className="research-table-scroll">
        <table aria-label="FLORES-200 sequential inference">
          <thead><tr><th>Policy</th><th>Segment chrF++</th><th>P50 (ms)</th><th>P95 (ms)</th></tr></thead>
          <tbody>{Object.entries(live.policies).map(([key, row]) => <tr key={key}>
            <th scope="row">{policyNames[key] || 'Frozen cascade'}</th>
            <td>{format(row.mean_chrf_pp)}</td><td>{format(row.p50_p95_ms[0])}</td>
            <td>{format(row.p50_p95_ms[1])}</td>
          </tr>)}</tbody>
        </table>
      </div>
    </>}
  </section>;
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
    <FloresEvidence/>
    <SarrSandbox/>
    <p><a href="https://huggingface.co/datasets/surrey-nlp/IndicQE-APE">Dataset card</a>
      {' · '}<a href="https://huggingface.co/FacebookAI/xlm-roberta-base">Base model card</a></p>
  </section>;
}
