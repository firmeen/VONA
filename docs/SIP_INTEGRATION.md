---
title: Planning a Thai SIP trunk
description: Prepare a disabled, provider-independent carrier configuration for Phase 3B.3.
---

# Planning a Thai SIP trunk

The [planning template](../deploy/vona/telephony/trunk.example.yaml) is inert. No loader, dialplan or Compose profile activates it. Keep the lab isolated. A mobile number entered in a form cannot supply a carrier route.

## Before the first real inbound call

1. Obtain approval, agree on a spend cap and select a carrier. Request a test DID or verified existing-number diversion, KYC requirements, Thai inbound reachability, concurrent call cap, codec order, DTMF, signaling and media IP ranges, supported transport and tariffs. Confirm the right to use the DID. No vendor has been selected.
2. Agree on registration or IP authentication. For registration, obtain a dedicated account, SIP domain, proxy, supported expiration, keepalive requirements and secret reference. Verify whether the provider supports a changing address. For IP authentication, arrange a stable public source IP, reciprocal carrier ACLs, monitored availability and failover. Do not rely on registration alone to secure inbound requests.
3. Deploy a hardened SBC or private interconnect with carrier-only signaling and bounded bidirectional media. Docker Desktop behind home NAT or CGNAT cannot guarantee inbound reachability. A registered signaling flow can still leave RTP unreachable. Verify advertised Via, Contact and SDP, NAT mappings, symmetric RTP, timeouts and source filtering. Prefer verified TLS and SRTP. Review any carrier exception before accepting unencrypted media.
4. Use a separate trunk endpoint, ingress context and production ARI profile. Permit only the assigned DID, normalize Thai addresses to E.164, and map to one approved organization and active workflow. Reject unmatched numbers and spoofed caller identity. Keep outbound disabled, including transfers. Never publish ARI or bridge a carrier to the lab.
5. Route to a test greeting or a separately authorized voice provider after disabling the calibration branch in the separate environment. Confirm provider permissions, privacy review, AI disclosure, recording policy, timeouts, human fallback and Thai language readiness. Set call limits, rate limits, a kill switch and audit controls.
6. Place one authorized inbound call. Validate SIP and RTP in both directions, cancellation, hangup, error fallback and carrier CDR reconciliation. Measure handset audio separately from server timing. Approve outbound service only in Phase 3D after recipient consent and caller-ID validation.

YaleCom, Call On Cloud, NT and Twilio are candidates for qualification. No claim is made here about current coverage or commercial eligibility.
