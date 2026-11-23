from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import shutil
import sys
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

SEED = 20261022
VERSION = "1.0.0"
FORMULA_VERSION = "mastery-ewma-v1"
RULE_VERSION = "recommendation-rules-v1"
ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "data" / "generated"

@dataclass(frozen=True)
class Config:
    learners: int
    skills: int
    content: int
    attempts: int
    courses: int
    paths: int

CONFIGS = {"starter": Config(24, 12, 30, 180, 3, 12), "full": Config(10_000, 500, 2_000, 500_000, 60, 2_000)}
FORMATS = ("article", "video", "interactive", "quiz", "lab")

def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

def stable_id(prefix: str, number: int, width: int = 6) -> str:
    return f"{prefix}-{number:0{width}d}"

def write_rows(path: Path, rows: Iterable[dict[str, Any]], fields: list[str]) -> int:
    count = 0
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: json.dumps(row[field], separators=(",", ":")) if isinstance(row.get(field), (dict, list)) else row.get(field) for field in fields})
            count += 1
    return count

def checksum_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def mastery(evidence: list[dict[str, Any]], skill_id: str, cutoff: datetime) -> float | None:
    eligible = [row for row in evidence if row["skill_id"] == skill_id and row["score"] is not None and datetime.fromisoformat(row["assessed_at"].replace("Z", "+00:00")) <= cutoff]
    if not eligible:
        return None
    weights = [math.exp(-0.035 * max(0, (cutoff - datetime.fromisoformat(row["assessed_at"].replace("Z", "+00:00"))).total_seconds() / 86400)) for row in eligible]
    return round(sum((row["score"] / 100) * weight for row, weight in zip(eligible, weights)) / sum(weights), 4)

def preflight(mode: str, seed: int = SEED) -> dict[str, Any]:
    if mode not in CONFIGS:
        raise ValueError(f'unsupported mode: {mode}')
    config = CONFIGS[mode]
    required = ['learners', 'skills', 'content', 'attempts']
    missing = [name for name in required if getattr(config, name) <= 0]
    estimated_rows = sum((config.learners, config.skills, config.content, config.attempts, config.courses, config.paths))
    estimated_bytes = config.attempts * 420 + config.content * 520 + config.learners * 260
    return {'mode': mode, 'seed': seed, 'config': asdict(config), 'valid': not missing, 'errors': [f'non-positive config: {name}' for name in missing], 'estimated_rows': estimated_rows, 'estimated_output_bytes': estimated_bytes, 'estimated_output_mb': round(estimated_bytes / 1024 / 1024, 2), 'required_environment': ['PYTHON>=3.11'], 'capacity_assumptions': {'disk_mb_required': round(estimated_bytes * 2 / 1024 / 1024, 2), 'memory_strategy': 'deterministic row construction with CSV streaming; full JSON artifacts are optional exports'}, 'warnings': ['Supabase writes must use batched inserts outside this local generator.'] if mode == 'full' else []}

