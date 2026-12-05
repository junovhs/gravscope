# Webb paper exclusions are not negative labels

December 4, 2026, 11:30 p.m. PST. Audited all 16 systems in [Ferrami et al. Appendix A, Table 4](https://arxiv.org/html/2505.17318v2#A1.T4) against their [Zenodo file inventory](https://zenodo.org/records/15846915), four pinned Gravscope input/score tables, the 614,015-center Webb release, and all 58 rows of [Dima et al. Table 2](https://arxiv.org/html/2605.03442v1#S4.T2).

- The same five systems appear in Ferrami's high-confidence Table 1 and have no exclusion flag in Table 4. Eleven are excluded from that list: four for the lens model, three for photometric redshift, and four for both. The authors explicitly retain three of the eleven for follow-up. Those flags are not verified non-lens labels.
- All 16 systems map one-to-one to author bundle names using same-survey rounded filename centers (maximum separation 4.342″); the receipt lists declared MD5s and sizes. No FITS bytes were opened or checked here.
- Four excluded systems are within 1″ of a released Webb center and five within 5″. Three excluded systems overlap the pinned Gravscope input or score tables within 1″, including both Appendix A rows annotated as starbursts inside the host. The [prior positive check](FERRAMI-HOLDOUT.md) accounts for the four previously scored high-confidence systems and the fifth previously opened for native QA. Missing rows do not certify independence.

## Cross-paper flags to keep separate

| Ferrami Appendix A | Dima Table 2 | Center offset |
| --- | --- | ---: |
| CEERS J141933.3+525300: model exclusion; appendix notes a possible companion/minor merger | CEERS_56193, grade A; reported spectroscopic **deflector** redshift 1.060 | 0.10955″ |
| CEERS J141957.3+525926: both exclusion flags | Nearby unnamed grade C entry, reported spectroscopic **deflector** redshift 1.243 | 0.40991″ |

The grade A center also appears as `DIMA-CEERS56193.jpg` in an earlier Gravscope train-side input table. These are center associations, not proof that the authors modeled the same pixels or assigned contradictory binary labels. A deflector redshift alone does not establish lensing. Keep both paper outcomes as metadata; neither association is a blind control. No label or score was added and no model was fit.

## Reproduce

Use Python with lxml, NumPy and PyArrow. Use the exact source URLs in [the receipt](ferrami-appendix-a.json) to save the two arXiv pages as `paper.html` and `dima.html`, Zenodo inventory as `zenodo.json`, release Parquet as `all_cutouts_df.parquet`, and the four listed prior CSVs in order as `prior0.csv` through `prior3.csv`. Run `python audit_ferrami_appendix.py <input directory>`. The script pins the Webb metadata digest and records the hashes of all other inputs; generated web headers may change without a table change.
