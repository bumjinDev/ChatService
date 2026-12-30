-- 세부 작업 04 실행17: 애플리케이션 계정(TOYCHAT_TEST)이 실행한 전체 SQL의 실행 통계 조회
--
-- 사용하는 때
-- - 측정이 끝난 직후에 실행한다. 공유 풀에 남아 있는 SQL만 조회되므로, 시간이 지나면 일부가 사라지거나 다른 작업의 SQL이 섞인다.
--
-- 실행 방법(SQL Developer)
-- - 접속: system_MiniPc. TOYCHAT_TEST 계정은 V$SQL을 조회할 권한이 없다.
-- - 이 파일을 열고 「스크립트 실행(F5)」으로 실행하고, CSV 파일을 저장할 디렉터리의 전체 경로를 입력한다(끝에 역슬래시를 붙이지 않는다).
-- - 「전체SQL_실행통계.csv」 파일이 저장된다. 같은 디렉터리에 같은 이름의 파일이 있으면 덮어쓴다.
-- - 화면에서 표로 보려면 SELECT 문에 커서를 두고 「명령문 실행(Ctrl+Enter)」을 사용한다.
--
-- 이 파일은 SELECT만 실행한다. 특정 테이블이나 SQL을 골라내는 조건은 두지 않았다.
--
-- 열의 뜻
-- - CHILD_NUMBER      SQL_ID가 같아도 실행 계획이 따로 만들어지면 번호가 나뉜다
-- - EXECUTIONS        실행 횟수
-- - PARSE_CALLS       파싱을 요청한 횟수(하드 파싱과 소프트 파싱의 합)
-- - TOTAL_SEC         총 실행 시간(초)
-- - AVG_MS            1회당 평균 실행 시간(밀리초)
-- - BUFFER_GETS       읽은 블록 수의 합
-- - AVG_BLOCKS        1회당 읽은 블록 수
-- - ROWS_PROCESSED    조회하거나 변경한 행 수의 합
-- - LAST_ACTIVE_TIME  마지막으로 실행된 시각
-- - SQL_TEXT          SQL 원문의 앞 1,000자

SET DEFINE ON
SET VERIFY OFF
SET ECHO OFF
SET FEEDBACK OFF

ACCEPT out_dir CHAR PROMPT 'CSV 파일을 저장할 디렉터리의 전체 경로: '

SET SQLFORMAT csv

SPOOL "&out_dir.\전체SQL_실행통계.csv"
SELECT sql_id AS SQL_ID,
       child_number AS CHILD_NUMBER,
       executions AS EXECUTIONS,
       parse_calls AS PARSE_CALLS,
       ROUND(elapsed_time / 1000000, 3) AS TOTAL_SEC,
       ROUND(elapsed_time / NULLIF(executions, 0) / 1000, 2) AS AVG_MS,
       buffer_gets AS BUFFER_GETS,
       ROUND(buffer_gets / NULLIF(executions, 0), 1) AS AVG_BLOCKS,
       rows_processed AS ROWS_PROCESSED,
       TO_CHAR(last_active_time, 'YYYY-MM-DD HH24:MI:SS') AS LAST_ACTIVE_TIME,
       sql_text AS SQL_TEXT
FROM v$sql
WHERE parsing_schema_name = 'TOYCHAT_TEST'
ORDER BY elapsed_time DESC, sql_id, child_number;
SPOOL OFF

SET SQLFORMAT default
SET FEEDBACK ON
