-- 세부 작업 04 실행08 「ReentrantLock 공정·비공정 모드 비교 1차(비공정 모드, 상품 1개 · 수량 충분)」의 DB 대기 이벤트와 CPU 사용 시간 수집 조회
--
-- 사용하는 때
-- - 측정 계획의 Start를 누르기 직전에 한 번 실행한다. 약 1초 간격으로 지정한 횟수만큼 조회하고, 모두 끝난 뒤 결과를 출력한다.
--
-- 실행 방법(SQL Developer)
-- - V$SYSTEM_EVENT와 V$SYS_TIME_MODEL을 조회할 수 있는 계정으로 접속하고, 이 파일을 「스크립트 실행(F5)」으로 실행한다.
-- - 실행하면 입력 창이 세 번 표시된다.
--     회원 ID 구분값    준비 계획의 memberTag. 예: rl01i. CSV 파일 이름의 앞부분이 된다
--     수집 횟수         측정할 때는 240(약 4분). 측정 전에 동작을 확인할 때는 5
--     저장할 디렉터리    CSV 파일을 저장할 디렉터리의 전체 경로. 이미 있는 디렉터리여야 하고, 끝에 역슬래시를 붙이지 않는다
-- - 「{회원 ID 구분값}_DB대기이벤트.csv」 파일 하나가 저장된다. 같은 디렉터리에 다시 실행하면 덮어쓴다.
--
-- 출력 열
-- - 시각: 조회한 시각(한국 시간). 「합계」 행은 수집을 시작한 때부터 끝날 때까지의 값이다
-- - 조회 간격(초): 직전 조회부터 이번 조회까지의 시간
-- - 항목: 「CPU 사용 시간」 또는 대기 이벤트 이름
-- - 증가 횟수: 조회 간격 동안 늘어난 대기 횟수. CPU 사용 시간에는 값이 없다
-- - 증가 시간(ms): 조회 간격 동안 늘어난 시간. 대기 시간은 모든 세션의 합계다
-- - 사용한 CPU 코어 수: CPU 사용 시간 ÷ 조회 간격. CPU 사용 시간 행에만 있다
-- 대기 이벤트는 대기 등급(WAIT_CLASS)이 Idle이 아니고, 조회 간격 동안 10 ms 이상 늘어난 것만 출력한다. 「합계」에는 많이 늘어난 순서로 10개를 출력한다.
--
-- 이 파일은 데이터를 조회만 하고 테이블을 만들거나 데이터를 변경하지 않는다.

SET DEFINE ON
SET ESCAPE OFF
SET VERIFY OFF
SET ECHO OFF
SET FEEDBACK OFF
SET SERVEROUTPUT ON SIZE UNLIMITED

ACCEPT tag CHAR PROMPT '회원 ID 구분값(예: rl01i): '
ACCEPT sample_count CHAR PROMPT '수집 횟수(측정 240, 동작 확인 5): '
ACCEPT out_dir CHAR PROMPT 'CSV 파일을 저장할 디렉터리의 전체 경로: '

SPOOL "&out_dir.\&tag._DB대기이벤트.csv"
DECLARE
  TYPE t_num IS TABLE OF NUMBER INDEX BY VARCHAR2(128);
  v_first_time  t_num;   -- 수집을 시작할 때의 대기 시간(us)
  v_first_count t_num;   -- 수집을 시작할 때의 대기 횟수
  v_prev_time   t_num;   -- 직전 조회의 대기 시간(us)
  v_prev_count  t_num;   -- 직전 조회의 대기 횟수
  v_total       t_num;   -- 수집하는 동안 늘어난 대기 시간(us)
  v_start       TIMESTAMP WITH TIME ZONE;
  v_before      TIMESTAMP WITH TIME ZONE;
  v_now         TIMESTAMP WITH TIME ZONE;
  v_cpu_start   NUMBER;
  v_cpu_before  NUMBER;
  v_cpu_now     NUMBER;
  v_sec         NUMBER;
  v_diff        NUMBER;
  v_name        VARCHAR2(128);
  v_top         VARCHAR2(128);

  FUNCTION seconds_between(p_from TIMESTAMP WITH TIME ZONE, p_to TIMESTAMP WITH TIME ZONE) RETURN NUMBER IS
    v_gap INTERVAL DAY TO SECOND := p_to - p_from;
  BEGIN
    RETURN EXTRACT(HOUR FROM v_gap) * 3600 + EXTRACT(MINUTE FROM v_gap) * 60 + EXTRACT(SECOND FROM v_gap);
  END;

  FUNCTION cpu_time RETURN NUMBER IS
    v_value NUMBER;
  BEGIN
    SELECT SUM(value) INTO v_value
      FROM v$sys_time_model
     WHERE stat_name IN ('DB CPU', 'background cpu time');
    RETURN v_value;
  END;

  PROCEDURE print_cpu(p_label VARCHAR2, p_sec NUMBER, p_cpu NUMBER) IS
  BEGIN
    DBMS_OUTPUT.PUT_LINE(p_label || ',' || TO_CHAR(p_sec, 'FM99990.000') || ',"CPU 사용 시간",,' ||
                         TO_CHAR(p_cpu / 1000, 'FM999999999990.0') || ',' ||
                         TO_CHAR(p_cpu / 1000000 / p_sec, 'FM9990.00'));
  END;

  PROCEDURE print_event(p_label VARCHAR2, p_sec NUMBER, p_event VARCHAR2, p_count NUMBER, p_time NUMBER) IS
  BEGIN
    DBMS_OUTPUT.PUT_LINE(p_label || ',' || TO_CHAR(p_sec, 'FM99990.000') || ',"' || p_event || '",' ||
                         TO_CHAR(p_count, 'FM999999999990') || ',' ||
                         TO_CHAR(p_time / 1000, 'FM999999999990.0') || ',');
  END;
