import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from eval_reminders import run_reminders
from operating_records import clock


@pytest.fixture
def project(tmp_path):
    config = json.loads((ROOT/'examples/operations/eval-review-config.json').read_text())
    config['enabled'] = True
    data = dict(project_id='customer', applicable=True, stage='Build', entered_at='2026-01-05T10:00:00Z')

    def poll(now, event=None, eid=None):
        return run_reminders(config, {'customer_evals': data}, tmp_path/'state', clock(now), event, eid)

    return config, data, poll


def test_inactive_and_removed(project, tmp_path):
    cfg, data, poll = project
    now = '2026-01-05T12:00:00Z'
    cfg['enabled'] = False
    assert poll(now)['status'] == 'disabled'
    cfg['enabled'] = True
    del data['applicable']
    assert poll(now)['status'] == 'unresolved'
    data['applicable'] = False
    assert poll(now, 'incident', '1')['status'] == 'not_applicable'
    assert not list(tmp_path.iterdir())
    data['applicable'] = True
    poll(now)
    original = (tmp_path/'state').read_bytes()
    data['applicable'] = False
    assert not poll('2026-01-19T14:00:00Z', 'release', '2')['notifications']
    assert (tmp_path/'state').read_bytes() == original


def test_handoff_restart_and_risk(project):
    _, data, poll = project
    for now in ('12:00', '12:15', '14:00'):
        result = poll(f'2026-01-05T{now}:00Z')
        assert result['next_due'] == '2026-01-12T14:00:00+00:00'
        assert len(result['outbox']) == 1
    data.update(stage='Launch', entered_at='2026-01-06T11:00:00Z')
    launch = poll('2026-01-06T12:00:00Z')
    assert launch['cadence'] == 'daily' and launch['notifications']
    assert poll('2026-01-06T14:00:00Z')['status'] == 'not_due'
    assert poll('2026-01-07T14:00:00Z')['notifications'][0]['reasons'] == ['triage']
    data.update(stage='Iterate', entered_at='2026-01-08T11:00:00Z')
    assert poll('2026-01-08T12:00:00Z')['cadence'] == 'daily'
    assert poll('2026-01-12T14:00:00Z')['next_due'] == '2026-01-19T14:00:00+00:00'
    assert poll('2026-01-13T12:00:00Z')['cadence'] == 'weekly'
    data['risk_hold'] = True
    assert poll('2026-01-13T13:00:00Z')['cadence'] == 'daily'
    data['risk_hold'] = False
    assert poll('2026-01-13T15:00:00Z')['cadence'] == 'weekly'
    data.update(stage='Build', entered_at='2026-01-14T11:00:00Z')
    assert poll('2026-01-14T12:00:00Z')['notifications'][0]['stage'] == 'Build'


def test_month_and_catchup(project):
    cfg, data, poll = project
    cfg['weekday'] = 6
    data['stage'] = 'Iterate'
    poll('2026-01-25T14:00:00Z')
    item = poll('2026-02-01T14:00:00Z')['notifications']
    assert len(item) == 1 and set(item[0]['reasons']) == {'triage', 'calibration'}
    assert not poll('2026-02-01T14:15:00Z')['notifications']
    # Catch up the missed triage without losing today's independent monthly or weekly slots.
    catchup = poll('2026-03-01T13:00:00Z')
    assert catchup['notifications'][0]['reasons'] == ['triage']
    assert catchup['next_due'] == '2026-03-01T14:00:00+00:00'
    assert set(poll('2026-03-01T14:00:00Z')['notifications'][0]['reasons']) == {'triage', 'calibration'}


def test_missing_stage_warning_and_retention(project):
    _, data, poll = project
    data['stage'] = 'unknown'
    first = poll('2026-01-05T12:00:00Z')
    assert first['notifications'] and first['next_due'] is None
    data['stage'] = 'Build'
    scheduled = poll('2026-01-05T13:00:00Z')['next_due']
    del data['entered_at']
    invalid = poll('2026-01-06T13:00:00Z')
    assert invalid['notifications'] and invalid['next_due'] == scheduled
    assert not poll('2026-01-07T13:00:00Z')['notifications']
    assert poll(scheduled)['notifications'][0]['reasons'] == ['triage']


