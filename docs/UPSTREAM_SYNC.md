# Keeping VONA current

The private origin is [firmeen/VONA](https://github.com/firmeen/VONA). Upstream is [dograh-hq/dograh](https://github.com/dograh-hq/dograh). The feature worktree starts at dograh-v1.55.0 (444a783d19361ee66b2d7d64b25bb40fb1c03c89), matching the running schema. Origin main was 50 commits ahead of that release at inspection. The original README is available with `git show 444a783:README.md`.

1. Check `git status`, `git worktree list`, `git remote -v` and `git submodule status`. Keep the primary checkout and its Git directory in place.
2. Fetch origin and upstream. Review `git log --oneline HEAD..origin/main` and `git diff --stat HEAD...upstream/main`. Work on a new integration branch, never directly in the running checkout.
3. For a small upstream fix cherry-pick the reviewed commit with -x. For a release upgrade merge the reviewed tag in isolation. Resolve changes to licences, submodule pins, schema, managed services, configuration and brand surfaces explicitly.
4. Test new migrations against a restored copy of the database and object storage. Match API base, UI lockfile, image pins and version. Run tests, build, verify the interface and prove recovery before changing the live profile.
5. Review secrets and licensing before any publication. Publication requires the owner's approval. Never force-push to reconcile a branch.

## Local VONA branches

Keep one VONA source checkout at `D:\Project\VONA`. The existing Dograh Compose root and Dograh-Local operator directory remain in place. Use Git branches for source history. The first two checkpoints were separated from the combined working changes after testing. The runtime measurements apply to the combined Phase 3B.2 installation.

| Branch | Scope |
| --- | --- |
| `feature/vona-rebranding` | Phase 2 identity, UI and local build |
| `feature/vona-phase-3a` | Phase 2 plus controlled outbound connectivity |
| `feature/vona-phase-3b2` | Phase 3A plus the Asterisk lab |
| `feature/vona-phase-3b3` | Inbound-only Thai Voice Lab |

Use `git log --oneline --decorate -3` to see the checkpoints. Compare with `git diff --stat feature/vona-phase-3a..feature/vona-phase-3b2`. Create subsequent phase branches from the latest verified checkpoint once the worktree is clean. See [Voice Lab rollback](AI_INTEGRATION.md) before switching out of 3B.3.

The running lab bind-mounts files from this checkout. Inspect earlier versions with `git show` or `git diff` while it runs. Before switching to an older branch, drain calls and follow the [deployment rollback guide](TELEPHONY_SECURITY.md). Switching branches alone cannot roll back images, the active operator manifest, credentials, databases or volumes. Keep those outside Git. The non-secret `deploy/vona/Dograh.ps1.template` tracks the matching operator script for each checkpoint. Review it against the installed script before any manual restoration.
