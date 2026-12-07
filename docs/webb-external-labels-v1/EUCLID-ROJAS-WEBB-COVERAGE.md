# Webb coverage for six individually documented Euclid Q1 rejections

[Rojas et al., A&A 711 A27, Table A.2 and §5](https://www.utupub.fi/bitstreams/ec7734bd-98d0-4b14-8581-1b1ec55033cd/download#page=19) distinguish cases where a model fit succeeded but the authors did not consider the system a strong lens (`Y/N`) from failures to fit and from unmodelled systems. The six `Y/N` rows below match [the earlier consortium copy](https://pubs.euclid-ec.org/public/coordinated_release/rojas_etal.pdf#page=10) exactly in identifiers, printed coordinates, foreground redshift, velocity dispersion, and score. For J180152.75+655455.5, §4.2 additionally reports two spectroscopic redshifts, about 0.36 and 0.48, supporting the paper's interpretation for that system. This is not a new adjudication by Gravscope.

## Released model inputs: 0 of 6

Compared the printed coordinates of all six to all **614,015** [Dima v1 Webb input centers](https://zenodo.org/records/19147582), using the pinned original metadata. There are **zero centers within 10″ of any of the six**. The nearest are 28.468487°–30.377292° away. A known COSMOS release positive had exact zero angular separation to its own input, testing that the join can return a match.

| Published Euclid designator | RA (°) | Dec (°) | Euclid score | Nearest released Webb center |
|---|---:|---:|---:|---:|
| `EUCLJ180843.14+660735.6` | 272.179785 | 66.126567 | 0.95 | 30.377292° |
| `EUCLJ180437.00+662706.1` | 271.154194 | 66.451702 | 0.90 | 29.954370° |
| `EUCLJ180152.75+655455.5` | 270.469808 | 65.915421 | 0.85 | 29.690374° |
| `EUCLJ174949.02+661347.5` | 267.454275 | 66.229872 | 0.85 | 28.468487° |
| `EUCLJ175811.62+664928.9` | 269.548440 | 66.824712 | 0.70 | 29.317048° |
| `EUCLJ180240.36+662558.1` | 270.668199 | 66.432832 | 0.70 | 29.760472° |

## Initial MAST and ESA archive searches: unresolved, not zero

The first [MAST ObsCore](https://mast.stsci.edu/vo-tap/api/v0.1/caom/examples) request returned HTTP 400 for all targets and the control. Both a reduced-column ObsCore footprint query and a separate 0.15° [MAST CAOM cone](https://mast.stsci.edu/api/v0/_services.html) timed out on both target and control. The [ESA JWST archive TAP](https://jwst.esac.esa.int/archive/) returned HTTP 503 for all six targets and both controls. None of those searches provided a valid coverage verdict.

A [later CADC exact-position check](EUCLID-ROJAS-CADC.md) did return valid results.

These six published cases are different from the mixed set of 144 entries in Q1's [`unsuccess.zip`](https://zenodo.org/records/15025832). We did not download that bundle or use its membership to derive any labels. We did not determine the availability of Webb observations outside Dima v1, matched band coverage, pixel masks, or rendering compatibility. No Euclid disposition was transferred to a Webb input.

[Six source rows](euclid-rojas-webb-coverage/rows.json) · [Dima and MAST results](euclid-rojas-webb-coverage/dima-mast.json) · [ESA TAP results](euclid-rojas-webb-coverage/esa.json) · [Dima/MAST reproducer](euclid-rojas-webb-coverage/rojas_coverage.py) · [ESA reproducer](euclid-rojas-webb-coverage/esa_coverage.py)

**Training gate unchanged:** 10 documented training positives, zero verified training negatives, zero independently labeled final test examples. No pixels opened, labels or split assignments changed, model fit, full-release scoring, or new lens confirmation.
