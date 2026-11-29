"""Transport-independent request and response types; schema version is part of every response."""

from dataclasses import dataclass
from typing import Literal, NotRequired, TypedDict

SCHEMA_VERSION = '1.0.0'
BANDGAP = 'experimental_bandgap_eV'
TC = 'critical_temperature_K'
PROPERTY_IDS = (BANDGAP, TC)
OUTPUTS = ('base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals', 'adaptive_intervals', 'classifiers', 'support', 'projection', 'network')
DEFAULT_OUTPUTS = ('base', 'ensemble', 'error_scale', 'analogue', 'intervals', 'support', 'projection')


class Candidate(TypedDict):
    formula: str
    user_id: NotRequired[str]


class Issue(TypedDict):
    code: str
    message: str


class PredictionRequest(TypedDict):
    property_id: str
    candidates: list[Candidate]
    model_version: NotRequired[str]
    requested_outputs: NotRequired[list[str]]
    interval_level: NotRequired[float]


class PredictionResponse(TypedDict):
    schema_version: str
    engine_version: str
    mode: Literal['live', 'synthetic_fixture']
    property_id: str
    model_version: str
    units: str
    target_estimand: str
    requested_outputs: list[str]
    results: list[dict]
    summary: dict
    provenance: dict


class RankingRequest(TypedDict):
    property_id: str
    candidates: list[Candidate]
    target_range: list[float]
    budget: int
    strategy: NotRequired[str]
    model_version: NotRequired[str]


class ComparisonRequest(TypedDict):
    property_id: str
    candidates: list[Candidate]
    target_range: list[float]
    budget: int
    strategies: NotRequired[list[str]]
    model_version: NotRequired[str]


@dataclass(frozen=True)
class Limits:
    max_candidates: int = 1000
    max_formula_chars: int = 2000
    max_nesting: int = 20
    max_user_id_chars: int = 128
    max_csv_bytes: int = 2_000_000
    distance_chunk_size: int = 64


class RequestError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

    def as_dict(self):
        return {'schema_version': SCHEMA_VERSION, 'error': {'code': self.code, 'message': str(self)}}
