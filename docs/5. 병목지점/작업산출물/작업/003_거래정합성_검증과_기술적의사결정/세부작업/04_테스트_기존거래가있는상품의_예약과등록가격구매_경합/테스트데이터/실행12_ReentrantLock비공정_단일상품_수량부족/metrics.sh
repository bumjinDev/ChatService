#!/usr/bin/env bash
#
# ChatService 서버 기본 거래 처리 성능 측정: 미니PC 지표 수집 스크립트
#
# 측정하는 동안 서버 OS, 서버 JVM, Oracle의 지표를 수집 디렉터리 하나에 기록한다.
# 근거 문서: 작업명세 11_3 「서버 처리 성능 테스트 계측 환경 구성 및 수집 절차서」의
#           「6. Ubuntu 시스템 자원 계측」, 「7. 서버 JVM 계측」, 「9. Oracle 계측」
#
# 사용 방법(root 계정으로 실행한다)
#   bash 이_파일 start             수집을 시작한다
#   bash 이_파일 status            수집 프로세스와 출력 파일의 상태를 표시한다
#   bash 이_파일 stop [실행 ID]     수집을 종료한다. JMeter의 실행 ID를 함께 입력하면 수집 정보 파일에 기록한다
#
# 측정할 때의 순서
#   1. start 실행
#   2. 15~30초 동안 요청이 없는 상태를 수집
#   3. 노트북의 JMeter GUI에서 Start
#   4. JMeter가 종료된 뒤 60초 대기
#   5. stop 실행
#
# 이 스크립트는 조회만 한다. 서버 설정, 서비스, Oracle의 데이터를 변경하지 않는다.
# 종료할 때는 이 스크립트가 시작한 수집 프로세스만 종료한다.

set -u

# ----------------------------------------------------------------------------
# 설정
# ----------------------------------------------------------------------------
SERVICE_NAME="chatservice.service"                  # 측정 대상 서비스
WAR_PATH="/opt/chatservice/ChatService.war"         # 배포 파일
BASE_DIR="/root/chatservice-metrics"                # 수집 디렉터리를 생성할 위치
CURRENT_FILE="$BASE_DIR/current_collection"         # 지금 수집 중인 수집 디렉터리의 경로를 기록하는 파일

export ORACLE_CONTAINER="oracle-db"                 # Oracle 컨테이너 이름
export ORACLE_APP_USER="TOYCHAT_TEST"               # 서버가 접속하는 Oracle 계정(2026-12-04 세션 조회로 확인)
ORACLE_SAMPLE_TIME_ZONE="+09:00"                    # Oracle 조회 결과의 시각을 기록할 시간대. Oracle 컨테이너의 시간대가 UTC이므로 다른 출력 파일과 같은 한국 시각으로 기록한다
export SESSION_INTERVAL_SEC=2                       # Oracle 세션 상태의 조회 간격(초)
export CUMULATIVE_INTERVAL_SEC=10                   # Oracle 누적 통계의 저장 간격(초)
export CONTAINER_INTERVAL_SEC=2                     # Oracle 컨테이너 자원의 조회 사이 대기 시간(초)
export TS_FORMAT='%Y-%m-%dT%H:%M:%S.%3N%:z'         # 줄마다 기록하는 서버 시각의 형식(밀리초, 시간대 포함)

REQUIRED_TOOLS="mpstat pidstat vmstat free iostat sar jstat jcmd docker stdbuf setsid sudo pgrep sha256sum"

# ----------------------------------------------------------------------------
# 공통 함수
# ----------------------------------------------------------------------------
now() { date "+$TS_FORMAT"; }

die() {
    echo "[중단] $*" >&2
    exit 1
}

# 프로세스 그룹에 실행 중인 프로세스가 있으면 참
group_alive() { pgrep -g "$1" > /dev/null 2>&1; }

