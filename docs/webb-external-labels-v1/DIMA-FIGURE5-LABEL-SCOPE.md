# The Webb grade on Figure 5 panel 7 does not describe the central galaxy

[Dima et al., §4](https://arxiv.org/html/2605.03442v1#S4) explicitly assign the Figure 5 panel 7 Grade B to the small lower arc, not the central ring galaxy. They suggest it may be a cluster arc. The paper does not separately label the central galaxy as a system-level training negative or provide a confirmed identity or source redshift for the lower arc in that passage. Grade B here is the authors' candidate grade, not a spectroscopic confirmation.

## Exact identity

Retrieved [the author's Figure 5 PNG](https://arxiv.org/html/2605.03442v1/mosaic_B.png): 960×960, 2,043,183 bytes, SHA-256 `35b37b0ded06a34268d3957ee76dfdb279f4c2564f754798d52c950d6d6b9462`. Read only the printed panel numbers, coordinates and redshift insets from selected cells. This is transcription of author annotations, not independent visual classification. The five printed coordinate pairs each joined exactly to one Table 2 row and one release label.

| Figure panel | Printed coordinate (ICRS degrees) | Table 2 source | Release label row | Exact file in release ZIP |
|---:|---|---|---:|---|
| 6 | 3.584620, -30.421733 | `ABELL2744_4459` | 19 | Yes |
| 7 | 3.588142, -30.395060 | `ABELL2744_11690` | 22 | Yes |
| 8 | 3.620714, -30.369540 | `ABELL2744_19792` | 4 | Yes |
| 9 | 34.318519, -5.237388 | `PRIMER-UDS_44433` | 15 | Yes |
| 14 | 150.304627, 2.055907 | No source ID printed | 52 | No |

For panel 7 the released label names `astrodeep_jw02561-o001_t003_nircam_clear-3.588142--30.39506.png`. The panel inset gives `zspec=0.30` and Table 2 gives `0.300`. Neither is an identified measurement of the lower arc's source. This exact filename is not in the pinned 84-row staged manifest. For comparison, panel 9 independently matches the paper's Row 3/Column 1 and redshift statement (Table 2: 1.390); panel 14 is one of the separately audited missing MANUAL renders. Do not use Table 2 row order as image order.

## Nearby published spectroscopy does not identify the lower arc

Compared the panel coordinate to all 149 published [Bergamini et al. Abell 2744 component centroids](https://arxiv.org/html/2303.10210v2#A1.T2): zero within 1″, one within 3″ and three within 5″. The nearest tabulated component, `18.1b`, is 2.099652″ from the **printed cutout center** and is listed at `z=5.662`, quality flag 3. This is not an association to the arc: no arc coordinate, cutout WCS, or pixel-to-spectrum match was established by this audit. Do not attach either redshift to the arc on this evidence.

**Use:** retain this as a documented label-scope exception. Copying the Grade B to the coordinate-centered galaxy, counting that galaxy as a negative, or counting this published field as an independent holdout would all overstate the evidence. No release cutout files were opened or classified, no labels or splits changed, and no model fit or release scoring ran.

[Machine-readable measurements and pinned inputs](dima-figure5-label-scope/receipt.json) · [Figure text-strip extraction](dima-figure5-label-scope/extract.py) · [Reproduce the metadata joins](dima-figure5-label-scope/join.py).
