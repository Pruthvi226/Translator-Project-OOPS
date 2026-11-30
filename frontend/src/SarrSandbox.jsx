import React, { useState } from 'react';
import artifacts from './sarr-results.json';

const format = (value, digits = 3) => Number.isFinite(value) ? value.toFixed(digits) : 'Unavailable';
const percent = (value) => Number.isFinite(value) ? `${(100 * value).toFixed(1)}%` : 'Unavailable';
const policyNames = {
  always_marian: 'Always Marian', always_nllb: 'Always NLLB',
  random_rate_matched: 'Random, matched rate', classical_qe_routing: 'Classical QE escalation',
  fixed_surcharge_routing: 'Escalation with fixed surcharge', recheck_and_abstain: 'Recheck and abstain',
  oracle_quality_ceiling: 'Oracle quality ceiling',
};

export default function SarrSandbox() {
  const { experiment, routing } = artifacts;
  const scenarios = Object.keys(experiment.controlled_prior_scenarios);
  const [prevalence, setPrevalence] = useState(scenarios[0]);
  const [budget, setBudget] = useState('0.1');
  const [policy, setPolicy] = useState('classical_qe_routing');
  const shift = experiment.controlled_prior_scenarios[prevalence];
  const selective = experiment.selective[budget];
  const route = routing.policies[policy];

  return <section aria-labelledby="sarr-heading">
    <h3 id="sarr-heading">SARR research sandbox</h3>
    <p>Explore recorded experiments. The sandbox does not run a translation model or assess your text.</p>
    <div className="research-charts">
      <article>
        <h4>Simulated label prevalence shift</h4>
        <label htmlFor="sarr-prevalence">Target low-DA prevalence</label>
        <select id="sarr-prevalence" value={prevalence} onChange={(event) => setPrevalence(event.target.value)}>
          {scenarios.map((value) => <option key={value} value={value}>{percent(Number(value))}</option>)}
        </select>
        <dl className="research-facts">
          <div><dt>Shift alarms</dt><dd>{percent(shift.alarm)}</dd></div>
          <div><dt>Uncorrected Brier</dt><dd>{format(shift.uncorrected_brier)}</dd></div>
          <div><dt>BBSE policy Brier</dt><dd>{format(shift.bbse_brier)}</dd></div>
          <div><dt>BBSE estimates available</dt><dd>{percent(shift.bbse_available)}</dd></div>
        </dl>
        <p>Exploratory resampling of human-rated development data. A probability shift alarm does not identify its cause.</p>
      </article>
      <article>
        <h4>Selective prediction</h4>
        <label htmlFor="sarr-budget">Risk budget</label>
        <select id="sarr-budget" value={budget} onChange={(event) => setBudget(event.target.value)}>
          {Object.keys(experiment.selective).map((value) =>
            <option key={value} value={value}>{percent(Number(value))}</option>)}
        </select>
        <dl className="research-facts">
          <div><dt>Coverage</dt><dd>{percent(selective.coverage)}</dd></div>
          <div><dt>Observed low-DA fraction</dt><dd>{percent(selective.risk)}</dd></div>
        </dl>
        {!selective.accepted && <p>This policy abstained on all evaluation candidates.</p>}
      </article>
      <article>
        <h4>Matched routing replay</h4>
        <label htmlFor="sarr-policy">Routing policy</label>
        <select id="sarr-policy" value={policy} onChange={(event) => setPolicy(event.target.value)}>
          {Object.keys(routing.policies).map((key) =>
            <option key={key} value={key}>{policyNames[key]}</option>)}
        </select>
        <dl className="research-facts">
          <div><dt>Mean segment chrF++</dt><dd>{format(route.mean_chrf_pp, 2)}</dd></div>
          <div><dt>Coverage</dt><dd>{percent(route.coverage)}</dd></div>
          <div><dt>Generation p95</dt><dd>{Number.isFinite(route.p50_p95_p99_ms?.[1]) ?
            `${format(route.p50_p95_p99_ms[1], 0)} ms` : 'Unavailable'}</dd></div>
        </dl>
        <p>Automatic reference metric on {routing.n} matched translations. Human routing evaluation is pending.</p>
      </article>
    </div>
    <h4>Fusion on the development evaluation split</h4>
    <div className="research-table-scroll">
      <table aria-label="SARR fusion results"><thead><tr><th>Model</th><th>AP</th><th>Brier</th></tr></thead>
        <tbody>{[['Classical', 'classical'], ['XLM-R', 'neural'], ['Equal mixture', 'equal'],
          ['Logistic stack', 'stack'], ['Calibrated gate', 'calibrated_gate']].map(([label, key]) => (
          <tr key={key}><th scope="row">{label}</th><td>{format(experiment.fusion[key].ap)}</td>
            <td>{format(experiment.fusion[key].brier)}</td></tr>
        ))}</tbody>
      </table>
    </div>
    <p><a href="https://github.com/Pruthvi226/Translator-Project-OOPS/tree/research/applied-science-upgrade/docs/research/results">Aggregate artifacts and revisions</a></p>
  </section>;
}
