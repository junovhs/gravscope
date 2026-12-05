# Register the five published Webb vote renders

December 4, 2026, 7:30 p.m. PST. This is an image-identity diagnostic, not a test of whether any source is a lens. It uses the ten fixed PNG hashes in the [previous provenance receipt](dima-vote-provenance.json).

- [Registration code](register_vote_archives.py) and [25-pair matrix](dima-vote-registration-receipt.json): compare the five filename pairs and all 20 wrong pairs under the same grayscale high-pass, translation and isotropic scale search. Fit on one set of alternating tiles; measure Pearson correlation on the other tiles. The five expected pairs all independently chose scale 1.78. Their correlations on the held tiles were **0.8051–0.9139**; the largest wrong-pair value was **0.1594**. All five expected pairs exceeded all mismatches. This verifies structure correspondence within this sample. It does not make the renderings byte-identical or their same-exposure tiles independent astronomical observations.
- [Field and exposure receipt](dima-vote-field-exposure.json): the two COSMOS references share the active 84-row train field and have the same association stem as two and one staged rows, respectively. Exclude both from any field-disjoint test against that pack. The remaining three are Abell 2744 on two stems and have no canonical staged row in their field. None of the five matches a staged image SHA-256 or lies within 10 arcsec of any checked staged, earlier input/score, or 69 published label center. Center separation neither establishes image-footprint separation nor proves blind status. Abell 2744 was included in the original Dima search.
- No subjects admitted to binary training or final tests. The vote export contains limited ballot counts, there is no matched independent test class, and no scientific claim was made from registration. No model fit or scoring.
- The separate archive continuation remained active. No new verified transfer count or final checksum.

Reproduce the 25 comparisons with Python, NumPy, OpenCV and Pillow using the receipt-pinned image bytes. The preserved filenames for the five vote and archive PNGs are expected as `vote-png-00.bin`…`04.bin` and `cutout-00.bin`…`04.bin`, respectively, in provenance record order:

```sh
python register_vote_archives.py dima-vote-provenance.json VOTE_DIR ARCHIVE_DIR result.json
```
