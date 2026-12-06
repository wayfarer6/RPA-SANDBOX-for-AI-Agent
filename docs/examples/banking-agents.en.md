# Two agents, two banks, one observable RPA workflow

[한국어](banking-agents.ko.md)

[Watch the English explainer (3:29)](../media/gildong-bank/demo.en.mp4) · [English subtitles](../media/gildong-bank/demo.en.srt) · [Full Multi-View capture (18:07)](../media/gildong-bank/multiview-full.mp4)

Continue with [the smart deposit strategy](deposit-strategy.en.md): compare net benefit, redeem, transfer and reinvest, or keep the original contract.


The explainer trims setup and OCR waits and labels two genuine receipt screenshots as still evidence. The shared full recording preserves the complete observed session, including calibration and recovery. The Korean version uses the same verified run with translated captions.

This example pairs an AI agent's screen interpretation with RPA Sandbox's recorded VNC inputs and OCR checkpoints. Two independent Windows desktops show the customer-facing UI of fictional banks. Both apps share a local SQLite ledger, so a transfer can be checked from the sender and recipient sides.


![The actual RPA Sandbox Multi-View showing both independent bank desktops](../media/gildong-bank/multiview.png)

## Demo topology

| Role | VNC target from the recorder host | Bank on the host | Task |
| --- | --- | --- | --- |
| Agent 1 | `127.0.0.1:5901` | RPA Bank, HTTP 8765 | Open an expenses account and pay a demo invoice |
| Agent 2 | `127.0.0.1:5900` | Gildong Bank, HTTP 8766 | Compare rates, inspect the incoming payment, and request a demo loan |
| Observer | RPA Sandbox Multi-View | Both desktops | Watch the actual desktop actions and record the session |

The available recording environment uses Windows guests on KVM/QEMU, whose host gateway is `192.168.122.1`. For Windows hosts with VirtualBox, use the separate [VirtualBox and VNC setup guide](../sandbox/windows-virtualbox-vnc.en.md), including guest licensing requirements. Under default VirtualBox NAT, use `10.0.2.2` in guest bank URLs.

Start the bank apps from the repository root:

```sh
python3 examples/gildong-bank/start_banks.py
```

Both HTTP services listen on `0.0.0.0`. In the guest browsers use the host address reachable from that guest, for example `http://192.168.122.1:8765/?lang=en`. The financial comparison page is `/financial_rates.html?lang=en` on either bank port.

## What the agent and recorder each do

The agent locates rendered labels and input fields from VNC screenshots and OCR. RPA Sandbox records pointer and keyboard input, exports Python/Robot stages, and saves named OCR checkpoints. Target interaction goes through the recorder's VNC authoring path. No browser DOM selectors or bank state-write API are used to perform the banking actions.

The demo drivers use the same local `authoring.Authoring` implementation that backs `rpa_record_start`, `rpa_record_screen`, `rpa_record_input`, and `rpa_record_stop`. They require the repository's recorder dependencies and a reachable VNC target. This is an example of agent-authored screen automation; running the Python driver itself does not call a language model.

A complete task has meaningful stage boundaries: sign in, prepare a mutation, submit once, and verify its result. The two agents may inspect separate desktops concurrently, but ledger-changing actions should be serialized because both banks share revision-controlled state. If the shared MCP worker reports an active recording, finish that recording before sending another recording or replay request.

## Account opening and invoice payment

The verified RPA Bank flow signs in as the seeded fictional corporate customer, opens a checking account named **AI Expenses**, and sends **KRW 25,000** to Gildong account **520-100-000121**, with memo **AI demo invoice**. Account opening and transfer have separate receipts and must be verified separately. A newly opened checking account has no funds; the invoice payment uses an existing funded source account.

After submission, inspect the sender's transaction history and the recipient's Gildong account. A success banner alone is insufficient to demonstrate both sides of the transfer. Account creation and payments change the demo ledger; rerunning these stages can create additional accounts or payments.

