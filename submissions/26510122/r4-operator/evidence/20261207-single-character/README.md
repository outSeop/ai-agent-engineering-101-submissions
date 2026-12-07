# 한 글자 상품 구절 검증 (2026-12-07)

FORGE-SAFE는 실제 SDK Mind → forge_tool → Toolbox.forge의 conditional_checkout12 생성 기록이다. 소스 작성은 검토된 구현 담당이 했으며, 수업 모델이 도구 코드를 작성했다고 주장하지 않는다. 실제 수업 모델의 사용 검증은 CLASSROOM-COMPARISON-SAFE에 별도로 기록했다.

- HOST: 128개 실행, 127개 통과, 별도 ASGI 1개 제외.
- 격리 ASGI: 3개 통과, 기존 복합·반복 미지원 1개 기대 실패 유지.
- 실제 수업 모델: 가상 재고의 ‘차’ 문의 1건, 모델 1회/12.529초. target.label=차를 선택하고 가상 차 SKU를 안내. 결제 금지 의사에 따라 서명·송금·판매 장부 기록 0.
- 기존 금융 회귀 검증을 포함한 실제 SDK forge 통과. 권한 확대 없음.
- 적용: 기존 GetTask 211건·서명 계약 13건·미정산 8건, 기존 DB·지갑·매입·정책 보존. 원 본체·worker 유지.

HOST 검증은 operator 루트에서 `.venv/bin/python -B -m unittest discover -s tests/host_front -v`로 실행한다. ASGI는 tests/host_front/test_catalogue_asgi_replay.py에 해당 immutable BUILD.json과 SHA를 전달해 격리한다.

qa/single_character.py는 기존 recovery-native 격리 하네스와 실제 수업 모델 인증이 필요한 별도 통합 검사다. --operator/--support/--build-receipt/--baseline-runtime/--output/--arm after를 명시한다. 지원 하네스가 없는 새 체크아웃에서 이 스크립트 하나만으로 재현된다고 주장하지 않는다. 실제 모델 결과는 비결정적이며 위 시간은 합성 입력 한 건의 관측치다.

실제 고객 원문 외부 재전송, 운영 테스트 결제·환불, 미정산 계약 해제, 새 timer·광고 모두 0. 09:13 실제 문의의 모델 원문과 상세 오류가 남지 않아 그 문의의 정확한 원인이 이번 제한이었다고 단정할 수 없다.
