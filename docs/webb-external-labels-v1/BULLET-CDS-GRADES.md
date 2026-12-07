# The CDS release resolves all 199 Bullet Cluster row grades

The [published A&A paper](https://doi.org/10.1051/0004-6361/202659214) directs readers to the [CDS catalog (J/A+A/710/A207)](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A%2BA/710/A207). The [VizieR institutional mirror](https://vizier.cfa.harvard.edu/cgi-bin/VizieR-3?-source=J%2FA%2BA%2F710%2FA207) returned the complete [199-row TSV with the explicit `Class` column](bullet-cds-grades/cds-tablea1.tsv). This is the catalog supplied by the paper, not a judgment reconstructed from image appearance, spectroscopic availability, or the author’s colored figure symbols.

- **199/199** unique IDs and six-decimal ICRS coordinates match the [pinned July Appendix audit](BULLET-APPENDIX-WEBB.md). **53/53** printed grade markers match CDS.
- The **146** rows without a printed marker are explicitly graded by CDS: **108 gold, 17 silver, 21 bronze**. The simplest inheritance rule matched the 199 CDS values, but only the independent column establishes the row labels.
- The **135 gold** entries belong to **49 feature ID stems in 27 background galaxy ID families**, matching the paper. They all have a nonblank system redshift; 48 image rows have a nonblank NIRSpec redshift field. The CDS release references 43 distinct spectrum filenames in its rows; no spectra were fetched.

| Quality | CDS rows | Paper’s §3 aggregate |
|---|---:|---:|
| Gold | 135 | 135 |
| Silver | 21 | 22 |
| Bronze | 43 | 42 |

The printed version's silver/bronze aggregate differs by one in each direction. The audit does not determine which entry accounts for the prose discrepancy. Keep the authoritative CDS per-row values and retain the printed aggregate as a separate source. **Seven galaxy ID families mix classes** in CDS; all features and images from one galaxy must stay together across any future split. Bronze does not mean non-lens.

## Scope for Gravscope

The prior coordinate check found none of these 199 positions within 60″ of the 614,015 Dima v1 release centers. The CDS join verifies catalog identity and source grouping, not native Webb input coverage, independence from unreleased usage, galaxy-scale transfer, or admission to a test split. This is a possible **separate cluster-arc** benchmark input, not a set of verified training negatives or a new set of galaxy-scale positives. No observations loaded, labels imported to the model corpus, splits changed, fitting, scoring, or discovery.

[Exact VizieR response (23 KB)](bullet-cds-grades/cds-tablea1.tsv) · [Computed receipts](bullet-cds-grades/comparison.json) · [Retrieval receipts](bullet-cds-grades/retrieval.json) · [Metadata-only reproducer](bullet-cds-grades/verify.py). The exact encoded and unencoded static FTP routes tried and the CANFAR metadata call returned 404; the Harvard mirror returned the valid table. No access restrictions were bypassed.

Catalog attribution: Rihtaršič et al. 2026, A&A 710 A207, CDS data DOI [10.26093/cds/vizier/bc-p6/lcah](https://doi.org/10.26093/cds/vizier/bc-p6/lcah), CC BY 4.0.
