# Deposit decision and recorded bank stages

[English walkthrough](../../../docs/examples/deposit-strategy.en.md) · [한국어 설명](../../../docs/examples/deposit-strategy.ko.md)

`planner.py` evaluates observed terms without connecting to a bank. `case-hold.json` is a modeled counterexample: it must produce KEEP and must never trigger a transaction. `scenario_kind: live` distinguishes an observed case from a modeled example; it does not replace the driver's screen checks.

```sh
python3 planner.py case-hold.json --output /tmp/decision-hold.json
python3 -m unittest discover -s . -p 'test_*.py'
```

Run these commands from this directory. The driver tests also load the repository recorder modules, so use the repository environment when needed.

`gildong_agent.py` authors the source stages over VNC 5900; `rpa_agent.py` authors the destination stages over VNC 5901. Both use the shared `BankAgent` implementation under `../recordings/rpa-bank/`. The calibrated layout is 1920×1080 at 100% scaling/zoom: Gildong Edge maximized with its toolbar, RPA Edge F11 fullscreen. Public synthetic PIN/OTP prompts are handled by the adaptive authoring helper. Exported recordings preserve named protected-input boundaries and pause for the current virtual keypad when replayed.

Saved financial recordings document a particular starting balance and contract. They are not idempotent recipes to rerun against the completed ledger. Submission markers prevent blind retries in the adaptive driver; a marker is evidence to reconcile, not a file to delete simply to bypass the guard. Inspect current accounts, contract status and Activity before resuming a failed stage.

Replay saved Python through `sample-rpa/gui_recorder-v7.py --exec-replay`, never by running a timestamped script directly. Supply the correct VNC target and recorder path for your machine. Review the stage's Robot metadata and prerequisites first. No real money, financial account or payment network is involved.

`case-live.json`, `decision-live.json` and `verified-results.json` preserve the November 30, 2026 run. A later demonstration requires fresh observed contract IDs, dates, balances and a current redemption quote; the drivers reject stale decisions. The packaged submission markers intentionally describe the completed run. Use a separate output directory for a genuinely new, inspected fixture.
