"""Regression checks for opt-in knowledge and learning declarations."""
import copy
import json
import os
import subprocess
import sys
from unittest.mock import patch
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from operating_records import clock, freshness, load, readiness, record_digest, startup, validate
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
    if script == 'operating_review.py' and defect == 'malformed_type':
        expected = 'evidence-1: unknown type'  # invalid base structure fails before scoped extension checks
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
    config['modules']['operating_records'] = True
    (tmp_path / '.agentic-org.json').write_text(json.dumps(config))
    installed = subprocess.run(
        [sys.executable, str(ROOT / 'scripts/scaffold_framework.py'),
         '--target', str(tmp_path), '--apply'], capture_output=True, text=True)
    assert installed.returncode == 0, installed.stdout + installed.stderr
    assert not (tmp_path / 'examples').exists()  # reference examples stay in the framework
    fixture = tmp_path / 'learning-records.json'
    fixture.write_text((ROOT / 'examples/operations/learning-records.json').read_text())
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


def test_unrelated_malformed_learning_does_not_suppress_current_checks(tmp_path):
    bundle, finding = learning_bundle()
    evidence = next(r for r in bundle['records'] if r['id'] == 'evidence-1')
    rebind(bundle, evidence)
    finding['data']['learning']['expected'] = ''
    assert validate(bundle)  # whole-bundle validation remains strict
    assert readiness(bundle, NOW)['complete']
    assert startup(bundle, NOW)['current_mission']['id'] == 'mission-1'
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    review = run_review(config, bundle, tmp_path / 'state.json', NOW)
    assert review['status'] == 'reviewed' and review['issues'] == []
    assert any('expected' in item for item in review['diagnostics'])
    mission = next(r for r in bundle['records'] if r['id'] == 'mission-1')
    mission['links'].append(finding['id'])
    assert any('expected' in item for item in readiness(bundle, NOW)['issues'])
    mission['links'].remove(finding['id'])
    evidence['data']['kind'] = 'unknown'
    review = run_review(config, bundle, tmp_path / 'unknown.json', NOW)
    assert any('evidence unknown' in item for item in review['issues'])
    assert any('expected' in item for item in review['diagnostics'])


def test_failed_selected_extension_review_retries_immediately_after_correction(tmp_path):
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    state = tmp_path / 'state.json'
    original = copy.deepcopy(evidence['data']['knowledge'])
    evidence['data']['knowledge'] = None
    failed = run_review(config, bundle, state, NOW)
    assert failed['status'] == 'failed'
    assert clock(failed['next_due']) <= NOW
    assert not readiness(bundle, NOW)['complete']
    # Older failed-review state may still contain a future deadline.
    persisted = load(state)
    persisted['next_due'] = '2026-11-16T14:00:00Z'
    state.write_text(json.dumps(persisted))
    evidence['data']['knowledge'] = original
    corrected = run_review(config, bundle, state, NOW)
    assert corrected['status'] == 'reviewed'
    assert corrected['last_success'] == NOW.isoformat()
    assert corrected['issues'] == []


def test_selected_malformed_metadata_does_not_hide_other_selected_telemetry(tmp_path):
    bundle, evidence = knowledge_bundle()
    stale = copy.deepcopy(evidence)
    stale['id'] = 'stale-telemetry'
    stale['data'].pop('knowledge')
    stale['data']['max_age_seconds'] = 1
    bundle['records'].append(stale)
    evidence['data']['knowledge']['effective_from'] = 'invalid'
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1', 'stale-telemetry'])
    review = run_review(config, bundle, tmp_path / 'state.json', NOW)
    assert review['status'] == 'failed'
    assert any('invalid effective_from' in item for item in review['issues'])
    assert 'stale-telemetry: stale telemetry' in review['issues']


