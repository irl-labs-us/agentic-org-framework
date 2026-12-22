"""Opt-in local reminders. Never collect traces, execute evals or contact a provider."""
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from operating_records import instant
from operating_review import locked_state, save_state

DEFAULTS = {'Discover': 'events', 'Define': 'events', 'Design': 'events',
            'Build': 'weekly', 'Launch': 'weekly', 'Iterate': 'weekly'}
EVENTS = ('kickoff', 'approval', 'design', 'release', 'incident', 'change', 'threshold')


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def settings(config):
    if not isinstance(config, dict) or config.get('schema_version') != 1 or type(config.get('enabled')) is not bool:
        raise ValueError('eval config requires schema_version 1 and boolean enabled')
    if not config['enabled']:
        return False
    for key in ('owner', 'destination', 'capability', 'evidence_ref', 'required_response', 'timezone', 'time'):
        if not nonempty(config.get(key)):
            raise ValueError(f'missing eval config {key}')
    if config.get('max_cost') != 0 or config.get('permitted_actions') != ['recommend']:
        raise ValueError('only zero-cost recommendations are supported')
    if type(config.get('max_runtime_seconds')) not in (int, float) or not 0 < config['max_runtime_seconds'] <= 300:
        raise ValueError('runtime must be positive and at most 300 seconds')
    if type(config.get('weekday')) is not int or not 0 <= config['weekday'] <= 6:
        raise ValueError('weekday must be 0 (Monday) through 6')
    ZoneInfo(config['timezone'])
    if datetime.strptime(config['time'], '%H:%M').strftime('%H:%M') != config['time']:
        raise ValueError('time must be HH:MM')
    overrides = config.get('overrides', {})
    if not isinstance(overrides, dict) or any(stage not in DEFAULTS or kind not in ('events', 'weekly', 'daily') for stage, kind in overrides.items()):
        raise ValueError('invalid stage or cadence override')
    return True


def calendar(config, stage, launch, hold, now, reviewed):
    """Compute each stream separately, respecting seven local launch dates, even across DST."""
    zone = ZoneInfo(config['timezone'])
    today = now.astimezone(zone).date()
    at = datetime.strptime(config['time'], '%H:%M').time()
    end = instant(launch).astimezone(zone).date() + timedelta(days=7) if launch else today
    normal = config.get('overrides', {}).get(stage, DEFAULTS.get(stage, 'events'))

    def cadence(day):
        return 'daily' if hold or day < end else normal

    due = {}
    for offset in range(33):
        day = today + timedelta(days=offset)
        # First occurrence for repeated hours, normalize skipped hours by round-tripping via UTC.
        when = datetime.combine(day, at, zone).astimezone(timezone.utc)
        if when <= now or (offset == 0 and reviewed == today.isoformat()):
            continue
        kind = cadence(day)
        if kind == 'daily' or (kind == 'weekly' and day.weekday() == config['weekday']):
            due.setdefault('triage', when.isoformat())
        if stage == 'Iterate' and day.day == 1:
            due.setdefault('calibration', when.isoformat())
    return cadence(today), due


def transition(data, state, now):
    stage = data.get('stage')
    entered = data.get('entered_at')
    if not isinstance(stage, str) or stage not in DEFAULTS or not nonempty(entered):
        return None
    try:
        start = instant(entered)
    except ValueError:
        return None
    if start > now:
        return None
    if state.get('entered_at'):
        previous = instant(state['entered_at'])
        if start < previous or (start == previous and stage != state.get('stage')):
            return None
    return stage, start.isoformat()


def advance(config, data, state, now, event, event_id):
    current = transition(data, state, now)
    previous = state.get('stage'), state.get('entered_at')
    changed = current is not None and current != previous
    stage, entered = current or previous
    reasons = []
    launch = state.get('launch')
    if not current and not state.get('invalid_stage'):
        reasons.append('Set a valid project stage and timezone-bearing entered_at')
    if changed:
        reasons.append(f"Stage handoff from {previous[0] or 'unconfigured'} to {stage}")
        if stage == 'Launch':
            launch = entered

    hold = data.get('risk_hold', state.get('risk_hold', False))
    if type(hold) is not bool:
        raise ValueError('risk_hold must be boolean')
    # Stale or incomplete stage data must never relax an existing hold.
    if not current and state.get('risk_hold'):
        hold = True
    if hold != state.get('risk_hold', False):
        reasons.append('Risk hold started' if hold else 'Risk hold cleared')

    past = {} if changed else state.get('due', {})
    triggered = [key for key, value in past.items() if instant(value) <= now]
    reasons.extend(triggered)
    # A handoff satisfies today's review. Catch-up alone leaves today's later slots intact.
    today = now.astimezone(ZoneInfo(config['timezone'])).date()
    reviewed = state.get('reviewed')
    if changed or hold != state.get('risk_hold', False):
        reviewed = today.isoformat()
        if stage == 'Iterate' and today.day == 1 and 'calibration' not in reasons:
            reasons.append('calibration')
    kind, due = calendar(config, stage, launch, hold, now, reviewed)

    events = state.get('events', [])
    if event and [event, event_id] not in events:
        reasons.append(f'{event} ({event_id})')
        events = (events + [[event, event_id]])[-100:]
    next_due = min(due.values(), default=None)
    result = dict(eval_project=data['project_id'], stage=stage, entered_at=entered,
                  launch=launch, risk_hold=hold, invalid_stage=current is None, cadence=kind,
                  due=due, next_due=next_due, events=events, reviewed=reviewed)
    notifications = []
    if reasons:
        item = {key: config[key] for key in ('owner', 'destination', 'capability', 'evidence_ref', 'required_response')}
        item.update(type='eval_reminder', project_id=data['project_id'], stage=stage,
                    reasons=reasons, due_at=min((past[k] for k in triggered), default=now.isoformat()),
                    next_due=next_due, cadence=kind)
        notifications.append(item)
    result['outbox'] = (state.get('outbox', []) + notifications)[-100:]
    if 'last_outbox_handoff' in state:
        result['last_outbox_handoff'] = state['last_outbox_handoff']
    return result, notifications


def run_reminders(config, bundle, state_path, now, event=None, event_id=None):
    started = time.monotonic()
    if not settings(config):
        return {'status': 'disabled', 'notifications': []}
    data = bundle.get('customer_evals') if isinstance(bundle, dict) else None
    if not isinstance(data, dict) or data.get('applicable') is not True:
        return {'status': 'not_applicable' if isinstance(data, dict) and data.get('applicable') is False
                else 'unresolved', 'notifications': []}
    if not nonempty(data.get('project_id')):
        raise ValueError('missing customer_evals.project_id')
    if event is not None or event_id is not None:
        if event not in EVENTS or not nonempty(event_id):
            raise ValueError(f'provide --event {EVENTS} and --event-id')
    with locked_state(state_path) as state:
        if state is None:
            return {'status': 'overlap', 'notifications': []}
        if state and state.get('eval_project') != data['project_id']:
            raise ValueError('use separate eval state per project')
        updated, notifications = advance(config, data, state, now, event, event_id)
        if time.monotonic() - started > config['max_runtime_seconds']:
            raise ValueError('eval reminder runtime exceeded')
        if updated != state:
            save_state(state_path, updated)
        return dict(updated, notifications=notifications, status='reminded' if notifications else 'not_due')
