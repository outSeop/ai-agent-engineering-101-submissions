from pathlib import Path
from types import SimpleNamespace
import argparse,json,hashlib,traceback,sys
import followup_sdk_chain_helper_v5 as helper

def main():
 p=argparse.ArgumentParser();p.add_argument('--operator',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--build-receipt',type=Path,required=True);p.add_argument('--build-sha256',required=True);p.add_argument('--native-source',type=Path,required=True);p.add_argument('--native-pins',type=Path,required=True);p.add_argument('--mode',choices=['actual','replay'],default='replay');p.add_argument('--packet',type=Path);p.add_argument('--allow-actual-Model',action='store_true');p.add_argument('--class-token',type=Path);p.add_argument('--variant',choices=['deictic','explicit'],default='deictic');a=p.parse_args()
 op=a.operator.resolve(strict=True);fixture=a.fixture.resolve(strict=True);fixture.relative_to(op/'runtime');out=a.output.absolute();assert '..' not in out.parts and not out.exists();out.parent.resolve(strict=True).relative_to(op/'runtime')
 support=helper.module('followup_maintained_verifier',op/'tests/host_front/catalogue_asgi_support.py');components=support.verify_build(op,a.build_receipt.resolve(strict=True),a.build_sha256,19);pins=json.loads(a.native_pins.read_bytes())
 assert all(hashlib.sha256((a.native_source/leaf).read_bytes()).hexdigest()==pin for leaf,pin in pins.items())
 if a.mode=='actual':assert a.allow_actual_Model and a.class_token
 else:assert a.packet
 env=SimpleNamespace(operator=op,fixture=fixture,output=out,components=components,native=a.native_source.resolve(strict=True),native_pins=pins,mode=a.mode,packet=a.packet,variant=a.variant,allow_actual_Model=a.allow_actual_Model,class_token=a.class_token,build_receipt=a.build_receipt)
 try:result=helper.run_chain(env);status=0
 except Exception as exc:
  if not out.exists():out.mkdir(mode=0o700)
  helper.fixed(out/'FAILURE-private.json',helper.encode({'type':type(exc).__name__,'traceback':traceback.format_exc()}));result={'schema':'r4-followup-original-SDK-issuer-chain.v1','passed':False,'failure_type':type(exc).__name__,'failure_code':str(exc) if isinstance(exc,AssertionError) else 'see_private_failure','actual_financial_or_production_changes':0};status=1
 helper.fixed(out/'SUMMARY-SAFE.json',helper.encode({**result,'release_id':a.build_receipt.parent.name,'build_sha256':a.build_sha256,'native_pins':pins}));print(json.dumps({'passed':result['passed'],'failure_type':result.get('failure_type'),'failure_code':result.get('failure_code'),'actual_classroom_calls':result.get('actual_classroom_calls'),'summary':str(out/'SUMMARY-SAFE.json')}));return status
if __name__=='__main__':raise SystemExit(main())
