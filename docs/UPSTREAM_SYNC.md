# Keeping VONA current

The private origin is [firmeen/VONA](https://github.com/firmeen/VONA). Upstream is [dograh-hq/dograh](https://github.com/dograh-hq/dograh). The feature worktree starts at dograh-v1.55.0 (444a783d19361ee66b2d7d64b25bb40fb1c03c89), matching the running schema. Origin main was 50 commits ahead of that release at inspection. The original README is available with `git show 444a783:README.md`.

1. Check `git status`, `git worktree list`, `git remote -v` and `git submodule status`. Keep the primary checkout and its Git directory in place.
2. Fetch origin and upstream. Review `git log --oneline HEAD..origin/main` and `git diff --stat HEAD...upstream/main`. Work on a new integration branch, never directly in the running checkout.
3. For a small upstream fix cherry-pick the reviewed commit with -x. For a release upgrade merge the reviewed tag in isolation. Resolve changes to licences, submodule pins, schema, managed services, configuration and brand surfaces explicitly.
4. Test new migrations against a restored copy of the database and object storage. Match API base, UI lockfile, image pins and version. Run tests, build, verify the interface and prove recovery before changing the live profile.
5. Review secrets and licensing before any publication. Publication requires the owner's approval. Never force-push to reconcile a branch.