![A new AI Expenses account opened through the actual bank UI](../media/gildong-bank/account-opened.png)

The verified account number is **410-100-000001**, initially funded with **KRW 0**.

![Confirmed KRW 25,000 invoice transfer to the Gildong account](../media/gildong-bank/payment-receipt.png)

The sender receipt records **75623de0-6cd4b048**. Its source balance changed from **KRW 148,520,000** to **KRW 148,495,000**. The recipient independently confirmed the same transaction and a **KRW 5,025,000** balance.

![Recipient-side transaction history verifies the same payment ID and KRW 5,025,000 balance](../media/gildong-bank/incoming-payment.png)

## Rate comparison and loans

![The English comparison page on the actual Windows VNC desktop, showing term-deposit rates](../media/gildong-bank/financial-rates.png)

The agent reads the same comparison table a person sees. This screenshot is captured from the VNC guest, including its browser window.

The comparison page uses illustrative advertised rates for both banks. For example, its annual personal-loan rates are **4.95%** for RPA Bank and **4.15%** for Gildong Bank. At the page's default KRW 10,000,000 principal, that corresponds to illustrative annual interest of KRW 495,000 and KRW 415,000, a KRW 80,000 difference.

![Loan-rate comparison with annual interest and rate gaps for both fictional banks](../media/gildong-bank/financial-loan-rates.png)

**The actual loan form is a different simulation:** its revolving loan has 0% interest and a KRW 10,000,000 limit. The demo requests KRW 100,000 and checks the resulting principal and checking balance. It does not claim to originate a loan at the comparison page's advertised rate. None of these actions involve real money, real credit underwriting, or a real payment network.

![The actual Gildong loan receipt shows KRW 100,000 disbursed and outstanding](../media/gildong-bank/loan-receipt.png)

![Outstanding principal after the simulated loan](../media/gildong-bank/loan-balance.png)

The verified loan transaction is **ac4b8c99-a43b9fb8**. The recipient checking balance is now **KRW 5,125,000**: KRW 5,000,000 opening balance + KRW 25,000 received + KRW 100,000 borrowed. Outstanding principal is **KRW 100,000**. A read-only ledger check agrees with the visible receipts; no backend write API was used to create these transactions.

## Shuffled PIN and OTP keypads

The demo displays synthetic practice PINs and one-time codes alongside a shuffled keypad. The adaptive driver reads the current keypad using OCR, checks that all digits can be identified unambiguously, and then sends VNC pointer input. It stops when the screen is ambiguous. This helper is specific to the fictional app's openly displayed practice codes; it is not a mechanism for obtaining real banking credentials.

Generated replay replaces credential-block keypad clicks with a fresh-input pause; code values are not embedded as text. Raw events retain pointer coordinates and virtual-keypad tap metadata, so handle raw traces as lab evidence. The low-level exported replay waits for fresh input instead of reusing stale digit coordinates. Use the noVNC toolbar to enter the current code and resume, or let an authorized agent inspect the current screen and handle the pause. Do not describe that raw replay as unattended automation. The adaptive authoring driver can complete the synthetic keypad step automatically and records a fresh trace.

## Run the adaptive demo recipes

The calibrated layouts differ: **RPA Bank uses Edge in F11 full-screen mode**, while **Gildong Bank uses a maximized Edge window with its toolbar visible**. Both use 1920×1080 and 100% scaling/zoom. OCR searches within calibrated regions; these recipes are not independent of window layout. Re-record or recalibrate when the layout changes.


Prepare an open browser on each VNC desktop and keep the services running. These commands perform fictional account/transfer/loan operations and capture fresh recording folders; they are not read-only checks. Run them in order so the recipient can inspect the completed payment.

