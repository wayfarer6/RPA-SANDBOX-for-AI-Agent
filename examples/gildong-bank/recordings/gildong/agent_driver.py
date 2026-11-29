"""Author the Gildong Bank demo through RPA Sandbox VNC and OCR.

This is an adaptive authoring recipe, not a deterministic replay: each run
captures fresh stages and solves the fictional bank's displayed demo keypad.
Do not run against a real bank. Loan submission changes the demo ledger.
"""
import argparse
import importlib.util
from pathlib import Path
import shutil
import time

_SHARED = Path(__file__).resolve().parents[1] / 'rpa-bank' / 'agent_driver.py'
spec = importlib.util.spec_from_file_location('bank_demo_agent', _SHARED)
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
BankAgent = shared.BankAgent


def screenshot(agent, name):
    agent.call("rpa_record_screen", ocr=False, include_image=True)
    output = agent.directory / "screenshots" / (name + ".png")
    output.parent.mkdir(exist_ok=True)
    shutil.copyfile(agent.directory / "latest.png", output)


def capture_rates(a, base_url):
    """Capture a read-only stage that is safe to replay without financial effects."""
    a.start('Gildong Bank | Compare deposit and loan rates',
            'Compare illustrative deposit and loan rates in English. Read-only; no application or ledger changes.',
            'Financial rate comparison')
    a.navigate(base_url.rstrip('/') + '/financial_rates.html?lang=en')
    a.key(0xFF1B)
    a.click(1550, 400)
    a.checkpoint('Compare bank interest rates', 'comparison_loaded', bbox=[420, 280, 1000, 100])
    screenshot(a, 'financial-rates')
    a.input('scroll', x=1400, y=850, delta=5)
    time.sleep(1)
    a.checkpoint('Personal loan', 'loan_rates_visible', bbox=[420, 680, 250, 100])
    screenshot(a, 'financial-loan-rates')
    return a.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=5900)
    parser.add_argument('--base-url', default='http://192.168.122.1:8766')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent)
    parser.add_argument('--loan-amount', type=int, default=100000)
    args = parser.parse_args()
    if not 1 <= args.loan_amount <= 10000000:
        parser.error('The fictional loan amount must be from 1 to 10000000 KRW.')
    a = BankAgent(args.port, args.output)
    try:
        capture_rates(a, args.base_url)
        a.start('Gildong Bank | Certificate sign-in',
                'Open the English bank and sign into the seeded Gildong demo customer using the public synthetic keypad.',
                'Gildong Bank')
        a.navigate(args.base_url.rstrip('/') + '/?lang=en')
        a.click_text('Certificate sign-in', contains=True)
        time.sleep(1)
        a.demo_keypad(submit='Sign in', bbox=[700, 290, 520, 530])
        a.checkpoint('Account overview', 'signed_in')
        screenshot(a, "gildong-accounts")
        a.start('Gildong Bank | Verify incoming demo invoice',
                'Read the latest incoming KRW25,000 invoice payment from RPA Bank before applying for the demo loan.',
                'Gildong Bank')
        a.click_text('Activity', bbox=[1060, 180, 210, 50])
        a.checkpoint('+KRW 25,000', 'incoming_invoice_amount', bbox=[1180, 560, 160, 85])
        screenshot(a, "gildong-incoming-payment")
        a.start('Gildong Bank | Disburse demo loan',
                f'Apply for KRW {args.loan_amount:,} in the zero-interest loan simulation and verify the receipt. This stage changes fictional balances and outstanding principal.',
                'Gildong Bank')
        a.click_text('Loans', bbox=[440, 230, 210, 50])
        a.input('scroll', x=1500, y=850, delta=6)
        time.sleep(1)
        a.fill_below('Loan / repayment amount (KRW)', str(args.loan_amount))
        a.click_text('Request a loan')
        a.click_text('Verify OTP')
        time.sleep(1)
        a.demo_keypad(otp=True, submit='Disburse loan')
        a.checkpoint('Disburse loan Complete', 'loan_receipt')
        screenshot(a, "gildong-loan-receipt")
        a.click_text('Close')
        a.checkpoint('Outstanding loan', 'outstanding_loan')
        screenshot(a, "gildong-loan-balance")
        a.start('Gildong Bank | Reconcile final loan and payment',
                'Read transaction history after the incoming invoice and loan; inspect both posted credits and the resulting balance.',
                'Gildong Bank')
        a.click(1550, 400)
        a.key(0xFFE3, 0xFF50)
        time.sleep(1)
        a.click_text('Activity', bbox=[1060, 180, 210, 50])
        a.checkpoint('Disburse loan', 'loan_in_history', bbox=[620, 570, 300, 80])
        screenshot(a, "gildong-final-history")
    finally:
        a.stop()


if __name__ == '__main__':
    main()
