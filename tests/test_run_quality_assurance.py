"""Six offline QA tests; isolated temporary fixtures."""
import hashlib
import subprocess
import sys
import pytest
from scripts import run_quality_assurance as qa


def test_hash_verification_and_tamper(tmp_path):
    p=tmp_path/'file.txt';p.write_text('original');h=qa.sha(p)
    qa.verify_hashes(tmp_path,{'file.txt':h})
    p.write_text('changed')
    with pytest.raises(ValueError,match='changed'):qa.verify_hashes(tmp_path,{'file.txt':h})


def test_missing_empty_and_path_escape(tmp_path):
    with pytest.raises(ValueError,match='Empty'):qa.verify_hashes(tmp_path,{})
    with pytest.raises(ValueError,match='Missing'):qa.verify_hashes(tmp_path,{'missing':'0'*64})
    with pytest.raises(ValueError,match='Unsafe'):qa.verify_hashes(tmp_path,{'../outside':'0'*64})


def test_junit_counts(tmp_path):
    p=tmp_path/'results.xml'
    p.write_text('<testsuites><testsuite tests="4" failures="1" errors="1" skipped="1"><testcase/><testcase><failure/></testcase><testcase><error/></testcase><testcase><skipped/></testcase></testsuite></testsuites>')
    assert qa.parse_junit(p)==dict(total=4,passed=1,failed=1,errors=1,skipped=1)


def test_junit_mismatch_rejected(tmp_path):
    p=tmp_path/'results.xml';p.write_text('<testsuite tests="2" failures="0" errors="0" skipped="0"><testcase/></testsuite>')
    with pytest.raises(ValueError,match='mismatch'):qa.parse_junit(p)


def test_acceptance_rejects_missing_failed_skipped_or_nonzero_exit():
    c=dict(total=148,passed=148,failed=0,errors=0,skipped=0)
    assert qa.tests_accepted(c,0)
    assert not qa.tests_accepted(c,1)
    assert not qa.tests_accepted(dict(c,total=147,passed=147),0)
    for key in ('failed','errors','skipped'):
        assert not qa.tests_accepted(dict(c,passed=147,**{key:1}),0)


def test_network_guard_in_child_process():
    # Do not permanently install the guard in the test runner from this test.
    code='from scripts.run_quality_assurance import install_network_guard; import sys; install_network_guard(); sys.audit("socket.connect",None,None)'
    result=subprocess.run([sys.executable,'-c',code],cwd=qa.ROOT,capture_output=True,text=True)
    assert result.returncode!=0 and 'Offline QA blocked' in result.stderr