def test_override_and_dst(project):
    cfg, _, poll = project
    cfg.update(overrides={'Build': 'daily'}, time='02:30')
    assert poll('2026-03-07T14:00:00Z')['next_due'] == '2026-03-08T07:30:00+00:00'
    assert poll('2026-03-08T07:30:00Z')['next_due'] == '2026-03-09T06:30:00+00:00'
    cfg['time'] = '01:30'
    assert poll('2026-10-31T14:00:00Z')['next_due'] == '2026-11-01T05:30:00+00:00'
    assert poll('2026-11-01T05:30:00Z')['notifications']
    assert not poll('2026-11-01T06:30:00Z')['notifications']


def test_event_cli(project, tmp_path):
    cfg, data, _ = project
    data['stage'] = 'Design'
    (tmp_path/'records').write_text(json.dumps({'customer_evals': data}))
    (tmp_path/'config').write_text(json.dumps(cfg))
    args = [sys.executable, str(ROOT/'scripts/operating_review.py'), '--eval-config', 'config',
            '--records', 'records', '--event', 'design', '--event-id', 'walkthrough-1',
            '--now', '2026-01-05T15:00:00Z']
    first = json.loads(subprocess.check_output(args, cwd=tmp_path))
    assert len(first['notifications']) == 1 and first['next_due'] is None
    assert not json.loads(subprocess.check_output(args, cwd=tmp_path))['notifications']
    assert (tmp_path/'docs/operations/eval-review-state.json').exists()
    assert not (tmp_path/'docs/operations/review-state.json').exists()


def test_separate_state_and_budget(project):
    cfg, data, poll = project
    now = '2026-01-05T15:00:00Z'
    poll(now)
    data['project_id'] = 'other'
    with pytest.raises(ValueError, match='separate'):
        poll(now)
    cfg['max_cost'] = 1
    with pytest.raises(ValueError, match='zero-cost'):
        poll(now)


def test_conflicting_stage_cannot_relax_hold(project):
    _, data, poll = project
    data['risk_hold'] = True
    poll('2026-01-05T12:00:00Z')
    data.update(stage='Define', risk_hold=False)
    result = poll('2026-01-05T12:30:00Z')
    assert result['invalid_stage'] and result['stage'] == 'Build'
    assert result['risk_hold'] and result['cadence'] == 'daily'
    data['entered_at'] = '2026-01-05T12:45:00Z'
    assert poll('2026-01-05T13:00:00Z')['cadence'] == 'events'


def test_outbox_handoff_and_state_limit(project, tmp_path):
    from operating_review import archive_outbox
    config, _, poll = project
    now = '2026-01-05T12:00:00Z'
    poll(now)
    archive_outbox(tmp_path/'state', tmp_path/'archived', 'handoff-1')
    assert poll(now)['last_outbox_handoff']['reference'] == 'handoff-1'
    before = (tmp_path/'state').read_bytes()
    config['owner'] = 'x' * 1_999_000
    with pytest.raises(ValueError, match='capacity'):
        poll(now, 'change', 'version-2')
    assert (tmp_path/'state').read_bytes() == before


def test_contended_event_requests_retry_and_deduplicates(project, tmp_path):
    import fcntl

    cfg, data, _ = project
    (tmp_path / 'records').write_text(json.dumps({'customer_evals': data}))
    (tmp_path / 'config').write_text(json.dumps(cfg))
    args = [sys.executable, str(ROOT / 'scripts/operating_review.py'),
            '--eval-config', 'config', '--records', 'records', '--state', 'state',
            '--now', '2026-01-05T15:00:00Z']
    subprocess.check_output(args, cwd=tmp_path)
    event = args + ['--event', 'incident', '--event-id', 'incident-42']
    with (tmp_path / 'state.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert json.loads(subprocess.check_output(args, cwd=tmp_path))['status'] == 'overlap'
        attempt = subprocess.run(event, cwd=tmp_path, capture_output=True)
        assert attempt.returncode == 75
        assert json.loads(attempt.stdout)['status'] == 'overlap'
    retry = json.loads(subprocess.check_output(event, cwd=tmp_path))
    assert retry['notifications'][0]['reasons'] == ['incident (incident-42)']
    assert not json.loads(subprocess.check_output(event, cwd=tmp_path))['notifications']
