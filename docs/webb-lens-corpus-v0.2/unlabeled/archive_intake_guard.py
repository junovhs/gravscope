"""Release-specific basename and exact-image constraints. No image reads."""
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

ARCHIVE_SHA256 = "1433fc5ce2c9c6a30a3fa728fb4f9e93aea3b44c30b0b8799741be3a6a61eb4d"
METADATA_SHA256 = "54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
LEDGER_SHA256 = "e400d88aa99f514cfd4c2635404e0f59b8f74a93fa380591c92405897b8cb764"

@dataclass
class Constraints:
    exclusions: dict
    aliases: dict
    digest: str

    def check_metadata_names(self, basenames):
        required = self.exclusions.keys() | self.aliases.keys()
        counts = Counter(n for n in basenames if n in required)
        if any(counts[n] != 1 for n in required):
            raise ValueError("Every pinned exclusion and alias must match exactly one metadata basename")

    def representative_draw(self, candidates, quota, accept):
        """Retain first eligible exact-image representative in supplied order."""
        if not 1 <= quota <= 20000:
            raise ValueError("Invalid procedural sampling quota")
        selected, used = [], set()
        removed_source = skipped_alias = 0
        for name, row in candidates:
            if name in self.exclusions:
                removed_source += 1
                continue
            group = self.aliases.get(name)
            if group and group["sha256"] in used:
                skipped_alias += 1
                continue
            if not accept(row):
                continue
            if group:
                used.add(group["sha256"])
            selected.append((name, row, group))
            if len(selected) == quota:
                break
        return selected, dict(requested=quota, selected=len(selected), unfilled=quota-len(selected),
                              encountered_source_exclusions=removed_source, skipped_exact_aliases=skipped_alias)

def load_constraints(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != LEDGER_SHA256:
        raise ValueError("Intake ledger does not match the pinned release bytes")
    d = json.loads(raw)
    if (d["version"], d["archive_sha256"], d["metadata_sha256"]) != (1, ARCHIVE_SHA256, METADATA_SHA256):
        raise ValueError("Intake ledger is for a different release")
    exclusions = {r["basename"]:r["source_sha256"] for r in d["exclusions"]}
    aliases = {}
    groups = d["must_link_exact_duplicate_groups"]
    if len(exclusions) != 1 or len(groups) != 9:
        raise ValueError("Unexpected ledger counts")
    for group in groups:
        for name in group["basenames"]:
            if name in exclusions or name in aliases:
                raise ValueError("Ambiguous pinned basename")
            aliases[name] = group
    if len(aliases) != 18:
        raise ValueError("Unexpected ledger alias count")
    return Constraints(exclusions, aliases, digest)