def test_historical_extension_cycles_are_scoped_but_reachable_cycles_still_block():
    bundle, evidence = knowledge_bundle()
    for rid, predecessor in [('history-a', 'history-b'), ('history-b', 'history-a')]:
        row = copy.deepcopy(evidence)
        row.update(id=rid, status='superseded')
        row['data']['knowledge']['supersedes'] = predecessor
        bundle['records'].append(row)
    rebind(bundle, evidence)
    assert validate(bundle)
    assert readiness(bundle, NOW)['complete']
    evidence['data']['knowledge']['supersedes'] = 'history-a'
    rebind(bundle, evidence)
    assert any('cyclic' in issue for issue in readiness(bundle, NOW)['issues'])


def test_unrelated_base_contract_errors_still_fail_closed():
    bundle, finding = learning_bundle()
    finding['owner'] = ''
    assert readiness(bundle, NOW)['errors']
    finding['owner'] = 'Example owner'
    finding['id'] = []
    assert readiness(bundle, NOW)['errors']


def test_mission_only_malformed_metadata_also_retries_after_correction(tmp_path):
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['strategy-1'])
    original = copy.deepcopy(evidence['data']['knowledge'])
    evidence['data']['knowledge'] = None
    state = tmp_path / 'state.json'
    failed = run_review(config, bundle, state, NOW)
    assert failed['status'] == 'failed'
    assert failed['last_success'] is None
    assert clock(failed['next_due']) <= NOW
    evidence['data']['knowledge'] = original
    corrected = run_review(config, bundle, state, NOW)
    assert corrected['status'] == 'reviewed' and corrected['issues'] == []


@pytest.mark.parametrize('prior_state', [True, False])
def test_expanded_advisory_diagnostics_do_not_block_current_state(tmp_path, prior_state):
    bundle, finding = learning_bundle()
    evidence = next(r for r in bundle['records'] if r['id'] == 'evidence-1')
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    state = tmp_path / 'state.json'
    if prior_state:
        run_review(config, bundle, state, NOW)
    finding['id'] = 'x' * 350_000
    finding['data']['learning'] = {}
    assert len(json.dumps(bundle).encode()) < 2_000_000
    config['sources'].append('missing-current-source')
    result = run_review(config, bundle, state, NOW, force=True)
    assert len(json.dumps(result['diagnostics']).encode()) > 2_000_000
    assert result['status'] == 'reviewed'
    assert result['notifications'] and 'missing source: missing-current-source' in result['issues']
    persisted = load(state)
    assert persisted == dict(result, diagnostics=[])
    assert persisted['diagnostics_count'] == len(result['diagnostics'])
    assert state.stat().st_size < 2_000_000
    assert not run_review(config, bundle, state, NOW, force=True)['notifications']
    assert not [p for p in tmp_path.glob('state.json.*') if p.suffix != '.lock']
    finding['id'] = 'learning-1'
    finding['data']['learning'] = copy.deepcopy(learning_bundle()[1]['data']['learning'])
    recovered = run_review(config, bundle, state, NOW, force=True)
    assert load(state) == recovered
    assert recovered['status'] == 'reviewed'


def test_pre_persistence_runtime_failure_preserves_cadence_and_requires_force(tmp_path):
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    state = tmp_path / 'state.json'
    run_review(config, bundle, state, NOW)
    before = state.read_bytes()
    with patch('operating_review.time.monotonic', side_effect=[0, 31]):
        with pytest.raises(ValueError, match='runtime budget'):
            run_review(config, bundle, state, NOW, force=True)
    assert state.read_bytes() == before
    assert run_review(config, bundle, state, NOW)['status'] == 'not_due'
    assert run_review(config, bundle, state, NOW, force=True)['status'] == 'reviewed'


