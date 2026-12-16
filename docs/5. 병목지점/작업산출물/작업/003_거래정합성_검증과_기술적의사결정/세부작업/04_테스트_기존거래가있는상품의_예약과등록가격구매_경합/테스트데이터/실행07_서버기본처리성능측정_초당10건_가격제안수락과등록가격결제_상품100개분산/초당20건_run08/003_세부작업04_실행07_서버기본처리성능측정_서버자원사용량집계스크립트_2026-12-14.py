# -*- coding: utf-8 -*-
"""
서버 자원 사용량 및 시스템 상태 측정 로그를 파싱하고, 측정 대상별 시트와 테스트 구간별 통계를 엑셀 파일 하나로 저장한다.
입력은 미니PC 지표 수집 스크립트가 만든 수집 디렉터리(collection_info.txt, cpu.log 등이 있는 디렉터리)다.

입력(모두 읽기만 한다)
  --metrics-dir   수집 디렉터리.
  --run-info      (선택) JMeter 측정 파일이 저장한 실행정보 파일(실행NN_{memberTag}_실행정보.csv).
                  지정하면 「요청 발생 시작 예정 시각(ms)」과 「요청 발생 종료 예정 시각(ms)」으로 테스트 구간을 나눈다.
                  지정하지 않으면 전체 수집 구간만 집계하고, 그 사실을 측정 구간 시트와 종합 요약 시트에 기록한다.
  --warmup-sec    안정화 구간의 길이(초). 기본 30. 0이면 안정화 구간을 두지 않는다.
                  요청을 발생시키는 시간에서 이 값을 뺀 나머지가 본 측정 구간이다.
  --clock-offset  측정 전에 확인한 노트북과 서버의 시계 차이. 수집 환경 시트에 그대로 기록한다. 시각은 보정하지 않는다.
  --output        저장할 엑셀 파일(.xlsx). 같은 이름의 파일이 있으면 중단한다.

시트 구성
  01 종합 요약                    측정 대상·지표·통계 한 행에 테스트 구간별 값과 표본 범위.
  02 수집 환경                    수집 정보, 수집 명령, 수집 프로세스, JVM 설정, 조회문, 실행정보, 이 스크립트의 입력값.
  03 측정 구간                    테스트 구간의 경계, 원본별 설정 간격과 실제 간격, 원본별 표본 범위.
  04 서버 CPU                     mpstat 의 all 행(1초).
  05 서버 CPU 코어별              mpstat 의 코어 행(1초 × 코어).
  06 서버 메모리                  free -m(약 1초).
  07 서버 vmstat                  vmstat(1초).
  08 서버 디스크                  iostat(1초 × 장치).
  09 서버 네트워크                sar -n DEV(1초 × 인터페이스).
  10 애플리케이션 프로세스        pidstat 의 네 블록을 같은 측정 시각으로 합친 행(1초).
  11 애플리케이션 스레드 수       /proc/PID/status 의 Threads(약 1초).
  12 JVM 메모리                   jstat -gc 의 용량·사용량 열(1초).
  13 JVM GC                       jstat -gc 의 GC 횟수·시간 열과 증가량(1초).
  14 Oracle 컨테이너              docker stats(약 3초).
  15 Oracle 세션 상태             v$session 조회 한 번이 한 행(약 2초).
  16 Oracle 세션 대기 이벤트별 수 조회 한 번 × (STATUS, EVENT, WAIT_CLASS, STATE) 조합.
  17 Oracle 세션 상세             v$session 조회 결과의 모든 행.
  18 Oracle 시스템 통계           v$sysstat 스냅샷 × 통계와 구간 증가량(약 10초).
  19 Oracle 대기 이벤트 요약      테스트 구간 × 이벤트의 증가량.
  20 Oracle 대기 이벤트 시계열    v$system_event 스냅샷 × 이벤트와 구간 증가량(약 10초).
  21 데이터 검증                  입력 파일 누락, 파싱 실패, 측정값 누락, 중복, 비정상적인 측정 간격, 누적값 감소,
                                  숫자 변환 실패, 불완전한 측정 데이터, 측정 구간 불일치와 측정 범위의 제한.

시각의 기준
  - 자원 로그의 시각은 서버 시각이다. 실행정보 파일의 시각은 노트북 시각이며 두 시각을 서로 보정하지 않는다.
  - 시간대가 없는 시각(mpstat, pidstat, sar 의 HH:MM:SS, vmstat 의 날짜·시각)은 collection_info.txt 의 수집 시작 시각과 같은 시간대로 해석한다.
  - mpstat, pidstat, sar 는 첫 줄의 날짜에 HH:MM:SS 를 붙인다. 시각이 앞 시각보다 12시간 넘게 작아지면 자정을 넘긴 것으로 보고 날짜를 하루 더한다.
  - mpstat, pidstat, sar, iostat, vmstat 의 측정 종료 시각은 1초 측정이 끝난 시각이다.

테스트 구간에 측정값을 넣는 기준
  - 테스트 구간: 부하 시작 전 구간, 안정화 구간, 본 측정 구간, 종료·회복 구간, 전체 수집 구간.
  - 1초 평균값은 측정 종료 시각, 순간값은 조회 시각이 테스트 구간 시작 시각보다 늦고 테스트 구간 종료 시각 이하이면 그 테스트 구간에 넣는다.
  - 누적값은 테스트 구간을 바깥에서 감싸는 두 스냅샷(구간 시작 시각 이하의 마지막 스냅샷, 구간 종료 시각 이상의 첫 스냅샷)의 차이로 계산한다.
    그런 스냅샷이 없으면 수집된 첫 스냅샷 또는 마지막 스냅샷을 쓴다. 두 스냅샷의 시각과 증가량 계산 기간을 함께 기록한다.

통계
  - 백분위수는 엑셀의 PERCENTILE.INC 함수와 같은 선형 보간으로 계산한다.
  - 1초 평균 비율·초당 처리량: 표본 수, 평균, 중앙값, P95, 최댓값. 처리량은 구간 합계(값 × 실제 측정 간격)도 계산한다.
  - iostat 의 r_await, w_await, d_await, f_await: I/O 횟수 가중 평균 Σ(await × 초당 횟수 × 간격) ÷ Σ(초당 횟수 × 간격)과 최댓값.
  - 순간값: 표본 수, 최초, 최종, 최솟값, 최댓값, 평균. 용량: 최초, 최종, 최댓값.
  - 누적값: 최초 누적값, 최종 누적값, 증가량, 초당 증가량. 두 측정 사이에 값이 감소하면 증가량을 계산하지 않는다.
  - docker stats 의 NET I/O, BLOCK I/O 는 유효 숫자가 3자리라 최초, 최종만 기록한다.
  - pidstat -w 를 -t 없이 실행한 cswch/s, nvcswch/s 는 주 스레드만 측정한 값이라 시트에는 보존하고 종합 요약에서는 제외한다.

실행 예
  py -V:3.13 -I 이_스크립트.py --metrics-dir 20261214-150000 --run-info 실행07_run07_실행정보.csv
      --warmup-sec 30 --output 실행07_서버자원사용량_집계.xlsx
"""

import argparse
import csv
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SEG_ALL = '전체 수집 구간'
SEG_BEFORE = '부하 시작 전 구간'
SEG_WARMUP = '안정화 구간'
SEG_MEASURE = '본 측정 구간'
SEG_AFTER = '종료·회복 구간'

FMT_TIME = 'yyyy-mm-dd hh:mm:ss.000'
FMT_INT = '#,##0'
FMT_ID = '0'
FMT_1 = '#,##0.0'
FMT_2 = '#,##0.00'
FMT_3 = '#,##0.000'

FONT_HEADER = Font(bold=True)
FONT_TITLE = Font(bold=True, size=12)
FILL_HEADER = PatternFill('solid', fgColor='DDEBF7')
ALIGN_HEADER = Alignment(wrap_text=True, vertical='top')

REQUIRED_FILES = [
    'collection_info.txt', 'collector_commands.txt', 'collector_pids.txt', 'collector_stderr.log',
    'cpu.log', 'memory.log', 'memory_available.log', 'disk.log', 'network.log',
    'process.log', 'process_threads.log', 'jvm_flags.log', 'jvm_heap_info.log', 'jvm_gc_start.txt', 'jvm_gc.log',
    'oracle_container.log', 'session_samples.csv', 'sysstat_snapshots.csv', 'system_event_snapshots.csv',
]

# 동시성 제어 기술을 비교할 때 먼저 확인하는 대기 이벤트와 그 분류.
EVENT_CATEGORY = {
    'enq: TX - row lock contention': '행 잠금 경합',
    'enq: TX - index contention': '행 잠금 경합',
    'enq: TM - contention': '행 잠금 경합',
    'log file sync': '커밋',
    'log file parallel write': '커밋',
    'db file sequential read': '디스크 I/O',
    'db file scattered read': '디스크 I/O',
    'direct path read': '디스크 I/O',
    'direct path write': '디스크 I/O',
    'buffer busy waits': '버퍼·래치 경합',
    'latch: cache buffers chains': '버퍼·래치 경합',
}

SYSSTAT_UNIT = {
    'user commits': '회', 'user rollbacks': '회', 'execute count': '회',
    'session logical reads': '블록', 'physical reads': '블록', 'physical writes': '블록',
    'redo size': 'bytes',
}

VMSTAT_UNIT = {
    'r': '개', 'b': '개', 'swpd': 'KiB', 'free': 'KiB', 'buff': 'KiB', 'cache': 'KiB', 'inact': 'KiB', 'active': 'KiB',
    'si': 'KiB/s', 'so': 'KiB/s', 'bi': 'blocks/s', 'bo': 'blocks/s', 'in': '/s', 'cs': '/s',
    'us': '%', 'sy': '%', 'id': '%', 'wa': '%', 'st': '%', 'gu': '%',
}

JSTAT_GC_COLUMNS = ['YGC', 'YGCT', 'FGC', 'FGCT', 'CGC', 'CGCT', 'GCT']
JSTAT_TIME_COLUMNS = {'YGCT', 'FGCT', 'CGCT', 'GCT'}

ISO_TEXT = re.compile(r'(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d(?:\.\d+)?)([+-]\d\d):?(\d\d)')
TIME_OF_DAY = re.compile(r'\d{1,2}:\d\d:\d\d')


# ---------------------------------------------------------------------------
# 데이터 검증 기록
# ---------------------------------------------------------------------------

class Checks:
    """데이터 검증 시트에 기록할 결과. 같은 원본·항목·내용은 한 번만 기록한다."""

    def __init__(self):
        self.rows = []
        self.seen = set()

    def add(self, source, item, where, detail, action):
        key = (source, item, where, detail)
        if key in self.seen:
            return
        self.seen.add(key)
        self.rows.append([source, item, where, detail, action])


# ---------------------------------------------------------------------------
# 시각과 숫자
# ---------------------------------------------------------------------------

def parse_iso(text):
    """2026-12-04T21:16:15.059+09:00, 2026-12-04T21:16:16+0900 형식의 시각. 형식이 다르면 None."""
    match = ISO_TEXT.fullmatch(text.strip().strip('"'))
    if not match:
        return None
    return datetime.fromisoformat(f'{match[1]}T{match[2]}{match[3]}:{match[4]}')


def header_day(line):
    """sysstat 출력 첫 줄의 날짜. S_TIME_FORMAT=ISO 이면 YYYY-MM-DD, 아니면 MM/DD/YY(YYYY)."""
    match = re.search(r'(\d{4})-(\d\d)-(\d\d)', line)
    if match:
        return date(int(match[1]), int(match[2]), int(match[3]))
    match = re.search(r'(\d\d)/(\d\d)/(\d{2,4})', line)
    if match:
        year = int(match[3])
        return date(year + 2000 if year < 100 else year, int(match[1]), int(match[2]))
    return None


class DayClock:
    """HH:MM:SS 에 날짜를 붙인다. 시각이 앞 시각보다 12시간 넘게 작아지면 자정을 넘긴 것으로 본다."""

    def __init__(self, day, tz):
        self.day = day
        self.tz = tz
        self.last = None

    def at(self, text):
        hour, minute, second = (int(part) for part in text.split(':'))
        offset = timedelta(hours=hour, minutes=minute, seconds=second)
        if self.last is not None and self.last - offset > timedelta(hours=12):
            self.day += timedelta(days=1)
        self.last = offset
        return datetime(self.day.year, self.day.month, self.day.day, tzinfo=self.tz) + offset


def to_number(text):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def to_int(text):
    text = (text or '').strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        value = to_number(text)
        return int(value) if value is not None and value == int(value) else None


def number(text, checks, source, where):
    value = to_number(text)
    if value is None:
        checks.add(source, '숫자 변환 실패', where, f'「{text}」을(를) 숫자로 변환할 수 없다.', '빈칸으로 둔다.')
    return value


def seconds_between(earlier, later):
    return (later - earlier).total_seconds()


def excel_time(moment, tz):
    """엑셀에는 시간대를 넣을 수 없으므로 서버 시간대의 시각으로 바꾼 뒤 시간대 정보를 뺀다."""
    return moment.astimezone(tz).replace(tzinfo=None) if moment is not None else None


def time_text(moment, tz):
    return moment.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] if moment is not None else ''


def clean(value, digits=6):
    """누적값 빼기에서 생기는 부동소수점 오차를 없앤다."""
    return None if value is None else round(value, digits)


# ---------------------------------------------------------------------------
# 파일 읽기
# ---------------------------------------------------------------------------

def read_text(path, checks):
    if not path.exists():
        checks.add(path.name, '입력 파일 누락', '', '파일이 없다.', '이 파일로 만드는 시트와 요약 항목을 비워 둔다.')
        return None
    text = path.read_bytes().decode('utf-8-sig', errors='replace').replace('\r\n', '\n')
    if '\ufffd' in text:
        checks.add(path.name, '파싱 실패', '', 'UTF-8로 해석할 수 없는 바이트가 있다.', '해당 문자를 대체 문자로 읽는다.')
    return text


def read_key_values(text, separator='='):
    items = []
    for line in (text or '').split('\n'):
        if separator in line:
            key, value = line.split(separator, 1)
            items.append((key.strip(), value.strip()))
    return items


def read_commands(text):
    commands = {}
    for line in (text or '').split('\n'):
        if ': ' in line:
            name, command = line.split(': ', 1)
            commands[name.strip()] = command.strip()
    return commands


def command_tokens(command, program):
    """수집 명령에서 program 뒤의 인자. 출력 재지정(>) 앞까지만."""
    tokens = command.split()
    if program not in tokens:
        return []
    tokens = tokens[tokens.index(program) + 1:]
    return tokens[:tokens.index('>')] if '>' in tokens else tokens


def has_short_option(tokens, letter):
    return any(token.startswith('-') and not token.startswith('--') and letter in token[1:] for token in tokens)


def nominal_interval(tokens, default=1.0):
    for token in tokens:
        value = to_number(token)
        if value is not None:
            return value
    return default


# ---------------------------------------------------------------------------
# 원본별 파싱
# ---------------------------------------------------------------------------

def parse_sysstat_table(text, source, key_header, tz, checks):
    """mpstat -P ALL, sar -n DEV 형식. 제목 행의 시각이 측정 시작, 값 행의 시각이 측정 종료 시각이다."""
    lines = text.split('\n')
    day = header_day(lines[0]) if lines else None
    if day is None:
        checks.add(source, '파싱 실패', '줄 1', '첫 줄에서 날짜를 찾지 못했다.', '이 파일을 집계하지 않는다.')
        return [], []
    clock = DayClock(day, tz)
    columns, rows, start, seen = None, [], None, set()
    for number_of_line, line in enumerate(lines, 1):
        tokens = line.split()
        if not tokens or not TIME_OF_DAY.fullmatch(tokens[0]):
            continue
        if len(tokens) > 1 and tokens[1] in ('AM', 'PM'):
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '12시간제 시각은 지원하지 않는다.', '이 줄을 건너뛴다.')
            continue
        if len(tokens) > 1 and tokens[1] == key_header:
            columns = tokens[2:]
            start = clock.at(tokens[0])
            continue
        if columns is None:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '제목 행보다 값 행이 먼저 나왔다.', '이 줄을 건너뛴다.')
            continue
        if len(tokens) != 2 + len(columns):
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}',
                       f'값의 개수가 {len(tokens) - 2}개로 제목의 {len(columns)}개와 다르다.', '이 줄을 건너뛴다.')
            continue
        end = clock.at(tokens[0])
        key = (end, tokens[1])
        if key in seen:
            checks.add(source, '중복 데이터', f'줄 {number_of_line}', f'{tokens[1]}의 같은 측정 시각 값이 두 번 나왔다.', '뒤의 값을 무시한다.')
            continue
        seen.add(key)
        values = {name: number(value, checks, source, f'줄 {number_of_line} {name}')
                  for name, value in zip(columns, tokens[2:])}
        rows.append({'time': end, 'start': start, 'key': tokens[1], 'values': values})
    return columns or [], rows


