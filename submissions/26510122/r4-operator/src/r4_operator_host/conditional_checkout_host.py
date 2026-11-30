"""Route conditional checkout requests to one model and the trusted issuer."""
import json
import re
from time import monotonic, time

DOCUMENT = re.compile(
    r"결제\s*(?:서|권|링크)|checkout(?:_jwt)?|서명(?:된)?\s*(?:견적|청구서)", re.I
)
REQUEST = re.compile(
    r"보내|발급|부탁|진행|요청|send|issue|please", re.I
)
CONDITIONS = re.compile(
    r"면|경우|조건|확인|재고|소비\s*기한|유통\s*기한|포장|용량|등급|가격|"
    r"\b(?:if|provided|verify|expiry|pack|grade|price)\b", re.I
)
PURCHASE_SPEECH = re.compile(
    r"살게|사겠|사고\s*싶|(?:구매|주문)\s*(?:할(?:게|래|예정|겁니다|거예요)|하겠|합니다|하려|하고\s*싶|하자)|"
    r"\bI\s+(?:will|would like to|want to)\s+(?:buy|purchase)\b", re.I
)
FACTS_REQUEST = re.compile(r"재고|상품명|이름|용량|가격|등급|소비\s*기한|유통\s*기한|\b(?:stock|grade|expiry|price)\b", re.I)
ASK_FACTS = re.compile(r"알려|안내|보여\s*(?:주|줘|달|줄)|확인|얼마|보고|있(?:나요|는지|으면|습니까)|\b(?:show|tell|check|available)\b", re.I)
SHA256 = re.compile(r"[a-f0-9]{64}")
SKU = re.compile(r"[FG][a-fA-F0-9]{8}")
LITERAL_SKU = re.compile(r"(?<![A-Za-z0-9])[FG][a-fA-F0-9]{8}(?![A-Za-z0-9])")
TRUE_CONDITIONS = {"current_stock", "market_food_expiry", "individual_wrap", "manufacturer_expiry"}
NUMERIC_CONDITIONS = {
    "remaining_seconds": {"gte"},
    "listing_weight_g": {"eq", "gte", "lte"},
    "listing_count": {"eq", "gte", "lte"},
    "price_credits": {"eq", "lte"},
}
NOT_ISSUED = {"status": "not_issued"}
MIN_EXECUTE_SECONDS = 15
MAX_EXPIRY_TIMESTAMP = 253402300799  # UTC 9999-12-31T23:59:59
SYSTEM = (
    "First select actual inventory to ANSWER this customer's product inquiry, separately from permission to issue payment. "
    "Include info_items: up to three distinct exact {sku,grade,price_credits} references from rows. "
    "For a broad category inquiry select relevant available products; do not withhold facts merely because payment is on hold. "
    "For an exact missing SKU use item null; use info_items [] unless the customer explicitly permits alternatives, in which case select real alternatives. "
    "For a positive request containing one literal SKU, copy that SKU itself as product_span, including when it is absent. "
    "A statement that an alternative may be shown is not assent to BUY the alternative. "
    "Return only JSON with action (conditional_quote or hold), item ({sku,grade,price_credits} or null), "
    "info_items, conditions (array of {source_span,kind,operator,value}), assent_span and product_span (each a verbatim span or null). Use the original positive product name or deictic phrase for product_span even when no item matches. Copy a meaningful name fragment; do not substitute a full listing title or invent a SKU in the inquiry. "
    "Copy literal source spans and preserve every requirement, including uncertain or unsupported conditions. "
    "Requests to SHOW name, grade, expiry or price are information requests, not additional unsupported payment conditions. "
    "Do not turn background preferences or an ordinary request for facts into kind other. "
    "Use current_stock, market_food_expiry, individual_wrap or manufacturer_expiry with eq/true; "
    "remaining_seconds with gte; listing_weight_g and listing_count with eq/gte/lte; "
    "grade with eq/A/B/C; price_credits with eq/lte only for final product price before buyer fees; "
    "or other with null/null. Do not label an all-in price as product price. "
    "Listing titles cannot establish individual wrapping or manufacturer label proof. "
    "A current request to issue a checkout only after named conditions are verified is conditional assent "
    "to issue when those conditions are proven; refusing to pay before verification is not an outright veto. "
    "Choose hold for outright refusal to issue, deferral to a later request, quotation, ambiguity, absent assent, "
    "or requirements unsupported by the available evidence. Include the verified item on hold when its identity is known. food_expiry_verified supports market food expiry "
    "only; it is not proof of manufacturer labeling. "
    "The issuer independently verifies all requirements. Never infer assent or write a checkout document."
)


def matches_conditional_request(text):
    return bool((DOCUMENT.search(text) and REQUEST.search(text) and CONDITIONS.search(text))
                or (PURCHASE_SPEECH.search(text) and FACTS_REQUEST.search(text) and ASK_FACTS.search(text)))


def _span(text, value):
    return isinstance(value, str) and bool(value.strip()) and value in text


