# Account mandate synchronization

Canonical source: `rtynbirf/rtynbirf → AGENTS.md`, marked block
`ACCOUNT-ORGANISM-MANDATE:BEGIN/END`.

`AGENTS.md` is **not** distributed by GitHub default community health files.
Use the synchronizer to create reviewable PRs across active owned repositories.
It replaces only the marked block and preserves repository-specific instructions.

## Dry run (default)

```bash
export GITHUB_TOKEN=...
python3 tools/account_mandate_sync.py --source-ref main --json-out mandate-sync-plan.json
```

For the initial rollout before the source PR is merged, pass the source branch explicitly:

```bash
python3 tools/account_mandate_sync.py --source-ref feat/account-organism-mandate-2026-12-05
```

## Create PRs

```bash
python3 tools/account_mandate_sync.py --source-ref main --apply --json-out mandate-sync-results.json
```

The token must have repository read access and Contents + Pull requests write access
for each target. Permission failures are reported per repository; they do not stop
the remaining sweep. Archived repositories are skipped. The source repository and
`.github` platform repository are skipped. No PR is auto-merged.

## Safety contract

- Dry-run is the default.
- Only the marked mandate block is inserted/replaced.
- Local instructions outside the block are byte-preserved.
- Each target gets its own branch and PR.
- No branch protection, secrets, repository settings, or default branches are changed.
- Re-run after merge to converge drift; identical blocks are no-ops.