@pytest.mark.parametrize('with_knowledge', [True, False])
def test_readiness_builds_one_extension_context_for_many_approvals(with_knowledge):
    from operating_records import extension_context
    bundle, evidence = knowledge_bundle()
    if not with_knowledge:
        evidence['data'].pop('knowledge')
    rebind(bundle, evidence)
    approval = next(r for r in bundle['records'] if r['type'] == 'approval')
    for number in range(50):
        extra = copy.deepcopy(approval)
        extra['id'] = f'approval-{number + 2}'
        bundle['records'].append(extra)
    with patch('operating_records.extension_context', wraps=extension_context) as prepare:
        assert readiness(bundle, NOW)['complete']
    assert prepare.call_count == 1


def test_required_approval_metadata_failure_retries_but_valid_replacement_wins(tmp_path):
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    approval = next(r for r in bundle['records'] if r['type'] == 'approval')
    replacement = copy.deepcopy(approval)
    replacement['id'] = 'replacement-approval'
    approval['data']['knowledge'] = None
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['strategy-1'])
    state = tmp_path / 'state.json'
    failed = run_review(config, bundle, state, NOW)
    assert failed['status'] == 'failed'
    assert any('approval' in item for item in readiness(bundle, NOW)['validation_errors'])
    assert clock(failed['next_due']) <= NOW
    bundle['records'].append(replacement)
    assert readiness(bundle, NOW)['complete']
    corrected = run_review(config, bundle, state, NOW)
    assert corrected['status'] == 'reviewed' and corrected['issues'] == []
    assert corrected['diagnostics']  # invalid old declaration stays visible


def test_distinct_evidence_roots_reuse_shared_history_cycle_analysis():
    from operating_records import extension_context, validate_extensions
    bundle, evidence = knowledge_bundle()
    rows = bundle['records']
    for number in range(100):
        history = copy.deepcopy(evidence)
        history['id'] = f'history-{number}'
        if number < 99:
            history['data']['knowledge']['supersedes'] = f'history-{number + 1}'
        rows.append(history)
    roots = []
    for number in range(50):
        root = copy.deepcopy(evidence)
        root['id'] = f'root-{number}'
        root['data']['knowledge']['supersedes'] = 'history-0'
        roots.append(root['id'])
        rows.append(root)
    class CountingEdges(dict):
        reads = 0
        def __getitem__(self, key):
            self.reads += 1
            return super().__getitem__(key)
    context = list(extension_context(rows))
    counted = CountingEdges(context[1])
    context[1] = counted
    for rid in roots:
        assert validate_extensions(rows, selected_ids={rid}, context=tuple(context)) == []
    assert counted.reads <= 150  # independent roots must not each walk the 100-node tail
    next(r for r in rows if r['id'] == 'history-99')['data']['knowledge']['supersedes'] = 'history-50'
    cyclic = extension_context(rows)
    assert any('cyclic' in item for item in validate_extensions(rows, selected_ids={'root-0'}, context=cyclic))


def test_full_outbox_has_explicit_lossless_archive_recovery(tmp_path):
    from operating_review import archive_outbox
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['evidence-1'])
    state = tmp_path / 'state.json'
    run_review(config, bundle, state, NOW)
    original = load(state)
    original['outbox'] = [{'issues': ['x' * 1_970_000]}]
    state.write_text(json.dumps(original, indent=2) + '\n')
    assert state.stat().st_size < 2_000_000
    config['sources'] = ['missing-' + 'y' * 35_000]
    before = state.read_bytes()
    with pytest.raises(ValueError, match='review state exceeds'):
        run_review(config, bundle, state, NOW, force=True)
    assert state.read_bytes() == before
    archive = tmp_path / 'archive.json'
    assert archive_outbox(state, archive, 'consumer-receipt-1')['status'] == 'outbox_archived'
    assert load(archive) == original['outbox']
    drained = load(state)
    assert drained == dict(original, outbox=[], last_outbox_handoff=drained['last_outbox_handoff'])
    assert drained['last_outbox_handoff']['reference'] == 'consumer-receipt-1'
    result = run_review(config, bundle, state, NOW, force=True)
    assert result['status'] == 'reviewed' and len(result['outbox']) == 1
    assert result['notifications']
    assert result['last_outbox_handoff'] == drained['last_outbox_handoff']
    assert not run_review(config, bundle, state, NOW, force=True)['notifications']


