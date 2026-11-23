import unittest
from .anomaly_fixtures import run_fixtures
from .anomaly_detectors import detect_no_progress_loop, detect_future_data_leakage

class AnomalyDetectorTests(unittest.TestCase):
    def test_all_mutations_and_clean_baselines(self):
        result = run_fixtures()
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['summary']['failed'], 0)
        self.assertTrue(all(item['passed'] for item in result['baseline'] + result['fixtures']))

    def test_future_evidence_is_excluded(self):
        result = detect_future_data_leakage({'fixture_id':'T','expect_issue':False,'cutoff':'2026-01-10T00:00:00Z','evidence':[{'evidence_id':'old','assessed_at':'2026-01-01T00:00:00Z'},{'evidence_id':'future','assessed_at':'2026-02-01T00:00:00Z'}],'used_evidence_ids':['old']})
        self.assertTrue(result['passed']); self.assertEqual(result['related_record_ids'], [])

    def test_legitimate_review_is_not_loop(self):
        result = detect_no_progress_loop({'fixture_id':'T','expect_issue':False,'path_items':[{'content_id':str(i),'objective_id':'obj','position':i,'completed_at':None,'meaningful_progress':True} for i in range(1,6)]})
        self.assertTrue(result['passed'])

if __name__ == '__main__': unittest.main()
