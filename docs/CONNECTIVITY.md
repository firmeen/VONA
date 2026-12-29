# Controlled provider connectivity

Phase 3A uses the existing dograh-local installation. HTTPS and WSS go through HAProxy in TCP mode. The API has no default route. The API and ARQ worker run in one container. A future worker container must be reviewed and explicitly authorized before it can use this policy.

```mermaid
flowchart LR
  Win[Windows localhost] --> N[loopback nginx]
  N --> UI
  N --> A[API and ARQ]
  N --> M[MinIO]
  UI --> A
  A --> PG[Postgres]
  A --> R[Redis]
  A --> M
  A -->|voice-link internal| G[HAProxy]
  G -->|provider-wan TCP 443| P[Allowlisted hosts]
```

- Keep app-network and voice-link internal. Only the gateway joins provider-wan. The existing loopback service retains its separate windows bridge. Redis, PostgreSQL, MinIO and UI join only app-network. No new published ports.
- The provider names in deploy/vona/providers.txt must match api.extra_hosts in phase3a.yaml. API resolution returns 10.254.73.2. HAProxy listens only on that address and accepts the API source 10.254.73.3. The /29 must not overlap an existing route.
- HAProxy checks the TLS ClientHello SNI against exact names before DNS. It selects a public IPv4 destination on port 443 and rejects private, loopback, link-local, reserved and other special ranges. No TLS keys, certificates, phone numbers or request bodies are needed by the gateway. The clients validate the original server certificate.
- Only the gateway uses Cloudflare DNS (1.1.1.1 and 1.0.0.1 over UDP 53). This exposes approved names to the resolver. Docker's embedded DNS returned repeated CNAME chains that failed in HAProxy for Twilio and Cartesia. Review organizational DNS policy before moving this setup. No Windows DNS settings change.
- Explicit HTTP_PROXY or HTTPS_PROXY is unnecessary. Twilio uses aiohttp, OpenAI uses SDK/HTTPX and WebSocket clients, Google Live uses the GenAI client, and Deepgram uses secure streaming. All must use hostname resolution and TLS SNI. Clients overriding DNS, custom endpoints, proxies, alternate regions, QUIC, raw SIP and RTP require separate review. A new domain is denied until both allowlists are updated. The managed model proxy remains disabled.
- This is host filtering. It cannot restrict paths, content, provider account, cost or operations inside the encrypted connection. Shared origins, domain fronting and misuse of authorized provider APIs remain risks. Do not treat it as tenant isolation or data-loss prevention. Keep provider permissions minimal and add budgets and audit controls before live usage. The relay has direct network reachability and must be trusted. It runs without Linux capabilities or a writable root filesystem. It logs only approved host names, timing and routing results, with bounded log rotation.

## Operations

From D:\Project\VONA in PowerShell, first check the image digest and policy. Build.ps1 api builds the local 3A API tag. The pinned HAProxy image must already exist locally or be pulled explicitly by digest. Connectivity.ps1 enable copies phase3a.yaml into the existing operator images.yaml after backing up the matching Phase 2 configuration. It targets only the gateway and API. Always use the existing Compose project and its protected environment.

```powershell
.\deploy\vona\Connectivity.ps1 check
Get-Content -Raw .\deploy\vona\check_internal.py | docker compose --project-directory ..\Dograh exec -T api python -
..\Dograh-Local\Dograh.ps1 health
..\Dograh-Local\Dograh.ps1 logs -Service egress -Tail 25
```

The connectivity command makes unauthenticated GET and WSS handshake attempts. HTTP 401 or 403 demonstrates transport, without proving credentials, voice entitlement or ownership. No audio is sent. The helper expects OpenAI and Gemini to return 101 before authentication. Providers may change that behavior. Check the gateway logs if a handshake fails. An allowed result means routing policy admitted the host. A negative connect time indicates that no TCP connection completed. The container healthcheck validates configuration, not provider reachability.

Run the read-only isolation tests from the VONA directory with Docker Desktop and PowerShell.

```powershell
foreach ($service in 'postgres','redis','minio','ui') {
    Get-Content -Raw .\deploy\vona\check_isolation.py | docker run --rm -i --pull never --read-only --cap-drop ALL --network "container:dograh-local-$service-1" --entrypoint python localhost/vona-api:1.55.0-3a -B -
    if ($LASTEXITCODE) { throw "Isolation failed for $service" }
}
```

## Diagnosis and rollback

A local DNS exception produces a DNS message. An upstream gateway resolver failure appears as result=dns_failure and the client sees an interrupted TLS connection. The relay deliberately does not forge provider errors. Check for denied, forbidden_address, a failed TCP connect or certificate issues. Authentication and permission problems, API rate limits, malformed responses, unsupported voice capabilities and empty ownership results have separate Twilio inventory messages. A personal SIM cannot be registered as an owned incoming Twilio number simply by entering it here. Adding an owned number can change provider webhook settings. Use read-only tests until inbound routing is approved.

```powershell
Set-Location D:\Project\VONA
.\deploy\vona\Connectivity.ps1 rollback
..\Dograh-Local\Dograh.ps1 health
```

Rollback stops the gateway, restores the verified Phase 2 image configuration and recreates only the API using its previous local tag. The stopped gateway and its extra networks may remain unused. The operator helper supports either profile. A backup of the old helper is Dograh.phase2.ps1 in Dograh-Local. Avoid pruning, volume removal or restoring the much older upstream images. Allow up to ten minutes for API cold startup. On the N5095 this took about five minutes. A transient unhealthy state may appear before readiness. The switch waits for a genuine healthy result. Re-enable with Connectivity.ps1 enable.

## Next gates

3B requires a separately authorized, signed inbound webhook and authenticated media ingress. Never publish the dashboard. 3C validates Thai audio, code-switching and interruptions with consent. 3D requires allowlisted destinations, authorization and spending limits. 3E checks carrier forwarding and ownership. 3F should measure handset end-of-speech to meaningful audio and reconcile carrier plus provider charges. No PSTN latency or unit cost can be inferred from these probes.
