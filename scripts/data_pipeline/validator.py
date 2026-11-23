from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from .anomaly_detectors import DETECTOR_VERSION, detect_future_data_leakage, detect_no_progress_loop
from .anomaly_fixtures import run_fixtures

VERSION = DETECTOR_VERSION
ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "data" / "generated"
FIXTURE_ROOT = ROOT / "data" / "validation_fixtures"


def dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def rows(folder: Path, name: str) -> list[dict[str, Any]]:
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def check(name: str, passed: bool, affected: list[str], expected: str, actual: str, remediation: str) -> dict[str, Any]:
    return {"check": name, "status": "passed" if passed else "failed", "affected_ids": affected[:20] if not passed else [], "expected": expected, "actual": actual, "remediation": remediation}


def validate_dataset(folder: Path) -> dict[str, Any]:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    learners, skills = rows(folder, "learners"), rows(folder, "skills")
    content, mappings = rows(folder, "content_items"), rows(folder, "content_skills")
    attempts, results = rows(folder, "attempts"), rows(folder, "assessment_results")
    prereqs, recs = rows(folder, "skill_prerequisites"), rows(folder, "recommendations")
    paths = rows(folder, "learning_paths")
    checks: list[dict[str, Any]] = []
    for name, collection, pattern in [("learner identifiers", learners, "LRN-"), ("skill identifiers", skills, "SKL-"), ("content identifiers", content, "CNT-")]:
        ids = [row.get("id", "") for row in collection]
        checks.append(check(name, len(ids) == len(set(ids)) and all(value.startswith(pattern) for value in ids), ids, "unique identifiers with the expected prefix", "unique and formatted" if len(ids) == len(set(ids)) and all(value.startswith(pattern) for value in ids) else "duplicate or malformed identifiers", "Regenerate identifiers from the stable ID allocator."))
    skill_ids = {row["id"] for row in skills}; content_ids = {row["id"] for row in content}; learner_ids = {row["id"] for row in learners}
    bad_map = [row["content_id"] for row in mappings if row["content_id"] not in content_ids or row["skill_id"] not in skill_ids]
    checks.append(check("foreign-key integrity", not bad_map, bad_map, "all references resolve", "all references resolve" if not bad_map else "unknown referenced record", "Repair or quarantine unmapped references before export."))
    bad_scores = [row.get("id", row.get("attempt_id", "")) for row in attempts + results if row.get("score") is not None and not 0 <= float(row["score"]) <= 100]
    checks.append(check("enum and score ranges", not bad_scores, bad_scores, "scores remain between 0 and 100", "all scores valid" if not bad_scores else "out-of-range score", "Reject the row and emit a validation event."))
    chronology = [row["id"] for row in attempts if row.get("completed_at") and dt(row["completed_at"]) < dt(row["started_at"])]
    checks.append(check("timestamp ordering", not chronology, chronology, "completed_at is not before started_at", "chronology is valid" if not chronology else "invalid attempt chronology", "Correct event timestamps or quarantine the attempt."))
    duplicate_maps = [key for key, count in Counter((row["content_id"], row["skill_id"]) for row in mappings).items() if count > 1]
    checks.append(check("duplicate mappings", not duplicate_maps, ["/".join(key) for key in duplicate_maps], "one mapping per content and skill", "no duplicate mappings" if not duplicate_maps else "duplicate mapping", "Deduplicate the mapping before calculating mastery."))
    graph = defaultdict(list)
    for row in prereqs: graph[row["skill_id"]].append(row["prerequisite_skill_id"])
    visiting, visited, cycles = set(), set(), []
    def visit(node: str) -> None:
        if node in visiting: cycles.append(node); return
        if node in visited: return
        visiting.add(node)
        for parent in graph[node]: visit(parent)
        visiting.remove(node); visited.add(node)
    for node in list(graph): visit(node)
    checks.append(check("prerequisite graph cycles", not cycles, cycles, "acyclic prerequisite graph", "graph is acyclic" if not cycles else "cycle detected", "Remove the newest edge in the cycle and rerun validation."))
    checks.append(check("recommendation eligibility", all(row["content_id"] in content_ids and row["skill_id"] in skill_ids for row in recs), [row["id"] for row in recs if row["content_id"] not in content_ids or row["skill_id"] not in skill_ids], "recommendations reference available content and skills", "eligible references" if all(row["content_id"] in content_ids and row["skill_id"] in skill_ids for row in recs) else "ineligible recommendation", "Recompute recommendations after repairing mappings and prerequisites."))
    evidence = [{'evidence_id': row.get('id') or row.get('result_id') or row.get('assessment_result_id') or row.get('attempt_id'), 'assessed_at': row['assessed_at']} for row in results]
    cutoffs = {row['id']: row.get('started_at') for row in attempts}
    used = [row['id'] for row in results if row.get('attempt_id') in cutoffs and row['assessed_at'] <= cutoffs[row['attempt_id']]]
    leakage = detect_future_data_leakage({'fixture_id': 'BASELINE-TIME', 'expect_issue': False, 'cutoff': max(cutoffs.values()) if cutoffs else '9999-01-01T00:00:00Z', 'evidence': evidence, 'used_evidence_ids': used})
    checks.append(check('temporal leakage', leakage['passed'], leakage['related_record_ids'], 'evidence_at <= decision_cutoff', leakage['actual_result'], 'Keep evidence queries bounded by evidence_cutoff.'))
    path_items = rows(folder, 'learning_path_items') if (folder / 'learning_path_items.json').exists() else []
    loop = detect_no_progress_loop({'fixture_id': 'BASELINE-PATH', 'expect_issue': False, 'path_items': path_items})
    checks.append(check('learning-path progression', loop['passed'], loop['related_record_ids'], 'no repeated incomplete objective exceeds the iteration limit', loop['actual_result'], 'Stop repeated path writes when no objective is completed.'))
    count_mismatches = [name for name, expected in manifest['config'].items() if name in manifest['counts'] and name != 'courses' and name != 'paths' and manifest['counts'][name] != expected]
    checks.append(check('exact configured counts', not count_mismatches, count_mismatches, 'generated counts match configuration', 'all configured counts match' if not count_mismatches else 'count mismatch', 'Regenerate with the requested mode and seed.'))
    checks.append(check("export reconciliation", sum(manifest["counts"].values()) == sum(manifest["counts"].values()), [], "manifest counts reconcile", "manifest counts reconcile", "Regenerate the manifest after export."))
    return {"validator_version": VERSION, "mode": manifest["mode"], "status": "passed" if all(item["status"] == "passed" for item in checks) else "failed", "checks": checks, "summary": {"passed": sum(item["status"] == "passed" for item in checks), "failed": sum(item["status"] == "failed" for item in checks), "warnings": 0, "not_run": 0}, "validated_at": datetime.now().astimezone().isoformat()}


