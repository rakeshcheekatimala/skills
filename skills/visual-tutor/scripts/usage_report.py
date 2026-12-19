#!/usr/bin/env python3
"""Offline per-lesson Codex telemetry report; estimates are not billing records."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import sys


FIELDS = ('input_tokens', 'cached_input_tokens', 'output_tokens',
          'reasoning_output_tokens', 'cache_write_input_tokens')
DEFAULT_RATES = Path(__file__).resolve().parents[1] / 'references/credit-rates.json'


def read_events(path):
    """Ignore only a partially written trailing line, never corrupt interior data."""
    with Path(path).open('rb') as stream:
        for number, raw in enumerate(stream, 1):
            try:
                event = json.loads(raw)
            except json.JSONDecodeError:
                if not raw.endswith(b'\n'):
                    break
                raise ValueError(f'Malformed JSON at {path}:{number}') from None
            if not isinstance(event, dict):
                raise ValueError(f'Expected an event object at {path}:{number}')
            yield event


def locate_session(explicit=None):
    if explicit:
        return Path(explicit).expanduser().resolve(strict=True)
    thread = os.environ.get('CODEX_THREAD_ID')
    if not thread or any(c not in '0123456789abcdef-' for c in thread.lower()):
        raise ValueError('No usable CODEX_THREAD_ID; supply --session explicitly.')
    root = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex')))
    matches = list((root / 'sessions').rglob(f'*-{thread}.jsonl'))
    if len(matches) != 1:
        raise ValueError(f'Found {len(matches)} sessions for this chat; supply --session.')
    return matches[0].resolve()


def registration(session, turn_id=None):
    turns = [e.get('payload', {}).get('turn_id') for e in read_events(session)
             if e.get('type') == 'turn_context']
    turns = [turn for turn in turns if turn]
    selected = turn_id or (turns[-1] if turns else None)
    if not selected or selected not in turns:
        raise ValueError('The requested turn has no context in this session.')
    return {'session': str(session), 'turn_id': selected}


def tokens(usage):
    if not isinstance(usage, dict):
        raise ValueError('Usage record has no token counts.')
    result = {}
    for field in FIELDS:
        value = usage.get(field)
        if value is None and field in ('reasoning_output_tokens', 'cache_write_input_tokens'):
            result[field] = None
            continue
        if type(value) is not int or value < 0:
            raise ValueError(f'Invalid or missing {field}; cannot measure this record.')
        result[field] = value
    if result['cached_input_tokens'] > result['input_tokens']:
        raise ValueError('Cached input exceeds total input.')
    if (result['reasoning_output_tokens'] or 0) > result['output_tokens']:
        raise ValueError('Reasoning output exceeds total output.')
    result['uncached_input_tokens'] = result['input_tokens'] - result['cached_input_tokens']
    result['total_tokens'] = result['input_tokens'] + result['output_tokens']
    if usage.get('total_tokens', result['total_tokens']) != result['total_tokens']:
        raise ValueError('Unrecognized total-token semantics; refusing to double-count.')
    return result


def add_counts(target, counts):
    for key, value in counts.items():
        target[key] = None if value is None or target.get(key, 0) is None else target.get(key, 0) + value


def decimal_rate(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValueError('Rates must be numeric.') from None
    if not result.is_finite() or result < 0:
        raise ValueError('Rates must be finite nonnegative numbers.')
    return result


def collect(state):
    selected = defaultdict(set)
    for turn in state['turns']:
        selected[turn['session']].add(turn['turn_id'])
    records, missing, latest = {}, [], None
    for session, turn_ids in selected.items():
        contexts, found = {}, set()
        for event in read_events(session):
            p = event.get('payload', {})
            if event.get('type') == 'turn_context':
                contexts[p.get('turn_id')] = p.get('model') or 'unknown'
            if event.get('type') != 'token_usage_record' or p.get('turn_id') not in turn_ids:
                continue
            response = p.get('response_id')
            if not response:
                raise ValueError('A selected usage record lacks response_id; cannot deduplicate.')
            turn_id = p['turn_id']
            found.add(turn_id)
            # Responses can be recorded again; latest usage replaces earlier usage.
            key = (p.get('thread_id', session), response)
            records[key] = {'model': contexts.get(turn_id, 'unknown'),
                            'tokens': tokens(p.get('usage'))}
            timestamp = event.get('timestamp')
            if timestamp:
                latest = max(latest or timestamp, timestamp)
        missing.extend(sorted(turn_ids - found))
    return list(records.values()), missing, latest


def make_report(state, rates, speed='standard', usd_per_credit=None):
    if rates.get('unit') != 'credits_per_million_tokens':
        raise ValueError('Unsupported rate unit.')
    verified = date.fromisoformat(rates['verified_on'])
    multiplier = decimal_rate(rates['speed_multipliers'][speed])
    records, missing, latest = collect(state)
    totals, models = {}, {}
    warnings = [
        'Snapshot through the latest logged response; the active response and final reply may be absent.',
        'Only registered turns are included. Unregistered agent and external tool usage is excluded.',
        'Credit and USD equivalents are estimates, not actual deductions, charges, or included-plan usage.',
        f'{speed.title()} speed is the selected pricing scenario; actual speed is not inferred.',
    ]
    if verified < date.today():
        warnings.append(f'Rates were verified on {verified}; check current official prices before quoting this estimate.')
    if missing:
        warnings.append('Some registered turns have no supported telemetry; totals cover only observed responses.')
    for record in records:
        add_counts(totals, record['tokens'])
        model = models.setdefault(record['model'], {'responses': 0, 'tokens': {}})
        model['responses'] += 1
        add_counts(model['tokens'], record['tokens'])
    estimated = Decimal(0)
    all_priced = bool(records) and not missing
    for name, row in models.items():
        rate = rates['models'].get(name)
        if rate is None:
            row['estimated_credits'] = None
            all_priced = False
            warnings.append(f'No verified credit rate for model {name}.')
            continue
        t = row['tokens']
        amount = (t['uncached_input_tokens'] * decimal_rate(rate['input'])
                  + t['cached_input_tokens'] * decimal_rate(rate['cached_input'])
                  + t['output_tokens'] * decimal_rate(rate['output'])) * multiplier / 1_000_000
        row['estimated_credits'] = float(amount)
        estimated += amount
    usd = decimal_rate(usd_per_credit) if usd_per_credit is not None else None
    return {
        'version': 1, 'lesson': state['lesson'],
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'last_usage_at': latest, 'registered_turns': len(state['turns']),
        'responses': len(records), 'missing_telemetry_turns': missing,
        'tokens': totals or None, 'by_model': models,
        'estimate': {'credits': float(estimated) if all_priced else None,
                     'usd_equivalent': float(estimated * usd) if all_priced and usd is not None else None,
                     'usd_per_credit': float(usd) if usd is not None else None,
                     'speed_scenario': speed, 'rates_verified_on': rates['verified_on'],
                     'rate_source': rates['source']},
        'actual_charged_credits': None, 'actual_charged_usd': None,
        'warnings': warnings,
    }


def markdown(report):
    lines = [f'# Usage: {report["lesson"]}', '',
             f'Observed through: {report["last_usage_at"] or "no supported telemetry yet"}', '',
             f'Registered turns: {report["registered_turns"]}; logged responses: {report["responses"]}.', '',
             '| Measured tokens | Count |', '| --- | ---: |']
    for key, label in (
        ('input_tokens', 'Input, including cached'),
        ('cached_input_tokens', 'Cached input, already included above'),
        ('uncached_input_tokens', 'Uncached input'),
        ('output_tokens', 'Output, including reasoning'),
        ('reasoning_output_tokens', 'Reasoning output, already included above'),
        ('total_tokens', 'Total: input + output'),
    ):
        value = (report['tokens'] or {}).get(key)
        lines.append(f'| {label} | {value:,} |' if value is not None else f'| {label} | Unavailable |')
    estimate = report['estimate']
    credits, usd = estimate['credits'], estimate['usd_equivalent']
    lines += ['', f'Estimated credit equivalent ({estimate["speed_scenario"]} scenario): '
              + (f'{credits:.6f} credits.' if credits is not None else 'unavailable.'), '',
              'USD equivalent: ' + (f'${usd:.6f} at ${estimate["usd_per_credit"]:g}/credit.'
                                    if usd is not None else 'unavailable; requires complete pricing and a supplied USD price per credit.'), '',
              'Actual charged credits and money: unavailable from local token logs.', '',
              f'Rates verified {estimate["rates_verified_on"]}: [official source]({estimate["rate_source"]}).', '',
              '| Model | Responses | Input | Cached input | Output | Estimated credits |',
              '| --- | ---: | ---: | ---: | ---: | ---: |']
    for name, row in report['by_model'].items():
        t, amount = row['tokens'], row['estimated_credits']
        cost = f'{amount:.6f}' if amount is not None else 'Unavailable'
        lines.append(f'| {name} | {row["responses"]} | {t["input_tokens"]:,} | '
                     f'{t["cached_input_tokens"]:,} | {t["output_tokens"]:,} | {cost} |')
    lines += ['', *[f'- {warning}' for warning in report['warnings']], '']
    return '\n'.join(lines)


def save_json(path, data, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for action in ('start', 'add-turn', 'report'):
        sub = commands.add_parser(action)
        sub.add_argument('--state', type=Path, required=True)
        if action != 'report':
            sub.add_argument('--session')
            sub.add_argument('--turn-id')
        else:
            sub.add_argument('--rates', type=Path, default=DEFAULT_RATES)
            sub.add_argument('--speed', choices=('standard', 'fast', 'ultrafast'), default='standard')
            sub.add_argument('--usd-per-credit', type=decimal_rate)
        if action == 'start':
            sub.add_argument('--lesson', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'start':
            turn = registration(locate_session(args.session), args.turn_id)
            save_json(args.state, {'version': 1, 'lesson': args.lesson, 'turns': [turn]}, exclusive=True)
        else:
            state = json.loads(args.state.read_text())
            if state.get('version') != 1 or not state.get('turns'):
                raise ValueError('Unsupported or empty tracker.')
            if args.command == 'add-turn':
                turn = registration(locate_session(args.session), args.turn_id)
                if turn not in state['turns']:
                    state['turns'].append(turn)
                    save_json(args.state, state)
            else:
                report = make_report(state, json.loads(args.rates.read_text()), args.speed, args.usd_per_credit)
                save_json(args.state.with_name('usage-report.json'), report)
                args.state.with_name('usage-report.md').write_text(markdown(report))
                print(args.state.with_name('usage-report.md').resolve())
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'Usage tracking unavailable: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
