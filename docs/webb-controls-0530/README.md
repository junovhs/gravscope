# A known compact lens fell below the cutoff; CEERS label conflict isolated
December 4, 2026 · 5:30 a.m. PST checkpoint

**The existing model is not ready to clear fields.** A compact, spectroscopically supported lens ranked second with the previous input, but sixth after substituting a shorter-wavelength display channel. Separately, an exact coordinate match exposed a disputed label already used in local training. No new lens discovery, survey search coverage, field clearance, new training or custom detection.

## Matched SMACS J0723-SL test

The published positive is the [SMACS J0723-SL galaxy-scale lens](https://arxiv.org/abs/2503.02086), center (110.8488458°, −73.4606771°), Einstein radius 0.424″ and cluster-assisted. We held all 12 [existing positions and long-wave images](../webb-controls-0230/README.md) fixed, including 11 unlabeled catalog comparisons. We used the positive SCI/WHT requirement on the 224² TAN grid (3.78″ width); each of 12 new F150W cutouts had 50,176/50,176 valid samples. Green F356W and red F444W were asserted byte-identical after rendering; old and new blue channels were F277W and F150W respectively. All use the same official MAST program 2736 observation 001 target 001. F150W has ~0.03123″ native pixels versus ~0.06290″ for the three original long-wave products, so sampling and PSF as well as wavelength changed; no causal claim for wavelength alone.

| Same known system | F277W blue | F150W blue |
|---|---:|---:|
| Score | 0.568359 | 0.603025 |
| Rank | 2/12 | 6/12 |
| Fixed top-two review | within | outside |

The median score increase among comparison objects was +0.068521, larger than the positive's +0.034665. These are relative model scores, not calibrated probabilities or an estimate of survey recall. Across previously reported controls, changing the blue band helped one MACS0416 rank but did not recover either harder example within budget; SMACS demonstrates a change can also make ranking worse. This is a paired follow-up, not a new independent positive.

- [Frozen protocol](protocol.md), [MAST original receipt and the twelve exact hashes](smacs-paired-inputs.json), [all twelve paired ranks](smacs-paired-scores.csv), [machine-readable result](smacs-paired-result.json).
- The MAST F150W partial transfer was resumed at byte 988364764 with HTTP 206, total 1,759,423,680 bytes. SHA-256 `924ca4dcd492176d1e2b7a9d6a667d0392b4c894c8b522ec5a3cfa8ee47e6cd9`. Full stage-3 FITS not duplicated in Git; use the receipt URL. Source evidence for the other three bands and original baseline PNGs is in the linked 2:30 a.m. checkpoint.
- Run [the paired preparer](prepare_smacs.py) and [launcher](run.sh) with the upstream [ESA package](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) revision `58d44f73ede20dc3b48c9709440488409d78e9aa` and fixed **local exploratory** weights SHA-256 `ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0`; not Dima et al.'s scientific task checkpoint. Launcher executes `Session.evaluate_all_images()` only; all 12 predictions returned. Files referenced by the reproduced experiment layout are the prior exact control manifest, original MAST products, previous rendered files and the resampled arrays reproducible from that checkpoint's preparation code. No custom detector ran.

## Eight original CEERS systems: preparation, not inference

Retrieved all eight CEERS tarballs in [Adams and Ferrami's published CC BY 4.0 release](https://doi.org/10.5281/zenodo.15846915): 69,789,725 original bytes, each hash-checked against Zenodo. Inventoried 72 FITS members and opened 40 (five NIRCam bands per system). Their SCI/ERR extensions do not provide celestial WCS, so their nominal centered 126-pixel native windows are only a coverage check, not astrometric verification. Seven of eight have 15,876/15,876 valid pixels in each checked central band; the sole high-confidence CEERS object, previously published as SL2S J142031+525822, has only 7,610/15,876 in F115W and 7,676/15,876 in F150W. The three long bands were fully supported in this window. [Ferrami et al.](https://arxiv.org/html/2505.17318v2) already noted the short-band gap. No paired scores were run, no pixels filled, no object replaced, and no inference of independence.

**Quarantine CEERS_56193 from future binary training and recovery controls.** The [Dima et al. Table 2](https://arxiv.org/html/2605.03442) Grade A object (214.888879°, +52.883553°, foreground spectroscopic z=1.060) matches Ferrami Appendix A's CEERS J141933.3+525300 (214.888875°, +52.8835833°) to **0.1095″**. Ferrami exclude it on lens modeling and offer companions/minor merger as an alternative; their source photo-z is not spectroscopy. The same Dima system is already one of this local checkpoint's six labeled positives, and appears at its exact center in the released author's Class A assets. Neither fact resolves the astrophysical disagreement. It must not be reused as an independent held-out positive or relabeled a secure negative. This is an evidence-tier correction, not a change to the existing model weights or a new conclusion that it is not lensed.

All eight published CEERS centers land on some Stage 3 footprint in the Dima handoff. Five have a release center within 10″; one is an exact object-level match to local training within 1″ as above. The field as a whole is not independent of this pipeline's training corpus. Use other fields for the next locked test; preserve CEERS for reproduction and for the evidentiary conflict only.

- [Original author archives and coverage receipts](ceers-native.json) · [source labels](ceers-catalog.csv) · [author and local overlap checks](ceers-overlap.json) · [quarantine row](label-quarantine.csv).
- Next: seek a published compact system outside local training fields with complete same-visit F150W/F277W/F356W/F444W; keep plausible mergers and imperfect label cases in a separate reviewed queue.

The publicly indexed DAWN v4 extraction service was queried within its 5″ request window of the disputed center; two connection timeouts (8 s and 14 s; HTTP 000) returned no usable response. This is an archive-access failure, not a spectroscopic nondetection. [Request receipt](ceers56193-dawn.http).

### Exact replacement model inputs

```sh
cat smacs-short.zip.part-0[0-2] > smacs-short-only.zip
sha256sum smacs-short-only.zip
unzip -t smacs-short-only.zip
```

Expected 775,906 bytes and SHA-256 `7edd08b4b26eedf53bf97c3ad24df4f21558445bc28554fc9136cc2348175345`. These are the 12 new inputs, not the original FITS or the prior baseline PNGs. [Paired contact sheet](smacs-comparison.jpg) shows the baseline at left, replacement at right for each system.
