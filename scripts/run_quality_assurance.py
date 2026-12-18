"""Step 24: offline acceptance checks for the frozen RAG evaluation project."""
from __future__ import annotations
import argparse
import csv
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
from importlib.metadata import version, PackageNotFoundError
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DEST = 'outputs/quality_assurance/step24'
MIN_TESTS = 148  # expected 142 existing + 6 new tests


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def verify_hashes(base, hashes):
    """Require nonempty checksums and reject paths escaping their declared base."""
    base = Path(base).resolve()
    require(isinstance(hashes, dict) and bool(hashes), 'Empty checksum mapping.')
    for name, digest in hashes.items():
        path = (base / name).resolve()
        require(not Path(name).is_absolute() and path.is_relative_to(base), 'Unsafe artifact path: ' + name)
        require(isinstance(digest, str) and len(digest) == 64, 'Invalid checksum: ' + name)
        require(path.is_file() and sha(path) == digest, 'Missing or changed artifact: ' + name)


def parse_junit(path):
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == 'testsuite' else list(root.iter('testsuite'))
    require(bool(suites), 'No test suite in JUnit XML.')
    cases = list(root.iter('testcase'))
    counts = dict(total=len(cases), passed=0, failed=0, errors=0, skipped=0)
    for case in cases:
        kind = ('errors' if case.find('error') is not None else
                'failed' if case.find('failure') is not None else
                'skipped' if case.find('skipped') is not None else 'passed')
        counts[kind] += 1
    # Pytest reports collection errors as testcase errors. Check totals to detect malformed reports.
    for key, attr in [('total','tests'),('failed','failures'),('errors','errors'),('skipped','skipped')]:
        declared = sum(int(s.get(attr, '0')) for s in suites)
        require(declared == counts[key], 'JUnit count mismatch: ' + key)
    return counts


def tests_accepted(counts, returncode, minimum=MIN_TESTS):
    return (returncode == 0 and counts['total'] >= minimum and
            counts['passed'] == counts['total'] and
            not any(counts[k] for k in ('failed','errors','skipped')))


def install_network_guard():
    """Block Python socket network operations in this process (not an OS sandbox)."""
    blocked = {'socket.connect','socket.getaddrinfo','socket.gethostbyname',
               'socket.gethostbyaddr','socket.getnameinfo','socket.sendto','socket.sendmsg'}
    def deny(event, args):
        if event in blocked:
            raise RuntimeError('Offline QA blocked a socket network operation: ' + event)
    sys.addaudithook(deny)


def worker(xml_path):
    sys.path.insert(0, str(ROOT))
    install_network_guard()
    import pytest
    return pytest.main(['tests/', '-v', '-p', 'no:cacheprovider',
                        '--junitxml=' + str(xml_path), '-o', 'junit_logging=no'])


def run_tests(root, xml_path):
    env = os.environ.copy()
    for key in ('GEMINI_API_KEY','GOOGLE_API_KEY','OPENAI_API_KEY','HF_TOKEN','HUGGING_FACE_HUB_TOKEN',
                'PYTEST_ADDOPTS','PYTEST_PLUGINS'):
        env.pop(key, None)
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1',
               PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg')
    # New file in a fresh report directory prevents stale test results being reused.
    result = subprocess.run([sys.executable, str(root/'scripts/run_quality_assurance.py'),
                             '--pytest-worker', str(xml_path)], cwd=root, env=env, check=False)
    require(xml_path.is_file(), f'Pytest did not create a report (exit {result.returncode}).')
    return parse_junit(xml_path), result.returncode


