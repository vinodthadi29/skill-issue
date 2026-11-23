from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

DETECTOR_VERSION = '2.0.0'

def _result(fixture_id: str, issue_type: str, expected: bool, found: list[str], diagnostics: dict[str, Any]) -> dict[str, Any]:
    return {'fixture_id': fixture_id, 'issue_type': issue_type, 'expected_result': 'detected' if expected else 'clean', 'actual_result': 'detected' if found else 'clean', 'passed': bool(found) == expected, 'related_record_ids': found, 'detector_version': DETECTOR_VERSION, 'diagnostics': diagnostics}

def detect_prerequisite_violation(data: dict[str, Any]) -> dict[str, Any]:
    mastery = {row['skill_id']: float(row['mastery']) for row in data.get('mastery', [])}
    prereqs = {(row['skill_id'], row['prerequisite_skill_id']): float(row['minimum_mastery']) for row in data.get('prerequisites', [])}
    found = [candidate['recommendation_id'] for candidate in data.get('candidates', []) if any(candidate['skill_id'] == skill and mastery.get(pre, 0) < minimum for (skill, pre), minimum in prereqs.items())]
    return _result(data['fixture_id'], 'PREREQUISITE_VIOLATION', data.get('expect_issue', True), found, {'checked_candidates': len(data.get('candidates', [])), 'mastery': mastery})

def detect_invalid_attempt_chronology(data: dict[str, Any]) -> dict[str, Any]:
    found = [row['attempt_id'] for row in data.get('attempts', []) if datetime.fromisoformat(row['completed_at'].replace('Z', '+00:00')) < datetime.fromisoformat(row['started_at'].replace('Z', '+00:00'))]
    return _result(data['fixture_id'], 'INVALID_ATTEMPT_CHRONOLOGY', data.get('expect_issue', True), found, {'checked_attempts': len(data.get('attempts', [])), 'rule': 'completed_at must be greater than or equal to started_at'})

def detect_unknown_skill_mapping(data: dict[str, Any]) -> dict[str, Any]:
    skills = set(data.get('skill_ids', [])); found = [row['mapping_id'] for row in data.get('mappings', []) if row['skill_id'] not in skills]
    return _result(data['fixture_id'], 'UNKNOWN_SKILL_MAPPING', data.get('expect_issue', True), found, {'known_skill_count': len(skills), 'checked_mappings': len(data.get('mappings', []))})

def detect_future_data_leakage(data: dict[str, Any]) -> dict[str, Any]:
    cutoff = datetime.fromisoformat(data['cutoff'].replace('Z', '+00:00'))
    future = [row['evidence_id'] for row in data.get('evidence', []) if datetime.fromisoformat(row['assessed_at'].replace('Z', '+00:00')) > cutoff]
    used = set(data.get('used_evidence_ids', [])); found = [evidence_id for evidence_id in future if evidence_id in used]
    return _result(data['fixture_id'], 'FUTURE_DATA_LEAKAGE', data.get('expect_issue', True), found, {'cutoff': data['cutoff'], 'future_evidence_ids': future, 'used_evidence_ids': sorted(used), 'rule': 'assessed_at <= cutoff'})

def detect_no_progress_loop(data: dict[str, Any], iteration_limit: int = 3) -> dict[str, Any]:
    seen: dict[str, int] = {}; found: list[str] = []
    for row in sorted(data.get('path_items', []), key=lambda item: item['position']):
        objective = row.get('objective_id') or row.get('content_id'); seen[objective] = seen.get(objective, 0) + 1
        if seen[objective] > iteration_limit and not row.get('completed_at') and not row.get('meaningful_progress', False): found.append(row['content_id'])
    return _result(data['fixture_id'], 'LEARNING_PATH_NO_PROGRESS_LOOP', data.get('expect_issue', True), found, {'iteration_limit': iteration_limit, 'objective_visits': seen, 'rule': 'more than limit repeated incomplete visits without meaningful progress'})

DETECTORS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    'PREREQUISITE_VIOLATION': detect_prerequisite_violation,
    'INVALID_ATTEMPT_CHRONOLOGY': detect_invalid_attempt_chronology,
    'UNKNOWN_SKILL_MAPPING': detect_unknown_skill_mapping,
    'FUTURE_DATA_LEAKAGE': detect_future_data_leakage,
    'LEARNING_PATH_NO_PROGRESS_LOOP': detect_no_progress_loop,
}

def execute_fixture(fixture: dict[str, Any]) -> dict[str, Any]:
    return DETECTORS[fixture['issue_type']](fixture)
