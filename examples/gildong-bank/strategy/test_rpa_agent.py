"""Destination gate rejects unprofitable and wrong-owner decisions before input."""
import json
from pathlib import Path
import tempfile
import unittest
from datetime import date, datetime, timezone, timedelta
from calendar import monthrange
from rpa_agent import require_move_decision


class DestinationGate(unittest.TestCase):
    def test_decision_constraints(self):
        today=datetime.now(timezone(timedelta(hours=9))).date()
        horizon=date(today.year+1,today.month,min(today.day,monthrange(today.year+1,today.month)[1])).isoformat()
        decision={
            'schema':'rpa.deposit_decision.v1','scenario_kind':'live','same_owner_verified':True,'decision':'move','horizon':horizon,
            'evaluated_on':datetime.now(timezone(timedelta(hours=9))).date().isoformat(),
            'amount_krw':1000000,'expected_delta_krw':3000,
            'source':{'bank':'Gildong Bank','account':'520-100-000121','deposit_id':'synthetic-test'},
            'destination':{'bank':'RPA Bank','account':'210-100-000121','product':'12-month deposit','annual_rate_percent':'3.2','term_months':12},
            'constraints':{'minimum_gain_krw':1000,'minimum_liquid_reserve_krw':500000}}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'decision.json'
            def check(data,balance=4250000):
                path.write_text(json.dumps(data));return require_move_decision(path,balance)
            self.assertEqual(check(decision)[0]['amount_krw'],1000000)
            for altered in [dict(decision,same_owner_verified=False),dict(decision,horizon='2000-01-01'),dict(decision,scenario_kind='illustrative'),dict(decision,decision='keep'),dict(decision,expected_delta_krw=-1),dict(decision,destination=dict(decision['destination'],account='110-482-991023'))]:
                with self.assertRaises(ValueError):check(altered)
            with self.assertRaises(ValueError):check(decision,balance=1200000)


if __name__=='__main__':unittest.main()
