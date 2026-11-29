# 독립 QA 결과

INDEX-SAFE.txt의 7행은 모델·API 추가 호출 없이 수행한 격리 검증이다. 업무 소스는 수정하지 않았다. 실제 매입·판매·정산 성공이나 금융 운영 준비 완료를 증명하지 않는다.

커널6개는 원본 StockFixture의 전체 SQLite 스키마와 실제 원8 후보/재무 함수를 실행했다. 별도 결합 시험은 공식 Toolbox ordinary call로 genuine recorder가 만든 SQL 및 summary를 그대로 stock9→원8 후보 함수에 전달했다. testing flag 수동 설정과 _TEST_WORLD 우회는 사용하지 않았다. 원8 소스는 읽고 격리 fixture에서 함수 실행했으며 운영 context/quote/send와 운영 DB를 호출하지 않았다.

마스킹 검증은 합성 completed turn을 collect_once에 넣은 Model 대역 시험이다. 원 Broker 여섯 패턴과 행동 동등, recorder·질문해시 전 제거, 상품·가격조건 보존을 확인했다. 테스트 당시40161fb0와 현재1944c720의 차이는 SYSTEM prompt AST 하나이며 모든 함수가 같다. 실제 provider 해석 품질은 root의 별도 시험이다. 복사 직전 이전 SHA 고정검사가 경합을 발견해 멈춘 사실은 source-pin-race-safe.json에 보존했다.

5629행 전체 공개 카탈로그는 고정된 과거 관측이며 현재 API/과거 고객시점 재고와 같다고 주장하지 않는다. 요청은 soft priority이며 paid-sales proven 또는 금융 권한이 아니다. late제외는 후속summary/새priority용이며 이미 승인된 계획을 소급 변경하지 않는다. request_events는 DB에 기록된 상품event 수다. raw 전체문의·고유인원은 별도이며 any_of 상품별 건수는 합산할 수 없다. offered/held/checkout은 paid/settled가 아니다.

## 재현

OPERATOR는 검토된 제출 root, CATALOGUE는 결과 JSON의 SHA와 같은 전체 공개 카탈로그 파일이다. 각 output은 새 OPERATOR/runtime 하위 디렉터리다. 원8 fixture는 형제 round-4/codex-r4에서 읽는다. 실제 DB/키를 복사하지 않는다. 테스트 금융값은 가상이며 실제 비용·이익 검증이 아니다.

```sh
unshare -Urn "$OPERATOR/.venv/bin/python" -B test_stock9_parent8_kernel.py --operator "$OPERATOR" --source "$OPERATOR/deploy/demand_stock_native_v9/tools/stock_procurement" --catalogue "$CATALOGUE" --output "$OPERATOR/runtime/reproduce-stock9"
unshare -Urn "$OPERATOR/.venv/bin/python" -B test_demand_SQL_to_stock9.py --operator "$OPERATOR" --recorder "$OPERATOR/deploy/customer_demand_native_v1/tools/customer_demand" --stock "$OPERATOR/deploy/demand_stock_native_v9/tools/stock_procurement" --catalogue "$CATALOGUE" --output "$OPERATOR/runtime/reproduce-demand-sql"
unshare -Urn "$OPERATOR/.venv/bin/python" -B test_host_mask_boundary.py --operator "$OPERATOR" --output "$OPERATOR/runtime/reproduce-demand-mask"
```

세 script는 외부 테스트 어댑터다. 원문 고객 입력/실제 모델 응답/비공개 추론/운영 DB/키/JWT는 이 패키지에 없다. 원 비공개 실패와 기존 증거는 보존했다. 새 테스트·서비스·실제 금융 변경은 하지 않았다.
