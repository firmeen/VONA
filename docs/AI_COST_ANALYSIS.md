---
title: Voice cost and margin scenarios
description: Check target economics in baht while keeping actual invoices separate from estimates.
---

# Voice cost and margin scenarios

No inference usage or billing record was available for this analysis. No carrier quote is assumed. All values below are planning estimates. The [Google price table](https://ai.google.dev/gemini-api/docs/pricing#gemini-4-live) lists Gemini 4 Live paid-equivalent input at USD 0.75 per million text tokens and USD 3 per million audio tokens. Output costs USD 4.50 and 12 respectively. The lab marks estimates with reported cached tokens as unknown for this model pending billing reconciliation. Confirm actual pricing and billing details before launch.

## Assumptions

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