def test_outbox_archive_recovers_interruption_without_overwriting(tmp_path):
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    original = {'outbox': [{'issues': ['retained']}], 'issue_digest': 'keep-dedupe', 'next_due': NOW.isoformat()}
    atomic_write(state, original)
    before = state.read_bytes()
    def interrupt(path, value, **kwargs):
        if Path(path) == state:
            raise OSError('synthetic state replacement failure')
        return atomic_write(path, value, **kwargs)
    with patch('operating_review.atomic_write', side_effect=interrupt):
        with pytest.raises(OSError, match='synthetic'):
            archive_outbox(state, archive, 'consumer-receipt-1')
    assert state.read_bytes() == before
    assert load(archive) == original['outbox']
    assert archive_outbox(state, archive, 'consumer-receipt-1')['status'] == 'outbox_archived'
    assert load(state) == dict(original, outbox=[], last_outbox_handoff=load(state)['last_outbox_handoff'])
    assert archive_outbox(state, archive, 'consumer-receipt-1')['status'] == 'outbox_empty'


@pytest.mark.parametrize('alias', ['state', 'lock', 'symlink', 'hardlink', 'symlink_loop'])
def test_outbox_archive_rejects_state_and_lock_aliases(tmp_path, alias):
    from operating_review import archive_outbox, atomic_write
    state = tmp_path / 'state.json'
    atomic_write(state, {'outbox': [{'issues': ['retained']}]})
    lock = Path(str(state) + '.lock')
    lock.touch()
    archive = tmp_path / 'alias.json'
    if alias == 'state': archive = state
    elif alias == 'lock': archive = lock
    elif alias == 'symlink': archive.symlink_to(state)
    elif alias == 'symlink_loop': archive.symlink_to(archive)
    else: os.link(state, archive)
    before = state.read_bytes()
    with pytest.raises(ValueError, match='distinct|cannot be resolved'):
        archive_outbox(state, archive, 'consumer-receipt-1')
    assert state.read_bytes() == before


def test_outbox_archive_refuses_racing_file_and_cli_can_drain(tmp_path):
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    original = {'outbox': [{'issues': ['retained']}], 'issue_digest': 'keep-dedupe'}
    atomic_write(state, original)
    def race(source, destination):
        Path(destination).write_text('different owner content')
        raise FileExistsError('synthetic race')
    with patch('operating_review.os.link', side_effect=race):
        with pytest.raises(ValueError, match='different content'):
            archive_outbox(state, archive, 'consumer-receipt-1')
    assert archive.read_text() == 'different owner content'
    assert load(state) == original
    destination = tmp_path / 'cli-archive.json'
    result = subprocess.run([sys.executable, str(ROOT / 'scripts/operating_review.py'),
                             '--state', str(state), '--archive-outbox', str(destination), '--handoff-ref', 'consumer-receipt-1'],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)['status'] == 'outbox_archived'
    assert load(destination) == original['outbox']
    assert load(state) == dict(original, outbox=[], last_outbox_handoff=load(state)['last_outbox_handoff'])


