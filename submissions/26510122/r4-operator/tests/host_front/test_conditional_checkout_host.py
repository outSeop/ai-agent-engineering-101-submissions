"""Exercise the host handoff with a controlled issuer and model."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/r4_operator_host"))
from conditional_checkout_host import ConditionalCheckout, matches_conditional_request


class ConditionalCheckoutTests(unittest.TestCase):
    def exercise(self, decision, *, expect_execute, timeout=20, inquiry="원두 200g이고 7560원이면 결제서 부탁합니다.", targets=(), expected_decision=None, multiple_rows=False):
        private = {"right": "fixture-private-right", "commit": "fixture-commit"}
        item = {"sku": "G00000001", "grade": "B", "price_credits": 7560}
        calls = []

        def native(args, *, timeout):
            calls.append(args)
            if args["op"] == "prepare":
                rows = [item | {"name": "원두 200g", "kind": "food", "expires_at": 100,
                                "min_price_credits": 6000, "food_expiry_verified": True}]
                if multiple_rows:
                    rows.append(rows[0] | {"grade": "C"})
                return {"status": "prepared", "snapshot": "f" * 64, "observed_at": 1, "valid_until": 100,
                        "rows": rows,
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
            if timeout < 15:
                self.assertGreater(calls[-1].pop("budget_seconds"), 0)
            self.assertEqual(calls[-1], {"op": "execute", "snapshot": "f" * 64, "text": inquiry,
                                         "decision": expected_decision or decision,
                                         "broker": (private | {"requested_sku": targets[0]})
                                         if len(targets) == 1 else private})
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

    def test_short_budget_still_gets_read_only_inventory_without_signing(self):
        decision = {"action": "conditional_quote",
                       "item": {"sku": "G00000001", "grade": "B", "price_credits": 7560},
                       "assent_span": "결제서 부탁합니다", "product_span": "원두",
                       "conditions": [{"source_span": "7560원이면", "kind": "price_credits",
                                       "operator": "eq", "value": 7560}]}
        self.exercise(decision, expect_execute=True, timeout=14,
                      expected_decision=decision | {"action": "hold"})

    def test_public_references_survive_payment_target_mismatch(self):
        decision = {"action": "hold", "item": {"sku": "G00000001", "grade": "B", "price_credits": 7560},
                    "info_items": [{"sku": "G00000001", "grade": "B", "price_credits": 7560}],
                    "conditions": [], "assent_span": None, "product_span": "G00000002"}
        self.exercise(decision, expect_execute=True, targets=("G00000002",),
                      inquiry="G00000002 없으면 대안 보여주세요. 재고 확인 후 결제서 부탁합니다.")

    def test_information_references_cannot_invent_stock_or_price(self):
        base = {"action": "hold", "item": None, "conditions": [], "assent_span": None, "product_span": "원두"}
        for info in ([{"sku": "G00000002", "grade": "B", "price_credits": 7560}],
                     [{"sku": "G00000001", "grade": "B", "price_credits": 1}]):
            self.exercise(base | {"info_items": info}, expect_execute=False)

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
        self.assertTrue(matches_conditional_request("수세미랑 휴지 재고와 등급을 보여주세요. 확인되는 물건만 살게요."))
        self.assertTrue(matches_conditional_request("우유 가격 알려주세요. 조건이 맞으면 구매할게요."))
        self.assertFalse(matches_conditional_request("G00000001 지금 구매할게요."))

    def test_hold_without_item_enriches_only_an_unambiguous_current_literal_sku(self):
        sku = "G00000001"
        request = "개별 포장이 확인되면 결제서 부탁합니다."
        hold = {"action":"hold", "item":None, "assent_span":"결제서 부탁합니다", "product_span":None,
                "conditions":[{"source_span":"개별 포장","kind":"individual_wrap","operator":"eq","value":True}]}
        self.exercise(hold, expect_execute=True, inquiry=f"{sku} {request}", targets=(sku,),
                      expected_decision=hold | {"item":{"sku":sku, "grade":"B", "price_credits":7560},
                                                "product_span":sku})
        for inquiry, targets, multiple_rows in (
            (f"{sku} {request}", (sku,), True),
            (f"{sku} {request}", (), False),
            (f"G00000002 {request}", ("G00000002",), False),
            (f"{sku} G00000002 {request}", (sku, "G00000002"), False),
            (f"그거 {request}", (sku,), False),
        ):
            self.exercise(hold, expect_execute=True, inquiry=inquiry, targets=targets,
                          multiple_rows=multiple_rows)
        self.exercise(hold | {"action":"conditional_quote","product_span":sku},
                      expect_execute=False, inquiry=f"{sku} {request}", targets=(sku,))

    def test_mixed_information_and_purchase_language_does_not_require_a_magic_phrase(self):
        for request in [
            "휴지 있나요? 상품명, 가격, 용량 알려주세요. 필요한 것만 살게요.",
            "면류 재고랑 기한 보여주세요. 맞으면 구매하겠습니다.",
            "장갑 이름과 등급 알려주시면 확인되는 물건만 살게요.",
            "가격이랑 소비기한 보고 살게요.",
            "재고 먼저 확인하고 사고 싶어요.",
            "Show stock and price. I will buy suitable items.",
        ]:
            with self.subTest(request=request):
                self.assertTrue(matches_conditional_request(request))
        for request in ["휴지 재고와 가격만 알려주세요.", "G00000001 지금 구매할게요.",
                        "이거 살게요.", "안녕하세요.", "구매 가능한 제품의 가격만 알려 주세요.",
                        "가격 4,500 크레딧에 지금 구매합니다.", "주문할 수 있나요? 가격과 등급을 알려 주세요.",
                        "가격이 저렴해 보여요. 주문하겠습니다."]:
            with self.subTest(request=request):
                self.assertFalse(matches_conditional_request(request))

    def test_expiry_accepts_native_fractional_timestamp_without_rewriting_it(self):
        for expiry in (1797596971.0, 1797596971.125, None, float("nan"), float("inf"), True, 0, 253402300800):
            with self.subTest(expiry=expiry):
                calls = []
                row = {"sku":"G00000001", "name":"상품", "grade":"B", "kind":"food",
                       "price_credits":7560, "min_price_credits":6300, "expires_at":expiry,
                       "food_expiry_verified":True}

                def native(args, *, timeout):
                    calls.append(args["op"])
                    if args["op"] == "prepare":
                        return {"status":"prepared", "snapshot":"e"*64, "observed_at":1, "valid_until":100,
                                "rows":[row], "payment_request":{"status":"not_issued"}}
                    return {"reply":"보류"}

                class Model:
                    def complete(self, messages, **kwargs):
                        observed = json.loads(messages[1]["content"])["rows"][0]["expires_at"]
                        self.seen = observed
                        return json.dumps({"action":"hold", "item":None, "conditions":[],
                                           "assent_span":None, "product_span":None})

                model = Model()
                def answer():
                    return ConditionalCheckout(native, clock=lambda:2).answer(
                        "조회", model, public_text="조회", timeout=20, model_timeout=4, broker={})

                if expiry is None or type(expiry) is float and 0 < expiry < 253402300799:
                    self.assertEqual(answer()["reply"], "보류")
                    self.assertEqual(model.seen, expiry)
                    self.assertIs(type(model.seen), type(expiry))
                    self.assertEqual(calls, ["prepare", "execute"])
                else:
                    with self.assertRaisesRegex(ValueError, "invalid conditional preparation row"):
                        answer()
                    self.assertFalse(hasattr(model, "seen"))
                    self.assertEqual(calls, ["prepare"])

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
        blobs["forge.json"] = json.dumps({"tool":"conditional_checkout", "version":5, "sha256":hashes}).encode()
        record = {"tool":"conditional_checkout", "version":5, "directory":"conditional_checkout",
                  "files":{name:sha256(data).hexdigest() for name,data in blobs.items()}}
        dep = {name: b"prior" for name in blobs}
        source = {active / name: content for name, content in blobs.items()}
        source.update({prior / name: content for name, content in dep.items()})
        calls = []

        class Toolbox:
            def run(self, name, mode, args, *, d):
                calls.append((self, name, mode, args, d))
                return {"ok":True, "result":{"reply":"정상 응답"}}

        config = {"version":5, "permission":dict(SIGN_ONLY)}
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
            config["version"] = 4
            with self.assertRaises(ValueError):
                transport({"op":"execute"}, timeout=20)
            config["version"] = 5
            with self.assertRaises(ValueError):
                pinned_conditional_tool(official, bundle, root, record | {"version":4},
                                        source.__getitem__, lambda: box)
            config["permission"]["wallet"] = ["sign_jwt", "pay"]
            with self.assertRaises(ValueError):
                transport({"op":"execute"}, timeout=20)
            self.assertEqual(len(calls), 1)
