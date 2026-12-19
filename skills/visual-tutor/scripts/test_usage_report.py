"""Accounting boundaries and offline CLI checks for lesson usage reports."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from usage_report import DEFAULT_RATES, decimal_rate, make_report, markdown, read_events


def context(turn='lesson', model='gpt-6-astra'):
    return {'type': 'turn_context', 'payload': {'turn_id': turn, 'model': model}}


def usage(response='r1', turn='lesson', input_tokens=1000, cached=800, output=100):
    return {'timestamp': '2026-10-28T01:00:00Z', 'type': 'token_usage_record',
            'payload': {'turn_id': turn, 'thread_id': 'chat', 'response_id': response,
                        'usage': {'input_tokens': input_tokens, 'cached_input_tokens': cached,
                                  'cache_write_input_tokens': 0, 'output_tokens': output,
                                  'reasoning_output_tokens': 40,
                                  'total_tokens': input_tokens + output},
                        'thread_token_usage': {'total_tokens': 999999}}}


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.session = self.root / 'session.jsonl'
        self.state = {'version': 1, 'lesson': 'Queues',
                      'turns': [{'session': str(self.session), 'turn_id': 'lesson'}]}
        self.rates = json.loads(DEFAULT_RATES.read_text())
        self.write(context(), usage())

    def write(self, *events):
        self.session.write_text(''.join(json.dumps(e) + '\n' for e in events))

    def report(self, **kwargs):
        return make_report(self.state, self.rates, **kwargs)

    def test_cache_and_reasoning_are_subsets_and_cost_uses_correct_rates(self):
        result = self.report(usd_per_credit='0.04')
        self.assertEqual(result['tokens']['total_tokens'], 1100)
        self.assertEqual(result['tokens']['uncached_input_tokens'], 200)
        # 200*250 + 800*25 + 100*1250, per million; reasoning is included.
        self.assertAlmostEqual(result['estimate']['credits'], 0.195)
        self.assertAlmostEqual(result['estimate']['usd_equivalent'], 0.0078)
        self.assertIsNone(result['actual_charged_usd'])

    def test_deduplicates_responses_and_ignores_cumulative_events(self):
        updated = usage(output=150)
        self.write(context(), usage(), {'type': 'event_msg', 'payload': {
            'type': 'token_count', 'info': {'total_token_usage': {'total_tokens': 999999}}}}, updated)
        result = self.report()
        self.assertEqual(result['responses'], 1)
        self.assertEqual(result['tokens']['total_tokens'], 1150)

    def test_excludes_unregistered_turns_and_adds_selected_followup(self):
        self.write(context(), usage(), context('unrelated'), usage('r2', 'unrelated'),
                   context('followup'), usage('r3', 'followup'))
        self.assertEqual(self.report()['tokens']['total_tokens'], 1100)
        self.state['turns'].append({'session': str(self.session), 'turn_id': 'followup'})
        self.assertEqual(self.report()['tokens']['total_tokens'], 2200)

    def test_model_switch_uses_each_models_rate(self):
        self.write(context(), usage(), context(model='gpt-6.1-terra'), usage('r2'))
        result = self.report()
        self.assertEqual(len(result['by_model']), 2)
        self.assertAlmostEqual(result['estimate']['credits'], 0.2135)

    def test_unknown_model_prevents_misleading_total_price(self):
        self.write(context(), usage(), context('followup', 'future-model'), usage('r2', 'followup'))
        self.state['turns'].append({'session': str(self.session), 'turn_id': 'followup'})
        result = self.report(usd_per_credit='0.04')
        self.assertEqual(result['tokens']['total_tokens'], 2200)
        self.assertIsNone(result['estimate']['credits'])
        self.assertIsNone(result['estimate']['usd_equivalent'])

    def test_missing_telemetry_is_unavailable_not_zero(self):
        self.write(context())
        result = self.report()
        self.assertIsNone(result['tokens'])
        self.assertIsNone(result['estimate']['credits'])
        self.assertIn('Unavailable', markdown(result))

    def test_partial_coverage_does_not_claim_complete_cost(self):
        self.state['turns'].append({'session': str(self.session), 'turn_id': 'no-telemetry'})
        result = self.report()
        self.assertEqual(result['tokens']['total_tokens'], 1100)
        self.assertEqual(result['missing_telemetry_turns'], ['no-telemetry'])
        self.assertIsNone(result['estimate']['credits'])

    def test_missing_optional_reasoning_is_not_invented(self):
        event = usage()
        del event['payload']['usage']['reasoning_output_tokens']
        self.write(context(), event)
        self.assertIsNone(self.report()['tokens']['reasoning_output_tokens'])

    def test_invalid_accounting_is_rejected(self):
        for update in ({'cached_input_tokens': 1001}, {'output_tokens': -1},
                       {'total_tokens': 1140}, {'reasoning_output_tokens': 101},
                       {'input_tokens': True}):
            with self.subTest(update=update):
                event = usage()
                event['payload']['usage'].update(update)
                self.write(context(), event)
                with self.assertRaises(ValueError):
                    self.report()

    def test_speed_and_rate_validation(self):
        self.assertAlmostEqual(self.report(speed='fast')['estimate']['credits'], 0.39)
        self.assertAlmostEqual(self.report(speed='ultrafast')['estimate']['credits'], 1.17)
        for invalid in ('NaN', 'Infinity', '-1', 'oops'):
            with self.subTest(rate=invalid), self.assertRaises(ValueError):
                decimal_rate(invalid)

    def test_partial_tail_is_ignored_but_corrupt_complete_line_fails(self):
        with self.session.open('a') as stream:
            stream.write('{"type":')
        self.assertEqual(self.report()['tokens']['total_tokens'], 1100)
        with self.session.open('a') as stream:
            stream.write('\n')
        with self.assertRaises(ValueError):
            list(read_events(self.session))

    def test_cli_refresh_includes_late_response_and_never_overwrites_start(self):
        script = str(Path(__file__).with_name('usage_report.py'))
        state_path = self.root / 'usage-tracking.json'
        base = [sys.executable, script]

        def run(*args):
            return subprocess.run(base + list(args), capture_output=True, text=True)

        started = run('start', '--state', str(state_path), '--session', str(self.session), '--lesson', 'Queues')
        self.assertEqual(started.returncode, 0, started.stderr)
        again = run('start', '--state', str(state_path), '--session', str(self.session), '--lesson', 'Wrong')
        self.assertNotEqual(again.returncode, 0)
        added = run('add-turn', '--state', str(state_path), '--session', str(self.session))
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertEqual(len(json.loads(state_path.read_text())['turns']), 1)
        first = run('report', '--state', str(state_path))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.write(context(), usage(), usage('final'))
        refreshed = run('report', '--state', str(state_path))
        self.assertEqual(refreshed.returncode, 0, refreshed.stderr)
        result = json.loads((self.root / 'usage-report.json').read_text())
        self.assertEqual(result['tokens']['total_tokens'], 2200)
        self.assertEqual(result['lesson'], 'Queues')
        self.assertTrue((self.root / 'usage-report.md').is_file())


if __name__ == '__main__':
    unittest.main()
