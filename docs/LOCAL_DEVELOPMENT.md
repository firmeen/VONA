# Windows local development

The existing installation is a linked worktree. Keep D:\Project\Dograh (Compose root and private environment), D:\Project\Dograh-Local (operator files) and D:\Project\VONA (custom source) together. Use Docker Desktop in Linux container mode, PowerShell, Git and a recent Compose with !override support. This profile assumes the existing initialized local installation. It is not a clean-machine bootstrap.

```powershell
Set-Location D:\Project\VONA
..\Dograh-Local\Dograh.ps1 health
..\Dograh-Local\Dograh.ps1 start
..\Dograh-Local\Dograh.ps1 resources
..\Dograh-Local\Dograh.ps1 logs -Service egress -Tail 30
```

Use [the local dashboard](http://localhost:3010/overview) and [agents](http://localhost:3010/workflow). API health is http://localhost:8000/api/v1/health. Only the loopback proxy publishes 3010, 8000 and 9000. Database, Redis and object data use the existing persistent Docker volumes. Use the local sign-in or registration form. The canvas can be explored offline. Hosted services and some managed features require separate authorization and connectivity.

## Build and deploy

```powershell
Set-Location D:\Project\VONA
.\deploy\vona\Build.ps1 api
.\deploy\vona\Connectivity.ps1 enable
.\deploy\vona\Build.ps1 ui
Set-Location ..\Dograh
docker compose up -d --no-deps --no-build --pull never --wait ui
```

Build only the component being changed. Production-mode local images use the existing pinned community release, without a live bind of application source. The web build can take considerable time on the Celeron. Check the [connectivity runbook](CONNECTIVITY.md) before changing the provider list.

## Stop and recovery

```powershell
Set-Location D:\Project\Dograh-Local
.\Dograh.ps1 stop
.\Dograh.ps1 start
.\Dograh.ps1 restart
```

Use one operation at a time. Stop preserves volumes. Keep the private environment, database backup, MinIO data and related encryption material together in protected storage outside Git before upgrading. Follow the original machine's LOCAL_SETUP instructions for backup. Never reset volumes or use down -v to troubleshoot. Do not print full Compose configuration or paste unredacted logs into tickets.
