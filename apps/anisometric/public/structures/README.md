# Independently sourced crystallographic display records

These five CIF files are original downloaded bytes, not generated crystals and
not scientific model inputs. Retrieval/verification: 2 December 2026, using the
University of Granada COD mirror because the primary COD host timed out.

The mirror's COD home page, https://qiserver.ugr.es/cod/#license, states:

> All data in the COD and the database itself are dedicated to the public domain
> and licensed under the CC0 License. Users of the data should acknowledge the
> original authors of the structural data.

CC0: https://creativecommons.org/publicdomain/zero/1.0/
Legal code: https://creativecommons.org/publicdomain/zero/1.0/legalcode

Every original CIF notice is retained. Some records additionally state
scientific-community use with attribution; that condition is met by the
accompanying original reference in both the viewer and generated catalogue.
This is a private scientific design preview, not permission to release the
application, its models or training records. These records are independent of
all restricted prediction artifacts and training measurements.

| COD | Display reference | Verified source and original reference |
| --- | --- | --- |
| 2300450 | ZnO, wurtzite/zincite; 298 K | https://qiserver.ugr.es/cod/2300450.html — Schreyer, Guo, Thirunahari, Gao & Garland (2014), “Simultaneous determination of several crystal structures from powder mixtures: the combination of powder X-ray diffraction, band-target entropy minimization and Rietveld methods”, *J. Appl. Cryst.* 47, 659–667. DOI 10.1107/S1600576714003379. |
| 9008845 | GaAs, zinc blende/sphalerite-type | https://qiserver.ugr.es/cod/9008845.html — Wyckoff (1963), *Crystal Structures*, second edition, vol. 1, 85–237. Measurement conditions not supplied. |
| 1526507 | MgB₂, hexagonal AlB₂-type arrangement | https://qiserver.ugr.es/cod/1526507.html — Jorgensen, Hinks & Short (2001), “Lattice properties of Mg B2 versus temperature and pressure”, *Physical Review B* 63, 224522. Record does not specify measurement temperature/pressure. |
| 9009083 | TiO₂, rutile | https://qiserver.ugr.es/cod/9009083.html — Wyckoff (1963), *Crystal Structures*, second edition, vol. 1, 239–444. Measurement conditions not supplied. |
| 5000223 | TiO₂, anatase at 573.15 K / 300 °C | https://qiserver.ugr.es/cod/5000223.html — Horn, Schwerdtfeger & Meagher (1972), “Refinement of the structure of anatase at several temperatures”, *Zeitschrift für Kristallographie* 136, 273–281. This record is specifically the 300 °C sample. |

The catalogue in `src/viewer/structures.json` records each original CIF SHA-256,
reference, cell parameters, source permissions, qualification and independent
`StructureDisplayState`. The primary COD information-card links are retained,
with retrieval-mirror links separately exposed for availability.

Conversion uses Gemmi 0.7.5 solely as an offline CIF reader and symmetry expander.
It preserves the supplied setting/origin, wraps symmetry-equivalent fractional
sites into a half-open cell and uses the supplied unit-cell metric to form
Cartesian lattice vectors. It does not relax, optimise, predict or infer a
structure. Coordinate rounding in the source is not replaced with ideal values.
Standard uncertainties remain in the original CIF; rendered coordinates use
the reported central values, not an uncertainty visualisation.

Expected occupancy-weighted full-cell counts are checked: Zn₂O₂, Ga₄As₄,
MgB₂, Ti₂O₄ and Ti₄O₈. ZnO, MgB₂ and anatase explicitly provide occupancy 1.
GaAs and rutile omit occupancy; Gemmi applies the CIF dictionary default of 1.
The viewer explicitly distinguishes that default from refined occupancy.
No missing measurement conditions or crystal-system labels are invented.

Reproduce from the retained files without touching the scientific Python env:

```sh
uv run --no-project --with gemmi==0.7.5 python scripts/convert_structures.py
npx prettier --write src/viewer/structures.json
npm test
```

Run these commands from `apps/anisometric`. Only this explicitly selected small
catalogue is bundled. No general retrieval service, runtime COD request or
automatic formula-to-structure assignment is implemented. Brookite is deferred;
no unverified alternative is substituted.

## M8C.3 curated live association

The reviewed five-record catalogue is now used by the unified live application.
`src/integration/curatedStructures.json` explicitly associates both scientific
properties' Python canonical identities with only these record IDs, pinning the
catalogue, canonicalisation-source and trusted serving hashes. Run
`PYTHONPATH=src:secondary:inference .venv/bin/python scripts/verify_milestone8c3_catalogue.py`
from the repository root to verify it. JavaScript performs exact ID lookup only.
This addition does not change the retained CIFs/conversion/catalogue bytes,
create a general resolver, link a record to a training measurement or turn
structure selection into scientific inference. All source qualifications above,
especially the 300 °C anatase condition, remain visible in live use.
