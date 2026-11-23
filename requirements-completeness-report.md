# Skill Issue Requirements Completeness Audit

Date: 2026-10-27
Scope: local generated artifacts, pipeline code, exported documentation, and connected Supabase schema metadata.

## Summary

| Requirement | Implementation location | Verification | Actual result | Status | Remediation |
|---|---|---|---|---|---|
| Learner, Course, Skill, SkillPrerequisite, ContentItem, ContentSkill, Attempt, AssessmentResult, LearningPath, Recommendation entities | Supabase migration history; `scripts/data_pipeline/generator.py`; `data/generated/full-export/` | `python -m scripts.data_pipeline.validator baseline --mode full`; manifest/file audit | All required entities exist in the database model and export. Full counts include 10,000 learners, 60 courses, 500 skills, 120 prerequisites, 2,000 content items, 2,000 mappings, 500,000 attempts, 470,589 results, 2,000 paths, 50,000 recommendations. | PASS | None for listed entities. |
| Ordered learning-path items | `public.learning_path_items` migration; generator `path_items`; `learning_path_items.csv/json` | Full generation/export plus manifest count audit | Added and exported 10,000 ordered items (five per path). The database schema has `(path_id, content_id)` primary key and unique `(path_id, position)`. | PASS | Full Supabase import remains unperformed. |
| Relationships, primary keys, foreign keys, lifecycle fields | Supabase migrations `skill_issue_learning_domain`, `recommendation_decision_records`, `tighten_learning_rls` | Migration review; local validator FK/chronology checks | Core foreign keys and lifecycle/status fields are present. Exported records preserve relationship IDs. | PASS | `schema.sql` remains a reference note rather than a full DDL dump; see below. |
| Executable anomaly scenario: PREREQUISITE_VIOLATION | `scripts/data_pipeline/anomaly_detectors.py`, `anomaly_fixtures.py` | `python -m unittest scripts.data_pipeline.test_anomaly_detectors` | Clean baseline and mutated ineligible recommendation execute the detector; affected recommendation ID is returned. | PASS | None. |
| Executable anomaly scenario: INVALID_ATTEMPT_CHRONOLOGY | `scripts/data_pipeline/anomaly_detectors.py`, `anomaly_fixtures.py` | `python -m unittest scripts.data_pipeline.test_anomaly_detectors` | Mutated completion-before-start record is detected while the valid baseline attempt remains clean. | PASS | None. |
| Executable anomaly scenario: UNKNOWN_SKILL_MAPPING | `scripts/data_pipeline/anomaly_detectors.py`, `anomaly_fixtures.py` | `python -m unittest scripts.data_pipeline.test_anomaly_detectors` | Isolated unknown skill mapping is detected and the unrelated valid mapping is not reported. | PASS | None. |
| Executable anomaly scenario: FUTURE_DATA_LEAKAGE | `scripts/data_pipeline/anomaly_detectors.py`, recommendation engine cutoff tests | `python -m unittest scripts.data_pipeline.test_anomaly_detectors && pnpm test` | Detector inspects evidence timestamps and used evidence IDs; future evidence is rejected from earlier decisions. | PASS | None. |
| Executable anomaly scenario: LEARNING_PATH_NO_PROGRESS_LOOP | `scripts/data_pipeline/anomaly_detectors.py`, `anomaly_fixtures.py` | `python -m unittest scripts.data_pipeline.test_anomaly_detectors` | Detector applies a three-visit repeated-objective limit and catches the mutated loop without flagging meaningful review progress. | PASS | None. |
| Ground truth isolation | `generator.py`; `ground_truth.csv/json`; export manifest | Integrity audit and manifest | Ground truth is separate from recommendation inputs and explicitly marked `ground_truth_separate: true`. The two records are aggregate generator labels (`score_spike`, `cold_start`), not the five anomaly fixture definitions. | PASS (isolation) / FAIL (scenario coverage) | Keep ground truth separate; add a distinct fixture manifest for the five anomaly cases. |
| Export file integrity | `export_bundle.py`; `export-manifest.json` | CSV row count, nonzero size, SHA-256 checksum audit | 35 listed files, no duplicate file entries, all files exist and are non-empty, all CSV row counts match manifest counts, and checksums match actual CSV bytes. | PASS | Document checksum algorithm in README. |
| Reproducibility | `generator.py`; reproducibility CLI | `python -m scripts.data_pipeline reproducibility --mode starter --seed 20261022` | `reproducible: true`; fixed seed/config produced matching logical data and hashes. | PASS | Full-volume reproducibility was previously verified; rerun only if artifacts change again. |
| Temporal evaluation | `scripts/data_pipeline/evaluation.py` | `python -m scripts.data_pipeline evaluate --mode starter --k 5` | Report states training evidence is before decision cutoff and outcomes are after cutoff. Metrics include numerators/denominators. | PASS with limitation | The report is synthetic and does not prove real-world efficacy; cold-start coverage is undefined with denominator 0. |
| Full Supabase import | `scripts/data_pipeline/importer.py`, `scripts/data_pipeline/IMPORT.md` | `python -m scripts.data_pipeline.importer preflight --mode starter/full` | Safe preflight and resumable batch importer added. It requires `--confirm`, excludes ground truth, checkpoints per table, and reports inserted/updated/skipped/failed counts. | NOT VERIFIED | Run the starter import in an isolated test target, verify allowed/denied RLS reads, then separately authorize the full production command. |
| UI/API acceptance | Data Laboratory, Evaluation Center, Export Center; API routes | `pnpm exec tsc --noEmit`, `pnpm test`, `pnpm build`, API smoke checks | Existing tests pass, TypeScript passes, and production build passes. | PASS | None. |

