"""Repair only TP11_g01 in the Step 6 evidence review; run from scripts/."""
import re
import shutil
from pathlib import Path
import build_evaluation_dataset as builder

GROUP = 'TP11_g01'
QID = 'TP11'
DOC = 'py314_pathlib'


def main():
    import json
    state = json.loads(builder.STATE.read_text(encoding='utf-8'))
    if state['fingerprints'] != builder.fingerprints():
        raise SystemExit('Corpus or specs changed since preparation. No edits made.')
    rows = builder.read_csv(builder.REVIEW)
    group_rows = [r for r in rows if r['group_id'] == GROUP]
    if not group_rows:
        raise SystemExit('Evidence group not found. No edits made.')
    blocks = builder.read_jsonl(builder.BLOCKS)
    matches = [b for b in blocks if b['document_id'] == DOC
               and b['python_version'] == '3.14'
               and builder.anchor_matches(b, 'Path.cwd')
               and re.search(r'representing the current (?:working )?directory', builder.normalized(b['text']), re.I)]
    if not matches:
        raise SystemExit('No matching Path.cwd() evidence in your local snapshot. No edits made. Send evidence_review.csv for review.')
    print('Candidate evidence from your LOCAL Python 3.14 document:')
    for i, b in enumerate(matches, 1):
        print(f"\n{i}. {b['block_id']} | {b['citation_url']}\n{b['text']}")
    if len(matches) == 1:
        choice = 1
    else:
        try:
            choice = int(input('Enter the number of the correct supporting passage: '))
        except ValueError:
            raise SystemExit('Invalid selection. No edits made.')
        if not 1 <= choice <= len(matches):
            raise SystemExit('Invalid selection. No edits made.')
    b = matches[choice - 1]
    print('\nConfirm that this passage supports the Path.cwd() reference answer.')
    if input('Type CONFIRM to select this evidence: ').strip() != 'CONFIRM':
        raise SystemExit('Cancelled. No edits made.')
    row = dict(question_id=QID, group_id=GROUP, claim=group_rows[0]['claim'],
               document_id=DOC, block_id=b['block_id'], match_type='manual_verified',
               selected='1', word_start=0, word_end=len(b['text'].split()),
               source_anchor=b.get('source_anchor') or '', api_definition=b.get('api_definition') or '',
               citation_url=b['citation_url'], text=b['text'])
    # Replace only the chosen block row, leave other groups untouched.
    updated=[]
    inserted=False
    for r in rows:
        if r['group_id'] == GROUP:
            if r['block_id'] == b['block_id']:
                if not inserted:
                    updated.append(row)
                    inserted=True
                continue
            r = dict(r, selected='0')
        updated.append(r)
    if not inserted:
        updated.append(row)
    backup = builder.REVIEW.with_name('evidence_review.before_tp11_fix.csv')
    if not backup.exists():
        shutil.copy2(builder.REVIEW, backup)
    temporary = builder.REVIEW.with_suffix('.tmp')
    builder.write_csv(temporary, updated, builder.REVIEW_FIELDS)
    temporary.replace(builder.REVIEW)
    unresolved = {r['group_id'] for r in updated} - {r['group_id'] for r in updated if builder.selected_value(r['selected'])}
    print('\nTP11_g01 EVIDENCE FIXED')
    print('Selected block:', b['block_id'])
    print('Remaining unresolved groups:', len(unresolved))
    if unresolved:
        print(', '.join(sorted(unresolved)))
    print('Backup:', backup.name)
    print('Return to the notebook, review the evidence, and rerun the finalization cell.')


if __name__ == '__main__':
    main()