def validate_figure_index(directory, manifest):
    directory = Path(directory)
    with (directory/'figure_index.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == manifest['figures'] == 11, 'Expected 11 figures.')
    numbers = [r['figure'].split('_',1)[0] for r in rows]
    require(set(numbers) == {str(i) for i in range(52,63)}, 'Missing or duplicate figure number.')
    image_names = set()
    for row in rows:
        name = row['figure']
        require(row['png']==name+'.png' and row['svg']==name+'.svg', 'Inconsistent figure filename.')
        require(row['split']==('development' if name[:2] in ('52','53') else 'held-out'), 'Incorrect figure split.')
        image_names.update((row['png'],row['svg']))
    tables = {'figure_index.csv','report_generation_summary.csv','report_failure_summary.csv',
              'report_status_confusion.csv','report_paired_diagnosis.csv'}
    require(set(manifest['output_hashes']) == image_names | tables, 'Incomplete visualisation output inventory.')
    verify_hashes(directory, manifest['output_hashes'])
    from PIL import Image
    for row in rows:
        with Image.open(directory/row['png']) as im:
            require(im.format=='PNG' and min(im.size)>0, 'Invalid PNG: '+row['png'])
            dpi = im.info.get('dpi', ())
            require(len(dpi)==2 and all(abs(x-300)<1 for x in dpi), 'PNG resolution is not 300 DPI.')
            im.verify()
        require(ET.parse(directory/row['svg']).getroot().tag == '{http://www.w3.org/2000/svg}svg', 'Invalid SVG.')
    return len(image_names)


def check_visualisations(root):
    import pandas as pd
    from scripts import create_evaluation_visualisations as v
    directory = root/v.DEST
    manifest = read_json(directory/'visualisation_manifest.json')
    require(manifest['questions']==60 and manifest['development_questions']==12 and manifest['api_calls']==0,
            'Unexpected visualisation provenance.')
    verify_hashes(root, manifest['input_hashes'])
    image_count = validate_figure_index(directory, manifest)
    data, inputs = v.load(root)  # validates prior development and paired summaries
    inputs['scripts/create_evaluation_visualisations.py'] = sha(root/'scripts/create_evaluation_visualisations.py')
    require(inputs == manifest['input_hashes'], 'Visualisation manifest input inventory differs from recomputation.')
    def same(name, frame):
        actual = pd.read_csv(directory/name)
        pd.testing.assert_frame_equal(actual, frame.reset_index(drop=True), check_dtype=False,
                                      check_exact=False, rtol=1e-10, atol=1e-12)
    same('report_generation_summary.csv',data['summary'])
    same('report_failure_summary.csv',data['failures'])
    same('report_status_confusion.csv',pd.concat([v.status_matrix(data['pairs'],m).reset_index().assign(context_mode=m) for m in v.MODES],ignore_index=True))
    same('report_paired_diagnosis.csv',data['diagnosis'][['question_id','category','correctness_diagnosis','correctness_transition','status_transition','correctness_delta','status_delta']])
    return image_count


def check_deep_diagnosis(root):
    from scripts import diagnose_failures as d
    # This existing read-only loader validates original/oracle traces, frozen protocols,
    # reviewed metrics and complete paired coverage; it does not call inference.
    entries, hashes = d.load_verified(root)
    directory = root/d.DEST
    manifest = read_json(directory/'failure_analysis_manifest.json')
    require(manifest['questions']==60 and manifest['condition_rows']==120 and manifest['api_calls']==0,
            'Unexpected failure diagnosis provenance.')
    hashes['scripts/diagnose_failures.py'] = sha(root/'scripts/diagnose_failures.py')
    require(hashes == manifest['input_hashes'], 'Failure diagnosis input inventory differs from recomputation.')
    require(set(manifest['output_hashes'])==set(d.FILES), 'Incomplete diagnosis output inventory.')
    verify_hashes(root, hashes); verify_hashes(directory, manifest['output_hashes'])
    rows = d.analyse(entries)
    for name, expected in zip(d.FILES, rows):
        if name.endswith('.jsonl'):
            require(d.ev.read_jsonl(directory/name)==expected, 'Case audit differs from recomputation.')
        else:
            d.csv_equivalent(directory/name, expected)
    require(len(rows[0])==60 and len(rows[1])==120 and len(rows[2])==130, 'Unexpected diagnosis dimensions.')
    return len(entries)


def dataset_hashes(root):
    base=root/'data/evaluation'; manifest=read_json(base/'evaluation_manifest.json')
    require(manifest['status']=='reviewed' and manifest['development_questions']==12 and manifest['test_questions']==60,
            'Expected reviewed 12/60 evaluation labels.')
    expected={'question_specs.json','document_blocks.jsonl','document_chunks.jsonl','cleaned_documents.jsonl'}
    require(set(manifest['fingerprints'])==expected, 'Unexpected dataset input inventory.')
    require(set(manifest['review_hashes'])=={'evidence_review.csv','question_review.csv'}, 'Unexpected dataset review inventory.')
    require(set(manifest['output_hashes'])=={'questions.jsonl','development_questions.jsonl'}, 'Unexpected label inventory.')
    hashes={}
    for name,digest in manifest['fingerprints'].items():
        relative=('data/evaluation/' if name=='question_specs.json' else 'data/processed/')+name
        hashes[relative]=digest
    for key in ('review_hashes','output_hashes'):
        hashes.update({'data/evaluation/'+n:h for n,h in manifest[key].items()})
    hashes['data/evaluation/evaluation_manifest.json']=sha(base/'evaluation_manifest.json')
    verify_hashes(root,hashes)
    return hashes


def check_dataset(root):
    dataset_hashes(root)
    rows=[];categories=('fully_answerable','partially_answerable','unanswerable','conflicting')
    for split,name,n in [('dev','development_questions.jsonl',3),('test','questions.jsonl',15)]:
        values=[json.loads(line) for line in (root/'data/evaluation'/name).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        require(len(values)==4*n and Counter(q['category'] for q in values)=={c:n for c in categories}, 'Unbalanced labels: '+split)
        require(all(q['split']==split and q['label_status']=='reviewed' for q in values), 'Incorrect split or review status.')
        require(all(q['has_answer']==bool(q['evidence_groups'])==(q['category']!='unanswerable') for q in values), 'Inconsistent evidence labels.')
        rows.extend(values)
    require(len({q['question_id'] for q in rows})==72 and len({q['question'].strip().casefold() for q in rows})==72,
            'Duplicate question identifiers or normalized question text across evaluation splits.')
    return '72 distinct reviewed labels; 12 development and 60 held-out; no exact normalized duplicates.'


def snapshot(root):
    """Hash saved frozen files covered by Step 23 plus its own outputs/manifest."""
    directory = root/'outputs/visualisations/step23'
    path = directory/'visualisation_manifest.json'; manifest=read_json(path)
    verify_hashes(root,manifest['input_hashes']);verify_hashes(directory,manifest['output_hashes'])
    result=dict(manifest['input_hashes'])
    result.update({(directory/name).relative_to(root).as_posix():digest for name,digest in manifest['output_hashes'].items()})
    result[path.relative_to(root).as_posix()]=sha(path)
    # Also protect the freeze records, their explicit code/config and dev run outputs.
    for relative in ('config/heldout_protocol.json','config/oracle_protocol.json'):
        freeze=root/relative;f=read_json(freeze)
        verify_hashes(root,f['input_hashes'])
        for name,digest in f['input_hashes'].items():
            require(name not in result or result[name]==digest, 'Inconsistent frozen hash: '+name)
            result[name]=digest
        result[relative]=sha(freeze)
    dev=root/'outputs/generation_evaluation/dev-live/generation_metrics_manifest.json';m=read_json(dev)
    verify_hashes(root,m['input_hashes']);verify_hashes(dev.parent,m['output_hashes'])
    result.update(m['input_hashes'])
    result.update({(dev.parent/name).relative_to(root).as_posix():digest for name,digest in m['output_hashes'].items()})
    result[dev.relative_to(root).as_posix()]=sha(dev)
    for name,digest in dataset_hashes(root).items():
        require(name not in result or result[name]==digest, "Inconsistent dataset hash: "+name)
        result[name]=digest
    verify_hashes(root,result)
    return result


def run(root=ROOT):
    root=Path(root).resolve(); sys.path.insert(0,str(root))
    install_network_guard()
    dest=root/DEST;dest.mkdir(parents=True,exist_ok=True)
    # Each invocation has a separate directory; failed reports are retained.
    attempt=Path(tempfile.mkdtemp(prefix='qa-',dir=dest))
    checks=[]; counts=None; exit_code=None; baseline=None
    def check(name, fn):
        try:
            value=fn();checks.append(dict(check=name,status='PASS',detail=str(value)))
            print('PASS:',name);return value
        except Exception as exc:
            checks.append(dict(check=name,status='FAIL',detail=f'{type(exc).__name__}: {exc}'))
            print('FAIL:',name,'—',exc);return None
    baseline=check('Frozen artifact snapshot',lambda:snapshot(root))
    # Do not run recomputation if its required files are unverified/missing.
    if baseline is not None:
        checks[-1]['detail']=f'{len(baseline)} files verified'
        check('Dataset split and reviewed label checks',lambda:check_dataset(root))
        check('Deep paired diagnosis recomputation',lambda:check_deep_diagnosis(root))
        check('Report tables and 22 image exports',lambda:check_visualisations(root))
    else:
        for name in ('Dataset split and reviewed label checks','Deep paired diagnosis recomputation','Report tables and 22 image exports'):
            checks.append(dict(check=name,status='BLOCKED',detail='Snapshot failed.'))
    def suite():
        nonlocal counts,exit_code
        counts,exit_code=run_tests(root,attempt/'pytest_results.xml')
        require(tests_accepted(counts,exit_code),f'Acceptance requires >= {MIN_TESTS} tests, all passing, no skips; {counts}; pytest exit={exit_code}')
        return f'{counts["passed"]} tests passed'
    check('Offline pytest suite',suite)
    if baseline is not None:
        check('Frozen artifact preservation',lambda:(verify_hashes(root,baseline),f'{len(baseline)} files unchanged')[1])
    else:
        checks.append(dict(check='Frozen artifact preservation',status='BLOCKED',detail='No verified starting snapshot.'))
    passed=all(x['status']=='PASS' for x in checks)
    packages={}
    for name in ('pytest','numpy','pandas','scipy','scikit-learn','faiss-cpu','sentence-transformers',
                 'google-genai','pydantic','matplotlib','Pillow','PyYAML','python-dotenv','streamlit'):
        try: packages[name]=version(name)
        except PackageNotFoundError: packages[name]=None
    report=dict(package_versions=packages,timestamp_utc=datetime.now(timezone.utc).isoformat(),status='PASS' if passed else 'FAIL',
                python=platform.python_version(),platform=platform.system(),minimum_tests=MIN_TESTS,
                pytest_exit_code=exit_code,test_counts=counts,checks=checks,
                frozen_file_count=len(baseline) if baseline is not None else None,
                network_policy='Python socket audit guard in QA and pytest processes; offline model flags; not an OS sandbox.',
                limitations='No new live inference, manual re-annotation, or deployment/security certification.')
    (attempt/'qa_report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with (attempt/'qa_checks.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=['check','status','detail']);writer.writeheader();writer.writerows(checks)
    if baseline is not None:
        (attempt/'frozen_snapshot.json').write_text(json.dumps(baseline,indent=2)+'\n',encoding='utf-8')
    manifest=dict(status=report['status'],output_hashes={p.name:sha(p) for p in sorted(attempt.iterdir()) if p.is_file()})
    (attempt/'qa_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (dest/'latest_run.json').write_text(json.dumps(dict(run=attempt.name,manifest_sha256=sha(attempt/'qa_manifest.json')),indent=2)+'\n',encoding='utf-8')
    print(f'QUALITY ASSURANCE {report["status"]} — {attempt.relative_to(root)}')
    return 0 if passed else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pytest-worker',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    raise SystemExit(worker(args.pytest_worker) if args.pytest_worker else run())
