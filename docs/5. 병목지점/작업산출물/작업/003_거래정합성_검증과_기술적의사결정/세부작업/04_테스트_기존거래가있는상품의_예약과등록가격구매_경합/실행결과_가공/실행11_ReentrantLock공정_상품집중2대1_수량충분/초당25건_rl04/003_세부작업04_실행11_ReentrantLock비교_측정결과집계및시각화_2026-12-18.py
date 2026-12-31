# -*- coding: utf-8 -*-
"""
ReentrantLock 공정·비공정 모드 비교 테스트(실행11) 측정 결과 집계 및 시각화 스크립트

실행08의 스크립트(가공 결과 폴더 초당25건_rl01m)를 복사해 파일 이름과 이 설명의 실행 번호만 바꿨다. 집계 동작은 같다.

기준 문서: 실행07_서버기본거래처리성능_측정결과집계및시각화_명세서.md (문서 버전 7.0)
실행07의 003_세부작업04_실행07_서버기본처리성능측정_측정결과집계및시각화_2026-12-17.py를 복사해 아래를 바꿨다.
- 09_접수순번과획득순번 시트를 새로 넣었다. 접수순번로그와 획득순번로그로 같은 상품에 대한 요청의 접수 순서와 락 획득 순서를 비교하고,
  접수 순서대로 처리했을 때의 예상 결과와 실제 결과를 대조해 기회 상실과 기회 획득을 집계한다.
  기존 09_상품별잠금, 10_거래정합성, 11_성능측정그래프 시트는 내용을 바꾸지 않고 번호만 10, 11, 12로 옮겼다.
- 접수순번로그와 획득순번로그의 기록 상태를 확인하는 검사 7개를 02_측정결과요약 시트의 「정합성·데이터 검증」 표에 더했다.
- 실행08의 준비 자료 형식(상품 CSV의 productGroupName 열, 준비결과 CSV의 「{상품 구분} 최초 수량」 항목, 회원 역할 「제안자」)을 읽도록 했다.
- 출력 파일 이름을 {실행 ID}_ReentrantLock비교_측정결과.xlsx로 바꿨다.

[하는 일]
JMeter 요청별 결과(JTL), 실행정보·실행설정·측정설정 CSV, 웹 애플리케이션 로그(정리 Excel 또는 추출 CSV),
p6spy 로그(DB 로그 정리 Excel 또는 추출 CSV), 준비 자료, 측정 전후 DB 상태 조회 CSV를 읽어
01_측정환경및조건부터 12_성능측정그래프까지 12개 시트를 담은 Excel 파일 하나를 만든다(명세서 제6장의 11개 시트와 09_접수순번과획득순번 시트).
명세서의 측정데이터검증, SQL실행분석, DB내부동작 시트(명세서의 시트 번호 12~14)와 그 시트의 표를 원본으로 쓰는 그래프(SQL, DB 내부 동작)는 만들지 않는다.
데이터 검증 결과는 화면과 02_측정결과요약 시트의 「정합성·데이터 검증」 표에 나온다. 요청별 SQL 건수와 수행 시간은 02·03 시트에 남는다.
입력 파일은 읽기만 한다. 출력 파일이 이미 있으면 덮어쓰지 않고 중단한다.

[실행 방법]
이 스크립트를 가공 결과 디렉터리(실행결과_가공\\{실행 폴더}\\{초당N건_구분값})에 두고 인자 없이 실행하면,
같은 구조의 원본 결과 디렉터리(실행결과_원본\\...)와 테스트데이터 디렉터리(테스트데이터\\{실행 폴더})를 찾아 입력 파일을 고른다.

    py -V:3.13 .\\003_세부작업04_실행11_ReentrantLock비교_측정결과집계및시각화_2026-12-18.py

디렉터리 구조가 다르면 세 디렉터리를 직접 지정한다.

    py -V:3.13 .\\(이 파일).py --raw-dir "원본 결과 디렉터리" --processed-dir "가공 결과 디렉터리" --test-dir "테스트데이터 디렉터리"

[주요 인자]
--raw-dir            원본 결과 디렉터리. 실행정보 CSV, JTL, {조회 시점}_DB_*.csv를 찾는다
--processed-dir      가공 결과 디렉터리. 웹 애플리케이션 로그·DB 로그의 정리 Excel과 추출 CSV를 찾는다(기본: 이 파일이 있는 디렉터리)
--test-dir           테스트데이터 디렉터리. 실행설정·측정설정·준비결과·회원·상품·수락요청데이터·결제요청데이터 CSV를 찾는다
--clock-offset-ms    서버 시계 − 부하 발생기 시계(ms). 지정하지 않으면 시계 오차를 미확인으로 두고 서버 시각을 보정하지 않는다
--output             만들 Excel 파일. 지정하지 않으면 가공 결과 디렉터리의 {실행 ID}_ReentrantLock비교_측정결과.xlsx
개별 입력 파일은 --run-info, --jtl, --web-xlsx, --web-csv, --db-xlsx, --p6spy-csv 등으로 따로 지정할 수 있다(-h 참고).

[입력 우선순위]
웹 애플리케이션 로그  정리 Excel(1_요청별로그, 2_단계별기댓값과실제값)을 쓴다. 정리 Excel이 없으면 추출 CSV를 쓴다.
                      3_구간별다른요청로그는 다른 요청의 기록을 반복 표시한 시트이므로 집계에 쓰지 않는다.
p6spy 로그            DB 로그 정리 Excel(1_요청별SQL, 2_요청별시간)을 쓴다. 정리 Excel이 없으면 추출 CSV를 쓰고,
                      이때 p6spy 기록은 같은 서버 스레드에서 요청수신 로그와 요청응답 로그 사이의 줄에 남은 기록을 그 요청의 것으로 본다.
                      3_구간별다른요청SQL은 집계에 쓰지 않는다.

[필요한 패키지] openpyxl(Excel 읽기), xlsxwriter(Excel과 그래프 쓰기)
"""
import argparse
import bisect
import csv
import glob
import hashlib
import math
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone, time as dtime

try:
    import openpyxl
except ImportError:
    openpyxl = None
try:
    import xlsxwriter
    from xlsxwriter.utility import xl_rowcol_to_cell
except ImportError:
    xlsxwriter = None

SPEC_VERSION = '7.0'

# ----------------------------------------------------------------------------------------------------------------------
# 이름(명세서의 용어 그대로)
# ----------------------------------------------------------------------------------------------------------------------
# 요청 유형 「수락+결제 합계」는 가격 제안 수락 요청과 등록 가격 결제 요청을 구분하지 않고 한데 모아 계산한 행이다.
TYPE_ALL, TYPE_ACCEPT, TYPE_PAY, TYPE_UNKNOWN = '수락+결제 합계', '가격 제안 수락', '등록 가격 결제', '미확인'
TYPE_COMMON = '수락·결제 공통'   # 준비 데이터 가운데 두 요청 유형이 함께 쓰는 항목(판매자 등)
TYPES = [TYPE_ALL, TYPE_ACCEPT, TYPE_PAY]
EXPECTED_HTTP = {TYPE_ACCEPT: '200', TYPE_PAY: '201'}

# 측정 구간 「요청 발생 구간」은 부하 발생 시작부터 부하 발생 종료까지, 곧 JMeter가 요청을 발생시킨 시간 전체다.
# 「요청 발생 종료 후 대기 구간」은 부하 발생 종료부터 관측 종료까지, 곧 JMeter가 진행 중인 요청의 완료를 기다린 시간이다.
SEG_LOAD, SEG_WAIT = '요청 발생 구간', '요청 발생 종료 후 대기 구간'
SEG_BEFORE, SEG_AFTER = '부하 발생 전', '관측 종료 후'
SEGS_LOAD = [SEG_LOAD]
SEGS_LOAD_WAIT = [SEG_LOAD, SEG_WAIT]

PT_C, PT_S = '클라이언트', '서버'
R_OK, R_FAIL, R_UNK = '정상', '실패', '결과 확인 불가'
B_OK, B_FAIL, B_UNK = '성공', '실패', '미확인'
V_OK, V_BAD, V_UNK = '일치', '불일치', '미확인'
# 요청 결과 분류. RES_ALL은 응답 결과로 나누지 않고 정상, 실패, 결과 확인 불가 요청을 모두 집계 대상으로 한 값이다.
RES_ALL, RES_OK, RES_FAIL = '전체', '정상', '실패'

# 내부 처리 구간 네 개와 그 합계의 이름. 잠금 획득 시도 전 처리: 요청수신→잠금요구, 잠금 대기: 잠금요구→잠금획득, 잠금 보유: 잠금획득→잠금해제,
# 잠금 해제 후 처리: 잠금해제→요청응답, 서버 처리 시간: 요청수신→요청응답. 명세서에서는 차례로 「잠금 획득 시도 전 처리 시간」, 「잠금 획득 소요 시간」,
# 「잠금 유지 시간」, 「잠금 해제 로그 이후 처리 시간」, 「전체 서버 처리 시간」이라고 부른다.
PROC = ['잠금 획득 시도 전 처리 시간', '잠금 대기 시간', '잠금 보유 시간', '잠금 해제 후 처리 시간']
PROC_TOTAL = '서버 처리 시간'
ERR_TYPES = ['HTTP 4xx', 'HTTP 5xx', '업무 오류', '연결 실패', '응답 시간 초과', '응답 검증 실패', '응답 결과와 서버 내부 처리 결과 불일치', '기타 실패', '결과 확인 불가']
# 07_지연및미완료요청의 지연·미완료 요청 분류. 오류로 종료되지는 않았지만 처리가 지연되었거나 끝까지 완료되지 않은 요청을 요청 단위로 분류한다.
NEAR_RCV_NS = 1_000_000   # 09의 「추월 유형별 요청 집계」 표에서 거의 동시에 접수된 두 요청으로 보는 접수순번로그 시각 차이의 상한(ns). 1 ms다
RESP_LONG_MS = 10_000     # 05의 「응답 시간 구간별 요청 수」 표에서 10초 이상 지연된 요청을 구분하는 기준 시간(ms). 목표 응답 시간 1초는 DELAY_LIMIT_MS를 함께 쓴다
DELAY_LIMIT_MS = 1000    # DL_SLOW의 기준 시간(ms): 정상 응답의 클라이언트 응답 시간이 이 값을 초과하면 DL_SLOW다
DL_SLOW, DL_NO_JTL = f'{DELAY_LIMIT_MS / 1000:g}초 초과 정상 응답', 'JMeter 기록 누락'
DL_NO_RECV, DL_NO_RESP, DL_NO_TX = '서버 수신 로그 누락', '서버 응답 로그 누락', '커밋·롤백 로그 누락'
DELAY_TYPES = [DL_SLOW, DL_NO_JTL, DL_NO_RECV, DL_NO_RESP, DL_NO_TX]
DELAY_NEED_WEB = {DL_NO_JTL, DL_NO_RECV, DL_NO_RESP, DL_NO_TX}    # 웹 애플리케이션 로그가 있어야 판정할 수 있는 분류
SQL_CATS = ['statement', 'commit', 'rollback']
REQUIRED_STEPS = ['요청수신', '잠금요구', '잠금획득', '잠금해제', '요청응답']
TX_END_STEPS = ['커밋완료', '롤백완료', '확정여부미확인']
INFO_H = ['구간 시작 시각', '구간 종료 시각', '구간 길이(초)', '시작 후 경과 시간(초)']
# 05의 「응답 시간 시계열」 표: 요청 결과마다 두는 열 묶음의 순서와, 한 묶음의 열 이름
RT_SERIES_RES = (RES_ALL, RES_OK, RES_FAIL)
RT_SERIES_STATS = ['표본 수', 'Mean(ms)', 'P95(ms)', 'Max(ms)']
TRACE_H = ['입력 파일명', '시트명 또는 원본 행·로그 줄 번호', '대응 상태']

# 시트 이름(명세서 제6.1절)과 시트별 표 이름. 시계열 표는 모두 1초 간격으로 집계한다.
SHEETS = {n[:2]: n for n in ('01_측정환경및조건', '02_측정결과요약', '03_요청별측정결과', '04_요청및처리량', '05_응답시간', '06_응답결과및오류',
                             '07_지연및미완료요청', '08_애플리케이션처리시간', '09_접수순번과획득순번', '10_상품별잠금', '11_거래정합성', '12_성능측정그래프')}
TABLES = {
    '01': ['실행 정보', '측정 구간', '준비 데이터', '입력 자료'],
    '02': ['요청 및 처리량', '응답 시간', '응답 및 거래 결과', '미완료 요청 및 해소', '내부 처리 및 SQL', '정합성·데이터 검증'],
    '03': ['요청별 측정결과'],
    '04': ['요청 및 처리량 시계열(1초 집계)', '서버 수신 확인'],
    '05': ['응답 시간 통계', '응답 시간 구간별 요청 수', '응답 시간 시계열'],
    '06': ['응답 결과 요약', '응답률·오류율 시계열', '오류 유형·코드별 집계', '오류 상세'],
    '07': ['지연·미완료 요청 요약', '지연·미완료 요청 시계열(1초 집계)', '지연·미완료 요청 상세'],
    '08': ['처리 구간별 시간 통계', '평균 처리 시간 구성'],
    '09': ['10초 단위 접수순번과 획득순번이 다른 요청 집계', '추월 유형별 요청 집계', '요청별 접수 순서와 거래 결과', '요청 유형별 추월과 거래 기회 집계', '시간대별 추월과 거래 기회 집계(1초 집계)'],
    '10': ['상품별 잠금 통계'],
    '11': ['검증 요약', '상품·회원 단위 검증 상세', '요청 단위 불일치·미확인 상세'],
}
TABLE_SHEET = {name: no for no, names in TABLES.items() for name in names}
# 12_성능측정그래프의 그래프 이름
GN = {'c_rate': '클라이언트 요청 발생률 및 완료 처리량', 's_rate': '서버 요청 수신율 및 완료 처리량', 'tx': '거래 커밋 확인 및 성공 처리량',
      't_done': '요청 유형별 서버 완료 처리량', 't_ok': '요청 유형별 거래 성공 처리량',
      'c_rt': '시간에 따른 클라이언트 응답 시간', 's_rt': '시간에 따른 서버 처리 시간',
      'c_dot': '개별 요청의 클라이언트 응답 시간', 's_dot': '개별 요청의 서버 처리 시간',
      'c_cmp': '요청 유형별 클라이언트 응답 시간 비교', 's_cmp': '요청 유형별 서버 처리 시간 비교',
      'c_inf': '시간에 따른 클라이언트 미완료 요청 수', 's_inf': '시간에 따른 서버 미완료 요청 수',
      'proc': '요청 유형별 평균 서버 처리 시간 구성',
      'w_cmp': '요청 유형별 잠금 대기 시간 비교', 'h_cmp': '요청 유형별 잠금 보유 시간 비교',
      'w_dot': '시간에 따른 개별 요청 잠금 대기 시간', 'h_dot': '시간에 따른 개별 요청 잠금 보유 시간',
      'top': '상품별 잠금 대기 시간 상위 상품',
      'e_rate': '시간에 따른 오류율', 'e_cnt': '시간에 따른 실패 요청 수', 'e_type': '오류 유형별 발생 건수',
      'd_slow': '처리 지연 요청 수', 'd_srv': '서버 로그 누락 요청 수', 'd_cli': 'JMeter 기록 누락 요청 수'}
# 표마다, 그 표의 설명 줄에 적는 「이 표를 원본으로 쓰는 그래프」
GRAPH_USE = {'요청별 측정결과': [GN['c_dot'], GN['s_dot'], GN['w_dot'], GN['h_dot']],
             '요청 및 처리량 시계열(1초 집계)': [GN['c_rate'], GN['s_rate'], GN['tx'], GN['t_done'], GN['t_ok']],
             '응답 시간 통계': [GN['c_cmp'], GN['s_cmp']],
             '응답 시간 시계열': [GN['c_rt'], GN['s_rt']],
             '오류 유형·코드별 집계': [GN['e_type']],
             '응답률·오류율 시계열': [GN['e_rate'], GN['e_cnt']],
             '지연·미완료 요청 시계열(1초 집계)': [GN['d_slow'], GN['d_srv'], GN['d_cli']],
             '평균 처리 시간 구성': [GN['proc']]}
SHEET_NO_RE = re.compile(r'(?<![\d_])(0[1-9]|1[0-2])(?![\d_초])')


def tname(name):
    """표 이름을 화면에 쓸 모양으로 돌려준다."""
    return name


def tref(name):
    """다른 곳에서 표를 가리킬 때 쓰는 말: 「시트 이름 시트의 「표 이름」 표」."""
    return f'{SHEETS[TABLE_SHEET[name]]} 시트의 「{tname(name)}」 표'


def sheet_full(text):
    """영향받는 시트를 적은 글에서 시트 번호만 쓴 곳을 시트 이름으로 바꾼다(예: 03 → 03_요청별측정결과)."""
    return None if text is None else SHEET_NO_RE.sub(lambda m: SHEETS[m.group(1)], text)

# 그래프 색: 범주형 팔레트를 정해진 순서대로 쓴다(가격 제안 수락=파랑, 등록 가격 결제=주황).
PALETTE = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
TYPE_COLOR = {TYPE_ACCEPT: PALETTE[0], TYPE_PAY: PALETTE[1]}
# 12_성능측정그래프의 색. 같은 분류와 지표에는 모든 그래프에서 같은 색을 쓴다.
C_ALL, C_ALL_SUB = '#1f3864', '#5b7db1'      # 수락+결제 합계(남색)와, 같은 대상의 두 번째 통계 계열
C_DONE, C_OK = '#f2a600', '#008a17'          # 완료 처리량(황색), 정상·성공(녹색)
C_ERR, C_ERR_SUB = '#ec4647', '#8e1b1b'      # 실패·오류(붉은색): 클라이언트, 서버
C_WAIT, C_WAIT_SUB, C_HOLD = '#ec4647', '#f4a3a4', '#6a4ce2'    # 잠금 대기 시간(붉은색: 최대, 평균), 잠금 보유 시간(보라색)
C_BOUND = '#7f7f7f'                          # 측정 구간 경계(회색)
PROC_COLOR = ['#00a3a3', C_WAIT, C_HOLD, '#f2a600']    # 내부 처리 구간 네 개: 잠금 획득 시도 전 처리, 잠금 대기, 잠금 보유, 잠금 해제 후 처리
# 지연·미완료 분류의 색. 요청 유형, 합계, 잠금, 성공·오류에 쓰는 색과 겹치지 않게 한다.
DELAY_COLOR = {DL_SLOW: '#f2a600', DL_NO_JTL: '#26c6da',
               DL_NO_RECV: '#8d6e63', DL_NO_RESP: '#ee7fac', DL_NO_TX: '#9e9d24'}
GRID = {'visible': True, 'line': {'color': '#e6e6e6', 'width': 0.75}}

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
OUT_TZ = timezone(timedelta(hours=9))


def die(msg):
    sys.exit('중단: ' + msg)


# ----------------------------------------------------------------------------------------------------------------------
# 값·시각·통계 도우미
# ----------------------------------------------------------------------------------------------------------------------
def norm(v):
    """빈값과 「오류 없음」 표시(-, null)를 None으로 맞추고, 나머지는 글자로 돌려준다."""
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return None if s in ('', '-', 'null', 'NULL', 'None') else s


def to_int(v):
    s = norm(v)
    if s is None:
        return None
    try:
        return int(s)
    except ValueError:
        try:
            f = float(s)
            return int(f) if f.is_integer() else None
        except ValueError:
            return None


def to_num(v):
    s = norm(v)
    if s is None:
        return None
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return None


def dt_to_us(d):
    delta = d - EPOCH
    return delta.days * 86400_000_000 + delta.seconds * 1_000_000 + delta.microseconds


def parse_iso_us(s, default_tz=None):
    """ISO 8601 시각을 epoch 마이크로초(정수)로 바꾼다. 시간대가 없으면 default_tz(없으면 출력 시간대)로 본다."""
    if s is None:
        return None
    if isinstance(s, datetime):
        d = s
    else:
        t = str(s).strip().strip('"')
        if not t:
            return None
        if t.endswith('Z'):
            t = t[:-1] + '+00:00'
        t = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', t)
        if ' ' in t and 'T' not in t:
            t = t.replace(' ', 'T', 1)
        try:
            d = datetime.fromisoformat(t)
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=default_tz or OUT_TZ)
    return dt_to_us(d)


def us_to_dt(us):
    """epoch 마이크로초를 출력 시간대의 시각(시간대 표시 없는 datetime)으로 바꾼다. Excel 날짜·시각 셀에 쓴다."""
    if us is None:
        return None
    return (EPOCH + timedelta(microseconds=us)).astimezone(OUT_TZ).replace(tzinfo=None)


def sec(us):
    return None if us is None else us / 1_000_000


def pctl(v, p):
    """정렬된 값에서 백분위수를 선형 보간으로 구한다(Excel PERCENTILE.INC와 같다)."""
    n = len(v)
    if n == 1:
        return v[0]
    pos = (n - 1) * p
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return v[lo] + (pos - lo) * (v[hi] - v[lo])


def stat9(vals):
    """표본 수, Min, Mean, P50, P90, P95, P99, Max, 표준편차(표본 표준편차, N>=2). 표본이 없으면 표본 수 0과 빈값."""
    v = sorted(x for x in vals if x is not None)
    n = len(v)
    if n == 0:
        return [0] + [None] * 8
    mean = sum(v) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in v) / (n - 1)) if n >= 2 else None
    return [n, v[0], mean, pctl(v, 0.5), pctl(v, 0.9), pctl(v, 0.95), pctl(v, 0.99), v[-1], sd]


def stat_h(prefix='', unit='ms'):
    return [f'{prefix}표본 수'] + [f'{prefix}{n}({unit})' for n in ('Min', 'Mean', 'P50', 'P90', 'P95', 'P99', 'Max', '표준편차')]


def ratio(a, b, mul=1.0):
    return None if not b else a / b * mul


def dms(a, b):
    """nanoTime 두 값의 차이를 정수로 구한 뒤 ms로 바꾼다."""
    if a is None or b is None:
        return None
    return (b - a) / 1_000_000


def count_in(sorted_list, a, b):
    return bisect.bisect_left(sorted_list, b) - bisect.bisect_left(sorted_list, a)


# ----------------------------------------------------------------------------------------------------------------------
# 파일 읽기 도우미와 입력 파일 기록
# ----------------------------------------------------------------------------------------------------------------------
class Inputs:
    """읽은 입력 파일의 목록(01_측정환경및조건 시트의 「입력 자료」 표)과, 실행 전후에 파일이 바뀌지 않았는지 확인할 값을 보관한다."""

    def __init__(self):
        self.rows = []      # [자료 유형, 파일명, 실행 ID, 사용 시트 또는 기록 범위, 확인 상태]
        self.sig = {}       # 경로 -> (크기, 수정 시각, SHA-256)
        self.missing = []   # (자료 유형, 영향받는 지표·시트)

    @staticmethod
    def signature(path):
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        st = os.stat(path)
        return (st.st_size, st.st_mtime_ns, h.hexdigest())

    def add(self, kind, path, run_id, used, status):
        if path and path not in self.sig and os.path.isfile(path):
            self.sig[path] = self.signature(path)
        self.rows.append([kind, os.path.basename(path) if path else '(없음)', run_id, used, status])

    def miss(self, kind, affected):
        self.missing.append((kind, sheet_full(affected)))
        self.rows.append([kind, '(없음)', None, None, '입력 자료 없음(미산출)'])

    def changed(self):
        out = []
        for p, s in self.sig.items():
            try:
                now = self.signature(p)
            except OSError:
                now = None
            if now != s:
                out.append(p)
        return out


def read_csv_dicts(path):
    for enc in ('utf-8-sig', 'cp949'):
        try:
            with open(path, newline='', encoding=enc) as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    die(f'CSV 파일의 문자 인코딩을 읽을 수 없다: {path}')


def read_kv_csv(path):
    """「항목,값」 두 열로 된 CSV를 dict로 읽는다."""
    out = {}
    for enc in ('utf-8-sig', 'cp949'):
        try:
            with open(path, newline='', encoding=enc) as f:
                for i, row in enumerate(csv.reader(f)):
                    if i == 0 or len(row) < 2:
                        continue
                    out[row[0].strip()] = row[1].strip()
            return out
        except UnicodeDecodeError:
            out = {}
    die(f'CSV 파일의 문자 인코딩을 읽을 수 없다: {path}')


def find_files(dirpath, pattern):
    if not dirpath or not os.path.isdir(dirpath):
        return []
    hits = glob.glob(os.path.join(glob.escape(dirpath), pattern))
    return sorted(p for p in hits if os.path.isfile(p) and not os.path.basename(p).startswith('~$'))


def find_one(explicit, dirpath, pattern, label):
    if explicit:
        if not os.path.isfile(explicit):
            die(f'{label} 파일이 없다: {explicit}')
        return explicit
    hits = find_files(dirpath, pattern)
    if len(hits) > 1:
        die(f'{label} 후보가 여러 개다. 인자로 하나를 지정한다: ' + ', '.join(os.path.basename(h) for h in hits))
    return hits[0] if hits else None


def pick_sheet(wb, prefix):
    for name in wb.sheetnames:
        if name.startswith(prefix) or prefix in name:
            return wb[name]
    return None


# ----------------------------------------------------------------------------------------------------------------------
# 데이터 검증 결과(화면 출력과 02_측정결과요약 시트의 「정합성·데이터 검증」 표에 쓴다)
# ----------------------------------------------------------------------------------------------------------------------
class Val:
    def __init__(self, run_id):
        self.run_id = run_id
        self.sum = []
        self.det = []

    def summary(self, item, total, ok, bad, unk=0):
        res = '불일치' if bad else ('미확인' if unk else '정상')
        self.sum.append([item, total, ok, bad, unk, res])

    def detail(self, item, problem, expect, actual, kind, affected, result, req_id=None, product_id=None,
               fname=None, loc=None, status=None):
        self.det.append([self.run_id, req_id, product_id, kind, item, problem,
                         None if expect is None else str(expect), None if actual is None else str(actual),
                         fname, None if loc is None else str(loc), status, sheet_full(affected), result])


