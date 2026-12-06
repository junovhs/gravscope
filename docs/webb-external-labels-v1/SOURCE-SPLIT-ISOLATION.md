# Check that related Webb cutouts do not cross data splits

Two distinct release PNGs centered on the same published lensed galaxy were deliberately assigned to train and test. They came from different Webb observation parents, so filename and parent checks alone showed **zero conflicts**. The source-family check found **one conflict** and the command exited **3**. This is a controlled failure, not a report of leakage in a live training dataset.

The example is Abell 2744 **600.1a and 600.1b**. [Bergamini et al. Figure 6 and Table 2](https://arxiv.org/html/2303.10210v2) identify them as repeated images in one background spiral. The release centers are 0.03745″ and 0.05037″ from the catalog positions. The parental keys are `jw02561-o001_t003` and `jw01176-o221_t010`. The same paper explicitly groups A200/B200/C200 under Sys-200 in its model; those six rows had no matched Webb centers at 1″, so they are a source-map fixture, not linked release files.

## Results on the pinned coordinates

The [original component receipt](PUBLISHED-JWST-COMPONENTS.md) has 149 cluster-image positions and two JADES components. Every qualifying edge is eligible for **co-location within a split**; it is not proof that a nearby catalog object generated the image pixels. JADES input only lists edges through 0.5″, even in the widest cluster check.

| Abell radius | Total associations, including JADES | Distinct Webb files | Isolation groups | Groups carrying multiple stated family keys |
| --- | ---: | ---: | ---: | ---: |
| 0.2″ | 52 | 51 | 31 | 1 |
| 0.5″ | 69 | 58 | 30 | 4 |
| 1.0″ | 112 | 79 | 28 | 6 |

At 0.5″, both JADES centers link to both distinct spectroscopic components. This ambiguity keeps the images together for split isolation; it does not merge the galaxies or assign either spectrum. Abell table stems group repeated catalog images, and source-declared exceptions are explicitly scoped to this paper. There is no global numeric-prefix parser. The tool also reports parent conflicts separately. It does not replace the field, sky overlap, exact label provenance, or model-readiness checks.

**Engineering tests:** 18 passed. A synthetic 24,000-component graph with 47,999 edges correctly found one connected split conflict despite zero parent conflicts. Measured audit time was 0.636 s on the Linux runner, excluding fixture construction, environment setup and output serialization. This is not an accuracy or search benchmark.

## Reproduce

- Run `python3 split_isolation_audit.py published-jwst-components.json --out receipt.json` for the full graph at each radius. Optional `--assignments` takes a JSON map of exact filenames to `train`, `validation`, or `test`; it checks the conservative widest supported thresholds and returns code 3 for a group split. Unknown files and duplicate assignment keys fail. No corpus splits are changed.
- Run `python3 -m unittest -v test_split_isolation_audit` alongside the input receipt and `python3 benchmark_split_isolation.py` for the synthetic scale check.
- [Verified summary and conflicting groups](source-split-isolation.json), [audit source](split_isolation_audit.py), [tests](test_split_isolation_audit.py), [synthetic benchmark](benchmark_split_isolation.py). No new astrophysical labels, images inspected, fits or scores.
