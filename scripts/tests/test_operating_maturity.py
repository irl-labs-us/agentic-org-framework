"""Regression checks for opt-in knowledge and learning declarations."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from operating_records import clock, freshness, load, readiness, record_digest, validate
from operating_review import run_review

NOW = clock('2026-11-14T13:00:00Z')


def knowledge_bundle():
    bundle = load(ROOT / 'examples/operations/approved-records.json')
    evidence = next(r for r in bundle['records'] if r['id'] == 'evidence-1')
    evidence['data']['knowledge'] = {
        'classification': 'operational', 'authority_ref': 'synthetic owner decision',
        'access_scope': 'mission-1 reviewers', 'mutability': 'controlled',
        'effective_from': '2026-11-14T12:00:00Z',
        'effective_until': '2026-11-15T12:00:00Z',
        'review_at': '2026-11-15T11:00:00Z',
    }
    return bundle, evidence


def rebind(bundle, evidence):
    next(r for r in bundle['records'] if r['type'] == 'approval')['data']['bindings'][evidence['id']] = record_digest(evidence)


def learning_bundle():
    bundle, evidence = knowledge_bundle()
    finding = copy.deepcopy(evidence)
    finding.update(id='learning-1', type='finding', status='proposed')
    finding['data'] = {
        'evidence': ['evidence-1'], 'confidence': 'medium',
        'recommendation': 'Ask the owner to choose a correction',
        'learning': {'mission': 'mission-1', 'expected': 'Deny unapproved action',
                     'observed': 'Synthetic denied action explanation unclear',
                     'failure_class': 'handoff', 'root_cause': 'Missing explanation may be causal',
                     'root_cause_kind': 'hypothesis', 'impact': 'Reviewer must ask again',
                     'resolution': 'open'},
    }
    bundle['records'].append(finding)
    return bundle, finding


def test_legacy_examples_and_new_example_validate():
    for name in ['records.json', 'approved-records.json', 'learning-records.json']:
        assert validate(load(ROOT / 'examples/operations' / name)) == []


@pytest.mark.parametrize('field,value', [
    ('classification', 'secret'), ('access_scope', ''), ('authority_ref', None),
    ('mutability', 'automatic'), ('effective_from', '2026-11-14'),
    ('effective_until', '2026-11-14T12:00:00Z'), ('review_at', False),
    ('supersedes', 'mission-1'), ('supersedes', ['evidence-1']),
])
def test_invalid_knowledge_is_rejected(field, value):
    bundle, evidence = knowledge_bundle()
    evidence['data']['knowledge'][field] = value
    assert validate(bundle)


@pytest.mark.parametrize('field', ['effective_from', 'effective_until', 'review_at'])
@pytest.mark.parametrize('value', [
    '0001-01-01T00:00:00+01:00', '9999-12-31T23:59:59-01:00',
])
def test_knowledge_dates_outside_utc_range_return_validation_errors(field, value):
    bundle, evidence = knowledge_bundle()
    evidence['data']['knowledge'][field] = value
    assert f'evidence-1: invalid {field}' in validate(bundle)


@pytest.mark.parametrize('script', ['operating_records.py', 'operating_review.py'])
@pytest.mark.parametrize('defect,expected', [
    ('overflow', 'evidence-1: invalid effective_from'),
    ('malformed_type', 'learning-1: learning evidence must reference evidence or evaluation'),
])
def test_malformed_extension_input_cli_fails_without_traceback(tmp_path, script, defect, expected):
    bundle, finding = learning_bundle()
    evidence = next(r for r in bundle['records'] if r['id'] == 'evidence-1')
    if defect == 'overflow':
        evidence['data']['knowledge']['effective_from'] = '0001-01-01T00:00:00+01:00'
    else:
        evidence['type'] = []
    records = tmp_path / 'records.json'
    records.write_text(json.dumps(bundle))
    command = [sys.executable, str(ROOT / 'scripts' / script)]
    if script == 'operating_records.py':
        command += ['validate']
    else:
        config = load(ROOT / 'examples/operations/review-config.json')
        config.update(enabled=True, sources=['evidence-1'])
        config_path = tmp_path / 'review-config.json'
        config_path.write_text(json.dumps(config))
        command += ['--config', str(config_path), '--state', str(tmp_path / 'state.json')]
    result = subprocess.run(command + ['--records', str(records), '--now', NOW.isoformat()],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert expected in json.loads(result.stdout)['errors' if script == 'operating_records.py' else 'issues']
    assert 'Traceback' not in result.stderr


@pytest.mark.parametrize('field,value,issue', [
    ('effective_from', '2026-11-14T13:00:01Z', 'not yet effective'),
    ('effective_until', '2026-11-14T13:00:00Z', 'no longer effective'),
    ('review_at', '2026-11-14T13:00:00Z', 'review overdue'),
])
def test_temporal_boundaries_surface_in_readiness_and_advisory_review(tmp_path, field, value, issue):
    bundle, evidence = knowledge_bundle()
    evidence['data']['knowledge'][field] = value
    rebind(bundle, evidence)
    assert validate(bundle) == []
    assert not readiness(bundle, NOW)['complete']
    assert any(issue in item for item in freshness(bundle, NOW))
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    review = run_review(config, bundle, tmp_path / 'state.json', NOW)
    assert any(issue in item for item in review['issues'])
    assert review['status'] == 'reviewed'  # advisory findings do not make a blocking gate


def test_effective_start_is_inclusive_and_metadata_changes_invalidate_binding():
    bundle, evidence = knowledge_bundle()
    evidence['data']['knowledge']['effective_from'] = NOW.isoformat()
    assert not readiness(bundle, NOW)['approved']
    rebind(bundle, evidence)
    result = readiness(bundle, NOW)
    assert result['approved'] and not result['authenticated']


def test_superseded_history_is_retained_without_staling_current_evidence():
    bundle, evidence = knowledge_bundle()
    history = copy.deepcopy(evidence)
    history.update(id='evidence-old', status='superseded')
    history['data']['knowledge']['effective_from'] = '2026-11-13T12:00:00Z'
    history['data']['knowledge']['effective_until'] = '2026-11-14T12:00:00Z'
    evidence['data']['knowledge']['supersedes'] = history['id']
    bundle['records'].append(history)
    rebind(bundle, evidence)
    before = copy.deepcopy(history)
    assert validate(bundle) == []
    assert readiness(bundle, NOW)['complete']
    assert history == before
    assert not any('no longer effective' in item for item in freshness(bundle, clock('2026-11-13T13:00:00Z')) if item.startswith('evidence-old:'))
    history['data']['knowledge']['supersedes'] = evidence['id']
    assert any('cyclic' in item for item in validate(bundle))


def test_self_supersession_is_rejected():
    bundle, evidence = knowledge_bundle()
    evidence['data']['knowledge']['supersedes'] = evidence['id']
    assert any('cyclic' in item for item in validate(bundle))


@pytest.mark.parametrize('extension', ['knowledge', 'learning'])
@pytest.mark.parametrize('value', [None, [], 'text', False])
def test_malformed_extensions_fail_without_traceback(extension, value):
    bundle, finding = learning_bundle()
    row = finding if extension == 'learning' else bundle['records'][3]
    row['data'][extension] = value
    assert validate(bundle)


@pytest.mark.parametrize('field,value', [
    ('mission', 'evidence-1'), ('decision', 'evidence-1'), ('regression', 'missing'),
    ('root_cause_kind', 'proven'), ('resolution', []), ('expected', ''),
])
def test_learning_has_typed_references_and_explicit_hypotheses(field, value):
    bundle, finding = learning_bundle()
    finding['data']['learning'][field] = value
    assert validate(bundle)


@pytest.mark.parametrize('value', [[], {}])
@pytest.mark.parametrize('record_id', ['evidence-1', 'regression-1'])
def test_learning_rejects_malformed_referenced_record_types(value, record_id):
    bundle = load(ROOT / 'examples/operations/learning-records.json')
    finding = next(r for r in bundle['records'] if r['id'] == 'learning-1')
    finding['data']['evidence'].append('regression-1')
    next(r for r in bundle['records'] if r['id'] == record_id)['type'] = value
    errors = validate(bundle)
    assert f'{record_id}: unknown type' in errors
    assert 'learning-1: learning evidence must reference evidence or evaluation' in errors


def test_learning_stays_advisory_and_verified_requires_decision_and_passed_regression():
    bundle, finding = learning_bundle()
    evidence = bundle['records'][3]
    rebind(bundle, evidence)
    assert validate(bundle) == []
    assert readiness(bundle, NOW)['complete']  # open learning does not silently block
    learning = finding['data']['learning']
    learning['resolution'] = 'verified'
    assert validate(bundle)
    learning['decision'] = 'decision-1'
    evaluation = copy.deepcopy(evidence)
    evaluation.update(id='regression-1', type='evaluation', status='failed')
    evaluation['data'] = {'candidate': 'fixture-corrected', 'result': 'failed',
                          'cases': ['case-1'], 'limits': ['synthetic supplied output']}
    bundle['records'].append(evaluation)
    learning['regression'] = evaluation['id']
    assert validate(bundle)
    evaluation['status'] = 'passed'
    evaluation['data']['result'] = 'passed'
    assert validate(bundle)  # a passing regression cannot approve its correction
    next(r for r in bundle['records'] if r['id'] == 'decision-1')['status'] = 'approved'
    assert validate(bundle) == []
    assert readiness(bundle, NOW)['complete']
    finding['data']['evidence'] = ['mission-1']
    assert validate(bundle)


def test_installed_validator_and_learning_example_work_together(tmp_path):
    from template_quality import matrix_config
    config = matrix_config('lightweight', 'single-human', 'custom')
    (tmp_path / '.agentic-org.json').write_text(json.dumps(config))
    installed = subprocess.run(
        [sys.executable, str(ROOT / 'scripts/scaffold_framework.py'),
         '--target', str(tmp_path), '--apply'], capture_output=True, text=True)
    assert installed.returncode == 0, installed.stdout + installed.stderr
    fixture = tmp_path / 'examples/operations/learning-records.json'
    assert fixture.exists()
    command = [sys.executable, str(tmp_path / 'scripts/operating_records.py'),
               'validate', '--records', str(fixture)]
    checked = subprocess.run(command, capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    bundle = json.loads(fixture.read_text())
    next(r for r in bundle['records'] if r['type'] == 'finding')['data']['learning']['resolution'] = 'verified'
    fixture.write_text(json.dumps(bundle))
    rejected = subprocess.run(command, capture_output=True, text=True)
    assert rejected.returncode == 1
    assert 'approved corrective decision' in rejected.stdout
    assert 'Traceback' not in rejected.stderr