# ----------------------------------------------------------------------------------------------------------------------
# 측정 구간과 시간축
# ----------------------------------------------------------------------------------------------------------------------
class Timeline:
    """부하 발생 시작 시각을 0으로 한 경과 시간(마이크로초 정수)으로 측정 구간을 나눈다.
    클라이언트는 부하 발생기 시계, 서버는 서버 시계를 쓰고, 서버의 부하 발생 시작 시각은
    부하 발생기 시계의 시작 시각에 시계 오차(서버 − 부하 발생기)를 더한 값이다."""

    def __init__(self, load_start_us, load_end_us, offset_us, offset_known):
        self.c0 = load_start_us
        self.s0 = load_start_us + offset_us
        self.dur = load_end_us - load_start_us
        self.offset_us = offset_us
        self.offset_known = offset_known
        self.obs = self.dur
        self.min_el = 0

    def base(self, pt):
        return self.c0 if pt == PT_C else self.s0

    def el(self, t_us, pt):
        return None if t_us is None else t_us - self.base(pt)

    def dt(self, el_us, pt):
        return None if el_us is None else us_to_dt(self.base(pt) + el_us)

    def clock(self, pt):
        if pt == PT_C:
            return '부하 발생기 시계'
        if self.offset_known:
            return f'서버 시계(부하 발생기 시계와의 차이 {self.offset_us / 1000:+g}ms 반영)'
        return '서버 시계(부하 발생기 시계와의 오차 미확인, 미보정)'

    def finish(self, min_el, max_el, end_pause_us):
        self.obs = self.dur + max(end_pause_us, 0)
        if max_el is not None:
            self.obs = max(self.obs, (max_el // 1_000_000 + 1) * 1_000_000)
        self.min_el = min(min_el, 0) if min_el is not None else 0

    def bounds(self, seg):
        return {SEG_LOAD: (0, self.dur), SEG_WAIT: (self.dur, self.obs)}[seg]

    def segment(self, el):
        if el is None:
            return None
        if el < 0:
            return SEG_BEFORE
        if el < self.dur:
            return SEG_LOAD
        if el < self.obs:
            return SEG_WAIT
        return SEG_AFTER

    def in_seg(self, el, seg):
        if el is None:
            return False
        a, b = self.bounds(seg)
        return a <= el < b

    def bins(self, step_us):
        a = (self.min_el // step_us) * step_us if self.min_el < 0 else 0
        out = []
        while a < self.obs:
            b = min(a + step_us, self.obs)
            out.append((a, b))
            a = b
        return out

    def info(self, a, b, pt, at_end=False):
        return [self.dt(a, pt), self.dt(b, pt), (b - a) / 1_000_000, (b if at_end else a) / 1_000_000]


# ----------------------------------------------------------------------------------------------------------------------
# 거래 요청 1건
# ----------------------------------------------------------------------------------------------------------------------
REQ_FIELDS = '''key run_id req_id rtype
jtl_file jtl_line label url thread c_start_us c_end_us elapsed_ms idle_ms latency_ms connect_ms c_code c_msg c_success
c_fail_msg c_err j_product biz_id j_offer alloc_no j_order j_rsv
s_file s_loc s_thread s_code s_err s_product s_offer s_order s_rsv s_buyer
recv_us lockreq_us lockacq_us lockrel_us resp_us tx_us commit_us rollback_us
d_pre d_acq d_hold d_post d_total
c_s c_e s_r s_p cm trade_el
sql_n sql_ms sql_cn sql_cms sql_rn sql_rms sql_status
c_result s_result biz log_check db_check match missing dup id_mismatch
product_id offer_id order_id rsv_id'''.split()


class Req:
    def __init__(self):
        for f in REQ_FIELDS:
            setattr(self, f, None)
        self.steps = {}           # 단계 이름 -> 첫 기록 {'f': 항목 dict, 't': 시각(us), 'n': nanoTime, 'line': 로그 줄 번호, 'loc': 원본 위치}
        self.step_dup = Counter()
        self.err_c = []
        self.err_s = []
        self.sqls = []
        self.has_jtl = False
        self.has_srv = False
        self.commit = False
        self.rollback = False
        self.tx_unknown = False

    def sf(self, step, field):
        st = self.steps.get(step)
        return norm(st['f'].get(field)) if st else None

    def nano(self, step):
        st = self.steps.get(step)
        return st['n'] if st else None

    def t(self, step):
        st = self.steps.get(step)
        return st['t'] if st else None


# ----------------------------------------------------------------------------------------------------------------------
# 입력 1: 실행정보와 설정
# ----------------------------------------------------------------------------------------------------------------------
def kv_get(d, *prefixes):
    for p in prefixes:
        if p in d:
            return d[p]
    for p in prefixes:
        for k, v in d.items():
            if k.startswith(p):
                return v
    return None


def read_single_row_csv(path):
    rows = read_csv_dicts(path) if path else []
    return rows[0] if rows else {}


# ----------------------------------------------------------------------------------------------------------------------
# 입력 2: JMeter 요청별 결과(JTL)
# ----------------------------------------------------------------------------------------------------------------------
def read_jtl(paths, run_id, labels, ts_start, inputs, val):
    """JTL에서 거래 샘플(가격 제안 수락, 등록 가격 결제)만 고른다. 준비 작업과 실행 관리 기록, 다른 실행의 샘플은 빼고 그 건수를 검증 표에 남긴다."""
    samples = []
    n_trade_all = n_other_run = n_run_rows = n_non_trade = 0
    bad_num = 0
    idle_missing = False
    for p in paths:
        base = os.path.basename(p)
        excluded = Counter()
        n_file_trade = n_file_other = 0
        runs_in_file = Counter()
        with open(p, newline='', encoding='utf-8-sig') as f:
            idx = None
            for ln, row in enumerate(csv.reader(f), 1):
                if not row:
                    continue
                if row[0] == 'timeStamp':
                    idx = {h.strip().strip('"'): i for i, h in enumerate(row)}
                    if 'IdleTime' not in idx:
                        idle_missing = True
                    continue
                if idx is None:
                    die(f'JTL 첫 줄에 열 이름이 없다: {p}')
                d = {h: (row[i] if i < len(row) else '') for h, i in idx.items()}
                label = d.get('label', '')
                rid_run = norm(d.get('runId'))
                runs_in_file[rid_run] += 1
                if rid_run == run_id:
                    n_run_rows += 1
                if label not in labels:
                    excluded[label] += 1
                    if rid_run == run_id:
                        n_non_trade += 1
                    continue
                n_trade_all += 1
                if rid_run != run_id:
                    n_other_run += 1
                    n_file_other += 1
                    val.detail('입력 실행: JTL 거래 샘플의 실행 ID', '다른 실행의 거래 샘플(집계 제외)', run_id, rid_run, 'JTL',
                               '전체 시트(집계에서 제외)', '불일치', req_id=norm(d.get('traceRequestId')), fname=base, loc=f'{ln}행', status='제외')
                    continue
                ts, el, idle = to_int(d.get('timeStamp')), to_int(d.get('elapsed')), to_int(d.get('IdleTime'))
                if ts is None or el is None:
                    bad_num += 1
                    val.detail('시각 및 시간: JTL 시간 필드', 'timeStamp 또는 elapsed를 숫자로 읽을 수 없음(집계 제외)', '정수', f"{d.get('timeStamp')}/{d.get('elapsed')}",
                               'JTL', '전체 시트', '불일치', req_id=norm(d.get('traceRequestId')), fname=base, loc=f'{ln}행', status='제외')
                    continue
                if idle is None:
                    idle = 0
                if ts_start:
                    start_ms, end_ms = ts, ts + el + idle
                else:
                    start_ms, end_ms = ts - el - idle, ts
                d.update(_file=base, _line=ln, _start_us=start_ms * 1000, _end_us=end_ms * 1000, _elapsed=el, _idle=idle,
                         _rtype=labels[label])
                samples.append(d)
                n_file_trade += 1
        status = '집계 대상' if n_file_trade else '거래 요청 없음(성능 집계 제외)'
        runs = ', '.join(str(k) for k in runs_in_file if k) or None
        inputs.add('JMeter JTL(CSV)', p, runs, f'거래 샘플 {n_file_trade}건, 제외 {sum(excluded.values()) + n_file_other}건', status)
        for label, n in sorted(excluded.items()):
            val.detail('거래 요청: 준비·실행 관리 기록 제외', f'거래 요청이 아닌 label {n}건(집계 제외)', '가격 제안 수락, 등록 가격 결제', label, 'JTL',
                       '해당 없음(정상 제외)', '제외', fname=base, status='제외')
        if not n_file_trade:
            val.detail('입력 실행: JTL 파일별 거래 샘플', '이 실행의 거래 샘플이 없는 JTL(성능 집계 제외)', run_id, runs, 'JTL', '해당 없음(정상 제외)', '제외',
                       fname=base, status='제외')
    val.summary('입력 실행: JTL 거래 샘플의 실행 ID', n_trade_all, n_trade_all - n_other_run, n_other_run)
    val.summary('거래 요청: 거래 샘플 식별 및 준비·실행 관리 기록 제외', n_run_rows, n_run_rows, 0)
    val.summary('시각 및 시간: JTL 시간 필드(timeStamp, elapsed, IdleTime) 기록', len(samples) + bad_num, len(samples) if not idle_missing else 0,
                bad_num, len(samples) if idle_missing else 0)
    if idle_missing:
        val.detail('시각 및 시간: JTL 시간 필드', 'IdleTime 열이 없어 0으로 계산', 'IdleTime 기록', '열 없음', 'JTL', '03, 04, 07(요청 종료 시각)', '미확인')
    return samples, n_non_trade


# ----------------------------------------------------------------------------------------------------------------------
# 입력 3: 웹 애플리케이션 로그
# ----------------------------------------------------------------------------------------------------------------------
ISO_RE = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}')
REQID_RE = re.compile(r'JMeter 헤더 로그용 요청 ID\s+(\S+)')


def read_web_xlsx(path, run_id, inputs, val):
    """정리 Excel의 1_요청별로그에서 단계 로그를, 2_단계별기댓값과실제값에서 기존 정합성 비교 결과를 읽는다."""
    base = os.path.basename(path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws1 = pick_sheet(wb, '1_요청별로그')
    if ws1 is None:
        die(f'웹 애플리케이션 로그 정리 Excel에 1_요청별로그 시트가 없다: {path}')
    logs = []
    other_run = 0
    float_nano = 0
    header = None
    for i, row in enumerate(ws1.iter_rows(values_only=True), 1):
        a = row[0] if row else None
        if a is None:
            header = None
            continue
        if a == '열 설명':
            break
        if a == '시각' and '단계' in row and '요청ID' in row:
            header = [None if c is None else str(c) for c in row]
            continue
        if header and isinstance(a, str) and ISO_RE.match(a):
            f = {h: c for h, c in zip(header, row) if h}
            if norm(f.get('요청ID')) is None:
                continue
            if norm(f.get('실행ID')) != run_id:
                other_run += 1
                continue
            raw_n = f.get('nanoTime')
            if isinstance(raw_n, float):
                float_nano += 1
            logs.append({'rid': norm(f.get('요청ID')), 'step': norm(f.get('단계')), 't': parse_iso_us(a), 'n': to_int(raw_n),
                         'feature': norm(f.get('기능명')), 'f': f, 'line': None, 'file': base, 'loc': f'1_요청별로그 {i}행', 'thread': None})
        else:
            header = None
    # 2_단계별기댓값과실제값: 요청·단계별 「기대 값/실제 값/문제 여부」 표
    checks = []          # (요청 ID, 단계, 항목, 기대 값, 실제 값, 문제 여부, 시트 행)
    step_line = {}       # (요청 ID, 단계) -> chatservice.log 줄 번호
    ws2 = pick_sheet(wb, '2_단계별기댓값과실제값')
    if ws2 is not None:
        cur_req = cur_step = fields = exp = act = None
        step_re = re.compile(r'^(\S+) - .*?chatservice\.log\s+(\d+)번째 줄')
        for i, row in enumerate(ws2.iter_rows(values_only=True), 1):
            a = row[0] if row else None
            if a is None:
                fields = exp = act = None
                continue
            if not isinstance(a, str):
                continue
            if a == '열 설명':
                break
            others_empty = all(c is None for c in row[1:])
            if others_empty:
                m = REQID_RE.search(a)
                if m:
                    cur_req, cur_step = m.group(1), None
                    continue
                m = step_re.match(a)
                if m and cur_req:
                    cur_step = m.group(1)
                    step_line.setdefault((cur_req, cur_step), int(m.group(2)))
                    continue
                if a.startswith('상품 ID') or a.startswith('기대 값 계산 표') or a.startswith('합계 표'):
                    cur_req = cur_step = None
                continue
            if a == '구분' and cur_req and cur_step:
                fields = [None if c is None else str(c) for c in row]
                exp = act = None
            elif a == '기대 값' and fields:
                exp = row
            elif a == '실제 값' and fields:
                act = row
            elif a == '문제 여부' and fields and exp is not None and act is not None:
                for j in range(1, len(fields)):
                    if fields[j] is None or j >= len(row):
                        continue
                    flag = norm(row[j])
                    if flag in ('없음', '있음'):
                        checks.append((cur_req, cur_step, fields[j], exp[j], act[j], flag, i))
                fields = exp = act = None
    wb.close()
    for lg in logs:
        lg['line'] = step_line.get((lg['rid'], lg['step']))
        if lg['step'] == '요청수신':
            lg['thread'] = norm(lg['f'].get('스레드'))
    inputs.add('웹 애플리케이션 로그 정리 Excel', path, run_id,
               f'1_요청별로그 단계 로그 {len(logs)}건, 2_단계별기댓값과실제값 비교 항목 {len(checks)}건, 3_구간별다른요청로그는 반복 표시 시트여서 집계 제외', '집계 대상')
    return logs, checks, other_run, float_nano


MSG_HEAD_RE = re.compile(r'실행ID=(\S+)\s+요청ID=(\S+)\s+단계=(\S+)')
ITEM_KEY_RE = re.compile(r'(?:^|(?<=\s))([^\s=]+)=')


def parse_items(text):
    out = {}
    marks = [(m.group(1), m.start(), m.end()) for m in ITEM_KEY_RE.finditer(text)]
    for i, (k, s, e) in enumerate(marks):
        nxt = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        out[k] = text[e:nxt].strip()
    return out


def read_web_csv(path, run_id):
    """추출 CSV의 메시지에서 공통 로그 포맷의 단계 로그를 읽는다(정리 Excel이 없을 때의 대체 입력, 또는 정리 Excel과의 건수 대조용)."""
    base = os.path.basename(path)
    logs = []
    other_run = 0
    for r in read_csv_dicts(path):
        msg = r.get('메시지') or ''
        parts = msg.split(' | ')
        if len(parts) < 3:
            continue
        m = MSG_HEAD_RE.search(parts[1])
        if not m:
            continue
        rid = norm(m.group(2))
        if rid is None:
            continue
        if m.group(1) != run_id:
            other_run += 1
            continue
        head = parts[0].split(' - ')
        items = parse_items(' | '.join(parts[2:]))
        f = dict(items)
        f.update({'실행ID': m.group(1), '요청ID': rid, '단계': m.group(3)})
        line = to_int(r.get('원본 줄 번호'))
        logs.append({'rid': rid, 'step': m.group(3), 't': parse_iso_us(head[0]), 'n': to_int(items.get('nanoTime')),
                     'feature': head[2].strip() if len(head) > 2 else None, 'f': f, 'line': line, 'file': base,
                     'loc': f'chatservice.log {line}번째 줄', 'thread': norm(r.get('서버 스레드'))})
    return logs, other_run


# ----------------------------------------------------------------------------------------------------------------------
# 입력 4: p6spy 로그
# ----------------------------------------------------------------------------------------------------------------------
SEC_RE = re.compile(r'^구간:\s*(\S+)\s+-\s.*?→\s*(\S+)\s+-\s')


def proc_index(start_step):
    """요청의 단계 로그 사이 구간을 제5.1절의 네 처리 구간으로 묶는다."""
    if start_step == '요청수신':
        return 0
    if start_step == '잠금요구':
        return 1
    if start_step == '잠금해제':
        return 3
    return 2


def read_db_xlsx(path, run_id, inputs):
    """DB 로그 정리 Excel의 1_요청별SQL에서 요청별 p6spy 기록을, 2_요청별시간에서 기존 잠금 시간 집계값을 읽는다."""
    base = os.path.basename(path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws1 = pick_sheet(wb, '1_요청별SQL')
    if ws1 is None:
        die(f'DB 로그 정리 Excel에 1_요청별SQL 시트가 없다: {path}')
    recs = []
    sql_reqs = set()
    cur_req = cur_start = header = None
    for i, row in enumerate(ws1.iter_rows(values_only=True), 1):
        a = row[0] if row else None
        if a is None:
            header = None
            continue
        if isinstance(a, str):
            if a == '열 설명':
                break
            m = REQID_RE.search(a)
            if m and all(c is None for c in row[1:]):
                cur_req, cur_start, header = m.group(1), None, None
                sql_reqs.add(cur_req)
                continue
            m = SEC_RE.match(a)
            if m:
                cur_start, header = m.group(1), None
                continue
            if a.startswith('chatservice.log 줄 번호'):
                header = [None if c is None else str(c) for c in row]
                continue
        if header is None or cur_req is None:
            continue
        line = to_int(a)
        if line is None:
            continue    # 「이 구간에 남은 p6spy 기록 없음」 표시 행은 실행 건수에서 뺀다
        f = {h: c for h, c in zip(header, row) if h}
        tm = f.get('p6spy 기록 시각')
        if isinstance(tm, dtime):
            tm = tm.isoformat(timespec='milliseconds')
        elif isinstance(tm, datetime):
            tm = tm.time().isoformat(timespec='milliseconds')
        recs.append({'rid': cur_req, 'proc': proc_index(cur_start), 'time_s': norm(tm), 't': None, 'ms': to_num(f.get('SQL 실행에 걸린 시간')),
                     'cat': (norm(f.get('p6spy 기록 구분')) or '').lower(), 'conn': norm(f.get('DB 연결 번호')),
                     'name': norm(f.get('SQL 이름')) or '미분류', 'sql': f.get('바인드 값을 넣은 SQL'), 'line': line,
                     'file': base, 'loc': f'1_요청별SQL {i}행', 'link': '실행 ID·로그용 요청 ID로 대응'})
    lock_times = {}      # 요청 ID -> (잠금 대기 시간, 잠금 보유 시간) 기존 집계값
    ws2 = pick_sheet(wb, '2_요청별시간')
    if ws2 is not None:
        ci = None
        for row in ws2.iter_rows(values_only=True):
            a = row[0] if row else None
            if a is None:
                continue
            if a == '열 설명':
                break
            if a == 'JMeter 헤더 로그용 요청 ID':
                hdr = [None if c is None else str(c) for c in row]
                try:
                    ci = (hdr.index('잠금요구 로그부터 잠금획득 로그까지의 시간'), hdr.index('잠금획득 로그부터 잠금해제 로그까지의 시간'))
                except ValueError:
                    ci = None
                continue
            if ci and isinstance(a, str) and all(c is not None for c in (row[ci[0]], row[ci[1]])):
                lock_times.setdefault(a.strip(), (to_num(row[ci[0]]), to_num(row[ci[1]])))
    wb.close()
    inputs.add('DB 로그 정리 Excel(p6spy)', path, run_id,
               f'1_요청별SQL p6spy 기록 {len(recs)}건, 2_요청별시간 요청 {len(lock_times)}건, 3_구간별다른요청SQL은 반복 표시 시트여서 집계 제외', '집계 대상')
    return recs, sql_reqs, lock_times


def read_p6spy_csv(path):
    out = []
    for r in read_csv_dicts(path):
        line = to_int(r.get('원본 줄 번호'))
        if line is None:
            continue
        out.append({'line': line, 'thread': norm(r.get('스레드 이름')), 't': parse_iso_us(r.get('시각')), 'ms': to_num(r.get('SQL 실행에 걸린 시간')),
                    'cat': (norm(r.get('구분')) or '').lower(), 'conn': norm(r.get('연결 번호')), 'sql': r.get('바인드 값을 넣은 SQL')})
    return out


def link_p6spy_csv(csv_recs, reqs, base):
    """정리 Excel이 없을 때: 같은 서버 스레드에서 요청수신 로그와 요청응답 로그 사이의 줄에 남은 p6spy 기록을 그 요청의 기록으로 본다."""
    by_thread = defaultdict(list)
    for c in csv_recs:
        by_thread[c['thread']].append(c)
    for lst in by_thread.values():
        lst.sort(key=lambda c: c['line'])
    recs = []
    sql_reqs = set()
    for r in reqs:
        st_in, st_out = r.steps.get('요청수신'), r.steps.get('요청응답')
        if not st_in or not st_out or st_in['line'] is None or st_out['line'] is None or not r.s_thread:
            continue
        lst = by_thread.get(r.s_thread, [])
        lines = [c['line'] for c in lst]
        lo, hi = bisect.bisect_right(lines, st_in['line']), bisect.bisect_left(lines, st_out['line'])
        marks = [(r.steps[s]['line'] if s in r.steps and r.steps[s]['line'] is not None else None) for s in ('잠금요구', '잠금획득', '잠금해제')]
        sql_reqs.add(r.req_id)
        for c in lst[lo:hi]:
            proc = 3
            for k, mk in enumerate(marks):
                if mk is not None and c['line'] < mk:
                    proc = k
                    break
            recs.append({'rid': r.req_id, 'proc': proc, 'time_s': None, 't': c['t'], 'ms': c['ms'], 'cat': c['cat'], 'conn': c['conn'],
                         'name': '미분류', 'sql': c['sql'], 'line': c['line'], 'file': base, 'loc': f'chatservice.log {c["line"]}번째 줄',
                         'link': '서버 스레드와 로그 줄 범위로 대응(대체 입력)'})
    return recs, sql_reqs


# ----------------------------------------------------------------------------------------------------------------------
# 요청 구성과 판정
# ----------------------------------------------------------------------------------------------------------------------
def build_requests(samples, logs, run_id, val):
    reqs = []
    by_id = {}
    n_noid = n_dup = 0
    for s in samples:
        r = Req()
        r.run_id, r.has_jtl, r.rtype = run_id, True, s['_rtype']
        r.jtl_file, r.jtl_line, r.label, r.url, r.thread = s['_file'], s['_line'], s.get('label'), norm(s.get('URL')), norm(s.get('threadName'))
        r.c_start_us, r.c_end_us, r.elapsed_ms, r.idle_ms = s['_start_us'], s['_end_us'], s['_elapsed'], s['_idle']
        r.latency_ms, r.connect_ms = to_int(s.get('Latency')), to_int(s.get('Connect'))
        r.c_code, r.c_msg, r.c_success = norm(s.get('responseCode')), norm(s.get('responseMessage')), (norm(s.get('success')) or '').lower()
        r.c_fail_msg, r.c_err = norm(s.get('failureMessage')), norm(s.get('errorCode'))
        r.j_product, r.biz_id, r.j_offer = norm(s.get('productId')), norm(s.get('businessRequestId')), norm(s.get('offerId'))
        r.alloc_no, r.j_order, r.j_rsv = norm(s.get('allocationNo')), norm(s.get('orderId')), norm(s.get('reservationId'))
        r.req_id = norm(s.get('traceRequestId'))
        if r.req_id is None:
            n_noid += 1
            r.key, r.match = f'{r.jtl_file}#{r.jtl_line}', '식별자 없음(JTL)'
            val.detail('요청 식별: 식별자 없는 거래 샘플', '요청 ID(traceRequestId)가 없는 거래 샘플', '요청 ID 기록', '빈값', 'JTL',
                       '03(서버 로그와 대응 불가), 04~07의 클라이언트 지표에는 포함', '미확인', fname=r.jtl_file, loc=f'{r.jtl_line}행', status='식별자 없음')
        elif r.req_id in by_id:
            n_dup += 1
            r.key, r.dup, r.match = f'{r.req_id}#{r.jtl_line}', 'JTL 요청 ID 중복', '중복(JTL, 서버 로그는 첫 샘플에 대응)'
            first = by_id[r.req_id]
            first.dup = 'JTL 요청 ID 중복'
            val.detail('요청 식별: 요청 ID 중복(JTL)', '같은 요청 ID의 거래 샘플이 여러 건', '요청 ID마다 1건', f'첫 샘플 {first.jtl_line}행', 'JTL',
                       '03(서버 로그는 첫 샘플에만 대응)', '불일치', req_id=r.req_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status='중복')
        else:
            r.key = r.req_id
            by_id[r.req_id] = r
        reqs.append(r)
    val.summary('요청 식별: 식별자 없는 거래 샘플', len(samples), len(samples) - n_noid, 0, n_noid)
    val.summary('요청 식별: 요청 ID 중복(JTL)', len(samples), len(samples) - n_dup, n_dup)

    grouped = defaultdict(list)
    for lg in logs:
        grouped[lg['rid']].append(lg)
    for rid, lst in grouped.items():
        r = by_id.get(rid)
        if r is None:
            r = Req()
            r.run_id, r.req_id, r.key = run_id, rid, rid
            by_id[rid] = r
            reqs.append(r)
        r.has_srv = True
        lst.sort(key=lambda g: (g['n'] is None, g['n'] if g['n'] is not None else 0, g['t'] or 0))
        for lg in lst:
            if lg['step'] in r.steps:
                r.step_dup[lg['step']] += 1
                continue
            r.steps[lg['step']] = lg
    return reqs


def classify_server(r):
    """서버 단계 로그에서 요청 유형, 식별자, 시각, 처리 시간, 커밋·롤백을 뽑는다."""
    if not r.has_srv:
        return
    feats = {st['feature'] for st in r.steps.values() if st.get('feature')}
    path = r.sf('요청수신', '경로') or ''
    stype = None
    if '가격 제안 수락' in feats or re.search(r'/offers/\d+/accept$', path):
        stype = TYPE_ACCEPT
    elif '결제' in feats or path.endswith('/orders'):
        stype = TYPE_PAY
    if r.rtype is None:
        r.rtype = stype or TYPE_UNKNOWN
    elif stype and stype != r.rtype:
        r.id_mismatch = f'요청 유형(JTL {r.rtype}, 서버 {stype})'
    first = r.steps.get('요청수신') or next(iter(r.steps.values()))
    r.s_file, r.s_loc = first['file'], (f'chatservice.log {first["line"]}번째 줄' if first['line'] is not None else first['loc'])
    r.s_thread = (r.steps.get('요청수신') or {}).get('thread') or r.sf('요청수신', '스레드')

    def any_field(name, order):
        for s in order:
            v = r.sf(s, name)
            if v is not None:
                return v
        for s in r.steps:
            v = r.sf(s, name)
            if v is not None:
                return v
        return None
    r.s_product = any_field('상품ID', ['잠금요구', '잠금획득'])
    r.s_offer = any_field('제안ID', ['잠금요구', '수락시작']) if r.rtype != TYPE_PAY else None
    r.s_order = any_field('주문ID', ['주문저장처리완료'])
    r.s_rsv = any_field('예약ID', ['예약저장처리완료'])
    r.s_buyer = any_field('구매자ID', ['잠금요구', '수락시작', '결제시작'])
    r.recv_us, r.lockreq_us, r.lockacq_us = r.t('요청수신'), r.t('잠금요구'), r.t('잠금획득')
    r.lockrel_us, r.resp_us = r.t('잠금해제'), r.t('요청응답')
    r.commit, r.rollback, r.tx_unknown = '커밋완료' in r.steps, '롤백완료' in r.steps, '확정여부미확인' in r.steps
    r.commit_us, r.rollback_us = r.t('커밋완료'), r.t('롤백완료')
    r.tx_us = r.commit_us if r.commit else r.rollback_us
    r.s_code, r.s_err = r.sf('요청응답', '응답상태'), r.sf('요청응답', '오류코드')
    n = r.nano
    r.d_pre, r.d_acq = dms(n('요청수신'), n('잠금요구')), dms(n('잠금요구'), n('잠금획득'))
    r.d_hold, r.d_post = dms(n('잠금획득'), n('잠금해제')), dms(n('잠금해제'), n('요청응답'))
    r.d_total = dms(n('요청수신'), n('요청응답'))


def merge_ids(r):
    mism = [r.id_mismatch] if r.id_mismatch else []

    def pick(name, j, s):
        if j is not None and s is not None and j != s:
            mism.append(f'{name}(JTL {j}, 서버 {s})')
        return j if j is not None else s
    r.product_id = pick('상품 ID', r.j_product, r.s_product)
    r.offer_id = pick('제안 ID', r.j_offer, r.s_offer)
    r.order_id = pick('주문 ID', r.j_order, r.s_order)
    r.rsv_id = pick('예약 ID', r.j_rsv, r.s_rsv)
    r.id_mismatch = '; '.join(mism) if mism else None
    if r.match is None:
        r.match = '대응' if (r.has_jtl and r.has_srv) else ('JTL만 있음' if r.has_jtl else '서버 로그만 있음')
    if r.has_srv:
        miss = [s for s in REQUIRED_STEPS if s not in r.steps]
        if not any(s in r.steps for s in TX_END_STEPS):
            miss.append('커밋완료·롤백완료')
        r.missing = ', '.join(miss) if miss else None
        if r.step_dup:
            d = '서버 단계 중복(' + ', '.join(f'{k} {v + 1}건' for k, v in r.step_dup.items()) + ')'
            r.dup = f'{r.dup}; {d}' if r.dup else d


def judge(r):
    """클라이언트·서버의 응답 결과, 업무 결과, 오류 유형을 정한다(제4.4절)."""
    expected = EXPECTED_HTTP.get(r.rtype)
    # 업무 결과: 커밋완료 로그와 저장 처리 완료 로그가 모두 있으면 성공, 롤백완료 로그가 있으면 실패, 그 밖에는 미확인
    if r.has_srv and r.rollback:
        r.biz = B_FAIL
    elif r.has_srv and r.commit and not r.tx_unknown:
        if r.rtype == TYPE_ACCEPT:
            stored = '예약저장처리완료' in r.steps
        elif r.rtype == TYPE_PAY:
            stored = '주문저장처리완료' in r.steps and '차감처리완료' in r.steps
        else:
            stored = False
        r.biz = B_OK if stored else B_UNK
    else:
        r.biz = B_UNK
    # 클라이언트
    if r.has_jtl:
        if r.c_success not in ('true', 'false') or r.c_code is None:
            r.c_result = R_UNK
        elif r.c_success == 'true' and r.c_code == expected and r.c_fail_msg is None and r.c_err is None:
            r.c_result = R_OK
        else:
            r.c_result = R_FAIL
        errs = []
        if r.c_result == R_UNK:
            errs.append('결과 확인 불가')
        elif r.c_result == R_FAIL:
            code = to_int(r.c_code)
            if code is not None and 400 <= code < 500:
                errs.append('HTTP 4xx')
            elif code is not None and 500 <= code < 600:
                errs.append('HTTP 5xx')
            if r.c_err is not None:
                errs.append('업무 오류')
            if code is None:
                text = ' '.join(x for x in (r.c_code, r.c_msg, r.c_fail_msg) if x).lower()
                if any(k in text for k in ('connect', 'connection re', 'nohttpresponse', 'unknownhost', 'noroutetohost', 'socket closed', 'broken pipe')):
                    errs.append('연결 실패')
                elif 'timed out' in text or 'timeout' in text:
                    errs.append('응답 시간 초과')
            if r.c_success == 'false' and r.c_fail_msg is not None:
                errs.append('응답 검증 실패')
            if not errs:
                errs.append('기타 실패')
        if r.has_srv and ((r.c_result == R_OK and r.biz == B_FAIL) or (r.c_result == R_FAIL and r.biz == B_OK)):
            errs.append('응답 결과와 서버 내부 처리 결과 불일치')
        r.err_c = errs
    # 서버
    if r.has_srv and '요청응답' in r.steps:
        if r.s_code is None or expected is None:
            r.s_result = R_UNK
        elif r.s_code == expected and r.s_err is None:
            r.s_result = R_OK
        else:
            r.s_result = R_FAIL
        errs = []
        if r.s_result == R_UNK:
            errs.append('결과 확인 불가')
        elif r.s_result == R_FAIL:
            code = to_int(r.s_code)
            if code is not None and 400 <= code < 500:
                errs.append('HTTP 4xx')
            elif code is not None and 500 <= code < 600:
                errs.append('HTTP 5xx')
            if r.s_err is not None:
                errs.append('업무 오류')
            if not errs:
                errs.append('기타 실패')
        if (r.s_result == R_OK and r.biz == B_FAIL) or (r.s_result == R_FAIL and r.biz == B_OK):
            errs.append('응답 결과와 서버 내부 처리 결과 불일치')
        r.err_s = errs


# ----------------------------------------------------------------------------------------------------------------------
# 거래 정합성(11_거래정합성)
# ----------------------------------------------------------------------------------------------------------------------
def cmp_result(exp, act):
    if exp is None or act is None:
        return V_UNK
    e, a = to_num(exp), to_num(act)
    if e is not None and a is not None:
        return V_OK if e == a else V_BAD
    return V_OK if str(exp).strip() == str(act).strip() else V_BAD


def num_diff(exp, act):
    e, a = to_num(exp), to_num(act)
    return (a - e) if (e is not None and a is not None) else None


def id_text(field, v):
    """항목 이름이 ID로 끝나면 값을 글자로 둔다."""
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if field.endswith('ID') or field.endswith('Id'):
        return str(v)
    return v if isinstance(v, (int, float)) else str(v)


def verify_logs(reqs, checks, web_file, run_id):
    """기존 정리 Excel의 「기대 값/실제 값/문제 여부」를 요청·단계·항목별 검증 행으로 옮긴다."""
    rows = []
    cnt = defaultdict(lambda: [0, 0])
    by_id = {r.req_id: r for r in reqs if r.req_id and r.has_srv}
    for rid, step, field, exp, act, flag, srow in checks:
        r = by_id.get(rid)
        res = V_OK if flag == '없음' else V_BAD
        cnt[rid][0 if res == V_OK else 1] += 1
        rows.append({'req': r, 'row': [run_id, rid, '거래 요청', rid, f'{step} 로그의 {field}', None, id_text(field, exp), id_text(field, act),
                                       num_diff(exp, act) if not field.endswith('ID') else None, res, '로그',
                                       web_file, f'2_단계별기댓값과실제값 {srow}행', '대응' if r else '요청별 결과에 없는 요청'],
                     'item': f'{step} 로그의 {field}', 'basis': '로그', 'res': res, 'rtype': r.rtype if r else None})
    for r in reqs:
        c = cnt.get(r.req_id)
        if c is None:
            r.log_check = V_UNK
        else:
            r.log_check = V_BAD if c[1] else V_OK
    return rows


def verify_db(reqs, db_after, db_before, prep, run_id, after_prefix):
    """요청별 업무 결과(로그)와 측정 뒤 DB 상태를 대조한다. 측정 전 DB 조회 자료가 없으면 측정 전 값은 준비 자료에서 가져온다."""
    rows = []
    if not db_after:
        for r in reqs:
            r.db_check = V_UNK
        return rows

    def table(db, name):
        return db.get(name) if db else None

    def fname(name):
        return f'{after_prefix}_DB_{name}.csv'

    per_req = defaultdict(list)

    def add(r, ttype, tid, item, before, exp, act, name, loc, found, rtype=None):
        res = cmp_result(exp, act)
        rows.append({'req': r, 'row': [run_id, r.req_id if r else None, ttype, tid, item, before, exp, act, num_diff(exp, act), res, 'DB',
                                       fname(name), loc, '대응' if found else '대상 행 없음'],
                     'item': item, 'basis': 'DB', 'res': res, 'rtype': r.rtype if r else rtype})
        if r is not None:
            per_req[r.key].append(res)

    offers = {norm(o.get('OFFER_ID')): o for o in (table(db_after, '가격제안') or [])}
    offers_b = {norm(o.get('OFFER_ID')): o for o in (table(db_before, '가격제안') or [])}
    has_offers, has_rsv = table(db_after, '가격제안') is not None, table(db_after, '예약') is not None
    has_orders, has_tx = table(db_after, '주문') is not None, table(db_after, '잔액변동') is not None
    rsv_by_offer, rsv_by_offer_b = defaultdict(list), defaultdict(list)
    for x in table(db_after, '예약') or []:
        rsv_by_offer[norm(x.get('OFFER_ID'))].append(x)
    for x in table(db_before, '예약') or []:
        rsv_by_offer_b[norm(x.get('OFFER_ID'))].append(x)
    orders_by_req, orders_by_id = defaultdict(list), {}
    for x in table(db_after, '주문') or []:
        orders_by_req[norm(x.get('REQUEST_ID'))].append(x)
        orders_by_id[norm(x.get('ORDER_ID'))] = x
    purchase_by_order = {}
    last_charge = {}
    for x in table(db_after, '잔액변동') or []:
        if norm(x.get('TYPE')) == 'PURCHASE':
            purchase_by_order[norm(x.get('ORDER_ID'))] = x
        elif norm(x.get('TYPE')) == 'CHARGE':
            m = norm(x.get('MEMBER_ID'))
            if m not in last_charge or (x.get('CREATED_AT') or '') > (last_charge[m].get('CREATED_AT') or ''):
                last_charge[m] = x

    for r in reqs:
        if r.rtype == TYPE_ACCEPT and r.offer_id:
            o = offers.get(r.offer_id) if has_offers else None
            before = norm(offers_b[r.offer_id].get('STATUS')) if r.offer_id in offers_b else None
            exp = 'ACCEPTED' if r.biz == B_OK else ((before or 'PENDING') if r.biz == B_FAIL else None)
            add(r, '가격 제안', r.offer_id, '제안 상태', before, exp, norm(o.get('STATUS')) if o else None, '가격제안', f'OFFER_ID={r.offer_id}', o is not None)
            lst = rsv_by_offer.get(r.offer_id, [])
            n_before = len(rsv_by_offer_b.get(r.offer_id, []))
            exp_n = 1 if r.biz == B_OK else (0 if r.biz == B_FAIL else None)
            add(r, '예약', r.offer_id, '예약 생성 건수', n_before if db_before else None, exp_n, (len(lst) - n_before) if has_rsv else None,
                '예약', f'OFFER_ID={r.offer_id}', bool(lst))
            if r.biz == B_OK:
                log_id, log_q = r.sf('예약저장처리완료', '예약ID'), to_num(r.sf('예약저장처리완료', '예약수량'))
                add(r, '예약', log_id, '예약 ID', None, log_id, ', '.join(str(norm(x.get('RESERVATION_ID'))) for x in lst) if lst else None,
                    '예약', f'OFFER_ID={r.offer_id}', bool(lst))
                add(r, '예약', log_id, '예약 수량', None, log_q, sum(to_num(x.get('QUANTITY')) or 0 for x in lst) if lst else None,
                    '예약', f'OFFER_ID={r.offer_id}', bool(lst))
        elif r.rtype == TYPE_PAY:
            log_order = r.sf('주문저장처리완료', '주문ID') or r.order_id
            if r.biz_id:
                lst, loc = orders_by_req.get(r.biz_id, []), f'REQUEST_ID={r.biz_id}'
            elif log_order:
                lst, loc = ([orders_by_id[log_order]] if log_order in orders_by_id else []), f'ORDER_ID={log_order}'
            else:
                lst, loc = [], '주문 식별자 없음'
            exp_n = 1 if r.biz == B_OK else (0 if r.biz == B_FAIL else None)
            add(r, '주문', r.biz_id or log_order, '주문 생성 건수', None, exp_n, len(lst) if has_orders and (r.biz_id or log_order) else None, '주문', loc, bool(lst))
            if r.biz == B_OK:
                o = lst[0] if lst else None
                log_q, log_amt = to_num(r.sf('주문저장처리완료', '주문수량')), to_num(r.sf('주문저장처리완료', '결제금액'))
                add(r, '주문', log_order, '주문 ID', None, log_order, norm(o.get('ORDER_ID')) if o else None, '주문', loc, o is not None)
                add(r, '주문', log_order, '주문 수량', None, log_q, to_num(o.get('QUANTITY')) if o else None, '주문', loc, o is not None)
                add(r, '주문', log_order, '결제 금액', None, log_amt, to_num(o.get('PAID_AMOUNT')) if o else None, '주문', loc, o is not None)
                oid = norm(o.get('ORDER_ID')) if o else log_order
                tx = purchase_by_order.get(oid) if has_tx else None
                add(r, '잔액 변동 기록', oid, '결제 차감(PURCHASE) 기록 금액', None, -log_amt if log_amt is not None else None,
                    to_num(tx.get('AMOUNT')) if tx else None, '잔액변동', f'ORDER_ID={oid}', tx is not None)

    for r in reqs:
        res = per_req.get(r.key)
        r.db_check = V_UNK if not res else (V_BAD if V_BAD in res else (V_UNK if V_UNK in res else V_OK))

    # 여러 요청이 함께 바꾸는 상태(상품, 잔액)는 대상 ID 기준으로 대조한다.
    prod_after = {norm(p.get('PRODUCT_ID')): p for p in (table(db_after, '상품') or [])}
    prod_before = {norm(p.get('PRODUCT_ID')): p for p in (table(db_before, '상품') or [])}
    prep_products = prep.get('products', {})
    by_prod = defaultdict(list)
    for r in reqs:
        if r.product_id:
            by_prod[r.product_id].append(r)
    active_after, active_before = defaultdict(int), defaultdict(int)
    for x in table(db_after, '예약') or []:
        if norm(x.get('STATUS')) == 'ACTIVE':
            active_after[norm(x.get('PRODUCT_ID'))] += to_num(x.get('QUANTITY')) or 0
    for x in table(db_before, '예약') or []:
        if norm(x.get('STATUS')) == 'ACTIVE':
            active_before[norm(x.get('PRODUCT_ID'))] += to_num(x.get('QUANTITY')) or 0
    for pid in sorted(set(prep_products) | set(by_prod), key=lambda x: (len(x), x)):
        rs = by_prod.get(pid, [])
        unknown = any(r.biz == B_UNK for r in rs)
        types = {r.rtype for r in rs}
        rtype = prep_products.get(pid, {}).get('rtype') or (types.pop() if len(types) == 1 else TYPE_ALL)
        pa, pb = prod_after.get(pid), prod_before.get(pid)
        before_q = to_num(pb.get('REMAINING_QUANTITY')) if pb else to_num(prep_products.get(pid, {}).get('quantity'))
        ordered = sum(to_num(r.sf('주문저장처리완료', '주문수량')) or 0 for r in rs if r.rtype == TYPE_PAY and r.biz == B_OK)
        exp_q = None if (unknown or before_q is None) else before_q - ordered
        add(None, '상품', pid, '상품 남은 수량', before_q, exp_q, to_num(pa.get('REMAINING_QUANTITY')) if pa else None, '상품', f'PRODUCT_ID={pid}', pa is not None, rtype)
        before_r = active_before.get(pid, 0) if db_before else (0 if pid in prep_products else None)
        reserved = sum(to_num(r.sf('예약저장처리완료', '예약수량')) or 0 for r in rs if r.rtype == TYPE_ACCEPT and r.biz == B_OK)
        exp_r = None if (unknown or before_r is None) else before_r + reserved
        add(None, '상품', pid, '유효 예약 수량(STATUS=ACTIVE)', before_r, exp_r, active_after.get(pid, 0) if has_rsv else None, '예약', f'PRODUCT_ID={pid}', has_rsv, rtype)
        before_s = norm(pb.get('STATUS')) if pb else ('ON_SALE' if pid in prep_products else None)
        exp_s = None if exp_q is None or before_s is None else ('SOLD' if exp_q == 0 else before_s)
        add(None, '상품', pid, '상품 상태', before_s, exp_s, norm(pa.get('STATUS')) if pa else None, '상품', f'PRODUCT_ID={pid}', pa is not None, rtype)

    bal_after = {norm(b.get('MEMBER_ID')): b for b in (table(db_after, '잔액') or [])}
    bal_before = {norm(b.get('MEMBER_ID')): b for b in (table(db_before, '잔액') or [])}
    pay_buyer = prep.get('pay_buyer', {})
    by_buyer = defaultdict(list)
    for r in reqs:
        if r.rtype == TYPE_PAY:
            b = r.s_buyer or pay_buyer.get(r.req_id)
            if b:
                by_buyer[b].append(r)
    for b in sorted(by_buyer):
        rs = by_buyer[b]
        unknown = any(r.biz == B_UNK for r in rs)
        if b in bal_before:
            before = to_num(bal_before[b].get('BALANCE'))
        elif b in last_charge:
            before = to_num(last_charge[b].get('BALANCE_AFTER'))
        else:
            before = None
        paid = sum(to_num(r.sf('주문저장처리완료', '결제금액')) or 0 for r in rs if r.biz == B_OK)
        ba = bal_after.get(b)
        add(None, '회원', b, '구매자 잔액', before, None if (unknown or before is None) else before - paid,
            to_num(ba.get('BALANCE')) if ba else None, '잔액', f'MEMBER_ID={b}', ba is not None, TYPE_PAY)
    return rows


# ----------------------------------------------------------------------------------------------------------------------
# Excel 쓰기 도우미
# ----------------------------------------------------------------------------------------------------------------------
def text_width(s):
    return sum(2 if ord(ch) > 0x2E80 else 1 for ch in str(s))


class TRef:
    """시트에 쓴 표의 위치. 그래프가 표의 셀 범위를 직접 참조할 때 쓴다."""

    def __init__(self, sheet, first, headers, rows, blocks):
        self.sheet, self.first, self.headers, self.rows, self.blocks = sheet, first, headers, rows, blocks
        self.absrow = list(range(first, first + len(rows)))    # absrow[i]는 rows[i]를 쓴 시트 행 번호
        self.h = {}
        for i, name in enumerate(headers):
            self.h.setdefault(name, i)
        self.n = len(rows)

    def rng(self, name, r0, r1):
        c = self.h[name]
        return [self.sheet, r0, c, r1, c]

    def block(self, key):
        return self.blocks.get(key)

    def block_rows(self, key):
        b = self.blocks.get(key)
        return [] if not b else self.rows[b[0] - self.first:b[1] - self.first + 1]

    def vmax(self, key, names):
        best = None
        for row in self.block_rows(key):
            for nm in names:
                v = row[self.h[nm]]
                if isinstance(v, (int, float)) and (best is None or v > best):
                    best = v
        return best

    def has_values(self, key, name):
        return any(isinstance(row[self.h[name]], (int, float)) for row in self.block_rows(key))


class TRefGroup:
    """요청 유형별(또는 요청 유형·측정 지점별)로 나눠 쓴 표 여러 개를 표 하나처럼 다룬다.
    그래프가 행 묶음과 열 이름으로 셀 범위를 찾을 때, 그 행 묶음이 들어 있는 표에서 열 위치를 찾는다(나눈 표마다 열 구성이 다를 수 있다)."""

    def __init__(self, parts):
        self.parts = parts
        self.sheet, self.headers, self.h = parts[0].sheet, parts[0].headers, parts[0].h
        self.rows = [r for p in parts for r in p.rows]
        self.absrow = [a for p in parts for a in p.absrow]
        self.n = len(self.rows)

    def _part_of_key(self, key):
        return next((p for p in self.parts if key in p.blocks), None)

    def block(self, key):
        p = self._part_of_key(key)
        return p.block(key) if p else None

    def rng(self, name, r0, r1):
        p = next(q for q in self.parts if q.n and q.absrow[0] <= r0 <= q.absrow[-1])
        return p.rng(name, r0, r1)

    def block_rows(self, key):
        p = self._part_of_key(key)
        return p.block_rows(key) if p else []

    def vmax(self, key, names):
        p = self._part_of_key(key)
        return p.vmax(key, names) if p else None

    def has_values(self, key, name):
        p = self._part_of_key(key)
        return p.has_values(key, name) if p else False


class Book:
    def __init__(self, path):
        self.wb = xlsxwriter.Workbook(path, {'strings_to_numbers': False, 'strings_to_formulas': False, 'strings_to_urls': False,
                                             'nan_inf_to_errors': True})
        f = self.wb.add_format
        base = {'font_name': '맑은 고딕', 'font_size': 10}
        self.f_text = f(dict(base))
        self.f_sheet = f(dict(base, bold=True, font_size=14))
        self.f_title = f(dict(base, bold=True, font_size=11))
        self.f_note = f(dict(base, font_color='#555555'))
        self.f_head = f(dict(base, bold=True, bg_color='#DDEBF7', border=1, text_wrap=True, valign='vcenter'))
        self.f_group = f(dict(base, bold=True, bg_color='#DDEBF7', border=1, align='center', valign='vcenter'))
        self.f_int = f(dict(base, num_format='0'))
        self.f_num = f(dict(base, num_format='0.000'))
        self.f_pct = f(dict(base, num_format='0.00'))
        self.f_dt = f(dict(base, num_format='yyyy-mm-dd hh:mm:ss.000'))
        self.sheets = {}

    def sheet(self, name, purpose):
        sh = Sheet(self, name, purpose)
        self.sheets[name] = sh
        return sh

    def close(self):
        for sh in self.sheets.values():
            sh.finish()
        self.wb.close()


class Sheet:
    def __init__(self, book, name, purpose):
        self.book, self.name = book, name
        self.ws = book.wb.add_worksheet(name)
        self.r = 0
        self.w = defaultdict(int)
        self.fixed_width = None
        self.ws.write_string(0, 0, name, book.f_sheet)
        self.ws.write_string(1, 0, '출력 목적: ' + purpose, book.f_note)
        self.r = 3

    def text(self, s, fmt=None):
        self.ws.write_string(self.r, 0, s, fmt or self.book.f_note)
        self.r += 1

    def cell(self, r, c, v, pct=False):
        b = self.book
        if v is None:
            return
        if isinstance(v, bool):
            self.ws.write_string(r, c, '예' if v else '아니오', b.f_text)
        elif isinstance(v, datetime):
            self.ws.write_datetime(r, c, v, b.f_dt)
        elif isinstance(v, int):
            self.ws.write_number(r, c, v, b.f_int)
        elif isinstance(v, float):
            if math.isnan(v) or math.isinf(v):
                return
            self.ws.write_number(r, c, v, b.f_pct if pct else b.f_num)
        else:
            s = str(v)
            self.ws.write_string(r, c, s if len(s) <= 32000 else s[:32000] + ' …(이하 생략)', b.f_text)

    def table(self, title, basis, headers, rows, groups=None, key=None):
        """표 하나를 쓴다. 제목 행, 집계 단위·기준 행, (분류 행,) 열 이름 행, 데이터 행 순서다. key를 주면 같은 key가 이어진 행 묶음의 위치를 돌려준다."""
        ws, b = self.ws, self.book
        ws.write_string(self.r, 0, title, b.f_title)
        self.r += 1
        for line in ([basis] if isinstance(basis, str) else (basis or [])):
            ws.write_string(self.r, 0, line, b.f_note)
            self.r += 1
        if groups:
            # groups는 [(분류 이름, 열 수), ...] 한 층이거나, 그런 목록을 여러 개 담은 여러 층이다.
            for level in (groups if isinstance(groups[0], list) else [groups]):
                c = 0
                for gname, n in level:
                    # 분류 하나에 속한 칸을 병합하고 이름을 가운데에 둔다.
                    if n > 1:
                        ws.merge_range(self.r, c, self.r, c + n - 1, gname, b.f_group)
                    else:
                        ws.write_string(self.r, c, gname, b.f_group)
                    c += n
                self.r += 1
        for c, h in enumerate(headers):
            ws.write_string(self.r, c, h, b.f_head)
            self.w[c] = max(self.w[c], min(text_width(h), 36))
        self.r += 1
        first = self.r
        pct_cols = {c for c, h in enumerate(headers) if '(%)' in h}
        blocks = {}
        prev = object()
        for i, row in enumerate(rows):
            r = first + i
            for c, v in enumerate(row):
                self.cell(r, c, v, c in pct_cols)
            if i < 300:
                for c, v in enumerate(row):
                    if v is not None and not isinstance(v, (datetime, float)):
                        self.w[c] = max(self.w[c], min(text_width(v), 50))
                    elif isinstance(v, datetime):
                        self.w[c] = max(self.w[c], 23)
            if key is not None:
                k = key(row)
                if k != prev:
                    if k not in blocks:
                        blocks[k] = [r, r]
                    prev = k
                elif blocks[k][1] == r - 1:
                    blocks[k][1] = r
        if not rows:
            ws.write_string(first, 0, '해당 기록 없음', b.f_note)
            self.r = first + 1
        else:
            self.r = first + len(rows)
        self.r += 2
        return TRef(self.name, first, headers, rows, {k: tuple(v) for k, v in blocks.items()})

    def legend(self, rows, headers=('열 이름', '해당하는 요청')):
        """표 묶음 위에 두는 열 이름 설명 표를 쓴다. 설명 문장은 열 너비 계산에 넣지 않으며, 오른쪽 빈 칸으로 이어져 보인다."""
        ws, b = self.ws, self.book
        for c, h in enumerate(headers):
            ws.write_string(self.r, c, h, b.f_head)
        self.r += 1
        for name, desc in rows:
            ws.write_string(self.r, 0, name, b.f_text)
            ws.write_string(self.r, 1, desc, b.f_text)
            self.w[0] = max(self.w[0], min(text_width(name), 36))
            self.r += 1
        self.r += 1

    def heading(self, title, lines=None):
        """요청 유형별로 나눠 쓰는 표 묶음의 제목과 공통 기준 줄을 쓴다."""
        self.ws.write_string(self.r, 0, title, self.book.f_title)
        self.r += 1
        for line in lines or []:
            self.ws.write_string(self.r, 0, line, self.book.f_note)
            self.r += 1
        self.r += 1

    def finish(self):
        if self.fixed_width:
            return
        for c, w in self.w.items():
            self.ws.set_column(c, c, max(9, min(w + 2, 52)))


# ----------------------------------------------------------------------------------------------------------------------
# 집계
# ----------------------------------------------------------------------------------------------------------------------
class Agg:
    """요청 목록에서 지표별 기준 시각의 정렬된 목록을 만들어 두고, 구간·시간별 건수와 통계를 구한다."""

    def __init__(self, reqs, tl, run_id):
        self.reqs, self.tl, self.run_id = reqs, tl, run_id
        self.by_type = {TYPE_ALL: reqs, TYPE_ACCEPT: [r for r in reqs if r.rtype == TYPE_ACCEPT], TYPE_PAY: [r for r in reqs if r.rtype == TYPE_PAY]}
        self.M = {}
        for t, rs in self.by_type.items():
            m = {
                'c_start': [r.c_s for r in rs if r.c_s is not None],
                'c_end': [r.c_e for r in rs if r.c_e is not None],
                'c_ok': [r.c_e for r in rs if r.c_e is not None and r.c_result == R_OK],
                'c_fail': [r.c_e for r in rs if r.c_e is not None and r.c_result == R_FAIL],
                'c_unk': [r.c_e for r in rs if r.c_e is not None and r.c_result == R_UNK],
                's_recv': [r.s_r for r in rs if r.s_r is not None],
                's_resp': [r.s_p for r in rs if r.s_p is not None],
                's_ok': [r.s_p for r in rs if r.s_p is not None and r.s_result == R_OK],
                's_bad': [r.s_p for r in rs if r.s_p is not None and r.s_result == R_FAIL],
                's_unk': [r.s_p for r in rs if r.s_p is not None and r.s_result == R_UNK],
                'commit': [r.cm for r in rs if r.cm is not None and r.commit],
                'biz_ok': [r.cm for r in rs if r.cm is not None and r.commit and r.biz == B_OK],
            }
            self.M[t] = {k: sorted(v) for k, v in m.items()}

    # 제4.1~4.2절: 구간 또는 시간 구간 하나의 건수와 처리량
    def counts(self, t, a, b):
        m = self.M[t]
        return {k: count_in(v, a, b) for k, v in m.items()}

    def recv_confirm(self, t, a, b):
        started = [r for r in self.by_type[t] if r.c_s is not None and a <= r.c_s < b]
        conf = sum(1 for r in started if '요청수신' in r.steps)
        return len(started), conf

    def pop(self, t, seg, pt):
        """구간 안에 시작(클라이언트) 또는 수신(서버)한 요청."""
        a, b = self.tl.bounds(seg)
        if pt == PT_C:
            return [r for r in self.by_type[t] if r.c_s is not None and a <= r.c_s < b]
        return [r for r in self.by_type[t] if r.s_r is not None and a <= r.s_r < b]

    @staticmethod
    def rt(r, pt):
        return (float(r.elapsed_ms) if r.elapsed_ms is not None else None) if pt == PT_C else r.d_total

    @staticmethod
    def result(r, pt):
        return r.c_result if pt == PT_C else r.s_result

    @staticmethod
    def ended(r, pt):
        return (r.c_e is not None) if pt == PT_C else (r.s_p is not None)

    def rt_values(self, pop, pt, res):
        if res == RES_ALL:
            return [self.rt(r, pt) for r in pop]
        want = R_OK if res == RES_OK else R_FAIL
        return [self.rt(r, pt) for r in pop if self.result(r, pt) == want]


def build_tables(ctx):
    """명세서 제6.2절의 표를 행 목록으로 만든다. T[표 이름] = (열 이름, 행)."""
    A, tl, run_id, reqs = ctx.agg, ctx.tl, ctx.run_id, ctx.reqs
    T = {}

    def rate(n, a, b):
        return None if b <= a else n / ((b - a) / 1_000_000)

    # ---- 요청 및 처리량
    rows = []
    for seg in SEGS_LOAD_WAIT:
        a, b = tl.bounds(seg)
        for t in TYPES:
            c = A.counts(t, a, b)
            n_started, n_conf = A.recv_confirm(t, a, b)
            rows.append([run_id, seg, t, (b - a) / 1_000_000, c['c_start'], rate(c['c_start'], a, b), c['s_recv'], rate(c['s_recv'], a, b),
                         ratio(n_conf, n_started, 100.0), c['c_end'], rate(c['c_end'], a, b), c['s_resp'], rate(c['s_resp'], a, b),
                         rate(c['c_ok'], a, b), rate(c['c_fail'], a, b), rate(c['s_ok'], a, b), rate(c['s_bad'], a, b),
                         rate(c['commit'], a, b), rate(c['biz_ok'], a, b)])
    T['요청 및 처리량'] = (['실행 ID', '측정 구간', '요청 유형', '구간 길이(초)', '요청 발생 수(건)', '요청 발생률(요청/초)', '서버 요청 수신 수(건)', '서버 요청 수신율(요청/초)',
                   '서버 수신 확인 비율(%)', '클라이언트 요청 종료 수(건)', '클라이언트 요청 완료 처리량(요청/초)', '서버 요청 완료 수(건)', '서버 요청 완료 처리량(요청/초)',
                   '클라이언트 정상 처리량(요청/초)', '클라이언트 실패 처리량(요청/초)', '서버 정상 응답 처리량(요청/초)', '서버 비정상 응답 처리량(요청/초)',
                   '거래 커밋 확인 처리량(거래/초)', '거래 성공 처리량(거래/초)'], rows)

    # ---- 응답 시간 통계
    rows51 = []
    for seg in SEGS_LOAD:
        for t in TYPES:
            for pt in (PT_C, PT_S):
                pop = A.pop(t, seg, pt)
                unk = sum(1 for r in pop if A.result(r, pt) not in (R_OK, R_FAIL))
                for res in (RES_ALL, RES_OK, RES_FAIL):
                    rows51.append([run_id, seg, t, pt, res] + stat9(A.rt_values(pop, pt, res)) + [unk])
    h = ['실행 ID', '측정 구간', '요청 유형', '측정 지점', '요청 결과'] + stat_h()
    # 05의 「응답 시간 통계」 표는 측정 지점 → 측정 구간 → 요청 결과 순서로 둔다. 02의 「응답 시간」 표는 측정 구간 → 측정 지점 → 요청 결과 순서 그대로다.
    pt_order = {PT_C: 0, PT_S: 1}
    T['응답 시간 통계'] = (h + ['결과 확인 불가 수(건)'], sorted(rows51, key=lambda r: pt_order[r[3]]))
    T['응답 시간'] = (h, [r[:-1] for r in rows51])

    # ---- 응답 시간 구간별 요청 수: 클라이언트 응답 시간이 1초 이하, 1초 초과 10초 미만, 10초 이상인 요청을 요청 유형별로 집계한다
    rows = []
    for t in TYPES:
        pop = [r for r in A.pop(t, SEG_LOAD, PT_C) if r.elapsed_ms is not None]
        n = len(pop)
        within = sum(1 for r in pop if r.elapsed_ms <= DELAY_LIMIT_MS)
        long_ = sum(1 for r in pop if r.elapsed_ms >= RESP_LONG_MS)
        row = [t, n]
        for k in (within, n - within - long_, long_):
            row += [k, k * 100 / n if n else None]
        rows.append(row)
        if t == TYPE_ALL:
            # HTTP 응답을 받지 못하고 10초 전에 끝난 요청(연결 실패 등). 있으면 표의 기준 줄에 건수를 적는다
            ctx.no_resp_before_long = sum(1 for r in pop if r.elapsed_ms < RESP_LONG_MS and not str(r.c_code or '').strip().isdigit())
    T['응답 시간 구간별 요청 수'] = (['요청 유형', '요청 수(건)', '1초 이하(건)', '1초 이하 비율(%)', '1초 초과 10초 미만(건)', '1초 초과 10초 미만 비율(%)',
                              '10초 이상(건)', '10초 이상 비율(%)'], rows)

    # ---- 응답 및 거래 결과
    rows = []
    for seg in SEGS_LOAD:
        a, b = tl.bounds(seg)
        for t in TYPES:
            for pt in (PT_C, PT_S):
                pop = A.pop(t, seg, pt)
                ended = [r for r in pop if A.ended(r, pt)]
                ok = sum(1 for r in ended if A.result(r, pt) == R_OK)
                fail = sum(1 for r in ended if A.result(r, pt) == R_FAIL)
                unk = len(ended) - ok - fail
                row = [run_id, seg, t, pt, len(pop), len(ended), ok, fail, unk, ratio(ok, len(ended), 100.0), ratio(fail, len(ended), 100.0)]
                if pt == PT_S:
                    tp = [r for r in A.by_type[t] if r.trade_el is not None and a <= r.trade_el < b]
                    n_ok = sum(1 for r in tp if r.biz == B_OK)
                    n_fail = sum(1 for r in tp if r.biz == B_FAIL)
                    row += [sum(1 for r in tp if r.commit), sum(1 for r in tp if r.rollback), n_ok, n_fail, len(tp) - n_ok - n_fail, ratio(n_ok, len(tp), 100.0)]
                else:
                    row += [None] * 6
                rows.append(row)
    T['응답 및 거래 결과'] = (['실행 ID', '측정 구간', '요청 유형', '측정 지점', '전체 대상 요청 수(건)', '종료·응답 수(건)', '정상 수(건)', '실패 수(건)', '결과 확인 불가 수(건)',
                   '정상 응답률(%)', '오류율(%)', '커밋 완료 수(건)', '롤백 완료 수(건)', '업무 성공 수(건)', '업무 실패 수(건)', '업무 미확인 수(건)', '거래 성공률(%)'], rows)

    # ---- 미완료·해소
    rows24 = []
    ctx.inflight = {}
    ctx.inflight_events = {}    # (측정 지점, 요청 유형) -> [(경과 시간, 그 시각의 기록을 반영한 뒤의 미완료 요청 수)], 12의 그래프용
    for pt in (PT_C, PT_S):
        for t in TYPES:
            if pt == PT_C:
                pairs = [(r.c_s, r.c_e) for r in A.by_type[t] if r.c_s is not None]
            else:
                pairs = [(r.s_r, r.s_p) for r in A.by_type[t] if r.s_r is not None]
            ev = Counter()
            for s, e in pairs:
                ev[s] += 1
                if e is not None:
                    ev[e] -= 1
            cur = mx = 0
            mx_t = last_zero = None
            neg = False
            series = ctx.inflight_events[(pt, t)] = []
            for x in sorted(ev):
                cur += ev[x]
                series.append((x, cur))
                if cur > mx:
                    mx, mx_t = cur, x
                if cur == 0:
                    last_zero = x
                if cur < 0:
                    neg = True
            at_end = sum(1 for s, e in pairs if s < tl.dur) - sum(1 for s, e in pairs if e is not None and e < tl.dur)
            late = any(s >= tl.dur for s, e in pairs)
            if not pairs:
                state, rtime, rdt = '미확인', '미확인', None
            elif cur > 0:
                state, rtime, rdt = '관측 종료 시 미해소', '미해소', None
            elif at_end == 0 and not late:
                state, rtime, rdt = '부하 종료 시 해소', 0.0, tl.dt(last_zero, pt)
            else:
                state, rtime, rdt = '부하 종료 후 해소', max((last_zero - tl.dur) / 1_000_000, 0.0), tl.dt(last_zero, pt)
            ctx.inflight[(pt, t)] = {'max': mx, 'final': cur, 'neg': neg, 'n': len(pairs)}
            has = bool(pairs)
            rows24.append([run_id, pt, t, mx if has else None, at_end if has else None, cur if has else None, rdt, rtime, state])
    T['미완료 요청 및 해소'] = (['실행 ID', '측정 지점', '요청 유형', '최대 미완료 수(건)', '부하 발생 종료 시 미완료 요청 수(건)', '관측 종료 시 미완료 요청 수(건)', '미완료 요청 해소 시각', '부하 발생 종료 후 해소 시간(초)', '해소 상태'], rows24)

    # ---- 내부 처리 시간
    rows81, rows82, rows25 = [], [], []
    for seg in SEGS_LOAD:
        for t in TYPES:
            pop = A.pop(t, seg, PT_S)
            cols = [[r.d_pre for r in pop], [r.d_acq for r in pop], [r.d_hold for r in pop], [r.d_post for r in pop], [r.d_total for r in pop]]
            for name, vals in zip(PROC + [PROC_TOTAL], cols):
                st = stat9(vals)
                rows81.append([run_id, seg, t, name] + st)
                rows25.append([run_id, seg, t, name, st[0], st[2], st[5], st[6], st[7], 'ms'])
            full = [r for r in pop if None not in (r.d_pre, r.d_acq, r.d_hold, r.d_post)]
            if full:
                avg = [sum(getattr(r, f) for r in full) / len(full) for f in ('d_pre', 'd_acq', 'd_hold', 'd_post')]
                tot = [r.d_total for r in full if r.d_total is not None]
                rows82.append([run_id, seg, t, len(full)] + avg + [sum(tot) / len(tot) if tot else None, sum(avg)])
            else:
                rows82.append([run_id, seg, t, 0] + [None] * 6)
            if ctx.has_sql:
                with_sql = [r for r in pop if r.sql_status == '대응']
                for name, vals, unit in (('요청당 SQL 실행 건수', [float(r.sql_n) for r in with_sql], '건'),
                                         ('요청당 SQL 수행 시간 합계', [float(r.sql_ms) for r in with_sql], 'ms')):
                    st = stat9(vals)
                    rows25.append([run_id, seg, t, name, st[0], st[2], st[5], st[6], st[7], unit])
    T['처리 구간별 시간 통계'] = (['실행 ID', '측정 구간', '요청 유형', '처리 구간명'] + stat_h(), rows81)
    T['평균 처리 시간 구성'] = (['실행 ID', '측정 구간', '요청 유형', '네 구간 모두 유효한 요청 수(건)', '평균 잠금 획득 시도 전 처리 시간(ms)', '평균 잠금 대기 시간(ms)',
                   '평균 잠금 보유 시간(ms)', '평균 잠금 해제 후 처리 시간(ms)', '평균 서버 처리 시간(ms)', '네 구간 평균 합계(ms)'], rows82)
    T['내부 처리 및 SQL'] = (['실행 ID', '측정 구간', '요청 유형', '처리 구간 또는 지표명', '표본 수', '평균', 'P95', 'P99', '최댓값', '단위'], rows25)

    # ---- 요청별 측정결과
    order = {TYPE_ACCEPT: 0, TYPE_PAY: 1}
    reqs_sorted = sorted(reqs, key=lambda r: (order.get(r.rtype, 2), r.c_s if r.c_s is not None else (r.s_r if r.s_r is not None else 0), r.key))
    ctx.reqs_sorted = reqs_sorted

    def yn(r, flag):
        return ('예' if flag else '아니오') if r.has_srv else '미확인'

    def srv_res(r):
        return r.s_result

    rows = []
    for r in reqs_sorted:
        errs = []
        if r.err_c:
            errs.append('클라이언트: ' + ', '.join(r.err_c))
        if r.err_s:
            errs.append('서버: ' + ', '.join(r.err_s))
        rows.append([
            r.run_id, r.req_id, r.rtype, r.product_id, r.biz_id, r.offer_id, r.alloc_no, r.order_id, r.rsv_id,
            r.label, r.url, r.thread,
            us_to_dt(r.c_start_us), us_to_dt(r.c_end_us), sec(r.c_s), sec(r.c_e),
            us_to_dt(r.recv_us), us_to_dt(r.lockreq_us), us_to_dt(r.lockacq_us), us_to_dt(r.lockrel_us), us_to_dt(r.resp_us), us_to_dt(r.commit_us), us_to_dt(r.rollback_us), sec(r.s_r),
            tl.segment(r.c_s), tl.segment(r.c_e), tl.segment(r.s_r), tl.segment(r.s_p),
            r.c_code, r.c_success if r.has_jtl else None, r.c_msg, r.c_fail_msg, r.c_err,
            r.s_code, r.s_err,
            r.c_result, srv_res(r), '; '.join(errs) if errs else None,
            float(r.elapsed_ms) if r.elapsed_ms is not None else None, r.d_total,
            float(r.idle_ms) if r.idle_ms is not None else None, float(r.latency_ms) if r.latency_ms is not None else None,
            float(r.connect_ms) if r.connect_ms is not None else None,
            r.d_pre, r.d_acq, r.d_hold, r.d_post,
            r.sql_n, r.sql_ms, r.sql_cn, r.sql_cms, r.sql_rn, r.sql_rms, r.sql_status,
            yn(r, r.commit), yn(r, r.rollback), r.biz, r.log_check, r.db_check,
            r.match, r.missing, r.dup, r.id_mismatch,
            f'{r.jtl_file} {r.jtl_line}행' if r.has_jtl else None, f'{r.s_file} {r.s_loc}' if r.has_srv else None])
    T['요청별 측정결과'] = (['실행 ID', '요청 ID', '요청 유형', '상품 ID', '업무 요청 ID', '제안 ID', '배정 번호', '주문 ID', '예약 ID',
                   'JMeter label', 'URL', 'threadName',
                   '요청 시작 시각', '요청 종료 시각', '요청 시작 경과 시간(초; 부하 시작 기준)', '요청 종료 경과 시간(초; 부하 시작 기준)',
                   '요청 수신 시각', '잠금요구 시각', '잠금획득 시각', '잠금해제 시각', '요청응답 시각', '커밋 시각', '롤백 시각', '서버 수신 경과 시간(초; 부하 시작 기준)',
                   '클라이언트 시작 구간', '클라이언트 종료 구간', '서버 수신 구간', '서버 응답 구간',
                   '클라이언트 HTTP 상태 코드', 'JMeter 성공 여부', '응답 메시지', '응답 검증 실패 메시지', '클라이언트 업무 오류 코드',
                   '서버 HTTP 상태 코드', '서버 업무 오류 코드',
                   '클라이언트 응답 결과', '서버 응답 결과', '오류 유형',
                   '클라이언트 응답 시간(ms)', '서버 처리 시간(ms)', 'JTL IdleTime(ms)', 'JTL Latency(ms)', 'JTL Connect(ms)',
                   '잠금 획득 시도 전 처리 시간(ms)', '잠금 대기 시간(ms)', '잠금 보유 시간(ms)', '잠금 해제 후 처리 시간(ms)',
                   'statement 건수', 'statement 수행 시간 합계(ms)', 'JDBC commit 건수', 'JDBC commit 수행 시간 합계(ms)', 'JDBC rollback 건수',
                   'JDBC rollback 수행 시간 합계(ms)', 'SQL 자료 대응 상태',
                   '커밋 여부', '롤백 여부', '업무 성공·실패·미확인', '로그 기반 정합성 결과', 'DB 상태 검증 결과',
                   'JTL·서버 로그 대응 여부', '단계 누락', '중복', '식별자 불일치', 'JTL 원본 행', '서버 로그 원본 위치'], rows)

    # ---- 요청 및 처리량 시계열
    h04 = (['실행 ID', '측정 구간', '요청 유형'] + INFO_H + ['측정 지점',
           '요청 발생 수(건)', '요청 종료 수(건)', '정상 종료 수(건)', '실패 종료 수(건)', '결과 확인 불가 종료 수(건)',
           '서버 요청 수신 수(건)', '서버 요청 완료 수(건)', '정상 응답 수(건)', '비정상 응답 수(건)', '결과 확인 불가 응답 수(건)',
           '커밋 완료 확인 수(건)', '업무 성공 확인 수(건)'])
    # 04의 요청 및 처리량 시계열은 1초 간격으로 집계한다. 1초 집계라 처리량(건수 ÷ 1초)이 건수와 같으므로 처리량 열은 두지 않는다.
    for step_s, k04 in ((1, '요청 및 처리량 시계열(1초 집계)'),):
        bins = tl.bins(step_s * 1_000_000)
        r04 = []
        for t in TYPES:
            for pt in (PT_C, PT_S):
                for a, b in bins:
                    c = A.counts(t, a, b)
                    head = [run_id, tl.segment(a), t]
                    if pt == PT_C:
                        r04.append(head + tl.info(a, b, pt) + [pt, c['c_start'], c['c_end'], c['c_ok'], c['c_fail'], c['c_unk']] + [None] * 7)
                    else:
                        r04.append(head + tl.info(a, b, pt) + [pt] + [None] * 5 + [c['s_recv'], c['s_resp'], c['s_ok'], c['s_bad'], c['s_unk'],
                                   c['commit'], c['biz_ok']])
        T[k04] = (h04, r04)
    rows = []
    for seg in SEGS_LOAD:
        a, b = tl.bounds(seg)
        for t in TYPES:
            n, conf = A.recv_confirm(t, a, b)
            rows.append([run_id, seg, t, n, conf, n - conf, ratio(conf, n, 100.0)])
    T['서버 수신 확인'] = (['실행 ID', '측정 구간', '요청 유형', 'JTL 시작 요청 수(건)', '수신 확인 수(건)', '수신 미확인 수(건)', '서버 수신 확인 비율(%)'], rows)

    # 05의 「응답 시간 시계열」과 06의 「응답률·오류율 시계열」은 1초 간격으로 집계한다.
    bins1 = tl.bins(1_000_000)
    # ---- 응답 시간 시계열(시작·수신 시각 기준)
    # 시간 구간마다 한 행이고, 요청 결과(RT_SERIES_RES 순서)마다 표본 수·Mean·P95·Max 네 열을 둔다. 첫 열 묶음이 RES_ALL이다.
    rows = []
    for pt in (PT_C, PT_S):
        for t in TYPES:
            base = [(r.c_s if pt == PT_C else r.s_r, r) for r in A.by_type[t]]
            base = sorted([(x, r) for x, r in base if x is not None], key=lambda z: z[0])
            per_res = []
            for res in RT_SERIES_RES:
                if res == RES_ALL:
                    sel = base
                else:
                    want = R_OK if res == RES_OK else R_FAIL
                    sel = [(x, r) for x, r in base if A.result(r, pt) == want]
                per_res.append(([x for x, _ in sel], sel))
            for a, b in bins1:
                row = [run_id, tl.segment(a), t] + tl.info(a, b, pt) + [pt]
                for xs, sel in per_res:
                    lo, hi = bisect.bisect_left(xs, a), bisect.bisect_left(xs, b)
                    st = stat9([A.rt(r, pt) for _, r in sel[lo:hi]])
                    row += [st[0], st[2], st[5], st[7]]
                rows.append(row)
    T['응답 시간 시계열'] = (['실행 ID', '측정 구간', '요청 유형'] + INFO_H + ['측정 지점'] + RT_SERIES_STATS * len(RT_SERIES_RES), rows)

    # ---- 응답 결과 요약, 오류 유형·코드별, 오류 상세
    rows61 = []
    err_cell, err_codes = {}, defaultdict(list)    # (요청 유형, 측정 구간, 측정 지점)별 오류 유형 건수와, 요청 유형별 코드별 행

    def srv_tx_result(r):
        """서버 로그에 기록된 이 요청의 거래 확정 단계. 서버 로그가 없으면 「서버 로그 없음」, 확정 단계 로그가 없으면 「(없음)」이다."""
        if not r.has_srv:
            return '서버 로그 없음'
        return '커밋완료' if r.commit else ('롤백완료' if r.rollback else ('확정여부미확인' if r.tx_unknown else '(없음)'))

    for seg in SEGS_LOAD:
        for t in TYPES:
            for pt in (PT_C, PT_S):
                ended = [r for r in A.pop(t, seg, pt) if A.ended(r, pt)]
                ok = sum(1 for r in ended if A.result(r, pt) == R_OK)
                fail = sum(1 for r in ended if A.result(r, pt) == R_FAIL)
                rows61.append([run_id, seg, t, pt, len(ended), ok, fail, len(ended) - ok - fail, ratio(ok, len(ended), 100.0), ratio(fail, len(ended), 100.0)])
                counts = {}
                for et in ERR_TYPES:
                    hit = [r for r in ended if et in (r.err_c if pt == PT_C else r.err_s)]
                    counts[et] = len(hit)
                    # 코드별 건수 표에 서버의 HTTP 상태 코드와 서버 처리 결과(커밋완료·롤백완료·확정여부미확인)를 함께 둔다
                    combos = Counter(((r.c_code, r.c_err) if pt == PT_C else (r.s_code, r.s_err)) + (r.s_code, srv_tx_result(r)) for r in hit)
                    for (code, err, s_code, s_tx), n in sorted(combos.items(), key=lambda z: tuple(str(x) for x in z[0])):
                        err_codes[t].append([seg, pt, et, code or '(없음)', err or '(없음)', s_code or '(없음)', s_tx, n, len(ended), ratio(n, len(ended), 100.0)])
                err_cell[(t, seg, pt)] = (len(ended), counts)
    # 오류 유형 표: 오류 유형마다 한 행. 열은 측정 구간·측정 지점마다 발생 건수와 비율이고, 마지막 행은 비율의 분모인 전체 종료·응답 수다.
    ctx.err_tables = {}
    for t in TYPES:
        cells = [err_cell[(t, seg, pt)] for seg in SEGS_LOAD for pt in (PT_C, PT_S)]
        pivot = [[et] + [v for den, counts in cells for v in (counts[et], ratio(counts[et], den, 100.0))] for et in ERR_TYPES]
        pivot.append(['전체 종료·응답 수(건)'] + [v for den, _ in cells for v in (den, None)])
        ctx.err_tables[t] = (pivot, err_codes[t])
    T['응답 결과 요약'] = (['실행 ID', '측정 구간', '요청 유형', '측정 지점', '전체 종료·응답 수(분모)(건)', '정상 수(건)', '실패 수(건)', '결과 확인 불가 수(건)', '정상 응답률(%)', '오류율(%)'], rows61)
    rows = []
    for t in TYPES:
        m = A.M[t]
        for pt in (PT_C, PT_S):
            k = ('c_end', 'c_ok', 'c_fail', 'c_unk') if pt == PT_C else ('s_resp', 's_ok', 's_bad', 's_unk')
            for a, b in bins1:
                n, ok, fail, unk = (count_in(m[x], a, b) for x in k)
                rows.append([run_id, tl.segment(a), t] + tl.info(a, b, pt) + [pt, n, ok, fail, unk, ratio(ok, n, 100.0), ratio(fail, n, 100.0)])
    T['응답률·오류율 시계열'] = (['실행 ID', '측정 구간', '요청 유형'] + INFO_H + ['측정 지점', '전체 종료·응답 수(건)', '정상 수(건)', '실패 수(건)', '결과 확인 불가 수(건)', '정상 응답률(%)', '오류율(%)'], rows)
    rows = []
    for r in reqs_sorted:
        for pt, errs in ((PT_C, r.err_c), (PT_S, r.err_s)):
            if errs:
                et = ', '.join(errs)    # 요청 1건당 1행: 오류 유형이 여러 개면 한 칸에 함께 적는다
                c = pt == PT_C
                rows.append([r.run_id, r.req_id, r.rtype, r.product_id, us_to_dt(r.c_start_us), us_to_dt(r.c_end_us), us_to_dt(r.recv_us), us_to_dt(r.resp_us),
                             tl.segment(r.c_s if c else r.s_r), pt, et, r.c_code if c else r.s_code, r.c_err if c else r.s_err, r.c_success if r.has_jtl else None,
                             r.c_msg, r.c_fail_msg, A.rt(r, pt), yn(r, r.commit), yn(r, r.rollback),
                             r.jtl_file if c else r.s_file, f'{r.jtl_line}행' if c else r.s_loc, r.match])
    T['오류 상세'] = (['실행 ID', '요청 ID', '요청 유형', '상품 ID', '요청 시작 시각', '요청 종료 시각', '서버 수신 시각', '서버 응답 시각', '측정 구간', '측정 지점',
                   '오류 유형', 'HTTP 상태 코드', '업무 오류 코드', 'JMeter 성공 여부', '오류 메시지', '검증 실패 메시지', '응답 시간(ms)', '거래 커밋 여부',
                   '거래 롤백 여부'] + TRACE_H, rows)

    # ---- 지연·미완료 요청(07): 요약, 시계열, 상세
    def delay_classes(r):
        out = []
        if r.has_jtl and r.c_result == R_OK and r.elapsed_ms is not None and r.elapsed_ms > DELAY_LIMIT_MS:
            out.append(DL_SLOW)
        if ctx.has_web:
            if '요청수신' in r.steps and not r.has_jtl:
                out.append(DL_NO_JTL)
            if r.has_jtl and '요청수신' not in r.steps:
                out.append(DL_NO_RECV)
            if '요청수신' in r.steps and '요청응답' not in r.steps:
                out.append(DL_NO_RESP)
            if r.has_srv and not r.commit and not r.rollback:
                out.append(DL_NO_TX)
        return out

    def delay_el(r):
        """측정 구간과 시간 구간을 정하는 기준 시각: 요청 시작 시각, JTL 기록이 없으면 서버 요청 수신 시각."""
        return r.c_s if r.c_s is not None else r.s_r

    delay_of = {r.key: delay_classes(r) for r in reqs}
    delay_ok = lambda d: ctx.has_web or d not in DELAY_NEED_WEB    # 판정할 수 없는 분류는 미산출(빈칸)로 둔다
    # 요약 표: 분류마다 한 행. 열은 측정 구간마다 발생 건수와 비율이고, 마지막 행은 비율의 분모인 전체 요청 수다.
    ctx.delay_tables = {}
    for t in TYPES:
        cells = []
        for seg in SEGS_LOAD:
            pop = [r for r in A.by_type[t] if tl.in_seg(delay_el(r), seg)]
            cells.append((len(pop), Counter(d for r in pop for d in delay_of[r.key])))
        pivot = []
        for d in DELAY_TYPES:
            row = [d]
            for den, counts in cells:
                row += [counts[d], ratio(counts[d], den, 100.0)] if delay_ok(d) else [None, None]
            pivot.append(row)
        pivot.append(['전체 요청 수(건)'] + [v for den, _ in cells for v in (den, None)])
        ctx.delay_tables[t] = pivot
    rows = []
    for t in TYPES:
        marks = {d: sorted(delay_el(r) for r in A.by_type[t] if d in delay_of[r.key] and delay_el(r) is not None) for d in DELAY_TYPES}
        for a, b in bins1:
            rows.append([run_id, tl.segment(a), t] + tl.info(a, b, PT_C) + [count_in(marks[d], a, b) if delay_ok(d) else None for d in DELAY_TYPES])
    T['지연·미완료 요청 시계열(1초 집계)'] = (['실행 ID', '측정 구간', '요청 유형'] + INFO_H + [f'{d}(건)' for d in DELAY_TYPES], rows)
    rows = []
    for r in reqs_sorted:
        if not delay_of[r.key]:
            continue
        over = r.elapsed_ms - DELAY_LIMIT_MS if r.elapsed_ms is not None and r.elapsed_ms > DELAY_LIMIT_MS else None
        rows.append([r.run_id, r.req_id, r.rtype, r.product_id, ', '.join(delay_of[r.key]), us_to_dt(r.c_start_us), us_to_dt(r.c_end_us),
                     A.rt(r, PT_C), float(over) if over is not None else None, us_to_dt(r.recv_us), us_to_dt(r.resp_us), r.d_total,
                     next((s for s in reversed(REQUIRED_STEPS) if s in r.steps), None), yn(r, r.commit)])
    T['지연·미완료 요청 상세'] = (['실행 ID', '요청 ID', '요청 유형', '상품 ID', '분류', '요청 시작 시각', '요청 종료 시각', '클라이언트 응답 시간(ms)', '기준 시간 초과분(ms)',
                        '서버 수신 시각', '서버 응답 시각', '서버 처리 시간(ms)', '마지막으로 기록된 처리 단계', '커밋 여부'], rows)

    # ---- 상품별 잠금 통계
    # 「상품별 잠금 통계」는 가격 제안 수락과 등록 가격 결제의 표만 만들고(「수락+결제 합계」 표는 만들지 않는다), 표준편차 열을 두지 않는다.
    # 요청 1건당 1행인 잠금 시간 표는 10에 두지 않는다. 요청별 잠금 대기 시간과 잠금 보유 시간은 03의 「요청별 측정결과」 표에 있고, 잠금 그래프도 그 표를 원본으로 쓴다.
    rows = []
    for seg in SEGS_LOAD:
        pop_all = A.pop(TYPE_ALL, seg, PT_S)
        by_prod = defaultdict(list)
        for r in pop_all:
            by_prod[r.product_id or '(상품 ID 없음)'].append(r)
        for pid in sorted(by_prod, key=lambda x: (len(x), x)):
            rs = by_prod[pid]
            groups = [(t, [r for r in rs if r.rtype == t]) for t in (TYPE_ACCEPT, TYPE_PAY)]
            for t, g in groups:
                if g:
                    rows.append([run_id, seg, t, pid, len(g)] + stat9([r.d_acq for r in g])[:-1] + stat9([r.d_hold for r in g])[:-1])
    T['상품별 잠금 통계'] = (['실행 ID', '측정 구간', '요청 유형', '상품 ID', '요청 수(건)'] + stat_h('잠금 대기 시간 ')[:-1] + stat_h('잠금 보유 시간 ')[:-1], rows)

    # ---- 검증 요약, 상품·회원 단위 검증 상세, 요청 단위 불일치·미확인 상세
    # 11에는 DB 상태 검증만 둔다. 로그 기반 검증의 대조 행은 웹 애플리케이션 로그 정리 Excel의 2_단계별기댓값과실제값에 있으므로 싣지 않는다.
    # 요청별 검증 결과(로그 기반 정합성 결과, DB 상태 검증 결과)와 커밋·롤백, 업무 결과는 03의 「요청별 측정결과」 표에 있다.
    # 측정 뒤 DB 상태 조회 자료가 없으면 세 표를 만들지 않는다(시트에는 「미산출: 입력 자료 없음」으로 나온다).
    if ctx.has_db_after:
        vrows = [v for v in ctx.verify_rows if v['basis'] == 'DB']
        # 대조 행(v['row'])의 열 순서: 실행 ID, 요청 ID, 검증 대상 유형, 대상 ID, 검증 항목, 측정 전 값, 기대값, 실제값, 차이, 검증 결과, 근거 구분, 입력 파일명, 위치, 대응 상태
        head = ['실행 ID', '요청 ID', '검증 대상 유형', '대상 ID', '검증 항목', '측정 전 값', '기대값', '실제값', '차이', '검증 결과']
        # 11의 두 상세 표에는 원본 추적 열 가운데 입력 파일명과 위치만 두고, 「대응 상태」 열은 두지 않는다.
        trace_h = TRACE_H[:2]
        # 상품·회원 단위 대조는 전부 싣는다. 요청 ID가 없으므로 요청 ID 열을 두지 않는다.
        T['상품·회원 단위 검증 상세'] = ([h for h in head if h != '요청 ID'] + trace_h,
                                [v['row'][:1] + v['row'][2:10] + v['row'][11:13] for v in vrows if v['req'] is None])
        # 요청 단위 대조는 검증 결과가 불일치이거나 미확인인 것만 싣는다.
        T['요청 단위 불일치·미확인 상세'] = (head + trace_h, [v['row'][:10] + v['row'][11:13] for v in vrows if v['req'] is not None and v['res'] != V_OK])
        # 검증 요약: 요청 유형, 검증 대상 유형, 검증 항목마다 대조 건수를 집계한다. 측정 구간으로 나누지 않는다.
        acc = defaultdict(lambda: [0, 0, 0])
        items = []
        for v in vrows:
            t = v['rtype'] if v['rtype'] in (TYPE_ACCEPT, TYPE_PAY) else TYPE_COMMON
            k = (t, v['row'][2], v['item'])
            if k not in acc:
                items.append(k)
            acc[k][{V_OK: 0, V_BAD: 1, V_UNK: 2}[v['res']]] += 1
        typ_o = {TYPE_ACCEPT: 0, TYPE_PAY: 1, TYPE_COMMON: 2}
        seen = {k: i for i, k in enumerate(items)}
        items.sort(key=lambda k: (typ_o[k[0]], seen[k]))
        T['검증 요약'] = (['요청 유형', '검증 대상 유형', '검증 항목', '확인 대상 수(건)', '일치 수(건)', '불일치 수(건)', '미확인 수(건)'],
                      [[k[0], k[1], k[2], sum(acc[k])] + acc[k] for k in items])

    # ---- 09_접수순번과획득순번의 표 다섯 개와, 02 「정합성·데이터 검증」 표에 넣을 접수순번·획득순번 검사
    build_sequence_tables(ctx, T)
    return T


# ----------------------------------------------------------------------------------------------------------------------
# 09_접수순번과획득순번: 접수 순서와 락 획득 순서, 접수 순서대로 처리했을 때의 예상 결과와 실제 결과
# ----------------------------------------------------------------------------------------------------------------------
EXP_OK, EXP_SHORT = '거래 성립', '수량 부족'                       # 접수 순서대로 처리했을 때의 예상 결과
ACT_OK, ACT_REJ, ACT_UNK = '거래 성립', '거절', '미확인'            # 실제 결과(업무 결과로 정한다)
J_LOSS, J_GAIN, J_SAME, J_EXCL = '기회 상실', '기회 획득', '예상 결과와 같음', '집계 제외'
# 수량 부족으로 거절할 때의 업무 오류 코드. 가격 제안 수락은 RESERVATION_QUANTITY_EXCEEDED, 등록 가격 결제는 PRODUCT_RESERVED 또는 INSUFFICIENT_STOCK
SHORTAGE_CODES = {'RESERVATION_QUANTITY_EXCEEDED', 'PRODUCT_RESERVED', 'INSUFFICIENT_STOCK'}
SEQ_CHECK = '접수순번·획득순번: '      # 02 「정합성·데이터 검증」 표의 검사 항목 이름 앞부분


class CountTree:
    """1부터 n까지의 위치에 건수를 더하고, 1부터 i까지의 건수 합을 구한다(추월당한 횟수와 추월한 횟수를 요청 수에 비례하는 시간 안에 구하기 위해 쓴다)."""

    def __init__(self, n):
        self.n, self.t = n, [0] * (n + 1)

    def add(self, i):
        while i <= self.n:
            self.t[i] += 1
            i += i & -i

    def total(self, i):
        s = 0
        while i > 0:
            s += self.t[i]
            i -= i & -i
        return s


def prefix_sums(values):
    out, s = [], 0
    for v in values:
        s += v
        out.append(s)
    return out


def build_sequence_tables(ctx, T):
    """접수순번로그와 획득순번로그로 요청별 접수 순서와 거래 결과, 요청 유형별 집계, 1초 시계열을 만들고 기록 상태 검사 7개를 val에 남긴다.

    - 추월당한 횟수: 같은 상품에서 이 요청보다 접수순번이 크면서 획득순번이 작은 요청 수
    - 추월한 횟수: 같은 상품에서 이 요청보다 접수순번이 작으면서 획득순번이 큰 요청 수
    - 접수 시점의 거래 가능 수량: 측정 전 거래 가능 수량 − 이 요청의 접수순번로그보다 먼저 기록된 커밋완료 거래의 수량
      + 측정 전 DB 조회 시각 뒤 이 요청의 접수 시각까지 만료된 예약의 수량
    - 예상 결과: 먼저 접수되었지만 거래 처리(커밋·롤백)가 끝나지 않은 요청 수가 접수 시점의 거래 가능 수량보다 적으면 거래 성립, 아니면 수량 부족
    nanoTime은 같은 서버 프로세스에서 기록한 값끼리만 비교한다. 한 실행의 측정 요청은 같은 서버 프로세스에서 처리된다고 보고 상품별로 비교한다."""
    reqs, tl, run_id, val = ctx.reqs, ctx.tl, ctx.run_id, ctx.val
    db_before, db_after = ctx.db_before or {}, ctx.db_after or {}

    # 측정 전 거래 가능 수량(측정 전 DB 조회의 상품별 수량 대조)과 측정 전 DB 조회 시각
    avail0 = {norm(x.get('PRODUCT_ID')): to_num(x.get('AVAILABLE_BY_VALID_RSV')) for x in (db_before.get('상품별수량대조') or [])}
    before_rows = db_before.get('조회시각') or []
    before_us = parse_iso_us(before_rows[0].get('DB_NOW_UTC'), timezone.utc) if before_rows else None
    # 예약 만료: 측정 전 조회 시각 뒤에 만료되는 예약은 만료 시각에 그 수량만큼 거래 가능 수량을 늘린다
    expiry = defaultdict(list)    # 상품 ID -> [(만료 시각 us, 수량)]
    seen_rsv = set()
    for x in (db_after.get('예약') or []) + (db_before.get('예약') or []):
        rsv_id = norm(x.get('RESERVATION_ID'))
        if rsv_id in seen_rsv:
            continue
        seen_rsv.add(rsv_id)
        exp_us = parse_iso_us(x.get('EXPIRES_AT'), timezone.utc)
        if exp_us is None or before_us is None or exp_us <= before_us:
            continue
        expiry[norm(x.get('PRODUCT_ID'))].append((exp_us, to_num(x.get('QUANTITY')) or 0))

    # 요청별 기록: 접수순번로그나 획득순번로그가 있는 요청만 대상이다
    recs = []
    for r in reqs:
        rc, aq = r.steps.get('접수순번로그'), r.steps.get('획득순번로그')
        if rc is None and aq is None:
            continue
        f_rc, f_aq = (rc['f'] if rc else {}), (aq['f'] if aq else {})
        if r.commit:
            end_n = r.nano('커밋완료')
        elif r.rollback:
            end_n = r.nano('롤백완료')
        else:
            end_n = r.nano('확정여부미확인')
        if r.rtype == TYPE_ACCEPT:
            qty, judged = to_num(r.sf('예약저장처리완료', '예약수량')), to_num(r.sf('수량판단', '예약가능수량'))
        else:
            qty, judged = to_num(r.sf('주문저장처리완료', '주문수량')), to_num(r.sf('구매가능수량판단', '구매가능수량'))
        actual = ACT_OK if r.biz == B_OK else (ACT_REJ if r.biz == B_FAIL else ACT_UNK)
        recs.append({'r': r, 'pid': norm(f_rc.get('상품ID')) or norm(f_aq.get('상품ID')) or r.product_id,
                     'rcv_seq': to_int(f_rc.get('접수순번')), 'acq_seq': to_int(f_aq.get('획득순번')), 'acq_rcv_seq': to_int(f_aq.get('접수순번')),
                     'rcv_n': rc['n'] if rc else None, 'acq_n': aq['n'] if aq else None, 'rcv_t': rc['t'] if rc else None,
                     'mode': norm(f_rc.get('잠금모드')), 'rcv_line': rc['line'] if rc else None, 'acq_line': aq['line'] if aq else None,
                     'end_n': end_n, 'commit_n': r.nano('커밋완료') if r.commit else None, 'qty': qty if qty is not None else 1,
                     'judged': judged, 'actual': actual,
                     'code': (r.sf('롤백완료', '실패사유') or r.s_err) if actual == ACT_REJ else None,
                     'overtaken': None, 'overtook': None, 'avail': None, 'ahead': None, 'expect': None, 'judge': None})

    by_pid = defaultdict(list)
    for x in recs:
        by_pid[x['pid']].append(x)
    for pid, xs in by_pid.items():
        # 추월당한 횟수: 접수순번이 큰 요청부터 차례로 보면서, 이미 본 요청(접수순번이 더 큰 요청) 가운데 획득순번이 더 작은 요청 수를 센다
        both = [x for x in xs if x['rcv_seq'] is not None and x['acq_seq'] is not None and x['acq_seq'] >= 1]
        if both:
            tree = CountTree(max(x['acq_seq'] for x in both))
            for x in sorted(both, key=lambda z: -z['rcv_seq']):
                x['overtaken'] = tree.total(x['acq_seq'] - 1)
                tree.add(x['acq_seq'])
            # 추월한 횟수: 접수순번이 작은 요청부터 차례로 보면서, 이미 본 요청(접수순번이 더 작은 요청) 가운데 획득순번이 더 큰 요청 수를 센다
            tree = CountTree(max(x['acq_seq'] for x in both))
            for i, x in enumerate(sorted(both, key=lambda z: z['rcv_seq'])):
                x['overtook'] = i - tree.total(x['acq_seq'])
                tree.add(x['acq_seq'])
        # 접수 시점의 거래 가능 수량과, 먼저 접수되었지만 거래 처리가 끝나지 않은 요청 수
        commits = sorted((x['commit_n'], x['qty']) for x in xs if x['commit_n'] is not None)
        c_n, c_sum = [c[0] for c in commits], prefix_sums(c[1] for c in commits)
        exps = sorted(expiry.get(pid, []))
        e_t, e_sum = [e[0] for e in exps], prefix_sums(e[1] for e in exps)
        a0 = avail0.get(pid)
        ordered = sorted((x for x in xs if x['rcv_seq'] is not None and x['rcv_n'] is not None), key=lambda z: z['rcv_seq'])
        ends = []    # 앞서 접수된 요청의 거래 처리 종료 nanoTime(정렬 상태 유지)
        for i, x in enumerate(ordered):
            x['ahead'] = i - bisect.bisect_left(ends, x['rcv_n'])
            if x['end_n'] is not None:
                bisect.insort(ends, x['end_n'])
            if a0 is not None:
                k = bisect.bisect_left(c_n, x['rcv_n'])
                j = bisect.bisect_right(e_t, x['rcv_t']) if x['rcv_t'] is not None else 0
                x['avail'] = a0 - (c_sum[k - 1] if k else 0) + (e_sum[j - 1] if j else 0)
                x['expect'] = EXP_OK if x['ahead'] < x['avail'] else EXP_SHORT
        # 판정
        for x in xs:
            if x['rcv_seq'] is None or x['acq_seq'] is None:
                x['judge'] = f'{J_EXCL}: 순번 로그 누락'
            elif x['actual'] == ACT_UNK:
                x['judge'] = f'{J_EXCL}: 결과 미확인'
            elif x['expect'] is None:
                x['judge'] = f'{J_EXCL}: 측정 전 거래 가능 수량 없음'
            elif x['actual'] == ACT_REJ and (x['code'] or '') not in SHORTAGE_CODES:
                x['judge'] = f'{J_EXCL}: 수량 부족 외 거절'
            elif x['expect'] == EXP_OK and x['actual'] == ACT_REJ:
                x['judge'] = J_LOSS
            elif x['expect'] == EXP_SHORT and x['actual'] == ACT_OK:
                x['judge'] = J_GAIN
            else:
                x['judge'] = J_SAME

    # ---- 10초 단위 접수순번과 획득순번이 다른 요청 집계. 접수순번로그를 기록한 시각(서버 시계)이 속한 10초 구간에 넣고, 마지막 행에 전체 합계를 둔다
    seq_recs = [(tl.el(x['rcv_t'], PT_S), x) for x in recs if x['rcv_seq'] is not None and x['rcv_t'] is not None]
    if seq_recs:
        def seq_row(label, xs):
            diff = sum(1 for x in xs if x['acq_seq'] is not None and x['acq_seq'] != x['rcv_seq'])
            return [label, len(xs), diff, diff * 100 / len(xs) if xs else None,
                    sum(1 for x in xs if (x['overtaken'] or 0) >= 1), sum(1 for x in xs if (x['overtook'] or 0) >= 1)]
        step = 10_000_000
        a = min(0, min(e for e, _ in seq_recs) // step * step)
        last = max(tl.dur, max(e for e, _ in seq_recs) + 1)
        rows = []
        while a < last:
            rows.append(seq_row(f'{a // 1_000_000}~{(a + step) // 1_000_000}초', [x for e, x in seq_recs if a <= e < a + step]))
            a += step
        rows.append(seq_row('전체', [x for _, x in seq_recs]))
        T['10초 단위 접수순번과 획득순번이 다른 요청 집계'] = (['접수 시각 구간', '접수된 요청 수', '순번이 다른 요청 수', '순번이 다른 요청 비율(%)', '추월당한 요청 수', '추월한 요청 수'], rows)

    # ---- 추월 유형별 요청 집계. 추월한 요청과 추월당한 요청의 쌍을 접수 시각과 앞 요청의 락 해제 시각으로 구분한다
    if seq_recs:
        near, after, etc = ('거의 동시에 접수된 두 요청의 순서가 바뀐 경우', '락 해제 직후 새 요청이 대기 중인 요청들을 추월한 경우', '위 두 유형에 해당하지 않는 경우')
        pairs = {near: [], after: [], etc: []}    # 유형 -> [(추월한 요청, 추월당한 요청, 접수 시각 차이 ns)]
        for xs in by_pid.values():
            both = [x for x in xs if x['rcv_seq'] is not None and x['acq_seq'] is not None and x['rcv_n'] is not None]
            by_acq = {x['acq_seq']: x for x in both}
            for y in sorted((x for x in both if (x['overtook'] or 0) >= 1), key=lambda z: z['rcv_seq']):
                prev = by_acq.get(y['acq_seq'] - 1)
                rel = prev['r'].nano('잠금해제') if prev else None    # 추월한 요청 바로 앞에서 락을 보유한 요청의 락 해제 시각
                for x in both:
                    if x['rcv_seq'] < y['rcv_seq'] and x['acq_seq'] > y['acq_seq']:
                        gap = abs(y['rcv_n'] - x['rcv_n'])    # 거의 동시에 접수되면 순번을 받은 순서와 nanoTime을 기록한 순서가 다를 수 있어 절댓값으로 구한다
                        kind = after if rel is not None and x['rcv_n'] < rel < y['rcv_n'] else (near if gap <= NEAR_RCV_NS else etc)
                        pairs[kind].append((y, x, gap))

        def type_row(label, ps, detail=True):
            over, under = {id(y): y for y, _, _ in ps}, {id(x): x for _, x, _ in ps}
            diff = sum(1 for z in {**over, **under}.values() if z['rcv_seq'] != z['acq_seq'])
            cnt = Counter(id(y) for y, _, _ in ps)
            ids = [f"{y['r'].req_id}({cnt[k]}건)" for k, y in over.items()]
            gaps = [g / 1e6 for _, _, g in ps]
            return [label, len(over), len(under), diff, diff * 100 / len(seq_recs), min(gaps) if detail and gaps else None, max(gaps) if detail and gaps else None,
                    (', '.join(ids[:20]) + (f' 외 {len(ids) - 20}건' if len(ids) > 20 else '')) if detail and ids else None]
        rows = [type_row(k, pairs[k]) for k in (near, after)] + ([type_row(etc, pairs[etc])] if pairs[etc] else [])
        rows.append(type_row('합계', pairs[near] + pairs[after] + pairs[etc], detail=False))
        T['추월 유형별 요청 집계'] = (['추월 유형', '추월한 요청 수', '추월당한 요청 수', '순번이 다른 요청 수', '순번이 다른 요청 비율(%)',
                              '접수 시각 차이 최솟값(ms)', '접수 시각 차이 최댓값(ms)', '추월한 요청 ID(추월당한 요청 수)'], rows)

    # ---- 표 1: 요청별 접수 순서와 거래 결과
    if recs:
        rows = []
        pkey = lambda z: (len(z['pid'] or ''), z['pid'] or '')
        for x in sorted(recs, key=lambda z: (pkey(z), z['rcv_seq'] if z['rcv_seq'] is not None else float('inf'), z['acq_seq'] or 0)):
            r = x['r']
            rows.append([run_id, r.req_id, r.rtype, x['pid'], x['rcv_seq'], x['acq_seq'], x['overtaken'], x['overtook'], x['avail'], x['ahead'], x['expect'],
                         x['judged'], x['actual'], x['code'], x['judge'], x['rcv_line'], x['acq_line']])
        T['요청별 접수 순서와 거래 결과'] = (['실행 ID', '요청 ID', '요청 유형', '상품 ID', '접수순번', '획득순번', '추월당한 횟수', '추월한 횟수', '접수 시점의 거래 가능 수량',
                                    '접수 시점에 먼저 접수되었지만 거래 처리가 끝나지 않은 요청 수', '접수 순서대로 처리했을 때의 예상 결과',
                                    '락 획득 뒤 서버가 판단한 거래 가능 수량', '실제 결과', '업무 오류 코드', '판정',
                                    '접수순번로그 원본 줄 번호', '획득순번로그 원본 줄 번호'], rows)
        # ---- 표 2: 요청 유형별 추월과 거래 기회 집계
        rows = []
        for t in TYPES:
            xs = [x for x in recs if t == TYPE_ALL or x['r'].rtype == t]
            rows.append([run_id, t, len(xs), sum(1 for x in xs if (x['overtaken'] or 0) >= 1), sum(1 for x in xs if x['judge'] == J_LOSS),
                         sum(1 for x in xs if x['judge'] == J_GAIN), sum(1 for x in xs if x['judge'].startswith(J_EXCL))])
        T['요청 유형별 추월과 거래 기회 집계'] = (['실행 ID', '요청 유형', '요청 수', '추월당한 요청 수', '기회 상실 건수', '기회 획득 건수', '집계에서 제외한 요청 수'], rows)
        # ---- 표 3: 시간대별 추월과 거래 기회 집계(1초 집계). 접수순번로그를 기록한 시각(서버 시계)이 속한 1초 구간에 넣는다
        rows = []
        bins1 = tl.bins(1_000_000)
        for t in TYPES:
            xs = [x for x in recs if (t == TYPE_ALL or x['r'].rtype == t) and x['rcv_t'] is not None]
            marks = [sorted(tl.el(x['rcv_t'], PT_S) for x in xs if cond(x)) for cond in
                     (lambda x: True, lambda x: (x['overtaken'] or 0) >= 1, lambda x: x['judge'] == J_LOSS, lambda x: x['judge'] == J_GAIN)]
            for a, b in bins1:
                info = tl.info(a, b, PT_S)
                rows.append([run_id, t, info[0], info[1], info[3]] + [count_in(m, a, b) for m in marks])
        T['시간대별 추월과 거래 기회 집계(1초 집계)'] = (['실행 ID', '요청 유형', '구간 시작 시각', '구간 종료 시각', '시작 후 경과 시간(초)', '접수된 요청 수',
                                                '추월당한 요청 수', '기회 상실 건수', '기회 획득 건수'], rows)

    # ---- 접수순번·획득순번 기록 상태 검사 7개(02 「정합성·데이터 검증」 표)
    kind, aff = '웹 애플리케이션 로그', '09(해당 요청의 순번과 판정)'
    lock_reqs = [r for r in reqs if '잠금요구' in r.steps]
    miss = [r for r in lock_reqs if '접수순번로그' not in r.steps or '획득순번로그' not in r.steps]
    val.summary(SEQ_CHECK + '접수순번로그와 획득순번로그가 모두 있는 요청', len(lock_reqs), len(lock_reqs) - len(miss), len(miss))
    for r in miss:
        val.detail(SEQ_CHECK + '두 로그 기록', '잠금요구 로그가 있는 요청에 접수순번로그 또는 획득순번로그가 없음', '두 로그 모두 기록',
                   ', '.join(s for s in ('접수순번로그', '획득순번로그') if s not in r.steps) + ' 없음', kind, aff, '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc)
    for label, key in (('접수순번', 'rcv_seq'), ('획득순번', 'acq_seq')):
        total = ok = 0
        for pid, xs in by_pid.items():
            c = Counter(x[key] for x in xs if x[key] is not None)
            if not c:
                continue
            top = max(c)
            low = [k for k in c if k < 1]
            total += max(top, 0) + len(low)
            for k in range(1, top + 1):
                if c.get(k) == 1:
                    ok += 1
                else:
                    val.detail(SEQ_CHECK + f'{label} 연속', '번호 누락' if k not in c else f'같은 번호가 {c[k]}건', '번호마다 1건', c.get(k, 0), kind, aff, '불일치',
                               product_id=pid, loc=f'{label} {k}')
            for k in low:
                val.detail(SEQ_CHECK + f'{label} 연속', '1보다 작은 번호', '1 이상', k, kind, aff, '불일치', product_id=pid)
        val.summary(SEQ_CHECK + f'상품마다 {label}이 1부터 빠짐없이 1씩 증가함', total, ok, total - ok)
    both = [x for x in recs if x['rcv_seq'] is not None and x['acq_seq'] is not None]
    bad = [x for x in both if x['acq_rcv_seq'] != x['rcv_seq']]
    val.summary(SEQ_CHECK + '두 로그에 기록된 접수순번이 같음', len(both), len(both) - len(bad), len(bad))
    for x in bad:
        val.detail(SEQ_CHECK + '접수순번 일치', '획득순번로그의 접수순번이 접수순번로그와 다름', x['rcv_seq'], x['acq_rcv_seq'], kind, aff, '불일치',
                   req_id=x['r'].req_id, product_id=x['pid'], loc=f'chatservice.log {x["acq_line"]}번째 줄' if x['acq_line'] else None)
    total = n_bad = 0
    for pid, xs in by_pid.items():
        seq = sorted((x for x in xs if x['acq_seq'] is not None and x['acq_n'] is not None), key=lambda z: z['acq_seq'])
        total += len(seq)
        for prev, cur in zip(seq, seq[1:]):
            if cur['acq_n'] <= prev['acq_n']:
                n_bad += 1
                val.detail(SEQ_CHECK + '획득순번과 nanoTime 순서', '획득순번이 큰 요청의 nanoTime이 더 작거나 같음', f'획득순번 {prev["acq_seq"]}보다 큰 nanoTime',
                           f'획득순번 {cur["acq_seq"]}의 nanoTime {cur["acq_n"]}', kind, aff, '불일치', req_id=cur['r'].req_id, product_id=pid)
    val.summary(SEQ_CHECK + '획득순번 순서와 획득순번로그의 nanoTime 순서가 같음', total, total - n_bad, n_bad)
    steps4 = ('잠금요구', '접수순번로그', '획득순번로그', '잠금해제')
    n_bad = n_unk = 0
    for r in lock_reqs:
        ns = [r.nano(s) for s in steps4]
        if any(n is None for n in ns):
            n_unk += 1
        elif not (ns[0] <= ns[1] <= ns[2] <= ns[3]):
            n_bad += 1
            val.detail(SEQ_CHECK + '로그 순서', 'nanoTime 순서가 잠금요구 → 접수순번로그 → 획득순번로그 → 잠금해제와 다름', ' ≤ '.join(steps4),
                       ' / '.join(str(n) for n in ns), kind, aff, '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc)
    val.summary(SEQ_CHECK + '잠금요구, 접수순번로그, 획득순번로그, 잠금해제 로그의 nanoTime 순서가 맞음', len(lock_reqs), len(lock_reqs) - n_bad - n_unk, n_bad, n_unk)
    want = norm((ctx.info or {}).get('서버에 적용해야 하는 잠금 모드'))
    with_mode = [x for x in recs if x['rcv_seq'] is not None]
    if want is None:
        val.summary(SEQ_CHECK + '잠금모드가 실행 정보 파일의 「서버에 적용해야 하는 잠금 모드」와 같음', len(with_mode), 0, 0, len(with_mode))
    else:
        bad = [x for x in with_mode if x['mode'] != want]
        val.summary(SEQ_CHECK + '잠금모드가 실행 정보 파일의 「서버에 적용해야 하는 잠금 모드」와 같음', len(with_mode), len(with_mode) - len(bad), len(bad))
        for x in bad:
            val.detail(SEQ_CHECK + '잠금모드', '접수순번로그의 잠금모드가 실행 정보 파일과 다름', want, x['mode'], kind, '09, 10(잠금 모드가 다른 서버의 결과)', '불일치',
                       req_id=x['r'].req_id, product_id=x['pid'])


# ----------------------------------------------------------------------------------------------------------------------
# 데이터 검증(제8장)
# ----------------------------------------------------------------------------------------------------------------------
def validate(ctx, T):
    val, reqs, tl = ctx.val, ctx.reqs, ctx.tl
    A = ctx.agg
    jtl = [r for r in reqs if r.has_jtl]
    srv = [r for r in reqs if r.has_srv]
    # 요청 식별: JTL ↔ 서버 로그
    both = [r for r in reqs if r.has_jtl and r.has_srv]
    for r in reqs:
        if r.match in ('JTL만 있음', '서버 로그만 있음'):
            val.detail('요청 식별: JTL ↔ 서버 로그 대응', r.match, 'JTL과 서버 로그 모두에 기록', r.match, 'JTL, 웹 애플리케이션 로그', '03, 04(「서버 수신 확인」 표)',
                       '불일치' if ctx.has_web else '미확인', req_id=r.req_id, product_id=r.product_id,
                       fname=r.jtl_file if r.has_jtl else r.s_file, loc=f'{r.jtl_line}행' if r.has_jtl else r.s_loc, status=r.match)
    if ctx.has_web:
        val.summary('요청 식별: JTL ↔ 서버 로그 대응', len(reqs), len(both), len(reqs) - len(both))
    else:
        val.summary('요청 식별: JTL ↔ 서버 로그 대응', len(reqs), 0, 0, len(reqs))
    mism = [r for r in reqs if r.id_mismatch]
    for r in mism:
        val.detail('요청 식별: 식별 정보 불일치', r.id_mismatch, 'JTL과 서버 로그의 식별자 일치', r.id_mismatch, 'JTL, 웹 애플리케이션 로그', '03, 10, 11', '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
    val.summary('요청 식별: 식별 정보(요청 유형, 상품·제안·주문·예약 ID) 일치', len(both), len(both) - len(mism), len(mism))
    # 로그 단계
    miss = [r for r in srv if r.missing]
    for r in miss:
        val.detail('로그 단계: 필수 단계 존재', '단계 로그 누락: ' + r.missing, ', '.join(REQUIRED_STEPS) + ', 커밋완료 또는 롤백완료', r.missing, '웹 애플리케이션 로그',
                   '03, 05, 07, 08, 10(해당 요청의 시간 미산출)', '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('로그 단계: 필수 단계 존재', len(srv), len(srv) - len(miss), len(miss))
    dups = [r for r in srv if r.step_dup]
    for r in dups:
        val.detail('로그 단계: 중복', '같은 단계의 로그가 여러 건(첫 기록만 사용)', '단계마다 1건', ', '.join(f'{k} {v + 1}건' for k, v in r.step_dup.items()),
                   '웹 애플리케이션 로그', '03, 08', '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('로그 단계: 중복', len(srv), len(srv) - len(dups), len(dups))
    bad_order = no_nano = neg_dur = 0
    for r in srv:
        seq = [(s, r.nano(s)) for s in ('요청수신', '잠금요구', '잠금획득') if s in r.steps]
        seq += [(s, r.nano(s)) for s in ('커밋완료', '롤백완료') if s in r.steps]
        seq += [(s, r.nano(s)) for s in ('잠금해제', '요청응답') if s in r.steps]
        if any(n is None for _, n in seq):
            no_nano += 1
            val.detail('시각 및 시간: nanoTime 정수 정밀도', 'nanoTime을 정수로 읽을 수 없는 단계 로그', '정수 nanoTime', '빈값 또는 숫자 아님', '웹 애플리케이션 로그',
                       '03, 08, 10(해당 요청의 처리 시간 미산출)', '불일치', req_id=r.req_id, fname=r.s_file, loc=r.s_loc, status=r.match)
            continue
        if any(b[1] < a[1] for a, b in zip(seq, seq[1:])):
            bad_order += 1
            val.detail('로그 단계: 순서', 'nanoTime 순서가 단계 순서와 다름', '요청수신 ≤ 잠금요구 ≤ 잠금획득 ≤ 커밋완료·롤백완료 ≤ 잠금해제 ≤ 요청응답',
                       ' → '.join(s for s, _ in sorted(seq, key=lambda z: z[1])), '웹 애플리케이션 로그', '08, 10', '불일치', req_id=r.req_id, fname=r.s_file,
                       loc=r.s_loc, status=r.match)
        if any(d is not None and d < 0 for d in (r.d_pre, r.d_acq, r.d_hold, r.d_post, r.d_total)):
            neg_dur += 1
    val.summary('로그 단계: 순서', len(srv), len(srv) - bad_order - no_nano, bad_order, no_nano)
    unk_nano = (len(srv) - no_nano) if ctx.float_nano else 0
    val.summary('시각 및 시간: nanoTime 정수 정밀도', len(srv), len(srv) - no_nano - unk_nano, no_nano, unk_nano)
    if ctx.float_nano:
        val.detail('시각 및 시간: nanoTime 정수 정밀도', f'정리 Excel의 nanoTime {ctx.float_nano}건이 숫자 셀(실수)로 저장되어 정수 정밀도를 확인할 수 없음', '문자열 또는 정수',
                   '실수 셀', '웹 애플리케이션 로그', '08, 10(ms 미만 자리의 오차 가능)', '미확인')
    neg_c = sum(1 for r in jtl if r.elapsed_ms is not None and (r.elapsed_ms < 0 or r.c_end_us < r.c_start_us))
    val.summary('시각 및 시간: 음수 경과 시간', len(jtl) + len(srv), len(jtl) + len(srv) - neg_c - neg_dur, neg_c + neg_dur)
    # 시각 기록 방식, 측정 구간, 시계
    val.summary('시각 및 시간: JTL 시각 기록 방식(sampleresult.timestamp.start)', 1, 1 if ctx.ts_known else 0, 0, 0 if ctx.ts_known else 1)
    if not ctx.ts_known:
        val.detail('시각 및 시간: JTL 시각 기록 방식', '실행정보에 sampleresult.timestamp.start 값이 없어 기본 입력 조건(true, 시작 시각 기록)으로 계산', 'true 또는 false',
                   '기록 없음', '실행정보 CSV', '03, 04, 07(요청 시작·종료 시각)', '미확인')
    out = [r for r in jtl if not (0 <= r.c_s < tl.dur)]
    for r in out:
        val.detail('시각 및 시간: 측정 구간', '요청 시작 시각이 「요청 발생 구간」 밖', f'{us_to_dt(tl.c0)} 이상 {us_to_dt(tl.c0 + tl.dur)} 미만', us_to_dt(r.c_start_us),
                   'JTL', '02, 05, 06(구간별 집계에서 제외), 04·07 시계열에는 포함', '불일치', req_id=r.req_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
    val.summary('시각 및 시간: 거래 샘플의 요청 시작 시각이 「요청 발생 구간」 안에 있는지', len(jtl), len(jtl) - len(out), len(out))
    out_s = [r for r in srv if r.s_r is not None and not (0 <= r.s_r < tl.dur)]
    for r in out_s:
        val.detail('시각 및 시간: 측정 구간', '서버 요청 수신 시각이 「요청 발생 구간」 밖(서버 시계 기준)', f'{tl.dt(0, PT_S)} 이상 {tl.dt(tl.dur, PT_S)} 미만',
                   us_to_dt(r.recv_us), '웹 애플리케이션 로그', '02, 05, 06, 08, 10(서버 구간별 집계에서 제외), 04·07·09 시계열에는 포함',
                   '불일치' if tl.offset_known else '미확인', req_id=r.req_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    n_recv = sum(1 for r in srv if r.s_r is not None)
    if tl.offset_known:
        val.summary('시각 및 시간: 서버 요청 수신 시각이 「요청 발생 구간」 안에 있는지', n_recv, n_recv - len(out_s), len(out_s))
    else:
        val.summary('시각 및 시간: 서버 요청 수신 시각이 「요청 발생 구간」 안에 있는지', n_recv, n_recv - len(out_s), 0, len(out_s))
    val.summary('시각 및 시간: 시간대·시계 차이(부하 발생기와 서버)', 1, 1 if tl.offset_known else 0, 0, 0 if tl.offset_known else 1)
    if not tl.offset_known:
        val.detail('시각 및 시간: 시계 기준', '부하 발생기와 서버의 시계 오차를 입력하지 않아 서버 시각을 보정하지 않음', '--clock-offset-ms 입력', '미입력', '실행 인자',
                   '서버 측 측정 구간 배정과 경과 시간(02~10). 클라이언트와 서버의 절대 시각 차이로 네트워크 지연을 계산하지 않음', '미확인')
    # 응답 결과 대조
    diff_code = [r for r in both if r.c_code is not None and r.s_code is not None and r.c_code != r.s_code]
    for r in diff_code:
        val.detail('응답 결과: 클라이언트·서버 HTTP 상태 대조', 'JTL responseCode와 서버 응답상태가 다름', r.s_code, r.c_code, 'JTL, 웹 애플리케이션 로그', '06', '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
    cmp_n = sum(1 for r in both if r.c_code is not None and r.s_code is not None)
    val.summary('응답 결과: 클라이언트·서버 HTTP 상태 대조', len(both), cmp_n - len(diff_code), len(diff_code), len(both) - cmp_n)
    diff_err = [r for r in both if '요청응답' in r.steps and r.c_err != r.s_err]
    for r in diff_err:
        val.detail('응답 결과: 업무 오류 코드 대조', 'JTL errorCode와 서버 오류코드가 다름', r.s_err, r.c_err, 'JTL, 웹 애플리케이션 로그', '06', '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
    cmp_n = sum(1 for r in both if '요청응답' in r.steps)
    val.summary('응답 결과: 업무 오류 코드 대조', len(both), cmp_n - len(diff_err), len(diff_err), len(both) - cmp_n)
    resp = [r for r in srv if r.s_result in (R_OK, R_FAIL)]
    bad_tx = [r for r in resp if (r.s_result == R_OK) != (r.commit and not r.rollback)]
    for r in bad_tx:
        val.detail('응답 결과: 응답과 커밋·롤백 대조', '정상 응답인데 커밋완료 로그가 없거나, 비정상 응답인데 커밋완료 로그가 있음',
                   '정상 응답 ↔ 커밋완료, 비정상 응답 ↔ 롤백완료', f'응답 {r.s_result}, 커밋 {r.commit}, 롤백 {r.rollback}', '웹 애플리케이션 로그', '06, 11', '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('응답 결과: 서버 응답과 커밋·롤백 대조', len(srv), len(resp) - len(bad_tx), len(bad_tx), len(srv) - len(resp))
    # 내부 처리 시간 합계
    full = [r for r in srv if None not in (r.d_pre, r.d_acq, r.d_hold, r.d_post, r.d_total)]
    bad_sum = [r for r in full if abs((r.d_pre + r.d_acq + r.d_hold + r.d_post) - r.d_total) > 1e-6]
    for r in bad_sum:
        val.detail('내부 처리 시간: 네 구간 합계', '네 처리 구간의 합계와 서버 처리 시간이 다름', r.d_total, r.d_pre + r.d_acq + r.d_hold + r.d_post,
                   '웹 애플리케이션 로그', '08', '불일치', req_id=r.req_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('내부 처리 시간: 네 처리 구간 합계와 서버 처리 시간 대조', len(srv), len(full) - len(bad_sum), len(bad_sum), len(srv) - len(full))
    # 미완료 요청
    for pt in (PT_C, PT_S):
        inf = ctx.inflight[(pt, TYPE_ALL)]
        val.summary(f'미완료 요청: {pt} 누적 시작·종료 건수 관계(미완료 수 음수 여부)', inf['n'], inf['n'] if not inf['neg'] else 0, inf['n'] if inf['neg'] else 0,
                    0 if inf['n'] else 1)
        val.summary(f'미완료 요청: {pt} 관측 종료 시 미해소 요청', inf['n'], inf['n'] - inf['final'], inf['final'], 0 if inf['n'] else 1)
        if inf['final']:
            for r in reqs:
                if (pt == PT_C and r.has_jtl and r.c_e is None) or (pt == PT_S and r.s_r is not None and r.s_p is None):
                    val.detail(f'미완료 요청: {pt} 관측 종료 시 미해소 요청', '종료(응답) 기록이 없는 요청', '종료(응답) 기록', '없음', 'JTL' if pt == PT_C else '웹 애플리케이션 로그',
                               '07', '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file if pt == PT_C else r.s_file,
                               loc=f'{r.jtl_line}행' if pt == PT_C else r.s_loc, status=r.match)
    # 준비 데이터 대응
    prep = ctx.prep
    if prep.get('req_data'):
        bad = unk = 0
        for r in jtl:
            d = prep['req_data'].get(r.req_id)
            if d is None:
                unk += 1
                val.detail('거래 정합성: 준비 데이터 대응', '준비한 요청 데이터에 없는 요청 ID', '수락·결제 요청 데이터의 traceRequestId', r.req_id, 'JTL, 요청 데이터 CSV', '11',
                           '미확인', req_id=r.req_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status='준비 데이터 없음')
                continue
            diffs = [f'{k}(준비 {d.get(k)}, JTL {v})' for k, v in (('productId', r.j_product), ('offerId', r.j_offer), ('allocationNo', r.alloc_no))
                     if norm(d.get(k)) is not None and v is not None and norm(d.get(k)) != v]
            if d.get('_rtype') != r.rtype:
                diffs.append(f'요청 유형(준비 {d.get("_rtype")}, JTL {r.rtype})')
            if diffs:
                bad += 1
                val.detail('거래 정합성: 준비 데이터 대응', '준비한 요청 데이터와 식별자가 다름', '준비 데이터와 같은 값', '; '.join(diffs), 'JTL, 요청 데이터 CSV', '11', '불일치',
                           req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
        val.summary('거래 정합성: 준비한 요청 데이터와 거래 요청의 대응', len(jtl), len(jtl) - bad - unk, bad, unk)
    else:
        val.summary('거래 정합성: 준비한 요청 데이터와 거래 요청의 대응', len(jtl), 0, 0, len(jtl))
    for label, attr in (('거래 정합성: 로그 기반 검증(요청 단위)', 'log_check'), ('거래 정합성: DB 상태 검증(요청 단위)', 'db_check')):
        c = Counter(getattr(r, attr) for r in reqs)
        val.summary(label, len(reqs), c[V_OK], c[V_BAD], c[V_UNK])
    obj = [v for v in ctx.verify_rows if v['req'] is None]
    if obj:
        c = Counter(v['res'] for v in obj)
        val.summary('거래 정합성: DB 상태 검증(상품·회원 단위)', len(obj), c[V_OK], c[V_BAD], c[V_UNK])
    # SQL
    if ctx.has_sql:
        no_srv = sorted({s['rid'] for s in ctx.sqls if s['req'] is None})
        no_sql = [r for r in srv if r.sql_status != '대응']
        for rid in no_srv:
            val.detail('요청 식별: SQL ↔ 서버 로그 대응', 'SQL 기록의 요청 ID가 서버 로그에 없음', '서버 로그의 요청 ID', rid, 'p6spy 로그', '02, 03', '불일치', req_id=rid, status='서버 로그 없음')
        for r in no_sql:
            val.detail('요청 식별: SQL ↔ 서버 로그 대응', '서버 로그는 있으나 SQL 기록이 없는 요청', 'SQL 기록', r.sql_status, 'p6spy 로그', '02, 03', '불일치',
                       req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.sql_status)
        val.summary('요청 식별: SQL ↔ 서버 로그 대응', len(srv) + len(no_srv), len(srv) - len(no_sql), len(no_sql) + len(no_srv))
        lines = Counter(s['line'] for s in ctx.sqls)
        dup_lines = [ln for ln, n in lines.items() if n > 1]
        for ln in dup_lines[:200]:
            val.detail('SQL 및 DB: 반복 SQL 중복', '같은 chatservice.log 줄 번호의 p6spy 기록이 여러 번 집계됨', '줄 번호마다 1건', f'{lines[ln]}건', 'p6spy 로그', '02, 03', '불일치',
                       loc=f'chatservice.log {ln}번째 줄')
        val.summary('SQL 및 DB: 반복 SQL 중복(chatservice.log 줄 번호)', len(lines), len(lines) - len(dup_lines), len(dup_lines))
        odd = [s for s in ctx.sqls if s['cat'] not in SQL_CATS or s['ms'] is None]
        for s in odd[:200]:
            val.detail('SQL 및 DB: 기록 구분·단위', 'statement·commit·rollback이 아닌 기록 구분이거나 수행 시간을 숫자로 읽을 수 없음', 'statement, commit, rollback / ms 숫자',
                       f'{s["cat"]} / {s["ms"]}', 'p6spy 로그', '02, 03', '불일치', req_id=s['rid'], fname=s['file'], loc=s['loc'])
        val.summary('SQL 및 DB: p6spy 기록 구분과 수행 시간 단위(ms)', len(ctx.sqls), len(ctx.sqls) - len(odd), len(odd))
        if ctx.lock_times:
            bad = cmp_n = 0
            for r in srv:
                lt = ctx.lock_times.get(r.req_id)
                if lt is None or None in lt or r.d_acq is None or r.d_hold is None:
                    continue
                cmp_n += 1
                if abs(lt[0] - r.d_acq) > 0.0011 or abs(lt[1] - r.d_hold) > 0.0011:
                    bad += 1
                    val.detail('SQL 및 DB: 기존 요청별 시간 집계값 대조', '2_요청별시간의 잠금 시간과 이 집계의 잠금 시간이 다름(소수 셋째 자리 기준)',
                               f'{lt[0]} / {lt[1]}', f'{r.d_acq:.3f} / {r.d_hold:.3f}', 'DB 로그 정리 Excel', '08, 10', '불일치', req_id=r.req_id, product_id=r.product_id)
            val.summary('SQL 및 DB: 기존 요청별 시간 집계값(2_요청별시간의 잠금 대기·보유 시간) 대조', len(srv), cmp_n - bad, bad, len(srv) - cmp_n)
        if ctx.p6spy_csv_recs is not None and ctx.sql_from_xlsx:
            idx = {c['line']: c for c in ctx.p6spy_csv_recs}
            bad = 0
            for s in ctx.sqls:
                c = idx.get(s['line'])
                if c is None or c['cat'] != s['cat'] or (c['ms'] is not None and s['ms'] is not None and float(c['ms']) != float(s['ms'])):
                    bad += 1
                    if bad <= 200:
                        val.detail('SQL 및 DB: p6spy 추출 CSV 대조', '정리 Excel의 p6spy 기록이 추출 CSV의 같은 줄 번호 기록과 다르거나 CSV에 없음',
                                   'CSV와 같은 기록 구분·수행 시간', f'{s["cat"]} / {s["ms"]}', 'p6spy 로그', '02, 03', '불일치', req_id=s['rid'], fname=s['file'], loc=s['loc'])
            val.summary('SQL 및 DB: 정리 Excel의 p6spy 기록과 추출 CSV의 대조(줄 번호, 기록 구분, 수행 시간)', len(ctx.sqls), len(ctx.sqls) - bad, bad)
    if ctx.web_csv_count is not None and ctx.web_from_xlsx:
        n_x = sum(len(r.steps) + sum(r.step_dup.values()) for r in srv)
        val.summary('자료 누락: 정리 Excel의 단계 로그 건수와 추출 CSV의 단계 로그 건수 대조', max(n_x, ctx.web_csv_count), min(n_x, ctx.web_csv_count), abs(n_x - ctx.web_csv_count))
        if n_x != ctx.web_csv_count:
            val.detail('자료 누락: 단계 로그 건수 대조', '정리 Excel과 추출 CSV의 이 실행 단계 로그 건수가 다름', f'CSV {ctx.web_csv_count}건', f'정리 Excel {n_x}건',
                       '웹 애플리케이션 로그', '03~11', '불일치')
    # 집계값: 요청별 결과 ↔ 구간별 집계 ↔ 요약표
    def col_sum(tk, name, cond):
        h, rows = T[tk]
        i = h.index(name)
        return sum(r[i] or 0 for r in rows if cond(dict(zip(h, r))))
    n_c_start, n_c_end = sum(1 for r in reqs if r.c_s is not None), sum(1 for r in reqs if r.c_e is not None)
    n_s_recv, n_s_resp = sum(1 for r in reqs if r.s_r is not None), sum(1 for r in reqs if r.s_p is not None)
    n_commit = sum(1 for r in reqs if r.cm is not None and r.commit)
    all_c = lambda d: d['요청 유형'] == TYPE_ALL and d['측정 지점'] == PT_C
    all_s = lambda d: d['요청 유형'] == TYPE_ALL and d['측정 지점'] == PT_S
    checks = []
    for tk in ('요청 및 처리량 시계열(1초 집계)',):
        checks += [(f'{tref(tk)}의 요청 발생 수 합계 = 요청별 결과의 JTL 시작 요청 수', col_sum(tk, '요청 발생 수(건)', all_c), n_c_start),
                   (f'{tref(tk)}의 요청 종료 수 합계 = 요청별 결과의 JTL 종료 요청 수', col_sum(tk, '요청 종료 수(건)', all_c), n_c_end),
                   (f'{tref(tk)}의 서버 요청 수신 수 합계 = 요청별 결과의 요청수신 기록 요청 수', col_sum(tk, '서버 요청 수신 수(건)', all_s), n_s_recv),
                   (f'{tref(tk)}의 서버 요청 완료 수 합계 = 요청별 결과의 요청응답 기록 요청 수', col_sum(tk, '서버 요청 완료 수(건)', all_s), n_s_resp),
                   (f'{tref(tk)}의 커밋 완료 확인 수 합계 = 요청별 결과의 커밋완료 기록 요청 수', col_sum(tk, '커밋 완료 확인 수(건)', all_s), n_commit)]
    h, rows = T['요청 및 처리량']
    g = {(r[1], r[2]): r for r in rows}
    for name in ('요청 발생 수(건)', '서버 요청 수신 수(건)', '클라이언트 요청 종료 수(건)', '서버 요청 완료 수(건)'):
        i = h.index(name)
        checks.append((f'{tref("요청 및 처리량")}의 {name}: 가격 제안 수락 + 등록 가격 결제 + 유형 미확인 = {TYPE_ALL}',
                       g[(SEG_LOAD, TYPE_ACCEPT)][i] + g[(SEG_LOAD, TYPE_PAY)][i] + sum(1 for r in reqs if r.rtype == TYPE_UNKNOWN and (
                           (name.startswith('요청 발생') and tl.in_seg(r.c_s, SEG_LOAD)) or (name.startswith('서버 요청 수신') and tl.in_seg(r.s_r, SEG_LOAD)) or
                           (name.startswith('클라이언트 요청 종료') and tl.in_seg(r.c_e, SEG_LOAD)) or (name.startswith('서버 요청 완료') and tl.in_seg(r.s_p, SEG_LOAD)))),
                       g[(SEG_LOAD, TYPE_ALL)][i]))
    h, rows = T['응답 시간 통계']
    row = next(r for r in rows if r[1] == SEG_LOAD and r[2] == TYPE_ALL and r[3] == PT_C and r[4] == RES_ALL)
    checks.append((tref('응답 시간 통계') + f'의 {SEG_LOAD}·{TYPE_ALL}·클라이언트·요청 결과 {RES_ALL}의 표본 수 =요청별 결과에서 그 구간에 시작한 JTL 요청 수', row[5], sum(1 for r in jtl if tl.in_seg(r.c_s, SEG_LOAD))))
    h, rows = T['응답 결과 요약']
    row = next(r for r in rows if r[1] == SEG_LOAD and r[2] == TYPE_ALL and r[3] == PT_C)
    checks.append((tref('응답 결과 요약') + '의 정상 수 + 실패 수 + 결과 확인 불가 수 = 전체 종료·응답 수', row[5] + row[6] + row[7], row[4]))
    checks.append((tref('요청별 측정결과') + '의 행 수 = 집계 대상 거래 요청 수', len(T['요청별 측정결과'][1]), len(reqs)))
    bad = 0
    for name, got, want in checks:
        if got != want:
            bad += 1
            val.detail('집계값: 요청별 결과·구간별 집계·요약표의 일치', name, want, got, '집계 결과', '02, 04, 05, 06, 07', '불일치')
    val.summary('집계값: 요청별 결과·구간별 집계·요약표의 일치', len(checks), len(checks) - bad, bad)
    # 자료 누락
    for kind, affected in ctx.inputs.missing:
        val.detail('자료 누락: 미산출 항목', '입력 자료가 없어 해당 지표를 산출하지 않음', kind, '없음', kind, affected, '미확인')
    val.summary('자료 누락: 입력 자료가 없어 산출하지 않은 항목', len(ctx.inputs.missing), 0, 0, len(ctx.inputs.missing))


# ----------------------------------------------------------------------------------------------------------------------
# 그래프(12_성능측정그래프)
# ----------------------------------------------------------------------------------------------------------------------
class Graphs:
    """12_성능측정그래프 시트에 그래프와 보조 표를 놓는다.
    그래프는 한 줄에 두 개(왼쪽 0열, 오른쪽 RIGHT열)까지 놓는다. 그래프 생성용 보조 데이터(측정 구간 경계선 좌표, 목표 요청 발생률,
    미완료 요청 수)는 그래프 영역과 떨어진 오른쪽 열(HELP_COL부터)에 둔다."""
    CH_W, CH_H, COL_W, TAB_W, ROWS_PER = 800, 400, 11, 14, 22
    RIGHT = 8
    HELP_COL = 22
    AUX_ROW = 3

    def __init__(self, book, sh, ctx):
        self.book, self.sh, self.ws, self.ctx, self.tl = book, sh, sh.ws, ctx, ctx.tl
        sh.fixed_width = True
        self.ws.set_column(0, 0, 26)
        self.ws.set_column(1, self.HELP_COL - 1, self.COL_W)
        # 보조 표와 요약 표의 값 열(왼쪽 자리와 오른쪽 자리의 둘째~일곱째 열)은 「가격 제안 수락」 같은 열 이름이 한 줄에 들어가게 넓힌다.
        for c0 in (0, self.RIGHT):
            self.ws.set_column(c0 + 1, c0 + 6, self.TAB_W)
        self.ws.set_column(self.HELP_COL, self.HELP_COL, 44)
        self.ws.set_column(self.HELP_COL + 1, self.HELP_COL + 13, 20)
        self.f_link = book.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'font_color': '#0563C1', 'underline': 1})
        self.slot, self.row_chart = 0, False
        self.count = 0
        self.skipped = []    # 원본 데이터가 없어 만들지 못한 그래프: (제목, 사유)
        self.omitted = []    # 해당 현상이 없어 만들지 않은 조건부 그래프: (제목, 사유)
        self.areas = []      # 분석 영역: [이름, 제목 행 번호, 만든 그래프 수]
        ws, b = self.ws, book
        ws.write_string(self.AUX_ROW - 2, self.HELP_COL, '그래프 생성용 보조 데이터', b.f_title)
        ws.write_string(self.AUX_ROW - 1, self.HELP_COL, '그래프의 계열이 가리키는 값 가운데 01~11 시트의 표에 없는 것을 이 열부터 오른쪽에 둔다.', b.f_note)
        ws.write_string(self.AUX_ROW, self.HELP_COL, '측정 구간 경계선 좌표', b.f_title)
        ws.write_string(self.AUX_ROW + 1, self.HELP_COL, '시간축 그래프에 부하 발생 종료 위치를 세로 점선으로 그리기 위한 좌표다. 값은 그 그래프 원본 값의 최댓값이다.', b.f_note)
        for i, hname in enumerate(('그래프', '경계', '경과 시간(초)', '값')):
            ws.write_string(self.AUX_ROW + 2, self.HELP_COL + i, hname, b.f_head)
        self.hrow = self.AUX_ROW + 3
        self.xmin = min(sec(self.tl.min_el), 0)
        self.xmax = sec(self.tl.obs)

    # ---- 배치
    def area(self, name, lines):
        """분석 영역의 제목과 설명 줄을 쓴다."""
        self.endrow()
        self.areas.append([name, self.sh.r, 0])
        self.ws.write_string(self.sh.r, 0, f'{len(self.areas)}. {name}', self.book.f_title)
        self.sh.r += 1
        for line in lines:
            self.ws.write_string(self.sh.r, 0, line, self.book.f_note)
            self.sh.r += 1

    def endrow(self):
        """그래프 한 줄(왼쪽·오른쪽 자리)을 마치고 다음 줄로 내려간다. 그 줄에 그래프가 없으면 두 행만 내려간다."""
        if self.slot == 0 and not self.row_chart:
            return
        self.sh.r += self.ROWS_PER if self.row_chart else 2
        self.slot, self.row_chart = 0, False

    def _advance(self, chart):
        self.row_chart = self.row_chart or chart
        if self.slot == 0:
            self.slot = 1
        else:
            self.endrow()

    def made(self, n=1):
        self.count += n
        if self.areas:
            self.areas[-1][2] += n

    def place(self, ch):
        """그래프를 지금 자리(왼쪽, 다음은 오른쪽)에 놓는다."""
        self.ws.insert_chart(self.sh.r, 0 if self.slot == 0 else self.RIGHT, ch, {'object_position': 1})
        self.made()
        self._advance(True)

    def place_at(self, ch, r, c):
        """그래프를 지정한 칸에 놓는다(보조 표 아래에 놓을 때)."""
        self.ws.insert_chart(r, c, ch, {'object_position': 1})
        self.made()

    def skip(self, title, why):
        """원본 데이터가 없어 만들지 못한 그래프를 지금 자리에 적는다."""
        self.skipped.append((title, why))
        self.ws.write_string(self.sh.r, 0 if self.slot == 0 else self.RIGHT, f'{title}: {why}', self.book.f_note)
        self._advance(False)

    def skip_at(self, title, why, r, c):
        self.skipped.append((title, why))
        self.ws.write_string(r, c, f'{title}: {why}', self.book.f_note)

    def omit(self, titles, why):
        """해당 현상이 없어 만들지 않은 조건부 그래프를 한 줄로 적는다."""
        self.endrow()
        for t in titles:
            self.omitted.append((t, why))
        self.ws.write_string(self.sh.r, 0, why + ' ' + ', '.join(f'「{t}」' for t in titles) + ' 그래프를 만들지 않았다.', self.book.f_note)
        self.sh.r += 2

    # ---- 그래프와 계열
    def new(self, kind, title, xname, yname, subtype=None, time_axis=False, ymax=None, reverse=False):
        opt = {'type': kind}
        if subtype:
            opt['subtype'] = subtype
        ch = self.book.wb.add_chart(opt)
        ch.user_title, ch.n_series = title, 0
        ch.set_title({'name': title, 'name_font': {'size': 11, 'bold': True}})
        ch.set_size({'width': self.CH_W, 'height': self.CH_H})
        ch.set_legend({'position': 'bottom', 'font': {'size': 9}})
        x = {'name': xname, 'name_font': {'size': 9}, 'num_font': {'size': 9}}
        if time_axis:
            x.update({'min': self.xmin, 'max': self.xmax, 'major_gridlines': GRID, 'num_format': '0', 'crossing': self.xmin})
        if reverse:
            # 가로 막대그래프: 표의 첫 행이 맨 위에 오게 항목 축을 뒤집고, 값 축은 아래쪽에 둔다.
            x.update({'reverse': True, 'crossing': 'max', 'major_gridlines': {'visible': False}})
        # 값 축 눈금: 건수는 정수, 그 밖의 값(ms, 요청/초, %)은 크기에 따라 소수 자릿수를 줄여 표시한다.
        ch.is_count = '(건)' in yname
        y = {'name': yname, 'name_font': {'size': 9}, 'num_font': {'size': 9}, 'major_gridlines': GRID, 'min': 0,
             'num_format': '#,##0' if ch.is_count else '[>=100]#,##0;[>=10]0.0;0.0##'}
        if ymax is not None:
            y['max'] = ymax
        # xlsxwriter는 가로 막대그래프(type 'bar')에서 set_x_axis의 설정을 값 축(가로)에, set_y_axis의 설정을 항목 축(세로)에 쓴다.
        ch.val_opt, ch.set_val_axis = y, (ch.set_x_axis if kind == 'bar' else ch.set_y_axis)
        (ch.set_y_axis if kind == 'bar' else ch.set_x_axis)(x)
        ch.set_val_axis(y)
        ch.show_blanks_as('gap')
        return ch

    def count_unit(self, ch, vmax):
        """건수를 그리는 값 축의 눈금 간격을 1로 둔다. 값이 작을 때 눈금 간격이 1보다 작아져 같은 정수가 여러 번 표시되는 것을 막는다."""
        if ch.is_count and vmax is not None and vmax <= 10:
            ch.val_opt['major_unit'] = 1
            ch.set_val_axis(ch.val_opt)

    def add(self, ch, opt):
        ch.add_series(opt)
        ch.n_series += 1

    def line(self, ch, name, ref, xcol, ycol, blk, color, dash=None, width=1.75):
        ln = {'color': color, 'width': width}
        if dash:
            ln['dash_type'] = dash
        self.add(ch, {'name': name, 'categories': ref.rng(xcol, *blk), 'values': ref.rng(ycol, *blk), 'line': ln, 'marker': {'type': 'none'}})

    def line_rc(self, ch, name, xr, yr, color, dash=None, width=1.75):
        ln = {'color': color, 'width': width}
        if dash:
            ln['dash_type'] = dash
        self.add(ch, {'name': name, 'categories': xr, 'values': yr, 'line': ln, 'marker': {'type': 'none'}})

    def dots(self, ch, name, ref, xcol, ycol, blk, color):
        self.add(ch, {'name': name, 'categories': ref.rng(xcol, *blk), 'values': ref.rng(ycol, *blk), 'line': {'none': True},
                      'marker': {'type': 'circle', 'size': 4, 'fill': {'color': color, 'transparency': 30}, 'border': {'color': color}}})

    def bar_rc(self, ch, name, cr, vr, color):
        self.add(ch, {'name': name, 'categories': cr, 'values': vr, 'fill': {'color': color}, 'border': {'color': '#ffffff', 'width': 0.75}, 'gap': 80})

    def bounds(self, ch, ymax):
        """부하 발생 종료를 회색 세로 점선으로 그린다. 경계선 계열은 범례에서 뺀다(설명은 시트 상단의 「공통 그래프 표시 기준」)."""
        top = float(ymax) if ymax else 1.0
        self.count_unit(ch, top)
        ws, b, c0 = self.ws, self.book, self.HELP_COL
        hidden = []
        for name, x in (('부하 발생 종료', sec(self.tl.dur)),):
            r0 = self.hrow
            for y in (0.0, top):
                ws.write_string(self.hrow, c0, ch.user_title, b.f_text)
                ws.write_string(self.hrow, c0 + 1, name, b.f_text)
                ws.write_number(self.hrow, c0 + 2, x, b.f_num)
                ws.write_number(self.hrow, c0 + 3, y, b.f_num)
                self.hrow += 1
            hidden.append(ch.n_series)
            self.add(ch, {'name': name, 'categories': [self.sh.name, r0, c0 + 2, r0 + 1, c0 + 2], 'values': [self.sh.name, r0, c0 + 3, r0 + 1, c0 + 3],
                          'line': {'color': C_BOUND, 'width': 1, 'dash_type': 'dash'}, 'marker': {'type': 'none'}})
        ch.set_legend({'position': 'bottom', 'font': {'size': 9}, 'delete_series': hidden})

    # ---- 보조 표
    def link(self, r, c, sheet, abs_row, col, v, fmt=None):
        """원본 표의 셀을 수식으로 참조하는 칸을 쓴다. 값이 없으면 빈칸으로 둔다."""
        if v is None:
            return False
        b = self.book
        if fmt is None:
            fmt = b.f_text if isinstance(v, str) else (b.f_int if isinstance(v, int) else b.f_num)
        cell = xl_rowcol_to_cell(abs_row, col, row_abs=True, col_abs=True)
        self.ws.write_formula(r, c, f"='{sheet}'!{cell}", fmt, v)
        return True

    def link_ref(self, r, c, ref, idx, colname, fmt=None):
        """표 참조 ref의 idx번째 행, colname 열의 칸을 참조한다."""
        if idx is None:
            return False
        return self.link(r, c, ref.sheet, ref.absrow[idx], ref.h[colname], ref.rows[idx][ref.h[colname]], fmt)

    def aux_block(self, k, title, note, headers):
        """오른쪽 보조 데이터 영역의 k번째 묶음(경계선 좌표 다음부터)의 제목·설명·열 이름을 쓰고, 첫 데이터 행과 시작 열을 돌려준다."""
        c0 = self.HELP_COL + 5 + 3 * k
        ws, b = self.ws, self.book
        ws.write_string(self.AUX_ROW, c0, title, b.f_title)
        ws.write_string(self.AUX_ROW + 1, c0, note, b.f_note)
        for i, hname in enumerate(headers):
            ws.write_string(self.AUX_ROW + 2, c0 + i, hname, b.f_head)
        return self.AUX_ROW + 3, c0


def write_graphs(book, sh, ctx, refs):
    G = Graphs(book, sh, ctx)
    tl, ws = ctx.tl, sh.ws
    X = '시작 후 경과 시간(초)'
    XN = '부하 발생 시작 이후 경과 시간(초)'
    NO_DATA = '원본 표에 데이터가 없어 그래프를 만들지 않음'
    NO_WEB = '웹 애플리케이션 로그가 없어 서버 값이 미산출이므로 그래프를 만들지 않음'
    BOTH = (TYPE_ACCEPT, TYPE_PAY)

    def rows_of(ref):
        return ref.rows if ref is not None else []

    def find(ref, pred):
        return next((i for i, row in enumerate(rows_of(ref)) if pred(row)), None)

    def blk_sum(ref, key, col):
        """표의 행 묶음에서 col 열의 합계. 숫자가 하나도 없으면 None(미산출)."""
        if ref is None or not ref.block(key):
            return None
        vals = [row[ref.h[col]] for row in ref.block_rows(key) if isinstance(row[ref.h[col]], (int, float))]
        return sum(vals) if vals else None

    t01, t024 = refs.get('실행 정보'), refs.get('미완료 요청 및 해소')
    t03, t04 = refs.get('요청별 측정결과'), refs.get('요청 및 처리량 시계열(1초 집계)')
    t051, t052 = refs.get('응답 시간 통계'), refs.get('응답 시간 시계열')
    t061, t062, t063 = refs.get('응답 결과 요약'), refs.get('응답률·오류율 시계열'), refs.get('오류 유형·코드별 집계') or {}
    t071, t072 = refs.get('지연·미완료 요청 요약') or {}, refs.get('지연·미완료 요청 시계열(1초 집계)')
    t081, t082, t091 = refs.get('처리 구간별 시간 통계'), refs.get('평균 처리 시간 구성'), refs.get('상품별 잠금 통계')

    # ------------------------------------------------------------------------------------------------------------------
    # 시트 상단: 측정 구간 및 집계 간격, 공통 그래프 표시 기준, 분석 영역 목차
    # ------------------------------------------------------------------------------------------------------------------
    sh.table('측정 구간 및 집계 간격', '시간축 그래프와 개별 요청 산점도의 가로축은 부하 발생 시작 이후 경과 시간(초)이다. 클라이언트 계열은 부하 발생기 시계, 서버 계열은 서버 시계의 부하 발생 시작 시각이 기준이다.',
             ['항목', '경과 시간(초)', '내용'],
             [['부하 발생 시작', 0.0, f'{SEG_LOAD} 시작'],
              ['부하 발생 종료', sec(tl.dur), f'{SEG_LOAD} 종료, {SEG_WAIT} 시작'], ['관측 종료', sec(tl.obs), f'{SEG_WAIT} 종료'],
              ['시계열 집계 간격', 1.0, '시계열 표와 시간축 그래프의 값은 모두 1초 단위 집계다.'],
              ['클라이언트 시계 기준', None, tl.clock(PT_C)], ['서버 시계 기준', None, tl.clock(PT_S)]])
    ws.write_string(sh.r, 0, '공통 그래프 표시 기준', book.f_title)
    sh.r += 1
    rules = ['측정 구간 경계: 가로축의 시작이 부하 발생 시작, 회색 세로 점선이 부하 발생 종료, 가로축의 끝이 관측 종료다. 경계선은 각 그래프의 범례에 넣지 않았다.',
             f'시간에 따른 변화를 그린 그래프는 {SEG_LOAD}과 {SEG_WAIT}을 모두 포함한다. 요청 유형별 통계 비교 그래프는 {SEG_LOAD}의 값이다.',
             '색: 가격 제안 수락은 파란색, 등록 가격 결제는 주황색, 수락+결제 합계는 남색, 잠금 대기 시간은 붉은색, 잠금 보유 시간은 보라색, 정상·성공은 녹색, 실패·오류는 붉은색, 측정 구간 경계는 회색이다.',
             '빈칸(미산출)은 0으로 바꾸지 않았고 선을 잇지 않는다. 시간축 그래프는 경계선을 정확한 경과 시간 위치에 그리기 위해 가로축이 숫자인 선 그래프(Excel 분산형, 직선 연결)로 만들었다.',
             '「응답 결과 및 오류」와 「지연 및 미완료 이상 현상」의 그래프는 해당 현상이 1건 이상 있을 때만 만든다. 원본 값이 미산출이면 현상이 없었다고 적지 않고 만들지 못한 사유를 적는다.']
    if not tl.offset_known:
        rules.insert(1, '부하 발생기 시계와 서버 시계의 오차를 확인하지 못했다. 클라이언트 계열과 서버 계열의 경과 시간을 서로 맞춰진 값으로 읽지 않는다.')
    for line in rules:
        ws.write_string(sh.r, 0, line, book.f_note)
        sh.r += 1
    sh.r += 1
    ws.write_string(sh.r, 0, '분석 영역 목차', book.f_title)
    for i, hname in enumerate(('분석 영역', '그래프 수(개)', '위치')):
        ws.write_string(sh.r + 1, i, hname, book.f_head)
    toc_row = sh.r + 2
    N_AREAS = 8
    sh.r = toc_row + N_AREAS + 2

    # ------------------------------------------------------------------------------------------------------------------
    # 보조 데이터: 목표 요청 발생률, 미완료 요청 수
    # ------------------------------------------------------------------------------------------------------------------
    def target_rate():
        """목표 요청 발생률(수락+결제 합계)의 좌표를 보조 데이터로 쓰고 (가로축 범위, 세로축 범위, 값)을 돌려준다. 설정값이 없으면 None."""
        idx = find(t01, lambda row: row[0] == '실행 기록: 유형별 초당 요청 수' and isinstance(row[1], (int, float)))
        if idx is None:
            return None
        rate = t01.rows[idx][1] * len(BOTH)
        r0, c0 = G.aux_block(0, '목표 요청 발생률',
                             f'{tref("실행 정보")}의 「실행 기록: 유형별 초당 요청 수」 × 요청 유형 수({len(BOTH)}). 요청 발생 구간에는 이 값, 부하 발생 종료 뒤에는 0이다.',
                             ['경과 시간(초)', '목표 요청 발생률(요청/초)'])
        cell = xl_rowcol_to_cell(t01.absrow[idx], 1, row_abs=True, col_abs=True)
        for k, (x, on) in enumerate(((0.0, True), (sec(tl.dur), True), (sec(tl.dur), False), (sec(tl.obs), False))):
            ws.write_number(r0 + k, c0, x, book.f_num)
            if on:
                ws.write_formula(r0 + k, c0 + 1, f"='{t01.sheet}'!{cell}*{len(BOTH)}", book.f_num, rate)
            else:
                ws.write_number(r0 + k, c0 + 1, 0.0, book.f_num)
        return [sh.name, r0, c0, r0 + 3, c0], [sh.name, r0, c0 + 1, r0 + 3, c0 + 1], rate

    def inflight_series(k, pt):
        """미완료 요청 수(수락+결제 합계)의 계단 모양 좌표를 보조 데이터로 쓰고 (가로축 범위, 세로축 범위, 최댓값)을 돌려준다. 기록이 없으면 None."""
        events = ctx.inflight_events.get((pt, TYPE_ALL)) or []
        if not events:
            return None
        what = '요청 시작·종료' if pt == PT_C else '요청 수신·요청 응답'
        r0, c0 = G.aux_block(k, f'{pt} 미완료 요청 수 · {TYPE_ALL}',
                             f'{tref("요청별 측정결과")}의 {what} 시각마다 갱신한 미완료 요청 수다. 계단 모양으로 그리기 위해 시각마다 갱신 전 값과 갱신 후 값을 차례로 둔다.',
                             ['경과 시간(초)', '미완료 요청 수(건)'])
        pts, cur = [], 0
        if events[0][0] > tl.min_el:
            pts.append((min(tl.min_el, 0), 0))
        for x, after in events:
            pts.append((x, cur))
            pts.append((x, after))
            cur = after
        if events[-1][0] < tl.obs:
            pts.append((tl.obs, cur))
        for i, (x, v) in enumerate(pts):
            ws.write_number(r0 + i, c0, sec(x), book.f_num)
            ws.write_number(r0 + i, c0 + 1, v, book.f_int)
        r1 = r0 + len(pts) - 1
        return [sh.name, r0, c0, r1, c0], [sh.name, r0, c0 + 1, r1, c0 + 1], max(v for _, v in pts)

    def stat_compare(r0, c0, title, caption, ref, getrow, yname):
        """요청 유형별 통계 비교: 보조 표(통계 항목 × 요청 유형)를 쓰고 그 아래에 그룹형 막대그래프를 놓는다.
        그래프에는 P50, Mean, P95, P99를 쓰고, Max와 표본 수는 보조 표에만 둔다."""
        ws.write_string(r0, c0, caption, book.f_note)
        for i, hname in enumerate(('통계 항목',) + BOTH):
            ws.write_string(r0 + 1, c0 + i, hname, book.f_head)
        stats = [('P50', 'P50(ms)'), ('Mean', 'Mean(ms)'), ('P95', 'P95(ms)'), ('P99', 'P99(ms)'), ('Max', 'Max(ms)'), ('표본 수(건)', '표본 수')]
        charted = False
        for k, (label, col) in enumerate(stats):
            ws.write_string(r0 + 2 + k, c0, label, book.f_text)
            for j, t in enumerate(BOTH):
                ok = G.link_ref(r0 + 2 + k, c0 + 1 + j, ref, getrow(t), col, book.f_int if col == '표본 수' else book.f_num) if ref is not None else False
                charted = charted or (ok and k < 4)
        if charted:
            ch = G.new('column', title, '통계 항목', yname)
            for j, t in enumerate(BOTH):
                G.bar_rc(ch, t, [sh.name, r0 + 2, c0, r0 + 5, c0], [sh.name, r0 + 2, c0 + 1 + j, r0 + 5, c0 + 1 + j], TYPE_COLOR[t])
            G.place_at(ch, r0 + 9, c0)
        else:
            G.skip_at(title, NO_DATA, r0 + 9, c0)
        return charted

    def time_chart(title, yname, series, ymax_extra=None, need_web=False):
        """시계열 그래프 하나. series = [(계열 이름, 표 참조, 행 묶음 키, 열 이름, 색, 점선 종류)]. 값이 있는 계열이 하나도 없으면 만들지 않는다.
        need_web이면 서버 값으로 그리는 그래프다. 웹 애플리케이션 로그가 없을 때 원본 표의 서버 건수는 0으로 나오므로, 0을 그리지 않고 만들지 않는다."""
        if need_web and not ctx.has_web:
            G.skip(title, NO_WEB)
            return False
        use = [s for s in series if s[1] is not None and s[1].block(s[2]) and s[1].has_values(s[2], s[3])]
        if not use:
            G.skip(title, NO_DATA)
            return False
        ch = G.new('scatter', title, XN, yname, 'straight', True)
        ymax = ymax_extra[2] if ymax_extra else 0
        if ymax_extra:
            G.line_rc(ch, '목표 요청 발생률', ymax_extra[0], ymax_extra[1], '#000000', 'long_dash', 1.25)
        for name, ref, key, col, color, dash in use:
            G.line(ch, name, ref, X, col, ref.block(key), color, dash)
            ymax = max(ymax, ref.vmax(key, [col]) or 0)
        G.bounds(ch, ymax)
        G.place(ch)
        return True

    def dot_chart(title, xcol, ycol, xname):
        """개별 요청 산점도 하나. 요청 1건당 점 1개, 요청 유형별 색."""
        use = [t for t in BOTH if t03 is not None and t03.block(t) and t03.has_values(t, ycol)]
        if not use:
            G.skip(title, NO_DATA)
            return False
        ch = G.new('scatter', title, xname, ycol, None, True)
        for t in use:
            G.dots(ch, t, t03, xcol, ycol, t03.block(t), TYPE_COLOR[t])
        G.bounds(ch, max(t03.vmax(t, [ycol]) or 0 for t in use))
        G.place(ch)
        return True

    # ------------------------------------------------------------------------------------------------------------------
    # 1. 요청 유입 및 처리량
    # ------------------------------------------------------------------------------------------------------------------
    G.area('요청 유입 및 처리량', [
        '설정한 부하가 실제로 발생했는지, 서버가 유입된 요청을 처리했는지, 거래 성공 처리량이 얼마인지를 본다. 실패 처리량과 비정상 응답 처리량은 「응답 결과 및 오류」 영역에서 본다.',
        f'원본: {tref("요청 및 처리량 시계열(1초 집계)")}. 목표 요청 발생률은 {tref("실행 정보")}의 「실행 기록: 유형별 초당 요청 수」에 요청 유형 수 {len(BOTH)}를 곱한 값이고, 설정값이 없으면 그 계열을 만들지 않는다.',
        '1초 구간의 수신율과 완료 처리량의 차이만으로 요청 유실 여부를 정하지 않는다.'])
    KC, KS = (TYPE_ALL, PT_C), (TYPE_ALL, PT_S)
    has_c = t04 is not None and t04.block(KC) and t04.has_values(KC, '요청 발생 수(건)')
    time_chart(f'{GN["c_rate"]} · {TYPE_ALL}', '초당 요청 수(요청/초)',
               [('실제 요청 발생률', t04, KC, '요청 발생 수(건)', C_ALL, None), ('요청 완료 처리량', t04, KC, '요청 종료 수(건)', C_DONE, None)],
               target_rate() if has_c else None)
    time_chart(f'{GN["s_rate"]} · {TYPE_ALL}', '초당 요청 수(요청/초)',
               [('서버 요청 수신율', t04, KS, '서버 요청 수신 수(건)', C_ALL, None), ('서버 요청 완료 처리량', t04, KS, '서버 요청 완료 수(건)', C_DONE, None)], need_web=True)
    time_chart(f'{GN["tx"]} · {TYPE_ALL}', '초당 거래 수(거래/초)',
               [('거래 커밋 확인 처리량', t04, KS, '커밋 완료 확인 수(건)', C_ALL, None), ('거래 성공 처리량', t04, KS, '업무 성공 확인 수(건)', C_OK, None)], need_web=True)
    time_chart(GN['t_done'], '초당 요청 수(요청/초)', [(t, t04, (t, PT_S), '서버 요청 완료 수(건)', TYPE_COLOR[t], None) for t in BOTH], need_web=True)
    time_chart(GN['t_ok'], '초당 거래 수(거래/초)', [(t, t04, (t, PT_S), '업무 성공 확인 수(건)', TYPE_COLOR[t], None) for t in BOTH], need_web=True)

    # ------------------------------------------------------------------------------------------------------------------
    # 2. 응답 성능
    # ------------------------------------------------------------------------------------------------------------------
    G.area('응답 성능', [
        '부하가 발생하는 동안의 응답 시간 변화, 개별 요청의 응답 시간 분포, 요청 유형별 응답 시간 차이를 본다.',
        f'원본: {tref("응답 시간 시계열")}(요청 결과 {RES_ALL}의 열), {tref("요청별 측정결과")}, {tref("응답 시간 통계")}(요청 발생 구간, 요청 결과 {RES_ALL}).',
        '시계열의 P95는 1초 구간 안의 요청으로 구한 값이어서 표본 수가 적으면 그 구간의 최댓값에 가깝다. 요청 발생 구간 전체의 P95는 요청 유형별 비교 그래프에 있다. 최대 응답 시간은 개별 요청 산점도와 보조 표에서 본다.',
        '개별 요청 산점도는 요청 1건당 점 1개다. 클라이언트는 요청 시작 시점, 서버는 서버 수신 시점의 경과 시간이 가로축이다.'])
    # 원본 표에는 요청 결과마다 같은 이름의 열(표본 수, Mean, P95, Max)이 있다. 열 이름으로 찾으면 첫 열 묶음인 RES_ALL의 열이 잡힌다.
    assert RT_SERIES_RES[0] == RES_ALL
    for pt, name, yname in ((PT_C, GN['c_rt'], '클라이언트 응답 시간(ms)'), (PT_S, GN['s_rt'], '서버 처리 시간(ms)')):
        time_chart(f'{name} · {TYPE_ALL} · 1초 집계', yname,
                   [('Mean', t052, (pt, TYPE_ALL), 'Mean(ms)', C_ALL, None), ('P95', t052, (pt, TYPE_ALL), 'P95(ms)', C_ALL_SUB, 'dash')])
    dot_chart(GN['c_dot'], '요청 시작 경과 시간(초; 부하 시작 기준)', '클라이언트 응답 시간(ms)', '요청 시작 시점의 경과 시간(초)')
    dot_chart(GN['s_dot'], '서버 수신 경과 시간(초; 부하 시작 기준)', '서버 처리 시간(ms)', '서버 수신 시점의 경과 시간(초)')
    G.endrow()
    r0 = sh.r
    for side, (pt, name, yname) in enumerate(((PT_C, GN['c_cmp'], '클라이언트 응답 시간(ms)'), (PT_S, GN['s_cmp'], '서버 처리 시간(ms)'))):
        stat_compare(r0, side * G.RIGHT, f'{name} · 요청 발생 구간', f'「{name}」 그래프의 보조 표 · 요청 발생 구간 · 요청 결과 {RES_ALL} · 단위 ms(표본 수는 건)', t051,
                     lambda t, pt=pt: find(t051, lambda row: row[1] == SEG_LOAD and row[2] == t and row[3] == pt and row[4] == RES_ALL), yname)
    sh.r = r0 + 9 + G.ROWS_PER

    # ------------------------------------------------------------------------------------------------------------------
    # 3. 미완료 요청 및 해소
    # ------------------------------------------------------------------------------------------------------------------
    G.area('미완료 요청 및 해소', [
        '미완료 요청 수가 부하 발생 중에 누적되는지와 부하 발생 종료 뒤에 해소되는지를 본다. 요청이 지연·미완료로 분류된 건수는 「지연 및 미완료 이상 현상」 영역에서 본다.',
        '클라이언트 미완료 요청 수 = 누적 요청 시작 수 − 누적 요청 종료 수. 서버 미완료 요청 수 = 누적 요청 수신 수 − 누적 요청 응답 수. 개별 요청의 시작·종료(서버는 수신·응답) 시각마다 값을 갱신했고, 같은 시각의 기록은 합쳐서 한 번에 반영했다.',
        f'원본: {tref("요청별 측정결과")}의 시각으로 만든 보조 데이터(이 시트 오른쪽의 「그래프 생성용 보조 데이터」)와 {tref("미완료 요청 및 해소")}. 대상은 {TYPE_ALL}이다.',
        '각 측정 지점에서 확인되는 미완료 상태이며 서버 내부 대기열의 길이가 아니다. 아래 보조 표의 값은 원본 표의 해당 셀을 참조한다.'])
    r0 = sh.r
    info_cols = ['최대 미완료 수(건)', '부하 발생 종료 시 미완료 요청 수(건)', '관측 종료 시 미완료 요청 수(건)', '부하 발생 종료 후 해소 시간(초)', '해소 상태']
    for side, (pt, name) in enumerate(((PT_C, GN['c_inf']), (PT_S, GN['s_inf']))):
        c0 = side * G.RIGHT
        title = f'{name} · {TYPE_ALL}'
        ws.write_string(r0, c0, f'「{name}」 그래프의 보조 표 · {TYPE_ALL}', book.f_note)
        ws.merge_range(r0 + 1, c0, r0 + 1, c0 + 2, '항목', book.f_head)
        ws.write_string(r0 + 1, c0 + 3, '값', book.f_head)
        idx = find(t024, lambda row: row[1] == pt and row[2] == TYPE_ALL)
        for k, col in enumerate(info_cols):
            ws.merge_range(r0 + 2 + k, c0, r0 + 2 + k, c0 + 2, '최대 미완료 요청 수(건)' if k == 0 else col, book.f_text)
            if t024 is not None:
                G.link_ref(r0 + 2 + k, c0 + 3, t024, idx, col)
        ser = inflight_series(1 + side, pt)
        if ser:
            ch = G.new('scatter', title, XN, '미완료 요청 수(건)', 'straight', True)
            G.line_rc(ch, '미완료 요청 수', ser[0], ser[1], C_ALL, None, 1.5)
            G.bounds(ch, ser[2])
            G.place_at(ch, r0 + 8, c0)
        else:
            G.skip_at(title, NO_DATA, r0 + 8, c0)
    sh.r = r0 + 8 + G.ROWS_PER

    # ------------------------------------------------------------------------------------------------------------------
    # 4. 애플리케이션 내부 처리 시간
    # ------------------------------------------------------------------------------------------------------------------
    G.area('애플리케이션 내부 처리 시간', [
        '서버 처리 시간이 어느 내부 처리 구간에서 소비되는지와 요청 유형별 구성 차이를 본다.',
        f'원본: {tref("평균 처리 시간 구성")}(요청 발생 구간). 네 처리 구간의 시간이 모두 산출된 요청만으로 구한 평균이다. 아래 보조 표의 값은 원본 표의 해당 셀을 참조한다.'])
    r0 = sh.r
    title = f'{GN["proc"]} · 요청 발생 구간'
    ws.write_string(r0, 0, f'「{GN["proc"]}」 그래프의 보조 표 · 요청 발생 구간 · 평균 서버 처리 시간과 유효 표본 수는 그래프에 넣지 않았다', book.f_note)
    cols8 = [(f'{p}(ms)', f'평균 {p}(ms)') for p in PROC] + [(f'평균 {PROC_TOTAL}(ms)', f'평균 {PROC_TOTAL}(ms)'), ('유효 표본 수(건)', '네 구간 모두 유효한 요청 수(건)')]
    for i, hname in enumerate(['요청 유형'] + [h for h, _ in cols8]):
        ws.write_string(r0 + 1, i, hname, book.f_head)
    charted = False
    for k, t in enumerate(TYPES):
        ws.write_string(r0 + 2 + k, 0, t, book.f_text)
        idx = find(t082, lambda row: row[1] == SEG_LOAD and row[2] == t)
        for j, (_, col) in enumerate(cols8):
            ok = G.link_ref(r0 + 2 + k, 1 + j, t082, idx, col) if t082 is not None else False
            charted = charted or (ok and j < len(PROC))
    if charted:
        ch = G.new('column', title, '요청 유형', '평균 처리 시간(ms)', 'stacked')
        for j, p in enumerate(PROC):
            G.bar_rc(ch, p, [sh.name, r0 + 2, 0, r0 + 4, 0], [sh.name, r0 + 2, 1 + j, r0 + 4, 1 + j], PROC_COLOR[j])
        G.place_at(ch, r0 + 6, 0)
    else:
        G.skip_at(title, NO_DATA, r0 + 6, 0)
    sh.r = r0 + 6 + (G.ROWS_PER if charted else 2)

    # ------------------------------------------------------------------------------------------------------------------
    # 5. 잠금 성능
    # ------------------------------------------------------------------------------------------------------------------
    G.area('잠금 성능', [
        '잠금 대기 시간과 잠금 보유 시간을 따로 본다. 두 지표는 값의 크기가 달라 그래프를 나눴고 세로축 범위도 그래프마다 다르다.',
        f'원본: {tref("처리 구간별 시간 통계")}(요청 발생 구간), {tref("요청별 측정결과")}. 통계 비교 그래프의 보조 표 값은 원본 표의 해당 셀을 참조한다.',
        '개별 요청 산점도는 요청 1건당 점 1개이고, 가로축은 잠금 획득 시도 시각이 아니라 서버 수신 시점의 경과 시간이다.'])
    r0 = sh.r
    for side, (name, proc) in enumerate(((GN['w_cmp'], PROC[1]), (GN['h_cmp'], PROC[2]))):
        stat_compare(r0, side * G.RIGHT, f'{name} · 요청 발생 구간', f'「{name}」 그래프의 보조 표 · 요청 발생 구간 · 단위 ms(표본 수는 건)', t081,
                     lambda t, proc=proc: find(t081, lambda row: row[1] == SEG_LOAD and row[2] == t and row[3] == proc), f'{proc}(ms)')
    sh.r = r0 + 9 + G.ROWS_PER
    XS = '서버 수신 경과 시간(초; 부하 시작 기준)'
    dot_chart(GN['w_dot'], XS, f'{PROC[1]}(ms)', '서버 수신 시점의 경과 시간(초)')
    dot_chart(GN['h_dot'], XS, f'{PROC[2]}(ms)', '서버 수신 시점의 경과 시간(초)')

    # ------------------------------------------------------------------------------------------------------------------
    # 6. 상품별 잠금 성능
    # ------------------------------------------------------------------------------------------------------------------
    TOP = 10
    G.area('상품별 잠금 성능', [
        '잠금 대기가 일부 상품에 집중되는지를 본다.',
        f'원본: {tref("상품별 잠금 통계")}(요청 발생 구간). 요청 유형마다 잠금 대기 시간 Max가 큰 순서로 상위 {TOP}개 상품을 골랐다. Max가 같으면 상품 ID가 작은 상품이 앞이다.',
        '상품별 표본 수가 적으면 P95와 P99가 최댓값에 가까워지므로 Mean과 Max를 썼다. 아래 보조 표의 값은 원본 표의 해당 셀을 참조한다.'])
    r0 = sh.r
    wn, wmean, wmax = f'{PROC[1]} 표본 수', f'{PROC[1]} Mean(ms)', f'{PROC[1]} Max(ms)'
    for side, t in enumerate(BOTH):
        c0 = side * G.RIGHT
        title = f'{GN["top"]} — {t} · 요청 발생 구간'
        ws.write_string(r0, c0, f'「{GN["top"]} — {t}」 그래프의 보조 표 · 요청 발생 구간 · {PROC[1]} Max 기준 상위 {TOP}개', book.f_note)
        for i, hname in enumerate(('순위', '상품 ID', '요청 수(건)', '표본 수(건)', f'평균 {PROC[1]}(ms)', f'최대 {PROC[1]}(ms)')):
            ws.write_string(r0 + 1, c0 + i, hname, book.f_head)
        cand = [i for i, row in enumerate(rows_of(t091)) if row[1] == SEG_LOAD and row[2] == t and isinstance(row[t091.h[wmax]], (int, float))]
        cand.sort(key=lambda i: (-t091.rows[i][t091.h[wmax]], len(str(t091.rows[i][3])), str(t091.rows[i][3])))
        top = cand[:TOP]
        for k, i in enumerate(top):
            ws.write_number(r0 + 2 + k, c0, k + 1, book.f_int)
            for j, col in enumerate(('상품 ID', '요청 수(건)', wn, wmean, wmax)):
                G.link_ref(r0 + 2 + k, c0 + 1 + j, t091, i, col)
        if top:
            r1 = r0 + 1 + len(top)
            ch = G.new('bar', title, '상품 ID', f'{PROC[1]}(ms)', reverse=True)
            G.bar_rc(ch, f'평균 {PROC[1]}', [sh.name, r0 + 2, c0 + 1, r1, c0 + 1], [sh.name, r0 + 2, c0 + 4, r1, c0 + 4], C_WAIT_SUB)
            G.bar_rc(ch, f'최대 {PROC[1]}', [sh.name, r0 + 2, c0 + 1, r1, c0 + 1], [sh.name, r0 + 2, c0 + 5, r1, c0 + 5], C_WAIT)
            G.place_at(ch, r0 + 3 + TOP, c0)
        else:
            G.skip_at(title, NO_DATA, r0 + 3 + TOP, c0)
    sh.r = r0 + 3 + TOP + G.ROWS_PER

    # ------------------------------------------------------------------------------------------------------------------
    # 7. 응답 결과 및 오류
    # ------------------------------------------------------------------------------------------------------------------
    G.area('응답 결과 및 오류', [
        '응답 실패가 발생한 시점과 규모, 오류 유형, 클라이언트와 서버의 응답 판정 차이를 본다.',
        f'원본: {tref("응답 결과 요약")}(요청 발생 구간), {tref("응답률·오류율 시계열")}, {tref("오류 유형·코드별 집계")}. 아래 요약 표의 값은 원본 표의 해당 셀을 참조한다.',
        '그래프는 실패한 요청이 1건 이상 있을 때만 만든다. 한 요청이 여러 오류 유형에 해당하면 유형마다 1건씩 집계하므로, 오류 유형별 발생 건수를 더한 값은 실패 요청 수와 다를 수 있다.'])
    ws.write_string(sh.r, 0, '응답 결과 요약 · 요청 발생 구간', book.f_note)
    sum_cols = ['정상 응답률(%)', '오류율(%)', '정상 수(건)', '실패 수(건)', '결과 확인 불가 수(건)']
    for i, hname in enumerate(['요청 유형', '측정 지점'] + sum_cols):
        ws.write_string(sh.r + 1, i, hname, book.f_head)
    k = 0
    for t in TYPES:
        for pt in (PT_C, PT_S):
            ws.write_string(sh.r + 2 + k, 0, t, book.f_text)
            ws.write_string(sh.r + 2 + k, 1, pt, book.f_text)
            idx = find(t061, lambda row: row[1] == SEG_LOAD and row[2] == t and row[3] == pt)
            for j, col in enumerate(sum_cols):
                if t061 is not None:
                    G.link_ref(sh.r + 2 + k, 2 + j, t061, idx, col, book.f_pct if '(%)' in col else book.f_int)
            k += 1
    sh.r += 2 + k + 1
    err_titles = [GN['e_rate'], GN['e_cnt'], GN['e_type']]
    fails = {pt: blk_sum(t062, (TYPE_ALL, pt), '실패 수(건)') for pt in (PT_C, PT_S)}
    if not ctx.has_web:
        fails[PT_S] = None    # 웹 애플리케이션 로그가 없으면 원본 표의 서버 건수 0은 미산출이다
    if any(v for v in fails.values()):
        pts_ok = [pt for pt in (PT_C, PT_S) if fails[pt] is not None]
        time_chart(f'{GN["e_rate"]} · {TYPE_ALL} · 1초 집계', '오류율(%)',
                   [(f'{pt} 오류율', t062, (TYPE_ALL, pt), '오류율(%)', C_ERR if pt == PT_C else C_ERR_SUB, None if pt == PT_C else 'dash') for pt in pts_ok])
        time_chart(f'{GN["e_cnt"]} · {TYPE_ALL} · 1초 집계', '실패 요청 수(건)',
                   [(f'{pt} 실패 요청 수', t062, (TYPE_ALL, pt), '실패 수(건)', C_ERR if pt == PT_C else C_ERR_SUB, None if pt == PT_C else 'dash') for pt in pts_ok])
        G.endrow()
        # 오류 유형별 발생 건수: 발생 건수가 0건인 오류 유형을 뺀 보조 표(원본 표의 셀을 수식으로 참조)를 원본으로 쓴다.
        e = t063.get(TYPE_ALL)
        seg_i = SEGS_LOAD.index(SEG_LOAD)
        cc, cs = 1 + 2 * (seg_i * 2), 1 + 2 * (seg_i * 2 + 1)
        title = f'{GN["e_type"]} · {SEG_LOAD} · {TYPE_ALL}'
        r0 = sh.r
        ws.write_string(r0, 0, f'「{GN["e_type"]}」 그래프의 보조 표 · {SEG_LOAD} · {TYPE_ALL} · 발생 건수가 0건인 오류 유형은 뺐다', book.f_note)
        for i, hname in enumerate(('오류 유형', f'{PT_C} 발생 건수(건)', f'{PT_S} 발생 건수(건)')):
            ws.write_string(r0 + 1, i, hname, book.f_head)
        use = [i for i in range(min(len(ERR_TYPES), e.n if e is not None else 0))
               if any(isinstance(e.rows[i][c], (int, float)) and e.rows[i][c] > 0 for c in (cc, cs))]
        for k, i in enumerate(use):
            G.link(r0 + 2 + k, 0, e.sheet, e.absrow[i], 0, e.rows[i][0])
            G.link(r0 + 2 + k, 1, e.sheet, e.absrow[i], cc, e.rows[i][cc], book.f_int)
            G.link(r0 + 2 + k, 2, e.sheet, e.absrow[i], cs, e.rows[i][cs], book.f_int)
        if use:
            r1 = r0 + 1 + len(use)
            ch = G.new('bar', title, '오류 유형', '발생 건수(건)', reverse=True)
            G.bar_rc(ch, PT_C, [sh.name, r0 + 2, 0, r1, 0], [sh.name, r0 + 2, 1, r1, 1], C_ERR)
            G.bar_rc(ch, PT_S, [sh.name, r0 + 2, 0, r1, 0], [sh.name, r0 + 2, 2, r1, 2], C_ERR_SUB)
            G.count_unit(ch, max(e.rows[i][c] for i in use for c in (cc, cs) if isinstance(e.rows[i][c], (int, float))))
            G.place_at(ch, r0 + 3 + len(use), 0)
            sh.r = r0 + 3 + len(use) + G.ROWS_PER
        else:
            G.skip_at(title, NO_DATA, r0 + 3, 0)
            sh.r = r0 + 5
    elif any(v is None for v in fails.values()):
        why = '응답 결과가 미산출인 측정 지점이 있어 실패한 요청이 있었는지 확인하지 못함'
        for t in err_titles:
            G.skip(t, why)
        G.endrow()
    else:
        G.omit(err_titles, '실패한 요청이 없어')

    # ------------------------------------------------------------------------------------------------------------------
    # 8. 지연 및 미완료 이상 현상
    # ------------------------------------------------------------------------------------------------------------------
    G.area('지연 및 미완료 이상 현상', [
        '오류로 종료되지는 않았지만 처리가 지연되었거나 끝까지 완료되지 않은 요청이 언제, 어느 분류로 발생했는지를 본다. 특정 시점의 미완료 요청 수는 「미완료 요청 및 해소」 영역에서 본다.',
        f'원본: {tref("지연·미완료 요청 요약")}({SEG_LOAD}), {tref("지연·미완료 요청 시계열(1초 집계)")}. 시계열의 가로축은 요청 시작 시각(JTL 기록이 없으면 서버 요청 수신 시각)이 속한 1초 구간이다. 아래 요약 표의 값은 원본 표의 해당 셀을 참조한다.',
        '그래프는 그 그래프의 분류에 해당하는 요청이 1건 이상 있을 때만 만든다. 한 요청이 여러 분류에 해당하면 분류마다 1건씩 집계하므로 분류별 건수를 더하지 않는다.'])
    ws.write_string(sh.r, 0, f'지연·미완료 요청 요약 · {SEG_LOAD}', book.f_note)
    ws.write_string(sh.r + 1, 0, '분류', book.f_head)
    for j, t in enumerate(TYPES):
        ws.write_string(sh.r + 1, 1 + 2 * j, f'{t} 발생 건수(건)', book.f_head)
        ws.write_string(sh.r + 1, 2 + 2 * j, f'{t} 비율(%)', book.f_head)
    seg_c = 1 + 2 * SEGS_LOAD.index(SEG_LOAD)
    labels = DELAY_TYPES + ['전체 요청 수(건)']
    for k, label in enumerate(labels):
        ws.write_string(sh.r + 2 + k, 0, label, book.f_text)
        for j, t in enumerate(TYPES):
            d = t071.get(t)
            if d is not None and k < d.n:
                G.link(sh.r + 2 + k, 1 + 2 * j, d.sheet, d.absrow[k], seg_c, d.rows[k][seg_c], book.f_int)
                G.link(sh.r + 2 + k, 2 + 2 * j, d.sheet, d.absrow[k], seg_c + 1, d.rows[k][seg_c + 1], book.f_pct)
    sh.r += 2 + len(labels) + 1
    none_names = []
    for name, kinds in ((GN['d_slow'], [DL_SLOW]), (GN['d_srv'], [DL_NO_RECV, DL_NO_RESP, DL_NO_TX]), (GN['d_cli'], [DL_NO_JTL])):
        sums = {d: blk_sum(t072, TYPE_ALL, f'{d}(건)') for d in kinds}
        title = f'{name} · {TYPE_ALL} · 1초 집계'
        if any(v for v in sums.values()):
            time_chart(title, '요청 수(건)', [(d, t072, TYPE_ALL, f'{d}(건)', DELAY_COLOR[d], None) for d in kinds if sums[d] is not None])
        elif any(v is None for v in sums.values()):
            G.skip(title, '원본 표의 분류별 건수가 미산출이어서 해당 요청이 있었는지 확인하지 못함')
        else:
            none_names.append(name)
    if none_names:
        G.omit(none_names, '해당하는 요청이 없어')
    G.endrow()

    # ---- 분석 영역 목차: 영역 제목으로 가는 링크, 만든 그래프 수, 제목의 행 번호
    for k, (name, row, n) in enumerate(G.areas):
        ws.write_url(toc_row + k, 0, f"internal:'{sh.name}'!A{row + 1}", G.f_link, f'{k + 1}. {name}')
        ws.write_number(toc_row + k, 1, n, book.f_int)
        ws.write_string(toc_row + k, 2, f'{row + 1}행', book.f_text)
    assert len(G.areas) == N_AREAS
    return G


# ----------------------------------------------------------------------------------------------------------------------
# Excel 파일 쓰기
# ----------------------------------------------------------------------------------------------------------------------
def write_workbook(ctx, T, out_path):
    book = Book(out_path)
    tl, run_id, val = ctx.tl, ctx.run_id, ctx.val
    names = list(SHEETS.values())
    purposes = ['해당 실행의 집계 기준 및 입력 자료 식별', '주요 성능 결과를 전체·요청 유형별·측정 구간별로 조회', '모든 요청 단위 집계 및 그래프의 원본 데이터 제공',
                '시간 구간별 요청 유입 규모와 실제 완료·성공 처리량 확인', '응답 시간 분포 및 시간별 변화 확인', '정상·실패 비율, 오류 유형 및 해당 요청 식별',
                '처리가 지연되었거나 끝까지 완료되지 않은 요청의 집계와 식별', '서버 처리 시간 중 각 내부 처리 구간의 비중 및 지연 분포 확인',
                '같은 상품에 대한 요청의 접수 순서와 락 획득 순서를 비교하고, 순서가 바뀌어 거래 기회를 잃은 요청을 확인',
                '상품별 거래 요청 분포 및 잠금 관련 시간 비교', '측정 종료 후 DB 상태가 서버 로그에 기록된 업무 결과와 일치하는지 검증', '주요 성능 지표의 Excel 그래프 제공']
    assert len(names) == len(purposes)
    S = {n[:2]: book.sheet(n, p) for n, p in zip(names, purposes)}
    refs = {}
    BLANK = '숫자 열의 빈칸은 미산출(표본 수 또는 분모가 0이거나 해당 기록·입력 자료 없음)이고 0과 다르다.'

    def put(sheet_no, name, unit, basis=None, groups=None, key=None, graphs=None, split=True, by_point=None, types=None, legend=None):
        """표를 시트에 쓴다. 제목은 「표 이름 — 행 기준」이고, 이 표를 원본으로 쓰는 그래프가 있으면 기준 줄에 그 그래프 이름을 적는다.
        「요청 유형」 열이 있는 집계 표는 요청 유형(수락+결제 합계, 가격 제안 수락, 등록 가격 결제)마다 표 하나씩으로 나눠 쓴다.
        types = [요청 유형, ...]을 주면 그 요청 유형의 표만 쓴다(측정 지점별로 나누지 않는 표에만 적용).
        by_point = {측정 지점: [남길 열 묶음 이름]}을 주면 측정 지점별로도 나누고, 그 측정 지점의 열 묶음만 둔다.
        by_point = [측정 지점, ...]처럼 목록만 주면 열은 그대로 두고 측정 지점별로만 나눈다.
        요청 1건당 1행인 표는 split=False로 나누지 않는다.
        legend = [(열 이름, 설명), ...]을 주면 요청 유형별 표 묶음의 기준 줄 아래, 첫 표 앞에 열 이름 설명 표를 둔다."""
        sh = S[sheet_no]
        title = f'{tname(name)} — {unit}' if unit else tname(name)
        lines = [basis] if isinstance(basis, str) else list(basis or [])
        if graphs:
            lines.append(f'{SHEETS["12"]} 시트의 ' + ', '.join(f'「{g}」' for g in graphs) + ' 그래프가 이 표를 원본으로 쓴다.')
        if name not in T:
            sh.table(title, '미산출: 입력 자료 없음', ['상태'], [])
            return None
        h, rows = T[name]
        if not (split and '요청 유형' in h):
            ref = sh.table(title, lines, h, rows, groups, key)
        else:
            tcol = h.index('요청 유형')
            parts = []
            if not by_point:
                use_types = list(types or TYPES)
                sh.heading(f'{title} · 요청 유형별 표 {len(use_types)}개', lines)
                if legend:
                    sh.legend(legend)
                for t in use_types:
                    parts.append(sh.table(f'{tname(name)} · 요청 유형: {t}', None, h, [r for r in rows if r[tcol] == t], groups, key))
            else:
                pcol = h.index('측정 지점')
                if not isinstance(by_point, dict):
                    by_point = {pt: None for pt in by_point}
                starts, c = {}, 0
                for gname, n in groups or []:
                    starts[gname] = (c, n)
                    c += n
                sh.heading(f'{title} · 요청 유형·측정 지점별 표 {len(TYPES) * len(by_point)}개', lines)
                for t in TYPES:
                    for pt, keep in by_point.items():
                        cols = list(range(len(h))) if keep is None else [starts[g][0] + k for g in keep for k in range(starts[g][1])]
                        sub = [[r[i] for i in cols] for r in rows if r[tcol] == t and r[pcol] == pt]
                        parts.append(sh.table(f'{tname(name)} · 요청 유형: {t} · 측정 지점: {pt}', None, [h[i] for i in cols], sub,
                                              groups if keep is None else [(g, starts[g][1]) for g in keep], key))
            ref = TRefGroup(parts)
        refs[name] = ref
        return ref

    H = lambda name, col: T[name][0].index(col)

    # 01_측정환경및조건
    s = S['01']
    s.text(BLANK)
    s.r += 1
    for name, unit, h in (('실행 정보', '정보 항목별 1행', ['항목', '값', '단위', '데이터 출처']),
                          ('측정 구간', '측정 지점·구간별 1행', ['측정 지점', '측정 구간'] + INFO_H + ['시계 기준']),
                          ('준비 데이터', '준비 항목별 1행', ['요청 유형', '준비 항목', '실제 준비 건수 또는 값', '단위', '준비 결과']),
                          ('입력 자료', '입력 파일별 1행', ['자료 유형', '파일명', '실행 ID', '사용 시트 또는 기록 범위', '확인 상태'])):
        basis = None
        if name == '측정 구간':
            basis = '구간은 시작 시각을 포함하고 종료 시각을 제외한다. 시작 후 경과 시간(초)은 그 측정 지점의 부하 발생 시작 시각부터 구간 시작 시각까지의 시간이다.'
        refs[name] = s.table(f'{name} — {unit}', basis, h, ctx.t01[name])
    # 02_측정결과요약
    s = S['02']
    s.text(BLANK)
    s.r += 1
    put('02', '요청 및 처리량', '측정 구간별 1행', '발생·수신·종료·응답·커밋 건수는 각 기록 시각이 속한 측정 구간에 넣었다. 처리량 = 건수 ÷ 구간 길이(초). 거래 성공은 커밋완료 시각 기준이다.')
    put('02', '응답 시간', '측정 구간·측정 지점·요청 결과별 1행, 단위 ms', '클라이언트는 요청 시작 시각, 서버는 요청 수신 시각이 속한 측정 구간에 넣었다. 클라이언트 = JTL elapsed, 서버 = (요청응답 nanoTime − 요청수신 nanoTime) ÷ 1,000,000.')
    put('02', '응답 및 거래 결과', '측정 구간·측정 지점별 1행',
        ['구간 안에 시작(클라이언트)하거나 수신(서버)한 요청의 최종 결과다. 정상 응답률·오류율의 분모는 종료·응답 수다.',
         '거래 결과(커밋·롤백, 업무 성공·실패·미확인, 거래 성공률)는 거래 요청별 1건으로 측정해 서버 행에만 기록한다. 대상은 JTL과 서버 로그에 있는 거래 요청 전체이고, 서버 수신 시각(수신 기록이 없으면 JTL 요청 시작 시각)이 속한 구간에 넣었다. 거래 성공률의 분모는 업무 성공·실패·미확인 수의 합이다.'])
    put('02', '미완료 요청 및 해소', '측정 지점별 1행', '최대 미완료 수는 개별 요청의 시작·종료(서버는 수신·응답) 시각마다 계산한 값의 최댓값이다. 해소는 미완료 요청 수가 0건이 된 것이다. 부하 발생 종료 후 해소 시간(초)은 부하 발생 종료 시각부터 미완료 요청 해소 시각까지다.')
    put('02', '내부 처리 및 SQL', '측정 구간·지표별 1행', '서버 요청 수신 시각이 속한 측정 구간의 요청이 대상이다. 요청당 SQL 지표는 SQL 기록이 대응된 요청의 statement 기록만 측정한다.')
    rows = []
    for label, attr in (('로그 기반 정합성 검증(요청 단위)', 'log_check'), ('DB 상태 정합성 검증(요청 단위)', 'db_check')):
        c = Counter(getattr(r, attr) for r in ctx.reqs)
        rows.append([label, len(ctx.reqs), c[V_OK], c[V_BAD], c[V_UNK]])
    obj = Counter(v['res'] for v in ctx.verify_rows if v['req'] is None)
    if obj:
        rows.append(['DB 상태 정합성 검증(상품·회원 단위)', sum(obj.values()), obj[V_OK], obj[V_BAD], obj[V_UNK]])
    for item, total, ok, bad, unk, _ in val.sum:
        if not item.startswith('거래 정합성: 로그 기반') and not item.startswith('거래 정합성: DB 상태'):
            rows.append(['데이터 검증 · ' + item, total, ok, bad, unk])
    refs['정합성·데이터 검증'] = s.table('정합성·데이터 검증 — 검증 유형별 1행', '「데이터 검증 · 」으로 시작하는 행은 입력 자료의 대응·누락·중복과 집계값을 검증한 결과이고, 일치 수는 문제가 없는 대상 수다.',
                                  ['검증 구분', '확인 대상 수(건)', '일치 수(건)', '불일치 수(건)', '미확인 수(건)'], rows)
    # 별첨: 02에서 서버 로그의 잠금 단계에 의존하는 항목을 시트의 맨 아래에 적는다. 표와 값에는 영향이 없다.
    s.text('별첨: 「내부 처리 및 SQL」 표의 잠금 획득 시도 전 처리 시간, 잠금 대기 시간, 잠금 보유 시간, 잠금 해제 후 처리 시간과 「정합성·데이터 검증」 표의 「로그 단계: 필수 단계 존재」, 「로그 단계: 순서」, '
           '「내부 처리 시간: 네 처리 구간 합계와 서버 처리 시간 대조」, 「SQL 및 DB: 기존 요청별 시간 집계값 대조」는 서버 로그의 잠금요구·잠금획득·잠금해제 단계로 산출한다. 동시성 제어 방식을 바꾸면 이 항목은 수정 대상이다.')
    # 03_요청별측정결과
    s = S['03']
    s.text(BLANK)
    s.r += 1
    put('03', '요청별 측정결과', '거래 요청 1건당 1행',
        '경과 시간은 각 측정 지점의 부하 발생 시작 시각 기준이다. 클라이언트 시각은 부하 발생기 시계, 서버 시각은 서버 시계다. 행은 요청 유형, 요청 시작 시각 순서다.',
        [('식별 정보', 9), ('요청 정보', 3), ('클라이언트 시각', 4), ('서버 시각', 8), ('측정 구간', 4), ('클라이언트 응답', 5), ('서버 응답', 2), ('응답 결과 분류', 3),
         ('응답 시간', 5), ('내부 처리 시간', 4), ('SQL 실행', 7), ('거래 결과', 5), ('검증 정보', 6)], key=lambda r: r[2], graphs=GRAPH_USE['요청별 측정결과'], split=False)
    # 별첨: 03에서 서버 로그의 잠금 단계에 의존하는 열을 시트의 맨 아래에 적는다. 표와 값에는 영향이 없다.
    s.text('별첨: 잠금요구 시각, 잠금획득 시각, 잠금해제 시각 열과 잠금 획득 시도 전 처리 시간, 잠금 대기 시간, 잠금 보유 시간, 잠금 해제 후 처리 시간 열, 단계 누락 열은 '
           '서버 로그의 잠금요구·잠금획득·잠금해제 단계로 산출한다. 동시성 제어 방식을 바꾸면 이 항목은 수정 대상이다.')
    # 04_요청및처리량
    s = S['04']
    s.text(BLANK)
    s.r += 1
    g04 = [('집계 구분', 3), ('구간 정보', 4), ('구간 식별', 1), ('클라이언트 건수', 5), ('서버 건수', 5), ('거래 건수', 2)]
    b04 = ['구간 배정은 발생·수신·종료·응답·커밋 각각의 기록 시각이다. 클라이언트 표에는 JMeter가 기록한 건수를, 서버 표에는 서버 로그의 건수와 거래 건수를 둔다.',
           '1초 단위로 집계하므로 각 건수는 그 1초의 초당 처리량과 같다. 시작 후 경과 시간(초)은 그 측정 지점의 부하 발생 시작 시각부터 구간 시작 시각까지의 시간이다. 측정 구간은 구간 시작 시각이 속한 구간이다.']
    k04 = lambda r: (r[2], r[H('요청 및 처리량 시계열(1초 집계)', '측정 지점')])
    p04 = {PT_C: ['집계 구분', '구간 정보', '구간 식별', '클라이언트 건수'],
           PT_S: ['집계 구분', '구간 정보', '구간 식별', '서버 건수', '거래 건수']}
    put('04', '요청 및 처리량 시계열(1초 집계)', '구간 시작 시각별 1행', b04, g04, k04, graphs=GRAPH_USE['요청 및 처리량 시계열(1초 집계)'], by_point=p04)
    put('04', '서버 수신 확인', '측정 구간별 1행', '해당 구간에 시작한 JTL 요청 가운데 서버 요청수신 로그가 확인된 요청의 수와 비율이다.')
    # 05_응답시간
    s = S['05']
    s.text(BLANK)
    s.r += 1
    put('05', '응답 시간 통계', '측정 구간·측정 지점·요청 결과별 1행, 단위 ms',
        '클라이언트는 요청 시작 시각, 서버는 요청 수신 시각이 속한 측정 구간에 넣었다(이후 완료된 결과 포함). 결과 확인 불가 수는 그 구간 요청 가운데 정상·실패로 판정하지 못한 요청 수다.', graphs=GRAPH_USE['응답 시간 통계'])
    lines05 = ['요청 발생 구간에 시작한 요청을 JMeter가 측정한 응답 시간으로 나누었다. 1초 이하는 목표 응답 시간 안에 응답받은 요청이고, 비율은 요청 유형별 요청 수로 나눈 값이다.',
               '10초 이상에는 응답 제한 시간 10초를 초과해 JMeter가 응답을 받지 못한 요청이 포함된다. 이 요청의 응답 시간은 약 10초로 기록되므로 실제 서버 처리 시간은 더 길 수 있다.']
    if getattr(ctx, 'no_resp_before_long', 0):
        lines05.append(f'HTTP 응답을 받지 못하고 10초 전에 끝난 요청(연결 실패 등) {ctx.no_resp_before_long}건은 실패할 때까지 걸린 시간에 따라 1초 이하 또는 1초 초과 10초 미만에 포함되어 있다.')
    put('05', '응답 시간 구간별 요청 수', '요청 유형별 1행', lines05, split=False)
    put('05', '응답 시간 시계열', '1초 구간별 1행',
        ['클라이언트 표는 요청 시작 시각, 서버 표는 요청 수신 시각이 속한 시간 구간에 넣었다. 시작 후 경과 시간(초)은 구간 시작 시각 기준이다.',
         '열은 요청 결과마다 표본 수, Mean, P95, Max다. 요청 결과는 열 이름 행 위의 상위 열 이름 행에 있다.'],
        groups=[('', 3 + len(INFO_H) + 1)] + [(res, len(RT_SERIES_STATS)) for res in RT_SERIES_RES],
        key=lambda r: (r[H('응답 시간 시계열', '측정 지점')], r[2]), graphs=GRAPH_USE['응답 시간 시계열'], by_point=[PT_C, PT_S])
    # 06_응답결과및오류
    s = S['06']
    s.text(BLANK)
    s.r += 1
    put('06', '응답 결과 요약', '측정 구간·측정 지점별 1행', '구간 안에 시작(클라이언트)하거나 수신(서버)한 요청 가운데 종료·응답 기록이 있는 요청의 최종 결과다. 오류율의 실패 요청은 오류 유형이 여러 개여도 1건으로 측정한다.')
    # 오류 유형·코드별 집계: 요청 유형마다 표 하나, 오류 유형마다 한 행, 측정 구간·측정 지점은 열
    s.heading(f'오류 유형·코드별 집계 — 오류 유형별 1행 · 요청 유형별 표 {len(TYPES)}개',
              ['집계 대상은 「응답 결과 요약」 표와 같다. 열은 측정 구간·측정 지점마다 발생 건수와 비율이고, 비율 = 발생 건수 ÷ 전체 종료·응답 수(표의 마지막 행).',
               '한 요청이 여러 오류 유형에 해당하면 유형마다 1건씩 측정한다. 「응답 결과와 서버 내부 처리 결과 불일치」는 응답 결과(정상·실패)와 서버 내부 처리 결과(커밋·저장 또는 롤백)가 반대인 요청이다(예: 응답 시간 초과로 실패했지만 서버는 커밋한 요청).',
               '오류가 있으면 그 요청 유형의 표 아래에 HTTP 상태 코드·업무 오류 코드별 건수 표가 붙는다.',
               f'{SHEETS["12"]} 시트의 「{GRAPH_USE["오류 유형·코드별 집계"][0]}」 그래프가 이 표를 원본으로 쓴다.'])
    err_headers = ['오류 유형'] + ['발생 건수(건)', '비율(%)'] * (len(SEGS_LOAD) * 2)
    err_groups = [[('', 1)] + [(seg, 4) for seg in SEGS_LOAD], [('', 1)] + [(pt, 2) for seg in SEGS_LOAD for pt in (PT_C, PT_S)]]
    err_refs = {}
    for t in TYPES:
        pivot, codes = ctx.err_tables[t]
        err_refs[t] = s.table(f'오류 유형·코드별 집계 · 요청 유형: {t}', None, err_headers, pivot, err_groups)
        if codes:
            s.table(f'오류 유형·코드별 집계 · 요청 유형: {t} · HTTP 상태 코드·업무 오류 코드별 건수', None,
                    ['측정 구간', '측정 지점', '오류 유형', 'HTTP 상태 코드', '업무 오류 코드', '서버 HTTP 상태 코드', '서버 처리 결과', '발생 건수(건)',
                     '전체 종료·응답 수(건)', '비율(%)'], codes)
    refs['오류 유형·코드별 집계'] = err_refs
    put('06', '응답률·오류율 시계열', '1초 구간별 1행', '클라이언트 표는 요청 종료 시각, 서버 표는 요청응답 시각이 속한 시간 구간에 넣었다. 시작 후 경과 시간(초)은 구간 시작 시각 기준이다.',
        key=lambda r: (r[2], r[H('응답률·오류율 시계열', '측정 지점')]), graphs=GRAPH_USE['응답률·오류율 시계열'], by_point=[PT_C, PT_S])
    # 오류 상세: 클라이언트 측 오류와 서버 측 오류를 측정 지점별 표 두 개로 나눠 쓴다
    h_err, rows_err = T['오류 상세']
    pcol_err = h_err.index('측정 지점')
    S['06'].heading(f'{tname("오류 상세")} — 오류가 확인된 요청 1건당 1행 · 측정 지점별 표 2개',
                    ['측정 구간은 클라이언트 표가 요청 시작 시각, 서버 표가 요청 수신 시각 기준이다. 응답 시간은 클라이언트 표가 JTL elapsed, 서버 표가 서버 처리 시간이다.',
                     '한 요청이 여러 오류 유형에 해당하면 「오류 유형」 칸에 함께 적는다.'])
    refs['오류 상세'] = TRefGroup([S['06'].table(f'{tname("오류 상세")} · 측정 지점: {pt}', None, h_err, [r for r in rows_err if r[pcol_err] == pt])
                                 for pt in (PT_C, PT_S)])
    # 07_지연및미완료요청
    s = S['07']
    s.text(BLANK)
    s.r += 1
    # 지연·미완료 분류의 정의. 요약 표 설명의 문장과 시계열 표 위의 설명 표가 이 목록을 함께 쓴다.
    delay_def = [
        (DL_SLOW, f'클라이언트 응답 결과가 정상이고 클라이언트 응답 시간이 기준 시간 {DELAY_LIMIT_MS:,}ms를 초과한 요청'),
        (DL_NO_JTL, '서버 요청수신 로그는 있으나 JTL 기록이 없는 요청'),
        (DL_NO_RECV, 'JTL 기록은 있으나 서버 요청수신 로그가 없는 요청'),
        (DL_NO_RESP, '요청수신 로그는 있으나 요청응답 로그가 없는 요청'),
        (DL_NO_TX, '서버 로그는 있으나 커밋완료 로그와 롤백완료 로그가 모두 없는 요청')]
    def_sentence = lambda n, d: f'{n}: {d}' if d.endswith('.') else f'{n}: {d}.'
    delay_defs = [def_sentence(*delay_def[0]), ' '.join(def_sentence(n, d) for n, d in delay_def[1:])]
    # 지연·미완료 요청 요약: 요청 유형마다 표 하나, 분류마다 한 행, 측정 구간은 열
    s.heading(f'지연·미완료 요청 요약 — 분류별 1행 · 요청 유형별 표 {len(TYPES)}개',
              [f'오류로 종료되지는 않았지만 처리가 지연되었거나 끝까지 완료되지 않은 요청을 분류별로 집계한다. 오류로 종료된 요청은 {SHEETS["06"]} 시트에서 집계한다.']
              + delay_defs +
              ['한 요청이 여러 분류에 해당하면 분류마다 1건씩 집계한다. 측정 구간은 요청 시작 시각(JTL 기록이 없으면 서버 요청 수신 시각)이 속한 구간이다. 비율 = 발생 건수 ÷ 전체 요청 수(표의 마지막 행).'])
    dl_headers = ['분류'] + ['발생 건수(건)', '비율(%)'] * len(SEGS_LOAD)
    dl_groups = [('', 1)] + [(seg, 2) for seg in SEGS_LOAD]
    refs['지연·미완료 요청 요약'] = {t: s.table(f'지연·미완료 요청 요약 · 요청 유형: {t}', None, dl_headers, ctx.delay_tables[t], dl_groups) for t in TYPES}
    put('07', '지연·미완료 요청 시계열(1초 집계)', '구간 시작 시각별 1행',
        ['요청 시작 시각(JTL 기록이 없으면 서버 요청 수신 시각)이 속한 1초 구간에 넣었다. 열은 분류별 발생 건수다. 구간 시각은 부하 발생기 시계 기준이다.']
        + ['한 요청이 여러 분류에 해당하면 분류마다 1건씩 집계한다.'],
        key=lambda r: r[2], graphs=GRAPH_USE['지연·미완료 요청 시계열(1초 집계)'], legend=[(f'{n}(건)', d) for n, d in delay_def])
    put('07', '지연·미완료 요청 상세', '분류에 하나 이상 해당하는 요청 1건당 1행',
        [f'기준 시간 초과분(ms) = 클라이언트 응답 시간 − 기준 시간 {DELAY_LIMIT_MS:,}ms. 클라이언트 응답 시간이 기준 시간을 넘지 않으면 빈칸이다.',
         '마지막으로 기록된 처리 단계는 요청수신, 잠금요구, 잠금획득, 잠금해제, 요청응답 가운데 서버 로그에 기록이 있는 마지막 단계다.'], split=False)
    # 08_애플리케이션처리시간
    s = S['08']
    s.text(BLANK)
    s.r += 1
    put('08', '평균 처리 시간 구성', '측정 구간별 1행', '네 처리 구간의 시간이 모두 산출된 요청만으로 각 구간의 평균을 구했다. 서버 요청 수신 시각이 속한 측정 구간에 넣었다.', graphs=GRAPH_USE['평균 처리 시간 구성'])
    put('08', '처리 구간별 시간 통계', '측정 구간·처리 구간별 1행, 단위 ms',
        '처리 시간 = (종료 로그 nanoTime − 시작 로그 nanoTime) ÷ 1,000,000. 잠금 획득 시도 전 처리: 요청수신→잠금요구, 잠금 대기: 잠금요구→잠금획득, 잠금 보유: 잠금획득→잠금해제, 잠금 해제 후 처리: 잠금해제→요청응답, 서버 처리: 요청수신→요청응답.')
    # 09_접수순번과획득순번
    s = S['09']
    s.text(BLANK)
    s.r += 1
    # 「접수 시점의 거래 가능 수량」 열의 계산 방법과 이유를 설명하는 표. 「10초 단위 접수순번과 획득순번이 다른 요청 집계」 표 위에 둔다
    s.ws.write_string(s.r, 0, '「접수 시점의 거래 가능 수량」 열의 계산 방법과 이유', book.f_title)
    s.r += 1
    for c, h in enumerate(('구분', '내용')):
        s.ws.write_string(s.r, c, h, book.f_head)
    s.r += 1
    for item, desc in (
            ('계산 방법', '측정 전 거래 가능 수량 − 먼저 커밋된 거래의 수량 + 만료된 예약의 수량'),
            ('측정 전 거래 가능 수량', '측정 전 DB 조회 결과에 있는 상품의 거래 가능 수량(AVAILABLE_BY_VALID_RSV)이다.'),
            ('먼저 커밋된 거래의 수량', '같은 상품의 측정 요청 가운데 이 요청의 접수순번로그보다 커밋완료 로그가 먼저 기록된 거래의 수량 합계다. 두 로그의 nanoTime으로 비교한다.'),
            ('만료된 예약의 수량', '측정 전 DB 조회 시각 뒤부터 이 요청의 접수 시각까지 만료된 예약의 수량 합계다.'),
            ('이유', '서버가 요청마다 접수 시점에 수량 조회 SQL(SELECT)을 실행하지 않도록, 서버는 접수 시점의 수량을 조회하지 않고 집계 스크립트가 로그와 DB 조회 결과로 계산한다.')):
        s.ws.write_string(s.r, 0, item, book.f_text)
        s.ws.write_string(s.r, 1, desc, book.f_text)
        s.w[0] = max(s.w[0], min(text_width(item), 36))
        s.r += 1
    s.r += 1
    put('09', '10초 단위 접수순번과 획득순번이 다른 요청 집계', '10초 구간별 1행, 마지막 행은 전체',
        ['요청은 접수순번로그를 기록한 시각(서버 시계)이 속한 10초 구간에 넣었다. 구간의 0초는 서버 측 부하 발생 시작 시각이다. 부하 발생이 끝난 뒤에 접수된 요청도 포함한다.',
         '순번이 다른 요청 수는 접수순번과 획득순번이 다른 요청 수이고, 비율은 접수된 요청 수로 나눈 값이다. 획득순번로그가 없는 요청은 접수된 요청 수에만 포함한다.',
         '추월당한 요청 수는 추월당한 횟수가 1 이상인 요청 수, 추월한 요청 수는 추월한 횟수가 1 이상인 요청 수다. 한 요청이 두 가지에 모두 해당하면 양쪽에 포함된다.'], split=False)
    w_id = s.w[7]    # 요청 ID 목록은 오른쪽 빈 칸으로 이어져 보이므로 열 너비 계산에 넣지 않는다
    put('09', '추월 유형별 요청 집계', '추월 유형별 1행, 마지막 행은 합계',
        ['위 표의 순번이 다른 요청을 추월이 발생한 상황에 따라 나누었다. 비율은 접수된 전체 요청 수로 나눈 값이다. 한 요청이 여러 유형에 해당하면 유형마다 포함하고, 합계에는 한 번만 포함한다.',
         '거의 동시에 접수된 두 요청의 순서가 바뀐 경우: 접수 시각의 차이가 1 ms 이하인 두 요청이 접수된 순서와 반대로 락을 획득했다.',
         '락 해제 직후 새 요청이 대기 중인 요청들을 추월한 경우: 앞 요청이 락을 해제한 뒤에 접수된 요청이, 락이 해제되기 전에 접수되어 기다리던 요청들보다 먼저 락을 획득했다.',
         '접수 시각 차이는 추월한 요청과 추월당한 요청이 접수된 시각의 간격이다. 접수 시각은 접수순번로그의 nanoTime을 사용한다.'], split=False)
    s.w[7] = max(w_id, min(text_width('추월한 요청 ID(추월당한 요청 수)'), 36))
    put('09', '요청별 접수 순서와 거래 결과', '측정 요청 1건당 1행, 상품별 접수순번 순서',
        ['접수순번로그나 획득순번로그가 있는 측정 요청이 대상이다. 서버에 도착하지 않았거나 락을 요청하기 전에 끝난 요청은 없다. 추월당한 횟수는 같은 상품에서 이 요청보다 나중에 접수되었는데 먼저 락을 획득한 요청 수다. 추월한 횟수는 같은 상품에서 이 요청보다 먼저 접수되었는데 나중에 락을 획득한 요청 수다.',
         '접수 시점의 거래 가능 수량은 측정 전 거래 가능 수량(측정 전 DB 조회의 AVAILABLE_BY_VALID_RSV)에서 이 요청의 접수순번로그보다 먼저 기록된 커밋완료 거래의 수량을 빼고, '
         '측정 전 DB 조회 뒤 이 요청의 접수 시각까지 만료된 예약의 수량을 더한 값이다. 락 획득 뒤 서버가 판단한 거래 가능 수량은 수량판단 로그(결제는 구매가능수량판단 로그)에 기록된 값이다.',
         '예상 결과는 접수 시점에 먼저 접수되었지만 거래 처리(커밋 또는 롤백)가 끝나지 않은 요청 수가 접수 시점의 거래 가능 수량보다 적으면 「거래 성립」, 같거나 많으면 「수량 부족」이다. '
         '실제 결과는 업무 결과다(커밋완료 로그와 저장 처리 완료 로그가 모두 있으면 거래 성립, 롤백완료 로그가 있으면 거절, 그 밖에는 미확인).',
         '판정: 기회 상실은 예상 결과가 거래 성립인데 수량 부족으로 거절된 요청, 기회 획득은 예상 결과가 수량 부족인데 거래가 성립한 요청, 예상 결과와 같음은 두 결과가 같은 요청이다. '
         '순번 로그가 빠졌거나, 실제 결과를 확인할 수 없거나, 수량 부족 외의 사유로 거절된 요청은 「집계 제외」와 그 사유를 적는다.'], split=False)
    put('09', '요청 유형별 추월과 거래 기회 집계', '요청 유형별 1행',
        '「요청별 접수 순서와 거래 결과」 표를 요청 유형별로 집계했다. 추월당한 요청 수는 추월당한 횟수가 1 이상인 요청 수다. 집계에서 제외한 요청 수는 판정이 「집계 제외」인 요청 수다.', split=False)
    put('09', '시간대별 추월과 거래 기회 집계(1초 집계)', '1초 구간별 1행',
        '요청은 접수순번로그를 기록한 시각(서버 시계)이 속한 1초 구간에 넣었다. 시작 후 경과 시간(초)은 서버 측 부하 발생 시작 시각부터 구간 시작 시각까지의 시간이다.')
    # 10_상품별잠금
    s = S['10']
    s.text(BLANK)
    s.r += 1
    put('10', '상품별 잠금 통계', '측정 구간·상품 ID별 1행, 단위 ms', '서버 요청 수신 시각이 속한 측정 구간에 넣었다. 요청 유형별 표에는 그 요청 유형의 요청이 있는 상품만 나온다.',
        types=[TYPE_ACCEPT, TYPE_PAY])
    # 11_거래정합성
    s = S['11']
    s.text(BLANK)
    s.r += 1
    put('11', '검증 요약', '요청 유형·검증 항목별 1행',
        ['측정 종료 후 DB 상태 조회 결과(실제값)를 서버 로그에 기록된 업무 결과로 계산한 값(기대값)과 대조한 건수다. 요청 단위 항목(가격 제안, 예약, 주문, 잔액 변동 기록)은 거래 요청 1건당 1건, 상품·회원 단위 항목은 상품 또는 회원 1개당 1건이다.',
         '업무 결과는 서버 로그로 정한다. 성공: 커밋완료 로그와 저장 처리 완료 로그(수락은 예약저장처리완료, 결제는 주문저장처리완료·차감처리완료)가 모두 있음. 실패: 롤백완료 로그가 있음. 그 밖에는 미확인.',
         '요청별 검증 결과는 03_요청별측정결과 시트의 「DB 상태 검증 결과」 열에 있다.'], split=False)
    # 「상품·회원 단위 검증 상세」는 검증 항목마다 표 하나씩으로 나눠 쓴다. 표마다 그 검증 항목의 기대값 계산식을 설명 줄로 둔다.
    name_pm = '상품·회원 단위 검증 상세'
    if name_pm in T and T[name_pm][1]:
        expect_note = {
            '상품 남은 수량': '기대값 = 측정 전 값 − 업무 성공한 등록 가격 결제의 주문 수량 합계.',
            '유효 예약 수량(STATUS=ACTIVE)': '기대값 = 측정 전 값 + 업무 성공한 가격 제안 수락의 예약 수량 합계.',
            '상품 상태': '기대값 = 기대한 상품 남은 수량이 0이면 SOLD, 아니면 측정 전 값.',
            '구매자 잔액': '기대값 = 측정 전 값 − 업무 성공한 등록 가격 결제의 결제 금액 합계.',
        }
        h_pm, rows_pm = T[name_pm]
        icol = h_pm.index('검증 항목')
        items_pm = list(dict.fromkeys(r[icol] for r in rows_pm))    # 검증 항목을 처음 나온 순서대로
        s.heading(f'{tname(name_pm)} — 상품 또는 회원 1개당 1행 · 검증 항목별 표 {len(items_pm)}개',
                  ['여러 요청이 함께 변경하는 데이터를 상품 ID와 회원 ID 기준으로 대조한 결과다. 측정 전 DB 조회 자료가 없으면 측정 전 값은 준비 자료(상품 파일의 최초 수량, 마지막 충전 뒤 잔액)에서 가져왔다.'])
        refs[name_pm] = TRefGroup([s.table(f'{tname(name_pm)} · 검증 항목: {it}', expect_note.get(it), h_pm, [r for r in rows_pm if r[icol] == it])
                                   for it in items_pm])
    else:
        put('11', name_pm, '상품 또는 회원 1개당 1행')
    put('11', '요청 단위 불일치·미확인 상세', '검증 결과가 불일치 또는 미확인인 요청·검증 항목별 1행',
        '요청 단위 항목 가운데 기대값과 실제값이 다른 대조(불일치)와 업무 결과 미확인 등으로 대조하지 못한 대조(미확인)만 싣는다. '
        '기대값은 업무 결과가 성공이면 제안 상태 ACCEPTED, 예약 또는 주문 생성 건수 1, 서버 로그에 기록된 ID·수량·금액이고, 실패이면 제안 상태는 측정 전 값(없으면 PENDING), 생성 건수는 0이다.',
        split=False)
    # 12_성능측정그래프
    G = write_graphs(book, S['12'], ctx, refs)
    val.summary('집계값: 그래프 원본 범위(그래프가 제6.2절 표의 셀 범위를 직접 참조하는지)', G.count + len(G.skipped), G.count, 0, len(G.skipped))
    for title, why in G.skipped:
        val.detail('집계값: 그래프 원본 범위', '그래프를 만들지 않음', '원본 표의 데이터', why, '집계 결과', '12(' + title + ')', '미확인')
    # 입력 파일이 실행 중에 바뀌지 않았는지 확인한다(결과는 화면에 출력).
    changed = ctx.inputs.changed()
    for p in changed:
        val.detail('원본 및 결과 보존: 입력 파일 변경', '실행 중 입력 파일의 크기·수정 시각·내용이 바뀜', '실행 전과 동일', '변경됨', '입력 파일', '전체 시트', '불일치',
                   fname=os.path.basename(p))
    val.summary('원본 및 결과 보존: 입력 파일이 실행 전후에 같은지(크기, 수정 시각, SHA-256)', len(ctx.inputs.sig), len(ctx.inputs.sig) - len(changed), len(changed))
    val.summary('원본 및 결과 보존: 기존 결과 파일 덮어쓰기 여부(같은 이름의 파일이 있으면 중단)', 1, 1, 0)
    book.close()
    return G


# ----------------------------------------------------------------------------------------------------------------------
# 실행
# ----------------------------------------------------------------------------------------------------------------------
class Ctx:
    pass


def derive_dirs(processed):
    parts = os.path.normpath(processed).split(os.sep)
    raw = test = None
    if '실행결과_가공' in parts:
        i = len(parts) - 1 - parts[::-1].index('실행결과_가공')
        raw = os.sep.join(parts[:i] + ['실행결과_원본'] + parts[i + 1:])
        if len(parts) > i + 1:
            test = os.sep.join(parts[:i] + ['테스트데이터', parts[i + 1]])
    return raw, test


def main():
    global OUT_TZ
    ap = argparse.ArgumentParser(description='ReentrantLock 비교 테스트의 측정 결과를 집계해 Excel 파일(12개 시트, 그래프 포함) 하나로 만든다.')
    ap.add_argument('--raw-dir', help='원본 결과 디렉터리(실행정보 CSV, JTL, {조회 시점}_DB_*.csv)')
    ap.add_argument('--processed-dir', help='가공 결과 디렉터리(정리 Excel, 추출 CSV). 기본: 이 파일이 있는 디렉터리')
    ap.add_argument('--test-dir', help='테스트데이터 디렉터리(실행설정·측정설정·준비결과·회원·상품·요청 데이터 CSV)')
    ap.add_argument('--run-info', help='실행정보 CSV')
    ap.add_argument('--run-config', help='실행설정 CSV')
    ap.add_argument('--measure-config', help='측정설정 CSV')
    ap.add_argument('--jtl', nargs='+', help='JMeter 요청별 결과(JTL) 파일. 여러 개를 줄 수 있다')
    ap.add_argument('--web-xlsx', help='웹 애플리케이션 로그 정리 Excel')
    ap.add_argument('--web-csv', help='웹 애플리케이션 로그 추출 CSV(정리 Excel이 없을 때의 대체 입력, 있으면 건수 대조)')
    ap.add_argument('--db-xlsx', help='DB 로그 정리 Excel(p6spy)')
    ap.add_argument('--p6spy-csv', help='p6spy 추출 CSV(정리 Excel이 없을 때의 대체 입력, 있으면 기록 대조)')
    ap.add_argument('--prep-result', help='준비결과 CSV')
    ap.add_argument('--members', help='회원 CSV(역할별 회원 수만 측정한다)')
    ap.add_argument('--products', help='상품 CSV')
    ap.add_argument('--accept-data', help='수락 요청 데이터 CSV')
    ap.add_argument('--pay-data', help='결제 요청 데이터 CSV')
    ap.add_argument('--db-dir', help='DB 상태 조회 CSV가 있는 디렉터리. 기본: 원본 결과 디렉터리')
    ap.add_argument('--db-after-prefix', default='종료후', help='측정 뒤 DB 조회 CSV 이름의 앞부분. 기본 종료후')
    ap.add_argument('--db-before-prefix', default='측정전', help='측정 전 DB 조회 CSV 이름의 앞부분. 기본 측정전')
    ap.add_argument('--run-id', help='집계할 실행 ID. 기본: 실행정보 CSV의 「실행 ID」')
    ap.add_argument('--accept-label', default='가격 제안 수락', help='JTL에서 가격 제안 수락 요청의 label')
    ap.add_argument('--pay-label', default='등록 가격 결제', help='JTL에서 등록 가격 결제 요청의 label')
    ap.add_argument('--clock-offset-ms', type=float, help='서버 시계 − 부하 발생기 시계(ms). 지정하지 않으면 미확인으로 두고 보정하지 않는다')
    ap.add_argument('--jtl-timestamp-start', choices=['true', 'false'], help='JTL timeStamp가 요청 시작 시각이면 true. 기본: 실행정보의 sampleresult.timestamp.start, 없으면 true')
    ap.add_argument('--output', help='만들 Excel 파일. 기본: 가공 결과 디렉터리의 {실행 ID}_ReentrantLock비교_측정결과.xlsx')
    args = ap.parse_args()

    if openpyxl is None or xlsxwriter is None:
        die('openpyxl과 xlsxwriter가 필요하다. 설치: py -V:3.13 -m pip install openpyxl xlsxwriter')
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    csv.field_size_limit(2 ** 31 - 1)

    processed = os.path.abspath(args.processed_dir or os.path.dirname(os.path.abspath(__file__)))
    d_raw, d_test = derive_dirs(processed)
    raw = os.path.abspath(args.raw_dir) if args.raw_dir else (d_raw if d_raw and os.path.isdir(d_raw) else None)
    test = os.path.abspath(args.test_dir) if args.test_dir else (d_test if d_test and os.path.isdir(d_test) else None)
    print(f'가공 결과 디렉터리: {processed}')
    print(f'원본 결과 디렉터리: {raw or "(찾지 못함)"}')
    print(f'테스트데이터 디렉터리: {test or "(찾지 못함)"}')

    ctx = Ctx()
    inputs = ctx.inputs = Inputs()

    # ---- 실행정보
    p_info = find_one(args.run_info, raw, '*실행정보.csv', '실행정보 CSV')
    info = read_kv_csv(p_info) if p_info else {}
    run_id = args.run_id or info.get('실행 ID')
    if not run_id:
        die('실행 ID를 알 수 없다. 실행정보 CSV(--run-info 또는 --raw-dir) 또는 --run-id를 지정한다.')
    ctx.run_id = run_id
    val = ctx.val = Val(run_id)
    start_iso = info.get('테스트 시작 시각')
    m = re.search(r'([+-])(\d{2}):?(\d{2})$', start_iso or '')
    if m:
        OUT_TZ = timezone((1 if m.group(1) == '+' else -1) * timedelta(hours=int(m.group(2)), minutes=int(m.group(3))))
    if p_info:
        inputs.add('실행정보 CSV', p_info, info.get('실행 ID'), '항목·값 전체', '집계 대상' if info.get('실행 ID') == run_id else '실행 ID 불일치')
    else:
        inputs.miss('실행정보 CSV', '01(측정 구간을 JTL의 첫 거래 샘플 기준으로 정함), 측정 구간별 집계 전체')
    ts_raw = args.jtl_timestamp_start or info.get('sampleresult.timestamp.start')
    ctx.ts_known = ts_raw is not None
    ts_start = (ts_raw or 'true').strip().lower() != 'false'

    p_runcfg = find_one(args.run_config, test, '*실행설정.csv', '실행설정 CSV')
    p_meacfg = find_one(args.measure_config, test, '*측정설정.csv', '측정설정 CSV')
    runcfg, meacfg = read_single_row_csv(p_runcfg), read_single_row_csv(p_meacfg)
    if p_runcfg:
        inputs.add('실행설정 CSV', p_runcfg, None, '사전 지정값(데이터 구분값, 회원·상품 구성, 접속 설정)', '준비 데이터 대조에 사용')
    else:
        inputs.miss('실행설정 CSV', '01(「준비 데이터」 표의 준비 결과 대조)')
    if p_meacfg:
        inputs.add('측정설정 CSV', p_meacfg, None, '사전 지정값(요청 발생 시간, 대기 시간, 타임아웃)', '측정 조건 확인에 사용')
    else:
        inputs.miss('측정설정 CSV', '01(「실행 정보」 표의 측정 조건)')

    # ---- JTL
    jtl_paths = args.jtl or find_files(raw, '*.jtl')
    if not jtl_paths:
        die('JTL 파일을 찾지 못했다. --jtl 또는 --raw-dir을 지정한다.')
    labels = {args.accept_label: TYPE_ACCEPT, args.pay_label: TYPE_PAY}
    samples, n_non_trade = read_jtl(jtl_paths, run_id, labels, ts_start, inputs, val)
    if not samples:
        die(f'실행 ID {run_id}의 거래 샘플(가격 제안 수락, 등록 가격 결제)이 JTL에 없다.')

    # ---- 웹 애플리케이션 로그
    p_wx = find_one(args.web_xlsx, processed, '*웹애플리케이션로그_2_정리.xlsx', '웹 애플리케이션 로그 정리 Excel')
    p_wc = find_one(args.web_csv, processed, '*웹애플리케이션로그_1_원본추출.csv', '웹 애플리케이션 로그 추출 CSV')
    logs, checks, other_run_logs = [], [], 0
    ctx.float_nano, ctx.web_csv_count, ctx.web_from_xlsx = 0, None, False
    web_file = None
    if p_wx:
        print('웹 애플리케이션 로그 정리 Excel을 읽는 중...')
        logs, checks, other_run_logs, ctx.float_nano = read_web_xlsx(p_wx, run_id, inputs, val)
        ctx.web_from_xlsx, web_file = True, os.path.basename(p_wx)
        if p_wc:
            csv_logs, _ = read_web_csv(p_wc, run_id)
            wanted = {lg['rid'] for lg in logs}
            ctx.web_csv_count = sum(1 for lg in csv_logs if lg['rid'] in wanted)
            thread_by = {(lg['rid'], lg['step']): lg for lg in csv_logs}
            for lg in logs:
                c = thread_by.get((lg['rid'], lg['step']))
                if c:
                    lg['line'] = lg['line'] if lg['line'] is not None else c['line']
                    lg['thread'] = lg['thread'] or (c['thread'] if lg['step'] == '요청수신' else None)
            inputs.add('웹 애플리케이션 로그 추출 CSV', p_wc, run_id, f'이 실행의 단계 로그 {len(csv_logs)}건', '정리 Excel과의 건수 대조에 사용')
    elif p_wc:
        logs, other_run_logs = read_web_csv(p_wc, run_id)
        web_file = os.path.basename(p_wc)
        inputs.add('웹 애플리케이션 로그 추출 CSV', p_wc, run_id, f'이 실행의 단계 로그 {len(logs)}건', '집계 대상(정리 Excel이 없어 대체 입력으로 사용)')
        inputs.miss('웹 애플리케이션 로그 정리 Excel의 2_단계별기댓값과실제값', '03(「로그 기반 정합성 결과」 열 미확인), 02(「정합성·데이터 검증」 표)')
    else:
        inputs.miss('웹 애플리케이션 로그(정리 Excel 또는 추출 CSV)', '02~11의 서버 지표')
    ctx.has_web = bool(logs)
    val.summary('입력 실행: 서버 단계 로그의 실행 ID', len(logs) + other_run_logs, len(logs), other_run_logs)
    if other_run_logs:
        val.detail('입력 실행: 서버 단계 로그의 실행 ID', f'다른 실행의 단계 로그 {other_run_logs}건(집계 제외)', run_id, '다른 실행 ID', '웹 애플리케이션 로그', '해당 없음(집계에서 제외)',
                   '불일치', fname=web_file, status='제외')

    # ---- 요청 구성
    reqs = ctx.reqs = build_requests(samples, logs, run_id, val)
    for r in reqs:
        classify_server(r)
        merge_ids(r)

    # ---- 측정 구간
    load_start_ms, load_end_ms = to_int(info.get('요청 발생 시작 예정 시각(ms)')), to_int(info.get('요청 발생 종료 예정 시각(ms)'))
    dur_s = to_num(kv_get(info, '요청을 발생시키는 시간(초)')) or to_num(meacfg.get('durationSec'))
    first_start = min(r.c_start_us for r in reqs if r.has_jtl)
    last_start = max(r.c_start_us for r in reqs if r.has_jtl)
    ctx.bound_src = '실행정보 CSV의 요청 발생 시작·종료 예정 시각(ms)'
    if load_start_ms is None:
        load_start_us = first_start
        ctx.bound_src = 'JTL 첫 거래 샘플의 요청 시작 시각(실행정보에 시작 시각 없음)'
        val.detail('시각 및 시간: 측정 구간', '실행정보에 요청 발생 시작 시각이 없어 JTL 첫 거래 샘플의 시작 시각을 부하 발생 시작으로 사용', '실행정보의 시작 시각', '없음', '실행정보 CSV',
                   '측정 구간별 집계 전체', '미확인')
    else:
        load_start_us = load_start_ms * 1000
    if load_end_ms is not None:
        load_end_us = load_end_ms * 1000
    elif dur_s:
        load_end_us = load_start_us + int(dur_s * 1_000_000)
    else:
        load_end_us = last_start + 1000
        val.detail('시각 및 시간: 측정 구간', '실행정보에 요청 발생 종료 시각이 없어 JTL 마지막 거래 샘플의 시작 시각 직후를 부하 발생 종료로 사용', '실행정보의 종료 시각', '없음',
                   '실행정보 CSV', '측정 구간별 집계 전체', '미확인')
    offset_known = args.clock_offset_ms is not None
    tl = ctx.tl = Timeline(load_start_us, load_end_us, int((args.clock_offset_ms or 0) * 1000), offset_known)
    for r in reqs:
        r.c_s, r.c_e = tl.el(r.c_start_us, PT_C), tl.el(r.c_end_us, PT_C)
        r.s_r, r.s_p = tl.el(r.recv_us, PT_S), tl.el(r.resp_us, PT_S)
        r.cm = tl.el(r.tx_us, PT_S)
        r.trade_el = r.s_r if r.s_r is not None else r.c_s
    els = [x for r in reqs for x in (r.c_s, r.c_e, r.s_r, r.s_p, r.cm) if x is not None]
    end_pause = to_num(kv_get(info, '요청 발생 종료 뒤 대기(초)')) or to_num(meacfg.get('endPauseSec')) or 0
    tl.finish(min(els), max(els), int(end_pause * 1_000_000))

    # ---- p6spy
    p_dx = find_one(args.db_xlsx, processed, '*DB로그_2_정리.xlsx', 'DB 로그 정리 Excel')
    p_pc = find_one(args.p6spy_csv, processed, '*DB로그_1_p6spy기록_원본추출.csv', 'p6spy 추출 CSV')
    by_id = {r.req_id: r for r in reqs if r.req_id and r.has_srv}
    ctx.lock_times, ctx.p6spy_csv_recs, ctx.sql_from_xlsx = {}, None, False
    sqls, sql_reqs = [], set()
    if p_pc:
        ctx.p6spy_csv_recs = read_p6spy_csv(p_pc)
    if p_dx:
        print('DB 로그 정리 Excel을 읽는 중...')
        sqls, sql_reqs, ctx.lock_times = read_db_xlsx(p_dx, run_id, inputs)
        ctx.sql_from_xlsx = True
        if p_pc:
            inputs.add('p6spy 추출 CSV', p_pc, None, f'p6spy 기록 {len(ctx.p6spy_csv_recs)}건', '정리 Excel과의 기록 대조에 사용')
    elif p_pc:
        sqls, sql_reqs = link_p6spy_csv(ctx.p6spy_csv_recs, [r for r in reqs if r.has_srv], os.path.basename(p_pc))
        inputs.add('p6spy 추출 CSV', p_pc, None, f'p6spy 기록 {len(ctx.p6spy_csv_recs)}건 가운데 요청에 대응된 기록 {len(sqls)}건',
                   '집계 대상(정리 Excel이 없어 대체 입력으로 사용, SQL 이름 미분류)')
    else:
        inputs.miss('p6spy 로그(DB 로그 정리 Excel 또는 p6spy 추출 CSV)', '02(「내부 처리 및 SQL」 표의 SQL 지표), 03(SQL 실행 열)')
    ctx.has_sql = bool(sqls)
    run_date = us_to_dt(tl.s0)
    for s in sqls:
        r = by_id.get(s['rid'])
        s['req'], s['rtype'], s['product'] = r, (r.rtype if r else None), (r.product_id if r else None)
        if s['t'] is None and s['time_s']:
            base = us_to_dt(r.recv_us) if (r and r.recv_us) else run_date
            try:
                tm = dtime.fromisoformat(s['time_s'])
                d = datetime.combine(base.date(), tm)
                if d < base - timedelta(hours=12):
                    d += timedelta(days=1)
                s['t'] = dt_to_us(d.replace(tzinfo=OUT_TZ))
            except ValueError:
                s['t'] = None
        s['el'] = tl.el(s['t'], PT_S)
        if r is not None:
            r.sqls.append(s)
    ctx.sqls = sqls
    for r in reqs:
        if not r.has_srv:
            continue
        if not ctx.has_sql:
            r.sql_status = 'SQL 자료 없음(미확인)'
            continue
        if r.req_id not in sql_reqs:
            r.sql_status = 'SQL 기록 없음'
            continue
        r.sql_status = '대응'
        st = [s for s in r.sqls if s['cat'] == 'statement']
        cm = [s for s in r.sqls if s['cat'] == 'commit']
        rb = [s for s in r.sqls if s['cat'] == 'rollback']
        r.sql_n, r.sql_ms = len(st), float(sum(s['ms'] or 0 for s in st))
        r.sql_cn, r.sql_cms = len(cm), float(sum(s['ms'] or 0 for s in cm))
        r.sql_rn, r.sql_rms = len(rb), float(sum(s['ms'] or 0 for s in rb))

    # ---- 판정
    for r in reqs:
        judge(r)

    # ---- 준비 자료
    prep = ctx.prep = {'products': {}, 'req_data': {}, 'pay_buyer': {}}
    p_prep = find_one(args.prep_result, test, '*준비결과.csv', '준비결과 CSV')
    p_mem = find_one(args.members, test, '*회원.csv', '회원 CSV')
    p_prod = find_one(args.products, test, '*상품.csv', '상품 CSV')
    p_acc = find_one(args.accept_data, test, '*수락요청데이터.csv', '수락 요청 데이터 CSV')
    p_pay = find_one(args.pay_data, test, '*결제요청데이터.csv', '결제 요청 데이터 CSV')
    prep_kv = read_kv_csv(p_prep) if p_prep else {}
    tags = {}
    if info.get('회원 ID 구분값(memberTag)'):
        tags['실행정보 CSV'] = info['회원 ID 구분값(memberTag)']
    if runcfg.get('memberTag'):
        tags['실행설정 CSV'] = runcfg['memberTag']
    if prep_kv.get('회원 ID 구분값(memberTag)'):
        tags['준비결과 CSV'] = prep_kv['회원 ID 구분값(memberTag)']
    t13 = []

    def prep_row(rtype, item, value, unit, expects):
        notes = []
        for src, exp in expects:
            if exp is None:
                continue
            notes.append(f'{src} 값 {exp}과 일치' if str(exp).replace(',', '') == str(value) else f'{src} 값 {exp}과 불일치')
        t13.append([rtype, item, value, unit, '; '.join(notes) if notes else '대조 자료 없음'])

    def role_type(name):
        # 실행08의 회원 역할 이름 「제안자」·「신규 제안자」는 가격 제안 수락 쪽으로 분류한다(실행07은 「수락용 구매 희망자」)
        return TYPE_ACCEPT if ('수락' in name or '제안자' in name) else (TYPE_PAY if '결제' in name else TYPE_COMMON)
    cfg_role = {'seller': 'sellerCount', 'offerbuyer': 'offerBuyerCount', 'paybuyer': 'payBuyerCount'}
    if p_mem:
        mem = read_csv_dicts(p_mem)
        roles = Counter((m.get('role') or '', m.get('roleName') or m.get('role') or '') for m in mem)
        for (role, rname), n in roles.items():
            prep_row(role_type(rname), f'확인된 신규 회원 수: {rname}', n, '명',
                     [('준비결과 CSV', prep_kv.get(f'{rname} 수')), ('실행설정 CSV', runcfg.get(cfg_role.get(role.lower().replace('_', ''), '')))])
        tg = {m.get('tag') for m in mem if m.get('tag')}
        if len(tg) == 1:
            tags['회원 CSV'] = tg.pop()
        inputs.add('준비 자료: 회원 CSV', p_mem, None, f'회원 {len(mem)}행(역할과 구분값만 사용)', '준비 데이터 확인에 사용')
    else:
        inputs.miss('준비 자료: 회원 CSV', '01(「준비 데이터」 표의 신규 회원 수)')
    if p_prod:
        prods = read_csv_dicts(p_prod)
        by_t = defaultdict(list)
        for p in prods:
            # 상품 구분 이름: 실행07은 productTypeName(수락 전용 상품, 결제 전용 상품), 실행08은 productGroupName(단일 상품 등)
            tname = p.get('productTypeName') or p.get('productGroupName') or p.get('productType') or p.get('productGroup') or ''
            by_t[tname].append(p)
            prep['products'][norm(p.get('productId'))] = {'quantity': p.get('quantity'), 'price': p.get('price'), 'rtype': role_type(tname)}
        for tname, lst in by_t.items():
            prep_row(role_type(tname), f'상품 수: {tname}', len(lst), '개', [('준비결과 CSV', prep_kv.get(f'{tname} 상품 수')), ('실행설정 CSV', runcfg.get('productsPerType'))])
            qs = sorted({to_num(p.get('quantity')) for p in lst if to_num(p.get('quantity')) is not None})
            prep_row(role_type(tname), f'상품 최초 수량: {tname}', qs[0] if len(qs) == 1 else ', '.join(str(q) for q in qs), '개',
                     [('준비결과 CSV', prep_kv.get('상품별 최초 수량') or prep_kv.get(f'{tname} 최초 수량')), ('실행설정 CSV', runcfg.get('productQuantity'))])
        tg = {p.get('tag') for p in prods if p.get('tag')}
        if len(tg) == 1:
            tags['상품 CSV'] = tg.pop()
        inputs.add('준비 자료: 상품 CSV', p_prod, None, f'상품 {len(prods)}행', '준비 데이터 확인과 DB 상태 검증에 사용')
    else:
        inputs.miss('준비 자료: 상품 CSV', '01(「준비 데이터」 표), 11(상품 단위 DB 상태 검증의 측정 전 값)')
    for path, rtype, label, key in ((p_acc, TYPE_ACCEPT, '수락', '수락 요청 데이터 행 수'), (p_pay, TYPE_PAY, '결제', '결제 요청 데이터 행 수')):
        if not path:
            inputs.miss(f'준비 자료: {label} 요청 데이터 CSV', '01(「준비 데이터」 표), 02(「정합성·데이터 검증」 표의 준비 데이터 대응)')
            continue
        rows = read_csv_dicts(path)
        for d in rows:
            d['_rtype'] = rtype
            prep['req_data'][norm(d.get('traceRequestId'))] = d
            if rtype == TYPE_PAY:
                prep['pay_buyer'][norm(d.get('traceRequestId'))] = norm(d.get('payBuyerId'))
        if rtype == TYPE_ACCEPT:
            n_offer = len({norm(d.get('offerId')) for d in rows if norm(d.get('offerId'))})
            prep_row(rtype, '가격 제안 수', n_offer, '건', [('준비결과 CSV', kv_get(prep_kv, '가격 제안 건수'))])
        sent = sum(1 for r in reqs if r.has_jtl and r.rtype == rtype)
        prep_row(rtype, f'{label}용 준비 요청 데이터 수', len(rows), '행', [('준비결과 CSV', prep_kv.get(key))])
        t13[-1][4] += f'; 이 실행에서 보낸 {rtype} 요청 {sent}건'
        tg = {d.get('tag') for d in rows if d.get('tag')}
        if len(tg) == 1:
            tags[f'{label} 요청 데이터 CSV'] = tg.pop()
        inputs.add(f'준비 자료: {label} 요청 데이터 CSV', path, None, f'요청 데이터 {len(rows)}행', '준비 데이터 대응 검증에 사용')
    if p_prep:
        inputs.add('준비 자료: 준비결과 CSV', p_prep, None, '항목·값 전체', '준비 데이터 대조에 사용')
    else:
        inputs.miss('준비 자료: 준비결과 CSV', '01(「준비 데이터」 표의 준비 결과 대조)')
    ref_tag = tags.get('실행정보 CSV') or (next(iter(tags.values())) if tags else None)
    bad_tags = {k: v for k, v in tags.items() if v != ref_tag}
    for k, v in bad_tags.items():
        val.detail('입력 실행: 데이터 구분값 일치', '데이터 구분값(memberTag)이 실행정보와 다름', ref_tag, v, k, '01, 11(다른 실행의 준비 자료일 수 있음)', '불일치')
    val.summary('입력 실행: 데이터 구분값(memberTag) 일치', len(tags), len(tags) - len(bad_tags), len(bad_tags), 0 if tags else 1)

    # ---- DB 상태 조회
    db_dir = os.path.abspath(args.db_dir) if args.db_dir else raw

    def read_db(prefix):
        out = {}
        for p in find_files(db_dir, f'{prefix}_DB_*.csv'):
            name = os.path.basename(p)[len(prefix) + 4:-4]
            out[name] = read_csv_dicts(p)
            inputs.add(f'{prefix} DB 상태 조회 CSV', p, None, f'{name} {len(out[name])}행', 'DB 상태 검증에 사용' if name in ('상품', '가격제안', '예약', '주문', '잔액', '잔액변동') else '참고(집계에 쓰지 않음)')
        return out
    db_after, db_before = read_db(args.db_after_prefix), read_db(args.db_before_prefix)
    if not db_after:
        inputs.miss('측정 뒤 DB 상태 조회 CSV', '11(DB 상태 검증 미확인), 02(「정합성·데이터 검증」 표)')
    if not db_before:
        inputs.miss('측정 전 DB 상태 조회 CSV', '11(「상품·회원 단위 검증 상세」 표의 측정 전 값을 준비 자료에서 가져옴)')
    ctx.has_db_after = bool(db_after)
    # 09_접수순번과획득순번의 접수 시점 거래 가능 수량 계산(측정 전 상품별 수량 대조, 조회 시각, 예약 만료 시각)과 잠금 모드 검사에 쓴다
    ctx.db_before, ctx.db_after, ctx.info = db_before, db_after, info
    log_rows = verify_logs(reqs, checks, web_file, run_id) if checks else []
    if not checks:
        for r in reqs:
            r.log_check = V_UNK
    db_rows = verify_db(reqs, db_after, db_before, prep, run_id, args.db_after_prefix)
    ctx.verify_rows = db_rows + log_rows

    # ---- 시계 오차 관찰 범위: 요청은 서버 수신보다 먼저 시작하고 서버 응답보다 늦게 끝나므로, 두 시계의 차이는 이 범위 안에 있다.
    pairs = [r for r in reqs if r.has_jtl and r.recv_us is not None and r.resp_us is not None and r.match == '대응']
    ctx.clock_obs = None
    if pairs:
        lo = max(r.resp_us - r.c_end_us for r in pairs) / 1000
        hi = min(r.recv_us - r.c_start_us for r in pairs) / 1000
        ctx.clock_obs = f'{lo:+.3f} ~ {hi:+.3f}'

    # ---- 01 시트 표
    def dts(us):
        return us_to_dt(us)
    tzname = 'UTC' + (datetime.now(OUT_TZ).strftime('%z')[:3] + ':' + datetime.now(OUT_TZ).strftime('%z')[3:])
    t11 = [
        ['실행 ID', run_id, None, '실행정보 CSV' if info.get('실행 ID') else '--run-id'],
        ['데이터 구분값(memberTag)', ref_tag, None, '실행정보 CSV' if '실행정보 CSV' in tags else ', '.join(tags) or None],
        ['실행 일시(테스트 시작 시각)', dts(parse_iso_us(start_iso)) if start_iso else None, None, '실행정보 CSV: 테스트 시작 시각'],
        ['실제 부하 발생 시작 시각', dts(tl.c0), None, ctx.bound_src],
        ['실제 부하 발생 종료 시각', dts(tl.c0 + tl.dur), None, ctx.bound_src],
        ['첫 거래 샘플의 요청 시작 시각', dts(first_start), None, 'JTL'],
        ['마지막 거래 샘플의 요청 시작 시각', dts(last_start), None, 'JTL'],
        [f'{SEG_LOAD} 길이', sec(tl.dur), '초', '부하 발생 종료 시각 − 부하 발생 시작 시각'],
        [f'{SEG_WAIT} 길이', sec(tl.obs - tl.dur), '초', '관측 종료 시각 − 부하 발생 종료 시각'],
        ['관측 종료 시각(부하 발생기 시계)', dts(tl.c0 + tl.obs), None, '부하 발생 종료 + 요청 발생 종료 뒤 대기와, 마지막 기록 시각 다음 1초 경계 가운데 늦은 시각'],
        ['관측 종료 시각(서버 시계)', dts(tl.s0 + tl.obs), None, '부하 발생기 시계의 관측 종료 시각에 시계 오차를 반영'],
        ['시간대', tzname, None, '실행정보 CSV의 시각 표기' if m else '기본값'],
        ['시계 오차(서버 시계 − 부하 발생기 시계)', args.clock_offset_ms if offset_known else '미확인', 'ms' if offset_known else None, '실행 인자 --clock-offset-ms'],
        ['시계 오차 적용 기준', tl.clock(PT_S), None, '서버 측 측정 구간은 부하 발생기 시계의 경계 시각에 시계 오차를 더해 정함. 클라이언트와 서버의 시간축은 따로 둠'],
        ['시계 오차 관찰 범위(JTL과 서버 로그가 대응된 요청 기준)', ctx.clock_obs, 'ms' if ctx.clock_obs else None,
         '하한 = (서버 요청응답 시각 − 클라이언트 요청 종료 시각)의 최댓값, 상한 = (서버 요청수신 시각 − 클라이언트 요청 시작 시각)의 최솟값. 참고용 관찰값이며 보정에 쓰지 않음'],
        ['JTL 시각 기록 방식(sampleresult.timestamp.start)', 'true(시작 시각 기록)' if ts_start else 'false(종료 시각 기록)', None,
         '실행정보 CSV' if ctx.ts_known and not args.jtl_timestamp_start else ('실행 인자' if args.jtl_timestamp_start else '기본 입력 조건(기록 없음)')],
        ['시계열 집계 간격', 1.0, '초', '고정값(시계열 표는 모두 1초 간격으로 집계)'],
        ['집계 대상 거래 요청 수', len(reqs), '건', 'JTL, 웹 애플리케이션 로그'],
        ['집계에서 제외한 준비·실행 관리 기록 수', n_non_trade, '건', 'JTL(회원 가입, 로그인, 실행 조건 확인, 실행 정보 기록 등)'],
        ['명세서 문서 버전', SPEC_VERSION, None, '측정결과집계및시각화 명세서'],
    ]
    for k in ('유형별 초당 요청 수', '요청을 발생시키는 시간(초)', '요청 발생 종료 뒤 대기(초)', '연결 제한(ms)', '응답 제한(ms)', 'JMeter 버전'):
        if info.get(k) is not None:
            v = to_num(info[k])
            t11.append([f'실행 기록: {k}', v if v is not None else info[k], None, '실행정보 CSV'])
    for k, v in meacfg.items():
        if k and k != 'resultDir':
            n = to_num(v)
            t11.append([f'사전 지정값: {k}', n if n is not None else v, None, '측정설정 CSV'])
    t12 = []
    for pt in (PT_C, PT_S):
        for seg in SEGS_LOAD_WAIT:
            a, b = tl.bounds(seg)
            t12.append([pt, seg] + tl.info(a, b, pt) + [tl.clock(pt)])
    ctx.t01 = {'실행 정보': t11, '측정 구간': t12, '준비 데이터': t13, '입력 자료': inputs.rows}

    # ---- 집계, 검증, 출력
    ctx.agg = Agg(reqs, tl, run_id)
    T = build_tables(ctx)
    validate(ctx, T)
    out_path = os.path.abspath(args.output) if args.output else os.path.join(processed, f'{run_id}_ReentrantLock비교_측정결과.xlsx')
    if os.path.exists(out_path):
        die(f'출력 파일이 이미 있다. 덮어쓰지 않는다: {out_path}')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    print('Excel 파일을 쓰는 중...')
    G = write_workbook(ctx, T, out_path)
    changed = inputs.changed()

    # ---- 화면 출력
    jtl_reqs = [r for r in reqs if r.has_jtl]
    c_res, s_res, biz = Counter(r.c_result for r in jtl_reqs), Counter(r.s_result for r in reqs if r.has_srv), Counter(r.biz for r in reqs)
    print()
    print(f'실행 ID: {run_id}')
    print(f'부하 발생 시작 ~ 종료(부하 발생기 시계): {us_to_dt(tl.c0)} ~ {us_to_dt(tl.c0 + tl.dur)}, {SEG_LOAD} {sec(tl.dur):g}초, {SEG_WAIT} {sec(tl.obs - tl.dur):g}초')
    print(f'서버 시계 기준: {tl.clock(PT_S)}')
    if ctx.clock_obs:
        print(f'시계 오차 관찰 범위(서버 시계 − 부하 발생기 시계, ms): {ctx.clock_obs} (참고용 관찰값, 보정에 쓰지 않음. 보정하려면 --clock-offset-ms)')
    for t in (TYPE_ACCEPT, TYPE_PAY):
        rs = [r for r in reqs if r.rtype == t]
        print(f'{t}: 거래 요청 {len(rs)}건(JTL {sum(1 for r in rs if r.has_jtl)}건, 서버 로그 {sum(1 for r in rs if r.has_srv)}건)')
    print(f'클라이언트 응답 결과: 정상 {c_res[R_OK]}건, 실패 {c_res[R_FAIL]}건, 결과 확인 불가 {c_res[R_UNK]}건')
    print(f'서버 응답 결과: 정상 {s_res[R_OK]}건, 비정상 {s_res[R_FAIL]}건, 결과 확인 불가 {s_res[R_UNK] + s_res[None]}건')
    print(f'업무 결과: 성공 {biz[B_OK]}건, 실패 {biz[B_FAIL]}건, 미확인 {biz[B_UNK]}건')
    h, rows = T['응답 시간 통계']
    for pt in (PT_C, PT_S):
        row = next(r for r in rows if r[1] == SEG_LOAD and r[2] == TYPE_ALL and r[3] == pt and r[4] == RES_ALL)
        if row[5]:
            print(f'{SEG_LOAD} {pt} 응답 시간(ms): N {row[5]}, Mean {row[7]:.3f}, P50 {row[8]:.3f}, P95 {row[10]:.3f}, P99 {row[11]:.3f}, Max {row[12]:.3f}')
    print(f'p6spy 기록: {len(ctx.sqls)}건' if ctx.has_sql else 'p6spy 기록: 입력 자료 없음(요청별 SQL 지표 미산출)')
    print(f'그래프: {G.count}개 작성' + (f', {len(G.skipped)}개는 원본 데이터가 없어 만들지 않음' if G.skipped else '')
          + (f', 조건부 그래프 {len(G.omitted)}개는 해당 현상이 없어 만들지 않음' if G.omitted else ''))
    bad = [s for s in val.sum if s[5] == '불일치']
    unk = [s for s in val.sum if s[5] == '미확인']
    print(f'데이터 검증: 항목 {len(val.sum)}개 가운데 불일치 {len(bad)}개, 미확인 {len(unk)}개')
    for s in bad:
        print(f'  불일치: {s[0]} — 확인 대상 {s[1]}, 불일치 {s[3]}')
    for s in unk:
        print(f'  미확인: {s[0]} — 확인 대상 {s[1]}, 미확인 {s[4]}')
    # 불일치로 판정한 기록은 어느 요청·어느 원본 위치인지 화면에 적는다(많으면 앞 20건).
    bad_rows = [d for d in val.det if d[12] == '불일치']
    for d in bad_rows[:20]:
        where = ' '.join(str(x) for x in (d[8], d[9]) if x)
        print(f'    불일치 기록: {d[4]} | {d[5]} | 요청 ID {d[1] or "-"} | 기준 {d[6]} | 실제 {d[7]}' + (f' | {where}' if where else ''))
    if len(bad_rows) > 20:
        print(f'    불일치 기록은 모두 {len(bad_rows)}건이고 앞 20건만 적었다.')
    for kind, affected in inputs.missing:
        print(f'  입력 자료 없음: {kind} → 영향: {affected}')
    if changed:
        print('경고: 실행 중 내용이 바뀐 입력 파일이 있다: ' + ', '.join(os.path.basename(p) for p in changed))
    print(f'저장한 파일: {out_path}')


if __name__ == '__main__':
    main()