## Actual full export snapshot

- Seed: `20261022`
- Mode: `full`
- Deterministic: `true`
- Learning-path items: `10,000` (five per path)
- Ground-truth records: `2`; these are not the five anomaly fixture definitions.
- Ground truth is not included in recommendation generation inputs.

## Import preflight audit

- Added `dry-run` rehearsal mode. Local/mock dry-run completed with `writes_performed: false`; it verifies target guard, local artifact integrity, dependency order, UUID-resolution strategy, batch sizing, checkpoint recovery, retry safety, and ground-truth exclusion.
- Added mocked tests proving dry-run has no write path, refuses a missing `SUPABASE_IMPORT_TARGET=test` guard, excludes ground truth, uses read-only requests only, and reports checkpoint/retry behavior. `python -m unittest scripts.data_pipeline.test_importer scripts.data_pipeline.test_anomaly_detectors` passed 9/9. No remote writes were executed.
- Approved test-environment dry-run remains manual because the Python shell lacks injected project variables. The app-client preflight is not evidence that Python importer credentials or write permissions work.

- Read-only application preflight: `curl -sS http://localhost:3000/api/import/preflight` returned `status: passed`, `dataApi: 8/8`, and verified all required table projections: learners, courses, skills, content_items, attempts, assessment_results, learning_paths, recommendations. No writes were performed.
- Export compatibility is checked locally against the generated manifest before any write.
- Import order is parent-first: learners/courses/skills/content, mappings and attempts, assessments/paths, then decision and recommendation dependents.
- Generated public IDs are text, while Supabase primary keys are UUIDs; the importer resolves returned UUIDs between batches and never substitutes public IDs into UUID foreign keys.
- Recommendations are normalized to the existing Supabase `recommendations` contract; generator-only ranking/reason fields remain in decision artifacts rather than being sent to columns that do not exist.
- The connected Supabase integration exposes the expected project variable names, but the v0 Python shell does not receive them; the importer produced the explicit `missing_environment_configuration` diagnosis. No workaround was invented and no secret was copied into the repository. A new read-only Next.js endpoint, `/api/import/preflight`, uses the configured application Supabase client to check required projections without service-role access or writes. The integration schema tool separately returned an execution error. A read-only REST preflight classifies authentication, permission, missing-table/Data-API, network/service, missing-environment, and query failures separately; this remains unverified rather than being treated as an empty schema. No claim is made that live connectivity, capacity, indexes, or RLS access tests passed.
- Final verification: Python importer/anomaly tests 6/6, Vitest 4/4, TypeScript, production build, and `git diff --check` passed.
- No starter or full remote import was executed. Local artifact compatibility passed for both modes and confirmed 14 import stages, expected counts, checksum integrity, ID-resolution assumptions, and ground-truth exclusion. Remote schema compatibility is `failed` in this runtime because required server-side credentials were absent; therefore the importer fails closed.

## Important limitations

1. The database schema is available in Supabase migrations and was inspected through the connected integration, but `data/generated/full-export/schema.sql` is only a reference comment. It is not sufficient as a standalone database reconstruction script.
2. The anomaly framework now executes isolated clean baselines and deliberate mutations through reusable detectors. Fixtures remain in-memory and do not mutate the generated dataset or Supabase.
3. Local artifact integrity and deterministic generation do not demonstrate that the full dataset has been loaded into Supabase. No full Supabase import was performed.

## Verification commands run

## Executable detector implementation and results

- Reusable detectors: `scripts/data_pipeline/anomaly_detectors.py` (`DETECTOR_VERSION = 2.0.0`).
- Isolated clean and mutated fixtures: `scripts/data_pipeline/anomaly_fixtures.py`.
- Acceptance tests: `scripts/data_pipeline/test_anomaly_detectors.py`.
- API/UI integration: `/api/validation/anomalies` and `components/anomaly-workbench.tsx`.
- `python -m unittest scripts.data_pipeline.test_anomaly_detectors`: 3 tests passed.
- `python -m scripts.data_pipeline.validator anomalies`: 10/10 detector executions passed: five clean baselines and five deliberate mutations, with issue types, affected IDs, diagnostics, timestamps, and detector version.
- Browser verification: Anomaly Workbench showed `mutation-and-detect`, `PASSED 10`, `FAILED 0`, and individual RERUN controls.
- No generated full dataset files or checksums were modified during this stage; no Supabase import was performed.

```text
python -m scripts.data_pipeline.importer preflight --mode starter
python -m scripts.data_pipeline.importer preflight --mode full
SUPABASE_IMPORT_TARGET=test python -m scripts.data_pipeline.importer dry-run --mode starter --batch-size 500 --no-remote
python -m unittest scripts.data_pipeline.test_importer scripts.data_pipeline.test_anomaly_detectors
python -m scripts.data_pipeline.importer preflight --mode starter
python -m scripts.data_pipeline generate --mode full --seed 20261022
python -m scripts.data_pipeline export-bundle --mode full
python -m scripts.data_pipeline.validator baseline --mode full
python -m scripts.data_pipeline evaluate --mode starter --k 5
python -m scripts.data_pipeline reproducibility --mode starter --seed 20261022
pnpm exec tsc --noEmit
pnpm test
pnpm build
```