def parse_vmstat(text, source, tz, checks):
    names, rows = None, []
    for number_of_line, line in enumerate(text.split('\n'), 1):
        tokens = line.split()
        if not tokens or tokens[0].startswith('--'):
            continue
        if tokens[0] == 'r':
            names = tokens[:-1]  # 마지막 제목은 시각 열의 시간대 표시(KST 등)다.
            continue
        if names is None or len(tokens) < 3:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '형식을 알 수 없는 줄이다.', '이 줄을 건너뛴다.')
            continue
        values = tokens[:-2]
        if len(values) != len(names):
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}',
                       f'값의 개수가 {len(values)}개로 제목의 {len(names)}개와 다르다.', '이 줄을 건너뛴다.')
            continue
        try:
            moment = datetime.fromisoformat(f'{tokens[-2]}T{tokens[-1]}').replace(tzinfo=tz)
        except ValueError:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '측정 시각을 해석할 수 없다.', '이 줄을 건너뛴다.')
            continue
        rows.append({'time': moment, 'values': {name: number(value, checks, source, f'줄 {number_of_line} {name}')
                                                for name, value in zip(names, values)}})
    return names or [], rows


def parse_free(text, source, checks):
    rows, current, header = [], None, None
    for number_of_line, line in enumerate(text.split('\n'), 1):
        stripped = line.strip()
        if not stripped:
            continue
        moment = parse_iso(stripped)
        if moment is not None:
            if current is not None and ('mem' not in current or 'swap' not in current):
                checks.add(source, '불완전한 측정 데이터', time_text(current['time'], moment.tzinfo),
                           'Mem 행 또는 Swap 행이 없다.', '이 측정을 건너뛴다.')
            current = {'time': moment}
            rows.append(current)
            continue
        tokens = stripped.split()
        if tokens[0] == 'total':
            header = tokens
            continue
        if current is None or header is None:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '측정 시각보다 값이 먼저 나왔다.', '이 줄을 건너뛴다.')
            continue
        if tokens[0] == 'Mem:':
            current['mem'] = {name: number(value, checks, source, f'줄 {number_of_line} Mem {name}')
                              for name, value in zip(header, tokens[1:])}
        elif tokens[0] == 'Swap:':
            current['swap'] = {name: number(value, checks, source, f'줄 {number_of_line} Swap {name}')
                               for name, value in zip(header[:3], tokens[1:])}
    complete = [row for row in rows if 'mem' in row and 'swap' in row]
    if rows and 'mem' not in rows[-1]:
        checks.add(source, '불완전한 측정 데이터', time_text(rows[-1]['time'], rows[-1]['time'].tzinfo),
                   '마지막 측정에 값이 없다.', '이 측정을 건너뛴다.')
    return (header or []), complete


def parse_iostat(text, source, checks):
    samples, current, columns, state = [], None, None, None
    for number_of_line, line in enumerate(text.split('\n'), 1):
        stripped = line.strip()
        if not stripped:
            if state == 'device':
                state = None
            continue
        moment = parse_iso(stripped)
        if moment is not None:
            current = {'time': moment, 'devices': {}}
            samples.append(current)
            state = None
            continue
        tokens = stripped.split()
        if number_of_line == 1 or tokens[0] == 'Linux':
            continue
        if tokens[0] == 'avg-cpu:':
            state = 'cpu'
            continue
        if state == 'cpu':
            state = None
            continue
        if tokens[0] in ('Device', 'Device:'):
            columns = tokens[1:]
            state = 'device'
            continue
        if state == 'device' and current is not None:
            if len(tokens) != 1 + len(columns):
                checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}',
                           f'{tokens[0]}의 값 개수가 {len(tokens) - 1}개로 제목의 {len(columns)}개와 다르다.', '이 줄을 건너뛴다.')
                continue
            if tokens[0] in current['devices']:
                checks.add(source, '중복 데이터', f'줄 {number_of_line}', f'{tokens[0]}의 값이 같은 측정에 두 번 나왔다.', '뒤의 값을 무시한다.')
                continue
            current['devices'][tokens[0]] = {name: number(value, checks, source, f'줄 {number_of_line} {name}')
                                             for name, value in zip(columns, tokens[1:])}
            continue
        checks.add(source, '파싱 실패', f'줄 {number_of_line}', '형식을 알 수 없는 줄이다.', '이 줄을 건너뛴다.')
    return columns or [], samples


def parse_pidstat(text, source, tz, checks):
    lines = text.split('\n')
    day = header_day(lines[0]) if lines else None
    if day is None:
        checks.add(source, '파싱 실패', '줄 1', '첫 줄에서 날짜를 찾지 못했다.', '이 파일을 집계하지 않는다.')
        return [], []
    clock = DayClock(day, tz)
    columns, all_columns, start, rows = None, [], None, {}
    for number_of_line, line in enumerate(lines, 1):
        tokens = line.split()
        if not tokens or not TIME_OF_DAY.fullmatch(tokens[0]):
            continue
        if len(tokens) > 1 and tokens[1] == 'UID':
            if 'TGID' in tokens:
                checks.add(source, '파싱 실패', f'줄 {number_of_line}', '스레드별 출력(pidstat -t)은 이 스크립트가 지원하지 않는다.',
                           '이 파일을 집계하지 않는다.')
                return [], []
            columns = tokens[3:-1] if tokens[-1] == 'Command' else tokens[3:]
            for name in columns:
                if name not in all_columns:
                    all_columns.append(name)
            start = clock.at(tokens[0])
            continue
        if columns is None:
            continue
        if len(tokens) < 3 + len(columns):
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}', '값의 개수가 제목보다 적다.', '이 줄을 건너뛴다.')
            continue
        end = clock.at(tokens[0])
        row = rows.setdefault(end, {'time': end, 'start': start, 'pid': tokens[2], 'values': {}})
        if row['pid'] != tokens[2]:
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}', f'같은 측정 시각에 PID가 {row["pid"]}, {tokens[2]} 두 개다.',
                       '처음 PID의 값만 쓴다.')
            continue
        for name, value in zip(columns, tokens[3:3 + len(columns)]):
            if name in row['values']:
                checks.add(source, '중복 데이터', f'줄 {number_of_line}', f'{name}의 같은 측정 시각 값이 두 번 나왔다.', '뒤의 값을 무시한다.')
                continue
            row['values'][name] = number(value, checks, source, f'줄 {number_of_line} {name}')
    ordered = [rows[key] for key in sorted(rows)]
    for row in ordered:
        missing = [name for name in all_columns if name not in row['values']]
        if missing:
            checks.add(source, '측정값 누락', time_text(row['time'], tz), f'{", ".join(missing)} 값이 없다.', '빈칸으로 둔다.')
    return all_columns, ordered


def parse_threads(text, source, checks):
    rows = []
    for number_of_line, line in enumerate(text.split('\n'), 1):
        tokens = line.split()
        if not tokens:
            continue
        moment = parse_iso(tokens[0])
        if moment is None or len(tokens) < 3 or tokens[1] != 'Threads:':
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '형식을 알 수 없는 줄이다.', '이 줄을 건너뛴다.')
            continue
        rows.append({'time': moment, 'threads': number(tokens[2], checks, source, f'줄 {number_of_line}')})
    return rows


def parse_jstat(text, source, checks):
    names, rows = None, []
    for number_of_line, line in enumerate(text.split('\n'), 1):
        tokens = line.split()
        if not tokens:
            continue
        moment = parse_iso(tokens[0])
        if moment is None:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '줄 앞의 수집 시각을 해석할 수 없다.', '이 줄을 건너뛴다.')
            continue
        if len(tokens) > 1 and tokens[1] == 'Timestamp':
            names = tokens[1:]
            continue
        if names is None:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '제목 행보다 값 행이 먼저 나왔다.', '이 줄을 건너뛴다.')
            continue
        if len(tokens) - 1 != len(names):
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}',
                       f'값의 개수가 {len(tokens) - 1}개로 제목의 {len(names)}개와 다르다.', '이 줄을 건너뛴다.')
            continue
        values = {}
        for name, value in zip(names, tokens[1:]):
            if value == '-':
                checks.add(source, '측정값 누락', f'줄 {number_of_line}', f'{name} 값이 「-」로 출력되었다.', '빈칸으로 둔다.')
                values[name] = None
            else:
                values[name] = number(value, checks, source, f'줄 {number_of_line} {name}')
        rows.append({'time': moment, 'values': values})
    return names or [], rows


SIZE_UNIT = {'B': 1, 'kB': 1e3, 'KB': 1e3, 'MB': 1e6, 'GB': 1e9, 'TB': 1e12, 'PB': 1e15,
             'KiB': 1024, 'MiB': 1024 ** 2, 'GiB': 1024 ** 3, 'TiB': 1024 ** 4}


def parse_size(text):
    match = re.fullmatch(r'([\d.]+)\s*([A-Za-z]+)', text.strip())
    if not match or match[2] not in SIZE_UNIT:
        return None
    value = to_number(match[1])
    return None if value is None else value * SIZE_UNIT[match[2]]


def parse_docker(text, source, checks):
    rows, current, header = [], None, None
    for number_of_line, line in enumerate(text.split('\n'), 1):
        stripped = line.strip()
        if not stripped:
            continue
        moment = parse_iso(stripped)
        if moment is not None:
            current = {'time': moment}
            continue
        parts = re.split(r'\s{2,}', stripped)
        if parts[0] == 'CONTAINER ID':
            header = parts
            continue
        if current is None or header is None or len(parts) != len(header):
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', f'형식을 알 수 없는 줄이다: {stripped[:80]}', '이 줄을 건너뛴다.')
            continue
        field = dict(zip(header, parts))
        row = {'time': current['time'], 'name': field.get('NAME')}
        where = f'줄 {number_of_line}'

        def pair(name):
            left, _, right = field.get(name, '').partition(' / ')
            return parse_size(left), parse_size(right)

        row['cpu'] = number(field.get('CPU %', '').rstrip('%'), checks, source, where + ' CPU %')
        usage, limit = pair('MEM USAGE / LIMIT')
        row['mem_usage'] = usage / 1024 ** 2 if usage is not None else None
        row['mem_limit'] = limit / 1024 ** 2 if limit is not None else None
        row['mem_percent'] = number(field.get('MEM %', '').rstrip('%'), checks, source, where + ' MEM %')
        net_in, net_out = pair('NET I/O')
        block_read, block_write = pair('BLOCK I/O')
        row['net_in'] = net_in / 1e9 if net_in is not None else None
        row['net_out'] = net_out / 1e9 if net_out is not None else None
        row['block_read'] = block_read / 1e9 if block_read is not None else None
        row['block_write'] = block_write / 1e9 if block_write is not None else None
        row['pids'] = number(field.get('PIDS', ''), checks, source, where + ' PIDS')
        for key in ('mem_usage', 'mem_limit', 'net_in', 'net_out', 'block_read', 'block_write'):
            if row[key] is None:
                checks.add(source, '숫자 변환 실패', where, f'{key}에 해당하는 크기 문자열을 해석할 수 없다.', '빈칸으로 둔다.')
        rows.append(row)
        current = None
    return rows


def parse_oracle_csv(text, source, first_header, column_count, checks):
    """sqlplus 의 CSV 출력. 제목 행, 빈 줄, 오류 줄을 거른다."""
    rows = []
    for number_of_line, line in enumerate(text.split('\n'), 1):
        if not line.strip():
            continue
        if line.startswith(('ORA-', 'SP2-', 'ERROR')):
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', f'sqlplus 오류 출력: {line[:80]}', '이 줄을 건너뛴다.')
            continue
        record = next(csv.reader([line]))
        if record[0] == first_header:
            continue
        if len(record) != column_count:
            checks.add(source, '불완전한 측정 데이터', f'줄 {number_of_line}',
                       f'열의 개수가 {len(record)}개로 {column_count}개와 다르다.', '이 줄을 건너뛴다.')
            continue
        moment = parse_iso(record[0])
        if moment is None:
            checks.add(source, '파싱 실패', f'줄 {number_of_line}', '측정 시각을 해석할 수 없다.', '이 줄을 건너뛴다.')
            continue
        rows.append((number_of_line, moment, record))
    return rows


def read_run_info(path, checks):
    text = read_text(path, checks)
    if text is None:
        return None
    items = [(row[0], row[1]) for row in csv.reader(text.split('\n')) if len(row) >= 2]
    return [item for item in items if item != ('항목', '값')]


# ---------------------------------------------------------------------------
# 테스트 구간
# ---------------------------------------------------------------------------

class Timeline:
    """테스트 구간의 경계. 기준은 실행정보 파일의 요청 발생 시작·종료 예정 시각이다."""

    def __init__(self, collect_start, collect_end, request_start=None, request_end=None, warmup_sec=0.0):
        self.collect_start = collect_start
        self.collect_end = collect_end
        self.request_start = request_start
        self.request_end = request_end
        self.has_run_info = request_start is not None
        self.warmup_sec = warmup_sec
        self.measure_start = request_start + timedelta(seconds=warmup_sec) if self.has_run_info else None

    def segments(self):
        """(이름, 시작, 종료, 기준) 목록. 종합 요약의 열 순서와 같다."""
        if not self.has_run_info:
            return [(SEG_ALL, self.collect_start, self.collect_end, 'collection_info.txt 의 수집 시작·종료 시각')]
        result = [(SEG_BEFORE, self.collect_start, self.request_start, '수집 시작 시각 ~ 실행정보의 요청 발생 시작 예정 시각')]
        if self.warmup_sec > 0:
            result.append((SEG_WARMUP, self.request_start, self.measure_start,
                           f'요청 발생 시작 예정 시각 ~ 그 뒤 {self.warmup_sec:g}초(--warmup-sec)'))
        result.append((SEG_MEASURE, self.measure_start, self.request_end,
                       '안정화 구간 종료 ~ 실행정보의 요청 발생 종료 예정 시각' if self.warmup_sec > 0
                       else '실행정보의 요청 발생 시작 예정 시각 ~ 요청 발생 종료 예정 시각'))
        result.append((SEG_AFTER, self.request_end, self.collect_end, '요청 발생 종료 예정 시각 ~ 수집 종료 시각'))
        result.append((SEG_ALL, self.collect_start, self.collect_end, 'collection_info.txt 의 수집 시작·종료 시각'))
        return result

    def names(self):
        return [segment[0] for segment in self.segments()]

    def bounds(self, name):
        for segment in self.segments():
            if segment[0] == name:
                return segment[1], segment[2]
        raise KeyError(name)

    def of(self, moment):
        if not self.has_run_info:
            return SEG_ALL
        if moment <= self.request_start:
            return SEG_BEFORE
        if moment <= self.measure_start:
            return SEG_WARMUP
        if moment <= self.request_end:
            return SEG_MEASURE
        return SEG_AFTER

    def select(self, points, name):
        return list(points) if name == SEG_ALL else [point for point in points if self.of(point[0]) == name]


def bracket(times, start, end):
    """구간을 바깥에서 감싸는 두 측정의 위치. times 는 오름차순이다."""
    if not times:
        return None
    first = 0
    for index, moment in enumerate(times):
        if moment <= start:
            first = index
    last = len(times) - 1
    for index, moment in enumerate(times):
        if moment >= end:
            last = index
            break
    return (first, max(first, last))


# ---------------------------------------------------------------------------
# 통계
# ---------------------------------------------------------------------------

def percentile(sorted_values, p):
    """엑셀의 PERCENTILE.INC 와 같은 선형 보간. sorted_values 는 오름차순이다."""
    if not sorted_values:
        return None
    position = (len(sorted_values) - 1) * p
    lower = math.floor(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)


STATS_RATE = ['표본 수', '평균', '중앙값', 'P95', '최댓값']
STATS_LEVEL = ['표본 수', '최초', '최종', '최솟값', '최댓값', '평균']
STATS_CAPACITY = ['최초', '최종', '최댓값']
STATS_SESSION = ['표본 수', '평균', '최댓값', '1개 이상인 표본 수']
STATS_FIRST_LAST = ['최초', '최종']
STATS_CUMULATIVE = ['최초 누적값', '최종 누적값', '증가량', '초당 증가량']
COUNT_STATS = {'표본 수', '1개 이상인 표본 수'}


def sample_stats(points, kinds):
    values = [value for _, value in points if value is not None]
    ordered = sorted(values)
    result = {}
    for kind in kinds:
        if kind == '표본 수':
            result[kind] = len(values)
        elif not values:
            result[kind] = None
        elif kind == '평균':
            result[kind] = sum(values) / len(values)
        elif kind == '중앙값':
            result[kind] = percentile(ordered, 0.5)
        elif kind == 'P95':
            result[kind] = percentile(ordered, 0.95)
        elif kind == '최댓값':
            result[kind] = ordered[-1]
        elif kind == '최솟값':
            result[kind] = ordered[0]
        elif kind == '최초':
            result[kind] = values[0]
        elif kind == '최종':
            result[kind] = values[-1]
        elif kind == '1개 이상인 표본 수':
            result[kind] = sum(1 for value in values if value >= 1)
    return result


def short_time_text(moment, tz, base_date):
    """수집 시작일과 같은 날이면 시각만, 다른 날이면 날짜와 시각."""
    local = moment.astimezone(tz)
    text = local.strftime('%H:%M:%S.%f' if local.date() == base_date else '%Y-%m-%d %H:%M:%S.%f')
    return text[:-3]


def range_of_points(points, tz, base_date):
    used = [moment for moment, value in points if value is not None]
    if not used:
        return '표본 없음'
    return f'{short_time_text(used[0], tz, base_date)} ~ {short_time_text(used[-1], tz, base_date)}, 표본 {len(used)}개'


