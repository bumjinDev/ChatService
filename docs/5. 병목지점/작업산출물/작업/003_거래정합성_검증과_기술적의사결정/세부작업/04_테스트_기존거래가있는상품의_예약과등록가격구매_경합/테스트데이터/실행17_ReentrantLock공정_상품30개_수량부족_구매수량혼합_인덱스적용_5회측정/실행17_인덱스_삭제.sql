-- 세부 작업 04 실행17: 예약 테이블과 대화 테이블의 인덱스 삭제
--
-- 하는 일
-- - 실행17_인덱스_생성.sql로 만든 인덱스 두 개를 삭제해 인덱스를 적용하기 전의 구성으로 되돌린다.
-- - 인덱스만 삭제한다. 테이블과 저장된 데이터는 변경하지 않는다.
--
-- 사용하는 때
-- - 인덱스가 없는 구성으로 되돌려야 할 때만 실행한다. 실행17의 측정 5회를 진행하는 동안에는 실행하지 않는다.
-- - 서버가 요청을 처리하지 않을 때 실행한다.
--
-- 실행 방법(SQL Developer)
-- - 접속: TOYCHAT_TEST 계정(두 테이블의 소유 계정)
-- - 이 파일을 열고 「스크립트 실행(F5)」으로 실행한다.
--
-- 결과 확인
-- - 마지막 조회에 출력되는 행이 없으면 두 인덱스가 모두 삭제된 것이다.
--
-- 주의
-- - DROP INDEX는 실행하면 바로 커밋되므로 ROLLBACK으로 취소할 수 없다. 다시 적용할 때는 실행17_인덱스_생성.sql을 실행한다.

DROP INDEX IX_RESERVATION_PRODUCT_STATUS_BUYER;

DROP INDEX IX_CONVERSATION_PRODUCT_BUYER;

-- 남아 있는 인덱스 확인
SELECT TABLE_NAME, INDEX_NAME, STATUS
FROM USER_INDEXES
WHERE INDEX_NAME IN ('IX_RESERVATION_PRODUCT_STATUS_BUYER', 'IX_CONVERSATION_PRODUCT_BUYER')
ORDER BY TABLE_NAME, INDEX_NAME;
