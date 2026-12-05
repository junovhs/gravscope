"""Audit concordance between the release's vote transcript and released grades.

This is not a label builder. All exported ballots, including duplicate rows if
present, are counted as-recorded. Neither voter information nor vote rows are
written to the result. No inference about who voted or which ballots the
authors used is made.
"""
import argparse
import collections as c
import csv
import hashlib
import json
from pathlib import Path

EXPECTED_VOTE_SHA = "502e338a3b301d7a50f960e59a4d0f9853c4c035caacb3d36caefd648ed1dc69"
EXPECTED_LABEL_SHA = "f2506f26263a703b3f0521b1045fb66b3e90960e1e693996d2aafc3363b18466"
OPTIONS = ('Class A.', 'Class B.', 'Class C.', 'Not a lens.')


def read_rows(path, expected):
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    if h != expected:
        raise ValueError(f"hash mismatch for {path.name}: {h}")
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def compare(votes, grades, allowed):
    both = sorted(votes.keys() & grades.keys())
    matrix = c.Counter()
    counts = c.Counter()
    tied = no_options = 0
    for key in both:
        b = c.Counter(x for x in votes[key] if x in allowed)
        if not b:
            no_options += 1
            continue
        counts[sum(b.values())] += 1
        high = max(b.values())
        ties = [opt for opt in allowed if b[opt] == high]
        tied += len(ties) > 1
        matrix[grades[key], ties[-1]] += 1
    return dict(matches=sum(n for (src, replay), n in matrix.items() if src == replay),
                denominator=sum(matrix.values()), tied=tied, no_options=no_options,
                matrix={f"{src} / {replay}": n for (src, replay), n in sorted(matrix.items())},
                ballot_counts=dict(sorted(counts.items())))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('vote_csv', type=Path)
    p.add_argument('release_crossmatch_csv', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    rows = read_rows(a.vote_csv, EXPECTED_VOTE_SHA)
    release = read_rows(a.release_crossmatch_csv, EXPECTED_LABEL_SHA)
    votes = c.defaultdict(list)
    current = c.defaultdict(list)
    subject_by_filename = {}
    for x in rows:
        sid = x['subject_ids']
        name = json.loads(x['subject_data'])[sid]['Filename']
        assert name.endswith('.png.png')
        name = name[:-4]
        assert subject_by_filename.setdefault(name, sid) == sid
        ann = json.loads(x['annotations'])
        assert len(ann) == 1 and ann[0]['task'] == 'T0' and ann[0]['value'] in OPTIONS
        vote = ann[0]['value']
        votes[name].append(vote)
        if x['workflow_version'] == '9.21':
            current[name].append(vote)
    grades = {x['author_id']: x['author_grade_unchanged'] for x in release}
    assert len(grades) == len(release)
    out = dict(vote_csv_sha256=EXPECTED_VOTE_SHA, release_crossmatch_csv_sha256=EXPECTED_LABEL_SHA,
               ballot_rows=len(rows), export_subjects=len(votes),
               release_matches=len(grades.keys() & votes.keys()),
               all_four_options_with_low_tie=compare(votes, grades, OPTIONS),
               abc_only_with_low_tie=compare(votes, grades, OPTIONS[:3]),
               workflow_9_21_only=dict(all_four_options_with_low_tie=compare(current, grades, OPTIONS),
                                       abc_only_with_low_tie=compare(current, grades, OPTIONS[:3])),
               cohort_is_not_a_training_or_test_label_source=True,
               labels_created=0)
    a.output.write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    main()
