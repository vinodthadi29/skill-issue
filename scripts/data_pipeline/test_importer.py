import os
import unittest
from unittest.mock import patch
from .importer import dry_run, import_dataset, resolve_row, classify_error

class NoWriteClient:
    def __init__(self): self.writes=[]
    def health(self): return {'status':'reachable'}
    def request(self, table, method='GET', payload=None, query=''):
        if method != 'GET': self.writes.append((table, method))
        return []

class ImporterTests(unittest.TestCase):
    def test_dry_run_has_no_write_path(self):
        with patch.dict(os.environ, {'SUPABASE_IMPORT_TARGET':'test'}):
            result = dry_run('starter', remote=False)
        self.assertFalse(result['writes_performed'])
        self.assertNotIn('POST', str(result))

    def test_dry_run_requires_test_target_guard(self):
        with patch.dict(os.environ, {}, clear=True):
            result = dry_run('starter', remote=False)
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(next(c for c in result['checks'] if c['name']=='test_target_guard')['status'], 'failed')

    def test_ground_truth_is_excluded(self):
        with patch.dict(os.environ, {'SUPABASE_IMPORT_TARGET':'test'}):
            result = dry_run('starter', remote=False)
        self.assertTrue(result['ground_truth_excluded'])
        self.assertEqual(next(c for c in result['checks'] if c['name']=='ground_truth_exclusion')['status'], 'verified')

    def test_live_dry_run_only_uses_read_methods(self):
        client = NoWriteClient()
        with patch.dict(os.environ, {'SUPABASE_IMPORT_TARGET':'test'}), patch('scripts.data_pipeline.importer.PostgREST', return_value=client):
            result = dry_run('starter', remote=True)
        self.assertFalse(client.writes)
        self.assertFalse(result['writes_performed'])

    def test_checkpoint_recovery_is_reported(self):
        with patch.dict(os.environ, {'SUPABASE_IMPORT_TARGET':'test'}):
            result = dry_run('starter', remote=False, batch_size=250)
        self.assertEqual(next(c for c in result['checks'] if c['name']=='checkpoint_recovery')['status'], 'verified')
        self.assertEqual(result['batch_size'], 250)

    def test_retry_safe_and_normalizes_ids(self):
        row={'recommendation_id':'REC-1','learner_id':'LRN-1','content_id':'CNT-1','reason_codes':['LOW_MASTERY'],'score':.8}
        out=resolve_row(row, {'learners':{'LRN-1':'uuid-l'},'content_items':{'CNT-1':'uuid-c'}}, 'recommendations')
        self.assertEqual(out['confidence'],80.0)
        self.assertEqual(classify_error(RuntimeError('HTTP 403 forbidden')), 'authentication_or_permission_failure')

if __name__=='__main__': unittest.main()
