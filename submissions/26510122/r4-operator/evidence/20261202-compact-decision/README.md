# 입력 압축·실패 구분 증거

- `paired-class-model.json`: 실제 수업 모델의 합성4건×기존/압축8회. 전체133행의 복원 해시, 원가 하한·포장 증빙·거절·대안 결과와 시간이다. 운영 고객 문의나 정산이 아니다.
- `frozen-replay.json`: 최종 동결 파일63개와 로드 경로를 확인한 뒤 기록된 실제 모델 결정을 재생했다. 새 외부 호출0이며 속도 평가가 아니다.
- `offline-actual-evidence.json`: 실제 실패 입력을 외부에 보내지 않고 두 직렬화 결과의 원문·필드·행 동일성만 비교했다. 실제 모델 판단 검증이 아니다.
- `regression.json`: HOST17/front87/task48과 별도 ASGI3통과/1기대실패. ASGI의 Stub은 배선 검사로만 해석한다.
- `dashboard-qa.json`, `dashboard-activation.json`: 대시보드20테스트·합성 DOM·기존 필드/집계 보존 및 실제 과거33.01초 문의의 model_timeout 분리. 실제 브라우저 검증은 아니다.
- `activation.json`: DB·서명 계약·원 금융 도구·정책·매입·지갑·GetTask129건을 보존한 engine 전환.
- `post-status.json`: 적용 직후 실제 문의0이며 효과 미확인. 이전 가격정책 릴리스의 실제 거래를 압축 효과로 계산하지 않는다. `actual_profit=null`인 값은 실이익으로 주장하지 않는다.

실험·포지·이전 실패와 루프백 미설정 실패는 비공개 runtime에서 보존했다. 공개 기록에는 고객 원문, 권리코드, 결제 JWT, 서명 키·시드, 토큰, DB를 넣지 않았다. 모델30초/전체40초 제한과 출력1800토큰은 그대로다.
