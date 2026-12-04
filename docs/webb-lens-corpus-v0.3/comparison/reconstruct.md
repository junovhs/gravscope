### Reconstruct exact original comparison inputs
Run in this comparison directory with Python, numpy, scipy, Pillow, and the included bounded ZIP reader. The exact acquisition receipt preserves the subset of the official central directory needed for this cohort; the full directory and the 40.79 GB ZIP are not needed.

```sh
python - <<'PY'
import json
from pathlib import Path
src=json.loads(Path('acquired/image-receipts.json').read_text())
assert src['verified']==48
keys=('member','bytes','compressed_bytes','header_offset','crc32')
Path('selected-members.jsonl').write_text(''.join(json.dumps({k:m[k] for k in keys})+'\n' for m in src['members']))
PY
python fetch_windows.py 'https://zenodo.org/records/19147582/files/training_images.zip?download=1' selected-members.jsonl frozen-intake.json acquired --workers 5
python qa.py
python finalize.py
```

Use the pre-reviewed per-image decision CSV unchanged. Verify SHA-256 of every acquired member against the pinned receipt before using it; QA screens the rendered input, not per-band native coverage.