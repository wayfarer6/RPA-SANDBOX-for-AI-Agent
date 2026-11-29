"""RPA destination stages for a same-owner term-deposit migration.

Uses rendered VNC screens and the RPA Sandbox Authoring engine. The calibrated
layout is English Edge F11 fullscreen, 1920x1080, at 100% scaling and zoom.
No bank HTTP API or browser DOM is used to execute banking operations.
"""
import argparse
import importlib.util
import json
from decimal import Decimal
from datetime import date, datetime, timedelta, timezone
from calendar import monthrange
from hashlib import sha256
from pathlib import Path
import shutil
import time

SHARED = Path(__file__).resolve().parents[1] / 'recordings/rpa-bank/agent_driver.py'
spec = importlib.util.spec_from_file_location('strategy_bank_driver', SHARED)
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)


def require_move_decision(path, checking_balance):
    """Fail closed before UI mutation unless the approved strategy matches this demo."""
    raw=Path(path).read_bytes()
    decision=json.loads(raw)
    if decision.get('same_owner_verified') is not True:
        raise ValueError('Verified same-owner identity is required before transferring into this deposit.')
    if decision.get('scenario_kind')!='live':
        raise ValueError('Only a live decision may authorize destination banking actions.')
    if decision.get('schema')!='rpa.deposit_decision.v1' or decision.get('decision')!='move':
        raise ValueError('A positive move decision is required; keep decisions perform no banking action.')
    if decision.get('evaluated_on') != datetime.now(timezone(timedelta(hours=9))).date().isoformat():
        raise ValueError('Decision must be evaluated for the current Korean banking date.')
    evaluated=date.fromisoformat(decision['evaluated_on'])
    horizon=date(evaluated.year+1,evaluated.month,min(evaluated.day,monthrange(evaluated.year+1,evaluated.month)[1])).isoformat()
    if decision.get('horizon')!=horizon:
        raise ValueError('Decision horizon must match the new 12-month calendar maturity.')
    if decision.get('source',{}).get('bank')!='Gildong Bank' or decision.get('source',{}).get('account')!='520-100-000121' or not decision.get('source',{}).get('deposit_id'):
        raise ValueError('Unexpected source personal account.')
    dest=decision.get('destination',{})
    if (dest.get('bank'),dest.get('account'),dest.get('product'),dest.get('term_months')) != ('RPA Bank','210-100-000121','12-month deposit',12):
        raise ValueError('Decision does not match the same-owner 12-month destination.')
    if Decimal(str(dest.get('annual_rate_percent'))) != Decimal('3.2'):
        raise ValueError('Decision rate does not match the verified RPA offer.')
    amount=decision.get('amount_krw')
    if type(amount) is not int or amount!=1000000:
        raise ValueError('This calibrated migration recipe requires exactly KRW1,000,000.')
    constraints=decision.get('constraints',{})
    minimum=constraints.get('minimum_gain_krw')
    reserve=constraints.get('minimum_liquid_reserve_krw')
    gain=decision.get('expected_delta_krw')
    if any(type(v) is not int for v in (minimum,reserve,gain)) or min(minimum,reserve)<0 or gain<=0 or gain<minimum:
        raise ValueError('Decision does not meet the positive-benefit constraint.')
    if checking_balance-amount<reserve:
        raise ValueError('Deposit would breach the minimum liquid reserve.')
    return decision,sha256(raw).hexdigest()


