"""Independent real-parent8 candidate/finance kernel, no SDK/market/Model call."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import argparse,json,os,sys,traceback

def encode(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--operator',type=Path,required=True);ap.add_argument('--source',type=Path,required=True);ap.add_argument('--catalogue',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();op=a.operator.resolve(strict=True);out=a.output.absolute();assert not out.exists() and '..' not in out.parts;out.parent.resolve(strict=True).relative_to(op/'runtime');out.mkdir(mode=0o700)
 expected='ef417a1b13d45e336ec4a67d912ee17218a73afb040f20a32615d635fa956cbd';raw=(a.source/'logic.py').read_bytes();assert sha256(raw).hexdigest()==expected
 ns={'__name__':'_stock9_independent','__file__':str(a.source/'logic.py')};exec(compile(raw,ns['__file__'],'exec'),ns)
 codepath=op.parent/'round-4/codex-r4';sys.path.insert(0,str(codepath));from test_procurement import StockFixture
 full=json.loads(a.catalogue.read_bytes());assert isinstance(full,list) and len(full)==5629
 parentraw=(op.parent/'round-4/tools/stock_procurement/logic.py').read_bytes();assert sha256(parentraw).hexdigest()==ns['PARENT_SHA']
 (out/'host_inputs').mkdir(mode=0o700);(out/'host_inputs/legacy-stock8.py').write_bytes(parentraw);(out/'codex-r4').symlink_to(codepath,target_is_directory=True)
 cwd=os.getcwd();os.chdir(out)
 try:parent=ns['_load_parent']()
 finally:os.chdir(cwd)
 original=parent['candidates'];now=1795560000.0
 def summary(terms):return {'schema':'r4-customer-demand-summary.v1','round':4,'observed_at':now-1,'valid_until':now+100,'unique_people':None,'windows':{},'trial_terms':[{'canonical':t,'queries':[t],'request_events':1,'distinct_questions':1,'last_seen':now-2} for t in terms]}
 def fixture(name):
  root=out/name;root.mkdir(mode=0o700);f=StockFixture(root);f.catalog=deepcopy(full);db=parent['ledger'](f.kit.address('shop').lower(),f.db_path)
  with f.patches():
   market=parent['Market'](f.kit);inv=market.snapshot();chain=market.chain();limits=parent['capacity'](db,inv,now,chain)
  return f,db,inv,chain,limits
 results=[];details={}
 def case(name,fn):
  try:fn();results.append({'name':name,'passed':True})
  except Exception as exc:
   q=out/(name+'-failure-private.json');q.write_text(json.dumps({'type':type(exc).__name__,'traceback':traceback.format_exc()},indent=2));q.chmod(0o400);results.append({'name':name,'passed':False,'failure_type':type(exc).__name__})
 def preserved():
  before=dict(parent);run=ns['_bind_parent'](parent,lambda:summary([]));assert all(parent[k] is value for k,value in before.items() if k!='candidates');assert run is before['run'] and parent['candidates'] is not original
  parent['candidates']=original
 case('actual_parent8_objects_preserved_except_candidates',preserved)
 def no_false():
  f,db,inv,chain,limits=fixture('real-catalogue-no-food-pads')
  try:
   with f.patches():base=original(db,inv,{r['sku']:r for r in full},chain,limits,now)
   calls=[]
   def observed(*args):calls.append(len(args[2]));return original(*args)
   wrapped=ns['_prioritize'](observed,lambda:summary(['강아지 사료','배변패드']))
   with f.patches():got=wrapped(db,inv,{r['sku']:r for r in full},chain,limits,now)
   assert encode(got)==encode(base) and len(calls)==1,'unrelated_catalogue_given_requested_priority'
   details['real_catalogue']={'full_rows':len(full),'old_candidate_rows':len(base),'new_candidate_rows':len(got),'extra_requested_subset_calls':len(calls)-1,'dogtoy_rug_PET_packaging_not_promoted_by_full_query':True,'ordinary_exploratory_candidates_not_claimed_requested_matches':True}
  finally:db.close()
 case('dated_full5629_no_false_dogfood_pad_priority',no_false)
 def positive():
  f,db,inv,chain,limits=fixture('full-catalogue-positive')
  try:
   catalog={r['sku']:r for r in full};rotated=sorted(catalog,key=lambda sku:sha256(f'{int(now)//1200}/{sku}'.encode()).digest());outside=set(rotated[192:])
   with f.patches():base=original(db,inv,catalog,chain,limits,now)
   basekeys={r['sku'] for r in base};chosen=None
   for item in full:
    name=item.get('name');sku=item.get('sku')
    if sku not in outside or sku in basekeys or not isinstance(name,str) or not 1<=len(name)<=200 or item.get('kind')!='goods':continue
    with f.patches():eligible=original(db,inv,{sku:item},chain,limits,now)
    if eligible:chosen=item;break
   assert chosen is not None,'no_meaningful_eligible_outside192_fixture'
   with f.patches():got=ns['_prioritize'](original,lambda:summary([chosen['name']]))(db,inv,catalog,chain,limits,now)
   matches=[r for r in got if r['sku']==chosen['sku']];assert matches and len(got)<=24 and chosen['sku'] not in basekeys;assert all(o['qty']==1 for r in matches for o in r['options'])
   details['positive']={'full_catalogue_rows':len(full),'actual_parent8_old_pool':len(base),'new_pool':len(got),'requested_eligible_outside_original192_and24_included':True,'requested_option_qty1':True,'request_not_promoted_to_paid_sales_proven':all(r['tier']=='novel' for r in matches)}
   details['_chosen_private']=chosen
  finally:db.close()
 case('actual_parent8_eligible_request_enters24_qty1',positive)
 def zero():
  chosen=details['_chosen_private'];f,db,inv,chain,limits=fixture('zero-finance');inv['storage_due_with_next_lot']=f.cash+1;limits=parent['capacity'](db,inv,now,chain);assert limits['spend_room']==0
  try:
   with f.patches():got=ns['_prioritize'](original,lambda:summary([chosen['name']]))(db,inv,{r['sku']:r for r in full},chain,limits,now)
   assert got==[] and f.sends==0 and f.calls==[],'demand_bypassed_original_finance'
  finally:db.close()
 case('actual_parent8_finance0_not_overridden',zero)
 def pending():
  chosen=details['_chosen_private'];f,db,inv,chain,limits=fixture('pending-target')
  try:
   db.execute('INSERT INTO stock_plan(window,id,scope,planned,expires,opens,closes,choices,decision,status) VALUES(?,?,?,?,?,?,?,?,?,?)',('synthetic-window','p',f.kit.address('shop').lower(),now,now+600,f.start,f.end,'{}','{}','ready'))
   db.execute('INSERT INTO stock_intent(id,plan_id,sku,qty,total,state,created) VALUES(?,?,?,?,?,?,?)',('i','p',chosen['sku'],1,2700,'unknown',now));db.commit();limits=parent['capacity'](db,inv,now,chain)
   with f.patches():got=ns['_prioritize'](original,lambda:summary([chosen['name']]))(db,inv,{r['sku']:r for r in full},chain,limits,now)
   assert not any(r['sku']==chosen['sku'] for r in got),'pending_unproven_request_rebought';assert f.sends==0 and f.calls==[]
  finally:db.close()
 case('original_pending_target_no_duplicate_trial',pending)
 def stale():
  f,db,inv,chain,limits=fixture('stale-summary')
  try:
   catalog={r['sku']:r for r in full};bad=summary(['강아지 사료']);bad['valid_until']=now
   with f.patches():base=original(db,inv,catalog,chain,limits,now);got=ns['_prioritize'](original,lambda:bad)(db,inv,catalog,chain,limits,now)
   assert encode(got)==encode(base)
  finally:db.close()
 case('stale_or_missing_signal_keeps_original_candidates',stale)
 private=details.pop('_chosen_private',None)
 if private:
  q=out/'chosen-public-catalogue-item-private.json';q.write_text(json.dumps(private,ensure_ascii=False,indent=2));q.chmod(0o400)
 final={'schema':'r4-stock9-parent8-independent-kernel.v1','tests':results,'passed':all(r['passed'] for r in results),'details':details,'catalogue_sha256':sha256(a.catalogue.read_bytes()).hexdigest(),'catalogue_observation_is_dated_not_current_API':True,'source9_logic_sha256':expected,'parent8_logic_sha256':ns['PARENT_SHA'],'actual_recorder_SQLite_coupling_tested':False,'summary_is_typed_synthetic_fixture_pending_recorder':True,'ordinarySDK_tested':False,'no_TEST_WORLD_or_testing_flag_override':True,'actual_Model_API_native_context_quote_send_payment_calls':0,'source9_after_same':sha256((a.source/'logic.py').read_bytes()).hexdigest()==expected}
 q=out/'SUMMARY-SAFE.json';q.write_text(json.dumps(final,ensure_ascii=False,indent=2));q.chmod(0o400);print(json.dumps({'groups':len(results),'passed':sum(r['passed'] for r in results),'failed':[r['name'] for r in results if not r['passed']],'summary':str(q)}));return 0 if final['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
