"""Read-only eligibility check. Does not convert labels or launch training."""
import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

BAD = {'nominal_visual', 'hard_visual', 'unlabeled'}
SPLITS = {'train', 'validation', 'test'}

def gate(rows, evidence, domain):
    """Evidence is a separately reviewed, pinned registry keyed by input image_id.

    This checks consistency against that registry. It doesn't authenticate
    the evidence source itself or verify observed science coverage.
    """
    counts = collections.Counter()
    by_split = {s: {0: set(), 1: set()} for s in SPLITS}
    problems = collections.Counter()
    field_splits = collections.defaultdict(set)
    system_splits = collections.defaultdict(set)
    used_images = set()
    used_hashes = collections.defaultdict(set)
    accepted_rows = []
    labels_by_system = collections.defaultdict(set)
    labels_by_digest = collections.defaultdict(set)
    systems_by_digest = collections.defaultdict(set)
    for r in rows:
        i, field, sid, sp = (r.get(k) for k in ('image_id','field_group','physical_system_id','split'))
        digest = r.get('sha256')
        label = r.get('binary_label')
        counts['null' if label is None else f'claimed_{label}'] += 1
        if not i or i in used_images:
            problems['missing_or_duplicate_image_id'] += 1
        used_images.add(i)
        if sp not in SPLITS or not field:
            problems['missing_or_unknown_split_or_field'] += 1
            continue
        field_splits[field].add(sp)
        if sid:
            system_splits[sid].add(sp)
        if not isinstance(digest,str) or re.fullmatch('[0-9a-f]{64}',digest) is None:
            problems['missing_image_digest'] += 1
        else:
            used_hashes[digest].add(sp)
        if label is None:
            continue
        if type(label) is not int or label not in {0,1}:
            problems['invalid_binary_label'] += 1
            continue
        if r.get('cohort') in BAD or r.get('label_status') in {'visually_provisional_not_binary','withheld_label_unsupervised_only'}:
            problems['provisional_or_unlabeled_promoted'] += 1
            continue
        if not sid:
            problems['missing_labeled_physical_system'] += 1
            continue
        e = evidence.get(i, {})
        if e.get('kind') not in {'published','independent_label_file'} or any(not e.get(k) for k in ('source_ref','source_row_id','label_record_sha256')):
            problems['external_evidence_missing'] += 1
            continue
        if not re.fullmatch('[0-9a-f]{64}',str(e['label_record_sha256'])):
            problems['external_evidence_digest_invalid'] += 1
            continue
        if (e.get('physical_system_id'),e.get('label_domain'),e.get('binary_label'),e.get('image_sha256')) != (sid,domain,label,digest) or type(e.get('binary_label')) is not int:
            problems['external_evidence_domain_or_identity_mismatch'] += 1
            continue
        accepted_rows.append((sp, label, sid, digest))
        labels_by_system[sid].add(label)
        if isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest):
            labels_by_digest[digest].add(label)
            systems_by_digest[digest].add(sid)

    conflicting_systems = {sid for sid, labels in labels_by_system.items() if len(labels) > 1}
    conflicting_digests = {digest for digest, labels in labels_by_digest.items() if len(labels) > 1}
    problems['system_conflicting_binary_labels'] += len(conflicting_systems)
    problems['image_digest_conflicting_binary_labels'] += len(conflicting_digests)
    aliased_digests = {digest for digest, systems in systems_by_digest.items() if len(systems) > 1}
    problems['image_digest_multiple_physical_system_ids'] += len(aliased_digests)
    # Exclude all renders of a system implicated by a digest with conflicting
    # labels or system identities, so no other render can fill its class.
    disputed_digests = conflicting_digests | aliased_digests
    excluded_systems = conflicting_systems | {
        sid for _, _, sid, digest in accepted_rows
        if isinstance(digest, str) and digest in disputed_digests
    }
    for sp, label, sid, _ in accepted_rows:
        if sid not in excluded_systems:
            by_split[sp][label].add(sid)
    for k,m in [('field',field_splits),('system',system_splits),('image_digest',used_hashes)]:
        problems[k+'_cross_split']+=sum(len(v)>1 for v in m.values())
    groups={s:{str(k):len(v) for k,v in c.items()} for s,c in sorted(by_split.items())}
    for label in (0,1):
        if not by_split['train'][label]:
            problems[f'empty_train_class_{label}'] += 1
        if not by_split['test'][label]:
            problems[f'empty_test_class_{label}'] += 1
    problems={k:v for k,v in problems.items() if v}
    return dict(checked_rows=len(rows),recorded_labels=dict(counts),accepted_unique_systems_by_split=groups,issues=problems,
                structural_gate_pass=bool(rows) and not problems,
                scientific_fit_authorized=False,
                caveat='Structural provenance check only. No label creation, coverage verification, scientific label approval or fit.')

def main():
    p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('--evidence');p.add_argument('--domain',required=True);p.add_argument('--output')
    a=p.parse_args()
    raw=Path(a.manifest).read_bytes()
    registry=Path(a.evidence).read_bytes() if a.evidence else b'{}'
    result=gate([json.loads(l) for l in raw.splitlines() if l.strip()],json.loads(registry),a.domain)
    result.update(manifest_sha256=hashlib.sha256(raw).hexdigest(),evidence_registry_sha256=hashlib.sha256(registry).hexdigest(),evidence_registry_supplied=bool(a.evidence),target_domain=a.domain)
    msg=json.dumps(result,indent=2)+'\n'
    if a.output:Path(a.output).write_text(msg)
    sys.stdout.write(msg)
    return 0 if result['structural_gate_pass'] else 2

if __name__=='__main__':sys.exit(main())
