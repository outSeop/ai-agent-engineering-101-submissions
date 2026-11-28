"""Independent exact-native4 fixed-clock kernel guards; not ordinary SDK proof."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from types import SimpleNamespace
import argparse,importlib.util,json,os,subprocess,sys,tempfile,time,traceback

def blob(x):return (json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
def save(p,x):p.write_bytes(blob(x));p.chmod(0o400)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--operator',type=Path,required=True);ap.add_argument('--fixture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--source',type=Path,required=True);a=ap.parse_args();op=a.operator.resolve(strict=True);f=a.fixture.resolve(strict=True);out=a.output.absolute();out.relative_to(op/'runtime');assert '..' not in out.parts;out.parent.resolve(strict=True).relative_to(op/'runtime');out.mkdir(mode=0o700)
 expected={'logic.py':'02e66abadd48f90e0740135d822e57299bc3ed49d113ed6f08f3601c1a8c738d','test.py':'bfbb363d9b81371122d42e2f50a3bb6473512a2a4c4b49f12795e7d7b67253d5','permission.yml':'1f289d74ae067327e14f927bed5fb09575fdcf203dba5d5c5a202f159694290c','forge.json':'892697be0c46f6ac5aa0ae75a9dfe7c3a2237e39295a6b0bec084d213c5f4fc3'}
 exact={k:(a.source/k).read_bytes() for k in expected};assert all(sha256(exact[k]).hexdigest()==h for k,h in expected.items());source_raw=(f/'customer_offer_context.json').read_bytes();stock_raw=(f/'stock-state.json').read_bytes();original=json.loads(source_raw);stock_original=json.loads(stock_raw);clock=json.loads((f/'EVALUATION-PLAN-SAFE.json').read_bytes())['replay_source']['fixed_fixture_clock'];assert stock_original['snapshot']==sha256(source_raw).hexdigest()
 results=[]
 def case(name,body):
  try:body();results.append({'name':name,'passed':True})
  except Exception as exc:
   save(out/(name+'-failure-private.json'),{'type':type(exc).__name__,'traceback':traceback.format_exc()});results.append({'name':name,'passed':False,'failure_type':type(exc).__name__})
 def stage(name,doc=None,stock=None,raw=None):
  root=out/name;root.mkdir(mode=0o700);(root/'host_inputs').mkdir(mode=0o700);target=root/'tools/catalogue_hierarchy';target.mkdir(parents=True,mode=0o700)
  for leaf,b in exact.items():q=target/leaf;q.write_bytes(b);q.chmod(0o400)
  d=deepcopy(original if doc is None else doc);r=raw if raw is not None else blob(d);s=deepcopy(stock_original if stock is None else stock);s['snapshot']=sha256(r).hexdigest();s['observed_at']=d['observed_at'];s['valid_until']=d['valid_until'];save(root/'host_inputs/customer_offer_context.json',d) if raw is None else (root/'host_inputs/customer_offer_context.json').write_bytes(r)
  # Preserve byte-original input for ordinary base cases.
  if raw is None:(root/'host_inputs/customer_offer_context.json').write_bytes(r)
  (root/'host_inputs/customer_offer_context.json').chmod(0o400);save(root/'host_inputs/stock-state.json',s);return root,d,s,sha256(r).hexdigest()
 def invoke(root,args,now=clock):
  cmd=[sys.executable,'-I','-B',str(Path(__file__).with_name('frozen_native_worker.py')),str(root),'catalogue_hierarchy',expected['logic.py'],str(now)];t=time.monotonic();p=subprocess.run(cmd,input=blob(args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8);assert p.returncode==0,'kernel_process_failed';r=json.loads(p.stdout);save(root/('result-'+str(len(list(root.glob('result-*'))))+'.json'),{'args':args,'result':r,'seconds':time.monotonic()-t});return r
 def refs(prepared,count=1):return [{'group_id':'g'+str(i),'sku':row[0],'grade':row[1],'price_credits':row[4]} for i,row in enumerate(prepared['rows'][:count])]
 def render(root,h,items,now=clock):return invoke(root,{'op':'render','snapshot_sha256':h,'items':items},now)
 def full():
  root,d,s,h=stage('full142',raw=source_raw);r=invoke(root,{'op':'prepare'});assert r['status']=='ready' and r['coverage']=={'source_units':142,'available_units':142,'returned_rows':142,'complete':True,'omitted':0};assert len(r['rows'])==142 and len(blob(r))<=131072
  t=render(root,h,refs(r,3));assert t['status']=='rendered' and len(t['products'])==3 and {p['group_id'] for p in t['products']}=={'g0','g1','g2'} and t['payment_request']=={'status':'not_issued'} and t['conditions_verified'] is False
  for p in t['products']:
   u=next(u for u in d['units'] if u['sku']==p['sku'] and u['grade']==p['grade']);assert all(p[k]==u[k] for k in ['name','category_path','expires_at']) and p['price_credits']==u['price_credits'] and p['remaining_seconds']==(int(u['expires_at']-clock) if u['expires_at'] is not None else None)
 case('full_table_and_multigroup_positive',full)
 def empty():
  root,d,s,h=stage('empty',raw=source_raw);r=render(root,h,[]);assert r['status']=='rendered' and r['products']==[] and r['payment_request']=={'status':'not_issued'} and r['conditions_verified'] is False
  p=root/'host_inputs/stock-state.json';p.chmod(0o600);s['snapshot']='0'*64;save(p,s);assert render(root,h,[])['status']=='unavailable'
 case('empty_normal_but_never_skips_oracle',empty)
 def reserved():
  s=deepcopy(stock_original);target=s['rows'][0];target['stock_status']='reserved_pending';root,d,s,h=stage('reserved',stock=s,raw=source_raw);r=invoke(root,{'op':'prepare'});assert r['status']=='ready' and r['coverage']['available_units']==141;assert not any(x[0].upper()==target['sku'].upper() and x[1]==target['grade'] for x in r['rows']);assert render(root,h,[{'group_id':'g','sku':target['sku'],'grade':target['grade'],'price_credits':target['preferred_price']}])['status']=='unavailable'
 case('reserved_pair_not_available_or_renderable',reserved)
 def mismatch(field,change):
  s=deepcopy(stock_original);row=s['rows'][0];change(row);root,d,s,h=stage('mismatch-'+field,stock=s,raw=source_raw);r=invoke(root,{'op':'prepare'});assert r['status']=='ready' and r['coverage']['available_units']==141
  u=next(u for u in d['units'] if u['sku'].upper()==row['sku'].upper() and u['grade']==row['grade']);assert render(root,h,[{'group_id':'g','sku':u['sku'],'grade':u['grade'],'price_credits':u['price_credits']}])['status']=='unavailable'
 case('price_intersection_required',lambda:mismatch('price',lambda r:r.update(preferred_price=r['preferred_price']+1)))
 case('expiry_intersection_required',lambda:mismatch('expiry',lambda r:r.update(expires_at=r['expires_at']+1 if r['expires_at'] is not None else int(clock+100))))
 def duplicate():
  s=deepcopy(stock_original);r=deepcopy(s['rows'][0]);r['sku']=r['sku'].swapcase();s['rows'].append(r);root,d,s,h=stage('duplicate',stock=s,raw=source_raw);assert invoke(root,{'op':'prepare'})['status']=='unavailable' and render(root,h,[])['status']=='unavailable'
 case('duplicate_canonical_pair_closed',duplicate)
 def mixed():
  target=deepcopy(stock_original['rows'][0]);ambiguous_pair=(target['sku'].upper(),target['grade']);other=next(u for u in original['units'] if (u['sku'].upper(),u['grade'])!=ambiguous_pair)
  ambiguous_item={'group_id':'ambig','sku':target['sku'],'grade':target['grade'],'price_credits':target['preferred_price']};other_item={'group_id':'other','sku':other['sku'],'grade':other['grade'],'price_credits':other['price_credits']}
  outputs=[]
  for reverse in (False,True):
   s=deepcopy(stock_original);reserved=deepcopy(target);reserved['stock_status']='reserved_pending';s['rows'].append(reserved)
   if reverse:s['rows'].reverse()
   root,d,s,h=stage('mixed-'+str(reverse),stock=s,raw=source_raw);r=invoke(root,{'op':'prepare'});assert r['status']=='ready' and r['coverage']['source_units']==142 and r['coverage']['available_units']==141
   assert not any((row[0].upper(),row[1])==ambiguous_pair for row in r['rows'])
   assert render(root,h,[ambiguous_item])['status']=='unavailable'
   assert render(root,h,[other_item])['status']=='rendered'
   assert render(root,h,[])['status']=='rendered'
   outputs.append(r)
  assert outputs[0]==outputs[1],'mixed_state_order_changed_prepare'
 case('different_valid_states_exclude_only_pair_both_orders',mixed)

 def rebind():
  root,d,s,h=stage('rebind',raw=source_raw);r=invoke(root,{'op':'prepare'});item=refs(r)[0];row=next(x for x in s['rows'] if x['sku']==item['sku'] and x['grade']==item['grade']);row['stock_status']='reserved_pending';p=root/'host_inputs/stock-state.json';p.chmod(0o600);save(p,s);assert render(root,h,[item])['status']=='unavailable'
  p=root/'host_inputs/customer_offer_context.json';p.chmod(0o600);d['shop']=d['shop']+'-changed';save(p,d);assert render(root,h,[item])['status']=='unavailable'
 case('prepare_render_rebinding_closed',rebind)
 def unknown():
  d=deepcopy(original);s=deepcopy(stock_original);u=d['units'][0];u['expires_at']=None;row=next(r for r in s['rows'] if r['sku']==u['sku'] and r['grade']==u['grade']);row['expires_at']=None;root,d,s,h=stage('unknown',doc=d,stock=s);r=invoke(root,{'op':'prepare','groups':[{'id':'minimum','skus':[u['sku']],'min_remaining_seconds':1,'attributes':{'pack_count':12}}]});g=r['groups'][0];assert g['matched_row_indices']==[] and g['fully_checked'] is False and g['unknown_constraints']==['pack_count'];t=render(root,h,[{'group_id':'g','sku':u['sku'],'grade':u['grade'],'price_credits':u['price_credits']}]);assert t['status']=='rendered' and t['products'][0]['remaining_seconds'] is None and t['products'][0]['expires_at'] is None
 case('unknown_expiry_pack_not_claimed_checked',unknown)
 def atomic():
  root,d,s,h=stage('atomic',raw=source_raw);current=os.getcwd();os.chdir(root)
  try:
   ns={'__file__':str(root/'tools/catalogue_hierarchy/logic.py'),'__name__':'_exact_guard_atomic'};exec(compile(exact['logic.py'],ns['__file__'],'exec'),ns);ns['time']=SimpleNamespace(time=lambda:clock);reader=ns['read_inputs'];counter=[0]
   def changed():
    value=reader();counter[0]+=1
    if counter[0]==1:
     q=root/'host_inputs/stock-state.json';q.chmod(0o600);s['rows'][0]['stock_status']='reserved_pending';save(q,s)
    return value
   ns['read_inputs']=changed;r=ns['run']({'op':'render','snapshot_sha256':h,'items':[]},object());assert r['status']=='unavailable' and r['reason']=='stale_snapshot' and counter[0]>=2
  finally:os.chdir(current)
 case('midcall_oracle_change_atomic_failclosed',atomic)
 def endtime():
  root,d,s,h=stage('time-end',raw=source_raw);current=os.getcwd();os.chdir(root)
  try:
   ns={'__file__':str(root/'tools/catalogue_hierarchy/logic.py'),'__name__':'_exact_guard_clock'};exec(compile(exact['logic.py'],ns['__file__'],'exec'),ns);clockseq=iter([clock,d['valid_until']]);ns['time']=SimpleNamespace(time=lambda:next(clockseq));r=ns['run']({'op':'render','snapshot_sha256':h,'items':[]},object());assert r['status']=='unavailable' and r['reason']=='stale_snapshot'
  finally:os.chdir(current)
 case('final_TTL_check_including_empty',endtime)
 final={'schema':'r4-hierarchy4-independent-kernel-guards.v1','tests':results,'passed':all(r['passed'] for r in results),'test_groups':len(results),'source_pins':expected,'full_frozen_source_rows':142,'clock':clock,'fixed_clock_kernel_not_ordinarySDK':True,'no_kit_testing_flag_set':True,'NoWallet_kernel_context':True,'actual_Model_API_POST_payment_production_changes':0,'source_bytes_after_same':all((a.source/k).read_bytes()==b for k,b in exact.items())};save(out/'SUMMARY-SAFE.json',final);print(json.dumps({'groups':len(results),'passed':sum(r['passed'] for r in results),'failed':[r['name'] for r in results if not r['passed']],'actual_API_Model_calls':0,'summary':str(out/'SUMMARY-SAFE.json')}));return 0 if final['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
