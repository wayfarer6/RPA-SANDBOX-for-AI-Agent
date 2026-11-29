import unittest
from planner import evaluate, add_months, interest
from datetime import date


def case():
    return {'evaluated_on':'2026-11-30','deadline':'2027-11-30','principal_krw':1000000,
            'existing':{'bank':'Gildong Bank','account':'source','deposit_id':'demo','start':'2026-11-30','maturity':'2027-11-30','annual_rate_percent':'2.9','early_redemption_interest_krw':0},
            'source_checking_balance_krw':4125000,'same_owner_verified':True,
            'products':[{'bank':'RPA Bank','account':'destination','product':'12-month deposit','term_months':12,'annual_rate_percent':'3.2','minimum_krw':500000},
                        {'bank':'RPA Bank','account':'destination','product':'3-month deposit','term_months':3,'annual_rate_percent':'2.4','minimum_krw':100000}]}


class DecisionTests(unittest.TestCase):
    def test_fresh_contract_switch_gains_3000(self):
        result=evaluate(case())
        self.assertEqual((result['decision'],result['expected_delta_krw']),('move',3000))
        self.assertEqual(result['destination']['term_months'],12)

    def test_aged_contract_stays_despite_higher_advertised_rate(self):
        c=case();c['existing']['start']='2026-06-03';c['existing']['maturity']='2027-06-03';c['deadline']='2027-06-03'
        c['existing']['early_redemption_interest_krw']=interest(1000000,'0.3',180)
        r=evaluate(c)
        self.assertEqual(r['decision'],'keep')
        self.assertLess(r['expected_delta_krw'],0)
        self.assertIn('maturity_after_liquidity_deadline',r['candidates'][0]['reasons'])

    def test_fees_remove_small_gain(self):
        c=case();c['fees_krw']=3000
        self.assertEqual(evaluate(c)['decision'],'keep')

    def test_missing_owner_or_reserve_prevents_transfer(self):
        for patch in ({'same_owner_verified':False},{'source_checking_balance_krw':0}):
            c=case();c.update(patch)
            self.assertEqual(evaluate(c)['decision'],'keep')

    def test_minimum_and_gain_floor_are_enforced(self):
        c=case();c['principal_krw']=100000;c['products']=c['products'][:1]
        self.assertEqual(evaluate(c)['decision'],'keep')
        c=case();c['minimum_gain_krw']=4000
        self.assertEqual(evaluate(c)['decision'],'keep')

    def test_calendar_and_rounding(self):
        self.assertEqual(add_months(date(2028,1,31),1),date(2028,2,29))
        self.assertEqual(interest(1000000,'3.2',365),32000)
        self.assertEqual(interest(1000000,'0.3',180),1479)

    def test_invalid_input_fails_closed(self):
        for value in (-1,'NaN','Infinity',1.5):
            c=case();c['principal_krw']=value
            with self.assertRaises(ValueError):evaluate(c)
        c=case();c['existing']['early_redemption_interest_krw']=100000
        with self.assertRaises(ValueError):evaluate(c)


if __name__=='__main__':unittest.main()
