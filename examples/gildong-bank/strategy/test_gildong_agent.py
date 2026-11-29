"""Guard against switching a different deposit or losing the required reserve."""
import importlib.util
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

spec = importlib.util.spec_from_file_location('source_strategy', Path(__file__).with_name('gildong_agent.py'))
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


class MoveDecisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'decision.json'
        self.decision = {
            'schema': 'rpa.deposit_decision.v1', 'decision': 'move', 'scenario_kind': 'live', 'same_owner_verified': True,
            'existing_contract': {'start': '2026-11-30', 'maturity': '2027-11-30', 'annual_rate_percent': '2.9'},
            'evaluated_on': datetime.now(timezone(timedelta(hours=9))).date().isoformat(), 'amount_krw': 1000000,
            'expected_delta_krw': 3000, 'early_redemption_interest_krw': 0,
            'horizon': '2027-11-30',
            'source': {'bank': 'Gildong Bank', 'account': '520-100-000121', 'deposit_id': 'fixture-deposit'},
            'destination': {'bank': 'RPA Bank', 'account': '210-100-000121', 'product': '12-month deposit', 'annual_rate_percent': '3.2', 'term_months': 12},
            'constraints': {'minimum_gain_krw': 1000, 'minimum_liquid_reserve_krw': 500000},
        }

    def check(self, **observed):
        self.path.write_text(json.dumps(self.decision))
        inputs = {'deposit_id': 'fixture-deposit', 'start_date': '2026-11-30', 'maturity_date': '2027-11-30', 'early_interest_krw': 0, 'available_after_redemption_krw': 5125000}
        inputs.update(observed)
        return source.require_move_decision(self.path, **inputs)

    def test_matching_positive_decision(self):
        self.assertEqual(self.check()['decision'], 'move')

    def test_keep_or_small_gain_cannot_move(self):
        self.decision['decision'] = 'keep'
        with self.assertRaises(ValueError): self.check()
        self.decision['decision'] = 'move'
        self.decision['expected_delta_krw'] = 999
        with self.assertRaises(ValueError): self.check()

    def test_corporate_account_cannot_replace_personal_owner(self):
        self.decision['destination']['account'] = '110-482-991023'
        with self.assertRaises(ValueError): self.check()

    def test_current_evidence_must_match(self):
        for observed in ({'deposit_id': 'different'}, {'maturity_date': '2027-12-01'}, {'early_interest_krw': 1}, {'available_after_redemption_krw': 1499999}):
            with self.subTest(observed=observed), self.assertRaises(ValueError): self.check(**observed)

    def test_owner_verification_is_required(self):
        self.decision['same_owner_verified'] = False
        with self.assertRaises(ValueError): self.check()

    def test_hypothetical_cannot_transact(self):
        self.decision['scenario_kind'] = 'hypothetical'
        with self.assertRaises(ValueError): self.check()

    def test_stale_evaluation_is_rejected(self):
        self.decision['evaluated_on'] = '2000-01-01'
        with self.assertRaises(ValueError): self.check()


if __name__ == '__main__':
    unittest.main()
