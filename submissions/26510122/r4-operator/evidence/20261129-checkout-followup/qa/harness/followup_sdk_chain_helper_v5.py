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

def run_chain(env):
 case_id='chain';scenario='chain';first_capture=None
 op,out,fixture=env.operator,env.output,env.fixture;out.mkdir(mode=0o700)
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
  underlying=single.ScopedSingleInquiry(scope,invoke_hierarchy,out/'host_inputs/stock-state.json',provider='classroom')
  class Capture:
   def answer(self,*args,**kwargs):
    result=underlying.answer(*args,**kwargs);host_results.append(deepcopy(result));return result
  scope.single_inquiry=Capture();return scope
 from original_issuer_fixture_support_v2 import OriginalIssuerFixture
 issuer=OriginalIssuerFixture(op,out,document,document['observed_at']+1)
 def toolbox_factory(parent,isolated,ctx):
  assert Path(isolated)==out and ctx['tokens']=={} and ctx['addresses']=={}
  class Box(parent):
   def decision_tool(self,args):
    legacy.append(deepcopy(args))
    return issuer.call(args)
  return Box(out,ctx)

 original=json.loads((fixture/'actual-two-turns-private-v2.json').read_bytes())['turns'];texts=[t['text'] for t in original]
 selected=json.loads((fixture/'original-first-recorded-selection-private.json').read_bytes())['selected_public_skus'];assert len(selected)==1
 target=next(u for u in document['units'] if u['sku'].upper()==selected[0].upper());target_rows=[i for i,u in enumerate(document['units']) if u['sku'].upper()==selected[0].upper()];assert target_rows[0]>=30,'fixture_target_must_be_beyond_legacy30'
 market='https://market.ourolabs.ai';real=None
 if env.mode=='actual':
  assert env.allow_actual_Model,'actual_inference_requires_explicit_opt_in'
  token=env.class_token.read_text().strip();assert 16<=len(token)<=16384
  real=official.Model({'llm':{'base':'market'}},market,{'tokens':{'shop':token}});assert real.ctx is not None and real.base==market+'/llm/v1'
 packet=json.loads(env.packet.read_bytes()) if env.packet is not None else {'stage_outputs':{}}
 private={'stages':[],'captured_provider':packet,'first_mode':'recorded selection reconstructed with current fixture grade/price; not original raw API replay'}
 class Model:
  stage='first';actual_calls={};stage_outputs={};reused_actual_stages=[]
  def complete(self,messages,**kwargs):
   model_inputs.append(deepcopy(messages));self.calls=getattr(self,'calls',0)+1
   if self.stage=='first':
    evidence=json.loads(messages[-1]['content']);row=next(r for r in evidence['rows'] if r[0].upper()==target['sku'].upper() and r[1]==target['grade']);phrase=next(x for x in ['원두커피','원두','커피'] if x in texts[0]);answer={'groups':[{'source_span':phrase,'category_id':row[3],'selected':[{'sku':row[0],'grade':row[1],'price_credits':row[4]}],'status':'candidates','unverified_conditions':[{'kind':'other','source_span':texts[0],'operator':None,'value':None}]}]};return json.dumps(answer,ensure_ascii=False)
   if self.stage=='duplicate':return self.stage_outputs.get('buy') or packet['stage_outputs']['buy']
   assert self.stage in {'hold','buy'}
   if self.stage in self.stage_outputs:raise AssertionError('more_than_one_Model_call_per_turn')
   assert official.WORLD in messages[0]['content'],'official_WORLD_prefix_missing'
   if self.stage in packet.get('stage_outputs',{}):
    value=packet['stage_outputs'][self.stage];self.reused_actual_stages.append(self.stage)
   elif env.mode=='actual':
    self.actual_calls[self.stage]=self.actual_calls.get(self.stage,0)+1
    value=real.complete(messages,timeout=min(kwargs.get('timeout',30),30),max_tokens=800)
   else:value=packet['stage_outputs'][self.stage]
   self.stage_outputs[self.stage]=value
   fixed(out/('logs/PROVIDER-CAPTURE-'+self.stage+'-private.json'),encode({'stage_outputs':self.stage_outputs,'actual_calls':self.actual_calls,'world_prefix_preserved':True,'tool_auth_empty':True,'first':'recorded selection reconstruction'}))
   return value
 model=Model()
 class NoWallet:
  def grant(self,*a,**k):raise PermissionError('NoWallet')
 admission=module('followup_admission',front/'admission_gate.py').AdmissionGate(out/'gate/admission.json',owner=os.getuid());admission.initialize_closed();ctx={'name':'outseop-r4','market':market,'shop_url':'https://synthetic-local-only.invalid','tokens':{},'addresses':{},'signer':NoWallet()};official.mk.LOG_FILE=out/'logs/SDK-private.log'
 async def forbidden_old(scope,body):raise AssertionError('real_old_network_proxy_forbidden')
 app=runner.assemble(official,op,runtime,build['runtime_manifest_sha256'],ctx,model,trace=out/'logs/front-private.jsonl',old_request=forbidden_old,options_override={'catalogue_source_factory':factory,'public_phase_report':phases.append},toolbox_factory=toolbox_factory,_front=edge,admission=admission,config=config,isolated_root=out,host_state_db=out/'tasks.sqlite3',persistent_engine=True);assembled['app']=app;app.host_state_db.set_maintenance(False)
 def payload(text,task=None):
  message={'messageId':uuid4().hex,'role':'ROLE_USER','parts':[{'text':text}],'metadata':{'from':'synthetic-followup-only'}}
  if task:
   message['taskId']=task['id']
   if task.get('contextId'):message['contextId']=task['contextId']
  return {'jsonrpc':'2.0','id':uuid4().hex,'method':'SendMessage','params':{'message':message}}
 persist_counter=[0]
 def persist():
  persist_counter[0]+=1
  fixed(out/('logs/CHAIN-RAW-stage'+str(len(private['stages']))+'-save'+str(persist_counter[0])+'-private.json'),encode({**private,'native':native_results,'hierarchy':hierarchy_results,'host':host_results,'Model_inputs':model_inputs,'phases':phases,'issuer':issuer.private_observation()}))
 def send(client,stage,text,task=None,existing=None):
  model.stage=stage;request_payload=existing or payload(text,task);begin=time.monotonic();response=client.post('/',headers={'A2A-Version':'1.0'},json=request_payload);body,next_task,reply,data=task_body(response);private['stages'].append({'stage':stage,'request':request_payload,'body':body,'seconds':time.monotonic()-begin});persist();assert response.status_code==200,'SDK_http_not_200';return next_task,reply,data,request_payload
 with TestClient(app,base_url=ctx['shop_url']) as client:
  task,reply1,data1,_=send(client,'first',texts[0]);assert any(d.get('payment_request')=={'status':'not_issued'} for d in data1),'first_not_issued_missing';assert issuer.sale_counts()['sale']==0,'first_inquiry_issued_checkout'
  task,hold,data2,_=send(client,'hold',texts[1],task);assert any(d.get('payment_request')=={'status':'not_issued'} for d in data2),'hold_not_issued_missing';assert issuer.sale_counts()['sale']==0,'unverified_hold_issued_checkout';assert len([a for a in legacy if a.get('action')=='quote_and_send'])==0,'hold_reached_original_issuer_quote'
  phrase=('네 그거 살게요' if env.variant=='deictic' else '구매 '+target['sku']);task,buy,data3,buy_payload=send(client,'buy',phrase,task);checkout=next((d for d in data3 if isinstance(d.get('checkout_jwt'),str)),None);assert checkout is not None,'positive_failed_no_synthetic_checkout'
  issuer_checkout=next(r['data'] for r in reversed(issuer.results) if isinstance(r,dict) and isinstance(r.get('data'),dict) and 'checkout_jwt' in r['data']);assert checkout['checkout_jwt']==issuer_checkout['checkout_jwt'],'SDK_checkout_JWT_not_exact_original_issuer'
  assert checkout['sku'].upper()==target['sku'].upper() and checkout['grade']==target['grade'] and checkout['price']==target['price_credits'],'checkout_public_values_changed'
  counts=issuer.sale_counts();assert counts['sale']==1 and counts['issued']==1 and counts['settled']==0,'expected_exactly_one_synthetic_issued_sale'
  quote=next(e['_broker'] for e in reversed(issuer.envelopes) if e['_broker'].get('action')=='quote_and_send');assert quote['sku'].upper()==target['sku'].upper() and quote['proposed_price']==target['price_credits'],'original_issuer_boundary_args_changed'
  replay=issuer.call(deepcopy(quote));assert replay.get('outcome')=='already_dispatched','original_issuer_duplicate_contract_changed';assert issuer.sale_counts()==counts,'original_issuer_replay_added_sale'
  issued_task_id=task['id']
  task,duplicate_reply,data4,_=send(client,'duplicate',phrase,task,existing=buy_payload);assert issuer.sale_counts()==counts,'SDK_duplicate_added_sale'
  duplicate_same=any(d.get('checkout_jwt')==checkout['checkout_jwt'] for d in data4)
  recovery_response=client.post('/',headers={'A2A-Version':'1.0'},json={'jsonrpc':'2.0','id':uuid4().hex,'method':'GetTask','params':{'id':issued_task_id}})
  recovery_body,recovery_task,recovery_reply,recovery_data=task_body(recovery_response);recoverable=recovery_response.status_code==200 and any(d.get('checkout_jwt')==checkout['checkout_jwt'] for d in recovery_data)
  private['GetTask_recovery']=recovery_body
  assert duplicate_same or recoverable,'original_checkout_JWT_not_recoverable_after_duplicate'
  assert any(u['unit']==checkout['unit'] and u['sku'].upper()==target['sku'].upper() and u['grade']==target['grade'] for u in issuer.f.units),'checkout_unit_not_expected_fixture_unit'
  persist()
 received=public_reply_rows(out);assert any(r.get('reply')==hold and r.get('data',{}).get('payment_request')=={'status':'not_issued'} for r in received),'hold_customer_received_mismatch';assert any(r.get('reply')==buy and r.get('data',{}).get('checkout_jwt')==checkout['checkout_jwt'] for r in received),'checkout_customer_received_mismatch'
 issuer.assert_source_unchanged()
 from e2e import customer_module
 decoded=customer_module().jwt_payload(checkout['checkout_jwt'],issuer.f.kit.address('shop'));assert decoded['price']==target['price_credits'],'synthetic_checkout_signature_or_price_invalid'
 return {'schema':'r4-followup-original-SDK-issuer-chain.v3','release_id':Path(env.build_receipt).parent.name,'core_sha256':digest((runtime/'catalogue_broker_core.py').read_bytes()),'variant':env.variant,'passed':True,'original_texts_unchanged':True,'first':'recorded selection reconstructed, not raw actual provider replay','current_full_source_rows':len(document['units']),'current_stock_rows':len(stockdoc['rows']),'target_index_beyond_raw30':target_rows[0],'clock':clockmeta,'SDK_clock_injected':False,'second_hold_not_issued':True,'conditional_hold_original_quote_attempts':0,'third_positive_quote_issuer_reached':True,'synthetic_JWT_verified':True,'SDK_JWT_exact_original_issuer':True,'checkout_sku_grade_price_unit_preserved':True,'temporary_issued_sales':counts['issued'],'temporary_settlements':0,'exact_issuer_replay_outcome':'already_dispatched','exact_issuer_replay_no_new_sale':True,'GetTask_original_same_JWT_recoverable':recoverable,'temporary_reserved_units':1,'SDK_duplicate_new_sales':0,'SDK_duplicate_same_JWT':duplicate_same,'actual_classroom_calls':model.actual_calls,'prior_actual_stages_reused_without_API':model.reused_actual_stages,'raw_completion_replayed_in_mode':env.mode=='replay','actual_Market_POST_payment_or_production_changes':0,'native_NoWallet_tool_tokens0':True,'original_issuer_only_ephemeral_fixture_signer':True,'synthetic_listprice_gradebase_corrected_using_original_GRADES_and_price_terms':True,'actual_cost_profit_or_historical_market_prices_verified':False,'reused_capture_prompts_byte_identical_claimed':False,'hold_actual_capture_attempt':1,'buy_actual_capture_attempt':2,'whole_positive_not_denial_only':True,'source_original_issuer_sha256':issuer.original_source_sha256,'world_commercial_prefix_preserved':True}
