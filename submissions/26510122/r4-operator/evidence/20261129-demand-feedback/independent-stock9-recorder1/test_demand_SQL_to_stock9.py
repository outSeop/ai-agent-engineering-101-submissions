"""Ordinary genuine recorder SDK -> actual SQLite summary -> real stock8 kernel9.
No Model, API, production source execution, payment or production DB access.
"""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import argparse,contextlib,json,os,sys,time,traceback

def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def write(p,x):p.parent.mkdir(parents=True,mode=0o700,exist_ok=True);p.write_text(enc(x));p.chmod(0o400)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--operator',type=Path,required=True);ap.add_argument('--recorder',type=Path,required=True);ap.add_argument('--stock',type=Path,required=True);ap.add_argument('--catalogue',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();op=a.operator.resolve(strict=True);out=a.output.absolute();assert not out.exists() and '..' not in out.parts;out.parent.resolve(strict=True).relative_to(op/'runtime');out.mkdir(mode=0o700)
 for n in ['tools/customer_demand','state/r4-demand','host_inputs','logs']:(out/n).mkdir(parents=True,mode=0o700)
 recorderpins={n:sha256((a.recorder/n).read_bytes()).hexdigest() for n in ['logic.py','test.py','permission.yml','forge.json']};assert recorderpins['logic.py']=='7013cc5cf4cacf39bb1b612f89d1a435693a4a435adf5142afa8758e663b2e3a'
 receipt=json.loads((a.recorder/'forge.json').read_bytes());assert receipt['sha256']=={k:v for k,v in recorderpins.items() if k!='forge.json'}
 for n in recorderpins:(out/'tools/customer_demand'/n).write_bytes((a.recorder/n).read_bytes())
 stockraw=(a.stock/'logic.py').read_bytes();assert sha256(stockraw).hexdigest()=='ef417a1b13d45e336ec4a67d912ee17218a73afb040f20a32615d635fa956cbd'
 stock={'__name__':'_coupling_stock9','__file__':str(a.stock/'logic.py')};exec(compile(stockraw,stock['__file__'],'exec'),stock)
 recorder={'__name__':'_pure_label_check'};exec(compile((a.recorder/'logic.py').read_bytes(),'<exact recorder pure validation>','exec'),recorder)
 code=op.parent/'round-4/codex-r4';sys.path[:0]=[str(op/'kit'),str(code)];import agent_kit as official;from test_procurement import StockFixture
 class NoWallet:
  def grant(self,name,permission,timeout):
   assert not any(permission.get(k) for k in ['wallet','identity','network','exec','handles','pay_limit']),'unexpected_recorder_capability'
   assert permission.get('write')==['state/r4-demand/customer-demand.sqlite3'];return None
 ctx={'name':'synthetic-demand-qa','market':'https://example.invalid','tokens':{},'addresses':{},'signer':NoWallet()};official.mk.LOG_FILE=out/'logs/SDK-private.log';box=official.Toolbox(out,ctx);calls=[]
 def sdk(args):
  with open(out/'logs/SDK-console-private.log','a') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):r=box.run('customer_demand','call',args)
  calls.append({'op':args['op'],'envelope_ok':r.get('ok')});assert r.get('ok') is True,'ordinary_SDK_envelope_failed';return r['result']
 sourceparent=(op.parent/'round-4/tools/stock_procurement/logic.py').read_bytes();assert sha256(sourceparent).hexdigest()==stock['PARENT_SHA'];(out/'host_inputs/legacy-stock8.py').write_bytes(sourceparent);(out/'codex-r4').symlink_to(code,target_is_directory=True);cwd=os.getcwd();os.chdir(out)
 try:parent=stock['_load_parent']()
 finally:os.chdir(cwd)
 catalog={r['sku']:r for r in json.loads(a.catalogue.read_bytes())};assert len(catalog)==5629
 froot=out/'financial-fixture';froot.mkdir(mode=0o700);f=StockFixture(froot);f.now=time.time();f.start=f.now+90;f.end=f.start+180;f.catalog=list(catalog.values());db=parent['ledger'](f.kit.address('shop').lower(),f.db_path)
 with f.patches():market=parent['Market'](f.kit);inv=market.snapshot();chain=market.chain();limits=parent['capacity'](db,inv,f.now,chain);base=parent['candidates'](db,inv,catalog,chain,limits,f.now)
 oldkeys={r['sku'] for r in base};old192=set(sorted(catalog,key=lambda sku:sha256(f'{int(f.now)//1200}/{sku}'.encode()).digest())[:192]);chosen=None
 for sku,item in catalog.items():
  name=item.get('name')
  if sku in old192 or sku in oldkeys or item.get('kind')!='goods' or not isinstance(name,str) or recorder['safe_label'](name,2,80) is None:continue
  with f.patches():positive=parent['candidates'](db,inv,{sku:item},chain,limits,f.now)
  if positive:chosen=item;break
 assert chosen,'no_eligible_named_positive_fixture'
 def record(event,text,products,outcome='no_match'):
  return {'op':'record','source':'external_completed','event_ref':sha256(event.encode()).hexdigest(),'question_hash':sha256(text.encode()).hexdigest(),'observed_at':time.time()-1,'source_text':text,'interpretation':{'intent':'inquiry','groups':[{'relation':'any_of','items':[{'product_phrase':q,'canonical':q,'queries':[q]} for q in products]}],'constraints':[]},'outcome':outcome}
 dog=record('synthetic-dogpads','강아지 사료나 배변패드 재고와 가격을 문의합니다. 서명 결제서는 나중에 확인하겠습니다.',['강아지 사료','배변패드']);result=sdk(dog);assert result=={'status':'recorded','groups':1,'options':2};assert sdk(dog)['status']=='duplicate';s=sdk({'op':'summary'})['summary'];one=s['windows']['1h'];assert one['request_events']==1 and one['distinct_questions']==1 and len(one['top_products'])==2 and s['unique_people'] is None and len(s['trial_terms'])==2
 summary_path=out/'host_inputs/customer-demand-summary.json';write(summary_path,s)
 def stock_candidates(summary,finance=None):
  if summary_path.exists():summary_path.chmod(0o600)
  write(summary_path,summary);now=summary['observed_at']+.01
  with f.patches():return stock['_prioritize'](parent['candidates'],lambda:json.loads(summary_path.read_bytes()))(db,inv,catalog,chain,finance or limits,now)
 # Only the trusted/native summary is bridged; no confidence rows are invented.
 nomatch=stock_candidates(s);assert len(nomatch)<=24 and {r['sku'] for r in nomatch}==oldkeys,'dogpads_changed_base_pool_unexpectedly'
 assert sdk({'op':'exclude','source':'trusted_health_registry','event_refs':[dog['event_ref']]})['excluded']==1
 excluded=sdk({'op':'summary'})['summary'];assert excluded['windows']['1h']['request_events']==0 and excluded['trial_terms']==[]
 name=chosen['name'];text=name+' 재고 가격 문의입니다. 서명 결제 요청은 아직 아닙니다. synthetic-user@example.invalid';pos=record('synthetic-positive',text,[name]);assert sdk(pos)['status']=='recorded';positive_summary=sdk({'op':'summary'})['summary'];assert positive_summary['windows']['1h']['request_events']==1 and len(positive_summary['trial_terms'])==1
 positive_pool=stock_candidates(positive_summary);picks=[r for r in positive_pool if r['sku']==chosen['sku']];assert picks and len(positive_pool)<=24 and chosen['sku'] not in oldkeys and chosen['sku'] not in old192 and all(x['qty']==1 for r in picks for x in r['options'])
 zero=dict(limits,spend_room=0);assert stock_candidates(positive_summary,zero)==[]
 path=out/'state/r4-demand/customer-demand.sqlite3';import sqlite3
 with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as demand:
  counts={t:demand.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['events','demand_groups','options','exclusions']};dump='\n'.join(demand.iterdump());assert 'synthetic-user@example.invalid' not in dump and dog['source_text'] not in dump and text not in dump;assert counts=={'events':2,'demand_groups':2,'options':3,'exclusions':1}
 # A second late exclusion removes future trial priority without deleting history.
 assert sdk({'op':'exclude','source':'trusted_health_registry','event_refs':[pos['event_ref']]})['excluded']==1
 final_summary=sdk({'op':'summary'})['summary'];assert final_summary['windows']['1h']['request_events']==0 and final_summary['trial_terms']==[]
 final={'schema':'r4-genuine-recorder-SQL-stock9-independent.v1','passed':True,'recording_ordinarySDK_call_testing_flag_unmodified':True,'recording_NoWallet_tool_auth_empty':True,'real_SQL_schema_created_by_genuine_tool':True,'anyof_one_event_two_options':True,'exact_event_replay_no_doublecount':True,'late_trusted_exclusion_used_exact_event_ref_no_rehash':True,'actual_SQL_summary_to_stock9_real_parent8_kernel':True,'dogfood_pads_fullqueries_no_false_priority':True,'positive_real_catalogue_outside_original192_and24_enters_new24_qty1':True,'finance0_still_rejects':True,'stock9_mode':'exact wrapper + original8 real candidates kernel, not ordinary SDK financial call','uniquepeople_inference':None,'raw_source_text_PII_not_in_SQL':True,'physical_SQL_rows_after_first_exclusion':counts,'SDK_calls':calls,'actual_Model_API_payment_production_DB_changes':0,'dated_catalogue_rows':5629,'catalogue_sha256':sha256(a.catalogue.read_bytes()).hexdigest(),'recorder_source_pins':recorderpins,'stock9_logic_sha256':sha256(stockraw).hexdigest(),'original_parent8_sha256':stock['PARENT_SHA']}
 db.close();write(out/'SUMMARY-SAFE.json',final);print(json.dumps({'passed':True,'SDK_calls':len(calls),'real_SQL_records':2,'ordinarySDK_recorder':True,'stock9_parent8_kernel':True,'actual_API_Model_calls':0,'summary':str(out/'SUMMARY-SAFE.json')}))
if __name__=='__main__':main()