def _identity(item):
    if (not isinstance(item, dict) or not isinstance(item.get("sku"), str)
            or not SKU.fullmatch(item["sku"]) or item.get("grade") not in ("A", "B", "C")
            or type(item.get("price_credits")) is not int or item["price_credits"] <= 0):
        raise ValueError("invalid conditional item")
    return item["sku"], item["grade"], item["price_credits"]


def _decision(raw, text, rows, targets):
    if not isinstance(raw, str) or len(raw) > 16000:
        raise ValueError("invalid conditional model response")
    model = json.loads(raw)
    required = {"action", "item", "conditions", "assent_span", "product_span"}
    if not isinstance(model, dict) or set(model) not in (required, required | {"info_items"}):
        raise ValueError("invalid conditional decision")
    action, item, conditions, assent = (model[k] for k in ("action", "item", "conditions", "assent_span"))
    product = model["product_span"]
    if (action not in ("conditional_quote", "hold")
            or any(span is not None and not _span(text, span) for span in (assent, product))):
        raise ValueError("invalid conditional assent")
    if (item is not None and (not isinstance(item, dict) or set(item) != {"sku", "grade", "price_credits"}
                              or _identity(item) not in rows)):
        raise ValueError("unknown conditional item")
    info = model.get("info_items", [])
    if not isinstance(info, list) or len(info) > 3:
        raise ValueError("invalid information references")
    identities = []
    for reference in info:
        if (not isinstance(reference, dict) or set(reference) != {"sku", "grade", "price_credits"}
                or _identity(reference) not in rows or _identity(reference) in identities):
            raise ValueError("unknown information reference")
        identities.append(_identity(reference))
    if action == "conditional_quote" and (item is None or assent is None or not conditions
                                                   or product is None and len(targets) != 1):
        raise ValueError("incomplete conditional decision")
    if not isinstance(conditions, list) or len(conditions) > 16:
        raise ValueError("invalid conditional conditions")
    for condition in conditions:
        if not isinstance(condition, dict) or set(condition) != {"source_span", "kind", "operator", "value"}:
            raise ValueError("invalid conditional condition")
        span, kind, operator, value = (condition[k] for k in ("source_span", "kind", "operator", "value"))
        if not _span(text, span) or not isinstance(kind, str):
            raise ValueError("unknown conditional span")
        if kind in TRUE_CONDITIONS:
            valid = operator == "eq" and value is True
        elif kind in NUMERIC_CONDITIONS:
            valid = (isinstance(operator, str) and operator in NUMERIC_CONDITIONS[kind]
                     and type(value) is int and 0 < value <= 10**12)
        elif kind == "grade":
            valid = operator == "eq" and value in ("A", "B", "C")
        else:
            valid = kind == "other" and operator is None and value is None
        if not valid:
            raise ValueError("invalid conditional value")
    return model


