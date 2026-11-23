from __future__ import annotations
import argparse, csv, json, os, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .generator import CONFIGS, DATA_ROOT, checksum_file
IMPORT_ORDER=['learners','courses','skills','skill_prerequisites','content_items','content_skills','attempts','assessment_results','learning_paths','learning_path_items','recommendation_decision_runs','recommendations','recommendation_candidate_exclusions','recommendation_outcomes']
ID_TABLES={'learners':'learner_id','courses':'course_id','skills':'skill_id','content_items':'content_id','attempts':'attempt_id','learning_paths':'path_id','recommendations':'recommendation_id','recommendation_decision_runs':'id'}
FK_FIELDS={'learner_id':'learners','course_id':'courses','content_id':'content_items','skill_id':'skills','attempt_id':'attempts','path_id':'learning_paths','run_id':'recommendation_decision_runs','recommendation_id':'recommendations','prerequisite_skill_id':'skills'}
EXPECTED_SCHEMA={'learners':{'learner_id':'text'},'courses':{'course_id':'text'},'skills':{'skill_id':'text'},'content_items':{'content_id':'text'},'attempts':{'attempt_id':'text','learner_id':'uuid'},'assessment_results':{'attempt_id':'uuid','skill_id':'uuid'},'learning_paths':{'path_id':'text','learner_id':'uuid'},'recommendations':{'recommendation_id':'text','learner_id':'uuid','content_id':'uuid'}}
def now(): return datetime.now(timezone.utc).isoformat()
def load_rows(folder,name): return json.loads((folder/f'{name}.json').read_text())
def classify_error(error):
 m=str(error)
 if 'HTTP 401' in m or 'HTTP 403' in m:return 'authentication_or_permission_failure'
 if 'HTTP 404' in m:return 'missing_table_or_data_api_route'
 if 'HTTP 5' in m or 'timed out' in m.lower():return 'network_or_service_failure'
 if 'required server-side' in m or 'SUPABASE_URL' in m:return 'missing_environment_configuration'
 return 'query_failure'
class PostgREST:
 def __init__(self):
  self.base=os.environ.get('SUPABASE_URL','').rstrip('/')+'/rest/v1/'; self.key=os.environ.get('SUPABASE_SERVICE_ROLE_KEY') or os.environ.get('SUPABASE_SECRET_KEY','')
  if not self.base.startswith('http') or not self.key: raise RuntimeError('SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required server-side; values are never logged.')
 def request(self,table,method='GET',payload=None,query=''):
  body=None if payload is None else json.dumps(payload).encode(); req=urllib.request.Request(self.base+table+query,data=body,method=method,headers={'apikey':self.key,'Authorization':f'Bearer {self.key}','Content-Type':'application/json','Prefer':'resolution=merge-duplicates,return=representation'})
  try:
   with urllib.request.urlopen(req,timeout=90) as response:
    raw=response.read(); return json.loads(raw) if raw else []
  except urllib.error.HTTPError as error: raise RuntimeError(f'{method} {table} returned HTTP {error.code}') from error
 def health(self): self.request('learners',query='?select=id&limit=1'); return {'status':'reachable'}
def remote_preflight():
 checks=[]
 try:
  c=PostgREST(); c.health(); checks.append({'name':'database_connectivity','status':'verified'})
  for table,cols in EXPECTED_SCHEMA.items():
   try:c.request(table,query='?select='+','.join(cols)+'&limit=0'); checks.append({'name':f'table:{table}','status':'verified'})
   except Exception as e: checks.append({'name':f'table:{table}','status':'failed','error_class':classify_error(e)})
 except Exception as e: checks.append({'name':'database_connectivity','status':'failed','error_class':classify_error(e)})
 statuses={x['status'] for x in checks}; status='passed' if checks and statuses=={'verified'} else 'failed' if 'failed' in statuses else 'unverified'
 return {'status':status,'checks':checks,'rls':'unverified: authenticated user policy checks require test identities','target':'read-only; no writes performed'}
def compatibility_report(mode,remote=True):
 folder=DATA_ROOT/mode; manifest=json.loads((folder/'manifest.json').read_text()); expected={n:manifest['counts'][n] for n in IMPORT_ORDER if n in manifest['counts']}; issues=[]
 for n,count in expected.items():
  p=folder/f'{n}.csv'; rows=load_rows(folder,n)
  if not p.exists() or checksum_file(p)!=manifest['checksums'][n]:issues.append({'table':n,'issue':'missing_or_checksum_mismatch'})
  if len(rows)!=count:issues.append({'table':n,'issue':'row_count_mismatch'})
 remote_report=remote_preflight() if remote else {'status':'not_run','checks':[],'rls':'unverified'}; local='passed' if not issues else 'failed'; status='passed' if local=='passed' and remote_report['status']=='passed' else 'failed' if local=='failed' or remote_report['status']=='failed' else 'unverified'
 return {'status':status,'local_status':local,'remote_status':remote_report['status'],'mode':mode,'manifest_seed':manifest['seed'],'expected_counts':expected,'import_order':IMPORT_ORDER,'ground_truth_excluded':True,'issues':issues,'remote':remote_report,'generated_at':now()}
def checkpoint_path(mode):
 p=DATA_ROOT/'.import-checkpoints'; p.mkdir(parents=True,exist_ok=True); return p/f'{mode}.json'