class DestinationAgent(shared.BankAgent):
    def __init__(self, port=5901, directory=None, host='127.0.0.1'):
        super().__init__(port, directory or Path(__file__).parent/'recordings/rpa-bank', host)

    def evidence(self, name):
        self.call('rpa_record_screen', ocr=False, include_image=True)
        destination=self.directory/'evidence'/f'{name}.png'
        destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(self.directory/'latest.png',destination)
        return str(destination)

    def login_personal(self, base_url='http://192.168.122.1:8765'):
        self.start('RPA strategy | Sign in as Gildong Hong',
                   'Select the personal Gildong Hong certificate, not the OpenTech business certificate; verify the personal destination account.')
        self.input('move', x=1600, y=900)
        time.sleep(0.5)
        self.navigate(base_url.rstrip('/')+'/?lang=en')
        self.click_text('Certificate sign-in',contains=True,bbox=[470,415,190,60])
        self.locate('Certificate holder',bbox=[710,365,300,50])
        self.click(880,425)
        self.key(0xFF50)
        self.key(0xFF54)
        self.key(0xFF0D)
        self.checkpoint('Gildong Hong','personal_certificate_selected',contains=True,bbox=[720,400,470,50])
        self.demo_keypad(submit='Sign in')
        self.checkpoint('Gildong Hong','same_owner_signed_in',contains=True,bbox=[470,405,650,50])
        self.checkpoint('210-100-000121','personal_funding_account',contains=True,bbox=[460,610,420,40])
        self.evidence('personal-account-before-migration')
        return self.stop()

    def inspect_incoming(self, expected_balance=4250000):
        self.start('RPA strategy | Verify same-owner transfer',
                   'Verify the incoming migration funds in Gildong Hong personal account 210-100-000121 before opening a deposit.')
        self.click(1550,400)
        self.key(0xFFE3,0xFF50)
        time.sleep(0.5)
        self.click_text('Accounts',bbox=[650,105,210,50])
        self.checkpoint('Gildong Hong','same_owner_before_deposit',contains=True,bbox=[470,405,650,50])
        self.checkpoint('210-100-000121','destination_account',contains=True,bbox=[460,610,420,40])
        self.checkpoint(f'KRW {expected_balance:,}','incoming_balance',bbox=[770,645,170,50])
        self.evidence('incoming-migration-balance')
        return self.stop()


    def prepare_deposit(self, decision_file, checking_balance=4250000):
        decision,digest=require_move_decision(decision_file,checking_balance)
        self.inspect_incoming(checking_balance)
        self.start('RPA strategy | Prepare higher-rate deposit',
                   'Prepare a KRW1,000,000 12-month 3.2% real-time deposit for Gildong Hong; verify terms without submitting.')
        self.click_text('Deposits',bbox=[1270,150,210,50])
        self.click(1550,400)
        self.key(0xFFE3,0xFF57)  # Product cards are at the bottom of this calibrated page.
        time.sleep(1)
        product=self.locate('RPA Term deposit',bbox=[970,200,480,800])
        top=max(180,product[1]-20)
        region=[970,top,480,min(500,1070-top)]
        self.checkpoint('3.2%','destination_rate',contains=True,bbox=region)
        self.checkpoint('12 months','destination_term',contains=True,bbox=region)
        self.checkpoint('500,000','destination_minimum',contains=True,bbox=region)
        self.click_text('Open deposit',bbox=region)
        # The default source must be the first personal checking account and the
        # interest clock must remain real time; both are verified in the review.
        self.fill_below('Deposit amount (KRW)','1000000',bbox=[700,350,520,450])
        self.click_text('Review interest and open deposit',bbox=[700,350,520,500])
        self.checkpoint('210-100-000121','deposit_payout_account',contains=True,bbox=[700,250,520,650])
        self.checkpoint('KRW 1,000,000','deposit_principal',bbox=[700,250,520,650])
        self.checkpoint('Real time','real_time_clock',bbox=[700,250,520,650])
        self.checkpoint(decision['horizon'],'deposit_maturity',contains=True,bbox=[700,250,520,650])
        self.checkpoint('KRW 32,000','maturity_interest',bbox=[700,250,520,650])
        self.evidence('higher-rate-deposit-review')
        self.prepared_decision=(digest,checking_balance)
        return {'decision_digest':digest,'prepared':True,'submitted':False}

    def submit_deposit(self, decision_file):
        if not hasattr(self,'prepared_decision'):
            raise ValueError('Prepare and verify the matching deposit in this live session first.')
        old_digest,balance=self.prepared_decision
        decision,digest=require_move_decision(decision_file,balance)
        if digest!=old_digest:
            raise ValueError('Decision changed after review; prepare it again.')
        marker=self.directory/'deposit-submission.json'
        if marker.exists():
            raise ValueError('A submission marker exists; reconcile the live contract before any retry.')
        self.click_text('Verify OTP',bbox=[700,300,520,650])
        time.sleep(1)
        marker.write_text(json.dumps({'decision_digest':digest,'state':'submission_started','account':'210-100-000121','amount_krw':1000000},indent=2)+'\n')
        self.demo_keypad(otp=True,submit='Open term deposit',bbox=[700,250,520,600])
        self.checkpoint('Deposit opened','deposit_opened',bbox=[700,400,520,250])
        self.evidence('higher-rate-deposit-opened')
        marker.write_text(json.dumps({'decision_digest':digest,'state':'receipt_verified','account':'210-100-000121','amount_krw':1000000,'annual_rate_percent':'3.2','term_months':12},indent=2)+'\n')
        return {'submitted':True,'receipt_verified':True}


    def verify_contract(self, decision_file):
        decision,_=require_move_decision(decision_file,4250000)
        self.start('RPA strategy | Verify replacement contract and reserve',
                   'From the Deposit opened receipt, verify the active personal contract, calendar maturity and remaining checking balance.')
        self.click_text('Confirm',bbox=[700,400,520,300])
        self.click(1550,400)
        self.key(0xFFE3,0xFF57)
        time.sleep(1)
        self.checkpoint('RPA Term deposit','replacement_contract',contains=True,bbox=[450,850,1000,150])
        self.checkpoint('KRW 1,000,000','replacement_principal',contains=True,bbox=[450,850,1000,150])
        self.checkpoint(decision['horizon'],'replacement_maturity',contains=True,bbox=[450,850,1000,150])
        self.checkpoint('Active','replacement_active',contains=True,bbox=[450,850,1000,150])
        self.evidence('replacement-active-contract')
        self.click(1550,400)
        self.key(0xFFE3,0xFF50)
        time.sleep(0.5)
        self.click_text('Accounts',bbox=[650,105,210,50])
        self.checkpoint('210-100-000121','final_personal_checking',contains=True,bbox=[460,610,420,40])
        self.checkpoint('KRW 3,250,000','remaining_liquid_balance',bbox=[770,645,170,50])
        self.evidence('remaining-checking-balance')
        return self.stop()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['login','verify-incoming','prepare','open','verify-contract'])
    parser.add_argument('--port',type=int,default=5901)
    parser.add_argument('--base-url',default='http://192.168.122.1:8765')
    parser.add_argument('--output',type=Path,default=Path(__file__).parent/'recordings/rpa-bank')
    parser.add_argument('--expected-balance',type=int,default=4250000)
    parser.add_argument('--decision',type=Path,help='Calculator decision JSON required for preparing/opening the destination deposit.')
    args=parser.parse_args()
    if args.stage in ('prepare','open','verify-contract'):
        if args.decision is None:
            parser.error('--decision is required for this stage')
        require_move_decision(args.decision,args.expected_balance)
    agent=DestinationAgent(args.port,args.output)
    try:
        if args.stage=='login':
            result=agent.login_personal(args.base_url)
        elif args.stage=='verify-incoming':
            result=agent.inspect_incoming(args.expected_balance)
        elif args.stage=='verify-contract':
            result=agent.verify_contract(args.decision)
        else:
            result=agent.prepare_deposit(args.decision,args.expected_balance)
            if args.stage=='open':
                result=agent.submit_deposit(args.decision)
        print(json.dumps(result),flush=True)
    finally:
        agent.stop()


if __name__=='__main__':
    main()
