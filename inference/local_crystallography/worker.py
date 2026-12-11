"""Bounded Gemmi subprocess. Reads only supplied CIF bytes; no network or files."""

import base64
import json
import math
import re
import sys
from collections import Counter

from .contracts import CONVERSION, MAX_CIF, MAX_RECORD_JSON, StructureError, encoded


def convert(raw):
    import gemmi
    if gemmi.__version__ != '0.7.5':
        raise StructureError('parser_version', 'The pinned Gemmi 0.7.5 parser is required.', 503)
    if not 0 < len(raw) <= MAX_CIF or b'\x00' in raw or raw.startswith((b'\x1f\x8b', b'PK')):
        raise StructureError('cif_size_or_format', 'Supply one uncompressed, bounded text CIF (maximum 1,000,000 bytes).')
    if raw.lstrip().startswith(b'#\\#CIF_2.0'):
        raise StructureError('unsupported_representation', 'This parser supports bounded CIF 1.1 small-structure input, not CIF 2.0.')
    try:
        document = gemmi.cif.read_string(raw.decode('utf-8-sig'), check_level=2)
    except (ValueError, RuntimeError, UnicodeError):
        raise StructureError('invalid_cif', 'Gemmi could not parse a strict UTF-8 CIF; no replacement was generated.') from None
    if len(document) != 1:
        raise StructureError('unsupported_blocks', 'Select a single structural data block; multi-block CIFs are unsupported.')
    block = document.sole_block()
    if any(item.frame is not None for item in block):
        raise StructureError('unsupported_frames', 'CIF save frames are outside this ordered inorganic/small-molecule display scope.')
    if any(tag.lower().startswith(('_atom_site.', '_space_group_ssg', '_cell_modulation', '_atom_site_modulation')) for item in block for tag in ([item.pair[0]] if item.pair else list(item.loop.tags) if item.loop else [])):
        raise StructureError('unsupported_representation', 'Macromolecular mmCIF and modulated/superspace structures are unsupported.')

    def text(tag):
        value = block.find_value(tag)
        if not value or gemmi.cif.is_null(value):
            return None
        result = gemmi.cif.as_string(value).strip()
        return result[:4000] or None

    if any(len(list(block.find_values(tag))) > 192 for tag in ['_space_group_symop_operation_xyz', '_symmetry_equiv_pos_as_xyz']):
        raise StructureError('structure_limit', 'Explicit symmetry exceeds the 192-operation bound.')
    for coordinate in ['_atom_site_fract_x', '_atom_site_fract_y', '_atom_site_fract_z']:
        values = list(block.find_values(coordinate))
        if not values or len(values) > 128 or any(not math.isfinite(gemmi.cif.as_number(value)) or abs(gemmi.cif.as_number(value)) > 10_000 for value in values):
            raise StructureError('invalid_coordinates', 'Require 1–128 finite, explicitly supplied fractional sites; Cartesian-only/missing coordinates are unsupported.')
    for tag in ['_atom_site_disorder_group', '_atom_site_disorder_assembly']:
        if any(value not in {'.', '0'} for value in block.find_values(tag)):
            raise StructureError('unsupported_disorder', 'Disordered or unknown disorder groups/assemblies are unsupported; sites were not idealised.')
    occupancy = list(block.find_values('_atom_site_occupancy'))
    if any(not math.isfinite(gemmi.cif.as_number(v)) or abs(gemmi.cif.as_number(v) - 1.) > 1e-12 for v in occupancy):
        raise StructureError('unsupported_occupancy', 'Only ordered full-occupancy sites are supported; partial, zero or unknown occupancies are not replaced with 1.')
    for tag in ['_cell_length_a', '_cell_length_b', '_cell_length_c', '_cell_angle_alpha', '_cell_angle_beta', '_cell_angle_gamma']:
        value = block.find_value(tag)
        if not value or not math.isfinite(gemmi.cif.as_number(value)):
            raise StructureError('invalid_cell', 'All six finite cell parameters must be explicitly supplied; missing values are not inferred.')
    if not any(block.find_value(tag) for tag in ['_space_group_name_H-M_alt', '_symmetry_space_group_name_H-M', '_space_group_name_Hall', '_symmetry_space_group_name_Hall', '_space_group_IT_number', '_symmetry_Int_Tables_number']) and not any(list(block.find_values(tag)) for tag in ['_space_group_symop_operation_xyz', '_symmetry_equiv_pos_as_xyz']):
        raise StructureError('unsupported_symmetry', 'No explicit space group/symmetry is supplied; P1 is not assumed.')
    try:
        structure = gemmi.make_small_structure_from_block(block)
    except (ValueError, RuntimeError):
        raise StructureError('invalid_structure', 'The CIF could not be interpreted as a supported crystallographic structure.') from None
    cell = structure.cell
    parameters = [cell.a, cell.b, cell.c, cell.alpha, cell.beta, cell.gamma]
    if any(not math.isfinite(v) for v in parameters) or any(not .01 <= v <= 1000 for v in parameters[:3]) or any(not 1 <= v <= 179 for v in parameters[3:]) or not 1e-3 < cell.volume < 1e9:
        raise StructureError('invalid_cell', 'Cell lengths, angles or volume are missing, degenerate or outside local display bounds.')
    group = structure.spacegroup
    if group is None:
        raise StructureError('unsupported_symmetry', 'An unambiguous supplied supported space group/symmetry is required; P1 is not assumed.')
    for tag in ['_space_group_name_H-M_alt', '_symmetry_space_group_name_H-M']:
        name = text(tag)
        if name:
            named = gemmi.find_spacegroup_by_name(name)
            if named is None or named.number != group.number or (':' in name and named.operations() != group.operations()):
                raise StructureError('inconsistent_symmetry', 'Supplied space-group names/setting and operations disagree.')
    for tag in ['_space_group_IT_number', '_symmetry_Int_Tables_number']:
        number = text(tag)
        if number and (not number.isdigit() or int(number) != group.number):
            raise StructureError('inconsistent_symmetry', 'Supplied space-group number and operations disagree.')
    for tag in ['_space_group_name_Hall', '_symmetry_space_group_name_Hall']:
        hall = text(tag)
        if hall:
            try:
                if gemmi.symops_from_hall(hall) != group.operations():
                    raise StructureError('inconsistent_symmetry', 'Supplied Hall setting and operations disagree.')
            except RuntimeError:
                raise StructureError('unsupported_symmetry', 'The supplied Hall setting is unsupported.') from None
    if not cell.is_compatible_with_spacegroup(group):
        raise StructureError('incompatible_cell_symmetry', 'Supplied cell metric and space group are inconsistent; the cell was not idealised.')
    operations = group.operations()
    if structure.symops:
        try:
            supplied = gemmi.GroupOps([gemmi.Op(value) for value in structure.symops])
            if supplied != operations:
                raise StructureError('inconsistent_symmetry', 'Explicit symmetry operations and named space-group setting disagree.')
        except (ValueError, RuntimeError):
            raise StructureError('unsupported_symmetry', 'Explicit symmetry operations are invalid or unsupported.') from None
    if not structure.sites or len(operations) > 192 or len(structure.sites) * len(operations) > 512:
        raise StructureError('structure_limit', 'The bounded symmetry-expansion upper limit is 512 sites (at most 192 operations).')
    inferred_elements = not list(block.find_values('_atom_site_type_symbol'))
    for site in structure.sites:
        if not 1 <= site.element.atomic_number <= 118 or site.disorder_group or not math.isfinite(site.occ) or abs(site.occ - 1.) > 1e-12:
            raise StructureError('unsupported_sites', 'Unknown elements, disordered or non-full occupancies are unsupported.')
        if inferred_elements and not re.fullmatch(r'[A-Z][a-z]?\d*', site.label):
            raise StructureError('ambiguous_element', 'When type symbols are absent, only unambiguous supplied element/site labels are supported.')
    sites = [{'elementLabel': site.element.name, 'fractionalPosition': [round(v % 1, 9) for v in site.fract], 'occupancy': site.occ} for site in structure.get_all_unit_cell_sites()]
    if not 1 <= len(sites) <= 512:
        raise StructureError('structure_limit', 'Expanded cell exceeds the 512-site viewer limit.')
    seen = set()
    for site in sites:
        position = tuple(site['fractionalPosition'])
        if position in seen:
            raise StructureError('overlapping_sites', 'Overlapping supplied sites or mixed occupancies are unsupported; no site was removed.')
        seen.add(position)
    counts = Counter(site['elementLabel'] for site in sites)
    vectors = [[round(v, 12) for v in cell.orthogonalize(gemmi.Fractional(*axis))] for axis in [(1, 0, 0), (0, 1, 0), (0, 0, 1)]]
    authors = [gemmi.cif.as_string(value).strip()[:500] for value in list(block.find_values('_publ_author_name'))[:32]]
    reference_parts = ['; '.join(authors), text('_journal_year'), text('_publ_section_title'), text('_journal_name_full'), text('_journal_volume'), text('_journal_page_first'), text('_journal_page_last')]
    conditions = [{'tag': tag, 'value': value, 'units': units if units != 'K' or re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:\(\d+\))?', value) else 'as reported (temperature text)'} for tag, units in [('_diffrn_ambient_temperature', 'K'), ('_cell_measurement_temperature', 'K'), ('_diffrn_ambient_pressure', 'as supplied in CIF'), ('_cell_measurement_pressure', 'as supplied in CIF')] if (value := text(tag)) is not None]
    qualifications = ['Independent display structure, not a model input/predicted structure or an assignment to the original training measurement.', 'No stability, synthesis feasibility, structure-specific property, bonding or coordination is inferred.', 'Gemmi 0.7.5 expands supplied symmetry using its special-position handling; central CIF coordinates are wrapped to a half-open cell, not relaxed or re-refined.', 'Only ordered full-occupancy structures are supported.', 'Display metadata is bounded; full original references, coordinate uncertainties, displacement parameters and notices remain in the original CIF.']
    qualifications.append('Full occupancy supplied explicitly.' if occupancy else 'Occupancy column omitted; 1 is the CIF dictionary default, not a refined result.')
    if inferred_elements:
        qualifications.append('Type-symbol column omitted; Gemmi reads elements from the unambiguous supplied site labels.')
    formula = text('_chemical_formula_sum')
    if formula is None:
        qualifications.append('No formula_sum supplied; composition is checked from expanded full-occupancy sites.')
    result = {'conversion_version': CONVERSION, 'source_cod_id': text('_cod_database_code'), 'declared_formula': formula, 'cell_formula': ''.join(f'{element}{count}' for element, count in sorted(counts.items())), 'formula_label': formula or ''.join(f'{e}{n if n != 1 else ""}' for e, n in sorted(counts.items())), 'cell_vectors': vectors, 'sites': sites,
              'metadata': {'name': (text('_chemical_name_mineral') or text('_chemical_name_common') or text('_chemical_name_systematic') or '')[:160] or None, 'space_group': group.xhm(), 'cell_parameters': parameters, 'reference': '. '.join(value for value in reference_parts if value)[:4000] or None, 'doi': text('_journal_paper_doi'), 'conditions': conditions, 'qualifications': qualifications}}
    if len(encoded(result)) > MAX_RECORD_JSON:
        raise StructureError('structure_limit', 'Converted structural metadata exceeds the bounded display response.')
    return result


def main():
    try:
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
        except (ImportError, ValueError, OSError):
            pass  # Parent timeout/byte/site bounds also apply on other platforms.
        message = json.loads(sys.stdin.buffer.read(1_400_100))
        raw = base64.b64decode(message['cif_base64'], validate=True)
        result = {'ok': True, 'value': convert(raw)}
    except StructureError as exc:
        result = {'ok': False, 'error': exc.as_dict()['error']}
    except Exception:
        result = {'ok': False, 'error': {'code': 'invalid_cif', 'message': 'Unsupported or invalid structural input; parser diagnostics/paths are not exposed.'}}
    sys.stdout.buffer.write(encoded(result))


if __name__ == '__main__':
    main()
