# Six published VLT/MUSE non-lens systems: Webb coverage check

**December 7, 2026, 8:30 a.m. PST.** [Lin et al. (2026), ApJS 286:9](https://doi.org/10.3847/1538-4365/ae844d), §4.2 and [Table 3 in the published PDF](https://escholarship.org/content/qt7ch0n7f0/qt7ch0n7f0.pdf#page=32), report six specific strong-lens interpretations ruled out using VLT/MUSE spatially resolved spectroscopy. This is the authors' disposition for the studied features, not a claim that everything in each field is a non-lens. Redshift quality is kept separate from that disposition; in particular one arc has only possible redshift quality.

| Published target | Evidence reported in §4.2 and Table 3 | Calibrated Webb products containing exact target-ID point (CADC) | Dima v1 cutout centers within 60″ of target-ID point |
|---|---|---:|---:|
| `DESI-180.2708-02.3681` | published arc z=0.166 in front of the two named prospective deflectors z=0.385 and 0.39; paper also lists galaxy 3 at z=0.1 | 0 | 0 |
| `DESI-189.9885+12.6693` | two galaxies at z=0.221; arc estimate z=0.219 based on tentative break (Qz=3) | 0 | 0 |
| `DESI-252.2720+02.3993` | both arc and candidate galaxy at z=0.495 (Qz=1) | 0 | 0 |
| `DESI-311.4249-10.6762` | published arc z=0.08 in front of candidate galaxy z=0.108 (Qz=1); Table 3 arc coordinate conflicts with field | 0 | 0 |
| `DESI-333.3655-13.2491` | both arc and candidate galaxy at z=0.111 (Qz=1) | 0 | 0 |
| `DESI-340.2310-00.0123` | published arc z=0.442 and candidate galaxy z=0.441 (Qz=1) | 0 | 0 |

## Coordinate discrepancy held out, not corrected by guess

The [June author revision](https://arxiv.org/html/2509.18078v2#S4.SS2) gives `252.2725°, +2.3995°` for the arc of `DESI-311.4249-10.6762`, duplicating the preceding arc's coordinates. The published PDF changes the arc RA to `311.4249°` but retains `+2.3995°`. These coordinates place the arc 60.2852° and 13.0757° from the target ID, respectively, far outside a 60″ MUSE field. The narrative and the authors' redshift ordering were retained. Both printed coordinate versions were saved and excluded from the positional join; the galaxy and system coordinate were checked as printed. The first system ID differs by 0.0001° in RA between versions; the final ID and the separate galaxy coordinate are both represented in the join.

## Checks and limitations

- Cross-matched the six target-ID positions and fourteen non-conflicting Table 3 component records against all **614,015** SHA-256-pinned [Dima v1 release positions](https://zenodo.org/records/19147582). Zero centers within 1″, 5″, 10″, or 60″ at all 20 queries; nearest separation 30.1531°–59.0934°. Queries include repeated coordinates when the table prints the same component and system center. Exact COSMOS release control recovered at 0″.
- The [CADC CAOM TAP](https://www1.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/doc/tap/?wbdisable=false) returned six valid exact-point responses, all with zero JWST product footprints at calibration level ≥2. COSMOS returned **521** calibrated products, **515** image rows. CADC was checked at the six target-ID positions, not every component or adjacent sky. These are archive footprint rows, not a statement about instrument pixel quality, offset/unreleased coverage, or every observation.
- No image pixels were retrieved and no label was transferred. No changes to the training split or independent test set. Training remains at 10 documented positives, zero verified negatives in the model representation, and zero independently labeled test examples. No fit, scoring, or discovery claim.

[Table transcription and exclusions](lin-muse-webb/positions.json) · [Exact query results and response hashes](lin-muse-webb/receipt.json) · [Release join](lin-muse-webb/check.py) · [CADC query code](lin-muse-webb/cadc.py). This research used the facilities of the Canadian Astronomy Data Centre operated by the National Research Council of Canada with the support of the Canadian Space Agency.
