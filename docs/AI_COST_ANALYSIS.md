---
title: Voice cost and margin scenarios
description: Check target economics in baht while keeping actual invoices separate from estimates.
---

# Voice cost and margin scenarios

## 3B.4 accounting

The unchanged five-session ledger contains 19 usage rows, 145.634 connected seconds and 64,978 tokens. The fifth had no caller input. The old price scenarios give 1.4437 / 3.0721 THB per connected minute across five. They cannot authorize spend. See [Usage control](USAGE_CONTROL.md). A missing per-event estimate, interrupted session without an end, repeated within-turn signature or unpriced breakdown prevents treating the aggregate as reliable. The optional threshold checks reported estimates after events and cannot prevent in-flight cost. Interrupted-turn samples count dispatched output, not what a listener heard. Cancelled-generation tokens cannot always be attributed. No new provider data or invoice.

See the [31 December 2026 rhythm review](THAI_RHYTHM_REVIEW.md) for the five-session ledger, exhausted local permits and offline candidate results. The original four-session measurements below remain historical.

Four real synthetic sessions returned usage events. No billing record or carrier quote was available. Financial amounts are scenarios. The [Google price table](https://ai.google.dev/gemini-api/docs/pricing#gemini-4-live) lists Gemini 4 Live paid-equivalent input at USD 0.75 per million text tokens and USD 3 per million audio tokens. Output costs USD 4.50 and 12 respectively. The lab marks estimates with reported cached tokens as unknown for this model pending billing reconciliation. Confirm actual pricing and billing details before launch.

## Measured usage and equivalent cost

The trial collected 18 [usage events](https://ai.google.dev/api/live#LiveUsageMetadata) during four successful sessions. The table sums per-generation events, including repeated prompt context. Counts are not unique input tokens. No tools were called. No explicit cache discount was used. See [how turn costs compound](https://ai.google.dev/gemini-api/docs/live-api/best-practices#session-context-window).

| Session | Connected s | Prompt | Response | Thoughts | Total | Estimated AI THB/min at text vs audio residual rates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Aoede direct | 48.806 | 23548 | 2100 | 439 | 26087 | 1.7411 / 3.6609 |
| Kore direct | 45.746 | 23340 | 2045 | 444 | 25829 | 1.8320 / 3.8509 |
| SIP 95 | 12.597 | 4690 | 533 | 91 | 5314 | 1.3219 / 2.9627 |
| SIP 96 | 14.241 | 4688 | 494 | 56 | 5238 | 1.1222 / 2.5302 |
| All | 121.390 | 56266 | 5172 | 1030 | 62468 | 1.6592 / 3.5274 |

The retained modality breakdown identifies 11,378 text inputs, 6,962 audio inputs and 1,728 audio outputs. It does not account for 37,926 prompt tokens or 3,444 response tokens. No complete text-output split is available. The adapter retains selected fields and may omit other modalities or repeated entries. Do not interpret the missing breakdown as zero or assign it to a specific modality. Future work should aggregate repeated fields and reconcile numeric metadata with AI Studio without collecting audio.

The lab still displays unknown for incomplete per-event charges. For sensitivity only, the operator prices identified tokens at published rates and thoughts as text output. The two scenarios price all unclassified prompt and response tokens as text, then all as audio. At THB 34/USD, total equivalent AI cost is THB 3.3569 or 7.1365. These are illustrative scenarios, not bounds on an invoice. The small sample has high session initialization overhead, different speech duty cycles and no sustained conversation. No Thai trunk, phone charge, actual billing receipt or verified commercial margin exists.

### Decision at THB 4 per minute

Use connected provider time as the denominator. Add hypothetical carrier and infrastructure at 0.75 and 0.20 THB/min. The AI budget is 0.65 THB/min to keep 60% margin.

| Mix | AI THB/min | Direct THB/min | Profit THB/min | Margin |
| --- | ---: | ---: | ---: | ---: |
| Direct | 1.7851 / 3.7528 | 2.7351 / 4.7028 | 1.2649 / −0.7028 | 31.62% / −17.57% |
| SIP | 1.2159 / 2.7332 | 2.1659 / 3.6832 | 1.8341 / 0.3168 | 45.85% / 7.92% |
| Combined | 1.6592 / 3.5274 | 2.6092 / 4.4774 | 1.3908 / −0.4774 | 34.77% / −11.93% |

Under the SIP text-residual scenario only 0.3841 THB/min remains for all non-AI costs at target margin. Under the audio-residual scenario AI exceeds the entire 1.60 budget. Do not quote a fixed 60% margin based on the linear model below. Reconcile actual billable modalities, call lengths, carrier rounding and context costs first. Re-run `Voice.ps1 cost` after any additional tests. The output separates measured event scenarios from the original planning model.

## Original planning assumptions

Use THB 34/USD, one audio input minute and 0.4 generated audio minutes per minute connected, 1,000 text input tokens and 100 text output or reasoning tokens per minute. Google publishes approximate audio rates of USD 0.005/input minute and 0.018/output minute. In a linear case before extra history the AI estimate is `34 × (0.005 + 0.4 × 0.018 + 0.00075 + 0.00045) = 0.4556` THB/min. The illustrative carrier and infrastructure assumptions are THB 0.75 and 0.20/min. No vendor has offered those prices. Exclude tax, customer acquisition, fixed support, minimum billable increments, failed calls and idle capacity. Include each in a commercial forecast.

## Linear case in THB

At a selling price of 4.00 and target margin of 60%, direct costs may total 1.60 per minute. AI ceiling assumes the modeled non-AI costs. Non-AI ceiling assumes the modeled AI costs. You cannot simultaneously spend both ceilings.

| Minutes | Revenue | AI | Direct total | Gross profit | Margin | AI ceiling | Non-AI ceiling |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4 | 0.4556 | 1.4056 | 2.5944 | 64.86% | 0.65 | 1.1444 |
| 5 | 20 | 2.278 | 7.028 | 12.972 | 64.86% | 3.25 | 5.722 |
| 10 | 40 | 4.556 | 14.056 | 25.944 | 64.86% | 6.5 | 11.444 |
| 20 | 80 | 9.112 | 28.112 | 51.888 | 64.86% | 13 | 22.888 |
| 100 | 400 | 45.56 | 140.56 | 259.44 | 64.86% | 65 | 114.44 |
| 1,000 | 4,000 | 455.6 | 1,405.6 | 2,594.4 | 64.86% | 650 | 1,144.4 |
| 10,000 | 40,000 | 4,556 | 14,056 | 25,944 | 64.86% | 6,500 | 11,444 |
| 100,000 | 400,000 | 45,560 | 140,560 | 259,440 | 64.86% | 65,000 | 114,440 |

## Sensitivity and long calls

With the same AI and infrastructure inputs, a THB 0.25 carrier cost gives 77.36% gross margin. THB 1.00 gives 58.61%. The carrier ceiling is THB 0.9444. Reconcile provider CDRs, trunk rental divided by real minutes, concurrent channels and rounding before treating that ceiling as viable.

[Context can be billed again on subsequent turns](https://ai.google.dev/gemini-api/docs/live-api/best-practices). To stress the linear model, assume three turns per minute, equal new audio per turn and full prior audio charged again at the input rate. No compression, discount or additional repeated text is modeled. Repricing prior output audio as input gives an extra `34 × (0.005 + 0.4 × 0.018 × 3/12) / 3 × (3 × minutes − 1) / 2` THB per minute. This yields AI costs of 0.5327, 0.9951, 1.5731 and 2.7291 THB/min at 1, 5, 10 and 20 minutes. At five minutes the modeled total reaches 1.9451 THB/min, missing the target. Actual token events, cache hits and turn lengths will decide. Do not promise 60% yet.

Run `python deploy\vona\telephony\analysis_voice.py cost --fx 34 --phone 0.75 --infra 0.20` from VONA. `Voice.ps1 report` reads sanitized per-session metadata. Unknown modality splits produce an unknown estimate. Costs depend on whether usage events are incremental or cumulative. Reconcile them with the provider before aggregating or charging anyone. No billing code was added.
