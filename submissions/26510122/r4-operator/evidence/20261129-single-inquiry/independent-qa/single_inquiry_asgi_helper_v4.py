"""Official SDK ASGI, rebased full public source, captured completion stubs only."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
from uuid import uuid4
import importlib.util,json,time,os

def digest(b):return sha256(b).hexdigest()
def encode(x):return (json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def fixed(p,raw):
 p.parent.mkdir(parents=True,mode=0o700,exist_ok=True);p.write_bytes(raw);p.chmod(0o400)
def captured(folder,case):
 d=json.loads((folder/case/'inference-0-output-private.json').read_bytes());return d['result']
def rebase(fixture):
 source=json.loads((fixture/'customer_offer_context.json').read_bytes());stock=json.loads((fixture/'stock-state.json').read_bytes());old_hash=digest((fixture/'customer_offer_context.json').read_bytes());assert stock['snapshot']==old_hash
 old_asof=source['observed_at'];new_asof=int(time.time())-1;delta=new_asof-old_asof
 source['observed_at']+=delta;source['valid_until']+=delta
 for u in source['units']:
  if u['expires_at'] is not None:u['expires_at']+=delta
 raw=encode(source);stock['snapshot']=digest(raw);stock['observed_at']+=delta;stock['valid_until']+=delta
 for r in stock['rows']:
  if r['expires_at'] is not None:r['expires_at']+=delta
 return raw,source,encode(stock),stock,{'old_raw_sha256':old_hash,'new_raw_sha256':digest(raw),'all_source_rows':len(source['units']),'all_stock_rows':len(stock['rows']),'delta_seconds':delta,'source_fields_changed_only_observed_valid_expiry_and_stock_snapshot':True,'SDK_wall_clock_unchanged':True,'historical_or_originalclock_replay':False}
def task_body(response):
 body=response.json();result=body.get('result',{});task=result.get('task',result)
 reply=''.join(p['text'] for p in task.get('status',{}).get('message',{}).get('parts',[]) if isinstance(p,dict) and isinstance(p.get('text'),str))
 data=[p['data'] for a in task.get('artifacts',[]) for p in a.get('parts',[]) if isinstance(p,dict) and isinstance(p.get('data'),dict)]
 return body,task,reply,data
def public_reply_rows(trace_root):
 rows=[]
 for name in ['.kit/decision-trace-private.jsonl','.kit/decision-trace-review.jsonl']:
  p=trace_root/name
  if p.exists():
   for line in p.read_text().splitlines():
    try:r=json.loads(line)
    except ValueError:continue
    if r.get('role')=='customer_received':rows.append(r['payload'])
 return rows

def run_case(env,case_id,*,scenario='original'):
 op,out,fixture=env.operator,env.output/(case_id+'-'+scenario),env.fixture;out.mkdir(mode=0o700)
 for n in ['logs','.kit','scratch','tools','host_inputs','gate']:(out/n).mkdir(mode=0o700)
 build,runtime,front,runner,edge,config=env.components
 import agent_kit as official
 import dispatcher
 from starlette.testclient import TestClient
 raw,document,stockraw,stockdoc,clockmeta=rebase(fixture)
 fixed(out/'host_inputs/customer_offer_context.json',raw);fixed(out/'host_inputs/stock-state.json',stockraw)
 base={'outcome':'context','inventory':[{'sku':u['sku'],'name':dispatcher.public_product_name(u['name']),'grade':u['grade'],'category':None,'reference_price':u['price_credits'],'min_base':u['price_credits'],'preferred_price':u['price_credits'],'stock_status':'available','available':True,'wait_eligible':False} for u in document['units'][:30]],'verified_account':False,'redeemable_mileage':0,'preferences':[],'wait':None,'wait_discount':0,'prior_offer':None,'transfer_reference_present':False}
 fixed(out/'agent.json',encode({'llm':{'base':'market'},'goal':'isolated captured-stub SDK replay, no actual inference'}));fixed(out/'host_inputs/broker_context_base.json',encode(base))
 origins={n:op.parent/'round-4/tools'/n for n in ['a2a_info','shop_info','publish_shop_info']}
 if (runtime/'forum_marketing').is_dir():origins['forum_marketing']=runtime/'forum_marketing'
 for name,origin in origins.items():
  receipt=json.loads((origin/'forge.json').read_bytes())
  for leaf in ['logic.py','test.py','permission.yml','forge.json']:
   b=(origin/leaf).read_bytes();assert leaf=='forge.json' or digest(b)==receipt['sha256'][leaf];fixed(out/'tools'/name/leaf,b)
 worker=module('single_qa_worker_'+case_id,runtime/'bounded_public_catalogue_host.py');protocol=module('single_qa_protocol_'+case_id,runtime/'public_catalogue_protocol.py');request=module('single_qa_request_'+case_id,runtime/'public_catalogue_request_host.py');composition=module('single_qa_composition_'+case_id,runtime/'public_catalogue_composition_candidate.py');transport=module('single_qa_hierarchy_transport_'+case_id,runtime/'public_alternatives_host.py');single=module('single_qa_host_'+case_id,runtime/'single_inquiry_host.py')
 leaves=['logic.py','test.py','permission.yml','forge.json'];pins={n:digest((runtime/'catalogue'/n).read_bytes()) for n in leaves};sempins={n:digest((runtime/'semantic'/n).read_bytes()) for n in leaves}
 hierarchy_pins={n:digest((env.native/n).read_bytes()) for n in leaves};assert hierarchy_pins==env.native_pins
 native=worker.BoundedPublicCatalogue(runtime/'catalogue',op/'kit',out/'scratch',pins,semantic_source=runtime/'semantic',semantic_pins=sempins)
 hierarchy=transport.BoundedAlternatives(runtime/'catalogue',pins,env.native,hierarchy_pins,op/'kit',out/'scratch',tool='catalogue_hierarchy');hierarchy.verify(official)
 native_results=[];hierarchy_results=[];host_results=[];legacy=[];model_inputs=[];decision_stub_calls=[];phases=[];assembled={};supplies=[]
 def supplier():
  supplies.append(True);assert (out/'host_inputs/customer_offer_context.json').read_bytes()==raw;return raw,deepcopy(document)
 def invoke(**kw):
  assert kw['snapshot']==raw;r=native(**kw);native_results.append((deepcopy(kw['args']),deepcopy(r)));return r
 def invoke_hierarchy(**kw):
  assert kw['snapshot']==raw and kw['stock']==stockraw;r=hierarchy(**kw);hierarchy_results.append((deepcopy(kw['args']),deepcopy(r)));return r
 def factory(execute):
  scope=request.ScopedPublicCatalogue(supplier,invoke,protocol.CatalogueProtocol(lambda text:assembled['app'].loaded_broker.mask(text)),composition.SEARCH_INSTRUCTION,stock_state_supplier=lambda a,b:deepcopy(stockdoc['rows']))
  use_decisions=scenario=='original' and case_id!='case-3' and isinstance(first_capture,dict) and 'groups' not in first_capture
  class CapturedDecisions:
   def evaluate(self,evidence,questions,**kwargs):
    decision_stub_calls.append(True)
    assert {q['name'] for q in questions}==set(first_capture),'captured_Decisions_question_set_changed'
    model_inputs.append([{'role':'user','content':json.dumps({'evidence':evidence,'questions':questions},ensure_ascii=False)}])
    return deepcopy(first_capture)
  underlying=single.ScopedSingleInquiry(scope,invoke_hierarchy,out/'host_inputs/stock-state.json',provider='decisions' if use_decisions else 'classroom',api_key='synthetic-captured-stub-no-auth',decisions_client=CapturedDecisions() if use_decisions else None)
  class Capture:
   def answer(self,*args,**kwargs):
    result=underlying.answer(*args,**kwargs);host_results.append(deepcopy(result));return result
  scope.single_inquiry=Capture();return scope
 def toolbox_factory(parent,isolated,ctx):
  assert Path(isolated)==out and ctx['tokens']=={} and ctx['addresses']=={}
  class Box(parent):
   def decision_tool(self,args):
    legacy.append(deepcopy(args))
    if args.get('action')!='context':raise AssertionError('financial_executor_forbidden')
    return deepcopy(base)
  return Box(out,ctx)
 original=json.loads((fixture/'cases-private.json').read_bytes())['cases'];text=next(c['text'] for c in original if c['case_id']==case_id)
 first_capture=captured(env.old_captured if case_id=='case-3' else env.new_captured,case_id)
 email='synthetic-user@example.invalid';focus=None
 if scenario in ['reference','exact']:
  focus=next(u for u in document['units'] if '장갑' in u['name']);text='장갑 재고와 가격 알려주세요' if scenario=='reference' else focus['sku']+' 재고와 가격 알려주세요'
 elif scenario=='mask':text='우유 재고와 가격 문의입니다. 이메일 '+email+' 입니다.'
 class Stub:
  calls=0
  def run_once(self,callback,*,timeout):
   self.calls+=1;return callback(timeout)
  def complete(self,messages,**kwargs):
   self.calls+=1;model_inputs.append(deepcopy(messages))
   if scenario=='mask':
    assert all(email not in m['content'] for m in messages),'unmasked_email_reached_Model_stub'
    return json.dumps({'action':'respond','args':{'text':'현재 공개 상품 정보를 확인하지 못했습니다.'}})
   if scenario in ['reference','exact']:
    if self.calls>1:return json.dumps({'action':'quote_and_send','args':{'sku':focus['sku'],'proposed_price':focus['price_credits']}})
    evidence=json.loads(messages[-1]['content']);rows=evidence['rows'];chosen=next(r for r in rows if r[0]==focus['sku'] and r[1]==focus['grade']);span='장갑' if scenario=='reference' else focus['sku']
    return json.dumps({'groups':[{'source_span':span,'category_id':chosen[3],'selected':[{'sku':chosen[0],'grade':chosen[1],'price_credits':chosen[4]}],'status':'candidates','unverified_conditions':[]}]},ensure_ascii=False)
   return first_capture if isinstance(first_capture,str) else json.dumps(first_capture,ensure_ascii=False)
 stub=Stub()
 class NoWallet:
  def grant(self,*a,**k):raise PermissionError('NoWallet')
 admission=module('single_qa_admission_'+case_id,front/'admission_gate.py').AdmissionGate(out/'gate/admission.json',owner=os.getuid());admission.initialize_closed();ctx={'name':'outseop-r4','market':'https://market.ourolabs.ai','shop_url':'https://synthetic-local-only.invalid','tokens':{},'addresses':{},'signer':NoWallet()};official.mk.LOG_FILE=out/'logs/SDK-private.log'
 async def forbidden_old(scope,body):raise AssertionError('no_old_network_proxy')
 app=runner.assemble(official,op,runtime,build['runtime_manifest_sha256'],ctx,stub,trace=out/'logs/front-private.jsonl',old_request=forbidden_old,options_override={'catalogue_source_factory':factory,'public_phase_report':phases.append},toolbox_factory=toolbox_factory,_front=edge,admission=admission,config=config,isolated_root=out,host_state_db=out/'tasks.sqlite3',persistent_engine=True);assembled['app']=app;app.host_state_db.set_maintenance(False)
 def payload(question,task=None):
  message={'messageId':uuid4().hex,'role':'ROLE_USER','parts':[{'text':question}],'metadata':{'from':'synthetic-unverified-guest'}}
  if task:
   message['taskId']=task['id']
   if task.get('contextId'):message['contextId']=task['contextId']
  return {'jsonrpc':'2.0','id':uuid4().hex,'method':'SendMessage','params':{'message':message}}
 t=time.monotonic();wall_start=time.time()
 with TestClient(app,base_url=ctx['shop_url']) as client:
  response=client.post('/',headers={'A2A-Version':'1.0'},json=payload(text));body,task,reply,data=task_body(response)
  first_data=deepcopy(data);first_state=task.get('status',{}).get('state');assert response.status_code==200,'SDK_http_not_200'
  followup=None
  if scenario=='reference':
   second=client.post('/',headers={'A2A-Version':'1.0'},json=payload('그거 살게요',task));b2,t2,r2,d2=task_body(second);assert second.status_code==200,'followup_http_not_200';assert not any('checkout_jwt' in d for d in d2),'reference_escalated_to_checkout';followup={'body':b2,'reply':r2,'data':d2}
 elapsed=time.monotonic()-t
 fixed(out/'logs/RAW-private.json',encode({'SDK':body,'followup':followup,'native':native_results,'hierarchy':hierarchy_results,'host':host_results,'Model_inputs':model_inputs,'phases':phases}))
 received=public_reply_rows(out);assert received,'customer_received_missing';first_received=next(r for r in received if r.get('reply')==reply);expected_data=first_received.get('data',{});expected=[d for d in data if d==expected_data]
 assert not expected_data or expected,'artifact_data_not_exact_customer_received'
 assert all(a.get('action')=='context' for a in legacy),'financial_executor_attempt'
 single_expected=scenario in ['reference','exact'] or scenario=='original' and case_id!='case-3'
 if single_expected:
  assert len(host_results)==1,'single_host_result_count';assert reply==host_results[0]['reply'],'SDK_text_not_exact_host';assert first_received.get('state')=='input_required','customer_received_state';assert expected_data.get('payment_request')=={'status':'not_issued'},'not_issued_metadata_missing';assert not expected_data.get('conditions_verified',True),'conditions_inferred_verified';assert any(d.get('payment_request')=={'status':'not_issued'} for d in data),'SDK_artifact_not_issued_missing'
  if scenario=='reference':assert expected_data.get('reference_only') is True and expected_data.get('public_context_retained') is False,'reference_saved_as_purchase_target'
  if scenario=='exact':assert expected_data.get('reference_only') is False and expected_data.get('public_context_retained') is True,'literal_target_not_retained'
 else:assert not hierarchy_results,'protected_or_masked_used_single_hierarchy'
 provider_stub_calls=stub.calls+len(decision_stub_calls)
 assert provider_stub_calls==(2 if scenario=='reference' else 1),'unexpected_Model_stub_budget'
 prepared=[r for a,r in hierarchy_results if a.get('op')=='prepare'];assert all(r['coverage']['source_units']==len(document['units']) and r['coverage']['complete'] is True and r['coverage']['omitted']==0 for r in prepared),'whole_source_coverage_lost'
 products=host_results[0].get('products',[]) if host_results else []
 grounded=True;grounded_fields=[];wall_end=time.time()
 for p in products:
  rows=[u for u in document['units'] if u['sku'].upper()==p['sku'].upper() and u['grade']==p['grade'] and u['price_credits']==p['price_credits'] and u['state']=='available' and (u['expires_at'] is None or u['expires_at']>wall_end)]
  stamps=[u['expires_at'] for u in rows];expected_expiry=min(stamps) if stamps and all(v is not None for v in stamps) else None
  fields={'name':bool(rows) and all(u['name']==p.get('name') for u in rows),'grade_price':bool(rows),'expiry':bool(rows) and p.get('expires_at')==expected_expiry,'category_path':bool(rows) and all(u['category_path']==p.get('category_path') for u in rows),'available_units':p.get('available_units')==len(rows)}
  remaining=p.get('remaining_seconds')
  fields['remaining_seconds']=(remaining is None if expected_expiry is None else type(remaining) is int and int(expected_expiry-wall_end)-1<=remaining<=int(expected_expiry-wall_start)+1)
  grounded_fields.append(fields);grounded=grounded and all(fields.values())
 assert grounded,'native_product_fields_not_frozen_source'
 safe={'case_id':case_id,'scenario':scenario,'http_status':response.status_code,'source_rows':len(document['units']),'stock_rows':len(stockdoc['rows']),'source_truncated':False,'clock':clockmeta,'SDK_clock_injected':False,'native_mode':'ordinary Toolbox.run call; testing flag unmodified','Model_mode':'captured actual class completion or Decisions answer mapping fixed stub; synthetic extras deterministic stub','actual_Model_API_calls':0,'stub_calls':provider_stub_calls,'class_completion_stub_calls':stub.calls,'Decisions_evaluate_stub_calls':len(decision_stub_calls),'single_hierarchy_calls':len(hierarchy_results),'captured_original_text_unchanged':scenario=='original','final_reply_sha256':digest(reply.encode()),'final_reply_characters':len(reply),'final_text_exact_host_and_customer_received':bool(single_expected),'customer_received_and_artifact_data_exact':True,'payment_request_not_issued':expected_data.get('payment_request')=={'status':'not_issued'},'protected_route_metadata_not_fabricated':not single_expected,'native_products_grounded':grounded,'field_grounding':grounded_fields,'native_selected_count':len(products),'financial_executor_attempts':sum(a.get('action')!='context' for a in legacy),'NoWallet':True,'tool_tokens':0,'tool_addresses':0,'persistent_state_inside_fixture':Path(app.host_state_db.path)==out/'tasks.sqlite3','elapsed_seconds':elapsed,'reference_followup_no_checkout':scenario=='reference','inference_semantics_validated':False}
 fixed(out/'logs/RAW-private.json',encode({'SDK':body,'followup':followup,'native':native_results,'hierarchy':hierarchy_results,'host':host_results,'Model_inputs':model_inputs,'phases':phases}));fixed(out/'SAFE.json',encode(safe));return safe
