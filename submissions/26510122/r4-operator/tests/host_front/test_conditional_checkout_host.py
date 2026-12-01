"""Validate structured evidence and authority; language decisions belong to the model."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/r4_operator_host"))
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from conditional_checkout_host import ConditionalCheckout, typed_decision
from decision_authority_host import DecisionAuthority, DOMAIN
from service_recovery_host import canonical

ROW = {"sku": "G00000001", "grade": "B", "price_credits": 4500, "min_price_credits": 3000,
       "name": "합성 용기 200g 20개", "kind": "goods", "expires_at": None, "food_expiry_verified": False}
REF = {key: ROW[key] for key in ("sku", "grade", "price_credits")}


def decision(action="conditional_quote"):
    return {"action": action, "item": dict(REF), "info_items": [dict(REF, relation="match")],
            "target": {"kind": "exact_sku", "sku": ROW["sku"], "label": None},
            "allow_alternatives": False, "conditions_complete": True, "inventory_match": "match",
            "conditions": [], "assent_span": "결제서 부탁합니다", "title_facts": [], "reply": ""}


class TypedCheckoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        (self.root / ".kit").mkdir()
        (self.root / "codex-r4").mkdir()
        self.key = Ed25519PrivateKey.generate()
        seed = self.root / ".kit/service-recovery-signing.key"
        seed.write_bytes(self.key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                                serialization.NoEncryption()))
        seed.chmod(0o600)
        self.policy = self.root / "codex-r4/service-recovery-policy.json"
        self.policy.write_text(json.dumps({"schema": "r4-service-recovery-policy-v1", "enabled": False,
            "verify_key": self.key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()}))
        self.policy.chmod(0o600)
        self.authority = DecisionAuthority(self.root, clock=lambda: 1000)
        self.calls = []

    def tearDown(self):
        self.temp.cleanup()

    def run_choice(self, choice, text="G00000001 결제서 부탁합니다. 결제서 없이는 구매하지 않을게요.", timeout=30):
        outer = self
        class Model:
            calls = 0
            def complete(self, messages, **kwargs):
                self.calls += 1
                outer.assertNotIn("private-right", str(messages))
                return json.dumps(choice, ensure_ascii=False)
        def native(args, *, timeout):
            self.calls.append(deepcopy(args))
            if args["op"] == "prepare":
                return {"status": "prepared", "snapshot": "a"*64, "observed_at": 990,
                        "valid_until": 1080, "rows": [dict(ROW)], "payment_request": {"status": "not_issued"}}
            return {"reply": "검증 결과", "data": {"payment_request": {"status": "not_issued"}}}
        model = Model()
        tool = ConditionalCheckout(native, clock=lambda:1000, authority=self.authority)
        answer = tool.answer(text, model, timeout=timeout, model_timeout=8, public_text=text,
                             broker={"right": "x"*43, "commit": "client-controlled-commit"}, target_skus=())
        self.assertEqual(model.calls, 1)
        return answer, tool

    def test_document_prerequisite_is_not_reinterpreted_as_refusal(self):
        self.run_choice(decision())
        sent = self.calls[-1]
        self.assertEqual(sent["decision"]["action"], "conditional_quote")
        self.assertNotIn("text", sent)
        self.assertNotIn("assent_span", sent["decision"])
        self.assertNotIn("commit", sent["broker"])
        signed = deepcopy(sent)
        signature = signed["authority"].pop("signature")
        self.key.public_key().verify(bytes.fromhex(signature), canonical([DOMAIN, signed]))

    def test_model_hold_remains_hold_even_when_text_contains_buy_words(self):
        self.run_choice(decision("hold"))
        self.assertEqual(self.calls[-1]["decision"]["action"], "hold")

    def test_empty_conditions_are_valid_for_a_direct_document_request(self):
        result, _ = typed_decision(json.dumps(decision()), "G00000001 결제서 부탁합니다", [ROW])
        self.assertEqual(result["conditions"], [])

    def test_condition_semantics_and_won_are_not_reparsed(self):
        d = decision()
        d["conditions"] = [{"kind": "price_credits", "operator": "eq", "value": 4500, "source_span": "4,500원"}]
        self.run_choice(d, "G00000001 4,500원에 결제서 부탁합니다.")
        self.assertEqual(self.calls[-1]["decision"]["conditions"], [{"kind":"price_credits","operator":"eq","value":4500}])

    def test_missing_literal_permission_or_requirement_is_rejected_before_execution(self):
        for change in ({"assent_span": "없는 발급 의사"}, {"conditions": [{"kind":"price_credits","operator":"lte","value":4500,"source_span":"없는 상한"}]}):
            with self.subTest(change=change):
                self.calls.clear()
                with self.assertRaises(ValueError):self.run_choice(decision() | change)
                self.assertEqual([c["op"] for c in self.calls], ["prepare"])

    def test_unknown_sku_grade_or_out_of_bounds_price_is_rejected(self):
        for item in (REF | {"sku":"G00000009"}, REF | {"grade":"A"}, REF | {"price_credits":2999}, REF | {"price_credits":4501}):
            with self.subTest(item=item):
                with self.assertRaises(ValueError):self.run_choice(decision() | {"item":item})

    def test_bounded_negotiated_base_price_is_accepted_without_model_arithmetic(self):
        self.run_choice(decision() | {"item": REF | {"price_credits":4200}})
        self.assertEqual(self.calls[-1]["decision"]["item"]["price_credits"], 4200)

    def test_fabricated_public_price_and_title_evidence_are_rejected(self):
        choices = [decision() | {"info_items":[dict(REF,price_credits=4400,relation="match")]},
                   decision() | {"title_facts":[{"sku":ROW["sku"],"kind":"listing_count","value":20,"evidence":"판매자 실물 증빙"}]}]
        for choice in choices:
            with self.assertRaises(ValueError):self.run_choice(choice)

    def test_title_interpretation_is_model_supplied_and_bound_to_source(self):
        fact = {"sku":ROW["sku"],"kind":"listing_count","value":20,"evidence":"20개"}
        self.run_choice(decision() | {"title_facts":[fact]})
        self.assertEqual(self.calls[-1]["decision"]["title_facts"], [fact])

    def test_short_execution_budget_blocks_payment_mechanically(self):
        self.run_choice(decision(), timeout=10)
        self.assertEqual(self.calls[-1]["decision"]["action"], "hold")
        self.assertLess(self.calls[-1]["budget_seconds"], 12)

    def test_disabled_recovery_does_not_disable_normal_decision_authority(self):
        self.run_choice(decision())
        self.assertIn("signature", self.calls[-1]["authority"])

    def test_tampering_any_financial_field_breaks_authority_signature(self):
        self.run_choice(decision())
        sent = deepcopy(self.calls[-1]);signature = sent["authority"].pop("signature")
        sent["decision"]["item"]["price_credits"] = 1
        from cryptography.exceptions import InvalidSignature
        with self.assertRaises(InvalidSignature):
            self.key.public_key().verify(bytes.fromhex(signature), canonical([DOMAIN, sent]))


if __name__ == "__main__":
    unittest.main()
