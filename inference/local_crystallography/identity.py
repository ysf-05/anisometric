"""Delegate all composition identity checks to the existing frozen Python policy."""

from math import gcd, lcm

from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP, TC, RequestError

from .contracts import StructureError


def composition(formula, property_id):
    if not isinstance(property_id, str) or property_id not in {BANDGAP, TC}:
        raise StructureError('unsupported_property', 'Select an existing scientific property for composition matching.')
    try:
        return validate_formula(formula, property_id)
    except RequestError as exc:
        raise StructureError(exc.code, str(exc)) from None


def hill_formula(metadata):
    # Query formatting only, after authoritative validation. Not a model method.
    parts = metadata['parts']
    denominator = lcm(*(amount.denominator for amount in parts.values()))
    counts = {element: int(amount * denominator) for element, amount in parts.items()}
    divisor = gcd(*counts.values())
    symbols = (['C'] + (['H'] if 'H' in counts else []) + sorted(set(counts) - {'C', 'H'})) if 'C' in counts else sorted(counts)
    if len(symbols) > 8 or any(count // divisor > 1_000_000 for count in counts.values()):
        raise StructureError('unsupported_query', 'This composition exceeds the bounded COD formula-query scope.')
    return ' '.join(element + (str(counts[element] // divisor) if counts[element] // divisor != 1 else '') for element in symbols)


def cod_formula(value, property_id):
    if not isinstance(value, str) or len(value) > 512:
        raise StructureError('unsupported_composition', 'A bounded formula is required in structural metadata.')
    # COD's documented JSON representation wraps Hill notation in "- ... -".
    formula = value.strip().removeprefix('-').removesuffix('-').strip()
    return composition(''.join(formula.split()), property_id)
