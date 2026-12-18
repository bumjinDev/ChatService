-- 세부 작업 04 실행10 「ReentrantLock 공정·비공정 모드 비교 3차(비공정 모드, 집중 상품 80% · 수량 충분)」의 읽기 전용 확인 조회
--
-- 사용하는 때
-- - 측정 전에 한 번(준비 계획이 끝난 뒤의 DB 상태), 측정 종료 후에 한 번 실행한다.
--
-- 실행 방법(SQL Developer)
-- - 이 파일을 열고 「스크립트 실행(F5)」으로 실행한다. 「명령문 실행(Ctrl+Enter)」으로는 CSV 파일이 저장되지 않는다.
-- - 실행하면 입력 창이 세 번 표시된다.
--     회원 ID 구분값    준비 계획의 memberTag. 예: rl03
--     조회 시점         측정전 또는 종료후. CSV 파일 이름의 앞부분이 된다
--     저장할 디렉터리    CSV 파일을 저장할 디렉터리의 전체 경로. 이미 있는 디렉터리여야 하고, 끝에 역슬래시를 붙이지 않는다
-- - 조회 결과마다 「{조회 시점}_DB_{내용}.csv」 파일 하나가 저장된다(모두 10개).
-- - 같은 디렉터리에 같은 조회 시점으로 다시 실행하면 이미 있는 CSV 파일을 덮어쓴다. 조회 시점마다 한 번만 실행한다.
--
-- 조회 대상
-- - 판매자 ID 또는 회원 ID가 「{회원 ID 구분값}_」으로 시작하는 상품, 가격 제안, 예약, 주문, 지갑, 잔액 변동, 대화
-- - 상품 구분(단일 상품, 집중 상품, 분산 상품)은 상품 이름의 끝부분과 준비 계획이 만든 {memberTag}_상품.csv로 확인한다
-- - 기존 예약은 준비 계획이 기존 예약자(회원 ID 「{회원 ID 구분값}_reserved」로 시작)에게 만든 예약이고, 신규 예약은 측정 중 가격 제안 수락으로 만든 예약이다
--
-- 이 파일은 SELECT만 실행한다. 첫 문장으로 읽기 전용 트랜잭션을 시작하고, 마지막에 ROLLBACK으로 끝낸다.
-- 읽기 전용 트랜잭션 안의 조회는 모두 트랜잭션을 시작한 시점의 데이터를 조회한다.
-- 시각 열은 DB에 저장된 값(UTC)을 그대로 출력한다.
-- 유효 예약은 예약 중(ACTIVE)이면서 만료 시각이 DB의 현재 시각(UTC)보다 뒤인 예약이다.
-- 거래 스케줄러가 비활성화되어 있으면 만료 시각이 지난 예약도 예약 중(ACTIVE)으로 남는다.
-- 그래서 상품별 수량 대조에는 예약 중인 예약의 수량과 유효 예약의 수량을 둘 다 출력한다.

SET DEFINE ON
SET ESCAPE OFF
SET VERIFY OFF
SET ECHO OFF
SET FEEDBACK OFF

ACCEPT tag CHAR PROMPT '회원 ID 구분값(예: rl03): '
ACCEPT phase CHAR PROMPT '조회 시점(측정전 또는 종료후): '
ACCEPT out_dir CHAR PROMPT 'CSV 파일을 저장할 디렉터리의 전체 경로: '

SET SQLFORMAT csv

SET TRANSACTION READ ONLY;

