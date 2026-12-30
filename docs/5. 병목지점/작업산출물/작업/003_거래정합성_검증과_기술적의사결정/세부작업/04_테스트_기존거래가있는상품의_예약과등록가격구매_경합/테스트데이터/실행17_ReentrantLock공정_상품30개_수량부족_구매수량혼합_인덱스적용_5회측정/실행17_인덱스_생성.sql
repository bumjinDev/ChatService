-- 세부 작업 04 실행17: 예약 테이블과 대화 테이블의 인덱스 생성
--
-- 하는 일
-- - 구매 요청과 가격 제안 수락 요청이 락을 보유한 동안 실행하는 조회 세 개에 사용할 인덱스 두 개를 만든다.
--     IX_RESERVATION_PRODUCT_STATUS_BUYER    예약 조회(상품, 상태), 예약 조회(상품, 구매자, 상태)
--     IX_CONVERSATION_PRODUCT_BUYER          대화 조회(상품, 구매자)
--
-- 사용하는 때
-- - 실행17(인덱스 적용)의 첫 측정을 준비할 때 한 번 실행한다. 측정 5회를 진행하는 동안 인덱스를 유지한다.
-- - 서버가 요청을 처리하지 않을 때 실행한다. 두 테이블을 변경하는 트랜잭션이 남아 있으면 인덱스를 만들지 못할 수 있다.
--
-- 실행 방법(SQL Developer)
-- - 접속: TOYCHAT_TEST 계정(두 테이블의 소유 계정)
-- - 이 파일을 열고 「스크립트 실행(F5)」으로 실행한다.
--
-- 결과 확인
-- - 마지막 조회에 다섯 행이 출력되고 STATUS가 모두 VALID이면 두 인덱스가 만들어진 것이다.
--
-- 주의
-- - CREATE INDEX는 실행하면 바로 커밋되므로 ROLLBACK으로 취소할 수 없다. 되돌릴 때는 실행17_인덱스_삭제.sql을 실행한다.

CREATE INDEX IX_RESERVATION_PRODUCT_STATUS_BUYER
    ON RESERVATION (PRODUCT_ID, STATUS, BUYER_ID);

CREATE INDEX IX_CONVERSATION_PRODUCT_BUYER
    ON CONVERSATION (PRODUCT_ID, BUYER_ID);

-- 만든 인덱스 확인
SELECT i.TABLE_NAME, i.INDEX_NAME, c.COLUMN_POSITION, c.COLUMN_NAME, i.UNIQUENESS, i.STATUS
FROM USER_INDEXES i
JOIN USER_IND_COLUMNS c ON c.INDEX_NAME = i.INDEX_NAME
WHERE i.INDEX_NAME IN ('IX_RESERVATION_PRODUCT_STATUS_BUYER', 'IX_CONVERSATION_PRODUCT_BUYER')
ORDER BY i.TABLE_NAME, i.INDEX_NAME, c.COLUMN_POSITION;