```sh
.venv/bin/python examples/gildong-bank/recordings/rpa-bank/agent_driver.py \
  --port 5901 --url 'http://192.168.122.1:8765/?lang=en'
.venv/bin/python examples/gildong-bank/recordings/gildong/agent_driver.py \
  --port 5900 --base-url 'http://192.168.122.1:8766'
```

Replace the base addresses with the host reachable from your guests. These scripts use the Python environment's recorder and OCR dependencies. Any required VNC passwords are resolved through the saved RPA Sandbox connection profile; they are not embedded in the examples. Keep the two recordings directories separate when configuring workspace collections.

The combined [Robot suite](../../examples/gildong-bank/demo.robot) runs both adaptive recipes sequentially. It records new stages under the Robot output directory. Set `RPA_PYTHON`, `RPA_BANK_URL`, and `GILDONG_BANK_URL` for your environment before running `robot -d results/banking examples/gildong-bank/demo.robot`. The suite has been syntax-checked with Robot dry-run; individual live stages are verified separately in this guide.

## Capture another Multi-View session

Prepare both desktops at **1920 × 1080**, Windows display scaling **100%**, browser zoom **100%**, and recorder Display Scale **1.0**. Use shared VNC sessions so the recorder and observer can connect together. Keep the browser window state stable during a stage.

The optional capture utility uses Playwright only to record the local Multi-View observer page; it does not drive either bank's web DOM.

```sh
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python examples/gildong-bank/tools/capture_multiview.py --output /tmp/bank-video
```

Stop by creating `/tmp/bank-video/stop`; the context then closes and finalizes the WebM. Its `capture.json` stores the start time for aligning explanatory captions. On Windows use the corresponding `.venv\Scripts\python.exe` and a Windows output path. You can also record the visible Multi-View window with your screen recorder.

## Saved recordings and validation limits

| Recording folder | Collection | Pipeline |
| --- | --- | --- |
| `examples/gildong-bank/recordings/rpa-bank` | `rpa-bank-demo` | `a59fc7b9bd1d47b1a068e1f4a9d90001` (open and authenticate) |
| `examples/gildong-bank/recordings/gildong` | `6f34a891875249eaaa8fc64f99b230b5` | `18a21273444945fe83d99ad32bb5aac7` (comparison, sign-in, reconciliation, loan) |

Select the corresponding folder as a workspace's recordings directory. [RPA verification details](../../examples/gildong-bank/recordings/rpa-bank/verified-results.json) and [Gildong verification details](../../examples/gildong-bank/recordings/gildong/verified-results.json) list the exact stage IDs, amounts, and OCR results.

The clean RPA open-login stage and Gildong rates stage were replayed at speed 1.0 and both exited 0. All 11 Robot suites/pipelines passed dry-run; the keypad helper's two contract tests passed. Individual live financial actions and receipts were verified, but the final combined CLI recipe was not rerun end-to-end because that would create another account and repeat the payment/loan.

The account-opening calibration trace includes an expired-OTP recovery and is **evidence only**, excluded from the replay collection. Use the adaptive recipe for fresh account opening. The saved payment and Gildong financial pipeline are **one-run fixture examples**: their transaction IDs and closing-balance assertions match this captured ledger. Do not rerun them on the completed ledger and expect idempotent behavior. Standalone generated Robot credential wrappers may require the declared runtime variable even when the actual keypad is handled by a pause; prefer the recorder/MCP control flow for those stages and never place credential values in source files.

## Recovery and repeat runs

Check the current receipt and ledger before retrying after a timeout. A failed screenshot or OCR checkpoint does not prove a submitted transaction failed. Do not automatically repeat an account creation, transfer, or loan submission. Preserve the current screen for inspection.

Keep generated runtime screenshots, logs, and SQLite state private to the lab. The source example excludes its database from Git. To start a deliberately fresh demo, stop both bank services and archive or remove `examples/gildong-bank/rpa_bank.sqlite`, then restart them. This discards all prior fictional transactions, so do not do it during another agent's run.