# 수집 프로세스 하나를 터미널과 분리된 새 세션으로 시작하고 프로세스 번호를 기록한다.
#   $1 이름
#   $2 종료 방식. term: 프로세스 그룹에 종료 신호를 보낸다
#                 flag: 종료 요청 파일을 확인한 수집 프로세스가 스스로 종료할 때까지 대기한다
#   $3 실행할 명령. 명령 안의 $OUT, $APP_PID 같은 값은 새 세션의 bash가 환경 변수에서 조회한다
# 새 세션으로 시작한 프로세스의 번호는 그 프로세스 그룹의 번호와 같다. 종료할 때 이 번호의 프로세스 그룹만 종료한다.
launch() {
    local name="$1" stop_mode="$2" command="$3"
    setsid bash -c "$command" < /dev/null >> "$OUT/collector_stderr.log" 2>&1 &
    echo "$name $! $stop_mode" >> "$OUT/collector_pids.txt"
    echo "$name: $command" >> "$OUT/collector_commands.txt"
}

# 출력 파일의 줄 수가 기준 이상인지 확인해 화면에 표시한다. $1 파일 이름, $2 최소 줄 수
check_file() {
    local file="$1" min_lines="$2" lines=0
    if [ -f "$OUT/$file" ]; then
        lines=$(wc -l < "$OUT/$file")
    fi
    if [ "$lines" -ge "$min_lines" ]; then
        printf '  기록 중     %-30s %6s줄\n' "$file" "$lines"
    else
        printf '  확인 필요   %-30s %6s줄(기준 %s줄 이상)\n' "$file" "$lines" "$min_lines"
        CHECK_PROBLEMS=1
    fi
}

# Oracle 조회문 파일을 수집 디렉터리에 생성한다. 실행한 조회문을 수집 자료와 함께 보존한다.
write_sql_files() {
    mkdir "$OUT/sql" || die "조회문 디렉터리를 생성하지 못했습니다: $OUT/sql"

    # 출력 형식: 머리글과 건수 문구 없이 CSV로 출력한다. 머리글은 출력 파일의 첫 줄에 따로 기록한다
    cat > "$OUT/sql/init.sql" <<SQL
set markup csv on
set heading off
set feedback off
set pagesize 0
set linesize 32767
set numwidth 30
set trimout on
set tab off
SQL

    # 세션 상태: 서버가 접속하는 계정의 모든 세션. 요청이 없는 세션도 조회해 표본마다 행이 기록되게 한다
    cat > "$OUT/sql/session.sql" <<SQL
select to_char(systimestamp at time zone '${ORACLE_SAMPLE_TIME_ZONE}','YYYY-MM-DD"T"HH24:MI:SS.FF3TZH:TZM'), sid, serial#, status, event, wait_class, state, sql_id, blocking_session from v\$session where username = '${ORACLE_APP_USER}';
SQL

    # DB 누적 처리 통계(절차서 「9.4 DB 누적 처리 통계」)
    cat > "$OUT/sql/sysstat.sql" <<SQL
select to_char(systimestamp at time zone '${ORACLE_SAMPLE_TIME_ZONE}','YYYY-MM-DD"T"HH24:MI:SS.FF3TZH:TZM'), name, value from v\$sysstat where name in ('user commits', 'user rollbacks', 'execute count', 'session logical reads', 'physical reads', 'physical writes', 'redo size');
SQL

    # DB 누적 대기 통계(절차서 「9.5 DB 누적 대기 통계」)
    cat > "$OUT/sql/system_event.sql" <<SQL
select to_char(systimestamp at time zone '${ORACLE_SAMPLE_TIME_ZONE}','YYYY-MM-DD"T"HH24:MI:SS.FF3TZH:TZM'), event, wait_class, total_waits, time_waited_micro from v\$system_event where wait_class <> 'Idle';
SQL

    echo 'SAMPLE_TIME,SID,SERIAL#,STATUS,EVENT,WAIT_CLASS,STATE,SQL_ID,BLOCKING_SESSION' > "$OUT/session_samples.csv"
    echo 'SAMPLE_TIME,NAME,VALUE' > "$OUT/sysstat_snapshots.csv"
    echo 'SAMPLE_TIME,EVENT,WAIT_CLASS,TOTAL_WAITS,TIME_WAITED_MICRO' > "$OUT/system_event_snapshots.csv"
}

