"""VNC authoring stages for the source side of the fictional deposit strategy.

This module deliberately separates setup from redemption. Every financial
stage uses the visible bank UI and RPA Sandbox recording/OCR APIs.
"""
import importlib.util
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import shutil
import time

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('gildong_strategy_bank_driver', BASE / 'recordings/rpa-bank/agent_driver.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
BankAgent = shared.BankAgent
SOURCE_ACCOUNT = '520-100-000121'
DESTINATION_ACCOUNT = '210-100-000121'
OWNER = 'Gildong Hong'
PRINCIPAL = 1000000


def screenshot(agent, name):
    agent.call('rpa_record_screen', ocr=False, include_image=True)
    path = agent.directory / 'screenshots' / (name + '.png')
    path.parent.mkdir(exist_ok=True)
    shutil.copyfile(agent.directory / 'latest.png', path)
    return path


def sign_in(agent, base_url='http://192.168.122.1:8766'):
    agent.start('Deposit strategy | Gildong personal sign-in',
                'Verify the Gildong Hong personal certificate and source account before setting up the deposit scenario.',
                'Gildong Bank')
    agent.navigate(base_url.rstrip('/') + '/?lang=en')
    agent.click_text('Certificate sign-in', contains=True)
    time.sleep(1)
    agent.locate('Gildong Hong', contains=True, bbox=[700, 370, 520, 110])
    agent.demo_keypad(submit='Sign in', bbox=[700, 290, 520, 530])
    agent.checkpoint('Account overview', 'source_signed_in')
    agent.checkpoint(OWNER, 'source_owner', contains=True, bbox=[450, 480, 650, 70])
    screenshot(agent, 'source-owner-and-balance')
    return agent.stop()


def require_move_decision(path, *, deposit_id, start_date, maturity_date, early_interest_krw, available_after_redemption_krw):
    """Bind the calculation to screen-verified identity, quote, and liquidity."""
    decision = json.loads(Path(path).read_text())
    source = decision.get('source', {})
    destination = decision.get('destination', {})
    constraints = decision.get('constraints', {})
    valid = (
        isinstance(deposit_id, str) and bool(deposit_id.strip())
        and isinstance(maturity_date, str) and bool(maturity_date.strip())
        and decision.get('schema') == 'rpa.deposit_decision.v1'
        and decision.get('decision') == 'move'
        and decision.get('scenario_kind') == 'live'
        and decision.get('same_owner_verified') is True
        and decision.get('existing_contract', {}).get('start') == start_date
        and decision.get('existing_contract', {}).get('maturity') == maturity_date
        and Decimal(str(decision.get('existing_contract', {}).get('annual_rate_percent', '0'))) == Decimal('2.9')
        and decision.get('evaluated_on') == datetime.now(timezone(timedelta(hours=9))).date().isoformat()
        and decision.get('amount_krw') == PRINCIPAL
        and decision.get('horizon') == maturity_date
        and source.get('bank') == 'Gildong Bank'
        and source.get('account') == SOURCE_ACCOUNT
        and source.get('deposit_id') == deposit_id
        and destination.get('bank') == 'RPA Bank'
        and destination.get('account') == DESTINATION_ACCOUNT
        and destination.get('product') == '12-month deposit'
        and destination.get('term_months') == 12
        and Decimal(str(destination.get('annual_rate_percent', '0'))) == Decimal('3.2')
        and decision.get('early_redemption_interest_krw') == early_interest_krw
        and decision.get('expected_delta_krw', 0) >= max(1000, constraints.get('minimum_gain_krw', 1000))
        and available_after_redemption_krw - PRINCIPAL >= max(500000, constraints.get('minimum_liquid_reserve_krw', 500000))
    )
    if not valid:
        raise ValueError('Decision does not match the current deposit, quote, owner accounts, or liquidity constraints. No redemption authorized.')
    return decision


class SourceAgent(BankAgent):
    def __init__(self, port=5900, directory=None, host='127.0.0.1'):
        super().__init__(port, directory or Path(__file__).parent / 'recordings/gildong', host)

    def evidence(self, name):
        return str(screenshot(self, name))

    def login_personal(self, base_url='http://192.168.122.1:8766'):
        return sign_in(self, base_url)

    def prepare_setup(self):
        self.start('Deposit strategy | Prepare lower-rate source deposit',
                   'Explicit scenario setup: prepare one KRW1,000,000 12-month 2.9% real-time deposit owned by Gildong Hong. Do not submit twice.',
                   'Gildong Bank')
        self.click_text('Deposits', bbox=[1270, 230, 210, 50])
        self.click(1550, 400)
        self.key(0xFFE3, 0xFF57)
        time.sleep(1)
        self.locate('You have no term deposits.', bbox=[440, 500, 1040, 500])
        self.checkpoint('2.9%', 'source_contract_rate', contains=True, bbox=[970, 100, 480, 850])
        self.click_text('Open deposit', bbox=[970, 100, 480, 850])
        self.fill_below('Deposit amount (KRW)', str(PRINCIPAL), bbox=[700, 250, 520, 650])
        self.click_text('Review interest and open deposit', bbox=[700, 250, 520, 650])
        self.checkpoint(SOURCE_ACCOUNT, 'source_payout_account', contains=True, bbox=[700, 250, 520, 650])
        self.checkpoint('KRW 1,000,000', 'source_principal', bbox=[700, 250, 520, 650])
        self.checkpoint('Real time', 'source_real_time', bbox=[700, 250, 520, 650])
        self.checkpoint('KRW 29,000', 'source_maturity_interest', bbox=[700, 250, 520, 650])
        self.evidence('source-deposit-review')
        self.setup_prepared = True
        return {'prepared': True, 'submitted': False, 'amount_krw': PRINCIPAL, 'annual_rate_percent': '2.9'}

    def submit_setup(self):
        if not getattr(self, 'setup_prepared', False):
            raise ValueError('Prepare and inspect the lower-rate deposit in this live session first.')
        marker = self.directory / 'source-setup-submission.json'
        if marker.exists():
            raise ValueError('A setup submission exists. Reconcile the live deposit before retrying.')
        self.click_text('Verify OTP', bbox=[700, 250, 520, 650])
        marker.write_text(json.dumps({'state': 'submission_started', 'account': SOURCE_ACCOUNT, 'amount_krw': PRINCIPAL}) + '\n')
        time.sleep(1)
        self.demo_keypad(otp=True, submit='Open term deposit', bbox=[700, 250, 520, 600])
        self.checkpoint('Deposit opened', 'source_deposit_opened', bbox=[700, 400, 520, 250])
        self.evidence('source-deposit-opened')
        marker.write_text(json.dumps({'state': 'receipt_verified', 'account': SOURCE_ACCOUNT, 'amount_krw': PRINCIPAL}) + '\n')
        self.setup_prepared = False
        return {'submitted': True, 'receipt_verified': True}

    def bind_redemption_review(self, decision_file, *, deposit_id, start_date, maturity_date, available_after_redemption_krw):
        """Called only after the opening ledger and unique active contract were verified."""
        from hashlib import sha256
        frame = self.screen(bbox=[700, 350, 520, 430])
        labels = {row['text'].strip() for row in frame['lines'] if row['confidence'] >= 0.8}
        required = {'Redeem deposit early', 'Gildong Term deposit', 'KRW 1,000,000', '0.3% p.a.', 'KRW 0', SOURCE_ACCOUNT}
        if not required <= labels:
            raise ValueError('The current early-redemption review no longer matches the verified source contract.')
        observed = dict(deposit_id=deposit_id, start_date=start_date, maturity_date=maturity_date,
                        early_interest_krw=0, available_after_redemption_krw=available_after_redemption_krw)
        require_move_decision(decision_file, **observed)
        self.prepared_redemption = (sha256(Path(decision_file).read_bytes()).hexdigest(), observed)
        return {'quote_verified': True, 'early_interest_krw': 0, 'payout_krw': PRINCIPAL}

    def submit_redemption(self, decision_file):
        from hashlib import sha256
        if not hasattr(self, 'prepared_redemption'):
            raise ValueError('Bind the live redemption review to the positive decision first.')
        digest, observed = self.prepared_redemption
        require_move_decision(decision_file, **observed)
        if sha256(Path(decision_file).read_bytes()).hexdigest() != digest:
            raise ValueError('The decision changed after the live review.')
        marker = self.directory / 'source-redemption-submission.json'
        if marker.exists():
            raise ValueError('A redemption attempt exists. Reconcile the contract before any retry.')
        self.click_text('Verify OTP', bbox=[700, 350, 520, 430])
        marker.write_text(json.dumps({'state': 'submission_started', 'decision_digest': digest, 'deposit_id': observed['deposit_id']}) + '\n')
        time.sleep(1)
        self.demo_keypad(otp=True, submit='Redeem deposit early', bbox=[700, 250, 520, 600])
        self.checkpoint('Deposit redeemed', 'source_deposit_redeemed', bbox=[700, 400, 520, 250])
        self.evidence('source-deposit-redeemed')
        marker.write_text(json.dumps({'state': 'receipt_verified', 'decision_digest': digest, 'deposit_id': observed['deposit_id']}) + '\n')
        return {'redeemed': True, 'receipt_verified': True}

    def prepare_transfer(self, decision_file):
        """Prepare, but do not submit, the same-owner principal transfer."""
        from hashlib import sha256
        if not hasattr(self, 'prepared_redemption'):
            raise ValueError('Reconcile and bind the source contract in this live session first.')
        require_move_decision(decision_file, **self.prepared_redemption[1])
        marker = self.directory / 'source-redemption-submission.json'
        receipt = json.loads(marker.read_text())
        digest = sha256(Path(decision_file).read_bytes()).hexdigest()
        if receipt.get('state') != 'receipt_verified' or receipt.get('decision_digest') != digest:
            raise ValueError('Verify the matching redemption before preparing a transfer.')
        self.start('Deposit strategy | Transfer redeemed principal to same owner',
                   'Transfer exactly KRW1,000,000 to Gildong Hong personal RPA account210-100-000121 after verified redemption and recipient review.',
                   'Gildong Bank')
        self.click_text('Confirm', bbox=[700, 400, 520, 250])
        self.click(1550, 400)
        self.key(0xFFE3, 0xFF50)
        time.sleep(1)
        self.click_text('Transfer', bbox=[850, 180, 210, 50])
        x1, y1, x2, y2 = self.locate('Receiving bank and account')
        self.click(x1 + 80, y2 + 30)
        self.key(0xFF50)
        self.key(0xFF54)  # RPA Bank is second in the Gildong bank selector.
        self.key(0xFF0D)
        self.key(0xFF09)
        self.text(DESTINATION_ACCOUNT)
        self.fill_below('Transfer amount (KRW)', str(PRINCIPAL))
        self.fill_below('Memo (optional)', 'Rate migration')
        self.click_text('Continue to review')
        frame = self.screen(bbox=[700, 300, 520, 550])
        text = '\n'.join(row['text'] for row in frame['lines'] if row['confidence'] >= 0.8)
        compact = ''.join(char for char in text if char.isdigit())
        if not all(value in text for value in (OWNER, 'RPA Bank', '1,000,000')) or DESTINATION_ACCOUNT.replace('-', '') not in compact or SOURCE_ACCOUNT.replace('-', '') not in compact or 'KRW 0' not in text:
            raise ValueError('The receiving owner, bank, account, or principal does not match the decision. No transfer submitted.')
        self.evidence('same-owner-transfer-review')
        self.prepared_transfer = digest
        return {'prepared': True, 'submitted': False, 'owner': OWNER, 'destination': DESTINATION_ACCOUNT, 'amount_krw': PRINCIPAL}

    def submit_transfer(self, decision_file):
        from hashlib import sha256
        digest = sha256(Path(decision_file).read_bytes()).hexdigest()
        if not hasattr(self, 'prepared_redemption'):
            raise ValueError('The live source-contract evidence is missing.')
        require_move_decision(decision_file, **self.prepared_redemption[1])
        if getattr(self, 'prepared_transfer', None) != digest:
            raise ValueError('Prepare the exact same-owner transfer with this decision first.')
        marker = self.directory / 'source-transfer-submission.json'
        if marker.exists():
            raise ValueError('A transfer attempt exists. Reconcile both histories before any retry.')
        self.click_text('Verify OTP', bbox=[700, 300, 520, 550])
        marker.write_text(json.dumps({'state': 'submission_started', 'decision_digest': digest, 'destination': DESTINATION_ACCOUNT, 'amount_krw': PRINCIPAL}) + '\n')
        time.sleep(1)
        self.demo_keypad(otp=True, submit='Send transfer', bbox=[700, 250, 520, 600])
        self.checkpoint('Transfer complete', 'same_owner_transfer_complete', bbox=[700, 350, 520, 400])
        self.evidence('same-owner-transfer-complete')
        marker.write_text(json.dumps({'state': 'receipt_verified', 'decision_digest': digest, 'destination': DESTINATION_ACCOUNT, 'amount_krw': PRINCIPAL}) + '\n')
        return {'submitted': True, 'receipt_verified': True}

    def inspect_for_decision(self, decision_file):
        """Find the exact opening entry, then require one matching active contract."""
        import re
        decision = json.loads(Path(decision_file).read_text())
        source = decision.get('source', {})
        contract = decision.get('existing_contract', {})
        if source.get('account') != SOURCE_ACCOUNT or not source.get('deposit_id'):
            raise ValueError('The decision must identify the personal source deposit.')
        self.start('Deposit strategy | Verify exact source contract and quote',
                   'Search the opening transaction ID, verify its source account and principal, then inspect the unique active deposit quote without submitting.',
                   'Gildong Bank')
        # Use the live account card, never a historical transaction's balance.
        current = self.screen(bbox=[450, 680, 650, 100])
        if SOURCE_ACCOUNT not in current['text']:
            raise ValueError('The live source account card is not visible.')
        balances = [int(m.group(1).replace(',', '')) for row in current['lines']
                    if row['confidence'] >= 0.8
                    and (m := re.fullmatch(r'KRW\s+([\d,]+)', row['text'].strip()))]
        if len(balances) != 1:
            raise ValueError('The current source account balance is ambiguous.')
        available_after_redemption = balances[0] + PRINCIPAL
        self.click_text('Activity', bbox=[1060, 180, 210, 50])
        rect = self.locate('Bank, account', contains=True, bbox=[1050, 450, 420, 80])
        self.click((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
        self.text(source['deposit_id'])
        time.sleep(1)
        self.checkpoint(source['deposit_id'], 'exact_opening_entry', bbox=[440, 560, 1040, 120])
        frame = self.screen(bbox=[440, 570, 1040, 100])
        text = frame['text']
        if SOURCE_ACCOUNT not in text or '-KRW 1,000,000' not in text:
            raise ValueError('The opening entry does not match the source account and principal.')
        self.click_text('Deposits', bbox=[1270, 230, 210, 50])
        self.click(1550, 400)
        self.key(0xFFE3, 0xFF57)
        time.sleep(1)
        frame = self.screen(bbox=[450, 760, 1000, 230])
        text = frame['text']
        if not all(value in text for value in ('Gildong Term deposit', '1,000,000', 'Active', contract.get('start', ''), contract.get('maturity', ''))):
            raise ValueError('The active source contract no longer matches the decision.')
        if sum(row['text'].strip() == 'Redeem early' for row in frame['lines']) != 1:
            raise ValueError('The source contract is ambiguous; do not redeem by position.')
        self.click_text('Redeem early', bbox=[450, 760, 1000, 230])
        self.evidence('source-early-redemption-quote')
        return self.bind_redemption_review(decision_file, deposit_id=source['deposit_id'],
                    start_date=contract['start'], maturity_date=contract['maturity'],
                    available_after_redemption_krw=available_after_redemption)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['login', 'setup', 'inspect', 'execute'])
    parser.add_argument('--port', type=int, default=5900)
    parser.add_argument('--base-url', default='http://192.168.122.1:8766')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'recordings/gildong')
    parser.add_argument('--decision', type=Path)
    args = parser.parse_args()
    if args.stage in ('inspect', 'execute') and args.decision is None:
        parser.error('--decision is required for inspection or execution')
    agent = SourceAgent(args.port, args.output)
    try:
        agent.login_personal(args.base_url)
        if args.stage == 'setup':
            agent.prepare_setup()
            agent.submit_setup()
        elif args.stage in ('inspect', 'execute'):
            agent.inspect_for_decision(args.decision)
            if args.stage == 'execute':
                agent.submit_redemption(args.decision)
                agent.prepare_transfer(args.decision)
                agent.submit_transfer(args.decision)
    finally:
        agent.stop()


if __name__ == '__main__':
    main()