def range_of_bracket(start, end, tz, base_date):
    return (f'{short_time_text(start, tz, base_date)} ~ {short_time_text(end, tz, base_date)}, '
            f'증가량 계산 기간 {seconds_between(start, end):.3f}초')


def cumulative_delta(series, first, last):
    """series[first] 부터 series[last] 까지 값이 감소하지 않으면 증가량, 감소하거나 값이 없으면 None."""
    values = [value for _, value in series[first:last + 1]]
    if any(value is None for value in values):
        return None
    if any(later < earlier for earlier, later in zip(values, values[1:])):
        return None
    return clean(values[-1] - values[0])


class Summary:
    """종합 요약 시트의 행. 한 행은 측정 대상, 지표, 원본, 단위, 통계와 테스트 구간별 (값, 표본 범위)다."""

    def __init__(self, timeline, tz):
        self.timeline = timeline
        self.tz = tz
        self.base_date = timeline.collect_start.astimezone(tz).date()
        self.rows = []

    def _append(self, target, metric, source, unit, kind, number_format, cells):
        self.rows.append({'target': target, 'metric': metric, 'source': source, 'unit': unit, 'kind': kind,
                          'format': FMT_INT if kind in COUNT_STATS else number_format, 'cells': cells})

    def samples(self, target, metric, source, unit, points, kinds, number_format):
        points = sorted(points, key=lambda point: point[0])
        per_segment = {}
        for name in self.timeline.names():
            selected = self.timeline.select(points, name)
            per_segment[name] = (sample_stats(selected, kinds), range_of_points(selected, self.tz, self.base_date))
        for kind in kinds:
            self._append(target, metric, source, unit, kind, number_format,
                         {name: (stats.get(kind), text) for name, (stats, text) in per_segment.items()})

    def total(self, target, metric, source, unit, points, number_format, kind='구간 합계'):
        """points 의 값(측정값 × 실제 측정 간격)을 구간별로 더한다."""
        points = sorted(points, key=lambda point: point[0])
        cells = {}
        for name in self.timeline.names():
            selected = [point for point in self.timeline.select(points, name) if point[1] is not None]
            cells[name] = (sum(value for _, value in selected) if selected else None, range_of_points(selected, self.tz, self.base_date))
        self._append(target, metric, source, unit, kind, number_format, cells)

    def weighted(self, target, metric, source, unit, triples, number_format):
        """triples: (측정 시각, 대기 시간, 가중치=초당 횟수 × 측정 간격). 가중 평균과 I/O가 있던 측정의 최댓값."""
        triples = sorted(triples, key=lambda triple: triple[0])
        mean_cells, max_cells = {}, {}
        for name in self.timeline.names():
            selected = [triple for triple in triples
                        if (name == SEG_ALL or self.timeline.of(triple[0]) == name)]
            active = [triple for triple in selected if triple[1] is not None and triple[2]]
            weight = sum(triple[2] for triple in active)
            text = range_of_points([(triple[0], 0) for triple in selected], self.tz, self.base_date)
            mean_cells[name] = (sum(triple[1] * triple[2] for triple in active) / weight if weight else None, text)
            max_cells[name] = (max(triple[1] for triple in active) if active else None, text)
        self._append(target, metric, source, unit, 'I/O 횟수 가중 평균', number_format, mean_cells)
        self._append(target, metric, source, unit, '최댓값', number_format, max_cells)

    def cumulative(self, target, metric, source, unit, series, number_format, kinds=STATS_CUMULATIVE):
        """series: (측정 시각, 누적값) 오름차순. 구간을 바깥에서 감싸는 두 측정의 차이."""
        times = [moment for moment, _ in series]
        per_kind = {kind: {} for kind in kinds}
        for name in self.timeline.names():
            start, end = self.timeline.bounds(name)
            found = bracket(times, start, end)
            if found is None:
                for kind in kinds:
                    per_kind[kind][name] = (None, '표본 없음')
                continue
            first, last = found
            text = range_of_bracket(times[first], times[last], self.tz, self.base_date)
            delta = cumulative_delta(series, first, last)
            duration = seconds_between(times[first], times[last])
            values = {'최초 누적값': series[first][1], '최종 누적값': series[last][1], '증가량': delta,
                      '초당 증가량': delta / duration if delta is not None and duration > 0 else None}
            for kind in kinds:
                per_kind[kind][name] = (values[kind], text)
        for kind in kinds:
            self._append(target, metric, source, unit, kind, FMT_3 if kind == '초당 증가량' else number_format, per_kind[kind])

    def value(self, target, metric, source, unit, kind, number_format, cells):
        self._append(target, metric, source, unit, kind, number_format, cells)


def interval_check(source, times, checks, tz, label=''):
    """측정 간격이 중앙값의 0.5배보다 짧거나 1.5배보다 길면 기록한다."""
    times = sorted(set(times))
    gaps = [seconds_between(earlier, later) for earlier, later in zip(times, times[1:])]
    if not gaps:
        return
    median = percentile(sorted(gaps), 0.5)
    for (earlier, later), gap in zip(zip(times, times[1:]), gaps):
        if median > 0 and (gap > median * 1.5 or gap < median * 0.5):
            kind = '측정 누락 가능' if gap > median * 1.5 else '짧은 간격'
            last_note = ' 마지막 측정 간격이다(수집 종료 요청 직후의 측정일 수 있다).' if later == times[-1] else ''
            checks.add(source, '비정상적인 측정 간격', f'{time_text(earlier, tz)} ~ {time_text(later, tz)}',
                       f'{label}실제 간격 {gap:.3f}초, 측정 간격 중앙값 {median:.3f}초({kind}).{last_note}', '실제 간격으로 계산한다.')


def range_check(source, times, timeline, checks, tz):
    outside = [moment for moment in times if moment < timeline.collect_start or moment > timeline.collect_end]
    if outside:
        checks.add(source, '측정 구간 불일치', f'{time_text(outside[0], tz)} 등 {len(outside)}개',
                   '수집 시작·종료 시각 밖의 측정 시각이 있다.', '값은 그대로 기록하고 시각으로 구간을 정한다.')


# ---------------------------------------------------------------------------
# 엑셀 작성
# ---------------------------------------------------------------------------

def display_width(text):
    return sum(2 if ord(char) > 0x2E80 else 1 for char in str(text))


def write_table(workbook, title, headers, rows, formats, comments=None, notes=None, widths=None):
    """notes 는 표 위에 두는 설명 줄. 제목 행을 고정하고 필터를 건다."""
    sheet = workbook.create_sheet(title)
    for note in notes or []:
        sheet.append([note])
    if notes:
        sheet.append([])
    sheet.append(headers)
    header_row = sheet.max_row
    for index, name in enumerate(headers, 1):
        cell = sheet.cell(row=header_row, column=index)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER
        if comments and name in comments:
            cell.comment = Comment(comments[name], '집계 스크립트', width=320, height=140)
    for row in rows:
        sheet.append(row)
        row_number = sheet.max_row
        for index, number_format in enumerate(formats, 1):
            if number_format and row[index - 1] is not None:
                sheet.cell(row=row_number, column=index).number_format = number_format
    for index, name in enumerate(headers, 1):
        if widths and index - 1 < len(widths) and widths[index - 1]:
            width = widths[index - 1]
        elif formats[index - 1] == FMT_TIME:
            width = 24
        else:
            width = min(48, max(10, display_width(name) + 2))
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = sheet.cell(row=header_row + 1, column=1)
    if rows:
        sheet.auto_filter.ref = f'A{header_row}:{get_column_letter(len(headers))}{sheet.max_row}'
    return sheet


def unit_suffix(name, unit):
    return f'{name} ({unit})' if unit else name


def iostat_unit(name):
    if name.endswith('kB/s'):
        return 'KiB/s'
    if name.endswith('_await'):
        return 'ms'
    if name.endswith('areq-sz'):
        return 'KiB'
    return ''


def sar_unit(name):
    return 'KiB/s' if name.endswith('kB/s') else ''


def pidstat_unit(name, main_thread_only):
    if name in ('VSZ', 'RSS'):
        return 'KiB'
    if name.startswith('kB_'):
        return 'KiB/s'
    if name == 'iodelay':
        return '클록 틱'
    if name in ('cswch/s', 'nvcswch/s') and main_thread_only:
        return '주 스레드만'
    return ''


def device_kind(name):
    if name.startswith('dm-'):
        return '논리(device mapper)'
    if name.startswith('md'):
        return '논리(소프트웨어 RAID)'
    if name.startswith('loop'):
        return '논리(loop)'
    if re.fullmatch(r'nvme\d+n\d+p\d+|[sv]d[a-z]+\d+|mmcblk\d+p\d+', name):
        return '파티션'
    return '물리'


def interface_kind(name):
    if name == 'lo':
        return '루프백'
    if name.startswith(('docker', 'br-')):
        return 'Docker 브리지'
    if name.startswith('veth'):
        return '컨테이너 가상'
    if name.startswith(('en', 'eth')):
        return '유선 물리'
    if name.startswith('wl'):
        return '무선 물리'
    return '기타'


