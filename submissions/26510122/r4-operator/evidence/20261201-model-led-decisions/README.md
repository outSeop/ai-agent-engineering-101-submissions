# 모델 판단·도구 실행 분리의 증거

- classroom-eight.json: 실제 수업 모델 합성 8건. 각 한 번 판단, 두 임시 결제서 서명. 실제 고객 주문이 아니다.
- production-size-classroom.json: 140행 합성 재고, 한 번의 실제 모델 호출, 지연을 넣은 SDK 발급 검증. 총 실제 수업 모델 호출은 9회다.
- native-*.json/jsonl: 실제 GPT-6.2 Sol의 공식 포지와 원본 SDK 금융 검사 17건. 원가·할인·서명·중복 검증을 별도로 본다.
- final-binding.json: 검증한 HOST/native 각각 네 파일의 바이트 일치, 권한이 붙은 동결 바인딩과 SDK 자식 실행, 변조·중복 거절.
- asgi.json: 고정 모델 출력의 공식 HTTP ASGI 배선 검사다. 실제 모델 의미 판단을 평가한 것으로 세지 않는다. 기존 미지원 문장 기대 실패 한 건을 유지한다.
- activation.json: DB·장부·키·지갑·원가/매입 파일·서비스·109개 GetTask의 보존 여부다. 원본이나 비밀값을 포함하지 않는다.

운영 거래, 합성 모델 검증, 고정 출력 배선 테스트를 합쳐 실적을 만들지 않는다. 실제 고객 원문과 권리·토큰·지갑·DB는 제출하지 않는다. 초기 하네스의 의존 파일 경로 누락은 외부 모델 호출 전에 수정했으며 운영 적용하지 않았다. 이전 버전의 실패 기록은 이전 evidence 디렉터리와 Git 기록에 남아 있다.

실행은 operator 디렉터리의 전용 Python을 사용한다:

    .venv/bin/python -B -m unittest discover -s tests/host_front
    .venv/bin/python -B -m unittest discover -s tests/host_task_state
    .venv/bin/python -B src/r4_operator_host/test_service_recovery_host.py
    .venv/bin/python -B -m unittest discover -s dashboard

ASGI 검사는 네트워크 격리와 해당 BUILD 파일·해시, 새 출력 폴더가 필요하다. 금융 SDK 재현은 기존 원본 SDK와 해시 고정된 의존 파일, 임시 signer와 합성 시장 fixture를 갖춘 환경에서만 한다. 운영 폴더에서 native 테스트를 직접 실행하지 않는다.