class ConditionalCheckout:
    def __init__(self, invoke, *, clock=time):
        self.invoke, self.clock = invoke, clock
        self.last_decision = None

    def answer(self, text, model, *, timeout, model_timeout, broker, public_text, target_skus=()):
        deadline = monotonic() + timeout

        def remaining():
            value = deadline - monotonic()
            if value <= 0:
                raise TimeoutError()
            return value

        prepared = self.invoke({"op": "prepare"}, timeout=remaining())
        if (not isinstance(prepared, dict) or prepared.get("status") != "prepared"
                or prepared.get("payment_request") != NOT_ISSUED
                or not isinstance(prepared.get("snapshot"), str) or not SHA256.fullmatch(prepared["snapshot"])
                or type(prepared.get("observed_at")) is not int or type(prepared.get("valid_until")) is not int
                or not prepared["observed_at"] <= self.clock() < prepared["valid_until"]
                or not isinstance(prepared.get("rows"), list) or len(prepared["rows"]) > 400):
            raise ValueError("invalid conditional preparation")
        source = prepared["rows"]
        fields = {"sku", "name", "grade", "price_credits", "min_price_credits",
                  "kind", "expires_at", "food_expiry_verified"}
        for row in source:
            if (not isinstance(row, dict) or set(row) != fields or not isinstance(row["name"], str)
                    or not isinstance(row["kind"], str) or type(row["food_expiry_verified"]) is not bool
                    or type(row["min_price_credits"]) is not int
                    or not 0 < row["min_price_credits"] <= _identity(row)[2]
                    or row["expires_at"] is not None and (
                        type(row["expires_at"]) not in (int, float)
                        or not 0 < row["expires_at"] <= MAX_EXPIRY_TIMESTAMP)):
                raise ValueError("invalid conditional preparation row")
        rows = {_identity(row) for row in source}
        targets = {sku.upper() for sku in target_skus}
        payload = json.dumps({"inquiry": public_text, "as_of": prepared["observed_at"],
                                  "rows": source, "target_skus": sorted(targets)},
                                 ensure_ascii=False, separators=(",", ":"))
        if len(payload.encode()) > 120000:
            raise ValueError("conditional evidence too large")
        raw = model.complete([{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": payload}],
                             timeout=min(model_timeout, remaining()) if model_timeout is not None else remaining(),
                             max_tokens=1200)
        decision = _decision(raw, public_text, rows, targets)
        self.last_decision = {"action": decision["action"], "info_count": len(decision.get("info_items", [])),
                              "product_inquiry": decision["product_span"] is not None}
        if decision["action"] == "hold" and decision["item"] is None and len(targets) == 1:
            literals = LITERAL_SKU.findall(public_text)
            if len(literals) == 1 and literals[0].upper() in targets:
                matching = [row for row in source if row["sku"].upper() in targets]
                if len(matching) == 1:
                    decision["item"] = {key: matching[0][key] for key in ("sku", "grade", "price_credits")}
                    if decision["product_span"] is None:
                        decision["product_span"] = literals[0]
        if decision["item"] is not None and targets and (len(targets) != 1
                or decision["item"]["sku"].upper() not in targets):
            # Preserve factual references; native independently filters allowed
            # alternatives. A target mismatch must never authorize payment.
            decision["action"] = "hold"
            self.last_decision["target_payment_blocked"] = True
        if not self.clock() < prepared["valid_until"]:
            raise ValueError("conditional preparation expired")
        available = deadline - monotonic()
        if available < 3:
            return {"reply": "확인한 조건으로 발급을 시도할 시간이 부족해 결제서는 발급하지 않았습니다. 다시 요청해 주세요.",
                    "state": "input_required", "data": {"payment_request": NOT_ISSUED.copy()}}
        if available < MIN_EXECUTE_SECONDS:
            decision["action"] = "hold"
            self.last_decision["deadline_payment_blocked"] = True
        private = dict(broker)
        if len(target_skus) == 1:
            private["requested_sku"] = next(iter(target_skus))
        # Native issuer independently verifies coverage, provenance and authority.
        args = {"op": "execute", "snapshot": prepared["snapshot"], "text": text,
                "decision": decision, "broker": private}
        if available < MIN_EXECUTE_SECONDS:
            args["budget_seconds"] = min(12, available - 1)
        return self.invoke(args, timeout=remaining())


TOOL = "conditional_checkout"
FILES = {"logic.py", "test.py", "permission.yml", "forge.json"}
PRIOR_V2 = {
    "logic.py": "17008c6f11a53acaa32d634a91e75d1ffa9c2517998e4710b013dd8572d7b067",
    "test.py": "f7551d26f42088ac2e52ee45b524f234a0f048d5a65a81e320840e047301af42",
    "permission.yml": "e4ccc3316d7a5afe68047022741b6a0c0eeca0676949befc3eba06f52e3d540e",
    "forge.json": "a71fcdd741944a1efcff0b2f7f48fe1b2dcbe7372cf644ad74633b803c964524",
}
SIGN_ONLY = {
    "network": ["market.ourolabs.ai", "rpc-testnet.maroo.io"],
    "write": ["state/r4-benefits", "state/r4-conditional-checkout"],
    "identity": ["shop"],
    "wallet": ["sign", "sign_jwt"],
    "timeout": 45,
}


def pinned_conditional_tool(official, bundle, root, record, read_input, toolbox):
    """Bind the reviewed signer-only tool without publishing it in model tool lists."""
    from hashlib import sha256

    if (not isinstance(record, dict) or set(record) != {"tool", "version", "directory", "files"}
            or record["tool"] != TOOL or record["directory"] != TOOL
            or type(record["version"]) is not int or record["version"] < 4
            or not isinstance(record["files"], dict) or set(record["files"]) != FILES):
        raise ValueError("invalid conditional native binding")
    folder = bundle / TOOL
    prior = root / "tools/.deprecated/conditional_checkout@2"

    def verify():
        blobs = {name: read_input(folder / name) for name in FILES}
        hashes = {name: sha256(content).hexdigest() for name, content in blobs.items()}
        receipt = json.loads(blobs["forge.json"])
        if (hashes != record["files"] or receipt.get("tool") != TOOL or receipt.get("version") != record["version"]
                or receipt.get("sha256") != {name: hashes[name] for name in FILES - {"forge.json"}}):
            raise ValueError("conditional native provenance mismatch")
        permission = official.forge_runner.parse_permission(blobs["permission.yml"].decode("utf-8"))
        if permission.get("version") != record["version"] or permission.get("permission") != SIGN_ONLY:
            raise ValueError("conditional native capability mismatch")
        if any(sha256(read_input(prior / name)).hexdigest() != digest for name, digest in PRIOR_V2.items()):
            raise ValueError("conditional native dependency mismatch")

    verify()

    def invoke(args, *, timeout):
        operation = args.get("op")
        information_only = operation == "execute" and args.get("decision", {}).get("action") == "hold"
        minimum = 3 if information_only else 15 if operation == "execute" else 1
        if operation not in ("prepare", "execute") or timeout < minimum:
            raise ValueError("conditional tool cannot fit the remaining budget")
        verify()
        box = toolbox()
        if box.root != root:
            raise ValueError("conditional toolbox root mismatch")
        result = official.Toolbox.run(box, TOOL, "call", args, d=folder)
        if not result.get("ok") or not isinstance(result.get("result"), dict):
            raise RuntimeError("conditional tool response unavailable")
        return result["result"]

    return invoke
