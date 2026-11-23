# Safe Supabase import

## Preflight

Run without writing data:

```bash
python -m scripts.data_pipeline.importer preflight --mode starter
python -m scripts.data_pipeline.importer preflight --mode full
```

The preflight verifies manifest checksums, row counts, required export columns, import ordering, ground-truth exclusion, and generated-to-database UUID resolution assumptions. It also performs a minimal read-only Supabase Data API query and checks required table projections. It reports local, remote, and RLS statuses separately and fails closed when remote schema compatibility is failed or unverified. It does not expose credentials or write rows.

The current connected Supabase integration exposes the expected environment variable names, but its schema metadata request returned an integration execution error. This is recorded as `remote_status: unverified`; it is not treated as an empty schema or as successful connectivity.

## Dry-run rehearsal (no writes)

Local/mock-only rehearsal, intentionally skips the remote connection:

```bash
SUPABASE_IMPORT_TARGET=test python -m scripts.data_pipeline.importer dry-run --mode starter --batch-size 500 --no-remote
```

This performs no inserts, updates, deletes, schema changes, or checkpoints. It verifies the test-target guard, local manifest/checksum/row integrity, dependency order, UUID resolution strategy, batch limits, checkpoint recovery and retry-safe assumptions, and ground-truth exclusion. `writes_performed` is always false. `--no-remote` clearly labels schema compatibility as not run.

Approved test-environment read-only rehearsal, still no writes:

```bash
SUPABASE_IMPORT_TARGET=test python -m scripts.data_pipeline.importer dry-run --mode starter --batch-size 500
```

The second command requires platform-injected server variables and performs only health/projection GET requests. It does not prove the later POST importer can write. RLS remains explicitly unverified until two distinct authenticated users demonstrate allowed own-row reads and denied cross-user reads.

## Starter import

The importer is server-side only and reads `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (or `SUPABASE_SECRET_KEY`), and the explicit target guard `SUPABASE_IMPORT_TARGET=test` from the environment. The v0 Python shell does not receive project environment variables; do not copy secrets into files, shell history, logs, or chat. Use the read-only Next.js endpoint `/api/import/preflight` for project-scoped Data API verification, or run the importer only in an approved server/CI environment where these variables are injected by the platform. The application client separately uses `NEXT_PUBLIC_SUPABASE_URL` plus `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (or `NEXT_PUBLIC_SUPABASE_ANON_KEY`). Never use either secret in browser code or logs.

```bash
SUPABASE_IMPORT_TARGET=test python -m scripts.data_pipeline.importer import --mode starter --target test --batch-size 500 --confirm
```

`--confirm` is mandatory. The importer uses dependency order, one PostgREST request per batch, checkpoints in `data/generated/.import-checkpoints/`, immutable public IDs, and retry-safe upserts. Ground-truth fixtures are never imported. A failed table returns `status: failed` and never claims overall success.

## Full import

Do not run the full remote import until the starter preflight/import, isolated access checks, capacity review, and operator approval are complete. The explicit command is:

```bash
python -m scripts.data_pipeline.importer import --mode full --target production --batch-size 500 --confirm
```

This repository has not executed that command. Local full generation/export success is not remote import success.

## Security and RLS

The existing Supabase RLS migration links learners to `auth.users` through `learners.auth_user_id` and scopes learner-owned records through that ownership relation. Verify both an allowed learner read and a denied cross-learner read using authenticated test users before any production import. The service-role importer bypasses RLS by design and must remain a private operational command.
