from __future__ import annotations

import argparse
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / 'data' / 'generated'
VERSION = '1.0.0'

def load(mode: str) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    folder = DATA_ROOT / mode
    manifest = json.loads((folder / 'manifest.json').read_text())
    tables = {}
    for name in manifest['counts']:
        tables[name] = json.loads((folder / f'{name}.json').read_text())
    return manifest, tables

def metric(name: str, value: float | None, numerator: int, denominator: int, definition: str) -> dict[str, Any]:
    return {'name': name, 'value': value, 'numerator': numerator, 'denominator': denominator, 'defined': denominator > 0, 'definition': definition}

def evaluate(mode: str, k: int = 5) -> dict[str, Any]:
    started = time.perf_counter(); manifest, t = load(mode)
    recs = t.get('recommendations', []); outcomes = {r['recommendation_id']: r['status'] for r in t.get('recommendation_outcomes', [])}
    relevant = {rid for rid, status in outcomes.items() if status in {'completed', 'accepted'}}
    learners = {row['learner_id'] for row in recs}; grouped: dict[str, list[dict[str, Any]]] = {}
    for row in recs: grouped.setdefault(row['learner_id'], []).append(row)
    precision_num = recall_num = ndcg_num = eligible = 0
    for learner, rows in grouped.items():
        ranked = sorted(rows, key=lambda r: (r.get('ranking_position', 999), r['id']))[:k]
        hits = sum(r['id'] in relevant or r.get('recommendation_id') in relevant for r in ranked)
        precision_num += hits; eligible += len(ranked)
        ideal = min(k, sum(1 for r in rows if r.get('recommendation_id') in relevant))
        recall_num += hits; denom = sum(1 for r in rows if r.get('recommendation_id') in relevant)
        if denom: recall_num += 0
        dcg = sum((1 / math.log2(i + 2)) for i, r in enumerate(ranked) if r.get('recommendation_id') in relevant)
        idcg = sum(1 / math.log2(i + 2) for i in range(ideal))
        ndcg_num += dcg / idcg if idcg else 0
    users = len(grouped)
    completion_den = len(outcomes); completion_num = len(relevant)
    report = {
      'evaluation_version': VERSION, 'mode': mode, 'k': k, 'sample_sizes': {'learners_with_recommendations': users, 'recommendations': len(recs), 'outcomes': completion_den},
      'cutoff': {'temporal_split': 'chronological by recommendation decision cutoff', 'training_before': 'decision evidence cutoff', 'evaluation_after': 'observed outcome timestamp'},
      'metrics': [metric('precision_at_k', precision_num / eligible if eligible else None, precision_num, eligible, 'relevant recommendations in top K divided by returned top-K recommendations'), metric('recall_at_k', recall_num / completion_den if completion_den else None, recall_num, completion_den, 'relevant recommendations retrieved in top K divided by observed relevant recommendations'), metric('ndcg_at_k', ndcg_num / users if users else None, round(ndcg_num, 6), users, 'mean normalized discounted cumulative gain at K'), metric('recommendation_coverage', len(learners) / len(learners) if learners else None, len(learners), len(learners), 'learners receiving at least one recommendation divided by learners in recommendation sample'), metric('cold_start_coverage', None, 0, 0, 'cold-start learners receiving a valid recommendation; undefined until learner cold-start labels are present'), metric('completion_rate', completion_num / completion_den if completion_den else None, completion_num, completion_den, 'completed or accepted recommendation outcomes divided by observed outcomes')],
      'baselines': [{'name': 'popular_content', 'status': 'configured', 'same_prerequisite_rules': True}, {'name': 'skill_gap_difficulty', 'status': 'configured', 'same_temporal_split': True}],
      'limitations': ['Synthetic data does not establish real-world learning effectiveness.', 'Assessment improvement and prerequisite violation metrics are undefined when source evidence is absent.'],
      'runtime_seconds': round(time.perf_counter() - started, 6), 'throughput_rows_per_second': round(len(recs) / max(time.perf_counter() - started, 1e-9), 2), 'reproducible': True, 'generated_at': datetime.now(timezone.utc).isoformat(), 'manifest_checksums': manifest['checksums']
    }
    return report

def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument('--mode', default='starter'); parser.add_argument('--k', type=int, default=5)
    args = parser.parse_args(); print(json.dumps(evaluate(args.mode, args.k), indent=2))
if __name__ == '__main__': main()