# ----------------------------------------------------------------------------
# start: 수집 시작
# ----------------------------------------------------------------------------
cmd_start() {
    [ "$(id -u)" -eq 0 ] || die "root 계정으로 실행해야 합니다."

    local tool
    for tool in $REQUIRED_TOOLS; do
        command -v "$tool" > /dev/null 2>&1 || die "필요한 도구가 없습니다: $tool"
    done

    APP_PID=$(systemctl show "$SERVICE_NAME" -p MainPID --value)
    if [ -z "$APP_PID" ] || [ "$APP_PID" = "0" ] || ! kill -0 "$APP_PID" 2> /dev/null; then
        die "서비스 프로세스가 실행 중이 아닙니다: $SERVICE_NAME"
    fi
    APP_USER=$(ps -o user= -p "$APP_PID" | tr -d ' ')
    [ -n "$APP_USER" ] || die "서비스 실행 계정을 확인하지 못했습니다."

    [ "$(docker inspect -f '{{.State.Running}}' "$ORACLE_CONTAINER" 2> /dev/null)" = "true" ] \
        || die "Oracle 컨테이너가 실행 중이 아닙니다: $ORACLE_CONTAINER"

    mkdir -p "$BASE_DIR" || die "수집 디렉터리를 생성할 위치를 준비하지 못했습니다: $BASE_DIR"

    # 이전 수집이 종료되지 않았으면 시작하지 않는다
    if [ -f "$CURRENT_FILE" ]; then
        local previous name pid mode
        previous=$(cat "$CURRENT_FILE")
        if [ -f "$previous/collector_pids.txt" ]; then
            while read -r name pid mode; do
                if group_alive "$pid"; then
                    die "이전 수집이 종료되지 않았습니다($previous). stop을 먼저 실행하세요."
                fi
            done < "$previous/collector_pids.txt"
        fi
        echo "[안내] 이전 수집의 기록 파일이 남아 있으나 실행 중인 수집 프로세스가 없어 삭제합니다: $CURRENT_FILE"
        rm -f "$CURRENT_FILE"
    fi

    # 수집 디렉터리는 수집 시작 시각으로 생성한다. 같은 이름의 디렉터리가 있으면 덮어쓰지 않고 중단한다
    OUT="$BASE_DIR/$(date +%Y%m%d-%H%M%S)"
    mkdir "$OUT" || die "수집 디렉터리를 생성하지 못했습니다(이미 있거나 권한이 없음): $OUT"
    export OUT APP_PID APP_USER

    # 수집 정보 파일
    {
        echo "수집 시작 시각=$(now)"
        echo "수집 디렉터리=$OUT"
        echo "서버 이름=$(hostname)"
        echo "커널=$(uname -r)"
        echo "논리 CPU 수=$(nproc)"
        echo "서버 시계의 NTP 동기화 여부=$(timedatectl show -p NTPSynchronized --value 2> /dev/null)"
        echo "서비스=$SERVICE_NAME"
        echo "서비스 프로세스 번호=$APP_PID"
        echo "서비스 실행 계정=$APP_USER"
        echo "서비스 시작 시각=$(systemctl show "$SERVICE_NAME" -p ActiveEnterTimestamp --value)"
        echo "배포 파일=$WAR_PATH"
        echo "배포 파일 크기(바이트)=$(stat -c %s "$WAR_PATH" 2> /dev/null)"
        echo "배포 파일 수정 시각=$(date -r "$WAR_PATH" "+$TS_FORMAT" 2> /dev/null)"
        echo "배포 파일 SHA-256=$(sha256sum "$WAR_PATH" 2> /dev/null | cut -d' ' -f1)"
        echo "Oracle 컨테이너=$ORACLE_CONTAINER"
        echo "Oracle 세션 상태 조회 대상 계정=$ORACLE_APP_USER"
        echo "Oracle 조회 결과의 시각을 기록하는 시간대=$ORACLE_SAMPLE_TIME_ZONE"
        echo "Oracle 세션 상태 조회 간격(초)=$SESSION_INTERVAL_SEC"
        echo "Oracle 누적 통계 저장 간격(초)=$CUMULATIVE_INTERVAL_SEC"
        echo "Oracle 컨테이너 자원 조회 사이 대기 시간(초)=$CONTAINER_INTERVAL_SEC"
    } > "$OUT/collection_info.txt"

    # JVM 설정과 힙 상태(절차서 「7.2 JVM 설정 및 추가 진단」). 시작할 때 한 번 저장한다
    sudo -u "$APP_USER" jcmd "$APP_PID" VM.flags > "$OUT/jvm_flags.log" 2>&1 \
        || echo "[안내] JVM 설정을 저장하지 못했습니다. $OUT/jvm_flags.log 를 확인하세요."
    sudo -u "$APP_USER" jcmd "$APP_PID" GC.heap_info > "$OUT/jvm_heap_info.log" 2>&1 \
        || echo "[안내] 힙 상태를 저장하지 못했습니다. $OUT/jvm_heap_info.log 를 확인하세요."

    write_sql_files

    : > "$OUT/collector_pids.txt"
    : > "$OUT/collector_commands.txt"
    : > "$OUT/collector_stderr.log"
    echo "$OUT" > "$CURRENT_FILE"

    # 서버 CPU: 전체 CPU와 논리 CPU별 사용률(절차서 「6.1 CPU — mpstat」)
    launch cpu term \
        'LC_ALL=C S_TIME_FORMAT=ISO stdbuf -oL mpstat -P ALL 1 > "$OUT/cpu.log"'

    # 서비스 프로세스: CPU, 메모리, 디스크 I/O, 컨텍스트 스위칭(절차서 「6.2 ChatService 프로세스 — pidstat」)
    launch process term \
        'LC_ALL=C S_TIME_FORMAT=ISO stdbuf -oL pidstat -u -r -d -w -p "$APP_PID" 1 > "$OUT/process.log"'

    # 서비스 프로세스의 OS 스레드 수(절차서 「6.2 ChatService 프로세스 — pidstat」)
    launch process_threads term \
        'while kill -0 "$APP_PID" 2> /dev/null; do printf "%s " "$(date "+$TS_FORMAT")"; grep "^Threads:" "/proc/$APP_PID/status" || break; sleep 1; done > "$OUT/process_threads.log"'

    # 메모리, 스왑, 실행 대기 태스크 수(절차서 「6.3 메모리 및 스왑 — vmstat, free」)
    launch memory term \
        'LC_ALL=C stdbuf -oL vmstat -w -t -y 1 > "$OUT/memory.log"'

    # 가용 메모리(절차서 「6.3 메모리 및 스왑 — vmstat, free」)
    launch memory_available term \
        'while true; do date "+$TS_FORMAT"; LC_ALL=C free -m; sleep 1; done > "$OUT/memory_available.log"'

    # 디스크 처리량, 지연, 대기열(절차서 「6.4 저장 장치 — iostat」)
    launch disk term \
        'LC_ALL=C S_TIME_FORMAT=ISO stdbuf -oL iostat -xz -t -y 1 > "$OUT/disk.log"'

    # 네트워크 인터페이스별 송수신량(절차서 「6.5 서버 네트워크 — sar」)
    launch network term \
        'LC_ALL=C S_TIME_FORMAT=ISO stdbuf -oL sar -n DEV 1 > "$OUT/network.log"'

    # 서버 JVM의 힙 영역별 사용량과 GC 횟수·시간(절차서 「7.1 힙 및 GC — jstat」)
    # jstat은 JVM 시작 뒤의 경과 시간만 출력하므로 줄마다 서버 시각을 앞에 기록한다
    now > "$OUT/jvm_gc_start.txt"
    launch jvm_gc term \
        'sudo -u "$APP_USER" jstat -gc -t "$APP_PID" 1000 | while IFS= read -r line; do printf "%s %s\n" "$(date "+$TS_FORMAT")" "$line"; done > "$OUT/jvm_gc.log"'

    # Oracle 컨테이너의 CPU, 메모리, I/O(절차서 「9.1 컨테이너 자원 — docker stats」)
    launch oracle_container term \
        'while true; do date "+$TS_FORMAT"; docker stats --no-stream "$ORACLE_CONTAINER" || break; sleep "$CONTAINER_INTERVAL_SEC"; done > "$OUT/oracle_container.log"'

    # Oracle 세션 상태(절차서 「9.3 활성 세션 및 대기 이벤트」)
    # 접속 하나를 유지한 채 조회문을 반복 전달한다. 종료 요청 파일이 생성되면 조회문 전달을 종료하고,
    # 입력이 끝난 sqlplus가 출력을 모두 기록한 뒤 스스로 종료한다
    launch oracle_sessions flag \
        '{ cat "$OUT/sql/init.sql"; while [ ! -e "$OUT/stop_requested" ]; do cat "$OUT/sql/session.sql"; sleep "$SESSION_INTERVAL_SEC"; done; } | docker exec -i "$ORACLE_CONTAINER" sqlplus -s / as sysdba >> "$OUT/session_samples.csv"'

    # Oracle 누적 통계(절차서 「9.4 DB 누적 처리 통계」, 「9.5 DB 누적 대기 통계」)
    # 시작할 때 한 번, 이후 일정 간격으로, 종료 요청 파일이 생성된 뒤 마지막으로 한 번 저장한다
    launch oracle_sysstat flag \
        '{ cat "$OUT/sql/init.sql"; while true; do cat "$OUT/sql/sysstat.sql"; [ -e "$OUT/stop_requested" ] && break; n=0; while [ "$n" -lt "$CUMULATIVE_INTERVAL_SEC" ] && [ ! -e "$OUT/stop_requested" ]; do sleep 1; n=$((n + 1)); done; done; } | docker exec -i "$ORACLE_CONTAINER" sqlplus -s / as sysdba >> "$OUT/sysstat_snapshots.csv"'

    launch oracle_system_event flag \
        '{ cat "$OUT/sql/init.sql"; while true; do cat "$OUT/sql/system_event.sql"; [ -e "$OUT/stop_requested" ] && break; n=0; while [ "$n" -lt "$CUMULATIVE_INTERVAL_SEC" ] && [ ! -e "$OUT/stop_requested" ]; do sleep 1; n=$((n + 1)); done; done; } | docker exec -i "$ORACLE_CONTAINER" sqlplus -s / as sysdba >> "$OUT/system_event_snapshots.csv"'

    echo "수집을 시작했습니다. 수집 디렉터리: $OUT"
    echo "출력 파일에 값이 기록되는지 5초 뒤에 확인합니다."
    sleep 5

    CHECK_PROBLEMS=0
    check_file cpu.log 3
    check_file process.log 3
    check_file process_threads.log 2
    check_file memory.log 3
    check_file memory_available.log 3
    check_file disk.log 3
    check_file network.log 3
    check_file jvm_gc.log 2
    check_file oracle_container.log 2
    check_file session_samples.csv 2
    check_file sysstat_snapshots.csv 2
    check_file system_event_snapshots.csv 2

    if [ -s "$OUT/collector_stderr.log" ]; then
        echo "[안내] 수집 도구의 오류 출력이 있습니다. $OUT/collector_stderr.log 의 내용:"
        head -n 20 "$OUT/collector_stderr.log"
    fi
    if [ "$CHECK_PROBLEMS" -ne 0 ]; then
        echo "[안내] 「확인 필요」로 표시된 파일이 있습니다. 수집은 종료하지 않았습니다. status로 다시 확인하세요."
    fi
    echo "수집을 종료하려면: bash $0 stop"
}

