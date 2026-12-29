---
title: VONA Voice Lab privacy boundaries
description: Limit cloud testing to approved synthetic prompts and prepare for a separate production review.
---

# VONA Voice Lab privacy boundaries

## Development controls

The [Gemini API Additional Terms](https://ai.google.dev/terms) permit Google to use unpaid submissions and responses for improvement and allow human review. Personal, confidential and sensitive material must stay out. No customer or microphone data is authorized. This professional development trial uses only fictional examples. Verify eligibility for future consumer use separately. Never infer confidentiality from a zero charge.

| Boundary | Treatment |
| --- | --- |
| Browser and operator | Isolated lab login uses the existing local account. A single-use ticket authorizes the websocket. Local UI uses a password field. The key remains in the single API process, absent from Docker environment, provider rows, Git and the usage ledger. Never capture the input screen or raw frames. Do not save credentials in the browser. Local machine administrators, malware and privileged extensions remain a risk. |
| Source and fixtures | Reviewed fictional instructions, test cases, prices and utterances live in Git. Windows renders synthetic speech locally. Generated WAV and PCM/PCMU data are in the protected operator directory. Never replace them with caller recordings. |
| Google | After explicit activation only, Google's API receives the credential for authentication, model selection, fictional instructions, speech or greeting cue, and network metadata. Only the approved provider hostname is used. Output transcription is transient for the direct browser. No alternate provider, web search or tool is enabled. Provider retention, review and training are governed by its terms. |
| Telephony | Private PJSIP, ARI and media over isolated Docker links. SIP input matched against an approved synthetic set. Asterisk CDR/CEL disabled. The lab branch exits before ordinary recording, transcript orchestration and post-call inference. No recording or transcript URL was present on the observed 2001 runs. |
| Persistence | Existing PostgreSQL holds workflow configuration, lab run identifiers, test extension metadata, timestamps and numeric counters. ARI mappings use existing Redis. No new database, bucket or broker. Protected usage ledger records numeric durations, tokens, generated session IDs, error categories and attempts. Local browser captions are transient. Logs include operational events and synthetic IDs. Existing application data, MinIO and credentials are untouched. No claim of a complete forensic storage audit. |

The frontend policy blocks the microphone and camera. On the direct path, only fixture IDs are accepted. Any later human-input branch requires separate commercial authorization, reviewed provider terms, explicit browser permission initiated by the user, capture and stop controls, echo cancellation, 16 kHz conversion, bounded streaming, a separate ingress policy, staff training and verified deletion. Never enable a raw microphone path by merely changing the visible controls.

## Production gates

Review the [Thai PDPA, English translation from MDES](https://www.mdes.go.th/law/detail/1905-Personal-Data-Protection-Act--B-E--2562--2019-) with qualified Thai counsel. Document controller and processor roles, purposes, minimal fields and lawful grounds for each flow. Sections 22–24 guide minimization, notice and lawful basis. Assess special data under section 26, including biometric identification if later added. Sections 28–29 require assessment of transfer conditions and safeguards. Sections 37 and 40 address security and processor responsibilities. Verify current PDPC notices, applicable recording law, telecom obligations, retention schedules, data subject requests, incident reporting, transfer arrangements and processor contracts before trials with identifiable callers.

Give a clear AI disclosure and provider processing notice before collecting personal information. Decide separately whether recording is necessary, how callers can decline, which legal basis applies and how to reach a person. Do not assume every voice recording is biometric identification or that every recording has identical consent rules. No legal certification, carrier approval or consent collection system is claimed.

## Security review

Signed media checks, ARI authentication, existing permissions and organization checks remain enforced. Only one API process may operate the in-memory session gate. Keep the protected file ledger and one-worker restriction together. Do not horizontally scale this profile. The lab does not change the security of other provider records. Review app-level encryption before general BYOK rollout. Local HTTP and WebSocket traffic is only appropriate inside this trusted workstation. A production deployment needs transport authentication and encryption, stronger key management and audited tenant controls.
