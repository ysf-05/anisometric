"""Typed application boundary; future API transports delegate scientific work here."""

from .engine import Engine
from .schemas import PredictionRequest, PredictionResponse, RankingRequest, RequestError
from .visualisation import projection_data


class ScientificService:
    def __init__(self, engine: Engine):
        self.engine = engine

    @staticmethod
    def _fields(request, required, optional):
        if not isinstance(request, dict) or not required <= set(request) or set(request) - required - optional:
            raise RequestError('request_schema', 'Request fields do not match the versioned application contract.')

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        self._fields(request, {'property_id', 'candidates'}, {'model_version', 'requested_outputs', 'interval_level'})
        return self.engine.predict(**request)

    def rank(self, request: RankingRequest) -> dict:
        self._fields(request, {'property_id', 'candidates', 'target_range', 'budget'}, {'strategy', 'model_version'})
        return self.engine.rank(**request)

    def compare(self, request: dict) -> dict:
        self._fields(request, {'property_id', 'candidates', 'target_range', 'budget'}, {'strategies', 'model_version'})
        values = dict(request)
        self.engine.bundle.property(values['property_id'], values.pop('model_version', None))
        return self.engine.compare(**values)

    def project(self, request: PredictionRequest) -> dict:
        self._fields(request, {'property_id', 'candidates'}, {'model_version'})
        return projection_data(self.engine.predict(**request, requested_outputs=['base', 'ensemble', 'projection']))

    def network(self, request: PredictionRequest) -> PredictionResponse:
        self._fields(request, {'property_id', 'candidates'}, {'model_version'})
        return self.engine.predict(**request, requested_outputs=['base', 'network'])

    def registry(self) -> dict:
        return self.engine.registry()

    def evidence(self, table: str | None = None) -> dict:
        return self.engine.evidence(table)


class ScientificServiceV2(ScientificService):
    """Version 2 boundary (schema 2.0.0) for the trusted serving bundle; same transport routes."""

    schema_version = '2.0.0'

    def predict(self, request):
        self._fields(request, {'property_id', 'candidates'}, {'model_version', 'requested_outputs', 'interval_level'})
        return self.engine.predict(**request)

    def rank(self, request):
        self._fields(request, {'property_id', 'candidates', 'target_range', 'budget'}, {'strategy', 'model_version', 'interval_level'})
        return self.engine.rank(**request)

    def compare(self, request):
        self._fields(request, {'property_id', 'candidates', 'target_range', 'budget'}, {'strategies', 'model_version', 'interval_level'})
        values = dict(request)
        self.engine.property(values['property_id'], values.pop('model_version', None))
        return self.engine.compare(**values)

    def project(self, request):
        self._fields(request, {'property_id', 'candidates'}, {'model_version'})
        return self.engine.projection(self.engine.predict(**request, requested_outputs=['base', 'projection']))

    def network(self, request):
        self._fields(request, {'property_id', 'candidates'}, {'model_version'})
        return self.engine.predict(**request, requested_outputs=['base', 'network'])

    def evidence(self, table=None):
        raise RequestError('not_found', 'Version 2 research evidence is described in the registry; Version 1 evidence stays with Version 1.')
