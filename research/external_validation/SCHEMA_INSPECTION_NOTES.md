# Schema-inspection clarifications

3 December 2026. The original seeded/identity-only audit plan in b5bc33e remains
byte-exact. These implementation clarifications were made after inspecting the
actual permitted source schema, without model predictions or accuracy-based
selection. They are not retrospective scientific preregistration.

- The archive contains100236 source records with `Unit=ElectronVolt^(1.0)`;
  the publication documents normalization to eV. An initial prototype accepted
  only the shorthand `eV` and marked singleton values unsupported; this parser
  mismatch was corrected and regression-tested. Original source values were
  never altered and the failed preliminary receipt is not published as final.
- Supplied composition floats must use lossless decimal rendering of their parsed
  values. An initial formatting draft limited decimal digits; this was removed
  before final audit. Exact existing canonical precision guards remain enforced.
- Name/count disagreement remains unresolved; missing name formula may use the
  explicitly tagged upstream supplied composition for identity diagnostics only.
  The separate stricter **schema upper bound** requires an originally parseable
  name, positive finite singleton normalized-eV value, source DOI syntax and no
  legacy BandgapDB/direct Zhuo flag. It still includes possible calculated,
  quoted, non-bulk or otherwise unsuitable values: it is not an eligible cohort.
- The older BandgapDB component is Kiselyova et al.2016, not automatically Zhuo2018.
  It is analysed separately, not falsely labelled an exact Zhuo reproduction.
  Every source still needs a primary measurement chain. Source-provided flags
  overlap; observed non-legacy count is92580. The paper's wording reports92437
  extracted records, so the observed archive count is authoritative for this audit.
- The first ten distinct syntactically routable DOI sources in seeded draw order
  are probed, failures retained without replacing a source. Metadata publication
  dates, OA-route status and lexical cues never promote a row to human-confirmed
  measurement or temporal independence. An explicit licensed follow-up is separate
  from the original probe; no automatic retry or success substitution is added.
