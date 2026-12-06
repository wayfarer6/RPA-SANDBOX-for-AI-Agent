# Moving a deposit only when the numbers justify it

[한국어](deposit-strategy.ko.md) · [Two-bank demo](banking-agents.en.md)

[Watch the English explanation](../media/deposit-strategy/demo.en.mp4) · [English subtitles](../media/deposit-strategy/demo.en.srt) · [Full Multi-View recording](../media/deposit-strategy/multiview-full.mp4)

Small bottom captions explain the decisions without covering the main bank controls. The edited video combines actual Multi-View clips with labelled evidence screenshots; the full capture includes OCR waits and calibration.

The agent compares visible offers, checks ownership and liquidity, and uses a transparent calculator before executing a fictional bank transaction through RPA Sandbox. A higher advertised rate alone is insufficient: early-redemption interest, forfeited contract interest, fees, minimum deposits and the date the customer needs the money all affect the decision.

![Both personal bank desktops in RPA Sandbox Multi-View](../media/deposit-strategy/multiview.png)

## Scenario A: move a newly opened deposit

The demo deliberately starts by opening a KRW 1,000,000, 12-month Gildong deposit at 2.9%. This setup makes the existing contract visible and reproducible. The source is Hong Gildong's personal account, `520-100-000121`. The destination is the same person's RPA account, `210-100-000121`, rather than the corporate account used by the invoice demo.

With a zero-won early-redemption quote and no simulated fees, keeping the deposit projects KRW 29,000 interest. RPA's eligible 12-month offer at 3.2% projects KRW 32,000. The modeled improvement is `0 + 32,000 − 29,000 = KRW 3,000`. The decision also requires a KRW 1,000 minimum benefit and KRW 500,000 liquid reserve.

The stages are: inspect rates and both owners; create the source fixture; inspect the actual redemption quote; calculate the decision; redeem once; transfer the principal; verify the incoming transfer; open the selected deposit once; verify its contract and both balances. New interest is projected at maturity, not earned at the moment of opening.

![The source contract review shows the principal, real-time clock and expected interest](../media/deposit-strategy/source-deposit-review.png)

![RPA deposit offers visible on the destination desktop](../media/deposit-strategy/destination-rates.png)

![The actual early-redemption quote: KRW 0 interest and KRW 1,000,000 payout](../media/deposit-strategy/source-early-redemption-quote.png)

The transfer receipt is **ac995d0c-e8b3b27a**. The destination independently verified **KRW 4,250,000** before reinvesting the principal.

![Same-owner transfer receipt](../media/deposit-strategy/transfer-complete.png)

![Replacement contract review: same calendar maturity and KRW 32,000 projected interest](../media/deposit-strategy/new-deposit-review.png)

The new active contract is **44a91adb-d3f374c9**: KRW 1,000,000 at 3.2%, real-time interest, displayed maturity November 30, 2027. Final checking balances are **KRW 4,125,000** at Gildong and **KRW 3,250,000** at RPA. Together with the new KRW 1,000,000 deposit, the original principal is conserved. The projected KRW 3,000 improvement has not yet been earned.

![New deposit opening receipt](../media/deposit-strategy/new-deposit-opened.png)

![Active replacement contract on the actual bank screen](../media/deposit-strategy/new-contract.png)

## Scenario B: keep an older deposit

This is a modeled counterexample, not another bank transaction. Assume the same 2.9% deposit began on June 3, 2026, and has been held for 180 days on November 30. The customer still needs the money by June 3, 2027.

| Comparison | Amount or constraint |
| --- | --- |
| Keep the original contract | KRW 29,000 projected interest |
| Early interest at 0.3%, rounded down | KRW 1,479 |
| New 12-month offer at 3.2% | Ineligible: matures after the liquidity deadline |
| Eligible 3-month offer at 2.4%, 90 days | KRW 5,917 projected interest |
| Change versus keeping | `1,479 + 5,917 − 29,000 = −KRW 21,604` |

The result is **KEEP**. A modeled decision or a KEEP result cannot authorize the live transaction drivers.

![The bilingual decision report, read on the actual VNC desktop](../media/deposit-strategy/decision.en.png)

## What this demonstrates

The AI agent interprets VNC screens and chooses the next action. The calculator performs auditable arithmetic; it is not a language model. The Python drivers use RPA Sandbox's authoring implementation to record UI input and OCR checkpoints. They do not transact through browser DOM selectors or bank APIs. Submission markers prevent blind retries after a potentially successful transaction; inspect the ledger and receipt before recovery.

The calculation compares one replacement product against the original contract using calendar dates. It assumes idle cash earns zero, no repeated rollovers and no simulated tax. The app settles using elapsed time and whole-won rounding, so equal displayed maturity dates do not imply identical maturity instants. This is a fictional teaching example, not a forecast of a real bank's proceeds.

Run the reproducible KEEP calculation from the repository root:

```sh
python3 examples/gildong-bank/strategy/planner.py \
  examples/gildong-bank/strategy/case-hold.json --output /tmp/decision-hold.json
```

For VM setup and the separate Windows guest license requirement, see [Windows, VirtualBox and VNC](../sandbox/windows-virtualbox-vnc.en.md).

The read-only bilingual decision page is available at `/deposit_strategy.html?lang=en` on either bank port. Its numbers are generated from the saved case files. Regenerate it with:

```sh
python3 examples/gildong-bank/strategy/render_report.py \
  examples/gildong-bank/strategy/decision-live.json \
  examples/gildong-bank/strategy/decision-hold.json \
  --output examples/gildong-bank/deposit_strategy.html
```
