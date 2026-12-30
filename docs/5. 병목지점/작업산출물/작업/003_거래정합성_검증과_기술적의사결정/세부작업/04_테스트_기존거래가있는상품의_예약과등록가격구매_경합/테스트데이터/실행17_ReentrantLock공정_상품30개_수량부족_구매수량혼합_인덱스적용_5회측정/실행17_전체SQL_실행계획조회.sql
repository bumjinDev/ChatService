-- 세부 작업 04 실행17: 애플리케이션 계정(TOYCHAT_TEST)이 실행한 전체 SQL의 실행 계획 조회
--
-- 하는 일
-- - 실행17_전체SQL_실행통계조회.sql과 같은 조건으로 SQL 목록을 만들고, 목록의 SQL마다 DBMS_XPLAN.DISPLAY_CURSOR를 차례로 실행한다.
-- - 순서도 실행 통계 조회와 같다(총 실행 시간이 긴 순서).
--
-- 사용하는 때
-- - 측정이 끝난 직후, 실행 통계 조회에 이어서 실행한다.
--
-- 실행 방법(SQL Developer)
-- - 접속: system_MiniPc
-- - 이 파일을 열고 「스크립트 실행(F5)」으로 실행하고, 결과를 저장할 디렉터리의 전체 경로를 입력한다(끝에 역슬래시를 붙이지 않는다).
-- - 「전체SQL_실행계획.txt」 파일이 저장된다. 같은 디렉터리에 같은 이름의 파일이 있으면 덮어쓴다.
--
-- 이 파일은 조회만 한다. 이름 없는 PL/SQL 블록이므로 DB에 프로시저를 저장하지 않는다.
-- PL/SQL 블록이나 SET TRANSACTION처럼 실행 계획이 없는 문장은 실행 계획을 가져올 수 없다는 안내가 출력된다.

SET DEFINE ON
SET VERIFY OFF
SET ECHO OFF
SET FEEDBACK OFF
SET LINESIZE 300
SET SERVEROUTPUT ON SIZE UNLIMITED

ACCEPT out_dir CHAR PROMPT '결과를 저장할 디렉터리의 전체 경로: '

SPOOL "&out_dir.\전체SQL_실행계획.txt"
DECLARE
    CURSOR sql_list IS
        SELECT sql_id, child_number, executions,
               ROUND(elapsed_time / 1000000, 3) AS total_sec,
               ROUND(elapsed_time / NULLIF(executions, 0) / 1000, 2) AS avg_ms,
               ROUND(buffer_gets / NULLIF(executions, 0), 1) AS avg_blocks
        FROM v$sql
        WHERE parsing_schema_name = 'TOYCHAT_TEST'
        ORDER BY elapsed_time DESC, sql_id, child_number;
    TYPE sql_table IS TABLE OF sql_list%ROWTYPE;
    items sql_table;
BEGIN
    -- 실행 계획을 조회하는 동안 목록이 바뀌지 않도록 먼저 모두 읽어 둔다.
    OPEN sql_list;
    FETCH sql_list BULK COLLECT INTO items;
    CLOSE sql_list;

    DBMS_OUTPUT.PUT_LINE('SQL ' || items.COUNT || '개');

    FOR i IN 1 .. items.COUNT LOOP
        DBMS_OUTPUT.PUT_LINE(' ');
        DBMS_OUTPUT.PUT_LINE(RPAD('=', 100, '='));
        DBMS_OUTPUT.PUT_LINE('[' || i || '/' || items.COUNT || '] SQL_ID ' || items(i).sql_id
            || ', CHILD_NUMBER ' || items(i).child_number
            || ', EXECUTIONS ' || items(i).executions
            || ', TOTAL_SEC ' || TO_CHAR(items(i).total_sec, 'FM999990.000')
            || ', AVG_MS ' || TO_CHAR(items(i).avg_ms, 'FM999990.00')
            || ', AVG_BLOCKS ' || TO_CHAR(items(i).avg_blocks, 'FM9999990.0'));
        DBMS_OUTPUT.PUT_LINE(RPAD('=', 100, '='));
        BEGIN
            FOR line IN (SELECT plan_table_output AS text
                         FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(items(i).sql_id, items(i).child_number, 'TYPICAL'))) LOOP
                DBMS_OUTPUT.PUT_LINE(line.text);
            END LOOP;
        EXCEPTION
            WHEN OTHERS THEN
                -- 한 SQL에서 오류가 나도 나머지 SQL의 조회를 계속한다.
                DBMS_OUTPUT.PUT_LINE('실행 계획을 조회하지 못했다: ' || SQLERRM);
        END;
    END LOOP;
END;
/
SPOOL OFF

SET SERVEROUTPUT OFF
SET FEEDBACK ON
