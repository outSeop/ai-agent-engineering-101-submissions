"""Exercise the host handoff with a controlled issuer and model."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/r4_operator_host"))
from conditional_checkout_host import ConditionalCheckout, matches_conditional_request


class ConditionalCheckoutTests(unittest.TestCase):
    def exercise(self, decision, *, expect_execute, timeout=20, inquiry="원두 200g이고 7560원이면 결제서 부탁합니다.", targets=()):
        private = {"right": "fixture-private-right", "commit": "fixture-commit"}
        item = {"sku": "G00000001", "grade": "B", "price_credits": 7560}
        calls = []

        def native(args, *, timeout):
            calls.append(args)
            if args["op"] == "prepare":
                return {"status": "prepared", "snapshot": "f" * 64, "observed_at": 1, "valid_until": 100,
                        "rows": [item | {"name": "원두 200g", "kind": "food", "expires_at": 100,
                                         "min_price_credits": 6000, "food_expiry_verified": True}],
                        "payment_request": {"status": "not_issued"}}
            return {"reply": "도구 응답", "state": "input_required"}

        messages = []
        class Model:
            def complete(self, prompts, **kwargs):
                messages.append(prompts)
                return json.dumps(decision)

        loop = ConditionalCheckout(native, clock=lambda: 2)
        def run():
            return loop.answer(inquiry, Model(), public_text=inquiry, timeout=timeout, model_timeout=4, broker=private, target_skus=targets)
        if expect_execute:
            self.assertEqual(run()["reply"], "도구 응답")
            self.assertEqual(calls[-1], {"op": "execute", "snapshot": "f" * 64, "text": inquiry,
                                         "decision": decision, "broker": (private | {"requested_sku": targets[0]}) if targets else private})
        elif timeout < 15:
            self.assertEqual(run()["data"]["payment_request"], {"status": "not_issued"})
            self.assertEqual([call["op"] for call in calls], ["prepare"])
        else:
            with self.assertRaises(ValueError):
                run()
            self.assertEqual([call["op"] for call in calls], ["prepare"])
        self.assertEqual(len(messages), 1)
        self.assertNotIn(private["right"], str(messages))

    def test_verified_identity_and_original_spans_reach_native(self):
        self.exercise({"action": "conditional_quote",
                       "item": {"sku": "G00000001", "grade": "B", "price_credits": 7560},
                       "assent_span": "결제서 부탁합니다", "product_span": "원두",
                       "conditions": [{"source_span": "7560원이면", "kind": "price_credits",
                                       "operator": "eq", "value": 7560}]},
                      expect_execute=True)

    def test_invented_span_or_sku_never_reaches_native_execute(self):
        for item, span in (({"sku": "GFFFFFFFF", "grade": "B", "price_credits": 7560}, "결제서 부탁합니다"),
                           (None, "원문에 없는 동의")):
            self.exercise({"action": "hold", "item": item, "assent_span": span, "product_span": None, "conditions": []},
                          expect_execute=False)

    def test_valid_quote_that_lacks_issuer_budget_stops_before_execute(self):
        self.exercise({"action": "conditional_quote",
                       "item": {"sku": "G00000001", "grade": "B", "price_credits": 7560},
                       "assent_span": "결제서 부탁합니다", "product_span": "원두",
                       "conditions": [{"source_span": "7560원이면", "kind": "price_credits",
                                       "operator": "eq", "value": 7560}]},
                      expect_execute=False, timeout=14)

    def test_named_quote_requires_original_product_span_or_trusted_target(self):
        decision = {"action":"conditional_quote",
                    "item":{"sku":"G00000001", "grade":"B", "price_credits":7560},
                    "assent_span":"결제서 부탁합니다", "product_span":None,
                    "conditions":[{"source_span":"7560원이면","kind":"price_credits","operator":"eq","value":7560}]}
        self.exercise(decision, expect_execute=False)
        self.exercise(decision | {"product_span":"원문에 없는 상품"}, expect_execute=False)
        self.exercise(decision | {"product_span":"그거"}, expect_execute=True,
                      inquiry="그거 7560원이면 결제서 부탁합니다.", targets=("G00000001",))

    def test_routing_marker_does_not_require_assent(self):
        self.assertTrue(matches_conditional_request("소비기한을 확인할 때까지 결제서 발급하지 마세요."))
        self.assertTrue(matches_conditional_request("원두 200g이고 7560원이면 결제서 부탁합니다."))
        self.assertFalse(matches_conditional_request("원두 200g 가격만 안내해 주세요."))

    def test_binding_checks_pinned_tool_and_dependency_before_sdk_dispatch(self):
        from hashlib import sha256
        from types import SimpleNamespace
        from unittest.mock import patch

        from conditional_checkout_host import SIGN_ONLY, pinned_conditional_tool

        root = Path("/fixture")
        bundle = root / "bundle"
        active = bundle / "conditional_checkout"
        prior = root / "tools/.deprecated/conditional_checkout@2"
        blobs = {"logic.py": b"logic", "test.py": b"test", "permission.yml": b"permissions"}
        hashes = {name: sha256(data).hexdigest() for name, data in blobs.items()}
        blobs["forge.json"] = json.dumps({"tool":"conditional_checkout", "version":3, "sha256":hashes}).encode()
        record = {"tool":"conditional_checkout", "version":3, "directory":"conditional_checkout",
                  "files":{name:sha256(data).hexdigest() for name,data in blobs.items()}}
        dep = {name: b"prior" for name in blobs}
        source = {active / name: content for name, content in blobs.items()}
        source.update({prior / name: content for name, content in dep.items()})
        calls = []

        class Toolbox:
            def run(self, name, mode, args, *, d):
                calls.append((self, name, mode, args, d))
                return {"ok":True, "result":{"reply":"정상 응답"}}

        config = {"version":3, "permission":dict(SIGN_ONLY)}
        official = SimpleNamespace(Toolbox=Toolbox, forge_runner=SimpleNamespace(parse_permission=lambda _: config))
        box = Toolbox()
        box.root = root
        with patch("conditional_checkout_host.PRIOR_V2",
                   {name:sha256(data).hexdigest() for name,data in dep.items()}):
            transport = pinned_conditional_tool(official, bundle, root, record, source.__getitem__, lambda: box)
            with self.assertRaises(ValueError):
                transport({"op":"execute"}, timeout=14)
            self.assertEqual(transport({"op":"execute"}, timeout=20), {"reply":"정상 응답"})
            self.assertEqual(calls, [(box, "conditional_checkout", "call", {"op":"execute"}, active)])
            source[prior / "logic.py"] = b"tampered"
            with self.assertRaises(ValueError):
                transport({"op":"execute"}, timeout=20)
            source[prior / "logic.py"] = dep["logic.py"]
            config["permission"]["wallet"] = ["sign_jwt", "pay"]
            with self.assertRaises(ValueError):
                transport({"op":"execute"}, timeout=20)
            self.assertEqual(len(calls), 1)
