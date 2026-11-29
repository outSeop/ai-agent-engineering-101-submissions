"""Independent synthetic pre-model masking and original Broker parity. No credentials/data/network."""
from pathlib import Path
from hashlib import sha256
import argparse,ast,importlib.util,json,re,tempfile

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--operator',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();op=a.operator.resolve(strict=True);out=a.output.absolute();assert not out.exists();out.parent.resolve(strict=True).relative_to(op/'runtime');out.mkdir(mode=0o700)
 source=op/'src/r4_operator_host/customer_demand_host.py';raw=source.read_bytes();spec=importlib.util.spec_from_file_location('qa_customer_demand_host',source);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
 original=op.parent/'round-4/codex-r4/broker.py';tree=ast.parse(original.read_bytes());names={'CODES','TX','EMAIL','PHONE','WALLET','JWT'};nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets) or isinstance(n,ast.FunctionDef) and n.name=='mask'];base={'re':re};exec(compile(ast.Module(body=nodes,type_ignores=[]),'<original Broker mask only>','exec'),base)
 assert all(getattr(host,n).pattern==base[n].pattern and getattr(host,n).flags==base[n].flags for n in names)
 tokens=['.'.join(c*n for c,n in [('J',16),('K',17),('L',18)]),'0x'+'1'*64,'0x'+'2'*40,'R'*43,'qa.synthetic@example.invalid','010-1234-5678'];public='강아지 사료 또는 배변패드 재고 문의입니다. 예산 3만원 이하입니다.';text=public+' '+' '.join(tokens)
 assert all(host._mask_source_text(t)==base['mask'](t) and host._mask_source_text(t)!=t for t in tokens);assert host._mask_source_text(text)==base['mask'](text)
 now=2_000_000_000;customer={'at':now-300,'role':'customer','payload':{'text':text}};rows=[customer,{'role':'tool','payload':{'validation':'verified_public_renderer','selected_count':0}},{'at':now-299,'role':'customer_received','payload':{'state':'input_required','reply':'synthetic','data':{}}}];data=([],{'synthetic-reference':rows},{'synthetic-reference':customer},set(),{})
 class Model:
  calls=0
  def complete(self,messages,**kwargs):
   self.calls+=1;encoded=json.dumps(messages,ensure_ascii=False);assert all(t not in encoded for t in tokens);event=json.loads(messages[1]['content'])['events'][0];assert public in event['source_text'];return json.dumps({'events':[{'event_ref':event['event_ref'],'interpretation':{'intent':'inquiry','groups':[{'relation':'any_of','items':[{'product_phrase':q,'canonical':q,'queries':[q]} for q in ['강아지 사료','배변패드']]}],'constraints':[{'kind':'price_max','source_span':'3만원 이하','value':'3만원'}]}}]})
 calls=[]
 def recorder(args):
  assert all(t not in json.dumps(args,ensure_ascii=False) for t in tokens);assert args['source_text']==base['mask'](text);assert args['question_hash']==host.question_hash(base['mask'](text));assert args['question_hash']!=host.question_hash(text);assert args['interpretation']['constraints'][0]['value']=='3만원';calls.append(args);return {'status':'recorded'}
 model=Model();result=host.collect_once(op,out/'collector',reader=lambda _:data,model=model,recorder=recorder,clock=lambda:now);assert result['record_statuses']=={'recorded':1} and len(calls)==1 and model.calls==1;assert all(t not in p.read_text() for p in (out/'collector').glob('*.json') for t in tokens)
 assert sha256(source.read_bytes()).hexdigest()==sha256(raw).hexdigest()
 safe={'schema':'r4-demand-host-independent-mask-boundary.v1','passed':True,'host_sha256':sha256(raw).hexdigest(),'original_broker_sha256':sha256(original.read_bytes()).hexdigest(),'original_six_mask_patterns_and_behavior_equal':True,'mask_before_statistical_model_and_recorder_and_question_hash':True,'public_products_and_explicit_price_constraint_preserved':True,'synthetic_sensitive_values_not_checkpointed':True,'Model_stub_calls':model.calls,'actual_Model_API_auth_wallet_payment_production_changes':0,'scope':'synthetic completed turn through collect_once; original Broker mask source only; not actual provider interpretation quality'}
 p=out/'SUMMARY-SAFE.json';p.write_text(json.dumps(safe,ensure_ascii=False,indent=2));p.chmod(0o400);print(json.dumps(safe,ensure_ascii=False))
if __name__=='__main__':main()