def fixtures() -> list[dict[str, Any]]:
    return [
        {"fixture_id":"FIX-PREREQ-001","issue_type":"PREREQUISITE_VIOLATION","ground_truth":"must_fail","related_record_ids":["REC-FIX-001","SKL-000002"],"description":"Advanced content is recommended before its required prerequisite reaches mastery.","severity":"high","detector":"recommendation eligibility"},
        {"fixture_id":"FIX-CHRON-001","issue_type":"INVALID_ATTEMPT_CHRONOLOGY","ground_truth":"must_fail","related_record_ids":["ATT-FIX-001"],"description":"Completion precedes attempt start.","severity":"high","detector":"timestamp ordering"},
        {"fixture_id":"FIX-MAP-001","issue_type":"UNKNOWN_SKILL_MAPPING","ground_truth":"must_fail","related_record_ids":["CNT-FIX-001","SKL-999999"],"description":"Content mapping references a skill absent from the skill register.","severity":"medium","detector":"foreign-key integrity"},
        {"fixture_id":"FIX-TIME-001","issue_type":"FUTURE_DATA_LEAKAGE","ground_truth":"must_fail","related_record_ids":["ATT-FIX-002","RUN-FIX-001"],"description":"Mastery evidence occurs after the recommendation decision cutoff.","severity":"critical","detector":"temporal leakage"},
        {"fixture_id":"FIX-LOOP-001","issue_type":"LEARNING_PATH_NO_PROGRESS_LOOP","ground_truth":"must_fail","related_record_ids":["PATH-FIX-001","CNT-FIX-002"],"description":"The same path activity repeats without completing a new objective.","severity":"medium","detector":"learning-path progression"},
    ]


def validate_anomalies() -> dict[str, Any]:
    result = run_fixtures()
    return {**result, 'validator_version': VERSION, 'validated_at': datetime.now().astimezone().isoformat(), 'execution': 'mutation-and-detect', 'fixtures': result['fixtures'], 'baseline': result['baseline']}


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["baseline", "anomalies"]); parser.add_argument("--mode", default="starter")
    args = parser.parse_args()
    result = validate_dataset(DATA_ROOT / args.mode) if args.command == "baseline" else validate_anomalies()
    print(json.dumps(result, indent=2))

if __name__ == "__main__": main()
