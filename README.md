<picture>
  <source media="(prefers-color-scheme: dark)" srcset="ui/public/brand/vona-dark.svg">
  <img src="ui/public/brand/vona-light.svg" width="200" alt="VONA">
</picture>

# VONA AI

**Naturally Intelligent.**

VONA is a self-hosted AI voice agent platform for businesses and individuals. The product aims to make ordinary telephone conversations feel natural while giving owners control over information, permissions and escalation. Thailand is our first market.

[Private repository](https://github.com/firmeen/VONA) · [Product vision](docs/PRODUCT_VISION.md) · [Roadmap](docs/ROADMAP.md)

## What you can explore

- Manage local accounts, workspaces, voice agents and workflow runs.
- Build a flow on the canvas. The overview includes ten optional examples with Thai dialogue. New blank flows start with a Thai greeting.
- Configure provider connections, models, tools, knowledge sources and telephony. Real conversations require appropriate services and credentials. Some features use Dograh's managed services or require a separate licence.

Businesses can design reception, support, property and booking workflows. Individuals can explore screening, missed calls and scheduling. Natural Thai prosody, adaptive turn-taking, predictive preparation and Thai carrier performance are research goals. No carrier, voice quality, billing or latency guarantee is implied.

## Getting started

The tested machine uses Docker Desktop with Linux containers and a private Compose profile. Open [the local console](http://localhost:3010) and use your existing local account. To explore without a managed model key, open Voice Agents, choose Create Agent and select the blank canvas. Creating an agent writes to your workspace.

For installation, configuration, rebuilds and rollback see [Local development](docs/LOCAL_DEVELOPMENT.md). Keep secrets outside Git. The inherited quick-start and upstream image tags do not install the custom VONA stack.

## How it works

```mermaid
flowchart LR
  Browser --> Gateway[Local nginx] --> UI[Next.js and React]
  UI --> API[FastAPI]
  API --> DB[(PostgreSQL and pgvector)]
  API --> Redis
  API --> MinIO
  API --> Voice[Pipecat]
  Voice -. when enabled .-> Services[Speech, models and telephony]
```

The TypeScript interface is in `ui/`, Python services are in `api/`, local image definitions are in `deploy/vona/` and product notes are in `docs/`. The provider registry includes Google models. Carrier options include Twilio and SIP, subject to credentials and routing. [Phase 3A](docs/CONNECTIVITY.md) permits selected provider TLS endpoints from the API and worker only. Public inbound routing remains disabled. Keep calls, recording and external processing disabled until authorization, consent and privacy controls are verified.

See [Architecture](docs/ARCHITECTURE.md), [Branding](docs/BRANDING.md) and [Upstream maintenance](docs/UPSTREAM_SYNC.md).

## Private telephone lab

The [VONA SIP lab](docs/TELEPHONY.md) lets you call extension 2000 from Docker. Asterisk routes the call to a dedicated VONA workflow. Pipecat returns a measured calibration tone. You can test SIP, RTP, signed media and cleanup without a carrier, AI credentials or public endpoints. Read the [verification report](docs/PHASE_3B2_VERIFICATION.md) before comparing local timings with speech latency.

### Thai Voice Lab

[Phase 3B.3](docs/AI_INTEGRATION.md) adds a dedicated inbound lab on extension 2001. You can preview synthetic Thai callers, run an offline SIP announcement or explicitly authorize a limited Gemini Live test. The microphone and public telephone routes are disabled. See [measured results](docs/PHASE_3B3_VERIFICATION.md) and [usage and cost scenarios](docs/AI_COST_ANALYSIS.md).

## Acknowledgements

Derived from [Dograh AI](https://github.com/dograh-hq/dograh). The upstream community code retains the [BSD 2-Clause licence](LICENSE). Commercial editions and third-party components have their own terms. Read [Third-party notices](THIRD_PARTY_NOTICES.md) before redistribution.