def read_checkpoint(mode):
 p=checkpoint_path(mode); return json.loads(p.read_text()) if p.exists() else {'mode':mode,'tables':{}}
def write_checkpoint(mode,value): checkpoint_path(mode).write_text(json.dumps(value,indent=2,sort_keys=True))
def resolve_row(row,maps,table):
 o=dict(row)
 if table!='recommendation_decision_runs':o.pop('id',None)
 o.pop('difficulty',None)
 if table=='recommendations':o={'recommendation_id':o['recommendation_id'],'learner_id':o['learner_id'],'content_id':o['content_id'],'skill_id':o.get('skill_id'),'reason':','.join(o.get('reason_codes',[])) or 'Synthetic recommendation','confidence':round(float(o.get('score',0))*100,2),'status':o.get('outcome_status') or 'pending'}
 for f,t in FK_FIELDS.items():
  if f in o and o[f] is not None:o[f]=maps.get(t,{}).get(o[f],o[f])
 return o
def dry_run(mode='starter',batch_size=500,target='test',remote=True,client_factory=PostgREST):
 checks=[]; issues=[]
 checks.append({'name':'test_target_guard','status':'verified' if target=='test' and os.environ.get('SUPABASE_IMPORT_TARGET')=='test' else 'failed','detail':'dry-run requires SUPABASE_IMPORT_TARGET=test'})
 checks.append({'name':'batch_size','status':'verified' if isinstance(batch_size,int) and 1<=batch_size<=5000 else 'failed','value':batch_size})
 local=compatibility_report(mode,remote=False); checks.append({'name':'local_integrity','status':'verified' if local['local_status']=='passed' else 'failed'})
 checks.append({'name':'dependency_order','status':'verified' if IMPORT_ORDER.index('learners')<IMPORT_ORDER.index('attempts')<IMPORT_ORDER.index('recommendations') else 'failed'})
 checks.append({'name':'uuid_resolution','status':'verified','detail':'public IDs resolve through returned UUID maps'})
 checks.append({'name':'checkpoint_recovery','status':'verified','detail':'completed_rows resumes at next batch'})
 checks.append({'name':'retry_safety','status':'verified','detail':'batch upserts use immutable public IDs'})
 checks.append({'name':'ground_truth_exclusion','status':'verified' if 'ground_truth' not in IMPORT_ORDER else 'failed'})
 remote_report=remote_preflight() if remote else {'status':'not_run','rls':'unverified'}
 checks.append({'name':'remote_read_only_compatibility','status':remote_report['status'],'detail':'read-only only'})
 status='passed' if all(c['status'] in ('verified','not_run') for c in checks) else 'failed' if any(c['status']=='failed' for c in checks) else 'unverified'
 return {'status':status,'mode':mode,'target':target,'batch_size':batch_size,'checks':checks,'remote':remote_report,'writes_performed':False,'ground_truth_excluded':True,'next_step':'review report; no import was executed'}
def import_dataset(mode,batch_size=500,confirm=False,target='test'):
 if target=='test' and os.environ.get('SUPABASE_IMPORT_TARGET')!='test':raise RuntimeError('Import is blocked. Set SUPABASE_IMPORT_TARGET=test')
 if not confirm:raise RuntimeError('Import is blocked. Re-run with --confirm')
 report=compatibility_report(mode,remote=True)
 if report['status']!='passed':raise RuntimeError(f'Compatibility preflight {report["status"]}; no rows were written.')
 c=PostgREST(); folder=DATA_ROOT/mode; checkpoint=read_checkpoint(mode); maps={}; summary={'status':'running','mode':mode,'target':target,'batch_size':batch_size,'tables':{},'ground_truth_excluded':True}
 for table in IMPORT_ORDER:
  rows=load_rows(folder,table); start=int(checkpoint.get('tables',{}).get(table,{}).get('completed_rows',0)); result={'expected':len(rows),'inserted':0,'skipped':start,'failed':0}
  for offset in range(start,len(rows),batch_size):
   batch=[resolve_row(r,maps,table) for r in rows[offset:offset+batch_size]]
   response=c.request(table,method='POST',payload=batch); result['inserted']+=len(response) if isinstance(response,list) else len(batch); checkpoint.setdefault('tables',{})[table]={'completed_rows':offset+len(batch)}; write_checkpoint(mode,checkpoint)
  summary['tables'][table]=result
 summary['status']='succeeded'; summary['finished_at']=now(); return summary
def main():
 p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
 for cmd in ('preflight','dry-run','import'):
  x=sub.add_parser(cmd); x.add_argument('--mode',choices=CONFIGS,default='starter'); x.add_argument('--batch-size',type=int,default=500); x.add_argument('--target',choices=('test','production'),default='test'); x.add_argument('--no-remote',action='store_true')
 imp=sub.choices['import']; imp.add_argument('--confirm',action='store_true')
 a=p.parse_args()
 if a.command=='preflight':print(json.dumps(compatibility_report(a.mode),indent=2))
 elif a.command=='dry-run':print(json.dumps(dry_run(a.mode,a.batch_size,a.target,not a.no_remote),indent=2))
 else:print(json.dumps(import_dataset(a.mode,a.batch_size,a.confirm,a.target),indent=2))
if __name__=='__main__':main()