BEGIN
  -- 첫 글자로 BOM(U+FEFF)을 출력한다. BOM이 있어야 Excel이 이 CSV 파일을 UTF-8로 읽어 한글이 깨지지 않는다
  DBMS_OUTPUT.PUT_LINE(TO_CHAR(UNISTR('\FEFF')) || '시각,조회 간격(초),항목,증가 횟수,증가 시간(ms),사용한 CPU 코어 수');
  FOR r IN (SELECT event, total_waits, time_waited_micro FROM v$system_event WHERE wait_class <> 'Idle') LOOP
    v_first_time(r.event)  := r.time_waited_micro;
    v_first_count(r.event) := r.total_waits;
  END LOOP;
  v_prev_time  := v_first_time;
  v_prev_count := v_first_count;
  v_cpu_start  := cpu_time;
  v_cpu_before := v_cpu_start;
  v_start      := SYSTIMESTAMP;
  v_before     := v_start;

  FOR i IN 1 .. &sample_count LOOP
    DBMS_SESSION.SLEEP(1);
    v_cpu_now := cpu_time;
    v_now     := SYSTIMESTAMP;
    v_sec     := seconds_between(v_before, v_now);
    print_cpu(TO_CHAR(v_now AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD HH24:MI:SS.FF3'), v_sec, v_cpu_now - v_cpu_before);
    FOR r IN (SELECT event, total_waits, time_waited_micro FROM v$system_event WHERE wait_class <> 'Idle' ORDER BY event) LOOP
      -- 수집을 시작한 뒤 처음 생긴 대기 이벤트는 0부터 늘어난 것으로 계산한다
      IF NOT v_prev_time.EXISTS(r.event) THEN
        v_first_time(r.event)  := 0;
        v_first_count(r.event) := 0;
        v_prev_time(r.event)   := 0;
        v_prev_count(r.event)  := 0;
      END IF;
      v_diff := r.time_waited_micro - v_prev_time(r.event);
      IF v_diff >= 10000 THEN
        print_event(TO_CHAR(v_now AT TIME ZONE 'Asia/Seoul', 'YYYY-MM-DD HH24:MI:SS.FF3'), v_sec, r.event,
                    r.total_waits - v_prev_count(r.event), v_diff);
      END IF;
      v_prev_time(r.event)  := r.time_waited_micro;
      v_prev_count(r.event) := r.total_waits;
    END LOOP;
    v_cpu_before := v_cpu_now;
    v_before     := v_now;
  END LOOP;

  -- 합계: CPU 사용 시간과, 수집하는 동안 많이 늘어난 대기 이벤트 10개
  v_sec := seconds_between(v_start, v_before);
  -- 1초 단위 기록과 「합계」 사이에 빈 행을 넣는다
  DBMS_OUTPUT.PUT_LINE(',,,,,');
  print_cpu('합계', v_sec, v_cpu_before - v_cpu_start);
  v_name := v_prev_time.FIRST;
  WHILE v_name IS NOT NULL LOOP
    v_total(v_name) := v_prev_time(v_name) - v_first_time(v_name);
    v_name := v_prev_time.NEXT(v_name);
  END LOOP;
  FOR i IN 1 .. 10 LOOP
    v_top  := NULL;
    v_name := v_total.FIRST;
    WHILE v_name IS NOT NULL LOOP
      IF v_total(v_name) > 0 AND (v_top IS NULL OR v_total(v_name) > v_total(v_top)) THEN
        v_top := v_name;
      END IF;
      v_name := v_total.NEXT(v_name);
    END LOOP;
    EXIT WHEN v_top IS NULL;
    print_event('합계', v_sec, v_top, v_prev_count(v_top) - v_first_count(v_top), v_total(v_top));
    v_total.DELETE(v_top);
  END LOOP;
END;
/
SPOOL OFF
