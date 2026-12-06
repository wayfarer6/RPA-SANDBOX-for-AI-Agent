# RPA Bank and Gildong Bank bilingual demo

[한국어](README.ko.md) · [Two-agent banking walkthrough](../../docs/examples/banking-agents.en.md) · [Windows / VirtualBox / VNC setup](../../docs/sandbox/windows-virtualbox-vnc.en.md)

Two fictional banking apps and a financial rate comparison page with Korean/English switching. The banks share one SQLite database, including balances, transaction history, and scheduled transfers. Requires Python 3; no extra packages are needed.

From the repository root:

```sh
python3 examples/gildong-bank/start_banks.py
```

| Page | Local URL |
| --- | --- |
| RPA Bank | http://localhost:8765/ |
| Gildong Bank | http://localhost:8766/ |
| Financial rates | http://localhost:8765/financial_rates.html |

The rates page also works on port 8766. Append `?lang=en` to any page for English, or use its language switch.

Both servers listen on `0.0.0.0` (all IPv4 interfaces). From another computer or the VNC desktop, replace `localhost` with the server's reachable IP address or hostname. No source changes are needed when the server IP changes. Network routing and firewall rules must allow TCP ports 8765 and 8766; `0.0.0.0` is the bind address, not the remote browser's destination.

You can also start only one bank with `python3 examples/gildong-bank/rpa_server.py` (8765) or `python3 examples/gildong-bank/gildong_server.py` (8766). Paths resolve relative to the scripts, so any working directory is supported. Press Ctrl+C to stop.

`rpa_bank.sqlite` is created alongside the scripts on first startup and excluded from Git. To reset the demo, stop both servers and delete that file. This is a shared, unauthenticated simulation; use fictional data on a trusted lab network.

This example supplies the target web apps. Record workflows against these URLs using RPA Sandbox to create reusable replay scripts.

## Smart deposit migration

[English scenario and video](../../docs/examples/deposit-strategy.en.md) · [한국어 시나리오와 영상](../../docs/examples/deposit-strategy.ko.md)

The additional `/deposit_strategy.html` page explains MOVE and KEEP decisions with early-redemption loss and a fixed liquidity deadline. See `strategy/` for the transparent calculator and recorded VNC stages.
