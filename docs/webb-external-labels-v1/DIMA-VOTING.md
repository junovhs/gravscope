# Verify the published JWST lens-vote export

December 4, 2026, 6:30 p.m. PST. This checks dataset identity and provenance, not the physical classification of a galaxy.

## Voting file identity and alias join

The [Zenodo release](https://zenodo.org/records/19147582) CSV matches the publisher's 262,560-byte length and MD5. Its 208 ballots cover 82 subjects. There are 52 explicit non-lens votes across 32 subjects; 16 subjects have a strict negative ballot majority and 10 are unanimous. These are counts of the available export, not evidence that every system received the paper's described four-expert vote. The [public workflow definition](https://panoptes.zooniverse.org/api/workflows/29979) has an explicit non-lens answer; its current v9.21 configuration lists a 10-ballot retirement rule. These data do not identify the paper's separate 400 nominal training images.

All exported subject filenames end in `.png.png`. The raw join found none. Removing only the trailing duplicated `.png` yielded distinct exact name matches for **66/82** in the release's 614,029 archive file basenames (614,015 catalogued plus 14 ZIP-only files), **58/82** in the 69-label release and **1/82** in the 84-image staged pack. Of the 10 unanimous-negative survey subjects, 5 match archive filenames, and none matches the staged pack. Another 4 archive matches have a negative majority but not unanimity. The exact lookup scope, hashes and aggregate counts are in [the verification receipt](dima-vote-provenance.json).

## Verify the voted images, not just the names

For all five unanimous subjects with matching archive names, retrieved the image directly from its public Zooniverse subject record, and the matching released cutout by strict ZIP64 ranges from the published inventory. All five vote images are RGBA, four at 400×400 and one at 400×399. All five archive images are 224×224 RGB. **0/5 byte-identical; 0/5 with the same pixel grid.** The matching names do not establish rendering equivalence. The receipt records source, cutout, and decoded RGB hashes plus ZIP CRCs. The obtained vote images are externally labeled comparison references at their original representation; these low-count ballots were not promoted to training negatives on the 224-pixel stack. No images classified by eye, no fit or scoring.

## Paper Table 2 flag

[Dima et al., arXiv v1 §4](https://arxiv.org/html/2605.03442v1#S4) uses the published column headed `New` for previous lens-literature references. `True` means prior lens reference, not new discovery or model exposure. `False` totals 37 (A 9, B 10, C 18); `True` totals 21 (A 7, B 6, C 8). The [58-row receipt](dima-table2-flag-receipt.json) keeps both the raw flag and its documented meaning. All 58 matched distinct rows in the 69-row release within 1 arcsec; only PRIMER-COSMOS_46427 matched the staged pack, at `positive:38`, with raw `True`. No training or test split changed.

The separate same-cache archive continuation is running. The older run's final logged point was 23.89 of 40.79 GB (58.6%); no newer verified byte count or final checksum at this checkpoint.
