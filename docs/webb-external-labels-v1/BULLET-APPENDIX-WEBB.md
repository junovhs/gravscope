# Bullet Cluster catalogue: release separation and literal grade audit

**Follow-up:** [The CDS row-level audit](BULLET-CDS-GRADES.md) later verified all 199 explicit classes. The archived aggregate is 135/21/43, which explains why the closest mechanical expansion did not match the prose totals. This earlier audit did not infer the classes.

[Rihtaršič et al., §3 and Appendix A Table 4](https://arxiv.org/html/2601.22245v2#A1) report 135 gold, 22 silver and 42 bronze multiple-image positions. The 135 gold positions are **49 lensed features of 27 background galaxies**, not 135 independent lenses. Silver and bronze rows do not constrain the paper’s fiducial model. The paper’s `K` and `N` prefixes distinguish when a system was identified, not its evidence quality.

## 199 positions checked against all 614,015 released Webb centers

Parsed the complete Table 4 in [the January preprint](https://arxiv.org/html/2601.22245v1#A1) and [the July author revision](https://arxiv.org/html/2601.22245v2#A1). The 199 printed positions, their IDs and the extracted redshift columns produce an identical canonical SHA-256 in the two versions. The full table contains 73 feature stems across 43 galaxy ID stems, including provisional rows. Neither number is an independent observational sample size.

Both versions have **zero matches at 1″, 5″, 10″ and 60″** to the original, SHA-256-pinned [Dima v1 release metadata](https://zenodo.org/records/19147582). The nearest of all position-to-center associations is 45.810000° from the printed position of `N4.1`. A known release control in COSMOS recovered its exact center at zero separation. This checks the released cutout center index only. It does not certify separation from unpublished author training data, true footprint/pixel support, or local prior use.

## Preserve the printed markers; do not fill in grades

The July HTML marks **53 of the 199 rows explicitly**: 27 gold, 4 silver and 22 bronze. The other 146 rows are unmarked. We retained the glyph letters and mapped colors, not a guess based on redshift or on the `K/N` prefix. The table note describes grade inheritance within systems. Three mechanical readings did not reproduce the paper’s published totals:

| Rule tried | Gold | Silver | Bronze |
|---|---:|---:|---:|
| First marker in galaxy family with explicit per-row override | 135 | 21 | 43 |
| First marker in feature, with family fallback and explicit per-row override | 134 | 21 | 44 |
| Carry latest marker forward within galaxy family | 127 | 17 | 55 |
| Published aggregate in §3 | 135 | 22 | 42 |

This does not establish an error in the publication. It means these rules cannot certify the unmarked rows. The saved manifest keeps them null. The [CANUCS data release](https://niriss.github.io/data_release_bullet_cluster.html) links imaging, spectra, and model products; the linked [CANFAR lens-model listing](https://www.canfar.net/storage/vault/list/canucs/BULLET_DR1/lensing) did not display file entries in the signed-out page checked. No native images were requested.

**Use:** stay separate from galaxy-scale lens detection. A future cluster-arc transfer check would require the authoritative row-level classifications, one background-system grouping per result, and locked native coverage and prior-use checks. No new labels or splits, no image pixels opened, no fit, release scoring, or discovery.

[Exact table positions and literal markers](bullet-appendix-webb/literal-table.json) · [Two-version coordinate receipts](bullet-appendix-webb/coordinate-join.json) · [Reproducer for v1](bullet-appendix-webb/join-v1.py) and [v2](bullet-appendix-webb/join-v2.py).
