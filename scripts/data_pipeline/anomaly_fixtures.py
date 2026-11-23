from .anomaly_detectors import execute_fixture

def fixtures():
    base = {'fixture_id': 'BASELINE', 'expect_issue': False}
    return [
      {**base, 'fixture_id':'BASE-PREREQ', 'issue_type':'PREREQUISITE_VIOLATION', 'mastery':[{'skill_id':'SKL-1','mastery':90}], 'prerequisites':[{'skill_id':'SKL-2','prerequisite_skill_id':'SKL-1','minimum_mastery':70}], 'candidates':[{'recommendation_id':'REC-VALID','skill_id':'SKL-2'}]},
      {**base, 'fixture_id':'BASE-CHRON', 'issue_type':'INVALID_ATTEMPT_CHRONOLOGY', 'attempts':[{'attempt_id':'ATT-VALID','started_at':'2026-01-01T00:00:00Z','completed_at':'2026-01-01T01:00:00Z'}]},
      {**base, 'fixture_id':'BASE-MAP', 'issue_type':'UNKNOWN_SKILL_MAPPING', 'skill_ids':['SKL-1'], 'mappings':[{'mapping_id':'MAP-VALID','skill_id':'SKL-1'}]},
      {**base, 'fixture_id':'BASE-TIME', 'issue_type':'FUTURE_DATA_LEAKAGE', 'cutoff':'2026-01-10T00:00:00Z', 'evidence':[{'evidence_id':'E-OLD','assessed_at':'2026-01-01T00:00:00Z'}], 'used_evidence_ids':['E-OLD']},
      {**base, 'fixture_id':'BASE-LOOP', 'issue_type':'LEARNING_PATH_NO_PROGRESS_LOOP', 'path_items':[{'content_id':f'C-{i}','objective_id':'OBJ-1','position':i,'completed_at':None,'meaningful_progress':True if i == 3 else False} for i in range(1,4)]},
      {'fixture_id':'FIX-PREREQ-001','issue_type':'PREREQUISITE_VIOLATION','expect_issue':True,'mastery':[{'skill_id':'SKL-1','mastery':20}], 'prerequisites':[{'skill_id':'SKL-2','prerequisite_skill_id':'SKL-1','minimum_mastery':70}], 'candidates':[{'recommendation_id':'REC-FIX-001','skill_id':'SKL-2'}]},
      {'fixture_id':'FIX-CHRON-001','issue_type':'INVALID_ATTEMPT_CHRONOLOGY','expect_issue':True,'attempts':[{'attempt_id':'ATT-FIX-001','started_at':'2026-02-01T00:00:00Z','completed_at':'2026-01-31T00:00:00Z'},{'attempt_id':'ATT-VALID','started_at':'2026-01-01T00:00:00Z','completed_at':'2026-01-01T01:00:00Z'}]},
      {'fixture_id':'FIX-MAP-001','issue_type':'UNKNOWN_SKILL_MAPPING','expect_issue':True,'skill_ids':['SKL-1'],'mappings':[{'mapping_id':'CNT-FIX-001','skill_id':'SKL-999999'},{'mapping_id':'MAP-VALID','skill_id':'SKL-1'}]},
      {'fixture_id':'FIX-TIME-001','issue_type':'FUTURE_DATA_LEAKAGE','expect_issue':True,'cutoff':'2026-01-10T00:00:00Z','evidence':[{'evidence_id':'ATT-FIX-002','assessed_at':'2026-02-01T00:00:00Z'}],'used_evidence_ids':['ATT-FIX-002']},
      {'fixture_id':'FIX-LOOP-001','issue_type':'LEARNING_PATH_NO_PROGRESS_LOOP','expect_issue':True,'path_items':[{'content_id':f'CNT-FIX-{i}','objective_id':'OBJ-LOOP','position':i,'completed_at':None,'meaningful_progress':False} for i in range(1,5)]},
    ]

def run_fixtures():
    baseline = [execute_fixture(f) for f in fixtures()[:5]]
    mutations = [execute_fixture(f) for f in fixtures()[5:]]
    return {'baseline': baseline, 'fixtures': mutations, 'status': 'passed' if all(r['passed'] for r in baseline + mutations) else 'failed', 'summary': {'passed': sum(r['passed'] for r in baseline + mutations), 'failed': sum(not r['passed'] for r in baseline + mutations), 'not_run': 0}}
