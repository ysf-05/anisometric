import { OperationalEvidence } from "./ReviewEvidence";
import evidence from "../data/evidence.json" with { type: "json" };
import { Notice, SectionHeading, Icon } from "./ui";
import paperUrl from "../../../../output/pdf/BandGapAtlas_Research_Paper.pdf?url";
import supplementUrl from "../../../../output/pdf/BandGapAtlas_Supplementary_Information.pdf?url";
import "./guidance.css";
import "./version.css";
const c = evidence.claims;
export default function Research() {
  return (
    <div className="research page-enter">
      <div className="research-title">
        <p className="eyebrow">RESEARCH / THE STUDY BEHIND ANISOMETRIC</p>
        <h1>
          Evidence, with its
          <br />
          <span className="subtle">boundaries intact.</span>
        </h1>
        <p>
          How accurate are the predictions, when do related materials help, and
          how far can the uncertainty be trusted? Five questions, two material
          properties, reported with their negative results.
        </p>
        <div className="research-links">
          <a
            className="button primary"
            href={paperUrl}
            download="Anisometric_Research_Paper.pdf"
            target="_blank"
            rel="noreferrer"
          >
            <Icon name="book" size={17} />
            Read the paper <span>{evidence.M7.pages[0]} pages</span>
          </a>
          <a
            className="button secondary"
            href={supplementUrl}
            download="Anisometric_Supplementary_Information.pdf"
            target="_blank"
            rel="noreferrer"
          >
            Supplementary information <span>{evidence.M7.pages[1]} pages</span>
          </a>
        </div>
      </div>
      <div className="historical-banner research-version-banner" role="note">
        <div>
          <b>Version 1 results</b> · bandgap-m5-system-v1 and tc-m6-system-v1
          <p>
            Everything in this section, including the paper, describes the
            original Version 1 models. Current predictions come from the Version
            2 models; their evidence appears with each prediction. These
            historical figures are not the accuracy of current predictions.
          </p>
        </div>
      </div>
      <div className="research-source-strip">
        <span>
          <b>{(c.bg_records.value + c.tc_records.value).toLocaleString()}</b>{" "}
          source records
        </span>
        <span>
          <b>{(c.bg_test_n.value + c.tc_test_n.value).toLocaleString()}</b>{" "}
          protected compositions
        </span>
        <span>
          <b>{evidence.M7.models}</b> native models
        </span>
        <span>
          <b>{evidence.M7.tests}</b> reported passing tests
        </span>
      </div>
      <Notice>
        Verified aggregate results from the original study (conducted under the
        working title BandGapAtlas, which the manuscript retains). The study is
        AI-assisted and has not been peer reviewed or prospectively validated,
        and no independent external predictive validation has been performed.
      </Notice>
      <section className="research-accuracy">
        <SectionHeading
          title="Representation is property-dependent"
          eyebrow="PROPERTY PREDICTION"
        />
        <p>
          Chemical descriptors improve the held-out band-gap benchmark. That
          advantage does not reproduce for critical temperature.
        </p>
        <table>
          <thead>
            <tr>
              <th>Protected system holdout</th>
              <th>Magpie-safe MAE</th>
              <th>Fraction MAE</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>Reported band gap</th>
              <td className="mono">{c.bg_base.value.toFixed(4)} eV</td>
              <td className="mono">{c.bg_fractions.value.toFixed(4)} eV</td>
            </tr>
            <tr>
              <th>Conditional reported Tc</th>
              <td className="mono">{c.tc_base.value.toFixed(4)} K</td>
              <td className="mono">{c.tc_fractions.value.toFixed(4)} K</td>
            </tr>
          </tbody>
        </table>
        <p className="micro-copy">
          Separate property holdouts and estimands. Not an optimal-model search
          or evidence of universal descriptor superiority.
        </p>
      </section>
      <OperationalEvidence />
      <div className="research-findings">
        <article>
          <span className="eyebrow">
            CHEMICAL ANALOGY / CONDITIONAL BENEFIT
          </span>
          <h2>
            Related chemistry helps.
            <br />
            It does not always help.
          </h2>
          <p>
            For {c.bg_eligible_n.value} eligible protected band-gap
            compositions, MAE falls from {c.bg_eligible_base.value.toFixed(4)}{" "}
            to {c.bg_eligible_corrected.value.toFixed(4)} eV. Approximately{" "}
            {c.bg_harmed_pct.value.toFixed(0)}% of eligible predictions worsen.
            Sparse availability limits the full-population gain to{" "}
            {c.bg_full_gain.value.toFixed(2)}%.
          </p>
        </article>
        <article>
          <span className="eyebrow">RELIABILITY / KEEP THE PRIMARY NULL</span>
          <h2>
            Useful in context.
            <br />
            Not universally superior.
          </h2>
          <p>
            Ensemble dispersion does not establish superiority over
            predicted-property controls at either primary full-population
            endpoint. The Tc selective-MAE difference is{" "}
            {c.tc_primary_delta.value.toFixed(4)} K, with conditional interval{" "}
            {c.tc_primary_low.value.toFixed(4)} to +
            {c.tc_primary_high.value.toFixed(4)} K. Favourable secondary
            populations remain secondary.
          </p>
        </article>
        <article>
          <span className="eyebrow">
            CONFORMAL / MARGINAL IS NOT INDIVIDUAL
          </span>
          <h2>
            Coverage is one question.
            <br />
            Useful width is another.
          </h2>
          <p>
            Standard nominal-90% band-gap intervals cover{" "}
            {c.bg_coverage_pct.value.toFixed(2)}% of the protected population,
            with mean displayed width {c.bg_width.value.toFixed(4)} eV.
            Operational-window coverage is lower. Calibration cannot be
            transferred to corrected points, ensemble means or Tc.
          </p>
        </article>
        <article>
          <span className="eyebrow">
            RETROSPECTIVE SCREENING / A FINITE POOL
          </span>
          <h2>
            One more reported hit.
            <br />
            Less chemical breadth.
          </h2>
          <p>
            At budget 20, the ensemble-penalised rule selects{" "}
            {c.bg_hits_ensemble.value} reported hits versus{" "}
            {c.bg_hits_classifier.value} for direct classification and{" "}
            {c.bg_hits_point.value} for midpoint ranking. It spans{" "}
            {c.bg_selected_systems.value} chemical systems versus{" "}
            {c.bg_classifier_systems.value} for classification. This is not a
            new-pool precision guarantee or experimental discovery.
          </p>
        </article>
      </div>
      <details className="technical-details">
        <summary>
          <span>Source traceability & access limitations</span>
          <Icon name="plus" size={17} />
        </summary>
        <div className="evidence-sources">
          {(
            [
              "bg_base",
              "tc_base",
              "bg_eligible_corrected",
              "bg_coverage_pct",
              "bg_hits_ensemble",
              "tc_primary_delta",
            ] as const
          ).map((key) => (
            <div key={key}>
              <b>{key}</b>
              <code>{c[key].source}</code>
              <p>
                {c[key].population} · {c[key].status}
              </p>
              <p>{c[key].qualification}</p>
            </div>
          ))}
        </div>
      </details>
      <p className="research-footnote">
        The scientific title remains “Learning Beyond Familiar Chemistry:
        Generalisation, Chemical Analogy and Predictive Reliability in Materials
        Informatics”. Anisometric is a local application identity, not a claim
        to predict anisotropic properties. Authorship metadata, public naming
        clearance, data/model rights and deployment readiness remain subject to
        review.
      </p>
    </div>
  );
}
