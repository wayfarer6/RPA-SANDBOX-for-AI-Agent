# Gildong source driver / 길동은행 출금 측 드라이버

Run from the repository root with the repository Python environment. The source is VNC `127.0.0.1:5900`, HTTP `8766`, English UI, maximized Edge with its toolbar, 1920×1080 and 100% zoom.

```sh
.venv/bin/python examples/gildong-bank/strategy/gildong_agent.py login --output /tmp/source-inspection
.venv/bin/python -m unittest discover -s examples/gildong-bank/strategy -p test_gildong_agent.py
```

The separate `setup` command opens one fictional KRW 1,000,000, 12-month, 2.9% real-time deposit. It requires no existing term deposits and refuses a repeated submission marker. Inspect the actual opening ID and terms before calculating a new decision. `inspect --decision PATH` checks the current account balance, exact opening transaction, unique active contract, and early-redemption quote without submitting. `execute --decision PATH` adds redemption and a same-owner transfer to RPA personal account `210-100-000121`. It requires a current, live MOVE decision with verified same-owner identity, the matching deposit ID and maturity, a zero-interest quote, sufficient expected gain, and the minimum cash reserve.

These commands require the matching screen state and observed scenario. The checked-in decision and recordings document a completed run; do not execute them again against that ledger. Markers are reconciliation evidence and must not be deleted to force a retry. The live stages were executed and OCR-verified individually. The composed CLI passed guard tests and argument checks; it was not rerun after completion because that would duplicate transactions.

Six saved stages are discoverable in `recordings/gildong/collections.sqlite3`. `recordings/gildong/verified-results.json` records IDs, balances, screenshots and timestamps. Robot wrappers use port 5900 and the recorder's `--exec-replay` entry point. Protected PIN/OTP stages pause for fresh keypad input; set `RPA_CONTROL_URL` to the recorder sidebar for headless replay. The adaptive authoring helper reads only this simulator's public synthetic challenge from the visible screen and keeps input values out of recordings.

한국어: `login`은 로그인과 소유자 확인, `setup`은 시나리오용 예금 1회 개설, `inspect`는 현재 잔액·정확한 개설 거래·활성 계약·중도해지 견적 확인, `execute`는 검증된 MOVE 결정에 따른 해지 및 동일인 개인계좌 이체를 수행합니다. 완료된 원장을 대상으로 예제 결정을 다시 실행하지 마세요. 제출 마커가 있으면 거래내역을 먼저 대조해야 하며 재시도를 위해 삭제하면 안 됩니다. 실제 단계별 실행과 OCR 영수증 검증을 완료했고, CLI 조합은 중복 금융 거래를 피하기 위해 재실행하지 않았습니다. 모든 금액은 시뮬레이터 안의 가상 금액입니다.
