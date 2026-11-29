"""Application-readable research aggregates from immutable saved tables, with source hashes."""

from pathlib import Path

import pandas as pd
from bandgap_engine.artifacts import sha, write_json

ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    'bandgap_accuracy': ('results/milestone5/metrics.csv', 'eV', 'protected_common_system_holdout'),
    'bandgap_analogy': ('results/milestone5/paired.csv', 'eV', 'protected_eligible_and_full'),
    'bandgap_reliability': ('results/milestone5/reliability_correlations.csv', 'dimensionless', 'protected_primary_and_secondary'),
    'bandgap_risk_coverage': ('results/milestone5/risk_coverage.csv', 'eV', 'protected_primary_and_secondary'),
    'bandgap_conformal': ('results/milestone5/conformal.csv', 'coverage_and_eV', 'protected_primary_standard_and_secondary_adaptive'),
    'bandgap_screening': ('results/milestone5/screening.csv', 'counts_and_ratios', 'retrospective_finite_pool'),
    'generalisation_development': ('results/milestone3/metrics.csv', 'eV', 'exploratory_development'),
    'tc_accuracy': ('results/superconductivity/metrics.csv', 'K', 'protected_system_holdout'),
    'tc_reliability': ('results/superconductivity/correlations.csv', 'dimensionless', 'protected_primary_and_secondary'),
    'tc_risk_coverage': ('results/superconductivity/risk_coverage.csv', 'K', 'protected_primary_and_secondary'),
    'tc_selective_contrasts': ('results/superconductivity/selective_comparisons.csv', 'K', 'protected_primary_and_secondary'),
    'cross_property': ('results/superconductivity/cross_property_prediction.csv', 'property_specific', 'protected_distinct_properties'),
}


def build():
    tables = {}
    for key, (name, units, population) in TABLES.items():
        frame = pd.read_csv(ROOT / name)
        assert not {'sample_id', 'canonical_id', 'original_formula', 'gap_eV', 'Tc_K'} & set(frame)
        tables[key] = {'source': name, 'source_sha256': sha(ROOT / name), 'units': units, 'population': population,
                       'records': frame.astype(object).where(pd.notna(frame), None).to_dict('records')}
    response = {'schema_version': '1.0.0', 'mode': 'saved_research_evidence', 'tables': tables,
                'warning': 'Primary/secondary and exploratory/protected status belong to each saved table row; overlapping workflows are not independent replications.',
                'source_code_revision': '4864c052db897ba8e40fcbef760921b7c6b2951b'}
    write_json(ROOT / 'results/milestone7/research_evidence.json', response)
    return response


if __name__ == '__main__':
    build()
