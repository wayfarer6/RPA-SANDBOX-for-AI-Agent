"""Transparent decision arithmetic for fictional deposits, never a bank client.

Compare keeping an existing contract with one replacement deposit by the same
liquidity deadline. Uninvested cash earns zero; no rollover chain is assumed.
Rates, ownership, balances and redemption quote must be verified by the agent.
"""
import argparse
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_FLOOR
import json
from pathlib import Path


def number(value):
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError('Use finite, non-negative values.')
    return result


def whole(value):
    n = number(value)
    if n != n.to_integral_value():
        raise ValueError('Amounts must be whole won.')
    return int(n)


def add_months(start, months):
    if not isinstance(months, int) or months <= 0:
        raise ValueError('A term must be a positive number of months.')
    n = start.year * 12 + start.month - 1 + months
    year, month = divmod(n, 12)
    month += 1
    return date(year, month, min(start.day, monthrange(year, month)[1]))


def interest(principal, rate_percent, days):
    return int((number(principal) * number(rate_percent) * number(days) / Decimal(36500)).to_integral_value(rounding=ROUND_FLOOR))


def evaluate(case):
    today = date.fromisoformat(case['evaluated_on'])
    deadline = date.fromisoformat(case['deadline'])
    old = case['existing']
    started = date.fromisoformat(old['start'])
    maturity = date.fromisoformat(old['maturity'])
    if not started <= today < maturity <= deadline:
        raise ValueError('Require an active deposit whose maturity is within the liquidity deadline.')
    principal = whole(case['principal_krw'])
    if principal <= 0:
        raise ValueError('Principal must be positive.')
    early = whole(old['early_redemption_interest_krw'])
    fees = whole(case.get('fees_krw', 0))
    reserve = whole(case.get('minimum_liquid_reserve_krw', 500000))
    cash = whole(case['source_checking_balance_krw'])  # Existing principal is already locked.
    threshold = whole(case.get('minimum_gain_krw', 1000))
    old_interest = interest(principal, old['annual_rate_percent'], (maturity-started).days)
    if early > old_interest:
        raise ValueError('The early-redemption quote exceeds contractual maturity interest.')
    same_owner = case.get('same_owner_verified') is True
    candidates = []
    for product in case['products']:
        minimum = whole(product['minimum_krw'])
        rate = number(product['annual_rate_percent'])
        end = add_months(today, product['term_months'])
        future_interest = interest(principal, rate, (end-today).days)
        delta = early + future_interest - fees - old_interest
        reasons = []
        if not same_owner:
            reasons.append('ownership_not_verified')
        if principal < minimum:
            reasons.append('below_minimum_deposit')
        if end > deadline:
            reasons.append('maturity_after_liquidity_deadline')
        # Redeem P+early, transfer exactly P; cash afterwards = cash+early-fees.
        if cash + early - fees < reserve:
            reasons.append('liquid_reserve_not_met')
        candidates.append({**product, 'maturity': end.isoformat(),
                           'expected_interest_krw': future_interest,
                           'expected_delta_krw': delta, 'eligible': not reasons, 'reasons': reasons})
    eligible = [c for c in candidates if c['eligible']]
    best = max(eligible, key=lambda c:c['expected_delta_krw'], default=None)
    move = best is not None and best['expected_delta_krw'] >= threshold and best['expected_delta_krw'] > 0
    chosen = best if move else None
    destination = None if chosen is None else {k:chosen[k] for k in ('bank','account','product','annual_rate_percent','term_months')}
    return {'schema':'rpa.deposit_decision.v1', 'decision':'move' if move else 'keep',
            'scenario_kind':case.get('scenario_kind','modeled'),
            'evaluated_on':today.isoformat(), 'horizon':deadline.isoformat(),
            'existing_contract':{'start':started.isoformat(),'maturity':maturity.isoformat(),'annual_rate_percent':str(number(old['annual_rate_percent']))},
            'amount_krw':principal, 'source':{k:old[k] for k in ('bank','account','deposit_id')},
            'destination':destination, 'expected_delta_krw':best['expected_delta_krw'] if best else None,
            'early_redemption_interest_krw':early, 'keep_maturity_interest_krw':old_interest,
            'forgone_contract_interest_krw':old_interest-early, 'fees_krw':fees,
            'constraints':{'minimum_gain_krw':threshold,'minimum_liquid_reserve_krw':reserve},
            'remaining_liquid_cash_krw':cash+early-fees if move else cash,
            'same_owner_verified':same_owner, 'candidates':candidates,
            'model':'One replacement deposit; same liquidity deadline; remaining cash earns zero; pre-tax fictional app.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=evaluate(json.loads(args.case.read_text()))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'decision':result['decision'],'expected_delta_krw':result['expected_delta_krw']}))


if __name__=='__main__':
    main()