-- 0. 조회 시각(UTC)과 입력한 값
SPOOL "&out_dir.\&phase._DB_조회시각.csv"
SELECT TO_CHAR(SYS_EXTRACT_UTC(SYSTIMESTAMP), 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS DB_NOW_UTC,
       '&tag' AS MEMBER_TAG,
       '&phase' AS QUERY_PHASE
FROM DUAL;
SPOOL OFF

-- 1. 상품
SPOOL "&out_dir.\&phase._DB_상품.csv"
SELECT PRODUCT_ID, SELLER_ID, NAME, CATEGORY, PRICE, INITIAL_QUANTITY, REMAINING_QUANTITY, STATUS,
       TO_CHAR(CREATED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS CREATED_AT,
       TO_CHAR(SOLD_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS SOLD_AT
FROM PRODUCT
WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY PRODUCT_ID;
SPOOL OFF

-- 2. 가격 제안(측정 중 수락 요청의 대상과 기존 예약자의 제안)
SPOOL "&out_dir.\&phase._DB_가격제안.csv"
SELECT OFFER_ID, CONVERSATION_ID, PRODUCT_ID, BUYER_ID, SELLER_ID, AMOUNT, QUANTITY, STATUS, REQUEST_ID,
       TO_CHAR(CREATED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS CREATED_AT,
       TO_CHAR(RESPONDED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS RESPONDED_AT,
       CASE WHEN BUYER_ID LIKE '&tag.\_reserved%' ESCAPE '\' THEN '기존 예약자' ELSE '제안자' END AS OFFERER_KIND
FROM PRICE_OFFER
WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY OFFER_ID;
SPOOL OFF

-- 3. 예약(기존 예약과 신규 예약의 구분, 유효 여부 포함)
SPOOL "&out_dir.\&phase._DB_예약.csv"
SELECT RESERVATION_ID, PRODUCT_ID, CONVERSATION_ID, BUYER_ID, SELLER_ID, OFFER_ID, QUANTITY, STATUS,
       TO_CHAR(RESERVED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS RESERVED_AT,
       TO_CHAR(EXPIRES_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS EXPIRES_AT,
       TO_CHAR(ENDED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS ENDED_AT,
       RELEASED_BY, FULFILLED_ORDER_ID,
       CASE WHEN BUYER_ID LIKE '&tag.\_reserved%' ESCAPE '\' THEN '기존 예약' ELSE '신규 예약' END AS RESERVATION_KIND,
       CASE WHEN STATUS = 'ACTIVE' AND EXPIRES_AT > SYS_EXTRACT_UTC(SYSTIMESTAMP) THEN '유효' ELSE '유효 아님' END AS VALID_NOW
FROM RESERVATION
WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY RESERVATION_ID;
SPOOL OFF

-- 4. 주문(결제 요청이 성공하면 한 건씩 생성된다. REQUEST_ID는 JMeter가 전송한 결제 요청 ID다)
SPOOL "&out_dir.\&phase._DB_주문.csv"
SELECT ORDER_ID, PRODUCT_ID, BUYER_ID, SELLER_ID, QUANTITY, UNIT_PRICE, PAID_AMOUNT, PRICE_SOURCE, OFFER_ID,
       SHIPPING_STATUS, TRADE_STATUS,
       TO_CHAR(CONFIRMED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS CONFIRMED_AT,
       TO_CHAR(SHIP_DEADLINE_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS SHIP_DEADLINE_AT,
       REQUEST_ID
FROM PURCHASE_ORDER
WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY ORDER_ID;
SPOOL OFF

-- 5. 지갑의 잔액(회원 ID 구분값이 같은 회원 가운데 지갑이 있는 회원)
SPOOL "&out_dir.\&phase._DB_잔액.csv"
SELECT MEMBER_ID, BALANCE,
       TO_CHAR(UPDATED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS UPDATED_AT
FROM WALLET
WHERE MEMBER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY MEMBER_ID;
SPOOL OFF

-- 6. 잔액 변동 내역(충전과 결제, 주문 연결)
SPOOL "&out_dir.\&phase._DB_잔액변동.csv"
SELECT TRANSACTION_ID, MEMBER_ID, TYPE, AMOUNT, BALANCE_AFTER, ORDER_ID, REQUEST_ID,
       TO_CHAR(CREATED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS CREATED_AT
FROM BALANCE_TRANSACTION
WHERE MEMBER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY MEMBER_ID, TRANSACTION_ID;
SPOOL OFF

-- 7. 대화(제안자와 기존 예약자의 대화는 준비 단계에서, 결제용 구매자의 대화는 결제 처리 중에 생성된다)
SPOOL "&out_dir.\&phase._DB_대화.csv"
SELECT CONVERSATION_ID, PRODUCT_ID, BUYER_ID, SELLER_ID, CREATED_BY_SYSTEM,
       TO_CHAR(CREATED_AT, 'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS CREATED_AT
FROM CONVERSATION
WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY CONVERSATION_ID;
SPOOL OFF

-- 8. 상품별 수량 대조(상품 1개가 한 행)
-- 판매 수량 초과(OVER_SALE): 주문 수량 합계 + 유효 예약 수량 합계가 최초 수량보다 크면 「초과」
-- 판매 수량 초과(OVER_SALE_BY_ACTIVE_RSV): 주문 수량 합계 + 예약 중인 예약의 수량 합계가 최초 수량보다 크면 「초과」
-- 남은 수량 불일치(REMAINING_CHECK): 저장된 남은 수량이 최초 수량 − 주문 수량 합계와 다르면 「다름」
-- 거래 가능 수량(AVAILABLE_BY_VALID_RSV): 저장된 남은 수량 − 유효 예약 수량 합계
-- 기존 예약 유효 수량(EXISTING_VALID_RSV_QTY)과 신규 예약 유효 수량(NEW_VALID_RSV_QTY)은 유효 예약 수량을 예약의 종류별로 나눈 값이다
SPOOL "&out_dir.\&phase._DB_상품별수량대조.csv"
SELECT p.PRODUCT_ID, p.SELLER_ID, p.NAME, p.INITIAL_QUANTITY, p.REMAINING_QUANTITY, p.STATUS,
       NVL(o.ORDER_COUNT, 0) AS ORDER_COUNT,
       NVL(o.ORDER_QTY, 0) AS ORDER_QTY,
       NVL(r.ACTIVE_RSV_COUNT, 0) AS ACTIVE_RSV_COUNT,
       NVL(r.ACTIVE_RSV_QTY, 0) AS ACTIVE_RSV_QTY,
       NVL(r.VALID_RSV_COUNT, 0) AS VALID_RSV_COUNT,
       NVL(r.VALID_RSV_QTY, 0) AS VALID_RSV_QTY,
       NVL(r.EXISTING_VALID_RSV_QTY, 0) AS EXISTING_VALID_RSV_QTY,
       NVL(r.NEW_VALID_RSV_QTY, 0) AS NEW_VALID_RSV_QTY,
       p.REMAINING_QUANTITY - NVL(r.VALID_RSV_QTY, 0) AS AVAILABLE_BY_VALID_RSV,
       NVL(o.ORDER_QTY, 0) + NVL(r.VALID_RSV_QTY, 0) AS ORDER_PLUS_VALID_RSV,
       CASE WHEN NVL(o.ORDER_QTY, 0) + NVL(r.VALID_RSV_QTY, 0) > p.INITIAL_QUANTITY THEN '초과' ELSE '이하' END AS OVER_SALE,
       NVL(o.ORDER_QTY, 0) + NVL(r.ACTIVE_RSV_QTY, 0) AS ORDER_PLUS_ACTIVE_RSV,
       CASE WHEN NVL(o.ORDER_QTY, 0) + NVL(r.ACTIVE_RSV_QTY, 0) > p.INITIAL_QUANTITY THEN '초과' ELSE '이하' END AS OVER_SALE_BY_ACTIVE_RSV,
       p.INITIAL_QUANTITY - NVL(o.ORDER_QTY, 0) AS REMAINING_BY_ORDERS,
       CASE WHEN p.REMAINING_QUANTITY = p.INITIAL_QUANTITY - NVL(o.ORDER_QTY, 0) THEN '같음' ELSE '다름' END AS REMAINING_CHECK,
       NVL(c.CONVERSATION_COUNT, 0) AS CONVERSATION_COUNT
FROM PRODUCT p
LEFT JOIN (SELECT PRODUCT_ID, COUNT(*) AS ORDER_COUNT, SUM(QUANTITY) AS ORDER_QTY
           FROM PURCHASE_ORDER
           WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
           GROUP BY PRODUCT_ID) o ON o.PRODUCT_ID = p.PRODUCT_ID
LEFT JOIN (SELECT PRODUCT_ID,
                  COUNT(CASE WHEN STATUS = 'ACTIVE' THEN 1 END) AS ACTIVE_RSV_COUNT,
                  SUM(CASE WHEN STATUS = 'ACTIVE' THEN QUANTITY ELSE 0 END) AS ACTIVE_RSV_QTY,
                  COUNT(CASE WHEN STATUS = 'ACTIVE' AND EXPIRES_AT > SYS_EXTRACT_UTC(SYSTIMESTAMP) THEN 1 END) AS VALID_RSV_COUNT,
                  SUM(CASE WHEN STATUS = 'ACTIVE' AND EXPIRES_AT > SYS_EXTRACT_UTC(SYSTIMESTAMP) THEN QUANTITY ELSE 0 END) AS VALID_RSV_QTY,
                  SUM(CASE WHEN STATUS = 'ACTIVE' AND EXPIRES_AT > SYS_EXTRACT_UTC(SYSTIMESTAMP)
                            AND BUYER_ID LIKE '&tag.\_reserved%' ESCAPE '\' THEN QUANTITY ELSE 0 END) AS EXISTING_VALID_RSV_QTY,
                  SUM(CASE WHEN STATUS = 'ACTIVE' AND EXPIRES_AT > SYS_EXTRACT_UTC(SYSTIMESTAMP)
                            AND BUYER_ID NOT LIKE '&tag.\_reserved%' ESCAPE '\' THEN QUANTITY ELSE 0 END) AS NEW_VALID_RSV_QTY
           FROM RESERVATION
           WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
           GROUP BY PRODUCT_ID) r ON r.PRODUCT_ID = p.PRODUCT_ID
LEFT JOIN (SELECT PRODUCT_ID, COUNT(*) AS CONVERSATION_COUNT
           FROM CONVERSATION
           WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
           GROUP BY PRODUCT_ID) c ON c.PRODUCT_ID = p.PRODUCT_ID
WHERE p.SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
ORDER BY p.PRODUCT_ID;
SPOOL OFF

-- 9. 건수 집계(확인 항목마다 한 행). 행마다 무엇을 센 것인지 문장으로 출력한다
-- 예약과 주문은 「전체」 행을 항상 출력해, 0건인 경우에도 행이 남게 한다
-- 상태 이름을 정해 두지 않은 값은 DB에 저장된 값을 그대로 출력한다
-- 보낸 요청 수와 기대 결과는 이 조회로 알 수 없다. 배정 파일과 요청별 결과 파일을 함께 대조한다
SPOOL "&out_dir.\&phase._DB_건수집계.csv"
SELECT CHECK_ITEM AS "확인 항목", ROW_COUNT AS "건수"
FROM (
    SELECT 1 AS SORT_GROUP, REMAINING_QUANTITY AS SORT_VALUE,
           '상품: 남은 수량이 ' || TO_CHAR(REMAINING_QUANTITY) || '개인 상품' AS CHECK_ITEM, COUNT(*) AS ROW_COUNT
    FROM PRODUCT WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY REMAINING_QUANTITY
    UNION ALL
    SELECT 2, CASE STATUS WHEN 'ACCEPTED' THEN 1 WHEN 'PENDING' THEN 2 ELSE 3 END,
           '가격 제안: ' || CASE STATUS WHEN 'ACCEPTED' THEN '수락됨(ACCEPTED)' WHEN 'PENDING' THEN '대기(PENDING)' ELSE STATUS END,
           COUNT(*)
    FROM PRICE_OFFER WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY STATUS
    UNION ALL
    SELECT 3, 0, '예약: 전체', COUNT(*)
    FROM RESERVATION WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
    UNION ALL
    SELECT 3, CASE STATUS WHEN 'ACTIVE' THEN 1 ELSE 2 END,
           '예약: ' || CASE STATUS WHEN 'ACTIVE' THEN '예약 중(ACTIVE)' ELSE STATUS END, COUNT(*)
    FROM RESERVATION WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY STATUS
    UNION ALL
    SELECT 3, 3, '예약: 기존 예약(기존 예약자)', COUNT(*)
    FROM RESERVATION WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' AND BUYER_ID LIKE '&tag.\_reserved%' ESCAPE '\'
    UNION ALL
    SELECT 3, 4, '예약: 신규 예약(측정 중 수락)', COUNT(*)
    FROM RESERVATION WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' AND BUYER_ID NOT LIKE '&tag.\_reserved%' ESCAPE '\'
    UNION ALL
    SELECT 4, 0, '주문: 전체', COUNT(*)
    FROM PURCHASE_ORDER WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\'
    UNION ALL
    SELECT 4, CASE TRADE_STATUS WHEN 'IN_PROGRESS' THEN 1 ELSE 2 END,
           '주문: ' || CASE TRADE_STATUS WHEN 'IN_PROGRESS' THEN '거래 진행 중(IN_PROGRESS)' ELSE TRADE_STATUS END, COUNT(*)
    FROM PURCHASE_ORDER WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY TRADE_STATUS
    UNION ALL
    SELECT 5, BALANCE, '결제용 구매자 지갑: 잔액 ' || TO_CHAR(BALANCE, 'FM999,999,999,990') || '원', COUNT(*)
    FROM WALLET WHERE MEMBER_ID LIKE '&tag.\_paybuyer%' ESCAPE '\' GROUP BY BALANCE
    UNION ALL
    SELECT 6, CASE TYPE WHEN 'CHARGE' THEN 1 WHEN 'PURCHASE' THEN 2 ELSE 3 END,
           '잔액 변동: ' || CASE TYPE WHEN 'CHARGE' THEN '충전(CHARGE)' WHEN 'PURCHASE' THEN '결제 차감(PURCHASE)' ELSE TYPE END,
           COUNT(*)
    FROM BALANCE_TRANSACTION WHERE MEMBER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY TYPE
    UNION ALL
    SELECT 7, CREATED_BY_SYSTEM,
           '대화: ' || CASE CREATED_BY_SYSTEM WHEN 0 THEN '제안자 또는 기존 예약자가 생성' WHEN 1 THEN '결제 처리 중 서버가 생성'
                            ELSE '시스템 생성 여부 ' || TO_CHAR(CREATED_BY_SYSTEM) END,
           COUNT(*)
    FROM CONVERSATION WHERE SELLER_ID LIKE '&tag.\_%' ESCAPE '\' GROUP BY CREATED_BY_SYSTEM
)
ORDER BY SORT_GROUP, SORT_VALUE, CHECK_ITEM;
SPOOL OFF

ROLLBACK;

SET SQLFORMAT default
SET FEEDBACK ON