def test_outbox_archive_respects_existing_review_lock(tmp_path):
    import fcntl
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    atomic_write(state, {'outbox': [{'issues': ['retained']}]})
    before = state.read_bytes()
    with open(str(state) + '.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert archive_outbox(state, archive, 'consumer-receipt-1')['status'] == 'overlap'
    assert state.read_bytes() == before and not archive.exists()


@pytest.mark.parametrize('reference', [None, '', '   ', 1, 'x' * 1025])
def test_pending_outbox_requires_explicit_handoff_before_archival(tmp_path, reference):
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    atomic_write(state, {'outbox': [{'issues': ['pending']}]})
    before = state.read_bytes()
    with pytest.raises(ValueError, match='handoff reference'):
        archive_outbox(state, archive, reference)
    assert state.read_bytes() == before and not archive.exists()


def test_changed_outbox_requires_new_archive_after_interruption(tmp_path):
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    old = [{'issues': ['already handed off']}]
    atomic_write(archive, old)
    current = {'outbox': old + [{'issues': ['new pending notice']}]}
    atomic_write(state, current)
    with pytest.raises(ValueError, match='different content'):
        archive_outbox(state, archive, 'receipt-for-all')
    assert load(state) == current and load(archive) == old
    new_archive = tmp_path / 'new-archive.json'
    result = archive_outbox(state, new_archive, 'receipt-for-all')
    assert load(new_archive) == current['outbox']
    assert result['archive_sha256'] == load(state)['last_outbox_handoff']['archive_sha256']


def test_generated_state_reserves_space_for_handoff_metadata(tmp_path):
    from operating_review import HANDOFF_RESERVE_BYTES, archive_outbox, serialized_size
    from operating_records import MAX_JSON_BYTES
    bundle, evidence = knowledge_bundle()
    rebind(bundle, evidence)
    config = load(ROOT / 'examples/operations/review-config.json')
    config.update(enabled=True, sources=['missing'])
    state = tmp_path / 'state.json'
    result = run_review(config, bundle, state, NOW)
    assert serialized_size(load(state)) <= MAX_JSON_BYTES - HANDOFF_RESERVE_BYTES
    archive_outbox(state, tmp_path / 'archive.json', 'receipt')
    result = run_review(config, bundle, state, NOW, force=True)
    snapshot = load(state)
    assert snapshot['last_outbox_handoff'] == result['last_outbox_handoff']
    without = {k: v for k, v in snapshot.items() if k != 'last_outbox_handoff'}
    assert serialized_size(without) <= MAX_JSON_BYTES - HANDOFF_RESERVE_BYTES


def test_legacy_state_without_handoff_capacity_fails_before_archive(tmp_path):
    from operating_review import archive_outbox, atomic_write, serialized_size
    from operating_records import MAX_JSON_BYTES
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    original = {'outbox': [{}], 'retained': ''}
    original['retained'] = 'x' * (MAX_JSON_BYTES - serialized_size(original))
    atomic_write(state, original)
    assert state.stat().st_size == MAX_JSON_BYTES
    before = state.read_bytes()
    for _ in range(2):
        with pytest.raises(ValueError, match='owner-reviewed restore/reduction'):
            archive_outbox(state, archive, 'receipt')
        assert state.read_bytes() == before and not archive.exists()


def test_serialized_handoff_metadata_is_bounded_before_archive(tmp_path):
    from operating_review import archive_outbox, atomic_write
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    atomic_write(state, {'outbox': [{}]})
    before = state.read_bytes()
    with patch('operating_review.HANDOFF_RESERVE_BYTES', 10):
        with pytest.raises(ValueError, match='handoff metadata exceeds'):
            archive_outbox(state, archive, 'receipt')
    assert state.read_bytes() == before and not archive.exists()


def test_reserved_boundary_snapshot_can_archive_small_queue(tmp_path):
    from operating_review import archive_outbox, atomic_write, serialized_size, HANDOFF_RESERVE_BYTES
    from operating_records import MAX_JSON_BYTES
    state, archive = tmp_path / 'state.json', tmp_path / 'archive.json'
    original = {'outbox': [{}], 'retained': ''}
    original['retained'] = 'x' * (MAX_JSON_BYTES - HANDOFF_RESERVE_BYTES - serialized_size(original))
    atomic_write(state, original)
    result = archive_outbox(state, archive, 'r' * 1024)
    assert result['status'] == 'outbox_archived'
    recovered = load(state)
    assert recovered['retained'] == original['retained'] and recovered['outbox'] == []
    assert load(archive) == original['outbox']
    assert state.stat().st_size <= MAX_JSON_BYTES
