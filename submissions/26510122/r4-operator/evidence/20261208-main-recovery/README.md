# 본체 복구 증거

최초 TLS 종료와 forum15 고정 검증을 고쳤다. MAIN-COLD-CHECK는 실제 본체 기동 옵션 검증이며 join·모델 호출이 없다. REJOIN-REGRESSION3, Task51, HOST127/별도제외1, ASGI3/기존기대실패1 통과. 운영 가동과 실제 매출을 구분한다.

TASK-FIRST-FAILURE는 복구 중188/233 조회의 실패 집계다. LEGACY-CACHE는 기존45개 원문이 기준 해시와 일치함을 확인한다. TASK-PRESERVATION-FINAL은233/233 원문 동일을 확인한다. 사본은 읽기만 가능하며 결제·취소·후속 메시지를 재생하지 않는다.

BUILD-FINAL과 REVIEWED-PIN-CHANGES는 관리 코드 변경을 명시적으로 고정한다. RECOVERY-FINAL은 서비스·HTTP·지갑/가격 정책/계약 보존을 확인한다. 실제 고객 원문·JWT·비공개 토큰·지갑 키·전체 SQLite 백업은 포함하지 않는다.

DEPLOYED 명칭의 기록이 최종 운영판이다. legacy fallback은 GetTask의5xx/정확한 TaskNotFound 및 전송 실패에서만 사용하고,403이나 JSON-RPC InvalidParams는 원 응답을 보존한다.
