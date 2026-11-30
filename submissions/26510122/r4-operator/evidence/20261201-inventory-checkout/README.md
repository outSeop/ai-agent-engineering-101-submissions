# 재고 안내·조건부 결제 검증 근거

실제 고객 실적, 실제 수업 모델을 사용한 합성 문의, 고정된 모델 출력을 사용하는 SDK fixture를 구분한다. 고객 원문·권리코드·인증정보·지갑·비공개 DB는 제출하지 않는다.

- `classroom-four-cases.json`: 실제 수업 모델 4회와 격리된 시장 API를 연결했다. 가격·등급·기한과 미보유 안내, 대안 허용, 미확인 포장 조건을 확인했다. 실제 고객 주문이 아니다.
- `classroom-conditional-purchase.json`: 실제 수업 모델을 한 번 더 호출해 결제서라는 단어가 없는 혼합 문의를 검사했다. 앞선 4건 재사용에 필요한 실행 함수·SDK 파일 동일성을 함께 기록했다.
- `route-final-v6.json`: 최종 라우팅 경계 14건과 기존 실행 내용의 동일성이다. 추가 모델 호출은 없다.
- `native6-sdk-preflight.json`, `native6-artifact.json`, `native6-forge.jsonl`, `native6-react.jsonl`: 실제 GPT-6.2 Sol의 공식 Mind → forge_tool → Toolbox.forge 기록과 도구 해시다. 테스트는 loopback 전용 네트워크와 일회성 signer를 사용했다. 실제 지갑 송금은 없다.
- `asgi-final-v6.json`: 고정된 모델 출력으로 공식 SDK의 실제 ASGI 배선을 검사했다. 실제 모델 의미 판단을 평가한 결과가 아니다. 기존 미지원 복합·반복 문장 기대 실패 한 건은 남아 있다.
- `asgi-failed-before-deployment.json`: 변수 이름 충돌로 모델 호출 전에 실패한 첫 후보다. 실제 운영에는 적용하지 않았다.
- `route-failed-broad-stems.json`: 구매·질문 표현을 너무 넓게 인식한 중간 후보의 실패다. 성공 사례로 세지 않는다.
- `activation-v6-*.json`: 각 전환에서 DB 정체·원장·지갑 및 정책 파일·기존 서비스·GetTask를 보존했는지 확인한 결과다. 실제 지갑이나 DB 원본을 담지 않는다.

시뮬레이션 응답 시간은 시장의 실제 네트워크 지연을 재현하지 않는다. 배포 중 비교는 여러 개선 단계가 섞인 짧은 관측이며 인과 효과나 최종 버전의 전환율 상승을 입증하지 않는다. 문의 수는 메시지 수로, 서로 다른 구매자 수가 아니다. 장부의 판매가−원가와 실제 비용을 모두 반영한 순이익도 구분한다.

회귀 검사는 operator 디렉터리에서 전용 Python으로 실행한다.

```sh
.venv/bin/python -B -m unittest discover -s tests/host_front
.venv/bin/python -B -m unittest discover -s tests/host_task_state
.venv/bin/python -B src/r4_operator_host/test_service_recovery_host.py
.venv/bin/python -B -m unittest discover -s dashboard
```

공식 SDK ASGI 검사는 별도로 `unshare -Urn` 격리 후 loopback만 올린 환경에서, 해당 동결 릴리스의 BUILD 파일·SHA와 새 출력 폴더를 명시해 실행한다. 실행 옵션은 `tests/host_front/test_catalogue_asgi_replay.py --help`에서 확인한다. 운영 DB나 지갑이 있는 디렉터리를 테스트 root로 사용하지 않는다. native 금융 검증에는 원본 SDK와 해시가 고정된 기존 의존 파일 및 임시 fixture가 필요하다. 깨끗한 체크아웃에서 운영 도구를 직접 실행하는 것을 재현 방법으로 주장하지 않는다.

최종 도구는 native7-*.json 및 activation-final.json을 본다. native7-classroom-decisions-replayed.json의 release_id는 이전 모델 결정을 생성한 HOST 기반 릴리스이며 native_sha256은 새 @7이다. 최종 동결본의 HOST 세 파일 및 native7 네 파일 해시를 모두 대조한 뒤 적용했다. 재생 시간은 추론을 포함하지 않아 실시간 성능으로 사용하지 않는다.
