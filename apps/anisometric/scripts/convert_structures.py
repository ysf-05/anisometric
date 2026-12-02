"""Display-only conversion of five reviewed COD records; no prediction inputs."""

import hashlib
import json
from pathlib import Path

import gemmi

ROOT = Path(__file__).resolve().parents[1]
RECORDS = [
    ("2300450", "ZnO", "Wurtzite", {"Zn": 2, "O": 2},
     "Powder-mixture refinement; 298 K. Not linked to a training measurement."),
    ("9008845", "GaAs", "Zinc blende", {"Ga": 4, "As": 4},
     "Wyckoff compilation; temperature not supplied. Not linked to a training measurement."),
    ("1526507", "MgB2", "AlB₂-type", {"Mg": 1, "B": 2},
     "Temperature/pressure study; this COD record does not supply measurement conditions."),
    ("9009083", "TiO2", "Rutile", {"Ti": 2, "O": 4},
     "Wyckoff compilation; temperature not supplied. Independent of the anatase sample."),
    ("5000223", "TiO2", "Anatase", {"Ti": 4, "O": 8},
     "Measured at 573.15 K (300 °C); not a room-temperature counterpart to the rutile record."),
]


def convert():
    records = []
    for code, formula, phase, expected, qualification in RECORDS:
        path = ROOT / "public" / "structures" / "cod" / f"{code}.cif"
        block = gemmi.cif.read_file(str(path)).sole_block()
        structure = gemmi.make_small_structure_from_block(block)
        sites = [
            {
                "elementLabel": site.element.name,
                "fractionalPosition": [round(v % 1, 9) for v in site.fract],
                "occupancy": site.occ,
            }
            for site in structure.get_all_unit_cell_sites()
        ]
        actual = {}
        for site in sites:
            symbol = site["elementLabel"]
            actual[symbol] = actual.get(symbol, 0) + site["occupancy"]
        assert actual == expected, (code, actual, expected)
        assert all(site["occupancy"] == 1 for site in sites)
        cell = structure.cell
        vectors = [
            list(cell.orthogonalize(gemmi.Fractional(*v)))
            for v in [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        ]

        def value(tag):
            raw = block.find_value(tag)
            return gemmi.cif.as_string(raw).strip() if raw else None

        authors = "; ".join(gemmi.cif.as_string(x) for x in block.find_values("_publ_author_name"))
        reference = (
            f"{authors} ({value('_journal_year')}). {value('_publ_section_title')} "
            f"{value('_journal_name_full')}, {value('_journal_volume')}, "
            f"{value('_journal_page_first')}–{value('_journal_page_last')}."
        )
        group = value("_space_group_name_H-M_alt") or value("_symmetry_space_group_name_H-M")
        records.append({
            "id": code,
            "phase": phase,
            "spaceGroup": group,
            "crystalSystem": value("_space_group_crystal_system") or value("_symmetry_cell_setting"),
            "cellParameters": [cell.a, cell.b, cell.c, cell.alpha, cell.beta, cell.gamma],
            "qualification": qualification,
            "occupancyNote": (
                "Full occupancy supplied explicitly in the CIF."
                if block.find_values("_atom_site_occupancy")
                else "Occupancy omitted in the CIF; 1 is the CIF dictionary default, not a refined value."
            ),
            "sourceSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "retrievedFrom": f"https://qiserver.ugr.es/cod/{code}.cif",
            "reference": reference,
            "state": {
                "status": "available",
                "displayOnly": True,
                "relationshipToPrediction": "not_model_input_or_predicted_structure",
                "source": {
                    "title": f"COD {code}",
                    "reference": f"https://www.crystallography.net/cod/{code}.html",
                    "attribution": reference,
                    "localUsePermission": (
                        "COD public-domain / CC0 dedication; original CIF notice retained. "
                        "Scientific-community reuse with attribution where stated in the record."
                    ),
                },
                "formulaLabel": formula,
                "cellVectorsAngstrom": [[round(v, 12) for v in vector] for vector in vectors],
                "sites": sites,
            },
        })
    destination = ROOT / "src" / "viewer" / "structures.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    print(f"Converted {len(records)} sourced structures; occupancy-weighted cell counts verified.")


if __name__ == "__main__":
    assert gemmi.__version__ == "0.7.5"
    convert()