def generate(mode: str, seed: int = SEED, output_root: Path = DATA_ROOT) -> dict[str, Any]:
    preflight_result = preflight(mode, seed)
    if not preflight_result['valid']:
        raise ValueError('; '.join(preflight_result['errors']))
    config = CONFIGS[mode]
    rng = random.Random(seed)
    out = output_root / mode
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    learners = [{"id": stable_id("LRN", i), "learner_id": stable_id("LRN", i), "display_name": f"Learner {i:06d}", "email": f"learner{i:06d}@skill-issue.test", "role": "learner", "status": "active"} for i in range(1, config.learners + 1)]
    courses = [{"id": stable_id("CRS", i), "course_id": stable_id("CRS", i), "title": f"Course {i:06d}", "description": "Synthetic course", "status": "active" if i % 5 else "draft"} for i in range(1, config.courses + 1)]
    skills = [{"id": stable_id("SKL", i), "skill_id": stable_id("SKL", i), "name": f"Skill {i:06d}", "description": "Synthetic competency", "status": "active"} for i in range(1, config.skills + 1)]
    prerequisites = []
    for i in range(2, config.skills + 1):
        if rng.random() < 0.22:
            parent = rng.randint(1, i - 1)
            prerequisites.append({"skill_id": stable_id("SKL", i), "prerequisite_skill_id": stable_id("SKL", parent), "minimum_mastery": 70})
    content = []
    content_skills = []
    for i in range(1, config.content + 1):
        skill_num = ((i - 1) % config.skills) + 1
        content.append({"id": stable_id("CNT", i), "content_id": stable_id("CNT", i), "title": f"{FORMATS[i % len(FORMATS)].title()} module {i:06d}", "content_type": FORMATS[i % len(FORMATS)], "uri": f"/content/{i:06d}", "status": "active", "difficulty": round(0.2 + ((i * 37) % 70) / 100, 2)})
        content_skills.append({"content_id": stable_id("CNT", i), "skill_id": stable_id("SKL", skill_num), "weight": 1})
    attempts = []
    results = []
    evidence_by_learner: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for i in range(1, config.attempts + 1):
        learner_num = ((i * 17) % config.learners) + 1
        content_num = ((i * 29) % config.content) + 1
        skill_num = ((content_num - 1) % config.skills) + 1
        day = (i * 7) % 365
        occurred = start + timedelta(days=day, hours=(i * 11) % 24)
        incomplete = i % 17 == 0
        score = None if incomplete else max(0, min(100, round(42 + ((learner_num * 13 + skill_num * 7 + i) % 56) + rng.uniform(-8, 8), 2)))
        attempt = {"id": stable_id("ATT", i), "attempt_id": f"ATT-{learner_num:06d}-{i:06d}", "learner_id": stable_id("LRN", learner_num), "content_id": stable_id("CNT", content_num), "course_id": stable_id("CRS", ((content_num - 1) % config.courses) + 1), "started_at": iso(occurred), "completed_at": None if incomplete else iso(occurred + timedelta(minutes=12 + i % 50)), "score": score}
        attempts.append(attempt)
        if score is not None:
            row = {"attempt_id": attempt["id"], "learner_id": attempt["learner_id"], "skill_id": stable_id("SKL", skill_num), "score": score, "assessed_at": attempt["completed_at"]}
            results.append(row)
            evidence_by_learner[attempt["learner_id"]].append(row)
    paths = [{"id": stable_id("PATH", i, 6), "path_id": f"PATH-2026-{i:06d}", "learner_id": stable_id("LRN", ((i - 1) % config.learners) + 1), "title": f"Adaptive path {i:06d}", "status": "active"} for i in range(1, config.paths + 1)]
    path_items = [{"path_id": path["id"], "content_id": stable_id("CNT", ((index - 1) % config.content) + 1), "objective_id": stable_id("SKL", ((index - 1) % config.skills) + 1), "position": index, "completed_at": None, "meaningful_progress": index == 1} for path in paths for index in range(1, 6)]
    recommendations = []
    exclusions = []
    decision_runs = []
    outcomes = []
    for learner_num in range(1, config.learners + 1):
        learner_id = stable_id("LRN", learner_num)
        cutoff = start + timedelta(days=300)
        evidence = evidence_by_learner.get(learner_id, [])
        run_id = f"RUN-{learner_num:06d}"
        decision_runs.append({"id": run_id, "learner_id": learner_id, "decision_at": iso(cutoff), "evidence_cutoff": iso(cutoff), "rule_version": RULE_VERSION, "formula_version": FORMULA_VERSION})
        scored = []
        for item in content[: min(40, len(content))]:
            skill_id = content_skills[int(item["content_id"].split("-")[1]) - 1]["skill_id"]
            current = mastery(evidence, skill_id, cutoff)
            if current is None and item["difficulty"] > 0.7:
                exclusions.append({"run_id": run_id, "content_id": item["id"], "reason_code": "PREREQUISITE_UNMET", "reason": "Cold-start learner needs introductory content first."})
                continue
            gap = 1 if current is None else 1 - current
            score = round(0.35 * gap + 0.2 * (1 - abs(item["difficulty"] - (current or 0.35))) + 0.2 + 0.15 + 0.05 + 0.05, 4)
            scored.append((score, item, skill_id, current))
        for position, (score, item, skill_id, current) in enumerate(sorted(scored, key=lambda x: (-x[0], x[1]["id"]))[:5], 1):
            rec_id = stable_id("REC", len(recommendations) + 1)
            recommendations.append({"id": rec_id, "recommendation_id": rec_id, "run_id": run_id, "learner_id": learner_id, "content_id": item["id"], "skill_id": skill_id, "ranking_position": position, "score": score, "reason_codes": ["COLD_START_FOUNDATION"] if current is None else ["SKILL_GAP"]})
            if learner_num % 3 == 0: outcomes.append({"recommendation_id": rec_id, "status": "completed" if learner_num % 2 else "dismissed", "observed_at": iso(cutoff + timedelta(days=14))})
    ground_truth = [{"fixture_id": "GT-001", "entity_type": "attempt", "entity_id": stable_id("ATT", max(1, config.attempts // 3)), "anomaly_type": "score_spike", "expected": True}, {"fixture_id": "GT-002", "entity_type": "learner", "entity_id": stable_id("LRN", 1), "anomaly_type": "cold_start", "expected": True}]
    entities = {"learners": learners, "courses": courses, "skills": skills, "skill_prerequisites": prerequisites, "content_items": content, "content_skills": content_skills, "attempts": attempts, "assessment_results": results, "learning_paths": paths, "learning_path_items": path_items, "recommendations": recommendations, "recommendation_decision_runs": decision_runs, "recommendation_candidate_exclusions": exclusions, "recommendation_outcomes": outcomes, "ground_truth": ground_truth}
    counts, checksums = {}, {}
    for name, rows in entities.items():
        fields = list(rows[0].keys()) if rows else ["id"]
        write_rows(out / f"{name}.csv", rows, fields)
        (out / f"{name}.json").write_text(json.dumps(rows, indent=2, sort_keys=True), encoding="utf-8")
        counts[name] = len(rows)
        checksums[name] = checksum_file(out / f"{name}.csv")
    manifest = {"generator_version": VERSION, "seed": seed, "mode": mode, "config": asdict(config), "counts": counts, "checksums": checksums, "formula_version": FORMULA_VERSION, "rule_version": RULE_VERSION, "deterministic": True}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest

def validate(output_root: Path = DATA_ROOT, mode: str = "starter") -> dict[str, Any]:
    folder = output_root / mode
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    errors = []
    for name, expected in manifest["counts"].items():
        path = folder / f"{name}.csv"
        if not path.exists() or checksum_file(path) != manifest["checksums"][name]: errors.append(f"checksum mismatch: {name}")
        with path.open(encoding="utf-8") as handle:
            if sum(1 for _ in csv.DictReader(handle)) != expected: errors.append(f"row count mismatch: {name}")
    return {"valid": not errors, "errors": errors, "mode": mode, "counts": manifest["counts"]}

def main() -> None:
    parser = argparse.ArgumentParser(description="Skill Issue deterministic learning data pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    parser_eval = sub.add_parser('evaluate'); parser_eval.add_argument('--mode', choices=CONFIGS, default='starter'); parser_eval.add_argument('--k', type=int, default=5)
    parser_export = sub.add_parser('export-bundle'); parser_export.add_argument('--mode', choices=CONFIGS, default='starter')
    generate_parser = sub.add_parser("generate"); generate_parser.add_argument("--mode", choices=CONFIGS, default="starter"); generate_parser.add_argument("--seed", type=int, default=SEED)
    validate_parser = sub.add_parser("validate"); validate_parser.add_argument("--mode", choices=CONFIGS, default="starter")
    export_parser = sub.add_parser("export"); export_parser.add_argument("--mode", choices=CONFIGS, default="starter")
    preflight_parser = sub.add_parser("preflight"); preflight_parser.add_argument("--mode", choices=CONFIGS, default="starter"); preflight_parser.add_argument("--seed", type=int, default=SEED)
    repro_parser = sub.add_parser("reproducibility"); repro_parser.add_argument("--mode", choices=CONFIGS, default="starter"); repro_parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.command == 'evaluate':
        from .evaluation import evaluate; print(json.dumps(evaluate(args.mode, args.k), indent=2)); return
    if args.command == 'export-bundle':
        from .export_bundle import export_bundle; print(json.dumps(export_bundle(args.mode), indent=2)); return
    if args.command == 'preflight': print(json.dumps(preflight(args.mode, args.seed), indent=2)); return
    if args.command == "generate": print(json.dumps(generate(args.mode, args.seed), indent=2))
    elif args.command == "validate": print(json.dumps(validate(mode=args.mode), indent=2))
    elif args.command == "export": print(json.dumps(generate(args.mode), indent=2))
    else:
        first = generate(args.mode, args.seed, DATA_ROOT / "_repro_a"); second = generate(args.mode, args.seed, DATA_ROOT / "_repro_b")
        print(json.dumps({"reproducible": first["checksums"] == second["checksums"], "checksums": first["checksums"]}, indent=2))

if __name__ == "__main__": main()