# ---------------------------------------------------------------------------
# 전체 실행
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='서버 자원 사용량 및 시스템 상태 측정 로그를 엑셀 파일 하나로 집계한다.')
    parser.add_argument('--metrics-dir', required=True, help='수집 디렉터리(collection_info.txt 등이 있는 디렉터리)')
    parser.add_argument('--run-info', help='JMeter 측정 파일이 저장한 실행정보 파일. 지정하지 않으면 전체 수집 구간만 집계한다')
    parser.add_argument('--warmup-sec', type=float, default=30, help='안정화 구간의 길이(초). 기본 30')
    parser.add_argument('--clock-offset', default='입력하지 않음', help='측정 전에 확인한 노트북과 서버의 시계 차이')
    parser.add_argument('--output', required=True, help='저장할 엑셀 파일. 같은 이름의 파일이 있으면 중단한다')
    args = parser.parse_args()

    directory = Path(args.metrics_dir)
    output = Path(args.output)
    if not directory.is_dir():
        sys.exit(f'수집 디렉터리가 없다: {directory}')
    if output.exists():
        sys.exit(f'같은 이름의 파일이 있어 중단한다: {output}')
    if args.warmup_sec < 0:
        sys.exit('--warmup-sec 는 0 이상이어야 한다.')

    checks = Checks()
    texts = {name: read_text(directory / name, checks) for name in REQUIRED_FILES}

    # 입력 파일 및 수집 환경 확인
    info_items = read_key_values(texts['collection_info.txt'])
    info = dict(info_items)
    collect_start = parse_iso(info.get('수집 시작 시각', ''))
    collect_end = parse_iso(info.get('수집 종료 시각', ''))
    if collect_start is None:
        sys.exit('collection_info.txt 에서 수집 시작 시각을 읽을 수 없다.')
    tz = collect_start.tzinfo
    commands = read_commands(texts['collector_commands.txt'])
    cpu_count = to_int(info.get('논리 CPU 수'))
    if cpu_count is None:
        checks.add('collection_info.txt', '측정값 누락', '논리 CPU 수', '논리 CPU 수가 없다.', '서버 전체 기준 환산 열을 비워 둔다.')
    service_pid = info.get('서비스 프로세스 번호')

    # 원본별 파싱
    cpu_columns, cpu_rows = parse_sysstat_table(texts['cpu.log'], 'cpu.log', 'CPU', tz, checks) if texts['cpu.log'] else ([], [])
    vmstat_names, vmstat_rows = parse_vmstat(texts['memory.log'], 'memory.log', tz, checks) if texts['memory.log'] else ([], [])
    free_header, free_rows = parse_free(texts['memory_available.log'], 'memory_available.log', checks) if texts['memory_available.log'] else ([], [])
    disk_columns, disk_samples = parse_iostat(texts['disk.log'], 'disk.log', checks) if texts['disk.log'] else ([], [])
    net_columns, net_rows = parse_sysstat_table(texts['network.log'], 'network.log', 'IFACE', tz, checks) if texts['network.log'] else ([], [])
    process_columns, process_rows = parse_pidstat(texts['process.log'], 'process.log', tz, checks) if texts['process.log'] else ([], [])
    thread_rows = parse_threads(texts['process_threads.log'], 'process_threads.log', checks) if texts['process_threads.log'] else []
    jstat_names, jstat_rows = parse_jstat(texts['jvm_gc.log'], 'jvm_gc.log', checks) if texts['jvm_gc.log'] else ([], [])
    docker_rows = parse_docker(texts['oracle_container.log'], 'oracle_container.log', checks) if texts['oracle_container.log'] else []
    session_raw = parse_oracle_csv(texts['session_samples.csv'], 'session_samples.csv', 'SAMPLE_TIME', 9, checks) if texts['session_samples.csv'] else []
    sysstat_raw = parse_oracle_csv(texts['sysstat_snapshots.csv'], 'sysstat_snapshots.csv', 'SAMPLE_TIME', 3, checks) if texts['sysstat_snapshots.csv'] else []
    event_raw = parse_oracle_csv(texts['system_event_snapshots.csv'], 'system_event_snapshots.csv', 'SAMPLE_TIME', 5, checks) if texts['system_event_snapshots.csv'] else []

    if collect_end is None:
        candidates = [row['time'] for row in cpu_rows] + [row['time'] for row in jstat_rows]
        collect_end = max(candidates) if candidates else collect_start
        checks.add('collection_info.txt', '측정값 누락', '수집 종료 시각', '수집 종료 시각이 없다.',
                   f'마지막 측정 시각 {time_text(collect_end, tz)}을 수집 종료 시각으로 쓴다.')

    # 테스트 수행 구간 추출
    run_items = None
    if args.run_info:
        run_items = read_run_info(Path(args.run_info), checks)
        if run_items is None:
            sys.exit(f'실행정보 파일이 없다: {args.run_info}')
        run = dict(run_items)
        try:
            request_start = datetime.fromtimestamp(int(run['요청 발생 시작 예정 시각(ms)']) / 1000, tz)
            request_end = datetime.fromtimestamp(int(run['요청 발생 종료 예정 시각(ms)']) / 1000, tz)
        except (KeyError, ValueError):
            sys.exit('실행정보 파일에서 요청 발생 시작·종료 예정 시각(ms)을 읽을 수 없다.')
        duration = seconds_between(request_start, request_end)
        if args.warmup_sec >= duration:
            sys.exit(f'--warmup-sec({args.warmup_sec:g}초)가 요청을 발생시키는 시간({duration:g}초) 이상이다. 더 짧은 값을 지정한다.')
        timeline = Timeline(collect_start, collect_end, request_start, request_end, args.warmup_sec)
        if request_start < collect_start or request_end > collect_end:
            checks.add(Path(args.run_info).name, '측정 구간 불일치',
                       f'{time_text(request_start, tz)} ~ {time_text(request_end, tz)}',
                       '요청 발생 구간이 수집 시작·종료 시각 밖으로 벗어난다.', '수집된 측정값만으로 집계한다.')
        checks.add(Path(args.run_info).name, '측정 구간 불일치', '시계 기준',
                   f'구간 경계는 노트북 시계, 자원 로그는 서버 시계 기준이다. 측정 전에 확인한 시계 차이: {args.clock_offset}.',
                   '시각을 보정하지 않는다.')
    else:
        timeline = Timeline(collect_start, collect_end)
        checks.add('(실행정보 파일)', '측정 구간 불일치', '', '실행정보 파일을 지정하지 않았다.', '전체 수집 구간만 집계한다.')

    summary = Summary(timeline, tz)
    workbook = Workbook()
    workbook.remove(workbook.active)
    sheets_in_order = []  # (제목, 작성 함수) 를 모아 마지막에 번호 순서로 만든다.

    # ----- 04, 05 서버 CPU -----
    util_name = 'CPU 사용률(100 − %idle − %iowait) (%)'

    def util_of(values):
        idle, iowait = values.get('%idle'), values.get('%iowait')
        return clean(100 - idle - iowait, 2) if idle is not None and iowait is not None else None

    cpu_all = [row for row in cpu_rows if row['key'] == 'all']
    cpu_cores = [row for row in cpu_rows if row['key'] != 'all']
    counts = {}
    for row in cpu_rows:
        counts[row['time']] = counts.get(row['time'], 0) + 1
    expected = (cpu_count or 0) + 1
    for moment, count in counts.items():
        if cpu_count and count != expected:
            checks.add('cpu.log', '불완전한 측정 데이터', time_text(moment, tz), f'all 행과 코어 행이 {count}개로 {expected}개와 다르다.', '있는 값만 쓴다.')
    interval_check('cpu.log', [row['time'] for row in cpu_all], checks, tz)
    range_check('cpu.log', [row['time'] for row in cpu_all], timeline, checks, tz)
    cpu_headers = ['측정 종료 시각', '측정 시작 시각', '측정 간격(초)', '테스트 구간'] + cpu_columns + [util_name]
    cpu_table = [[excel_time(row['time'], tz), excel_time(row['start'], tz), seconds_between(row['start'], row['time']),
                  timeline.of(row['time'])] + [row['values'].get(name) for name in cpu_columns] + [util_of(row['values'])]
                 for row in cpu_all]
    cpu_formats = [FMT_TIME, FMT_TIME, FMT_3, None] + [FMT_2] * len(cpu_columns) + [FMT_2]
    cpu_comments = {
        '측정 종료 시각': 'mpstat 값 행의 시각. 1초 측정 구간의 종료 시각이다.',
        '측정 시작 시각': '같은 블록의 제목 행 시각. 1초 측정 구간의 시작 시각이다.',
        util_name: '%iowait 는 CPU 가 유휴 상태에서 I/O 완료를 기다린 시간의 비율이라 사용률에서 뺀다. '
                   '%guest, %gnice 는 %usr, %nice 에 이미 포함되어 더하지 않는다. all 행은 코어 전체의 평균이다.',
    }
    core_headers = ['측정 종료 시각', '테스트 구간', 'CPU'] + cpu_columns + [util_name]
    core_table = [[excel_time(row['time'], tz), timeline.of(row['time']), to_int(row['key'])]
                  + [row['values'].get(name) for name in cpu_columns] + [util_of(row['values'])] for row in cpu_cores]
    core_formats = [FMT_TIME, None, FMT_ID] + [FMT_2] * len(cpu_columns) + [FMT_2]
    sheets_in_order.append(('04 서버 CPU', lambda: write_table(workbook, '04 서버 CPU', cpu_headers, cpu_table, cpu_formats, cpu_comments)))
    sheets_in_order.append(('05 서버 CPU 코어별', lambda: write_table(workbook, '05 서버 CPU 코어별', core_headers, core_table, core_formats,
                                                                     {util_name: cpu_comments[util_name]})))

    summary.samples('서버 CPU', 'CPU 사용률(100 − %idle − %iowait)', 'cpu.log: CPU all', '%',
                    [(row['time'], util_of(row['values'])) for row in cpu_all], STATS_RATE, FMT_2)
    for name in ('%usr', '%sys', '%iowait'):
        if name in cpu_columns:
            summary.samples('서버 CPU', name, 'cpu.log: CPU all', '%',
                            [(row['time'], row['values'].get(name)) for row in cpu_all], STATS_RATE, FMT_2)
    summary.samples('서버 CPU 코어별', 'CPU 사용률(100 − %idle − %iowait), 모든 코어의 측정값', 'cpu.log: CPU 0~', '%',
                    [(row['time'], util_of(row['values'])) for row in cpu_cores], STATS_RATE, FMT_2)
    core_ids = sorted({row['key'] for row in cpu_cores}, key=lambda key: to_int(key) if to_int(key) is not None else 0)
    for core in core_ids:
        summary.samples('서버 CPU 코어별', f'CPU 사용률(100 − %idle − %iowait), CPU {core}', f'cpu.log: CPU {core}', '%',
                        [(row['time'], util_of(row['values'])) for row in cpu_cores if row['key'] == core], ['평균', '최댓값'], FMT_2)

    # ----- 06 서버 메모리 -----
    mem_names = free_header
    swap_names = free_header[:3]
    interval_check('memory_available.log', [row['time'] for row in free_rows], checks, tz)
    range_check('memory_available.log', [row['time'] for row in free_rows], timeline, checks, tz)
    free_headers = ['측정 시각', '테스트 구간'] + [f'Mem {name} (MiB)' for name in mem_names] + [f'Swap {name} (MiB)' for name in swap_names]
    free_table = [[excel_time(row['time'], tz), timeline.of(row['time'])] + [row['mem'].get(name) for name in mem_names]
                  + [row['swap'].get(name) for name in swap_names] for row in free_rows]
    free_formats = [FMT_TIME, None] + [FMT_INT] * (len(mem_names) + len(swap_names))
    sheets_in_order.append(('06 서버 메모리', lambda: write_table(workbook, '06 서버 메모리', free_headers, free_table, free_formats,
                                                                 {'측정 시각': 'free -m 을 실행하기 직전에 date 로 기록한 서버 시각. 값은 조회 시점의 값이다.'})))
    for name in ('available', 'used'):
        if name in mem_names:
            summary.samples('서버 메모리', f'Mem {name}', 'memory_available.log: free -m', 'MiB',
                            [(row['time'], row['mem'].get(name)) for row in free_rows], STATS_LEVEL, FMT_INT)
    if 'used' in swap_names:
        summary.samples('서버 메모리', 'Swap used', 'memory_available.log: free -m', 'MiB',
                        [(row['time'], row['swap'].get('used')) for row in free_rows], STATS_LEVEL, FMT_INT)

    # ----- 07 서버 vmstat -----
    interval_check('memory.log', [row['time'] for row in vmstat_rows], checks, tz)
    range_check('memory.log', [row['time'] for row in vmstat_rows], timeline, checks, tz)
    vm_headers = ['측정 종료 시각', '테스트 구간'] + [unit_suffix(name, VMSTAT_UNIT.get(name, '')) for name in vmstat_names]
    vm_table = [[excel_time(row['time'], tz), timeline.of(row['time'])] + [row['values'].get(name) for name in vmstat_names]
                for row in vmstat_rows]
    vm_formats = [FMT_TIME, None] + [FMT_INT] * len(vmstat_names)
    sheets_in_order.append(('07 서버 vmstat', lambda: write_table(
        workbook, '07 서버 vmstat', vm_headers, vm_table, vm_formats,
        {'측정 종료 시각': 'vmstat -t 가 출력한 시각. 1초 측정 구간의 종료 시각이다.',
         'r (개)': '측정 시점의 실행 대기 프로세스 수.', 'b (개)': '측정 시점의 I/O 대기 프로세스 수.',
         'bi (blocks/s)': 'vmstat 에서 1블록은 1KiB 다.', 'bo (blocks/s)': 'vmstat 에서 1블록은 1KiB 다.',
         'cs (/s)': '서버 전체의 초당 컨텍스트 스위칭 수.'})))
    for name, kinds in (('r', ['평균', '최댓값']), ('b', ['평균', '최댓값']), ('si', STATS_RATE), ('so', STATS_RATE),
                        ('in', STATS_RATE), ('cs', STATS_RATE)):
        if name in vmstat_names:
            target = '서버 메모리' if name in ('si', 'so') else '서버 vmstat'
            summary.samples(target, name, 'memory.log: vmstat', VMSTAT_UNIT.get(name, ''),
                            [(row['time'], row['values'].get(name)) for row in vmstat_rows], kinds, FMT_2)

    # ----- 08 서버 디스크 -----
    iostat_args = command_tokens(commands.get('disk', ''), 'iostat')
    zero_fill = has_short_option(iostat_args, 'z')
    disk_nominal = nominal_interval(iostat_args)
    devices = []
    for sample in disk_samples:
        for name in sample['devices']:
            if name not in devices:
                devices.append(name)
    disk_rows = []  # (측정 시각, 측정 간격, 장치, 출력 여부, 값)
    omitted = 0
    previous = None
    for sample in disk_samples:
        interval = seconds_between(previous, sample['time']) if previous else disk_nominal
        previous = sample['time']
        if not sample['devices']:
            omitted += 1
        for name in devices:
            if name in sample['devices']:
                disk_rows.append((sample['time'], interval, name, '출력됨', sample['devices'][name]))
            elif zero_fill:
                values = {column: (None if column.endswith('_await') or column.endswith('areq-sz') else 0.0) for column in disk_columns}
                disk_rows.append((sample['time'], interval, name, '생략(-z, 활동 없음)', values))
            else:
                checks.add('disk.log', '측정값 누락', time_text(sample['time'], tz), f'{name}의 행이 없다.', '빈칸으로 둔다.')
                disk_rows.append((sample['time'], interval, name, '없음', {column: None for column in disk_columns}))
    if zero_fill and disk_samples:
        checks.add('disk.log', '출력 생략(iostat -z)', '',
                   f'측정 {len(disk_samples)}개 중 {omitted}개에 장치 행이 없다. 장치별로 생략된 행은 「출력 여부」 열로 구분한다.',
                   '-z 는 1초 측정 동안 활동이 없는 장치를 출력하지 않으므로 횟수·처리량은 0, 대기 시간·요청 크기는 빈칸으로 기록한다.')
    interval_check('disk.log', [sample['time'] for sample in disk_samples], checks, tz)
    range_check('disk.log', [sample['time'] for sample in disk_samples], timeline, checks, tz)
    disk_headers = ['측정 종료 시각', '측정 간격(초)', '테스트 구간', 'Device', '장치 구분', '출력 여부'] + \
                   [unit_suffix(name, iostat_unit(name)) for name in disk_columns]
    disk_table = [[excel_time(moment, tz), interval, timeline.of(moment), name, device_kind(name), shown]
                  + [values.get(column) for column in disk_columns] for moment, interval, name, shown, values in disk_rows]
    disk_formats = [FMT_TIME, FMT_3, None, None, None, None] + [FMT_2] * len(disk_columns)
    sheets_in_order.append(('08 서버 디스크', lambda: write_table(
        workbook, '08 서버 디스크', disk_headers, disk_table, disk_formats,
        {'측정 종료 시각': 'iostat -t 가 출력한 시각. 1초 측정 구간의 종료 시각이다.',
         '측정 간격(초)': '앞 측정 시각과의 차이. 첫 측정은 수집 명령에 지정한 간격이다.',
         '장치 구분': '논리 장치(dm-*)는 물리 장치 위에 있어 같은 I/O 가 함께 나타나므로 합산하지 않는다. 종합 요약에는 물리 장치만 넣는다.',
         '출력 여부': 'iostat -z 는 1초 측정 동안 활동이 없는 장치를 출력하지 않는다. 생략된 행은 횟수·처리량을 0, 대기 시간·요청 크기를 빈칸으로 둔다.'})))
    for name in devices:
        if device_kind(name) != '물리':
            continue
        rows_of = [row for row in disk_rows if row[2] == name]
        target = f'서버 디스크 {name}'
        for column in ('r/s', 'w/s', 'rkB/s', 'wkB/s', 'aqu-sz', '%util'):
            if column in disk_columns:
                unit = iostat_unit(column) or ('%' if column.startswith('%') else '/s' if column.endswith('/s') else '')
                summary.samples(target, column, f'disk.log: {name}', unit,
                                [(row[0], row[4].get(column)) for row in rows_of], STATS_RATE, FMT_2)
        for column in ('rkB/s', 'wkB/s'):
            if column in disk_columns:
                summary.total(target, f'{column} × 측정 간격', f'disk.log: {name}', 'KiB',
                              [(row[0], row[4][column] * row[1] if row[4].get(column) is not None else None) for row in rows_of], FMT_1)
        for column in ('r_await', 'w_await'):
            operations = column.replace('_await', '/s')
            if column in disk_columns and operations in disk_columns:
                summary.weighted(target, column, f'disk.log: {name}', 'ms',
                                 [(row[0], row[4].get(column), (row[4].get(operations) or 0) * row[1]) for row in rows_of], FMT_3)

    # ----- 09 서버 네트워크 -----
    interfaces = []
    for row in net_rows:
        if row['key'] not in interfaces:
            interfaces.append(row['key'])
    interval_check('network.log', [row['time'] for row in net_rows], checks, tz)
    range_check('network.log', [row['time'] for row in net_rows], timeline, checks, tz)
    net_headers = ['측정 종료 시각', '측정 시작 시각', '측정 간격(초)', '테스트 구간', 'IFACE', '인터페이스 구분'] + \
                  [unit_suffix(name, sar_unit(name)) for name in net_columns]
    net_table = [[excel_time(row['time'], tz), excel_time(row['start'], tz), seconds_between(row['start'], row['time']),
                  timeline.of(row['time']), row['key'], interface_kind(row['key'])] + [row['values'].get(name) for name in net_columns]
                 for row in net_rows]
    net_formats = [FMT_TIME, FMT_TIME, FMT_3, None, None, None] + [FMT_2] * len(net_columns)
    sheets_in_order.append(('09 서버 네트워크', lambda: write_table(
        workbook, '09 서버 네트워크', net_headers, net_table, net_formats,
        {'인터페이스 구분': 'Docker 브리지와 컨테이너 가상 인터페이스에는 같은 컨테이너 트래픽이 나타나므로 합산하지 않는다. '
                     '종합 요약에는 유선 물리 인터페이스와 Docker 브리지만 넣는다.'})))
    for name in interfaces:
        if interface_kind(name) not in ('유선 물리', 'Docker 브리지'):
            continue
        rows_of = [row for row in net_rows if row['key'] == name]
        target = f'서버 네트워크 {name}'
        for column in ('rxkB/s', 'txkB/s', 'rxpck/s', 'txpck/s'):
            if column in net_columns:
                summary.samples(target, column, f'network.log: {name}', sar_unit(column) or '/s',
                                [(row['time'], row['values'].get(column)) for row in rows_of], STATS_RATE, FMT_2)
        for column in ('rxkB/s', 'txkB/s'):
            if column in net_columns:
                summary.total(target, f'{column} × 측정 간격', f'network.log: {name}', 'KiB',
                              [(row['time'], row['values'][column] * seconds_between(row['start'], row['time'])
                                if row['values'].get(column) is not None else None) for row in rows_of], FMT_1)

    # ----- 10 애플리케이션 프로세스 -----
    main_thread_only = not has_short_option(command_tokens(commands.get('process', ''), 'pidstat'), 't')
    if process_columns and main_thread_only and 'cswch/s' in process_columns:
        values = [row['values'].get('cswch/s') for row in process_rows] + [row['values'].get('nvcswch/s') for row in process_rows]
        all_zero = all(value == 0 for value in values if value is not None)
        checks.add('process.log', '측정 범위 제한', 'cswch/s, nvcswch/s',
                   'pidstat -w 를 -t 없이 실행해 PID 와 번호가 같은 주 스레드의 값만 측정했다.'
                   + (f' 측정 {len(process_rows)}개의 값이 모두 0이다.' if all_zero else ''),
                   '시트에는 「주 스레드만」을 붙여 보존하고 종합 요약에서는 제외한다.')
    pids = {row['pid'] for row in process_rows}
    if service_pid and pids and pids != {service_pid}:
        checks.add('process.log', '측정 구간 불일치', '', f'PID {", ".join(sorted(pids))}가 collection_info.txt 의 서비스 프로세스 번호 {service_pid}와 다르다.',
                   '값은 그대로 기록한다.')
    interval_check('process.log', [row['time'] for row in process_rows], checks, tz)
    range_check('process.log', [row['time'] for row in process_rows], timeline, checks, tz)
    cpu_share_name = '%CPU ÷ 논리 CPU 수 (%)'
    cpu_time_name = 'CPU 사용 시간(%CPU ÷ 100 × 측정 간격) (초)'

    def process_interval(row):
        return seconds_between(row['start'], row['time'])

    def share(value):
        return value / cpu_count if value is not None and cpu_count else None

    proc_headers = ['측정 종료 시각', '측정 시작 시각', '측정 간격(초)', '테스트 구간', 'PID'] + \
                   [unit_suffix(name, pidstat_unit(name, main_thread_only)) for name in process_columns] + [cpu_share_name, cpu_time_name]
    proc_table = []
    for row in process_rows:
        cpu_value = row['values'].get('%CPU')
        proc_table.append([excel_time(row['time'], tz), excel_time(row['start'], tz), process_interval(row), timeline.of(row['time']),
                           to_int(row['pid'])] + [row['values'].get(name) for name in process_columns]
                          + [share(cpu_value), cpu_value / 100 * process_interval(row) if cpu_value is not None else None])
    proc_formats = [FMT_TIME, FMT_TIME, FMT_3, None, FMT_ID] + \
                   [FMT_INT if name in ('VSZ', 'RSS', 'CPU', 'iodelay') else FMT_2 for name in process_columns] + [FMT_3, FMT_3]
    proc_comments = {
        '%CPU': '모든 스레드의 CPU 사용 시간을 합산한 값. 100% 가 CPU 코어 1개에 해당한다.',
        'CPU': '주 스레드가 마지막으로 실행된 코어 번호.',
        cpu_share_name: '서버 전체 CPU 사용률(mpstat all)과 같은 기준으로 환산한 값.',
        cpu_time_name: '이 1초 측정 동안 프로세스가 사용한 CPU 시간.',
        'cswch/s (주 스레드만)': 'pidstat -w 를 -t 없이 실행하면 주 스레드 하나의 값만 출력한다. 프로세스 전체의 컨텍스트 스위칭이 아니다.',
        'nvcswch/s (주 스레드만)': 'pidstat -w 를 -t 없이 실행하면 주 스레드 하나의 값만 출력한다. 프로세스 전체의 컨텍스트 스위칭이 아니다.',
    }
    sheets_in_order.append(('10 애플리케이션 프로세스', lambda: write_table(workbook, '10 애플리케이션 프로세스', proc_headers, proc_table,
                                                                         proc_formats, proc_comments)))
    target = '애플리케이션 프로세스'
    if '%CPU' in process_columns:
        summary.samples(target, '%CPU', 'process.log: pidstat -u', '% (코어 1개 = 100)',
                        [(row['time'], row['values'].get('%CPU')) for row in process_rows], STATS_RATE, FMT_2)
        summary.samples(target, '%CPU ÷ 논리 CPU 수', 'process.log: pidstat -u', '%',
                        [(row['time'], share(row['values'].get('%CPU'))) for row in process_rows], STATS_RATE, FMT_3)
        summary.total(target, 'CPU 사용 시간(%CPU ÷ 100 × 측정 간격)', 'process.log: pidstat -u', '초',
                      [(row['time'], row['values']['%CPU'] / 100 * process_interval(row) if row['values'].get('%CPU') is not None else None)
                       for row in process_rows], FMT_3)
    for name, kinds, unit, number_format in (('RSS', STATS_LEVEL, 'KiB', FMT_INT), ('VSZ', STATS_LEVEL, 'KiB', FMT_INT),
                                             ('minflt/s', STATS_RATE, '/s', FMT_2), ('majflt/s', STATS_RATE, '/s', FMT_2),
                                             ('kB_rd/s', STATS_RATE, 'KiB/s', FMT_2), ('kB_wr/s', STATS_RATE, 'KiB/s', FMT_2)):
        if name in process_columns:
            summary.samples(target, name, 'process.log: pidstat', unit,
                            [(row['time'], row['values'].get(name)) for row in process_rows], kinds, number_format)
    if not main_thread_only:
        for name in ('cswch/s', 'nvcswch/s'):
            if name in process_columns:
                summary.samples(target, name, 'process.log: pidstat -w', '/s',
                                [(row['time'], row['values'].get(name)) for row in process_rows], STATS_RATE, FMT_2)

    # ----- 11 애플리케이션 스레드 수 -----
    interval_check('process_threads.log', [row['time'] for row in thread_rows], checks, tz)
    range_check('process_threads.log', [row['time'] for row in thread_rows], timeline, checks, tz)
    thread_table = [[excel_time(row['time'], tz), timeline.of(row['time']), row['threads']] for row in thread_rows]
    sheets_in_order.append(('11 애플리케이션 스레드 수', lambda: write_table(
        workbook, '11 애플리케이션 스레드 수', ['측정 시각', '테스트 구간', 'Threads'], thread_table, [FMT_TIME, None, FMT_INT],
        {'Threads': '/proc/PID/status 의 Threads 값. GC, JIT 컴파일러, Tomcat 등 JVM 의 모든 스레드 수이며 Tomcat 요청 처리 스레드 수가 아니다.'})))
    summary.samples('애플리케이션 스레드 수', 'Threads', 'process_threads.log', '개',
                    [(row['time'], row['threads']) for row in thread_rows], STATS_LEVEL, FMT_INT)

    # ----- 12 JVM 메모리, 13 JVM GC -----
    interval_check('jvm_gc.log', [row['time'] for row in jstat_rows], checks, tz)
    range_check('jvm_gc.log', [row['time'] for row in jstat_rows], timeline, checks, tz)
    memory_columns = [name for name in jstat_names if name not in JSTAT_GC_COLUMNS and name != 'Timestamp']
    gc_columns = [name for name in JSTAT_GC_COLUMNS if name in jstat_names]
    heap_used_name = '힙 사용량(S0U+S1U+EU+OU) (KiB)'
    heap_capacity_name = '힙 용량(S0C+S1C+EC+OC) (KiB)'

    def heap_sum(values, names):
        parts = [values.get(name) for name in names]
        return clean(sum(parts), 1) if parts and all(part is not None for part in parts) else None

    def heap_used(values):
        return heap_sum(values, ['S0U', 'S1U', 'EU', 'OU'])

    def heap_capacity(values):
        return heap_sum(values, ['S0C', 'S1C', 'EC', 'OC'])

    jvm_headers = ['측정 시각', '테스트 구간'] + (['Timestamp (s)'] if 'Timestamp' in jstat_names else []) + \
                  [f'{name} (KiB)' for name in memory_columns] + [heap_used_name, heap_capacity_name]
    jvm_table = [[excel_time(row['time'], tz), timeline.of(row['time'])]
                 + ([row['values'].get('Timestamp')] if 'Timestamp' in jstat_names else [])
                 + [row['values'].get(name) for name in memory_columns]
                 + [heap_used(row['values']), heap_capacity(row['values'])] for row in jstat_rows]
    jvm_formats = [FMT_TIME, None] + ([FMT_1] if 'Timestamp' in jstat_names else []) + [FMT_1] * (len(memory_columns) + 2)
    sheets_in_order.append(('12 JVM 메모리', lambda: write_table(
        workbook, '12 JVM 메모리', jvm_headers, jvm_table, jvm_formats,
        {'측정 시각': 'jstat 출력 줄 앞에 붙인 서버 시각. 값은 조회 시점의 값이다.',
         'Timestamp (s)': 'JVM 이 시작된 뒤 지난 시간.'})))
    gc_headers = ['측정 시각', '이전 측정 시각', '측정 간격(초)', '테스트 구간']
    for name in gc_columns:
        unit = 's' if name in JSTAT_TIME_COLUMNS else '회'
        gc_headers += [f'{name} ({unit})', f'{name} 구간 증가량 ({unit})']
    average_pause_name = '평균 Young GC 정지 시간(YGCT 구간 증가량 ÷ YGC 구간 증가량) (ms)'
    gc_headers.append(average_pause_name)
    gc_table, previous = [], None
    for row in jstat_rows:
        line = [excel_time(row['time'], tz), excel_time(previous['time'], tz) if previous else None,
                seconds_between(previous['time'], row['time']) if previous else None, timeline.of(row['time'])]
        deltas = {}
        for name in gc_columns:
            current_value = row['values'].get(name)
            delta = None
            if previous is not None and current_value is not None and previous['values'].get(name) is not None:
                delta = clean(current_value - previous['values'][name])
                if delta < 0:
                    checks.add('jvm_gc.log', '누적값 감소', time_text(row['time'], tz), f'{name}가 {previous["values"][name]}에서 {current_value}로 감소했다.',
                               '이 구간의 증가량을 계산하지 않는다.')
                    delta = None
            deltas[name] = delta
            line += [current_value, delta]
        young, young_time = deltas.get('YGC'), deltas.get('YGCT')
        line.append(young_time / young * 1000 if young and young_time is not None else None)
        gc_table.append(line)
        previous = row
    gc_formats = [FMT_TIME, FMT_TIME, FMT_3, None]
    for name in gc_columns:
        gc_formats += [FMT_3, FMT_3] if name in JSTAT_TIME_COLUMNS else [FMT_INT, FMT_INT]
    gc_formats.append(FMT_3)
    sheets_in_order.append(('13 JVM GC', lambda: write_table(
        workbook, '13 JVM GC', gc_headers, gc_table, gc_formats,
        {'CGC (회)': 'G1 에서는 동시 마킹 주기 중 Remark, Cleanup 정지 횟수로 집계된다. 동시 마킹 자체의 실행 시간은 CGCT 에 포함되지 않는다.',
         'GCT (s)': 'JVM 이 시작된 뒤의 누적 GC 시간. 개별 GC 정지 시간이 아니다.',
         average_pause_name: '측정 간격 안에 Young GC 가 두 번 이상이면 개별 정지 시간이 아니라 평균이다. 개별 정지 시간은 GC 로그(-Xlog:gc)가 필요하다.'})))
    summary.samples('JVM 메모리', '힙 사용량(S0U+S1U+EU+OU)', 'jvm_gc.log: jstat -gc', 'KiB',
                    [(row['time'], heap_used(row['values'])) for row in jstat_rows], STATS_LEVEL, FMT_1)
    summary.samples('JVM 메모리', '힙 용량(S0C+S1C+EC+OC)', 'jvm_gc.log: jstat -gc', 'KiB',
                    [(row['time'], heap_capacity(row['values'])) for row in jstat_rows], STATS_CAPACITY, FMT_1)
    for name in ('OU', 'MU'):
        if name in memory_columns:
            summary.samples('JVM 메모리', name, 'jvm_gc.log: jstat -gc', 'KiB',
                            [(row['time'], row['values'].get(name)) for row in jstat_rows], STATS_LEVEL, FMT_1)
    for name in gc_columns:
        summary.cumulative('JVM GC', name, 'jvm_gc.log: jstat -gc', 's' if name in JSTAT_TIME_COLUMNS else '회',
                           [(row['time'], row['values'].get(name)) for row in jstat_rows],
                           FMT_3 if name in JSTAT_TIME_COLUMNS else FMT_INT)
    if 'YGC' in gc_columns and 'YGCT' in gc_columns:
        times = [row['time'] for row in jstat_rows]
        young_series = [(row['time'], row['values'].get('YGC')) for row in jstat_rows]
        young_time_series = [(row['time'], row['values'].get('YGCT')) for row in jstat_rows]
        cells = {}
        for name in timeline.names():
            found = bracket(times, *timeline.bounds(name))
            if found is None:
                cells[name] = (None, '표본 없음')
                continue
            count = cumulative_delta(young_series, *found)
            spent = cumulative_delta(young_time_series, *found)
            cells[name] = (spent / count * 1000 if count and spent is not None else None,
                           range_of_bracket(times[found[0]], times[found[1]], tz, summary.base_date))
        summary.value('JVM GC', '평균 Young GC 정지 시간(YGCT 증가량 ÷ YGC 증가량)', 'jvm_gc.log: jstat -gc', 'ms', '평균', FMT_3, cells)

    # ----- 14 Oracle 컨테이너 -----
    interval_check('oracle_container.log', [row['time'] for row in docker_rows], checks, tz)
    range_check('oracle_container.log', [row['time'] for row in docker_rows], timeline, checks, tz)
    if docker_rows:
        unchanged = all(row[key] == docker_rows[0][key] for row in docker_rows for key in ('net_in', 'net_out', 'block_read', 'block_write'))
        checks.add('oracle_container.log', '누적값 해상도 부족', 'NET I/O, BLOCK I/O',
                   'docker stats 는 컨테이너가 시작된 뒤의 누적값을 유효 숫자 3자리로 출력한다.'
                   + (' 수집하는 동안 값이 한 번도 바뀌지 않았다.' if unchanged else ''),
                   '최초값과 최종값만 기록하고 증가량·초당 처리량은 계산하지 않는다.')
        limits = {row['mem_limit'] for row in docker_rows if row['mem_limit'] is not None}
        checks.add('oracle_container.log', '측정 범위 제한', 'MEM LIMIT',
                   f'MEM LIMIT 는 {", ".join(f"{limit:.1f}MiB" for limit in sorted(limits))}이다. 컨테이너에 메모리 제한을 두지 않으면 호스트 전체 메모리가 출력된다.',
                   'MEM % 는 이 값을 기준으로 한 비율로 기록한다.')
    docker_headers = ['측정 시각', '측정 간격(초)', '테스트 구간', 'NAME', 'CPU % (%)', 'CPU % ÷ 논리 CPU 수 (%)', 'MEM USAGE (MiB)', 'MEM LIMIT (MiB)',
                      'MEM % (%)', 'NET I/O 수신 (GB)', 'NET I/O 송신 (GB)', 'BLOCK I/O 읽기 (GB)', 'BLOCK I/O 쓰기 (GB)', 'PIDS']
    docker_table, previous = [], None
    for row in docker_rows:
        docker_table.append([excel_time(row['time'], tz), seconds_between(previous, row['time']) if previous else None, timeline.of(row['time']),
                             row['name'], row['cpu'], share(row['cpu']), clean(row['mem_usage'], 1), clean(row['mem_limit'], 1), row['mem_percent'],
                             clean(row['net_in']), clean(row['net_out']), clean(row['block_read']), clean(row['block_write']), row['pids']])
        previous = row['time']
    docker_formats = [FMT_TIME, FMT_3, None, None, FMT_2, FMT_3, FMT_1, FMT_1, FMT_2, FMT_2, FMT_2, FMT_2, FMT_2, FMT_INT]
    sheets_in_order.append(('14 Oracle 컨테이너', lambda: write_table(
        workbook, '14 Oracle 컨테이너', docker_headers, docker_table, docker_formats,
        {'측정 시각': 'docker stats --no-stream 을 실행하기 직전에 date 로 기록한 서버 시각.',
         '측정 간격(초)': '조회 사이 대기 시간에 docker stats 실행 시간이 더해진 실제 간격.',
         'CPU % (%)': '100% 가 CPU 코어 1개에 해당한다.',
         'MEM USAGE (MiB)': 'docker stats 의 이진 단위(GiB, MiB) 값을 MiB 로 바꾼 값.',
         'NET I/O 수신 (GB)': '컨테이너가 시작된 뒤의 누적값. docker stats 의 십진 단위(GB = 10^9 bytes) 값이며 유효 숫자가 3자리다.',
         'BLOCK I/O 쓰기 (GB)': '컨테이너가 시작된 뒤의 누적값. 십진 단위(TB 는 1000GB)로 바꾼 값이며 유효 숫자가 3자리다.'})))
    target = 'Oracle 컨테이너'
    summary.samples(target, 'CPU %', 'oracle_container.log: docker stats', '% (코어 1개 = 100)',
                    [(row['time'], row['cpu']) for row in docker_rows], STATS_RATE, FMT_2)
    summary.samples(target, 'CPU % ÷ 논리 CPU 수', 'oracle_container.log: docker stats', '%',
                    [(row['time'], share(row['cpu'])) for row in docker_rows], STATS_RATE, FMT_3)
    summary.samples(target, 'MEM USAGE', 'oracle_container.log: docker stats', 'MiB',
                    [(row['time'], row['mem_usage']) for row in docker_rows], STATS_LEVEL, FMT_1)
    summary.samples(target, 'MEM %', 'oracle_container.log: docker stats', '%',
                    [(row['time'], row['mem_percent']) for row in docker_rows], STATS_LEVEL, FMT_2)
    summary.samples(target, 'PIDS', 'oracle_container.log: docker stats', '개',
                    [(row['time'], row['pids']) for row in docker_rows], STATS_LEVEL, FMT_INT)
    for key, metric in (('net_in', 'NET I/O 수신'), ('net_out', 'NET I/O 송신'), ('block_read', 'BLOCK I/O 읽기'), ('block_write', 'BLOCK I/O 쓰기')):
        summary.samples(target, f'{metric}(누적, 유효 숫자 3자리)', 'oracle_container.log: docker stats', 'GB',
                        [(row['time'], row[key]) for row in docker_rows], STATS_FIRST_LAST, FMT_2)

    # ----- 15, 16, 17 Oracle 세션 -----
    sessions_by_time = {}
    seen = set()
    for number_of_line, moment, record in session_raw:
        key = (moment, record[1], record[2])
        if key in seen:
            checks.add('session_samples.csv', '중복 데이터', f'줄 {number_of_line}', f'SID {record[1]}, SERIAL# {record[2]}가 같은 조회에 두 번 나왔다.', '뒤의 행을 무시한다.')
            continue
        seen.add(key)
        sessions_by_time.setdefault(moment, []).append({
            'sid': to_int(record[1]), 'serial': to_int(record[2]), 'status': record[3], 'event': record[4], 'wait_class': record[5],
            'state': record[6], 'sql_id': record[7], 'blocking': to_int(record[8])})
    session_times = sorted(sessions_by_time)
    interval_check('session_samples.csv', session_times, checks, tz, '조회 결과가 0행인 조회는 파일에 나타나지 않는다. ')
    range_check('session_samples.csv', session_times, timeline, checks, tz)
    state_rows, event_count_rows, detail_rows, previous = [], [], [], None
    for moment in session_times:
        sessions = sessions_by_time[moment]
        active = [session for session in sessions if session['status'] == 'ACTIVE']
        state_rows.append({
            'time': moment, 'interval': seconds_between(previous, moment) if previous else None, 'total': len(sessions),
            'active': len(active), 'inactive': sum(1 for session in sessions if session['status'] == 'INACTIVE'),
            'waiting': sum(1 for session in active if session['state'] == 'WAITING' and session['wait_class'] != 'Idle'),
            'running': sum(1 for session in active if session['state'] != 'WAITING'),
            'blocked': sum(1 for session in sessions if session['blocking'] is not None)})
        previous = moment
        combination = {}
        for session in sessions:
            key = (session['status'], session['event'], session['wait_class'], session['state'])
            combination[key] = combination.get(key, 0) + 1
        for key in sorted(combination):
            event_count_rows.append([excel_time(moment, tz), timeline.of(moment), *key, combination[key]])
        for session in sorted(sessions, key=lambda item: (item['sid'] or 0)):
            detail_rows.append([excel_time(moment, tz), timeline.of(moment), session['sid'], session['serial'], session['status'], session['event'],
                                session['wait_class'], session['state'], session['sql_id'] or None, session['blocking']])
    if state_rows and all(row['active'] == 0 for row in state_rows):
        checks.add('session_samples.csv', '관측 결과', '', f'조회 {len(state_rows)}번 모두에서 ACTIVE 세션이 없다.',
                   '조회 시점의 상태만 기록한다. 조회와 조회 사이에 시작되고 끝난 대기는 나타나지 않는다.')
    active_waiting = 'ACTIVE이면서 비유휴 대기(STATE=WAITING, WAIT_CLASS≠Idle)'
    active_running = 'ACTIVE이면서 STATE≠WAITING'
    blocked_name = '블로킹된 세션 수(BLOCKING_SESSION 있음)'
    session_headers = ['측정 시각', '측정 간격(초)', '테스트 구간', '전체 세션 수', 'ACTIVE', 'INACTIVE', active_waiting, active_running, blocked_name]
    session_table = [[excel_time(row['time'], tz), row['interval'], timeline.of(row['time']), row['total'], row['active'], row['inactive'],
                      row['waiting'], row['running'], row['blocked']] for row in state_rows]
    session_comments = {
        '측정 시각': 'v$session 조회 결과의 SAMPLE_TIME(systimestamp). 조회한 순간의 상태다.',
        '전체 세션 수': 'username 이 조회 대상 계정인 세션 수. 수집기는 sysdba 로 조회하므로 포함되지 않는다.',
        active_running: 'STATE 가 WAITED SHORT TIME 또는 WAITED KNOWN TIME 이면 마지막 대기를 끝내고 CPU 에서 실행 중이거나 CPU 를 기다리는 상태다.'}
    sheets_in_order.append(('15 Oracle 세션 상태', lambda: write_table(
        workbook, '15 Oracle 세션 상태', session_headers, session_table, [FMT_TIME, FMT_3, None] + [FMT_INT] * 6, session_comments)))
    sheets_in_order.append(('16 Oracle 세션 대기 이벤트별 수', lambda: write_table(
        workbook, '16 Oracle 세션 대기 이벤트별 수', ['측정 시각', '테스트 구간', 'STATUS', 'EVENT', 'WAIT_CLASS', 'STATE', '세션 수'],
        event_count_rows, [FMT_TIME, None, None, None, None, None, FMT_INT], None, None, [24, 12, 12, 40, 16, 20, 10])))
    sheets_in_order.append(('17 Oracle 세션 상세', lambda: write_table(
        workbook, '17 Oracle 세션 상세', ['측정 시각', '테스트 구간', 'SID', 'SERIAL#', 'STATUS', 'EVENT', 'WAIT_CLASS', 'STATE', 'SQL_ID', 'BLOCKING_SESSION'],
        detail_rows, [FMT_TIME, None, FMT_ID, FMT_ID, None, None, None, None, None, FMT_ID], None, None,
        [24, 12, 8, 10, 12, 40, 16, 20, 16, 18])))
    target = 'Oracle 세션 상태'
    summary.samples(target, '전체 세션 수', 'session_samples.csv: v$session', '개',
                    [(row['time'], row['total']) for row in state_rows], ['표본 수', '최솟값', '최댓값', '평균'], FMT_2)
    for key, metric in (('active', 'ACTIVE'), ('waiting', active_waiting), ('running', active_running), ('blocked', blocked_name)):
        summary.samples(target, metric, 'session_samples.csv: v$session', '개',
                        [(row['time'], row[key]) for row in state_rows], STATS_SESSION, FMT_2)

    # ----- 18 Oracle 시스템 통계 -----
    stat_series, seen = {}, set()
    for number_of_line, moment, record in sysstat_raw:
        if (moment, record[1]) in seen:
            checks.add('sysstat_snapshots.csv', '중복 데이터', f'줄 {number_of_line}', f'{record[1]}가 같은 스냅샷에 두 번 나왔다.', '뒤의 행을 무시한다.')
            continue
        seen.add((moment, record[1]))
        value = to_int(record[2])
        if value is None:
            checks.add('sysstat_snapshots.csv', '숫자 변환 실패', f'줄 {number_of_line}', f'「{record[2]}」을(를) 숫자로 변환할 수 없다.', '빈칸으로 둔다.')
        stat_series.setdefault(record[1], []).append((moment, value))
    stat_times = sorted({moment for _, moment, _ in sysstat_raw})
    for name, series in stat_series.items():
        series.sort(key=lambda point: point[0])
        missing = [moment for moment in stat_times if moment not in {point[0] for point in series}]
        for moment in missing:
            checks.add('sysstat_snapshots.csv', '측정값 누락', time_text(moment, tz), f'{name} 값이 없다.', '앞뒤 측정으로 증가량을 계산한다.')
    interval_check('sysstat_snapshots.csv', stat_times, checks, tz)
    range_check('sysstat_snapshots.csv', stat_times, timeline, checks, tz)
    stat_rows = []
    for name, series in stat_series.items():
        for (earlier, earlier_value), (moment, value) in zip([(None, None)] + series[:-1], series):
            delta = per_second = interval = None
            if earlier is not None:
                interval = seconds_between(earlier, moment)
                if value is not None and earlier_value is not None:
                    if value < earlier_value:
                        checks.add('sysstat_snapshots.csv', '누적값 감소', time_text(moment, tz), f'{name}가 {earlier_value}에서 {value}로 감소했다.',
                                   '이 구간의 증가량을 계산하지 않는다(인스턴스 재시작 또는 통계 초기화 가능성).')
                    else:
                        delta = value - earlier_value
                        per_second = delta / interval if interval > 0 else None
            stat_rows.append((moment, name, value, earlier, interval, delta, per_second))
    stat_rows.sort(key=lambda row: (row[0], list(stat_series).index(row[1])))
    stat_table = [[excel_time(moment, tz), timeline.of(moment), name, SYSSTAT_UNIT.get(name, ''), value, excel_time(earlier, tz), interval, delta, per_second]
                  for moment, name, value, earlier, interval, delta, per_second in stat_rows]
    sheets_in_order.append(('18 Oracle 시스템 통계', lambda: write_table(
        workbook, '18 Oracle 시스템 통계', ['측정 시각', '테스트 구간', 'NAME', '단위', 'VALUE', '이전 측정 시각', '측정 간격(초)', '구간 증가량', '초당 증가량'],
        stat_table, [FMT_TIME, None, None, None, FMT_INT, FMT_TIME, FMT_3, FMT_INT, FMT_3],
        {'VALUE': 'v$sysstat 의 인스턴스 전체 누적값. 수집기 자신의 조회와 백그라운드 프로세스의 작업도 포함한다.'}, None,
        [24, 12, 24, 8, 18, 24, 12, 14, 14])))
    for name, series in stat_series.items():
        summary.cumulative('Oracle 시스템 통계', name, 'sysstat_snapshots.csv: v$sysstat', SYSSTAT_UNIT.get(name, ''), series, FMT_INT)

    # ----- 19, 20 Oracle 대기 이벤트 -----
    event_values, event_class, seen = {}, {}, set()
    for number_of_line, moment, record in event_raw:
        if (moment, record[1]) in seen:
            checks.add('system_event_snapshots.csv', '중복 데이터', f'줄 {number_of_line}', f'{record[1]}가 같은 스냅샷에 두 번 나왔다.', '뒤의 행을 무시한다.')
            continue
        seen.add((moment, record[1]))
        waits, micro = to_int(record[3]), to_int(record[4])
        if waits is None or micro is None:
            checks.add('system_event_snapshots.csv', '숫자 변환 실패', f'줄 {number_of_line}', 'TOTAL_WAITS 또는 TIME_WAITED_MICRO 를 숫자로 변환할 수 없다.', '빈칸으로 둔다.')
        event_values.setdefault(record[1], {})[moment] = (waits, micro)
        event_class[record[1]] = record[2]
    event_times = sorted({moment for _, moment, _ in event_raw})
    interval_check('system_event_snapshots.csv', event_times, checks, tz)
    range_check('system_event_snapshots.csv', event_times, timeline, checks, tz)

    def event_series(event):
        """스냅샷마다 (시각, 대기 횟수, 대기 시간 µs). 처음 나타나기 전은 0, 나타난 뒤 빠지면 None."""
        values = event_values.get(event, {})
        appeared, result = False, []
        for moment in event_times:
            if moment in values:
                appeared = True
                result.append((moment,) + values[moment])
            elif appeared:
                checks.add('system_event_snapshots.csv', '측정값 누락', time_text(moment, tz), f'{event}가 앞 스냅샷에는 있었는데 이 스냅샷에는 없다.',
                           '이 스냅샷의 값을 빈칸으로 두고 증가량을 계산하지 않는다.')
                result.append((moment, None, None))
            else:
                result.append((moment, 0, 0))
        return result

    series_of_event = {event: event_series(event) for event in event_values}
    for event in EVENT_CATEGORY:
        if event not in series_of_event and event_times:
            series_of_event[event] = [(moment, 0, 0) for moment in event_times]
    event_series_rows = []
    for event in sorted(event_values):
        series = series_of_event[event]
        for index, (moment, waits, micro) in enumerate(series):
            if moment not in event_values[event]:
                continue  # 아직 나타나지 않은 스냅샷은 시계열 시트에 행을 만들지 않는다.
            earlier = series[index - 1] if index > 0 else None
            interval = delta_waits = delta_micro = per_second = average = None
            if earlier is not None:
                interval = seconds_between(earlier[0], moment)
                if waits is not None and earlier[1] is not None:
                    if waits < earlier[1] or micro < earlier[2]:
                        checks.add('system_event_snapshots.csv', '누적값 감소', time_text(moment, tz), f'{event}의 누적값이 감소했다.',
                                   '이 구간의 증가량을 계산하지 않는다(인스턴스 재시작 또는 통계 초기화 가능성).')
                    else:
                        delta_waits, delta_micro = waits - earlier[1], micro - earlier[2]
                        per_second = delta_waits / interval if interval > 0 else None
                        average = delta_micro / delta_waits / 1000 if delta_waits else None
            event_series_rows.append([excel_time(moment, tz), timeline.of(moment), event, event_class.get(event), EVENT_CATEGORY.get(event),
                                      waits, micro, excel_time(earlier[0], tz) if earlier else None, interval, delta_waits, delta_micro,
                                      per_second, average])
    event_series_rows.sort(key=lambda row: (row[0], row[2]))
    sheets_in_order.append(('20 Oracle 대기 이벤트 시계열', lambda: write_table(
        workbook, '20 Oracle 대기 이벤트 시계열',
        ['측정 시각', '테스트 구간', 'EVENT', 'WAIT_CLASS', '비교 분류', 'TOTAL_WAITS', 'TIME_WAITED_MICRO (µs)', '이전 측정 시각', '측정 간격(초)',
         '대기 횟수 구간 증가량', '대기 시간 구간 증가량 (µs)', '초당 대기 횟수', '평균 대기 시간(대기 시간 증가량 ÷ 대기 횟수 증가량) (ms)'],
        event_series_rows, [FMT_TIME, None, None, None, None, FMT_INT, FMT_INT, FMT_TIME, FMT_3, FMT_INT, FMT_INT, FMT_3, FMT_3],
        {'EVENT': 'v$system_event 에서 Idle 클래스를 뺀 인스턴스 전체의 누적값. 인스턴스가 시작된 뒤 한 번이라도 대기한 이벤트만 나온다.',
         '비교 분류': '동시성 제어 기술을 비교할 때 먼저 확인하는 이벤트의 분류. 스크립트의 EVENT_CATEGORY 목록이다.'},
        None, [24, 12, 40, 16, 14, 14, 18, 24, 12, 14, 16, 14, 22])))
    summary_event_rows = []
    for name in timeline.names():
        start, end = timeline.bounds(name)
        found = bracket(event_times, start, end)
        if found is None:
            continue
        first, last = found
        duration = seconds_between(event_times[first], event_times[last])
        for event, series in series_of_event.items():
            begin, finish = series[first], series[last]
            window = series[first:last + 1]
            valid = all(point[1] is not None for point in window) and \
                all(later[1] >= earlier[1] and later[2] >= earlier[2] for earlier, later in zip(window, window[1:]))
            delta_waits = finish[1] - begin[1] if valid else None
            delta_micro = finish[2] - begin[2] if valid else None
            summary_event_rows.append([name, excel_time(event_times[first], tz), excel_time(event_times[last], tz), duration, event,
                                       event_class.get(event), EVENT_CATEGORY.get(event), begin[1], finish[1], begin[2], finish[2],
                                       delta_waits, delta_micro / 1000 if delta_micro is not None else None,
                                       delta_micro / delta_waits / 1000 if delta_waits else None,
                                       delta_waits / duration if delta_waits is not None and duration > 0 else None])
    order = {name: index for index, name in enumerate(timeline.names())}
    summary_event_rows.sort(key=lambda row: (order[row[0]], -(row[12] or 0), -(row[11] or 0), row[4]))
    sheets_in_order.append(('19 Oracle 대기 이벤트 요약', lambda: write_table(
        workbook, '19 Oracle 대기 이벤트 요약',
        ['테스트 구간', '증가량 계산 시작 스냅샷 시각', '증가량 계산 종료 스냅샷 시각', '증가량 계산 기간(초)', 'EVENT', 'WAIT_CLASS', '비교 분류',
         '최초 TOTAL_WAITS', '최종 TOTAL_WAITS', '최초 TIME_WAITED_MICRO (µs)', '최종 TIME_WAITED_MICRO (µs)',
         '대기 횟수 증가량', '대기 시간 증가량 (ms)', '평균 대기 시간(대기 시간 증가량 ÷ 대기 횟수 증가량) (ms)', '초당 대기 횟수'],
        summary_event_rows, [None, FMT_TIME, FMT_TIME, FMT_3, None, None, None, FMT_INT, FMT_INT, FMT_INT, FMT_INT, FMT_INT, FMT_3, FMT_3, FMT_3],
        {'증가량 계산 시작 스냅샷 시각': '테스트 구간을 바깥에서 감싸는 두 스냅샷 가운데 앞 스냅샷.',
         '비교 분류': '동시성 제어 기술을 비교할 때 먼저 확인하는 이벤트의 분류.',
         '최초 TOTAL_WAITS': '앞 스냅샷에 없던 이벤트는 그때까지 대기한 적이 없으므로 0으로 기록한다.'},
        None, [12, 24, 24, 12, 40, 16, 14, 14, 14, 18, 18, 12, 14, 22, 12])))
    for event, category in EVENT_CATEGORY.items():
        series = series_of_event.get(event, [])
        times = [point[0] for point in series]
        cells_waits, cells_time, cells_average = {}, {}, {}
        for name in timeline.names():
            found = bracket(times, *timeline.bounds(name))
            if found is None:
                cells_waits[name] = cells_time[name] = cells_average[name] = (None, '표본 없음')
                continue
            text = range_of_bracket(times[found[0]], times[found[1]], tz, summary.base_date)
            waits = cumulative_delta([(point[0], point[1]) for point in series], *found)
            micro = cumulative_delta([(point[0], point[2]) for point in series], *found)
            cells_waits[name] = (waits, text)
            cells_time[name] = (micro / 1000 if micro is not None else None, text)
            cells_average[name] = (micro / waits / 1000 if waits and micro is not None else None, text)
        metric = f'{event} ({category})'
        summary.value('Oracle 대기 이벤트', metric, 'system_event_snapshots.csv: v$system_event', '회', '대기 횟수 증가량', FMT_INT, cells_waits)
        summary.value('Oracle 대기 이벤트', metric, 'system_event_snapshots.csv: v$system_event', 'ms', '대기 시간 증가량', FMT_3, cells_time)
        summary.value('Oracle 대기 이벤트', metric, 'system_event_snapshots.csv: v$system_event', 'ms', '평균 대기 시간', FMT_3, cells_average)

    # ----- 수집 오류 출력 -----
    stderr_text = texts['collector_stderr.log']
    if stderr_text and stderr_text.strip():
        for number_of_line, line in enumerate(stderr_text.split('\n'), 1):
            if line.strip():
                checks.add('collector_stderr.log', '수집 오류', f'줄 {number_of_line}', line.strip()[:200], '수집 명령의 오류 출력이다. 해당 원본의 값을 함께 확인한다.')

    gc_start = parse_iso((texts['jvm_gc_start.txt'] or '').strip())
    if jstat_rows and gc_start and jstat_rows[0]['time'] < gc_start:
        checks.add('jvm_gc.log', '측정 구간 불일치', time_text(jstat_rows[0]['time'], tz), 'jvm_gc_start.txt 의 시작 시각보다 이른 측정이 있다.', '값은 그대로 기록한다.')

    # ----- 01 종합 요약 -----
    segment_names = timeline.names()
    summary_headers = ['측정 대상', '지표', '원본', '단위', '통계']
    for name in segment_names:
        summary_headers += [name, f'{name} 표본 범위']
    summary_table, summary_formats_by_row = [], []
    for row in summary.rows:
        line = [row['target'], row['metric'], row['source'], row['unit'], row['kind']]
        for name in segment_names:
            value, text = row['cells'].get(name, (None, ''))
            line += [value, text]
        summary_table.append(line)
        summary_formats_by_row.append(row['format'])
    if timeline.has_run_info:
        basis = (f'테스트 구간은 실행정보 파일의 요청 발생 시작·종료 예정 시각(노트북 시계)과 안정화 길이 {timeline.warmup_sec:g}초로 나눴다. '
                 f'자원 로그는 서버 시계이며 두 시각을 보정하지 않았다(측정 전에 확인한 시계 차이: {args.clock_offset}).')
    else:
        basis = '실행정보 파일을 지정하지 않아 전체 수집 구간만 집계했다.'
    notes = [
        '서버 자원 사용량 및 시스템 상태 측정 결과 종합 요약',
        basis,
        '1초 평균값은 측정 종료 시각, 순간값은 조회 시각으로 테스트 구간을 정했다. 누적값은 테스트 구간을 바깥에서 감싸는 두 스냅샷의 차이이며, 두 스냅샷의 시각과 증가량 계산 기간을 「표본 범위」에 기록했다.',
        '백분위수는 엑셀 PERCENTILE.INC 와 같은 선형 보간으로 계산했다. 서버 CPU(mpstat all)는 코어 전체의 평균이고, 프로세스·컨테이너 CPU 는 100% 가 코어 1개다.',
        '애플리케이션 프로세스의 cswch/s, nvcswch/s 는 주 스레드만 측정한 값이라 제외했다(데이터 검증 시트 참조).' if main_thread_only else
        '애플리케이션 프로세스의 cswch/s, nvcswch/s 를 포함했다.',
    ]
    sheets_in_order.append(('01 종합 요약', lambda: write_summary(workbook, summary_headers, summary_table, summary_formats_by_row, notes, segment_names)))

    # ----- 02 수집 환경 -----
    env_rows = [['스크립트 입력: 수집 디렉터리', str(directory.resolve()), '명령행 인자'],
                ['스크립트 입력: 실행정보 파일', str(Path(args.run_info).resolve()) if args.run_info else '지정하지 않음', '명령행 인자'],
                ['스크립트 입력: 안정화 구간 길이(초)', f'{args.warmup_sec:g}', '명령행 인자'],
                ['스크립트 입력: 노트북과 서버의 시계 차이', args.clock_offset, '명령행 인자']]
    env_rows += [[key, value, 'collection_info.txt'] for key, value in info_items]
    env_rows.append(['JVM GC 통계 수집 시작 시각', (texts['jvm_gc_start.txt'] or '').strip(), 'jvm_gc_start.txt'])
    env_rows += [[f'수집 명령: {name}', command, 'collector_commands.txt'] for name, command in commands.items()]
    for line in (texts['collector_pids.txt'] or '').split('\n'):
        tokens = line.split()
        if len(tokens) >= 3:
            env_rows.append([f'수집 프로세스: {tokens[0]}', f'PID {tokens[1]}, 종료 방식 {tokens[2]}', 'collector_pids.txt'])
    env_rows.append(['수집 명령의 오류 출력', '없음(빈 파일)' if not (stderr_text or '').strip() else f'{len(stderr_text.strip().splitlines())}줄(데이터 검증 시트 참조)',
                     'collector_stderr.log'])
    env_rows.append(['수집 종료 요청 파일(stop_requested)', '있음' if (directory / 'stop_requested').exists() else '없음', 'stop_requested'])
    for token in (texts['jvm_flags.log'] or '').split():
        if token.startswith('-XX:'):
            body = token[4:]
            if body[:1] in '+-':
                env_rows.append([body[1:], '사용' if body[0] == '+' else '사용 안 함', 'jvm_flags.log'])
            elif '=' in body:
                name, value = body.split('=', 1)
                env_rows.append([f'{name} (bytes)' if name.endswith('Size') else name, value, 'jvm_flags.log'])
    heap_lines = [line.strip() for line in (texts['jvm_heap_info.log'] or '').split('\n')[1:] if line.strip()]
    for line in heap_lines:
        env_rows.append(['수집 시작 시점 힙·메타스페이스', line, 'jvm_heap_info.log'])
    sql_directory = directory / 'sql'
    if sql_directory.is_dir():
        for path in sorted(sql_directory.glob('*.sql')):
            env_rows.append([f'조회문: {path.name}', path.read_text(encoding='utf-8', errors='replace').strip().replace('\n', ' / '), f'sql/{path.name}'])
    else:
        checks.add('sql', '입력 파일 누락', '', 'sql 폴더가 없다.', '조회문을 수집 환경 시트에 기록하지 않는다.')
    for key, value in run_items or []:
        env_rows.append([key, value, Path(args.run_info).name])
    sheets_in_order.append(('02 수집 환경', lambda: write_table(workbook, '02 수집 환경', ['항목', '값', '출처'], env_rows, [None, None, None],
                                                               None, None, [44, 110, 28])))

    # ----- 03 측정 구간 -----
    sources = [
        ('cpu.log (mpstat)', '1초 평균값', [row['time'] for row in cpu_all], False),
        ('memory.log (vmstat)', '1초 평균값과 순간값', [row['time'] for row in vmstat_rows], False),
        ('memory_available.log (free)', '순간값', [row['time'] for row in free_rows], False),
        ('disk.log (iostat)', '1초 평균값', [sample['time'] for sample in disk_samples], False),
        ('network.log (sar)', '1초 평균값', sorted({row['time'] for row in net_rows}), False),
        ('process.log (pidstat)', '1초 평균값과 순간값', [row['time'] for row in process_rows], False),
        ('process_threads.log', '순간값', [row['time'] for row in thread_rows], False),
        ('jvm_gc.log (jstat) 용량·사용량', '순간값', [row['time'] for row in jstat_rows], False),
        ('jvm_gc.log (jstat) GC 횟수·시간', '누적값', [row['time'] for row in jstat_rows], True),
        ('oracle_container.log (docker stats)', '순간값', [row['time'] for row in docker_rows], False),
        ('session_samples.csv (v$session)', '순간값', session_times, False),
        ('sysstat_snapshots.csv (v$sysstat)', '누적값', stat_times, True),
        ('system_event_snapshots.csv (v$system_event)', '누적값', event_times, True),
    ]
    segment_table = [[name, excel_time(start, tz), excel_time(end, tz), seconds_between(start, end), basis_text]
                     for name, start, end, basis_text in timeline.segments()]
    range_table = []
    for label, nature, times, cumulative in sources:
        for name in segment_names:
            if cumulative:
                found = bracket(times, *timeline.bounds(name))
                if found is None:
                    range_table.append([label, nature, name, None, None, None, None])
                else:
                    range_table.append([label, nature, name, excel_time(times[found[0]], tz), excel_time(times[found[1]], tz), found[1] - found[0] + 1,
                                        seconds_between(times[found[0]], times[found[1]])])
            else:
                selected = times if name == SEG_ALL else [moment for moment in times if timeline.of(moment) == name]
                range_table.append([label, nature, name, excel_time(selected[0], tz) if selected else None,
                                    excel_time(selected[-1], tz) if selected else None, len(selected), None])
    def sleep_seconds(command):
        match = re.search(r'sleep\s+"?\$?(\w+)"?', command or '')
        if not match:
            return None
        return to_number(match[1])

    jstat_tokens = command_tokens(commands.get('jvm_gc', ''), 'jstat')
    jstat_numbers = [to_number(token) for token in jstat_tokens if to_number(token) is not None]
    configured = {
        'cpu.log (mpstat)': (nominal_interval(command_tokens(commands.get('cpu', ''), 'mpstat')), '수집 명령의 간격 인자'),
        'memory.log (vmstat)': (nominal_interval(command_tokens(commands.get('memory', ''), 'vmstat')), '수집 명령의 간격 인자'),
        'memory_available.log (free)': (sleep_seconds(commands.get('memory_available')), '수집 명령의 sleep 시간(free 실행 시간 제외)'),
        'disk.log (iostat)': (disk_nominal, '수집 명령의 간격 인자'),
        'network.log (sar)': (nominal_interval(command_tokens(commands.get('network', ''), 'sar')), '수집 명령의 간격 인자'),
        'process.log (pidstat)': (nominal_interval(command_tokens(commands.get('process', ''), 'pidstat')), '수집 명령의 간격 인자'),
        'process_threads.log': (sleep_seconds(commands.get('process_threads')), '수집 명령의 sleep 시간(조회 시간 제외)'),
        'jvm_gc.log (jstat) 용량·사용량': (jstat_numbers[-1] / 1000 if jstat_numbers else None, '수집 명령의 간격 인자(ms)'),
        'oracle_container.log (docker stats)': (to_number(info.get('Oracle 컨테이너 자원 조회 사이 대기 시간(초)')),
                                                '조회 사이 대기 시간(docker stats 실행 시간 제외)'),
        'session_samples.csv (v$session)': (to_number(info.get('Oracle 세션 상태 조회 간격(초)')), 'collection_info.txt'),
        'sysstat_snapshots.csv (v$sysstat)': (to_number(info.get('Oracle 누적 통계 저장 간격(초)')), 'collection_info.txt'),
        'system_event_snapshots.csv (v$system_event)': (to_number(info.get('Oracle 누적 통계 저장 간격(초)')), 'collection_info.txt'),
    }
    interval_table = []
    for label, nature, times, cumulative in sources:
        if label not in configured:
            continue
        unique = sorted(set(times))
        gaps = sorted(seconds_between(earlier, later) for earlier, later in zip(unique, unique[1:]))
        setting, setting_basis = configured[label]
        interval_table.append([label, setting, setting_basis, len(unique), gaps[0] if gaps else None,
                               percentile(gaps, 0.5) if gaps else None, gaps[-1] if gaps else None])
    sheets_in_order.append(('03 측정 구간', lambda: write_ranges(workbook, segment_table, range_table, interval_table, timeline)))

    # ----- 21 데이터 검증 -----
    sheets_in_order.append(('21 데이터 검증', lambda: write_table(
        workbook, '21 데이터 검증', ['원본 파일', '검증 항목', '위치', '내용', '처리'], checks.rows, [None] * 5, None, None, [30, 22, 40, 90, 70])))

    for title, build in sorted(sheets_in_order, key=lambda item: item[0]):
        build()
    output.parent.mkdir(parents=True, exist_ok=True)
    apply_display_terms(workbook)
    workbook.save(output)
    print(f'저장했다: {output}')
    print(f'데이터 검증 결과 {len(checks.rows)}건')


