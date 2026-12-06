# 검증 중 남긴 사항

- 첫 빌드는 공유 마스킹 파일을 dashboard/에서 직접 참조해, 유지보수 소스는 src/ 또는 deploy/여야 한다는 builder 검증에 막혔다. source를 src/r4_operator_host/dialogue_privacy.py로 두고 dashboard에는 같은 바이트를 배포하는 방식으로 수정했다. 원래 실패 명세는 로컬에 보존했다.
- 그 직후 두 QA 명령도 아직 없는 build receipt를 참조해 시작 전 실패했다. 실행 성공으로 세지 않았다. 성공한 빌드 이후 SDK A2A와 격리 ASGI 검사를 각각 다시 수행했다.
- Windows Node의 WSL UNC 경로 직접 접근은 실패했다. 같은 app.js 바이트를 작업 디렉터리로 복사해 node --check를 통과했다. 이 파일 접근 실패는 자바스크립트 구문 오류가 아니다.
