# 최종73fec 독립 SDK 검증 — 공개용 안전 파생 자료

production snapshot/sidecar supplier와 genuine renderer를 그대로 연결한 SDK18/18이 최종 BUILD SHA에서 통과했다. 오프라인 실제 문의 입력의 모델 선택은 모두 합성 대역이다. 첫 선택은 기록된 공개 결과에서 재구성했으며, 원 API 응답·자연어 판단을 재생했다고 주장하지 않는다. 최근 첫 두 요청의 같은 task/context와 이후 요청의 별도 task/context는 해시 관계 증거로 확인했다. 이전08:27 사례는 SDK에서 같은 task로 묶은 구조이며 당시 동일인·task를 시간으로 추론하지 않는다.

세 양성 경로는 genuine 공개 facts와 미발급 설명, 별도의 깨끗한 구매, 원 dispatcher의 임시키 JWT 서명·가상예약1, 원 정산증거 reconcile·기준가1%·7일, 중복 적립0, 원 GetTask의 정확한 JWT 복구를 확인했다. SDK 동일요청 재응답은 같은 JWT를 직접 반환하지 않았지만 원 already_dispatched 계약과 GetTask 복구를 유지했고 별도 같은상품 요청도 추가 예약하지 않았다. 실제 첫구매5% worker는 시험하지 않았다. 실제 돈·월렛 키·운영 DB는 사용하지 않았다.

source SHA 음성2건의 초기 실패는 trusted rows 대역이 production SHA 검사를 생략한 외부 QA adapter 문제다. 최초16/18과 두 실패 해시는 보존하고, 업무 소스·오라클을 바꾸지 않고 실제 supplier로 연결해18/18을 확인했다. 최종73fec에서도 같은18건을 다시 실행했다.

실제 고객 원문 외부 모델 전송은 자동 검토에서 실행 전 거절돼0회이고 특정승인이 대기 중이다. 완전히 새 합성/public-only 문의는 다른 공개상품·새 task·빈 history에서 실제 수업모델 hold1/buy1을 실행했다. 실제 explain_checkout_hold와 quote_and_send 선택 후 같은 SDK·가상 발급·정산 경로가 통과했다. 원 실패 문의의 자연어 판단 성공으로 합치지 않는다. 이 시험의 첫 일반선택도 대역이므로, 일반 Decisions 품질은 부모의 별도 owned 양성·제외음성 probe 결과로 판단한다. 과거50b 일반조회 실패와19339 provider 오류를 숨기지 않는다.

카탈로그138행/stock-state139행 전체를 동결하고 SDK용으로 모든 시간 필드에 같은 delta를 적용했다. SDK 시계는 변경하지 않았다. 역사적 재고·가용성을 복원한 시험이 아니다. 개별 Model/SDK 시간은 같은 비교 실험이 아니므로 속도 개선·전환 효과를 주장하지 않는다. 원50b·19339 결과는 별도로 보존했다. 새 빌드는 inquiry_selector.py만 바꾸고 나머지 runtime Python·core·native bytes를 보존했다.

고객 원문·이름·원 task/context ID·모델 원응답/추론·인증·주소·JWT·비공개 BUILD 절대경로는 이 공개 자료에 없다. private fixture와 하네스는 공개 복사하지 않고 SHA만 제공하므로, 이 묶음만으로 실제 원문 fullSDK를 공개 재현한다고 주장하지 않는다. 공개 단위시험과 비공개 전체경로 시험은 별도다. QA는 배포·서비스·금융 소스를 변경하지 않았다.
