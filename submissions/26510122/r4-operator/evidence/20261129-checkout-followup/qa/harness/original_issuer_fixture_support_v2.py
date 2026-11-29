"""Test-only original dispatcher issuer boundary; no production wallet/DB/Market.
Native workers keep NoWallet. Original dispatcher alone uses original FakeKit's
fresh ephemeral account and synthetic full-market SQLite fixture.
"""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import importlib.util,sys,json

class OriginalIssuerFixture:
 def __init__(self,operator,root,document,clock):
  self.operator=Path(operator).resolve(strict=True);self.root=Path(root).resolve(strict=True)
  self.root.relative_to(self.operator/'runtime');assert self.root.stat().st_mode&0o077==0
  source=self.operator.parent/'round-4/codex-r4';sys.path.insert(0,str(source))
  spec=importlib.util.spec_from_file_location('_independent_original_followup_fixture',source/'fixture.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  self.f=mod.Fixture(self.root);self.f.now=clock;self.envelopes=[];self.results=[];self.synthetic_signed_payloads=[]
  self.original_source_sha256={name:sha256((source/name).read_bytes()).hexdigest() for name in ['fixture.py','dispatcher.py','price_policy.py']}
  self.source_document=deepcopy(document)
  for index,public in enumerate(document['units']):
   # These list_price/cost fields are a DECLARED SYNTHETIC market, not recovered
   # original acquisition costs/base prices or an actual profit assertion.
   price=public['price_credits'];factor=self.f.src['GRADES'][public['grade']];synthetic_list=(price*100+factor-1)//factor
   unit=self.f.add_unit('u-followup-'+str(index),sku=public['sku'],price=synthetic_list,cost=min(1200,max(1,price//4)),grade=public['grade'])
   terms=self.f.src['price_terms'](unit,100,420)
   assert terms is not None and terms[1]<=price<=terms[0], 'synthetic_public_price_not_legal_under_original_terms'
   unit['name']=public['name'];unit['expires_at']=public['expires_at']
  original_sign_jwt=self.f.kit.sign_jwt
  def observe_sign(payload,role):
   self.synthetic_signed_payloads.append(deepcopy(payload));return original_sign_jwt(payload,role)
  self.f.kit.sign_jwt=observe_sign
 def call(self,details):
  # No guard rewrites, no fake success/receipt flags, and no caller JWT injection.
  envelope={'_broker':deepcopy(details)};self.envelopes.append(deepcopy(envelope))
  result=self.f.call(envelope);self.results.append(deepcopy(result));return result
 def sale_counts(self):
  if not self.f.db_path.exists():return {'sale':0,'issued':0,'settled':0}
  with self.f.patches():
   db=self.f.open()
   try:
    counts={'sale':db.execute('SELECT count(*) FROM sale').fetchone()[0]}
    counts['issued']=db.execute("SELECT count(*) FROM sale WHERE status='issued'").fetchone()[0]
    counts['settled']=db.execute("SELECT count(*) FROM sale WHERE status='settled'").fetchone()[0]
    return counts
   finally:db.close()
 def private_observation(self):
  return {'envelopes':self.envelopes,'original_results':self.results,'synthetic_signed_payloads':self.synthetic_signed_payloads,'source_sha256':self.original_source_sha256,'synthetic_ledger_counts':self.sale_counts(),'native_NoWallet_distinct_from_fixture_ephemeral_signer':True,'actual_key_wallet_DB_payment_API_or_real_reservation_calls':0}
 def assert_source_unchanged(self):
  source=self.operator.parent/'round-4/codex-r4'
  assert all(sha256((source/name).read_bytes()).hexdigest()==pin for name,pin in self.original_source_sha256.items())