# ----------------------------------------------------------------------------
# status: 수집 상태 확인
# ----------------------------------------------------------------------------
cmd_status() {
    [ -f "$CURRENT_FILE" ] || die "수집 중인 수집 디렉터리가 없습니다."
    OUT=$(cat "$CURRENT_FILE")
    [ -f "$OUT/collector_pids.txt" ] || die "수집 프로세스 번호 파일이 없습니다: $OUT/collector_pids.txt"

    echo "수집 디렉터리: $OUT"
    echo "수집 프로세스:"
    local name pid mode
    while read -r name pid mode; do
        if group_alive "$pid"; then
            printf '  실행 중   %-22s 프로세스 그룹 %s\n' "$name" "$pid"
        else
            printf '  종료됨    %-22s 프로세스 그룹 %s\n' "$name" "$pid"
        fi
    done < "$OUT/collector_pids.txt"
    echo "출력 파일:"
    wc -l "$OUT"/*.log "$OUT"/*.csv 2> /dev/null | sed 's/^/  /'
}

# ----------------------------------------------------------------------------
# stop: 수집 종료
# ----------------------------------------------------------------------------
cmd_stop() {
    local run_id="${1:-}"
    [ -f "$CURRENT_FILE" ] || die "수집 중인 수집 디렉터리가 없습니다."
    OUT=$(cat "$CURRENT_FILE")
    [ -f "$OUT/collector_pids.txt" ] || die "수집 프로세스 번호 파일이 없습니다: $OUT/collector_pids.txt"

    local name pid mode waited

    # 1. Oracle 조회를 종료한다. 종료 요청 파일을 생성하면 조회문 전달이 끝나고 sqlplus가 스스로 종료한다
    : > "$OUT/stop_requested"
    while read -r name pid mode; do
        [ "$mode" = "flag" ] || continue
        waited=0
        while group_alive "$pid" && [ "$waited" -lt 30 ]; do
            sleep 1
            waited=$((waited + 1))
        done
        if group_alive "$pid"; then
            echo "[안내] $name 이(가) 30초 안에 종료되지 않아 종료 신호를 보냅니다."
            kill -TERM -- "-$pid" 2> /dev/null
        fi
    done < "$OUT/collector_pids.txt"

    # 2. 나머지 수집 프로세스를 종료한다. 이 스크립트가 시작한 프로세스 그룹에만 종료 신호를 보낸다
    while read -r name pid mode; do
        [ "$mode" = "term" ] || continue
        if group_alive "$pid"; then
            kill -TERM -- "-$pid" 2> /dev/null
        fi
    done < "$OUT/collector_pids.txt"

    # 3. 종료되지 않은 수집 프로세스가 있으면 강제 종료한다
    sleep 2
    while read -r name pid mode; do
        if group_alive "$pid"; then
            echo "[안내] $name 이(가) 종료되지 않아 강제 종료합니다."
            kill -KILL -- "-$pid" 2> /dev/null
        fi
    done < "$OUT/collector_pids.txt"

    {
        echo "수집 종료 시각=$(now)"
        if [ -n "$run_id" ]; then
            echo "JMeter 실행 ID=$run_id"
        fi
    } >> "$OUT/collection_info.txt"

    rm -f "$CURRENT_FILE"

    echo "수집을 종료했습니다. 수집 디렉터리: $OUT"
    echo "출력 파일의 줄 수:"
    wc -l "$OUT"/*.log "$OUT"/*.csv 2> /dev/null | sed 's/^/  /'
    if [ -s "$OUT/collector_stderr.log" ]; then
        echo "[안내] 수집 도구의 오류 출력이 있습니다: $OUT/collector_stderr.log"
    fi
}

# ----------------------------------------------------------------------------
case "${1:-}" in
    start)  cmd_start ;;
    status) cmd_status ;;
    stop)   cmd_stop "${2:-}" ;;
    *)
        echo "사용 방법: bash $0 start | status | stop [실행 ID]"
        exit 1
        ;;
esac