def write_summary(workbook, headers, rows, row_formats, notes, segment_names):
    sheet = write_table(workbook, '01 종합 요약', headers, rows, [None] * len(headers), None, notes,
                        [18, 52, 36, 16, 18] + [14, 52] * len(segment_names))
    header_row = len(notes) + 2
    for offset, number_format in enumerate(row_formats):
        row_number = header_row + 1 + offset
        for index in range(len(segment_names)):
            cell = sheet.cell(row=row_number, column=6 + index * 2)
            if cell.value is not None:
                cell.number_format = number_format
    sheet.cell(row=1, column=1).font = FONT_TITLE
    return sheet


def write_ranges(workbook, segment_table, range_table, interval_table, timeline):
    sheet = workbook.create_sheet('03 측정 구간')
    sheet.append(['테스트 구간의 경계'])
    sheet.cell(row=1, column=1).font = FONT_TITLE
    if not timeline.has_run_info:
        sheet.append(['실행정보 파일을 지정하지 않아 전체 수집 구간만 집계했다.'])
    header = ['테스트 구간', '시작 시각', '종료 시각', '길이(초)', '기준']
    sheet.append(header)
    header_row = sheet.max_row
    for index in range(1, len(header) + 1):
        cell = sheet.cell(row=header_row, column=index)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER
    for row in segment_table:
        sheet.append(row)
        for column, number_format in ((2, FMT_TIME), (3, FMT_TIME), (4, FMT_3)):
            sheet.cell(row=sheet.max_row, column=column).number_format = number_format
    sheet.append([])
    sheet.append(['원본별 설정 간격과 실제 측정 간격'])
    sheet.cell(row=sheet.max_row, column=1).font = FONT_TITLE
    header = ['원본 파일', '설정 간격(초)', '설정값 출처', '표본 수', '실제 간격 최솟값(초)', '실제 간격 중앙값(초)', '실제 간격 최댓값(초)']
    sheet.append(header)
    for index in range(1, len(header) + 1):
        cell = sheet.cell(row=sheet.max_row, column=index)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER
    for row in interval_table:
        sheet.append(row)
        for column, number_format in ((2, FMT_3), (4, FMT_INT), (5, FMT_3), (6, FMT_3), (7, FMT_3)):
            if sheet.cell(row=sheet.max_row, column=column).value is not None:
                sheet.cell(row=sheet.max_row, column=column).number_format = number_format
    sheet.append([])
    sheet.append(['원본별로 실제 사용한 측정 범위'])
    sheet.cell(row=sheet.max_row, column=1).font = FONT_TITLE
    sheet.append(['1초 평균값은 측정 종료 시각, 순간값은 조회 시각이 테스트 구간 시작 시각보다 늦고 테스트 구간 종료 시각 이하이면 그 테스트 구간에 넣었다. '
                  '누적값은 테스트 구간 시작 시각 이하의 마지막 스냅샷과 테스트 구간 종료 시각 이상의 첫 스냅샷으로 증가량을 계산했다.'])
    header = ['원본 파일', '값 유형', '테스트 구간', '첫 표본 시각', '마지막 표본 시각', '표본 수', '증가량 계산 기간(초)']
    sheet.append(header)
    header_row = sheet.max_row
    for index in range(1, len(header) + 1):
        cell = sheet.cell(row=header_row, column=index)
        cell.font, cell.fill, cell.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER
    for row in range_table:
        sheet.append(row)
        for column, number_format in ((4, FMT_TIME), (5, FMT_TIME), (6, FMT_INT), (7, FMT_3)):
            if sheet.cell(row=sheet.max_row, column=column).value is not None:
                sheet.cell(row=sheet.max_row, column=column).number_format = number_format
    sheet.auto_filter.ref = f'A{header_row}:G{sheet.max_row}'
    for index, width in enumerate([44, 44, 16, 24, 24, 12, 18], 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    return sheet


# ---------------------------------------------------------------------------
# 엑셀 표시 용어 정규화 (원본 필드명·집계 키·계산 로직과 분리)
# ---------------------------------------------------------------------------
DISPLAY_SHEETS = {
    '01 종합 요약': '01 측정 결과 요약', '02 수집 환경': '02 측정 환경 및 설정',
    '03 측정 구간': '03 측정 구간 및 수집 범위', '04 서버 CPU': '04 서버 CPU 사용률',
    '05 서버 CPU 코어별': '05 논리 CPU별 사용률', '06 서버 메모리': '06 서버 메모리 사용량',
    '07 서버 vmstat': '07 시스템 활동 지표', '08 서버 디스크': '08 디스크 입출력',
    '09 서버 네트워크': '09 네트워크 송수신', '10 애플리케이션 프로세스': '10 애플리케이션 자원 사용량',
    '13 JVM GC': '13 JVM GC 통계', '14 Oracle 컨테이너': '14 Oracle 컨테이너 자원 사용량',
    '16 Oracle 세션 대기 이벤트별 수': '16 Oracle 세션 상태 및 이벤트별 집계',
    '19 Oracle 대기 이벤트 요약': '19 Oracle 대기 이벤트 구간별 통계', '21 데이터 검증': '21 측정 데이터 검증',
}
DISPLAY_METRICS = {
    '%usr':'사용자 영역 CPU 사용률(%usr)', '%nice':'nice 적용 사용자 영역 CPU 사용률(%nice)',
    '%sys':'커널 영역 CPU 사용률(%sys)', '%system':'커널 영역 CPU 사용률(%system)',
    '%iowait':'I/O 대기 시간 비율(%iowait)', '%irq':'하드웨어 인터럽트 처리 시간 비율(%irq)',
    '%soft':'소프트웨어 인터럽트 처리 시간 비율(%soft)', '%steal':'가상 CPU 도난 시간 비율(%steal)',
    '%guest':'게스트 CPU 사용률(%guest)', '%gnice':'nice 적용 게스트 CPU 사용률(%gnice)',
    '%idle':'CPU 유휴 시간 비율(%idle)', '%wait':'CPU 실행 대기 시간 비율(%wait)',
    '%CPU':'프로세스 CPU 사용률(%CPU)', '%MEM':'물리 메모리 대비 RSS 비율(%MEM)',
    'Mem total':'전체 메모리 용량(Mem total)', 'Mem used':'메모리 사용량(Mem used)',
    'Mem free':'미사용 메모리(Mem free)', 'Mem shared':'공유 메모리 사용량(Mem shared)',
    'Mem buff/cache':'버퍼 및 캐시 메모리(Mem buff/cache)', 'Mem available':'가용 메모리(Mem available)',
    'Swap total':'스왑 전체 용량(Swap total)', 'Swap used':'스왑 사용량(Swap used)', 'Swap free':'스왑 여유 용량(Swap free)',
    'r':'실행 가능 태스크 수(r)', 'b':'I/O 대기 태스크 수(b)', 'swpd':'스왑 사용량(swpd)',
    'free':'미사용 메모리(free)', 'buff':'버퍼 메모리(buff)', 'cache':'캐시 메모리(cache)',
    'si':'스왑 인 전송률(si)', 'so':'스왑 아웃 전송률(so)', 'bi':'블록 장치 읽기 처리량(bi)', 'bo':'블록 장치 쓰기 처리량(bo)',
    'in':'초당 인터럽트 횟수(in)', 'cs':'초당 컨텍스트 스위칭 횟수(cs)',
    'us':'사용자 영역 CPU 사용률(us)', 'sy':'커널 영역 CPU 사용률(sy)', 'id':'CPU 유휴 시간 비율(id)',
    'wa':'I/O 대기 시간 비율(wa)', 'st':'가상 CPU 도난 시간 비율(st)', 'gu':'게스트 CPU 사용률(gu)',
    'r/s':'초당 읽기 요청 수(r/s)', 'w/s':'초당 쓰기 요청 수(w/s)', 'd/s':'초당 discard 요청 수(d/s)', 'f/s':'초당 flush 요청 수(f/s)',
    'rkB/s':'디스크 읽기 처리량(rkB/s)', 'wkB/s':'디스크 쓰기 처리량(wkB/s)', 'dkB/s':'discard 처리량(dkB/s)',
    'rrqm/s':'초당 병합된 읽기 요청 수(rrqm/s)', 'wrqm/s':'초당 병합된 쓰기 요청 수(wrqm/s)', 'drqm/s':'초당 병합된 discard 요청 수(drqm/s)',
    '%rrqm':'읽기 요청 병합 비율(%rrqm)', '%wrqm':'쓰기 요청 병합 비율(%wrqm)', '%drqm':'discard 요청 병합 비율(%drqm)',
    'r_await':'평균 읽기 요청 처리 시간(r_await)', 'w_await':'평균 쓰기 요청 처리 시간(w_await)',
    'd_await':'평균 discard 요청 처리 시간(d_await)', 'f_await':'평균 flush 요청 처리 시간(f_await)',
    'rareq-sz':'평균 읽기 요청 크기(rareq-sz)', 'wareq-sz':'평균 쓰기 요청 크기(wareq-sz)', 'dareq-sz':'평균 discard 요청 크기(dareq-sz)',
    'aqu-sz':'평균 I/O 큐 길이(aqu-sz)', '%util':'디스크 I/O 활성 시간 비율(%util)',
    'rxkB/s':'네트워크 수신 처리량(rxkB/s)', 'txkB/s':'네트워크 송신 처리량(txkB/s)',
    'rxpck/s':'초당 수신 패킷 수(rxpck/s)', 'txpck/s':'초당 송신 패킷 수(txpck/s)',
    'rxcmp/s':'초당 수신 압축 패킷 수(rxcmp/s)', 'txcmp/s':'초당 송신 압축 패킷 수(txcmp/s)', 'rxmcst/s':'초당 수신 멀티캐스트 패킷 수(rxmcst/s)', '%ifutil':'네트워크 인터페이스 사용률(%ifutil)',
    'RSS':'상주 메모리 사용량(RSS)', 'VSZ':'가상 메모리 크기(VSZ)', 'minflt/s':'초당 마이너 페이지 폴트 횟수(minflt/s)', 'majflt/s':'초당 메이저 페이지 폴트 횟수(majflt/s)',
    'kB_rd/s':'프로세스 디스크 읽기 처리량(kB_rd/s)', 'kB_wr/s':'프로세스 디스크 쓰기 처리량(kB_wr/s)', 'kB_ccwr/s':'취소된 디스크 쓰기 처리량(kB_ccwr/s)', 'iodelay':'블록 I/O 지연 시간(iodelay)',
    'cswch/s':'초당 자발적 컨텍스트 스위칭 횟수(cswch/s)', 'nvcswch/s':'초당 비자발적 컨텍스트 스위칭 횟수(nvcswch/s)', 'Threads':'스레드 수(Threads)',
    'Timestamp':'JVM 기동 후 경과 시간(Timestamp)', 'S0C':'Survivor 0 영역 용량(S0C)', 'S1C':'Survivor 1 영역 용량(S1C)', 'S0U':'Survivor 0 영역 사용량(S0U)', 'S1U':'Survivor 1 영역 사용량(S1U)', 'EC':'Eden 영역 용량(EC)', 'EU':'Eden 영역 사용량(EU)', 'OC':'Old 영역 용량(OC)', 'OU':'Old 영역 사용량(OU)', 'MC':'메타스페이스 용량(MC)', 'MU':'메타스페이스 사용량(MU)', 'CCSC':'Compressed Class Space 용량(CCSC)', 'CCSU':'Compressed Class Space 사용량(CCSU)',
    'YGC':'누적 Young GC 횟수(YGC)', 'YGCT':'누적 Young GC 수행 시간(YGCT)', 'FGC':'누적 Full GC 횟수(FGC)', 'FGCT':'누적 Full GC 수행 시간(FGCT)', 'CGC':'누적 Concurrent GC 집계 횟수(CGC)', 'CGCT':'누적 Concurrent GC 집계 시간(CGCT)', 'GCT':'누적 GC 수행 시간(GCT)',
    'CPU %':'컨테이너 CPU 사용률(CPU %)', 'MEM USAGE':'컨테이너 메모리 사용량(MEM USAGE)', 'MEM LIMIT':'컨테이너 메모리 한도(MEM LIMIT)', 'MEM %':'컨테이너 메모리 사용률(MEM %)', 'PIDS':'프로세스 및 스레드 수(PIDS)',
    'ACTIVE':'활성 세션 수(ACTIVE)', 'INACTIVE':'비활성 세션 수(INACTIVE)',
    'user commits':'사용자 커밋 횟수(user commits)', 'user rollbacks':'사용자 롤백 횟수(user rollbacks)', 'session logical reads':'논리적 블록 읽기 횟수(session logical reads)', 'physical reads':'물리적 블록 읽기 횟수(physical reads)', 'physical writes':'물리적 블록 쓰기 횟수(physical writes)', 'redo size':'Redo 생성량(redo size)', 'execute count':'SQL 실행 횟수(execute count)',
    'Device':'장치명(Device)', 'IFACE':'인터페이스명(IFACE)', 'SID':'세션 ID(SID)', 'SERIAL#':'세션 일련번호(SERIAL#)', 'STATUS':'세션 상태(STATUS)', 'EVENT':'대기 이벤트(EVENT)', 'WAIT_CLASS':'대기 클래스(WAIT_CLASS)', 'STATE':'대기 상태(STATE)', 'SQL_ID':'SQL 식별자(SQL_ID)', 'BLOCKING_SESSION':'블로킹 세션 ID(BLOCKING_SESSION)', 'VALUE':'누적 측정값(VALUE)',
    'TOTAL_WAITS':'누적 대기 횟수(TOTAL_WAITS)', 'TIME_WAITED_MICRO':'누적 대기 시간(TIME_WAITED_MICRO)',
}
DISPLAY_EXACT = {
    '원본':'데이터 출처', '통계':'통계 항목', '지표':'측정 지표', '최초':'최초 측정값', '최종':'최종 측정값',
    '1개 이상인 표본 수':'세션이 1개 이상 관측된 횟수', '표본 없음':'유효 측정값 없음',
    '최초 누적값':'집계 시작 누적값', '최종 누적값':'집계 종료 누적값', '길이(초)':'구간 지속 시간(초)',
    '값 유형':'측정값 유형', '출력 여부':'원본 로그 기록 여부', '출력됨':'원본 기록 존재',
    '생략(-z, 활동 없음)':'I/O 미발생으로 출력 생략(-z)', '비정상적인 측정 간격':'측정 간격 이상',
    '숫자 변환 실패':'수치 데이터 변환 실패', '누적값 해상도 부족':'누적 측정값의 정밀도 제한', '측정 범위 제한':'계측 범위 제한',
    '위치':'발생 위치', '내용':'상세 내용', '처리':'처리 방법', '비교 분류':'주요 대기 이벤트 분류',
    '원본 파일':'원본 로그 파일', '첫 표본 시각':'최초 표본 시각', '마지막 표본 시각':'최종 표본 시각',
    '논리(device mapper)':'논리 블록 장치(Device Mapper)', '논리(소프트웨어 RAID)':'논리 블록 장치(소프트웨어 RAID)', '논리(loop)':'논리 블록 장치(loop)', '물리':'물리 블록 장치',
    '유선 물리':'유선 네트워크 인터페이스', '무선 물리':'무선 네트워크 인터페이스', '컨테이너 가상':'컨테이너 가상 네트워크 인터페이스',
    '최초 TOTAL_WAITS':'집계 시작 누적 대기 횟수(TOTAL_WAITS)', '최종 TOTAL_WAITS':'집계 종료 누적 대기 횟수(TOTAL_WAITS)',
    '최초 TIME_WAITED_MICRO (µs)':'집계 시작 누적 대기 시간(TIME_WAITED_MICRO) (µs)', '최종 TIME_WAITED_MICRO (µs)':'집계 종료 누적 대기 시간(TIME_WAITED_MICRO) (µs)',
    '대기 횟수 증가량':'집계 구간 내 대기 횟수', '대기 시간 증가량 (ms)':'집계 구간 내 총 대기 시간(ms)',
    '대기 횟수 구간 증가량':'측정 간격 내 대기 횟수', '대기 시간 구간 증가량 (µs)':'측정 간격 내 총 대기 시간(µs)',
    'rkB/s × 측정 간격':'디스크 읽기 데이터량', 'wkB/s × 측정 간격':'디스크 쓰기 데이터량', 'rxkB/s × 측정 간격':'네트워크 수신 데이터량', 'txkB/s × 측정 간격':'네트워크 송신 데이터량',
}
DISPLAY_PHRASES = {
    '서버 자원 사용량 및 시스템 상태 측정 결과 종합 요약':'서버 자원 사용량 및 시스템 상태 측정 결과 요약',
    '1초 평균값은 측정 종료 시각, 순간값은 조회 시각으로 테스트 구간을 정했다. 누적값은 테스트 구간을 바깥에서 감싸는 두 스냅샷의 차이이며, 두 스냅샷의 시각과 증가량 계산 기간을 「표본 범위」에 기록했다.': '1초 평균값은 측정 종료 시각, 순간값은 조회 시각을 기준으로 테스트 구간을 분류한다. 누적 지표의 증가량은 구간 시작 시각 이하의 마지막 스냅샷과 구간 종료 시각 이상의 최초 스냅샷 간 차분으로 산정한다. 해당 스냅샷이 없으면 수집된 최초 또는 최종 스냅샷을 적용한다. 실제 산정에 사용된 시각과 기간을 집계 대상 측정 범위에 기록한다.',
    '백분위수는 엑셀 PERCENTILE.INC 와 같은 선형 보간으로 계산했다. 서버 CPU(mpstat all)는 코어 전체의 평균이고, 프로세스·컨테이너 CPU 는 100% 가 코어 1개다.':'백분위수는 Excel PERCENTILE.INC와 동일한 선형 보간법으로 산정한다. 서버 CPU 사용률은 전체 논리 CPU를 기준으로 산정하며, 프로세스 및 컨테이너 CPU 사용률은 논리 CPU 1개의 처리 용량을 100%로 정의한다.',
    '애플리케이션 프로세스의 cswch/s, nvcswch/s 는 주 스레드만 측정한 값이라 제외했다(데이터 검증 시트 참조).':'컨텍스트 스위칭 지표(cswch/s, nvcswch/s)는 메인 스레드에 한정하여 수집되었으므로 프로세스 전체 요약 통계에서 제외한다. 세부 측정값은 보존한다(측정 데이터 검증 시트 참조).',
    '부하 시작 전 구간':'부하 발생 전 구간', '종료·회복 구간':'부하 종료 후 구간', '표본 범위':'집계 대상 측정 범위',
    '증가량 계산 기간':'누적값 차분 산정 기간', '증가량 계산 시작 스냅샷 시각':'차분 산정 시작 스냅샷 시각', '증가량 계산 종료 스냅샷 시각':'차분 산정 종료 스냅샷 시각',
    '원본별로 실제 사용한 측정 범위':'데이터 출처별 실제 집계 범위', '원본별 설정 간격과 실제 측정 간격':'데이터 출처별 설정 수집 간격 및 실제 측정 간격', '설정 간격(초)':'설정 수집 간격(초)',
    '스크립트 입력:':'실행 매개변수:', '안정화 구간 길이':'안정화 구간 지속 시간', '안정화 길이':'안정화 구간 지속 시간', '노트북과 서버의 시계 차이':'부하 발생기와 서버 간 시각 오차', '측정 전에 확인한 시계 차이':'측정 전 확인한 시각 오차',
    '수집 명령의 오류 출력':'수집 명령의 표준 오류 출력(stderr)', '조회문:':'SQL 스크립트:', '서버 시계의 NTP 동기화 여부':'서버 NTP 동기화 상태', '서비스 프로세스 번호':'서비스 프로세스 ID(PID)',
    'CPU 사용률(100 − %idle − %iowait)':'CPU 사용률(I/O 대기 제외; 100 − %idle − %iowait)', '모든 코어의 측정값':'전체 논리 CPU 개별 측정값 통합',
    '%CPU ÷ 논리 CPU 수':'서버 전체 CPU 용량 대비 사용률(%CPU ÷ 논리 CPU 수)', 'CPU % ÷ 논리 CPU 수':'서버 전체 CPU 용량 대비 사용률(CPU % ÷ 논리 CPU 수)',
    'CPU 사용 시간(%CPU ÷ 100 × 측정 간격)':'CPU 사용 시간(%CPU ÷ 100 × 측정 간격)',
    '힙 사용량(S0U+S1U+EU+OU)':'힙 메모리 사용량(S0U+S1U+EU+OU)', '힙 용량(S0C+S1C+EC+OC)':'현재 힙 메모리 용량(S0C+S1C+EC+OC)',
    '평균 Young GC 정지 시간(YGCT 구간 증가량 ÷ YGC 구간 증가량)':'Young GC 1회당 평균 수행 시간(YGCT 차분 ÷ YGC 차분)', '평균 Young GC 정지 시간(YGCT 증가량 ÷ YGC 증가량)':'Young GC 1회당 평균 수행 시간(YGCT 차분 ÷ YGC 차분)',
    'NET I/O 수신':'누적 네트워크 수신량(NET I/O)', 'NET I/O 송신':'누적 네트워크 송신량(NET I/O)', 'BLOCK I/O 읽기':'누적 블록 I/O 읽기 데이터량', 'BLOCK I/O 쓰기':'누적 블록 I/O 쓰기 데이터량',
    'ACTIVE이면서 비유휴 대기(STATE=WAITING, WAIT_CLASS≠Idle)':'비유휴 대기 중인 활성 세션 수(STATE=WAITING, WAIT_CLASS≠Idle)', 'ACTIVE이면서 STATE≠WAITING':'대기 상태가 아닌 활성 세션 수(STATE≠WAITING)', '블로킹된 세션 수(BLOCKING_SESSION 있음)':'블로킹 세션 ID가 존재하는 세션 수(BLOCKING_SESSION)',
    '주 스레드만':'메인 스레드만', '주 스레드':'메인 스레드', '유효 숫자':'유효숫자', '「출력 여부」':'「원본 로그 기록 여부」',
    '데이터 검증 시트':'측정 데이터 검증 시트', '종합 요약 시트':'측정 결과 요약 시트', '수집 환경 시트':'측정 환경 및 설정 시트',
    '빈칸으로 둔다.':'결측값으로 기록한다.', '이 줄을 건너뛴다.':'해당 행을 집계에서 제외한다.', '뒤의 값을 무시한다.':'중복된 후속 값을 제외한다.', '이 파일을 집계하지 않는다.':'해당 파일을 집계에서 제외한다.', '이 측정을 건너뛴다.':'해당 측정값을 집계에서 제외한다.', '형식을 알 수 없는 줄이다.':'지원하지 않는 데이터 형식이다.', '시각을 보정하지 않는다.':'시각 오차를 보정하지 않는다.',
}


def display_text(sheet_no, row, column, value, is_header=False, is_comment=False):
    """최종 출력 문자열만 변환한다. 원본 로그 값 및 입력 키에는 적용하지 않는다."""
    if not isinstance(value, str):
        return value
    if sheet_no == 2 and column != 1 and not is_header and not is_comment:
        return value
    # 상세 데이터의 원본 필드 값(Oracle 상태·이벤트·SQL ID 등)은 보존한다.
    metric = is_header or (sheet_no == 1 and column == 2 and row > 7)
    if sheet_no == 18 and column == 3 and row > 1:
        metric = True
    if sheet_no == 2 and column == 1 and value == '커널':
        return 'Linux 커널 버전'
    if metric and value == 'NAME':
        return '컨테이너명(NAME)' if sheet_no == 14 else '통계명(NAME)'
    if metric and value == 'CPU':
        return '논리 CPU 번호(CPU)'
    if metric:
        for key in sorted(DISPLAY_METRICS, key=len, reverse=True):
            if value == key or value.startswith(key + ' (') or value.startswith(key + ' 구간 증가량'):
                tail = value[len(key):]
                name = DISPLAY_METRICS[key]
                if tail.startswith(' 구간 증가량'):
                    name = name.removeprefix('누적 ')
                    tail = tail.replace(' 구간 증가량', ' 측정 간격 내 증가량', 1)
                return name + tail.replace('주 스레드만', '메인 스레드만')
    # 원본 세션 값·장치명 등의 문자열은 변환하지 않는다.
    if not (is_header or is_comment or sheet_no in (1, 2, 3, 21) or value in ('부하 시작 전 구간', '종료·회복 구간') or (sheet_no == 8 and column in (5, 6)) or (sheet_no == 9 and column == 6)):
        return value
    if value in DISPLAY_EXACT:
        return DISPLAY_EXACT[value]
    for old, new in sorted(DISPLAY_PHRASES.items(), key=lambda item: len(item[0]), reverse=True):
        if old in value:
            value = value.replace(old, new)
    return value.replace('측정 측정 데이터 검증', '측정 데이터 검증')


def apply_display_terms(workbook):
    """저장 직전에 표시 용어만 적용한다. 수치·시각·수식 및 집계 로직은 변경하지 않는다."""
    for sheet in workbook.worksheets:
        no = int(sheet.title[:2])
        for row in sheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.data_type != 'f':
                    cell.value = display_text(no, cell.row, cell.column, cell.value, bool(cell.font.bold and cell.fill.patternType == 'solid'))
                if cell.comment:
                    cell.comment.text = display_text(no, cell.row, cell.column, cell.comment.text, is_comment=True)
        sheet.title = DISPLAY_SHEETS.get(sheet.title, sheet.title)


if __name__ == '__main__':
    main()
