"""Root-run isolated ordinary SDK/ASGI wiring; no actual inference/network."""
from pathlib import Path
from types import SimpleNamespace
import argparse,hashlib,io,json,sys,unittest,traceback
import single_inquiry_asgi_helper_v4 as helper
ENV=None
class BoundaryTests(unittest.TestCase):
 def test_four_original_captured_stubs_final_channels(self):
  for number in range(1,5):
   with self.subTest(case=number):ENV.results.append(helper.run_case(ENV,'case-'+str(number)))
 def test_mask_excludes_original_from_single_lane(self):ENV.results.append(helper.run_case(ENV,'case-1',scenario='mask'))
 def test_reference_followup_cannot_authorize_checkout(self):ENV.results.append(helper.run_case(ENV,'case-1',scenario='reference'))
 def test_literal_target_can_retain_public_hint(self):ENV.results.append(helper.run_case(ENV,'case-1',scenario='exact'))
def main():
 global ENV
 p=argparse.ArgumentParser();p.add_argument('--operator',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--build-receipt',type=Path,required=True);p.add_argument('--build-sha256',required=True);p.add_argument('--native-source',type=Path,required=True);p.add_argument('--native-pins',type=Path,required=True);p.add_argument('--captured-old',type=Path,required=True);p.add_argument('--captured-new',type=Path,required=True);a=p.parse_args()
 op=a.operator.resolve(strict=True);fixture=a.fixture.resolve(strict=True);fixture.relative_to(op/'runtime');out=a.output.absolute();assert '..' not in out.parts;out.relative_to(op/'runtime');out.parent.resolve(strict=True).relative_to(op/'runtime');out.mkdir(mode=0o700)
 support=helper.module('maintained_asgi_verifier',op/'tests/host_front/catalogue_asgi_support.py');components=support.verify_build(op,a.build_receipt.resolve(strict=True),a.build_sha256,19)
 pins=json.loads(a.native_pins.read_bytes());assert set(pins)=={'logic.py','test.py','permission.yml','forge.json'}
 native=a.native_source.resolve(strict=True)
 for leaf,pin in pins.items():assert hashlib.sha256((native/leaf).read_bytes()).hexdigest()==pin
 ENV=SimpleNamespace(operator=op,fixture=fixture,output=out,components=components,native=native,native_pins=pins,old_captured=a.captured_old,new_captured=a.captured_new,results=[])
 stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests));helper.fixed(out/'test-run-private.txt',stream.getvalue().encode());safe={'schema':'r4-single-inquiry-SDK-ASGI-independent.v1','test_methods':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'cases':ENV.results,'actual_Model_API_POST_payment_calls':0,'ordinarySDK_with_real_wallclock':True,'full_source_rebased_synthetic_time_fixture':True,'originalclock_kernel_benchmark_separate':True,'raw_private_outputs_not_public':True,'source_adapter_scope':'HOST factory+captured Model stub; exact native source bytes/SDK/financial business source unmodified','build_sha256':a.build_sha256,'native_source_pins':pins}
 helper.fixed(out/'SUMMARY-SAFE.json',helper.encode(safe));print(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'actual_Model_API_calls':0,'safe_summary':str(out/'SUMMARY-SAFE.json')}));return 0 if result.wasSuccessful() else 1
if __name__=='__main__':raise SystemExit(main())
