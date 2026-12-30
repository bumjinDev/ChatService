# -*- coding: utf-8 -*-
"""
예약·대화 테이블의 인덱스 적용 전후 비교 테스트(실행17, 공정 모드, 요청마다 구매 수량이 다름) 측정 결과 집계 및 시각화 스크립트

실행16의 스크립트를 복사해 이 설명과 실행 방법의 실행 번호만 바꿨다. 집계 방법은 실행16과 같다. 실행16의 스크립트에 있던 설명은 다음과 같다.
실행15의 스크립트(가공 결과 폴더 상품당126건_rl08f)를 복사해 입력 파일을 찾는 방법만 바꿨다(2026-12-30). 집계 방법은 실행15와 같다.
- 가공 결과 폴더, 원본 결과 폴더, 테스트데이터 폴더의 이름이 같으므로(예: 인덱스없음), 테스트데이터에서 이름이 같은 폴더를 찾아 입력 파일을 읽는다.
실행15의 스크립트에 있던 설명은 다음과 같다.
실행13의 스크립트(가공 결과 폴더 상품당126건_rl06g)를 복사해, 요청마다 구매 수량이 다른 측정을 집계하도록 아래를 바꿨다(2026-12-29). 고치기 전 스크립트는 같은 폴더의 수정전백업에 있다.
- 기회 상실과 기회 획득의 판정: 먼저 접수된 요청의 수 대신, 접수 순서대로 구매 수량을 빼며 다시 계산한 결과와 실제 거래 결과를 비교한다.
  고치기 전에는 INSUFFICIENT_STOCK으로 거절되면 남은 수량을 0개로 보았다. 구매 수량이 여러 개이면 수량이 남아 있어도 이 코드로 거절되므로 이 방법은 쓰지 않는다.
- 같은 계산을 실제 획득 순서로도 해서 서버의 거래 결과와 비교하는 검사와, 서버 로그의 구매 수량이 준비 자료와 같은지 확인하는 검사를 02 시트의 「정합성·데이터 검증」 표에 더했다.
- 00_상품별결과요약 시트에 요청 수량 합계, 접수 순서대로 처리했을 때의 성립 건수, 기회를 잃은 수량, 기회를 얻은 수량, 먼저 락을 획득한 요청의 구매 수량을 더했다.
  구매 수량이 다르면 거래 성립 건수가 처리 순서에 따라 달라지므로 거래 성립과 수량 부족 거절의 기대값은 적지 않는다.
- 10_락획득결과 시트에 구매 수량과 접수 순서대로 처리했을 때의 결과를 더했다.
- 수량이 소진된 시점을 거래 건수가 아니라 거래한 수량의 합으로 구한다.
- 테스트데이터 디렉터리에 「(구분값)_N번째테스트」 디렉터리가 있으면 그 안에서 입력 파일을 찾는다.
실행13의 스크립트에 있던 설명은 다음과 같다.
상품 100개를 측정한 실행13의 스크립트(가공 결과 폴더 상품당18건_rl06)를 복사해 이 설명과 실행 방법의 파일 이름만 바꿨다. 집계 방법은 같으며, 그 스크립트에 있던 설명은 다음과 같다.
실행12의 스크립트(가공 결과 폴더 상품당18건_rl05)를 복사해 이 설명과 실행 방법의 실행 번호만 바꿨다. 집계 방법은 실행12와 같다. 실행12의 스크립트에 있던 설명은 다음과 같다.
실행08의 스크립트(가공 결과 폴더 초당25건_rl01q)를 복사해, 상품 200개에 상품마다 요청 18건을 전송하고 수량 부족 거절이 생기는 측정을 집계하도록 아래를 바꿨다.
- 00_상품별결과요약 시트를 맨 앞에 넣었다. 측정 전체의 합계와, 상품마다 한 행으로 거래 성립, 수량 부족 거절, 순서 역전, 기회 상실의 건수를 싣는다.
- 상품이 2개 이상이면 09_락동작흐름과 10_락획득결과 시트에 모든 상품을 표 하나로 싣고, 상품 번호로 거를 수 있게 했다. 상품이 1개이면 두 시트의 구성은 실행08의 스크립트와 같다.
- 10_락획득결과 시트의 요청별 표에 거래 결과, 거절 사유, 기회 판정 열을 더했다(상품이 2개 이상일 때).
- 수량 부족 거절의 오류 코드에 PRODUCT_NOT_ON_SALE을 더했다. 수량이 모두 등록 가격 결제로 소진되면 상품이 판매 종료 상태가 되고, 그 뒤의 요청은 이 코드로 거절된다.
  이 요청들은 거래 가능 수량을 계산하기 전에 거절되어 로그에 거래가능수량이 없으므로, 기회 상실을 판정할 때 거래 가능 수량을 0개로 본다.
- 01 시트의 「실행 정보」와 「준비 데이터」 표가 상품 수, 상품별 요청 수, 전송 간격을 읽도록 했다.
- 06_응답결과및오류 시트의 「오류 유형·코드별 집계」 표에서 수량 부족 거절을 제외하고, 요청 유형마다 그 표 아래에 「수량 부족 거절 집계」 표를 따로 만든다(2026-12-25, 실행13에서 추가).
실행08의 스크립트에 있던 설명은 다음과 같다.
- 02, 03, 07, 08, 11 시트의 잠금 시각과 잠금 대기·보유 시간은 락요청상태로그·락획득상태로그·락해제상태로그로 계산한다. 12 시트의 구매자 ID는 결제시작 로그에서 읽는다.
- 09_락동작흐름 시트는 락 요청 직전, 락 획득 직후, 락 해제 직전에 기록한 락 상태와 대기열을 시간순으로 싣는다.
- 10_락획득결과 시트는 대기열에 들어간 순서(접수 순서)와 락을 획득한 순서를 요청마다 비교한다.
- 09·10번 시트는 새 락 로그 6개만 사용한다. 잠금 모드, 거래결과, 거절사유, 거래가능수량은 락 상태 로그에 추가한 항목에서 읽는다.
두 시트와 00_상품별결과요약 시트는 락요청상태로그, 요청시대기열로그, 락획득상태로그, 획득시대기열로그, 락해제상태로그, 해제시대기열로그가 모두 있는 측정 결과에만 만든다.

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
00_상품별결과요약부터 12_거래정합성까지 13개 시트를 담은 Excel 파일 하나를 만든다(명세서 제6장의 시트 가운데 성능측정그래프를 제외한 10개 시트와 00_상품별결과요약, 09_락동작흐름, 10_락획득결과 시트).
명세서의 성능측정그래프, 측정데이터검증, SQL실행분석, DB내부동작 시트(명세서의 시트 번호 11~14)는 만들지 않는다.
데이터 검증 결과는 화면과 02_측정결과요약 시트의 「정합성·데이터 검증」 표에 나온다. 요청별 SQL 건수와 수행 시간은 02·03 시트에 남는다.
입력 파일은 읽기만 한다. 출력 파일이 이미 있으면 덮어쓰지 않고 중단한다.

[실행 방법]
이 스크립트를 가공 결과 디렉터리(실행결과_가공\\{실행 폴더}\\{측정 이름})에 두고 인자 없이 실행하면,
같은 구조의 원본 결과 디렉터리(실행결과_원본\\...)와 테스트데이터 디렉터리(테스트데이터\\{실행 폴더}\\{측정 이름})를 찾아 입력 파일을 고른다.

    py -V:3.13 .\\003_세부작업04_실행17_ReentrantLock비교_측정결과집계및시각화_2026-12-30.py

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

[필요한 패키지] openpyxl(Excel 읽기), xlsxwriter(Excel 쓰기)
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

# 내부 처리 구간 네 개와 그 합계의 이름. 잠금 획득 시도 전 처리: 요청수신→락요청상태로그, 잠금 대기: 락요청상태로그→락획득상태로그, 잠금 보유: 락획득상태로그→락해제상태로그,
# 잠금 해제 후 처리: 락해제상태로그→요청응답, 서버 처리 시간: 요청수신→요청응답. 명세서에서는 차례로 「잠금 획득 시도 전 처리 시간」, 「잠금 획득 소요 시간」,
# 「잠금 유지 시간」, 「잠금 해제 로그 이후 처리 시간」, 「전체 서버 처리 시간」이라고 부른다.
PROC = ['잠금 획득 시도 전 처리 시간', '잠금 대기 시간', '잠금 보유 시간', '잠금 해제 후 처리 시간']
PROC_TOTAL = '서버 처리 시간'
ERR_TYPES = ['HTTP 4xx', 'HTTP 5xx', '업무 오류', '연결 실패', '응답 시간 초과', '응답 검증 실패', '응답 결과와 서버 내부 처리 결과 불일치', '기타 실패', '결과 확인 불가']
# 07_지연및미완료요청의 지연·미완료 요청 분류. 오류로 종료되지는 않았지만 처리가 지연되었거나 끝까지 완료되지 않은 요청을 요청 단위로 분류한다.
RESP_LONG_MS = 10_000     # 05의 「응답 시간 구간별 요청 수」 표에서 10초 이상 지연된 요청을 구분하는 기준 시간(ms). 목표 응답 시간 1초는 DELAY_LIMIT_MS를 함께 쓴다
DELAY_LIMIT_MS = 1000    # DL_SLOW의 기준 시간(ms): 정상 응답의 클라이언트 응답 시간이 이 값을 초과하면 DL_SLOW다
DL_SLOW, DL_NO_JTL = f'{DELAY_LIMIT_MS / 1000:g}초 초과 정상 응답', 'JMeter 기록 누락'
DL_NO_RECV, DL_NO_RESP, DL_NO_TX = '서버 수신 로그 누락', '서버 응답 로그 누락', '커밋·롤백 로그 누락'
DELAY_TYPES = [DL_SLOW, DL_NO_JTL, DL_NO_RECV, DL_NO_RESP, DL_NO_TX]
DELAY_NEED_WEB = {DL_NO_JTL, DL_NO_RECV, DL_NO_RESP, DL_NO_TX}    # 웹 애플리케이션 로그가 있어야 판정할 수 있는 분류
SQL_CATS = ['statement', 'commit', 'rollback']
REQUIRED_STEPS = ['요청수신', '락요청상태로그', '락획득상태로그', '락해제상태로그', '요청응답']
TX_END_STEPS = ['커밋완료', '롤백완료', '확정여부미확인']
INFO_H = ['구간 시작 시각', '구간 종료 시각', '구간 길이(초)', '시작 후 경과 시간(초)']
# 05의 「응답 시간 시계열」 표: 요청 결과마다 두는 열 묶음의 순서와, 한 묶음의 열 이름
RT_SERIES_RES = (RES_ALL, RES_OK, RES_FAIL)
RT_SERIES_STATS = ['표본 수', 'Mean(ms)', 'P95(ms)', 'Max(ms)']
TRACE_H = ['입력 파일명', '시트명 또는 원본 행·로그 줄 번호', '대응 상태']

# 시트 이름(명세서 제6.1절)과 시트별 표 이름. 시계열 표는 모두 1초 간격으로 집계한다.
SHEETS = {n[:2]: n for n in ('00_상품별결과요약', '01_측정환경및조건', '02_측정결과요약', '03_요청별측정결과', '04_요청및처리량', '05_응답시간', '06_응답결과및오류',
                             '07_지연및미완료요청', '08_애플리케이션처리시간', '09_락동작흐름', '10_락획득결과', '11_상품별잠금', '12_거래정합성')}
TABLES = {
    '00': ['상품별 결과'],
    '01': ['실행 정보', '측정 구간', '준비 데이터', '입력 자료'],
    '02': ['요청 및 처리량', '응답 시간', '응답 및 거래 결과', '미완료 요청 및 해소', '내부 처리 및 SQL', '정합성·데이터 검증'],
    '03': ['요청별 측정결과'],
    '04': ['요청 및 처리량 시계열(1초 집계)', '서버 수신 확인'],
    '05': ['응답 시간 통계', '응답 시간 구간별 요청 수', '응답 시간 시계열'],
    '06': ['응답 결과 요약', '응답률·오류율 시계열', '오류 유형·코드별 집계', '오류 상세'],
    '07': ['지연·미완료 요청 요약', '지연·미완료 요청 시계열(1초 집계)', '지연·미완료 요청 상세'],
    '08': ['처리 구간별 시간 통계', '평균 처리 시간 구성'],
    '09': ['락 동작 흐름'],
    '10': ['락 획득 결과', '10초 단위 순서 역전 집계', '5초 단위 추월과 거래 기회 집계'],
    '11': ['상품별 잠금 통계'],
    '12': ['검증 요약', '상품·회원 단위 검증 상세', '요청 단위 불일치·미확인 상세'],
}
TABLE_SHEET = {name: no for no, names in TABLES.items() for name in names}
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
    if start_step in ('락요청상태로그', '요청시대기열로그'):
        return 1
    if start_step in ('락해제상태로그', '해제시대기열로그'):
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
        marks = [(r.steps[s]['line'] if s in r.steps and r.steps[s]['line'] is not None else None) for s in ('락요청상태로그', '락획득상태로그', '락해제상태로그')]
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
    r.s_product = any_field('상품ID', ['락요청상태로그', '락획득상태로그'])
    r.s_offer = any_field('제안ID', ['수락시작']) if r.rtype != TYPE_PAY else None
    r.s_order = any_field('주문ID', ['주문저장처리완료'])
    r.s_rsv = any_field('예약ID', ['예약저장처리완료'])
    r.s_buyer = any_field('구매자ID', ['결제시작', '수락시작'])
    r.recv_us, r.lockreq_us, r.lockacq_us = r.t('요청수신'), r.t('락요청상태로그'), r.t('락획득상태로그')
    r.lockrel_us, r.resp_us = r.t('락해제상태로그'), r.t('요청응답')
    r.commit, r.rollback, r.tx_unknown = '커밋완료' in r.steps, '롤백완료' in r.steps, '확정여부미확인' in r.steps
    r.commit_us, r.rollback_us = r.t('커밋완료'), r.t('롤백완료')
    r.tx_us = r.commit_us if r.commit else r.rollback_us
    r.s_code, r.s_err = r.sf('요청응답', '응답상태'), r.sf('요청응답', '오류코드')
    n = r.nano
    r.d_pre, r.d_acq = dms(n('요청수신'), n('락요청상태로그')), dms(n('락요청상태로그'), n('락획득상태로그'))
    r.d_hold, r.d_post = dms(n('락획득상태로그'), n('락해제상태로그')), dms(n('락해제상태로그'), n('요청응답'))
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
# 거래 정합성(12_거래정합성)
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
        # 09_락동작흐름의 시점별 행 색
        self.f_flow = {k: {n: f(dict(base, bg_color=c, bottom=1, bottom_color='#D9D9D9', **e)) for n, e in
                           (('text', {}), ('num', {'num_format': '0', 'align': 'center'}), ('mid', {'align': 'center'}), ('time', {'num_format': 'hh:mm:ss.000', 'align': 'left'}))}
                       for k, c in (('요청접수', '#FFFFFF'), ('획득', '#E2EFDA'), ('해제', '#EDEDED'), ('추월', '#F8B88B'))}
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
    ctx.inflight_events = {}    # (측정 지점, 요청 유형) -> [(경과 시간, 그 시각의 기록을 반영한 뒤의 미완료 요청 수)]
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
    short_cell = {}    # (요청 유형, 측정 구간, 측정 지점)별 수량 부족 거절의 업무 오류 코드별 건수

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
                # 수량 부족 거절은 테스트에서 의도한 정상 결과이므로 오류 유형 표의 HTTP 4xx와 업무 오류에서 제외하고 따로 집계한다.
                # 응답 결과와 서버 내부 처리 결과 불일치 등 다른 오류 유형에도 해당하는 요청은 그 유형에는 그대로 집계한다.
                short = {id(r): (r.c_err if pt == PT_C else r.s_err) for r in ended
                         if A.result(r, pt) == R_FAIL and (r.c_err if pt == PT_C else r.s_err) in SHORTAGE_CODES}
                short_cell[(t, seg, pt)] = (len(ended), Counter(short.values()))
                counts = {}
                for et in ERR_TYPES:
                    hit = [r for r in ended if et in (r.err_c if pt == PT_C else r.err_s) and not (et in ('HTTP 4xx', '업무 오류') and id(r) in short)]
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
    # 수량 부족 거절 표: 업무 오류 코드마다 한 행. 열 구성은 오류 유형 표와 같고, 마지막 두 행은 합계와 비율의 분모다.
    ctx.short_tables = {}
    for t in TYPES:
        cells = [short_cell[(t, seg, pt)] for seg in SEGS_LOAD for pt in (PT_C, PT_S)]
        pivot = [[code] + [v for den, counts in cells for v in (counts[code], ratio(counts[code], den, 100.0))] for code in sorted({c for _, counts in cells for c in counts})]
        pivot.append(['수량 부족 거절 합계'] + [v for den, counts in cells for v in (sum(counts.values()), ratio(sum(counts.values()), den, 100.0))])
        pivot.append(['전체 종료·응답 수(건)'] + [v for den, _ in cells for v in (den, None)])
        ctx.short_tables[t] = pivot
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
    # 요청 1건당 1행인 잠금 시간 표는 11에 두지 않는다. 요청별 잠금 대기 시간과 잠금 보유 시간은 03의 「요청별 측정결과」 표에 있다.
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
    # 12에는 DB 상태 검증만 둔다. 로그 기반 검증의 대조 행은 웹 애플리케이션 로그 정리 Excel의 2_단계별기댓값과실제값에 있으므로 싣지 않는다.
    # 요청별 검증 결과(로그 기반 정합성 결과, DB 상태 검증 결과)와 커밋·롤백, 업무 결과는 03의 「요청별 측정결과」 표에 있다.
    # 측정 뒤 DB 상태 조회 자료가 없으면 세 표를 만들지 않는다(시트에는 「미산출: 입력 자료 없음」으로 나온다).
    if ctx.has_db_after:
        vrows = [v for v in ctx.verify_rows if v['basis'] == 'DB']
        # 대조 행(v['row'])의 열 순서: 실행 ID, 요청 ID, 검증 대상 유형, 대상 ID, 검증 항목, 측정 전 값, 기대값, 실제값, 차이, 검증 결과, 근거 구분, 입력 파일명, 위치, 대응 상태
        head = ['실행 ID', '요청 ID', '검증 대상 유형', '대상 ID', '검증 항목', '측정 전 값', '기대값', '실제값', '차이', '검증 결과']
        # 12의 두 상세 표에는 원본 추적 열 가운데 입력 파일명과 위치만 두고, 「대응 상태」 열은 두지 않는다.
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

    # ---- 02 「정합성·데이터 검증」 표에 넣을 락 상태 로그·대기열 로그 검사
    check_lock_logs(ctx)
    # ---- 09_락동작흐름, 10_락획득결과의 표
    build_lock_flow_tables(ctx, T)
    return T


# ----------------------------------------------------------------------------------------------------------------------
# 거래 기회 판정에 쓰는 값과, 락 상태 로그·대기열 로그의 기록 상태 검사
# ----------------------------------------------------------------------------------------------------------------------
J_LOSS, J_GAIN, J_SAME, J_EXCL = '기회 상실', '기회 획득', '예상 결과와 같음', '집계 제외'
# 수량 부족으로 거절할 때의 업무 오류 코드. 가격 제안 수락은 RESERVATION_QUANTITY_EXCEEDED, 등록 가격 결제는 PRODUCT_RESERVED 또는 INSUFFICIENT_STOCK이다.
# PRODUCT_NOT_ON_SALE은 수량이 모두 결제로 소진되어 판매 종료된 상품의 요청을 거절할 때의 코드다. 이 테스트의 상품은 판매 중으로 등록되고, 판매 종료되는 경우는 수량 소진뿐이다
SHORTAGE_CODES = {'RESERVATION_QUANTITY_EXCEEDED', 'PRODUCT_RESERVED', 'INSUFFICIENT_STOCK', 'PRODUCT_NOT_ON_SALE'}
LOCK_CHECK = '락 상태·대기열 로그: '      # 02 「정합성·데이터 검증」 표의 검사 항목 이름 앞부분


def check_lock_logs(ctx):
    """락 상태 로그 3개와 대기열 로그 3개의 기록 상태 검사 5개를 val에 남긴다."""
    reqs, val, kind, aff = ctx.reqs, ctx.val, '웹 애플리케이션 로그', '09, 10'
    names = [name for pair in FLOW_LOGS.values() for name in pair]
    recs = [r for r in reqs if any(name in r.steps for name in names)]

    def bad_row(item, problem, expect, actual, r, affected=aff):
        val.detail(LOCK_CHECK + item, problem, expect, actual, kind, affected, '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc)

    # 1. 로그 6개가 모두 있는 요청
    full = [r for r in recs if all(r.nano(name) is not None for name in names)]
    val.summary(LOCK_CHECK + '로그 6개가 모두 있는 요청', len(recs), len(full), len(recs) - len(full))
    for r in recs:
        lost = [name for name in names if r.nano(name) is None]
        if lost:
            bad_row('로그 6개 기록', '락 상태 로그 또는 대기열 로그가 없음', '로그 6개 모두 기록', ', '.join(lost) + ' 없음', r)
    # 2. 요청마다 로그 6개의 순서
    n_bad = 0
    for r in full:
        ns = [r.nano(name) for name in names]
        if any(b < a for a, b in zip(ns, ns[1:])):
            n_bad += 1
            bad_row('로그 순서', 'nanoTime 순서가 요청 직전 → 획득 직후 → 해제 직전과 다름', ' ≤ '.join(names), ' / '.join(str(n) for n in ns), r)
    val.summary(LOCK_CHECK + '요청 직전, 획득 직후, 해제 직전의 순서로 기록됨', len(full), len(full) - n_bad, n_bad)
    # 3. 앞 요청이 락을 해제하기 직전의 로그보다 다음 요청이 락을 획득한 로그가 뒤에 있는지
    by_pid = defaultdict(list)
    for r in full:
        by_pid[r.sf('락획득상태로그', '상품ID')].append(r)
    total = n_bad = 0
    for xs in by_pid.values():
        xs.sort(key=lambda r: r.nano('락획득상태로그'))
        total += len(xs) - 1
        for prev, cur in zip(xs, xs[1:]):
            if cur.nano('락획득상태로그') <= prev.nano('해제시대기열로그'):
                n_bad += 1
                bad_row('락 점유 겹침', '앞 요청이 락을 해제하기 전에 다음 요청이 락을 획득함', f"{prev.req_id}의 해제시대기열로그 {prev.nano('해제시대기열로그')}보다 큰 nanoTime",
                        cur.nano('락획득상태로그'), cur)
    val.summary(LOCK_CHECK + '앞 요청이 락을 해제한 뒤에 다음 요청이 락을 획득함', total, total - n_bad, n_bad)
    # 4. 락을 점유하는 동안 대기열에서 나가는 스레드가 없으므로, 해제 직전 대기열은 획득 직후 대기열로 시작해야 한다. 접수 순서를 대기열로 구하는 전제다
    n_bad = 0
    for r in full:
        q1, q2 = r.sf('획득시대기열로그', '대기열') or '-', r.sf('해제시대기열로그', '대기열') or '-'
        a, b = ([] if q == '-' else q.split(',') for q in (q1, q2))
        if b[:len(a)] != a:
            n_bad += 1
            bad_row('대기열 순서', '해제 직전 대기열의 앞부분이 획득 직후 대기열과 다름', q1, q2, r)
    val.summary(LOCK_CHECK + '락을 점유하는 동안 대기 순서가 유지되고 새 스레드는 맨 뒤에 추가됨', len(full), len(full) - n_bad, n_bad)
    # 5. 잠금 모드
    want = norm((ctx.info or {}).get('서버에 적용해야 하는 잠금 모드'))
    states = [pair[0] for pair in FLOW_LOGS.values()]
    modes = [(r, [r.sf(name, '잠금모드') for name in states if name in r.steps]) for r in recs]
    unk = [r for r, ms in modes if want is None or None in ms or not ms]
    bad = [(r, ms) for r, ms in modes if want is not None and any(m not in (None, want) for m in ms)]
    n_unk = len({id(r) for r in unk} - {id(r) for r, _ in bad})
    val.summary(LOCK_CHECK + '잠금모드가 실행 정보 파일의 「서버에 적용해야 하는 잠금 모드」와 같음', len(recs), len(recs) - len(bad) - n_unk, len(bad), n_unk)
    for r, ms in bad:
        bad_row('잠금모드', '락 상태 로그의 잠금모드가 실행 정보 파일과 다름', want, ', '.join(str(m) for m in ms), r, '09, 10, 11(잠금 모드가 다른 서버의 결과)')


# ----------------------------------------------------------------------------------------------------------------------
# 09_락동작흐름, 10_락획득결과: 락 요청 직전, 획득 직후, 해제 직전에 기록한 락 상태와 대기열
# ----------------------------------------------------------------------------------------------------------------------
# 09·10번 시트의 「요청」 열 설명
REQ_ID_NOTE = ('요청 열의 값은 JMeter가 요청마다 부여해 HTTP 헤더로 보낸 식별자다. pay는 등록 가격 결제, accept는 가격 제안 수락이고, '
               '뒤의 번호는 서버에 도착한 순서나 락을 획득한 순서가 아니다.')
# 09·10번 시트는 아래 로그 6개만 사용한다. 시점 -> (락 상태를 기록한 로그, 대기열을 기록한 로그)
FLOW_LOGS = {'요청접수': ('락요청상태로그', '요청시대기열로그'), '획득': ('락획득상태로그', '획득시대기열로그'), '해제': ('락해제상태로그', '해제시대기열로그')}


def thread_no(name):
    """서버 스레드 이름에서 번호만 돌려준다(http-nio-8186-exec-7 → 7). 번호가 없는 이름은 그대로 돌려준다."""
    m = re.search(r'-exec-(\d+)$', name or '')
    return int(m.group(1)) if m else name


def request_qty(r):
    """요청 한 건의 구매 수량. 서버가 수량을 판단하기 전에 기록한 로그(결제는 결제시작, 가격 제안 수락은 수락시작)의 요청수량을 읽는다."""
    v = to_num(r.sf('결제시작', '요청수량'))
    return v if v is not None else to_num(r.sf('수락시작', '요청수량'))


def replay(order, init, key):
    """order의 순서대로 구매 수량을 빼며 거래 성립 여부를 다시 계산한다. 결과는 x[key]에, 그 요청을 판단할 때의 거래 가능 수량은 x[key + '_left']에 넣는다.
    거래 가능 수량보다 많이 요청하면 거절되고, 거절된 요청은 수량을 줄이지 않는다. 수량 부족 외의 사유로 거절된 요청은 어느 순서에서나 거절되므로 건너뛴다."""
    left = init
    for x in order:
        if x['other_reject']:
            continue
        x[key + '_left'] = left
        x[key] = x['qty'] <= left
        if x[key]:
            left -= x['qty']


def judge_opportunity(xs, init):
    """접수된 순서대로 처리했을 때의 예상 결과와 실제 거래 결과를 비교해 기회 상실과 기회 획득을 판정한다. xs는 한 상품의 요청을 획득 순서로 정렬한 목록, init은 상품의 최초 수량이다.

    - 예상 결과: 최초 수량에서 시작해 접수 순서대로 구매 수량을 빼며 다시 계산한다. 요청마다 구매 수량이 달라도 판정할 수 있다
    - 기회 상실: 예상 결과는 거래 성립인데 실제로는 수량 부족으로 거절된 요청. 접수 순서대로 처리해도 거절되는 요청은 포함하지 않는다
    - 계산 방법 확인: 같은 계산을 실제 획득 순서로도 해서 실제 거래 결과, 로그의 거래가능수량과 비교한다. 하나라도 다르면 그 상품은 판정하지 않는다
    구매 수량은 결제시작·수락시작 로그, 거래결과·거절사유·거래가능수량은 락해제상태로그에서 읽는다. 실제 획득 순서의 계산과 다른 요청의 목록을 돌려준다"""
    for x in xs:
        x['qty'], x['expect'], x['actual_calc'] = request_qty(x['r']), None, None
        x['result'], x['reason'] = x['r'].sf('락해제상태로그', '거래결과'), x['r'].sf('락해제상태로그', '거절사유')
        x['other_reject'] = x['result'] == '거절' and x['reason'] not in SHORTAGE_CODES
    problem = None
    if init is None:
        problem = '상품의 최초 수량을 확인할 수 없음'
    elif any(x['result'] not in ('성립', '거절') for x in xs):
        problem = '같은 상품에 거래결과 기록이 없는 요청이 있음'
    elif any(x['qty'] is None for x in xs if not x['other_reject']):
        problem = '같은 상품에 요청수량 기록이 없는 요청이 있음'
    wrong = []
    if problem is None:
        replay(sorted(xs, key=lambda z: z['rank']), init, 'expect')
        replay(xs, init, 'actual_calc')
        for x in xs:
            if x['other_reject']:
                continue
            logged = to_num(x['r'].sf('락해제상태로그', '거래가능수량'))
            if x['actual_calc'] != (x['result'] == '성립') or (logged is not None and logged != x['actual_calc_left']):
                wrong.append(x)
        if wrong:
            problem = '실제 처리 순서로 계산한 결과가 서버 기록과 다름'
    for x in xs:
        if x['other_reject']:
            x['judge'] = f'{J_EXCL}: 수량 부족 외 거절'
        elif problem is not None:
            x['judge'], x['expect'] = f'{J_EXCL}: {problem}', None
        else:
            x['judge'] = J_SAME if x['expect'] == (x['result'] == '성립') else (J_LOSS if x['expect'] else J_GAIN)
    return wrong


def build_lock_flow_tables(ctx, T):
    """상품마다 요청접수와 락 획득·해제를 시간순으로 늘어놓고, 앞 요청이 해제하기 직전의 대기열로 다음 획득이 추월인지 판단한다.

    - 다음에 락을 획득한 요청: 같은 상품에서 락획득상태로그가 바로 다음에 기록된 요청
    - 추월: 락을 해제하기 직전의 대기열에 스레드가 있는데, 다음에 락을 획득한 스레드가 맨 앞 스레드가 아닌 경우
    - 접수 순서: 대기열에 들어간 순서. 새 스레드는 대기열의 맨 뒤에 들어가므로 대기열 로그에 처음 나타난 순서와 같다.
      대기열을 거치지 않고 락을 획득한 요청은 획득한 순간을 접수로 본다. lock() 직전에 부여한 접수순번은 대기열에 들어간 순서와 다를 수 있어 사용하지 않는다
    - 락 대기 시간: 요청시대기열로그부터 락획득상태로그까지, 락 보유 시간: 락획득상태로그부터 해제시대기열로그까지(nanoTime 기준)
    - 요청 유형은 로그 앞부분의 기능명, 요청 처리 스레드는 락획득상태로그의 보유스레드, 잠금 모드는 락요청상태로그의 잠금모드에서 읽는다"""
    ctx.lock_flow = []
    prods = ctx.prep['products']
    wrong_all, qty_pairs = [], []    # 실제 획득 순서의 계산과 다른 요청, (요청, 로그의 구매 수량, 준비 자료의 구매 수량)
    by_pid = defaultdict(list)
    for r in ctx.reqs:
        if '락획득상태로그' not in r.steps:
            continue
        if any(name not in r.steps for pair in FLOW_LOGS.values() for name in pair):
            return    # 새 로그가 없는 측정 결과는 두 시트를 만들지 않는다
        by_pid[r.sf('락획득상태로그', '상품ID')].append({'r': r, 'seq': None, 'thread': r.sf('락획득상태로그', '보유스레드'), 'rtype': TYPE_PAY if r.steps['락획득상태로그'].get('feature') == '결제' else TYPE_ACCEPT, 'rank': None, 'rank_t': None, 'rank_n': None, 'unsure': False})

    def queue_of(x, point):
        names = x['r'].sf(FLOW_LOGS[point][1], '대기열')
        return names.split(',') if names and names != '-' else []

    def owner_of(x, point):
        name = x['r'].sf(FLOW_LOGS[point][0], '보유스레드')
        return None if name in (None, '-') else thread_no(name)

    for pid in sorted(by_pid, key=lambda p: (len(p or ''), p or '')):
        # 획득 순서: 락획득상태로그를 기록한 순서. 락을 점유한 상태에서 기록하므로 실제 획득 순서와 같다
        xs = sorted(by_pid[pid], key=lambda z: z['r'].nano('락획득상태로그'))
        by_thread = defaultdict(list)
        for k, x in enumerate(xs, 1):
            x['seq'] = k
            by_thread[x['thread']].append(x)
        n_wait = n_order = n_over = n_near = 0
        flow = []
        overtakers = []    # 추월한 요청
        asked = sorted(x['r'].nano('요청시대기열로그') for x in xs)
        prev = None
        for x in xs:
            r = x['r']
            # 요청접수
            owner, n = owner_of(x, '요청접수'), len(queue_of(x, '요청접수'))
            if owner is None:
                note = f'락은 비어 있지만 {n}개가 대기 중' if n else '락이 비어 있고, 대기 중인 스레드 없음'
            else:
                note = f'{owner}번이 점유 중, ' + (f'{n}개가 대기 중' if n else '대기 중인 스레드 없음')
            flow.append((x, '요청접수', False, note))
            # 획득: 앞 요청이 락을 해제하기 직전의 대기열과 비교한다
            waiting = queue_of(prev, '해제') if prev is not None and prev['seq'] + 1 == x['seq'] else []
            over = False
            if not waiting:
                note = '대기 중인 스레드가 없는 상태에서 획득'
            else:
                n_wait += 1
                # 앞 요청이 락을 해제하기 직전부터 이 요청이 락을 획득할 때까지 새 요청이 락을 요청했는지 확인한다
                n_near += bisect.bisect_left(asked, r.nano('락획득상태로그')) > bisect.bisect_right(asked, prev['r'].nano('해제시대기열로그'))
                ahead = waiting[:waiting.index(x['thread'])] if x['thread'] in waiting else waiting
                if not ahead:
                    n_order += 1
                    note = f"맨 앞의 {thread_no(x['thread'])}번이 획득"
                else:
                    n_over += 1
                    over = True
                    overtakers.append(x)
                    note = f'추월: 대기 중인 {len(ahead)}개보다 먼저 획득'
            flow.append((x, '획득', over, note))
            # 해제
            n = len(queue_of(x, '해제'))
            flow.append((x, '해제', False, f'{n}개가 대기 중' if n else '대기 중인 스레드 없음'))
            prev = x
        # 서버 로그에 출력된 순서로 늘어놓는다. 줄 번호가 없는 입력이면 nanoTime 순서를 쓴다
        has_line = all(isinstance(x['r'].steps[FLOW_LOGS[p][1]]['line'], int) for x, p, _, _ in flow)
        flow.sort(key=lambda z: z[0]['r'].steps[FLOW_LOGS[z[1]][1]]['line'] if has_line else z[0]['r'].nano(FLOW_LOGS[z[1]][1]))
        rows = []
        for x, point, over, note in flow:
            q, owner = queue_of(x, point), owner_of(x, point)
            rows.append(['추월' if over else point, us_to_dt(x['r'].t(FLOW_LOGS[point][0])), point, x['r'].req_id, thread_no(x['thread']), '없음' if owner is None else owner,
                         len(q), ', '.join(str(thread_no(th)) for th in q) or '-', note])
        # 접수 순서: 락을 획득한 순서대로 점유 직후와 해제 직전의 대기열을 읽어, 처음 나타난 스레드의 요청에 번호를 매긴다
        mode = xs[0]['r'].sf('락요청상태로그', '잠금모드') or '기록되지 않은'
        fair = mode == '공정'
        n_rank = unmatched = 0
        prev = None
        for x in xs:
            direct = x['rank'] is None    # 대기열에 나타난 적 없이 락을 획득한 요청
            if direct:
                n_rank += 1
                x['rank'], x['rank_t'], x['rank_n'] = n_rank, x['r'].t('락획득상태로그'), x['r'].nano('락획득상태로그')
            for point in ('획득', '해제'):
                for th in queue_of(x, point):
                    # 그 스레드가 기다리는 동안 처리하던 요청은 이 요청보다 나중에 락을 획득한 그 스레드의 첫 요청이다
                    z = next((z for z in by_thread[th] if z['seq'] > x['seq']), None)
                    if z is None:
                        unmatched += 1
                    elif z['rank'] is None:
                        n_rank += 1
                        name = FLOW_LOGS[point][1]
                        z['rank'], z['rank_t'], z['rank_n'] = n_rank, x['r'].t(name), x['r'].nano(name)    # 접수 시각: 대기열에서 처음 확인된 로그의 시각
                        # 비공정 모드에서 대기열을 거치지 않은 획득과 새 요청의 대기열 진입이 겹치면 둘의 순서를 구분할 수 없다
                        if point == '획득' and direct and not fair and prev is not None and z['r'].nano('요청시대기열로그') < x['r'].nano('락획득상태로그'):
                            x['unsure'] = z['unsure'] = True
            prev = x

        # 10초 단위 순서 역전 집계: 접수 시각이 속한 10초 구간별로 센다. 0초는 첫 락요청상태로그의 시각이다
        t0 = min(x['r'].t('락요청상태로그') for x in xs)
        by_el = [(x['rank_t'] - t0, x['seq'] - x['rank']) for x in xs]
        step = 10_000_000
        a = min(0, min(e for e, _ in by_el) // step * step)
        last = max(e for e, _ in by_el) + 1
        bins = []
        while a < last:
            bins.append((f'{a // 1_000_000}~{(a + step) // 1_000_000}초', [d for e, d in by_el if a <= e < a + step]))
            a += step
        bins.append(('전체', [d for _, d in by_el]))
        ten = [[label, len(ds), sum(1 for d in ds if d), sum(1 for d in ds if d) * 100 / len(ds) if ds else None, sum(1 for d in ds if d > 0), sum(1 for d in ds if d < 0)]
               for label, ds in bins]

        # 5초 단위 추월과 거래 기회 집계: 요청 유형마다 접수 시각이 속한 5초 구간별로 센다
        qty = to_num(prods.get(pid, {}).get('quantity'))
        wrong_all += judge_opportunity(xs, qty)
        for x in xs:
            planned = to_num((ctx.prep['req_data'].get(x['r'].req_id) or {}).get('quantity'))
            if planned is not None:
                qty_pairs.append((x, x['qty'], planned))
        known = any(not x['judge'].startswith(J_EXCL) for x in xs)
        five = []
        for name, rtype in (('전체 요청', None), (TYPE_PAY, TYPE_PAY), (TYPE_ACCEPT, TYPE_ACCEPT)):
            mine = [(x['rank_t'] - t0, x) for x in xs if rtype in (None, x['rtype'])]
            step, a, out = 5_000_000, min(0, min(e for e, _ in by_el) // 5_000_000 * 5_000_000), []
            while a < last:
                out.append((f'{a // 1_000_000}~{(a + step) // 1_000_000}초', [x for e, x in mine if a <= e < a + step]))
                a += step
            out.append(('전체', [x for _, x in mine]))
            five.append((name, [[label, len(ys), sum(1 for x in ys if x['seq'] > x['rank'])]
                                + [sum(1 for x in ys if x['judge'] == j) if known else None for j in (J_LOSS, J_GAIN)] for label, ys in out]))
        n_excl = sum(1 for x in xs if x['judge'].startswith(J_EXCL))

        def queue_ranks(x, point):
            """대기열의 스레드를 그 시점에 처리하던 요청의 접수 순서로 바꾼다. 스레드는 여러 요청을 차례로 처리하므로, 그 시점까지 락을 해제하지 않은 첫 요청을 찾는다."""
            at = x['r'].nano(FLOW_LOGS[point][1])
            out = []
            for th in queue_of(x, point):
                z = next((z for z in by_thread[th] if z['r'].nano('해제시대기열로그') > at), None)
                out.append(str(z['rank']) if z else '미확인')
            return ', '.join(out) or '-'

        detail = []
        for x in sorted(xs, key=lambda z: z['rank']):
            r = x['r']
            detail.append({'rank': x['rank'], 'seq': x['seq'], 'diff': x['seq'] - x['rank'], 'req_id': r.req_id, 'rtype': x['rtype'], 'unsure': x['unsure'],
                           'judge': x['judge'], 'qty': x['qty'], 'expect': None if x['expect'] is None else ('성립' if x['expect'] else '수량 부족'), 'result': r.sf('락해제상태로그', '거래결과'), 'reason': r.sf('락해제상태로그', '거절사유'),
                           'times': [r.t('요청시대기열로그'), r.t('락획득상태로그'), r.t('해제시대기열로그')],
                           'wait': (r.nano('락획득상태로그') - r.nano('요청시대기열로그')) / 1e6, 'hold': (r.nano('해제시대기열로그') - r.nano('락획득상태로그')) / 1e6,
                           'queues': [queue_ranks(x, point) for point in FLOW_LOGS]})
        # 거래 가능 수량이 0개가 된 순간: 수량을 모두 소진한 거래가 락을 해제하기 직전에 기다리던 요청 수
        sold_wait, sold = None, 0
        for x in xs:
            if x['result'] == '성립' and x['qty'] is not None and qty:
                sold += x['qty']
                if sold >= qty:
                    sold_wait = len(queue_of(x, '해제'))
                    break
        ctx.lock_flow.append({'no': prods.get(pid, {}).get('seq'), 'n_near': n_near, 'overtakers': [x['r'].req_id for x in overtakers], 'over_qty': [x['qty'] for x in overtakers], 'sold_wait': sold_wait,
                              'ask_gap': (asked[-1] - asked[0]) / 1e6, 'pid': pid, 'mode': mode, 'n_wait': n_wait, 'n_order': n_order, 'n_over': n_over, 'unmatched': unmatched,
                              'flow': rows, 'detail': detail, 'ten': ten, 'five': five, 'n_excl': n_excl, 'known': known})
    # 02 「정합성·데이터 검증」 표: 기회 판정의 계산 방법과 구매 수량
    n_calc = sum(1 for p in ctx.lock_flow for x in p['detail'] if x['expect'] is not None)
    for x in wrong_all:
        ctx.val.detail(LOCK_CHECK + '기회 판정 계산', '실제 획득 순서로 구매 수량을 빼며 계산한 결과가 서버 기록과 다름',
                       f"{'성립' if x['actual_calc'] else '수량 부족'}, 거래 가능 수량 {x['actual_calc_left']}", f"{x['result']}, 거래 가능 수량 {x['r'].sf('락해제상태로그', '거래가능수량')}",
                       '웹 애플리케이션 로그', '00, 10(기회 판정 제외)', '불일치', req_id=x['r'].req_id, product_id=x['r'].sf('락획득상태로그', '상품ID'))
    ctx.val.summary(LOCK_CHECK + '실제 획득 순서로 구매 수량을 빼며 계산한 결과가 서버의 거래 결과·거래 가능 수량과 같음', n_calc + len(wrong_all), n_calc, len(wrong_all),
                    0 if n_calc or wrong_all else 1)
    if qty_pairs:
        bad = [z for z in qty_pairs if z[1] != z[2]]
        for x, logged, planned in bad:
            ctx.val.detail('구매 수량', '서버 로그의 요청수량이 준비 자료와 다름', planned, logged, '웹 애플리케이션 로그, 준비 자료', '00, 10', '불일치',
                           req_id=x['r'].req_id, product_id=x['r'].sf('락획득상태로그', '상품ID'))
        ctx.val.summary('구매 수량: 서버 로그의 요청수량이 준비 자료의 quantity와 같음', len(qty_pairs), len(qty_pairs) - len(bad), len(bad))
    # 상품 번호 순서로 늘어놓는다. 준비 자료에 상품 번호가 없으면 상품 ID 순서로 1부터 매긴다
    if any(p['no'] is None for p in ctx.lock_flow):
        for n, p in enumerate(ctx.lock_flow, 1):
            p['no'] = n
    ctx.lock_flow.sort(key=lambda p: p['no'])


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
        val.detail('요청 식별: 식별 정보 불일치', r.id_mismatch, 'JTL과 서버 로그의 식별자 일치', r.id_mismatch, 'JTL, 웹 애플리케이션 로그', '03, 11, 12', '불일치',
                   req_id=r.req_id, product_id=r.product_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status=r.match)
    val.summary('요청 식별: 식별 정보(요청 유형, 상품·제안·주문·예약 ID) 일치', len(both), len(both) - len(mism), len(mism))
    # 로그 단계
    miss = [r for r in srv if r.missing]
    for r in miss:
        val.detail('로그 단계: 필수 단계 존재', '단계 로그 누락: ' + r.missing, ', '.join(REQUIRED_STEPS) + ', 커밋완료 또는 롤백완료', r.missing, '웹 애플리케이션 로그',
                   '03, 05, 07, 08, 11(해당 요청의 시간 미산출)', '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('로그 단계: 필수 단계 존재', len(srv), len(srv) - len(miss), len(miss))
    dups = [r for r in srv if r.step_dup]
    for r in dups:
        val.detail('로그 단계: 중복', '같은 단계의 로그가 여러 건(첫 기록만 사용)', '단계마다 1건', ', '.join(f'{k} {v + 1}건' for k, v in r.step_dup.items()),
                   '웹 애플리케이션 로그', '03, 08', '불일치', req_id=r.req_id, product_id=r.product_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    val.summary('로그 단계: 중복', len(srv), len(srv) - len(dups), len(dups))
    bad_order = no_nano = neg_dur = 0
    for r in srv:
        seq = [(s, r.nano(s)) for s in ('요청수신', '락요청상태로그', '락획득상태로그') if s in r.steps]
        seq += [(s, r.nano(s)) for s in ('커밋완료', '롤백완료') if s in r.steps]
        seq += [(s, r.nano(s)) for s in ('락해제상태로그', '요청응답') if s in r.steps]
        if any(n is None for _, n in seq):
            no_nano += 1
            val.detail('시각 및 시간: nanoTime 정수 정밀도', 'nanoTime을 정수로 읽을 수 없는 단계 로그', '정수 nanoTime', '빈값 또는 숫자 아님', '웹 애플리케이션 로그',
                       '03, 08, 11(해당 요청의 처리 시간 미산출)', '불일치', req_id=r.req_id, fname=r.s_file, loc=r.s_loc, status=r.match)
            continue
        if any(b[1] < a[1] for a, b in zip(seq, seq[1:])):
            bad_order += 1
            val.detail('로그 단계: 순서', 'nanoTime 순서가 단계 순서와 다름', '요청수신 ≤ 락요청상태로그 ≤ 락획득상태로그 ≤ 커밋완료·롤백완료 ≤ 락해제상태로그 ≤ 요청응답',
                       ' → '.join(s for s, _ in sorted(seq, key=lambda z: z[1])), '웹 애플리케이션 로그', '08, 11', '불일치', req_id=r.req_id, fname=r.s_file,
                       loc=r.s_loc, status=r.match)
        if any(d is not None and d < 0 for d in (r.d_pre, r.d_acq, r.d_hold, r.d_post, r.d_total)):
            neg_dur += 1
    val.summary('로그 단계: 순서', len(srv), len(srv) - bad_order - no_nano, bad_order, no_nano)
    unk_nano = (len(srv) - no_nano) if ctx.float_nano else 0
    val.summary('시각 및 시간: nanoTime 정수 정밀도', len(srv), len(srv) - no_nano - unk_nano, no_nano, unk_nano)
    if ctx.float_nano:
        val.detail('시각 및 시간: nanoTime 정수 정밀도', f'정리 Excel의 nanoTime {ctx.float_nano}건이 숫자 셀(실수)로 저장되어 정수 정밀도를 확인할 수 없음', '문자열 또는 정수',
                   '실수 셀', '웹 애플리케이션 로그', '08, 11(ms 미만 자리의 오차 가능)', '미확인')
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
                   us_to_dt(r.recv_us), '웹 애플리케이션 로그', '02, 05, 06, 08, 11(서버 구간별 집계에서 제외), 04·07 시계열에는 포함',
                   '불일치' if tl.offset_known else '미확인', req_id=r.req_id, fname=r.s_file, loc=r.s_loc, status=r.match)
    n_recv = sum(1 for r in srv if r.s_r is not None)
    if tl.offset_known:
        val.summary('시각 및 시간: 서버 요청 수신 시각이 「요청 발생 구간」 안에 있는지', n_recv, n_recv - len(out_s), len(out_s))
    else:
        val.summary('시각 및 시간: 서버 요청 수신 시각이 「요청 발생 구간」 안에 있는지', n_recv, n_recv - len(out_s), 0, len(out_s))
    val.summary('시각 및 시간: 시간대·시계 차이(부하 발생기와 서버)', 1, 1 if tl.offset_known else 0, 0, 0 if tl.offset_known else 1)
    if not tl.offset_known:
        val.detail('시각 및 시간: 시계 기준', '부하 발생기와 서버의 시계 오차를 입력하지 않아 서버 시각을 보정하지 않음', '--clock-offset-ms 입력', '미입력', '실행 인자',
                   '서버 측 측정 구간 배정과 경과 시간(02~11). 클라이언트와 서버의 절대 시각 차이로 네트워크 지연을 계산하지 않음', '미확인')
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
                   '정상 응답 ↔ 커밋완료, 비정상 응답 ↔ 롤백완료', f'응답 {r.s_result}, 커밋 {r.commit}, 롤백 {r.rollback}', '웹 애플리케이션 로그', '06, 12', '불일치',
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
                val.detail('거래 정합성: 준비 데이터 대응', '준비한 요청 데이터에 없는 요청 ID', '수락·결제 요청 데이터의 traceRequestId', r.req_id, 'JTL, 요청 데이터 CSV', '12',
                           '미확인', req_id=r.req_id, fname=r.jtl_file, loc=f'{r.jtl_line}행', status='준비 데이터 없음')
                continue
            diffs = [f'{k}(준비 {d.get(k)}, JTL {v})' for k, v in (('productId', r.j_product), ('offerId', r.j_offer), ('allocationNo', r.alloc_no))
                     if norm(d.get(k)) is not None and v is not None and norm(d.get(k)) != v]
            if d.get('_rtype') != r.rtype:
                diffs.append(f'요청 유형(준비 {d.get("_rtype")}, JTL {r.rtype})')
            if diffs:
                bad += 1
                val.detail('거래 정합성: 준비 데이터 대응', '준비한 요청 데이터와 식별자가 다름', '준비 데이터와 같은 값', '; '.join(diffs), 'JTL, 요청 데이터 CSV', '12', '불일치',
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
                               f'{lt[0]} / {lt[1]}', f'{r.d_acq:.3f} / {r.d_hold:.3f}', 'DB 로그 정리 Excel', '08, 11', '불일치', req_id=r.req_id, product_id=r.product_id)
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
                       '웹 애플리케이션 로그', '03~12', '불일치')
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
# Excel 파일 쓰기
# ----------------------------------------------------------------------------------------------------------------------
def product_rows(ctx):
    """00_상품별결과요약 시트의 상품별 값. 요청 결과는 서버 로그, 수량은 측정 종료 후 DB 조회 결과로 구한다."""
    by_pid = defaultdict(list)
    for r in ctx.reqs:
        if r.product_id:
            by_pid[r.product_id].append(r)
    qty = {k: defaultdict(int) for k in ('주문', '예약')}
    for name, d in qty.items():
        for x in (ctx.db_after or {}).get(name) or []:
            if name == '주문' or norm(x.get('STATUS')) == 'ACTIVE':
                d[norm(x.get('PRODUCT_ID'))] += to_num(x.get('QUANTITY')) or 0
    has_db = all((ctx.db_after or {}).get(name) is not None for name in qty)
    out = []
    for p in ctx.lock_flow:
        rs, init = by_pid.get(p['pid'], []), to_num(ctx.prep['products'].get(p['pid'], {}).get('quantity'))
        n_ok = sum(1 for r in rs if r.biz == B_OK)
        n_short = sum(1 for r in rs if r.biz == B_FAIL and r.sf('락해제상태로그', '거절사유') in SHORTAGE_CODES)
        order_q, rsv_q = (qty['주문'][p['pid']], qty['예약'][p['pid']]) if has_db else (None, None)
        total_q = order_q + rsv_q if has_db else None
        sent = [r.c_start_us for r in rs if r.has_jtl and r.c_start_us is not None]
        d = p['detail']
        loss, gain = ([x['req_id'] for x in d if x['judge'] == j] for j in (J_LOSS, J_GAIN))
        judged, qtys = any(x['expect'] is not None for x in d), [x['qty'] for x in d]
        part = lambda j: sum(x['qty'] for x in d if x['judge'] == j) if judged else None
        out.append({'no': p['no'], 'pid': p['pid'], 'n': len(rs), 'ok': n_ok, 'short': n_short, 'other': len(rs) - n_ok - n_short, 'init': init, 'order': order_q, 'rsv': rsv_q,
                    'total': total_q, 'check': None if total_q is None or init is None else ('초과' if total_q > init else '이하'),
                    'over': p['n_over'], 'passed': sum(1 for x in d if x['diff'] > 0), 'loss': loss, 'gain': gain, 'overtakers': p['overtakers'],
                    'release': p['n_wait'], 'near': p['n_near'], 'sold_wait': p['sold_wait'], 'timeout': sum(1 for r in rs if '응답 시간 초과' in r.err_c),
                    'hold': sum(x['hold'] for x in d) / len(d), 'wait': max(x['wait'] for x in d), 'send_gap': (max(sent) - min(sent)) / 1000 if sent else None, 'ask_gap': p['ask_gap'],
                    'ask_qty': None if None in qtys else sum(qtys), 'one_each': all(q == 1 for q in qtys), 'replay_ok': sum(1 for x in d if x['expect'] == '성립') if judged else None,
                    'loss_qty': part(J_LOSS), 'gain_qty': part(J_GAIN), 'over_qty': p['over_qty'],
                    'excl': p['n_excl'], 'unsure': sum(1 for x in d if x['unsure'])})
    return out


def write_summary_sheet(ctx, book, s, first_flow_row):
    """00_상품별결과요약 시트. 표 머리글 바로 위에 합계와 기대값을 두고 함께 고정한다. first_flow_row는 상품 번호 -> 09_락동작흐름 시트에서 그 상품의 첫 행 번호다."""
    b, ws, rows = book, s.ws, product_rows(ctx)
    wb = b.wb
    base = {'font_name': '맑은 고딕', 'font_size': 10}
    fmt = lambda **e: wb.add_format(dict(base, align='center', **e))
    hot, tot = {'bg_color': '#F8B88B'}, {'bg_color': '#FFF2CC', 'bold': True, 'top': 1, 'bottom': 1}
    f_c, f_ms, f_mid, f_link = fmt(num_format='0'), fmt(num_format='0.0'), fmt(), fmt(font_color='#0563C1', underline=1)
    f_hot, f_hot_t, f_tot, f_bad = fmt(num_format='0', bold=True, **hot), fmt(bold=True, **hot), fmt(num_format='0', **tot), fmt(num_format='0', bold=True, font_color='#C00000', bg_color='#FFF2CC', top=1, bottom=1)
    f_url = wb.add_format(dict(base, font_color='#0563C1', underline=1))
    # 열 이름, 값의 이름, 합계를 구하는지, 집계 방법
    head = [('상품 번호', 'no', None, '준비 계획이 상품을 등록한 순서. 측정에서도 이 순서로 요청을 전송한다.'),
            ('상품 ID', 'pid', None, 'DB의 상품 ID.'),
            ('락 동작', None, None, '09_락동작흐름 시트에서 그 상품의 첫 행으로 이동하는 링크.'),
            ('요청 수(건)', 'n', 1, 'JMeter가 전송한 가격 제안 수락 요청과 등록 가격 결제 요청.'),
            ('거래 성립(건)', 'ok', 1, '서버가 커밋한 요청. 모든 요청이 1개씩 거래할 때만 기대값을 적는다. 기대값은 상품마다 최초 수량과 요청 수 가운데 작은 값을 더한 값이다.'),
            ('접수 순서대로 처리했을 때의 성립(건)', 'replay_ok', 1, '최초 수량에서 시작해 접수 순서대로 구매 수량을 빼며 계산한 거래 성립 건수.'),
            ('수량 부족 거절(건)', 'short', 1, '거래 가능 수량보다 많이 요청해 거절된 요청. 거래 가능 수량이 0개인 상태의 거절도 포함한다.'),
            ('그 밖의 결과(건)', 'other', 1, '수량 부족 외의 사유로 거절되었거나 거래 결과를 확인하지 못한 요청.'),
            ('순서 역전(회)', 'over', 1, '나중에 도착한 요청이 기다리던 요청보다 먼저 락을 획득한 횟수.'),
            ('추월당한 요청(건)', 'passed', 1, '순서 역전 때문에 접수 순서보다 늦게 락을 획득한 요청.'),
            ('기회 상실(건)', 'loss', 1, '접수 순서대로 처리했다면 거래가 성립했을 요청이 수량 부족으로 거절된 건수. 접수 순서대로 처리해도 거절되는 요청은 포함하지 않는다.'),
            ('기회를 잃은 수량(개)', 'loss_qty', 1, '기회 상실로 판정한 요청의 구매 수량을 더한 값.'),
            ('기회를 잃은 요청', 'loss_ids', None, '기회 상실로 판정한 요청의 식별자.'),
            ('먼저 락을 획득한 요청', 'over_ids', None, '순서 역전을 일으킨 요청의 식별자.'),
            ('먼저 락을 획득한 요청의 구매 수량(개)', 'over_qty_text', None, '왼쪽 열의 요청마다 구매 수량을 같은 순서로 적은 값.'),
            ('기회 획득(건)', 'gain', 1, '접수 순서대로 처리했다면 거절됐을 요청의 거래가 성립한 건수. 구매 수량이 다르면 기회 상실 건수와 다를 수 있다.'),
            ('기회를 얻은 수량(개)', 'gain_qty', 1, '기회 획득으로 판정한 요청의 구매 수량을 더한 값.'),
            ('요청 수량 합계(개)', 'ask_qty', 1, '그 상품에 전송된 모든 요청의 구매 수량을 더한 값.'),
            ('최초 수량(개)', 'init', 1, '상품을 등록할 때의 수량.'),
            ('주문 수량(개)', 'order', 1, '측정 종료 후 DB의 주문 수량.'),
            ('예약 수량(개)', 'rsv', 1, '측정 종료 후 DB의 예약 가운데 예약 중(ACTIVE)인 예약의 수량.'),
            ('주문과 예약의 합(개)', 'total', 1, '주문 수량과 예약 수량의 합. 최초 수량을 넘지 않아야 한다.'),
            ('최초 수량과 비교', 'check', None, '주문과 예약의 합이 최초 수량보다 크면 초과, 아니면 이하.'),
            ('대기 요청이 있는 상태의 락 해제(회)', 'release', 1, '락을 해제할 때 대기열에 요청이 1건 이상 있었던 횟수.'),
            ('그중 새 요청이 락을 요청한 횟수(회)', 'near', 1, '락을 해제하기 직전부터 다음 요청이 락을 획득할 때까지 새 요청이 락을 요청한 횟수. 순서 역전은 이때 일어날 수 있다.'),
            ('수량이 소진될 때 대기 요청 수(건)', 'sold_wait', None, '마지막 수량을 거래한 요청이 락을 해제하기 직전에 대기열에 있던 요청 수.'),
            ('응답 제한 시간 초과(건)', 'timeout', 1, 'JMeter가 응답 제한 시간 안에 응답받지 못한 요청.'),
            ('평균 락 보유 시간(ms)', 'hold', None, '그 상품의 요청 전체의 평균.'),
            ('최대 락 대기 시간(ms)', 'wait', None, '그 상품의 요청 가운데 최댓값.'),
            ('전송 시각 차이(ms)', 'send_gap', None, '그 상품의 요청 가운데 JMeter가 가장 먼저 전송한 시각과 가장 나중에 전송한 시각의 차이.'),
            ('락 요청 시각 차이(ms)', 'ask_gap', None, '그 상품의 요청 가운데 서버에서 가장 먼저 락을 요청한 시각과 가장 나중에 요청한 시각의 차이.'),
            ('기회 판정 제외(건)', 'excl', 1, '거래 결과나 거래 가능 수량을 확인하지 못했거나 수량 부족 외의 사유로 거절되어 기회 상실을 판정하지 못한 요청.'),
            ('접수 순서 확정 불가(건)', 'unsure', 1, '순서 역전과 새 요청의 대기열 진입이 거의 동시에 일어나 접수 순서를 구분할 수 없는 요청.')]

    def value(r, key):
        if key == 'loss_ids':
            return ', '.join(r['loss'])
        if key == 'over_ids':
            return ', '.join(r['overtakers'])
        if key == 'over_qty_text':
            return ', '.join('미확인' if q is None else str(q) for q in r['over_qty'])
        return len(r[key]) if isinstance(r[key], list) else r[key]
    sums = {key: (None if any(value(r, key) is None for r in rows) else sum(value(r, key) for r in rows)) for _, key, add, _ in head if add}
    # 구매 수량이 다르면 거래 성립 건수가 처리 순서에 따라 달라지므로, 모든 요청이 1개씩 거래할 때만 기대값을 정한다
    exp_ok = sum(min(r['n'], r['init']) for r in rows) if all(r['init'] is not None and r['one_each'] for r in rows) else None
    expect = {'other': 0, 'excl': 0}
    if exp_ok is not None:
        expect.update(ok=exp_ok, short=sums['n'] - exp_ok, total=exp_ok)
    mode = ', '.join(sorted({p['mode'] for p in ctx.lock_flow})) or '기록 없음'
    ws.write_string(s.r, 0, f'측정 전체와 상품별 결과: {ctx.run_id}, {mode} 모드', b.f_title)
    s.r += 1
    over_n = None if any(r['check'] is None for r in rows) else sum(1 for r in rows if r['check'] == '초과')
    ws.write_string(s.r, 0, f"상품 {len(rows)}개 가운데 순서 역전이 일어난 상품 {sum(1 for r in rows if r['over'])}개, 기회 상실이 생긴 상품 {sum(1 for r in rows if r['loss'])}개, "
                            f"판매 수량을 초과한 상품 {'미산출' if over_n is None else f'{over_n}개'}. 순서 역전이나 기회 상실이 있는 상품은 색으로 표시한다.", b.f_note)
    s.r += 1
    link_row = s.r
    s.r += 1
    for label, vals in (('합계', sums), ('기대값', expect)):
        ws.write_string(s.r, 0, label, f_tot)
        for c, (_, key, _, _) in enumerate(head[1:], 1):
            v = vals.get(key)
            if v is None:
                ws.write_blank(s.r, c, None, f_tot)
            else:
                ws.write_number(s.r, c, v, f_bad if label == '합계' and key in expect and v != expect[key] else f_tot)
        s.r += 1
    first = s.r
    ws.set_row(first, 58)
    for c, (h, _, _, note) in enumerate(head):
        ws.write_string(first, c, h, b.f_head)
        ws.write_comment(first, c, note, {'x_scale': 2, 'font_size': 9})
    ws.freeze_panes(first + 1, 2)
    for r in rows:
        s.r += 1
        mark = bool(r['over'] or r['loss'] or r['check'] == '초과' or r['other'])
        for c, (_, key, _, _) in enumerate(head):
            if key is None:
                if r['no'] in first_flow_row:
                    ws.write_url(s.r, c, f"internal:'{SHEETS['09']}'!A{first_flow_row[r['no']] + 1}", f_link, '보기')
                continue
            v = value(r, key)
            if v is None or v == '':
                if mark:
                    ws.write_blank(s.r, c, None, f_hot_t)
            elif isinstance(v, str):
                ws.write_string(s.r, c, v, f_hot_t if mark else f_mid)
            elif key in ('hold', 'wait', 'send_gap', 'ask_gap'):
                ws.write_number(s.r, c, v, f_ms)
            else:
                ws.write_number(s.r, c, v, f_hot if mark else f_c)
    ws.autofilter(first, 0, s.r, len(head) - 1)
    s.r += 3
    ws.write_url(link_row, 0, f"internal:'{s.name}'!A{s.r + 1}", f_url, '열 설명으로 이동(열 이름에 마우스를 올려도 같은 설명이 표시된다)')
    ws.write_string(s.r, 0, '열 설명', b.f_title)
    s.r += 1
    ws.write_string(s.r, 0, '건수는 서버 로그, 수량은 측정 종료 후 DB 조회 결과로 구한다. 09_락동작흐름과 10_락획득결과 시트는 상품 번호 열의 필터로 상품을 고를 수 있다.', b.f_note)
    s.r += 1
    for h, _, _, note in head:
        ws.write_string(s.r, 0, h, b.f_text)
        ws.write_string(s.r, 4, note, b.f_note)
        s.r += 1
    for c, w in enumerate((11, 11, 9, 9, 9, 14, 11, 10, 9, 10, 9, 10, 26, 26, 15, 9, 10, 10, 9, 9, 9, 11, 11, 14, 14, 13, 11, 11, 11, 11, 11, 11, 11)):
        ws.set_column(c, c, w)
    s.fixed_width = True
    return rows


def write_multi_product_sheets(ctx, book, S):
    """상품이 2개 이상일 때 09_락동작흐름과 10_락획득결과 시트를 쓴다. 모든 상품을 표 하나로 싣고 상품 번호로 거르게 한다."""
    b, first_flow_row = book, {}
    mode = ', '.join(sorted({p['mode'] for p in ctx.lock_flow}))
    # 09_락동작흐름
    s = S['09']
    ws = s.ws
    ws.write_string(s.r, 0, f'상품 {len(ctx.lock_flow)}개, {mode} 모드', b.f_title)
    s.r += 1
    for line in ('상품 번호 순서로 싣고, 같은 상품 안에서는 서버 로그에 출력된 순서대로 싣는다. 상품 번호 열의 필터로 상품을 고른다.',
                 '요청마다 요청접수, 획득, 해제 세 행이 있다. 요청접수는 lock() 직전, 획득은 lock() 직후, 해제는 unlock() 직전에 기록한 값이다.',
                 REQ_ID_NOTE,
                 '요청 처리 스레드, 락 점유 스레드, 대기열의 숫자는 HTTP 요청을 처리하는 Tomcat 스레드의 번호다. 대기열은 그 상품의 락을 기다리는 스레드이고 왼쪽이 맨 앞이다.',
                 '요청접수 행의 값은 락을 점유하지 않은 상태에서 조회했으므로, 조회한 뒤 lock()을 실행하기 전에 바뀔 수 있다.'):
        ws.write_string(s.r, 0, line, b.f_note)
        s.r += 1
    ws.write_string(s.r, 0, '행의 색:', b.f_note)
    for c, k in enumerate(('요청접수', '획득', '해제', '추월'), 1):
        ws.write_string(s.r, c, k, b.f_flow[k]['mid'])
    s.r += 2
    head = ['상품 번호', '상품 ID', '시각', '시점', '추월 여부', '요청', '요청 처리 스레드', '락 점유 스레드', '대기 수', '대기열', '설명']
    for c, h in enumerate(head):
        ws.write_string(s.r, c, h, b.f_head)
    first = s.r
    ws.freeze_panes(first + 1, 6)
    for p in ctx.lock_flow:
        first_flow_row[p['no']] = s.r + 1
        for row in p['flow']:
            s.r += 1
            f = b.f_flow[row[0]]
            ws.write_number(s.r, 0, p['no'], f['num'])
            ws.write_string(s.r, 1, p['pid'], f['mid'])
            ws.write_datetime(s.r, 2, row[1], f['time'])
            ws.write_string(s.r, 3, row[2], f['mid'])
            # 추월 여부: 먼저 기다리던 요청보다 앞서 락을 획득한 행에만 「추월」을 표시하고, 나머지 행은 빈칸으로 둔다
            if row[0] == '추월':
                ws.write_string(s.r, 4, '추월', f['mid'])
            else:
                ws.write_blank(s.r, 4, None, f['mid'])
            for c, v in enumerate(row[3:], 5):
                if isinstance(v, int):
                    ws.write_number(s.r, c, v, f['num'])
                else:
                    ws.write_string(s.r, c, v, f['mid'] if c == 7 else f['text'])
    ws.autofilter(first, 0, s.r, len(head) - 1)
    for c, w in enumerate((11, 11, 15, 11, 11, 15, 18, 16, 10, 62, 40)):
        ws.set_column(c, c, w)
    s.fixed_width = True
    # 10_락획득결과
    s = S['10']
    ws = s.ws
    base = {'font_name': '맑은 고딕', 'font_size': 10}
    f_id, f_ms = b.wb.add_format(dict(base, num_format='0', align='center')), b.wb.add_format(dict(base, num_format='0.0'))
    f_time, f_mid = b.wb.add_format(dict(base, num_format='hh:mm:ss.000', align='left')), b.wb.add_format(dict(base, align='center'))
    f_diff = {k: b.wb.add_format(dict(base, num_format='+0;-0;0', align='center', **e)) for k, e in ((1, {'bg_color': '#F8B88B'}), (-1, {'bg_color': '#BDD7EE'}), (0, {}))}
    f_judge = {J_LOSS: b.wb.add_format(dict(base, align='center', bold=True, bg_color='#F8B88B')), J_GAIN: b.wb.add_format(dict(base, align='center', bold=True, bg_color='#BDD7EE'))}
    ws.write_string(s.r, 0, f'상품 {len(ctx.lock_flow)}개, {mode} 모드: 요청마다 1행, 상품 번호와 접수 순서로 정렬', b.f_title)
    s.r += 1
    for line in ('접수 순서와 획득 순서는 상품마다 1부터 매긴다. 접수 순서는 lock()을 호출해 대기열에 들어간 순서이고, 대기열을 거치지 않고 락을 획득한 요청은 획득한 순간을 접수로 본다.',
                 '순서 차이는 획득 순서에서 접수 순서를 뺀 값이다. 양수는 나중에 접수된 요청에 밀린 횟수, 음수는 먼저 접수된 요청을 추월한 횟수다.',
                 '기회 상실은 접수 순서대로 처리했다면 거래가 성립했을 요청이 수량 부족으로 거절된 경우, 기회 획득은 접수 순서대로 처리했다면 거절됐을 요청의 거래가 성립한 경우다.',
                 '접수 순서대로 처리했을 때의 결과: 최초 수량에서 시작해 접수 순서대로 구매 수량을 빼며 계산한다. 구매 수량이 그때의 거래 가능 수량 이하이면 성립, 많으면 수량 부족이다.',
                 '락 대기 시간은 락 요청 직전 시각부터 락 점유 시각까지, 락 보유 시간은 락 점유 시각부터 락 해제 직전 시각까지다. 대기열의 숫자는 기다리던 요청의 접수 순서이고 왼쪽이 맨 앞이다.',
                 REQ_ID_NOTE):
        ws.write_string(s.r, 0, line, b.f_note)
        s.r += 1
    s.r += 1
    head = ['상품 번호', '상품 ID', '요청', '요청 유형', '구매 수량(개)', '접수 순서', '획득 순서', '순서 차이', '거래 결과', '거절 사유', '접수 순서대로 처리했을 때', '기회 판정', '락 요청 직전 시각', '락 점유 시각', '락 해제 직전 시각',
            '락 대기 시간(ms)', '락 보유 시간(ms)', '요청 직전 대기열', '점유 직후 대기열', '해제 직전 대기열', '비고']
    for c, h in enumerate(head):
        ws.write_string(s.r, c, h, b.f_head)
    first = s.r
    ws.freeze_panes(first + 1, 3)
    for p in ctx.lock_flow:
        for x in p['detail']:
            s.r += 1
            ws.write_number(s.r, 0, p['no'], f_id)
            ws.write_string(s.r, 1, p['pid'], f_mid)
            ws.write_string(s.r, 2, x['req_id'], b.f_text)
            ws.write_string(s.r, 3, x['rtype'], b.f_text)
            if x['qty'] is not None:
                ws.write_number(s.r, 4, x['qty'], f_id)
            ws.write_number(s.r, 5, x['rank'], f_id)
            ws.write_number(s.r, 6, x['seq'], f_id)
            ws.write_number(s.r, 7, x['diff'], f_diff[(x['diff'] > 0) - (x['diff'] < 0)])
            for c, v in ((8, x['result']), (9, None if x['reason'] in (None, '-') else x['reason']), (10, x['expect'])):
                if v is not None:
                    ws.write_string(s.r, c, v, f_mid)
            ws.write_string(s.r, 11, x['judge'], f_judge.get(x['judge'], f_mid))
            for c, t in enumerate(x['times'], 12):
                ws.write_datetime(s.r, c, us_to_dt(t), f_time)
            ws.write_number(s.r, 15, x['wait'], f_ms)
            ws.write_number(s.r, 16, x['hold'], f_ms)
            for c, v in enumerate(x['queues'], 17):
                ws.write_string(s.r, c, v, b.f_text)
            if x['unsure']:
                ws.write_string(s.r, 20, '접수 순서를 확정할 수 없음', b.f_text)
    ws.autofilter(first, 0, s.r, len(head) - 1)
    for c, w in enumerate((11, 11, 15, 16, 14, 11, 11, 11, 11, 32, 24, 18, 18, 15, 18, 17, 17, 34, 34, 34, 28)):
        ws.set_column(c, c, w)
    ws.ignore_errors({'number_stored_as_text': f'R{first + 2}:T{s.r + 1}'})
    s.fixed_width = True
    return first_flow_row


def write_workbook(ctx, T, out_path):
    book = Book(out_path)
    tl, run_id, val = ctx.tl, ctx.run_id, ctx.val
    names = list(SHEETS.values())
    purposes = ['상품별 거래 성립, 수량 부족 거절, 순서 역전, 기회 상실의 건수와 측정 전체의 합계 확인', '해당 실행의 집계 기준 및 입력 자료 식별', '주요 성능 결과를 전체·요청 유형별·측정 구간별로 조회', '모든 요청 단위 집계의 원본 데이터 제공',
                '시간 구간별 요청 유입 규모와 실제 완료·성공 처리량 확인', '응답 시간 분포 및 시간별 변화 확인', '정상·실패 비율, 오류 유형 및 해당 요청 식별',
                '처리가 지연되었거나 끝까지 완료되지 않은 요청의 집계와 식별', '서버 처리 시간 중 각 내부 처리 구간의 비중 및 지연 분포 확인',
                '요청접수, 락 획득, 락 해제 시점의 락 상태와 대기열을 시간순으로 확인',
                '요청이 접수된 순서와 락을 획득한 순서를 비교하고, 요청별 락 대기 시간, 락 보유 시간, 대기열을 확인',
                '상품별 거래 요청 분포 및 잠금 관련 시간 비교', '측정 종료 후 DB 상태가 서버 로그에 기록된 업무 결과와 일치하는지 검증']
    assert len(names) == len(purposes)
    S = {n[:2]: book.sheet(n, p) for n, p in zip(names, purposes)}
    refs = {}
    BLANK = '숫자 열의 빈칸은 미산출(표본 수 또는 분모가 0이거나 해당 기록·입력 자료 없음)이고 0과 다르다.'

    def put(sheet_no, name, unit, basis=None, groups=None, key=None, split=True, by_point=None, types=None, legend=None):
        """표를 시트에 쓴다. 제목은 「표 이름 — 행 기준」이다.
        「요청 유형」 열이 있는 집계 표는 요청 유형(수락+결제 합계, 가격 제안 수락, 등록 가격 결제)마다 표 하나씩으로 나눠 쓴다.
        types = [요청 유형, ...]을 주면 그 요청 유형의 표만 쓴다(측정 지점별로 나누지 않는 표에만 적용).
        by_point = {측정 지점: [남길 열 묶음 이름]}을 주면 측정 지점별로도 나누고, 그 측정 지점의 열 묶음만 둔다.
        by_point = [측정 지점, ...]처럼 목록만 주면 열은 그대로 두고 측정 지점별로만 나눈다.
        요청 1건당 1행인 표는 split=False로 나누지 않는다.
        legend = [(열 이름, 설명), ...]을 주면 요청 유형별 표 묶음의 기준 줄 아래, 첫 표 앞에 열 이름 설명 표를 둔다."""
        sh = S[sheet_no]
        title = f'{tname(name)} — {unit}' if unit else tname(name)
        lines = [basis] if isinstance(basis, str) else list(basis or [])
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
           '「내부 처리 시간: 네 처리 구간 합계와 서버 처리 시간 대조」, 「SQL 및 DB: 기존 요청별 시간 집계값 대조」는 서버 로그의 락요청상태로그·락획득상태로그·락해제상태로그로 산출한다. 동시성 제어 방식을 바꾸면 이 항목은 수정 대상이다.')
    # 03_요청별측정결과
    s = S['03']
    s.text(BLANK)
    s.r += 1
    put('03', '요청별 측정결과', '거래 요청 1건당 1행',
        '경과 시간은 각 측정 지점의 부하 발생 시작 시각 기준이다. 클라이언트 시각은 부하 발생기 시계, 서버 시각은 서버 시계다. 행은 요청 유형, 요청 시작 시각 순서다.',
        [('식별 정보', 9), ('요청 정보', 3), ('클라이언트 시각', 4), ('서버 시각', 8), ('측정 구간', 4), ('클라이언트 응답', 5), ('서버 응답', 2), ('응답 결과 분류', 3),
         ('응답 시간', 5), ('내부 처리 시간', 4), ('SQL 실행', 7), ('거래 결과', 5), ('검증 정보', 6)], key=lambda r: r[2], split=False)
    # 별첨: 03에서 서버 로그의 잠금 단계에 의존하는 열을 시트의 맨 아래에 적는다. 표와 값에는 영향이 없다.
    s.text('별첨: 잠금요구 시각, 잠금획득 시각, 잠금해제 시각 열과 잠금 획득 시도 전 처리 시간, 잠금 대기 시간, 잠금 보유 시간, 잠금 해제 후 처리 시간 열, 단계 누락 열은 '
           '서버 로그의 락요청상태로그·락획득상태로그·락해제상태로그로 산출한다. 동시성 제어 방식을 바꾸면 이 항목은 수정 대상이다.')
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
    put('04', '요청 및 처리량 시계열(1초 집계)', '구간 시작 시각별 1행', b04, g04, k04, by_point=p04)
    put('04', '서버 수신 확인', '측정 구간별 1행', '해당 구간에 시작한 JTL 요청 가운데 서버 요청수신 로그가 확인된 요청의 수와 비율이다.')
    # 05_응답시간
    s = S['05']
    s.text(BLANK)
    s.r += 1
    put('05', '응답 시간 통계', '측정 구간·측정 지점·요청 결과별 1행, 단위 ms',
        '클라이언트는 요청 시작 시각, 서버는 요청 수신 시각이 속한 측정 구간에 넣었다(이후 완료된 결과 포함). 결과 확인 불가 수는 그 구간 요청 가운데 정상·실패로 판정하지 못한 요청 수다.')
    lines05 = ['요청 발생 구간에 시작한 요청을 JMeter가 측정한 응답 시간으로 나누었다. 1초 이하는 목표 응답 시간 안에 응답받은 요청이고, 비율은 요청 유형별 요청 수로 나눈 값이다.',
               '10초 이상에는 응답 제한 시간 10초를 초과해 JMeter가 응답을 받지 못한 요청이 포함된다. 이 요청의 응답 시간은 약 10초로 기록되므로 실제 서버 처리 시간은 더 길 수 있다.']
    if getattr(ctx, 'no_resp_before_long', 0):
        lines05.append(f'HTTP 응답을 받지 못하고 10초 전에 끝난 요청(연결 실패 등) {ctx.no_resp_before_long}건은 실패할 때까지 걸린 시간에 따라 1초 이하 또는 1초 초과 10초 미만에 포함되어 있다.')
    put('05', '응답 시간 구간별 요청 수', '요청 유형별 1행', lines05, split=False)
    put('05', '응답 시간 시계열', '1초 구간별 1행',
        ['클라이언트 표는 요청 시작 시각, 서버 표는 요청 수신 시각이 속한 시간 구간에 넣었다. 시작 후 경과 시간(초)은 구간 시작 시각 기준이다.',
         '열은 요청 결과마다 표본 수, Mean, P95, Max다. 요청 결과는 열 이름 행 위의 상위 열 이름 행에 있다.'],
        groups=[('', 3 + len(INFO_H) + 1)] + [(res, len(RT_SERIES_STATS)) for res in RT_SERIES_RES],
        key=lambda r: (r[H('응답 시간 시계열', '측정 지점')], r[2]), by_point=[PT_C, PT_S])
    # 06_응답결과및오류
    s = S['06']
    s.text(BLANK)
    s.r += 1
    put('06', '응답 결과 요약', '측정 구간·측정 지점별 1행', '구간 안에 시작(클라이언트)하거나 수신(서버)한 요청 가운데 종료·응답 기록이 있는 요청의 최종 결과다. 오류율의 실패 요청은 오류 유형이 여러 개여도 1건으로 측정한다.')
    # 오류 유형·코드별 집계: 요청 유형마다 표 하나, 오류 유형마다 한 행, 측정 구간·측정 지점은 열
    s.heading(f'오류 유형·코드별 집계 — 오류 유형별 1행 · 요청 유형별 표 {len(TYPES)}개',
              ['수량 부족 거절은 거래 가능 수량이 없어 거절된 요청이며, 이 테스트에서 의도한 정상 결과다. 오류 유형 표에서 제외하고, 요청 유형마다 그 아래의 「수량 부족 거절 집계」 표에 따로 집계한다.',
               '「응답 결과 요약」 표의 실패 수 = 오류 유형 표의 오류 요청 + 수량 부족 거절. 열은 측정 구간·측정 지점마다 발생 건수와 비율이고, 비율 = 발생 건수 ÷ 전체 종료·응답 수(표의 마지막 행).',
               '한 요청이 여러 오류 유형에 해당하면 유형마다 1건씩 측정한다. 「응답 결과와 서버 내부 처리 결과 불일치」는 응답 결과(정상·실패)와 서버 내부 처리 결과(커밋·저장 또는 롤백)가 반대인 요청이다(예: 응답 시간 초과로 실패했지만 서버는 커밋한 요청).',
               '오류가 있으면 그 요청 유형의 표 아래에 HTTP 상태 코드·업무 오류 코드별 건수 표가 붙는다.',
               '수량 부족 거절의 업무 오류 코드: PRODUCT_NOT_ON_SALE은 수량이 모두 결제로 판매되어 판매 종료된 상품의 요청, INSUFFICIENT_STOCK은 구매 수량이 남은 수량보다 많은 결제 요청, PRODUCT_RESERVED는 구매 수량이 남은 수량 이하이지만 예약을 뺀 구매 가능 수량보다 많은 결제 요청, RESERVATION_QUANTITY_EXCEEDED는 제안 수량이 예약할 수 있는 수량보다 많은 가격 제안 수락 요청이다.'])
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
        s.table(f'수량 부족 거절 집계 · 요청 유형: {t}', None, ['업무 오류 코드'] + err_headers[1:], ctx.short_tables[t], err_groups)
    refs['오류 유형·코드별 집계'] = err_refs
    put('06', '응답률·오류율 시계열', '1초 구간별 1행', '클라이언트 표는 요청 종료 시각, 서버 표는 요청응답 시각이 속한 시간 구간에 넣었다. 시작 후 경과 시간(초)은 구간 시작 시각 기준이다.',
        key=lambda r: (r[2], r[H('응답률·오류율 시계열', '측정 지점')]), by_point=[PT_C, PT_S])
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
        key=lambda r: r[2], legend=[(f'{n}(건)', d) for n, d in delay_def])
    put('07', '지연·미완료 요청 상세', '분류에 하나 이상 해당하는 요청 1건당 1행',
        [f'기준 시간 초과분(ms) = 클라이언트 응답 시간 − 기준 시간 {DELAY_LIMIT_MS:,}ms. 클라이언트 응답 시간이 기준 시간을 넘지 않으면 빈칸이다.',
         '마지막으로 기록된 처리 단계는 요청수신, 락요청상태로그, 락획득상태로그, 락해제상태로그, 요청응답 가운데 서버 로그에 기록이 있는 마지막 단계다.'], split=False)
    # 08_애플리케이션처리시간
    s = S['08']
    s.text(BLANK)
    s.r += 1
    put('08', '평균 처리 시간 구성', '측정 구간별 1행', '네 처리 구간의 시간이 모두 산출된 요청만으로 각 구간의 평균을 구했다. 서버 요청 수신 시각이 속한 측정 구간에 넣었다.')
    put('08', '처리 구간별 시간 통계', '측정 구간·처리 구간별 1행, 단위 ms',
        '처리 시간 = (종료 로그 nanoTime − 시작 로그 nanoTime) ÷ 1,000,000. 잠금 획득 시도 전 처리: 요청수신→락요청상태로그, 잠금 대기: 락요청상태로그→락획득상태로그, 잠금 보유: 락획득상태로그→락해제상태로그, 잠금 해제 후 처리: 락해제상태로그→요청응답, 서버 처리: 요청수신→요청응답.')
    # 09_락동작흐름
    s = S['09']
    b = book
    if not ctx.lock_flow:
        for no, name in (('09', '락 동작 흐름'), ('10', '락 획득 결과')):
            S[no].table(tname(name), '미산출: 락 상태와 대기열 로그 없음', ['상태'], [])
    multi = len(ctx.lock_flow) > 1
    single_flow = [] if multi else ctx.lock_flow
    first_flow_row = write_multi_product_sheets(ctx, book, S) if multi else {}
    for i, p in enumerate(single_flow):
        s.ws.write_string(s.r, 0, f"상품 {p['pid']}, {p['mode']} 모드", b.f_title)
        s.r += 1
        for line in ('요청마다 요청접수, 획득, 해제 세 행이 있고, 서버 로그에 출력된 순서대로 싣는다. 요청접수는 lock() 직전, 획득은 lock() 직후, 해제는 unlock() 직전에 기록한 값이다.',
                     REQ_ID_NOTE,
                     '요청 처리 스레드, 락 점유 스레드, 대기열의 숫자는 HTTP 요청을 처리하는 Tomcat 스레드의 번호다. 예를 들어 로그의 http-nio-8186-exec-7은 7로 적는다.',
                     '요청 처리 스레드는 그 행의 요청을 처리하는 Tomcat 스레드, 락 점유 스레드는 그 시점에 락을 점유한 Tomcat 스레드다. 대기열은 왼쪽이 맨 앞이다.',
                     '요청접수 행의 값은 락을 점유하지 않은 상태에서 조회했으므로, 조회한 뒤 lock()을 실행하기 전에 바뀔 수 있다.'):
            s.ws.write_string(s.r, 0, line, b.f_note)
            s.r += 1
        s.ws.write_string(s.r, 0, '행의 색:', b.f_note)
        for c, k in enumerate(('요청접수', '획득', '해제', '추월'), 1):
            s.ws.write_string(s.r, c, k, b.f_flow[k]['mid'])
        s.r += 2
        head = ['시각', '시점', '요청', '요청 처리 스레드', '락 점유 스레드', '대기 수', '대기열', '설명']
        for c, h in enumerate(head):
            s.ws.write_string(s.r, c, h, b.f_head)
        first = s.r
        if i == 0:
            s.ws.freeze_panes(first + 1, 4)
        for row in p['flow']:
            s.r += 1
            f = b.f_flow[row[0]]
            s.ws.write_datetime(s.r, 0, row[1], f['time'])
            for c, v in enumerate(row[2:], 1):
                if isinstance(v, int):
                    s.ws.write_number(s.r, c, v, f['num'])
                else:
                    s.ws.write_string(s.r, c, v, f['mid'] if c in (1, 4) else f['text'])
        first_flow_row[p['no']] = first + 1
        if len(ctx.lock_flow) == 1:
            s.ws.autofilter(first, 0, s.r, len(head) - 1)
        s.r += 3
    if single_flow:
        for c, w in enumerate((15, 11, 15, 18, 16, 10, 62, 40)):
            s.ws.set_column(c, c, w)
        s.fixed_width = True
    # 10_락획득결과
    s = S['10']
    ws = s.ws
    n_col = 12
    f_id, f_txt, f_ms = b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'num_format': '0', 'align': 'center'}), b.f_text, b.wb.add_format(
        {'font_name': '맑은 고딕', 'font_size': 10, 'num_format': '0.0'})
    f_time = b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'num_format': 'hh:mm:ss.000', 'align': 'left'})
    f_diff = {sign: b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'num_format': '+0;-0;0', 'align': 'center', 'bg_color': color})
              for sign, color in ((1, '#F8B88B'), (-1, '#BDD7EE'))}
    f_zero = b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'num_format': '+0;-0;0', 'align': 'center'})
    f_how = b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'text_wrap': True, 'valign': 'vcenter', 'border': 1, 'border_color': '#BFBFBF'})
    f_link = b.wb.add_format({'font_name': '맑은 고딕', 'font_size': 10, 'font_color': '#0563C1', 'underline': 1})
    for p in single_flow:
        ws.write_string(s.r, 0, f"상품 {p['pid']}, {p['mode']} 모드", b.f_title)
        s.r += 1
        for line in ('접수 순서: lock()을 호출해 대기열에 들어간 순서다. 대기열을 거치지 않고 락을 획득한 요청은 획득한 순간을 접수로 본다. 대기열 로그에 스레드가 처음 나타난 순서로 구한다.',
                     '획득 순서: 락을 획득한 순서다. 순서 차이는 획득 순서에서 접수 순서를 뺀 값이다. 양수는 나중에 접수된 요청에 밀린 횟수, 음수는 먼저 접수된 요청을 추월한 횟수다.',
                     REQ_ID_NOTE,
                     '결제와 수락은 같은 락을 사용하므로, 순서 번호는 세 표 모두 전체 요청을 기준으로 매긴다.',
                     '락 대기 시간은 락 요청 직전 시각부터 락 점유 시각까지, 락 보유 시간은 락 점유 시각부터 락 해제 직전 시각까지다. 대기열의 숫자는 기다리던 요청의 접수 순서이고, 왼쪽이 맨 앞이다.'):
            ws.write_string(s.r, 0, line, b.f_note)
            s.r += 1
        s.r += 1
        groups = [(name, [x for x in p['detail'] if rtype in (None, x['rtype'])]) for name, rtype in (('전체 요청', None), (TYPE_PAY, TYPE_PAY), (TYPE_ACCEPT, TYPE_ACCEPT))]
        # 요약: 항목 이름은 A~C열을 합쳐 쓰고, D열부터 유형별 값을 쓴다
        ws.merge_range(s.r, 0, s.r, 2, f"요약: {run_id.split('-')[0]}({p['mode']})", b.f_head)
        for c, (name, _) in enumerate(groups, 3):
            ws.write_string(s.r, c, name, b.f_head)
        s.r += 1
        waits, holds = [sorted(x['wait'] for x in xs) for _, xs in groups], [sorted(x['hold'] for x in xs) for _, xs in groups]
        summary = [('요청 수(건)', [len(xs) for _, xs in groups]), ('순서가 바뀐 요청 수(건)', [sum(1 for x in xs if x['diff']) for _, xs in groups]),
                   ('가장 많이 밀린 횟수(회)', [max([x['diff'] for x in xs if x['diff'] > 0], default=0) for _, xs in groups])]
        for label, sets in (('락 대기 시간', waits), ('락 보유 시간', holds)):
            for stat, fn in (('P50', lambda v: pctl(v, 0.5)), ('P95', lambda v: pctl(v, 0.95)), ('최대', lambda v: v[-1])):
                summary.append((f'{label} {stat}(ms)', [fn(v) if v else None for v in sets]))
        for name, values in summary:
            ws.write_string(s.r, 0, name, f_txt)
            for c, v in enumerate(values, 3):
                if v is not None:
                    ws.write_number(s.r, c, v, f_ms if isinstance(v, float) else b.f_int)
            s.r += 1
        s.r += 1
        unsure = any(x['unsure'] for x in p['detail'])
        head = ['요청', '접수 순서', '획득 순서', '순서 차이', '락 요청 직전 시각', '락 점유 시각', '락 해제 직전 시각', '락 대기 시간(ms)', '락 보유 시간(ms)',
                '요청 직전 대기열', '점유 직후 대기열', '해제 직전 대기열'] + (['비고'] if unsure else [])
        n_col = max(n_col, len(head))
        # 요청별 표의 열마다 값을 구한 방법. 예는 세 시점의 대기열에 모두 요청이 있는 첫 요청의 값이다
        ex = next((x for x in p['detail'] if '-' not in x['queues']), p['detail'][0])
        ex_t = [us_to_dt((t + 500) // 1000 * 1000).strftime('%H:%M:%S.%f')[:-3] for t in ex['times']]    # Excel의 시각 표시와 같게 1 ms 단위로 반올림한다
        to_rank = '조회해, 각 스레드가 처리하던 요청의 접수 순서로 바꿔 적는다. 왼쪽이 맨 앞이다.'
        how = [('요청', 'JMeter가 요청마다 부여한 식별자를 그대로 적는다.', '로그 6개의 요청ID', ex['req_id']),
               ('접수 순서', '락 획득 직후와 해제 직전의 대기열을 락을 획득한 순서대로 읽으면서, 스레드가 대기열에 처음 나타날 때마다 1부터 차례로 번호를 매긴다. '
                         '대기열에 나타난 적 없이 락을 획득한 요청은 획득한 순간에 번호를 매긴다.', '획득시대기열로그, 해제시대기열로그', str(ex['rank'])),
               ('획득 순서', '락을 획득한 직후의 로그가 기록된 순서대로 1부터 번호를 매긴다.', '락획득상태로그', str(ex['seq'])),
               ('순서 차이', '획득 순서 − 접수 순서. 0이면 접수된 순서대로 획득한 요청, 양수이면 그 수만큼 밀린 요청, 음수이면 그 수만큼 추월한 요청이다.', '접수 순서와 획득 순서로 계산',
                f"{ex['seq']} − {ex['rank']} = {ex['diff']}"),
               ('락 요청 직전 시각', 'lock()을 호출하기 직전에 마지막으로 출력한 로그의 시각이다.', '요청시대기열로그', ex_t[0]),
               ('락 점유 시각', '락을 획득한 직후 락 상태를 기록한 로그의 시각이다.', '락획득상태로그', ex_t[1]),
               ('락 해제 직전 시각', 'unlock()을 호출하기 직전에 마지막으로 출력한 로그의 시각이다.', '해제시대기열로그', ex_t[2]),
               ('락 대기 시간(ms)', '락 점유 시각 − 락 요청 직전 시각. 로그에 함께 기록한 nanoTime으로 계산하므로, 표시된 시각끼리 뺀 값과 1 ms 정도 다를 수 있다.', '요청시대기열로그, 락획득상태로그',
                f"{ex['wait']:.1f}"),
               ('락 보유 시간(ms)', '락 해제 직전 시각 − 락 점유 시각. 계산 방법은 락 대기 시간과 같다.', '락획득상태로그, 해제시대기열로그', f"{ex['hold']:.1f}"),
               ('요청 직전 대기열', 'lock()을 호출하기 직전에 대기열에 있던 스레드를 ' + to_rank, '요청시대기열로그', ex['queues'][0]),
               ('점유 직후 대기열', '락을 획득한 직후에 대기열에 있던 스레드를 ' + to_rank, '획득시대기열로그', ex['queues'][1]),
               ('해제 직전 대기열', '락을 해제하기 직전에 대기열에 있던 스레드를 ' + to_rank, '해제시대기열로그', ex['queues'][2])]
        ten_notes = ['요청은 접수 시각이 속한 10초 구간에 넣는다. 접수 시각은 대기열에서 처음 확인된 로그의 시각이고, 대기열을 거치지 않은 요청은 락을 획득한 시각이다. 0초는 첫 락요청상태로그의 시각이다.',
                     '락 획득 직후와 해제 직전에 기록한 로그 4개만 사용한다. 추월당한 요청은 순서 차이가 양수인 요청, 추월한 요청은 순서 차이가 음수인 요청이다.']
        link_row, targets = s.r, []    # 표 바로 가기. 표를 모두 쓴 뒤에 위치를 채운다
        s.r += 3
        ws.write_string(s.r, 0, '10초 단위 순서 역전 집계: 접수 시각 10초 구간별 1행, 마지막 행은 전체', b.f_title)
        s.r += 1
        for line in ten_notes:
            ws.write_string(s.r, 0, line, b.f_note)
            s.r += 1
        ws.set_row(s.r, 30)
        ws.merge_range(s.r, 0, s.r, 2, '접수 시각 구간', b.f_head)
        for c, h in enumerate(('접수된 요청 수', '순서가 바뀐 요청 수', '순서가 바뀐 요청 비율(%)', '추월당한 요청 수', '추월한 요청 수'), 3):
            ws.write_string(s.r, c, h, b.f_head)
        s.r += 1
        for row in p['ten']:
            ws.write_string(s.r, 0, row[0], f_txt)
            for c, v in enumerate(row[1:], 3):
                if v is not None:
                    ws.write_number(s.r, c, v, b.f_pct if isinstance(v, float) else b.f_int)
            s.r += 1
        s.r += 2
        # 계산 방법 표: A~C열에 열 이름, D~I열에 계산 방법, J열에 사용한 로그, K열에 예를 쓴다
        ws.write_string(s.r, 0, '아래 요청별 표의 열별 계산 방법', b.f_title)
        s.r += 1
        ws.merge_range(s.r, 0, s.r, 2, '열 이름', b.f_head)
        ws.merge_range(s.r, 3, s.r, 8, '계산 방법', b.f_head)
        ws.write_string(s.r, 9, '사용한 로그', b.f_head)
        ws.write_string(s.r, 10, f"예: {ex['req_id']}", b.f_head)
        s.r += 1
        for name, method, logs, example in how:
            ws.set_row(s.r, 32 if text_width(method) > 105 else 17)
            ws.merge_range(s.r, 0, s.r, 2, name, f_how)
            ws.merge_range(s.r, 3, s.r, 8, method, f_how)
            ws.write_string(s.r, 9, logs, f_how)
            ws.write_string(s.r, 10, example, f_how)
            s.r += 1
        s.r += 2
        for c, (name, xs) in enumerate(groups, 3):
            targets.append((link_row, c, s.r, f'{name} 요청별 표로 이동'.replace('요청 요청별', '요청별')))
            ws.write_string(s.r, 0, f'{name} {len(xs)}건, 접수 순서로 정렬', b.f_title)
            s.r += 1
            first = s.r
            for x in xs:
                s.r += 1
                ws.write_string(s.r, 0, x['req_id'], f_txt)
                ws.write_number(s.r, 1, x['rank'], f_id)
                ws.write_number(s.r, 2, x['seq'], f_id)
                ws.write_number(s.r, 3, x['diff'], f_diff.get((x['diff'] > 0) - (x['diff'] < 0), f_zero))
                for c, t in enumerate(x['times'], 4):
                    ws.write_datetime(s.r, c, us_to_dt(t), f_time)
                ws.write_number(s.r, 7, x['wait'], f_ms)
                ws.write_number(s.r, 8, x['hold'], f_ms)
                for c, v in enumerate(x['queues'], 9):
                    ws.write_string(s.r, c, v, f_txt)
                if x['unsure']:
                    ws.write_string(s.r, 12, '접수 순서를 확정할 수 없음', f_txt)
            if xs:
                # 표마다 따로 거를 수 있도록 Excel 표로 만든다
                ws.add_table(first, 0, s.r, len(head) - 1, {'style': None, 'columns': [{'header': h, 'header_format': b.f_head} for h in head]})
            else:
                ws.write_string(s.r, 0, '해당 요청 없음', b.f_note)
            s.r += 3
        if unsure:
            ws.write_string(s.r, 0, '접수 순서를 확정할 수 없음: 추월한 요청의 락 획득과 새 요청의 대기열 진입이 거의 동시에 일어나, 둘 중 먼저 접수된 요청을 로그로 구분할 수 없는 경우다.', b.f_note)
            s.r += 2
        ws.write_string(s.r, 0, '5초 단위 추월과 거래 기회 집계: 요청 유형별 표 3개, 접수 시각 5초 구간별 1행, 마지막 행은 전체', b.f_title)
        s.r += 1
        for line in ('접수 시각과 추월당한 요청은 10초 단위 순서 역전 집계와 같은 기준이다.',
                     '기회 상실은 접수된 순서대로 처리했다면 거래가 성립했을 요청이 수량 부족으로 거절된 경우, 기회 획득은 접수된 순서대로 처리했다면 수량 부족으로 거절됐을 요청의 거래가 성립한 경우다.',
                     '접수된 순서대로 처리했을 때의 결과: 최초 수량에서 시작해 접수 순서대로 구매 수량을 빼며 계산한다. 구매 수량이 그때의 거래 가능 수량 이하이면 성립, 많으면 수량 부족이다.',
                     '구매 수량은 결제시작 로그와 수락시작 로그, 거래결과와 거절사유는 락해제상태로그의 값이다.',
                     f"거래 결과를 확인할 수 없거나, 수량 부족 외의 사유로 거절되어 기회 판정에서 제외한 요청: {p['n_excl']}건" if p['known']
                     else '기회 상실 건수와 기회 획득 건수의 빈칸: 락해제상태로그에 거래결과가 없는 서버의 측정 결과라 집계하지 않았다.'):
            ws.write_string(s.r, 0, line, b.f_note)
            s.r += 1
        s.r += 1
        for c, (name, rows) in enumerate(p['five'], 3):
            targets.append((link_row + 1, c, s.r, f'{name} 5초 단위 표로 이동'))
            ws.write_string(s.r, 0, f'{name}: 5초 단위 추월과 거래 기회 집계', b.f_title)
            s.r += 1
            ws.merge_range(s.r, 0, s.r, 2, '접수 시각 구간', b.f_head)
            for k, h in enumerate(('접수된 요청 수', '추월당한 요청 수', '기회 상실 건수', '기회 획득 건수'), 3):
                ws.write_string(s.r, k, h, b.f_head)
            s.r += 1
            for row in rows:
                ws.write_string(s.r, 0, row[0], f_txt)
                for k, v in enumerate(row[1:], 3):
                    if v is not None:
                        ws.write_number(s.r, k, v, b.f_int)
                s.r += 1
            s.r += 2
        for row, c, at, label in targets:
            ws.write_url(row, c, f"internal:'{s.name}'!A{at + 1}", f_link, label)
    if single_flow:
        for c, w in enumerate((16, 11, 11, 27, 29, 29, 20, 18, 18, 42, 42, 42, 28)[:n_col]):
            ws.set_column(c, c, w)
        ws.freeze_panes(0, 4)
        ws.ignore_errors({'number_stored_as_text': f'J1:L{s.r + 1}'})    # 대기열에 요청이 하나뿐이면 숫자만 있는 글자라 오류 표시가 붙는다
        s.fixed_width = True
    # 00_상품별결과요약
    if ctx.lock_flow:
        ctx.product_rows = write_summary_sheet(ctx, book, S['00'], first_flow_row)
    else:
        S['00'].table('상품별 결과', '미산출: 락 상태와 대기열 로그 없음', ['상태'], [])
    # 11_상품별잠금
    s = S['11']
    s.text(BLANK)
    s.r += 1
    put('11', '상품별 잠금 통계', '측정 구간·상품 ID별 1행, 단위 ms', '서버 요청 수신 시각이 속한 측정 구간에 넣었다. 요청 유형별 표에는 그 요청 유형의 요청이 있는 상품만 나온다.',
        types=[TYPE_ACCEPT, TYPE_PAY])
    # 12_거래정합성
    s = S['12']
    s.text(BLANK)
    s.r += 1
    put('12', '검증 요약', '요청 유형·검증 항목별 1행',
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
        put('12', name_pm, '상품 또는 회원 1개당 1행')
    put('12', '요청 단위 불일치·미확인 상세', '검증 결과가 불일치 또는 미확인인 요청·검증 항목별 1행',
        '요청 단위 항목 가운데 기대값과 실제값이 다른 대조(불일치)와 업무 결과 미확인 등으로 대조하지 못한 대조(미확인)만 싣는다. '
        '기대값은 업무 결과가 성공이면 제안 상태 ACCEPTED, 예약 또는 주문 생성 건수 1, 서버 로그에 기록된 ID·수량·금액이고, 실패이면 제안 상태는 측정 전 값(없으면 PENDING), 생성 건수는 0이다.',
        split=False)
    # 입력 파일이 실행 중에 바뀌지 않았는지 확인한다(결과는 화면에 출력).
    changed = ctx.inputs.changed()
    for p in changed:
        val.detail('원본 및 결과 보존: 입력 파일 변경', '실행 중 입력 파일의 크기·수정 시각·내용이 바뀜', '실행 전과 동일', '변경됨', '입력 파일', '전체 시트', '불일치',
                   fname=os.path.basename(p))
    val.summary('원본 및 결과 보존: 입력 파일이 실행 전후에 같은지(크기, 수정 시각, SHA-256)', len(ctx.inputs.sig), len(ctx.inputs.sig) - len(changed), len(changed))
    val.summary('원본 및 결과 보존: 기존 결과 파일 덮어쓰기 여부(같은 이름의 파일이 있으면 중단)', 1, 1, 0)
    book.close()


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
            # 가공 결과 디렉터리와 이름이 같은 테스트데이터 디렉터리에서 입력 파일을 찾는다. 예: 가공 결과 디렉터리 「인덱스없음」의 입력 파일은 테스트데이터의 「인덱스없음」에 있다
            if len(parts) > i + 2:
                test = os.path.join(test, *parts[i + 2:])
    return raw, test


def main():
    global OUT_TZ
    ap = argparse.ArgumentParser(description='ReentrantLock 비교 테스트의 측정 결과를 집계해 Excel 파일(13개 시트) 하나로 만든다.')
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
        inputs.miss('웹 애플리케이션 로그(정리 Excel 또는 추출 CSV)', '02~12의 서버 지표')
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
            prep['products'][norm(p.get('productId'))] = {'quantity': p.get('quantity'), 'price': p.get('price'), 'rtype': role_type(tname), 'seq': to_int(p.get('productSeq'))}
        for tname, lst in by_t.items():
            prep_row(role_type(tname), f'상품 수: {tname}', len(lst), '개', [('준비결과 CSV', prep_kv.get(f'{tname} 상품 수') or prep_kv.get('상품 수')), ('실행설정 CSV', runcfg.get('productsPerType'))])
            qs = sorted({to_num(p.get('quantity')) for p in lst if to_num(p.get('quantity')) is not None})
            prep_row(role_type(tname), f'상품 최초 수량: {tname}', qs[0] if len(qs) == 1 else ', '.join(str(q) for q in qs), '개',
                     [('준비결과 CSV', prep_kv.get('상품별 최초 수량') or prep_kv.get(f'{tname} 최초 수량')), ('실행설정 CSV', runcfg.get('productQuantity'))])
        tg = {p.get('tag') for p in prods if p.get('tag')}
        if len(tg) == 1:
            tags['상품 CSV'] = tg.pop()
        inputs.add('준비 자료: 상품 CSV', p_prod, None, f'상품 {len(prods)}행', '준비 데이터 확인과 DB 상태 검증에 사용')
    else:
        inputs.miss('준비 자료: 상품 CSV', '01(「준비 데이터」 표), 12(상품 단위 DB 상태 검증의 측정 전 값)')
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
        val.detail('입력 실행: 데이터 구분값 일치', '데이터 구분값(memberTag)이 실행정보와 다름', ref_tag, v, k, '01, 12(다른 실행의 준비 자료일 수 있음)', '불일치')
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
        inputs.miss('측정 뒤 DB 상태 조회 CSV', '12(DB 상태 검증 미확인), 02(「정합성·데이터 검증」 표)')
    if not db_before:
        inputs.miss('측정 전 DB 상태 조회 CSV', '12(「상품·회원 단위 검증 상세」 표의 측정 전 값을 준비 자료에서 가져옴)')
    ctx.has_db_after = bool(db_after)
    # 잠금 모드 검사에 쓴다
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
    for k in ('유형별 초당 요청 수', '상품 수', '상품별 가격 제안 수락 요청 수', '상품별 등록 가격 결제 요청 수', '상품 사이의 전송 간격(ms)', '요청을 발생시키는 시간(초)', '요청 발생 종료 뒤 대기(초)', '연결 제한(ms)', '응답 제한(ms)', 'JMeter 버전'):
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
    write_workbook(ctx, T, out_path)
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
    if len(ctx.lock_flow) > 1:
        rows_p = ctx.product_rows
        print(f"상품 {len(rows_p)}개({', '.join(sorted({p['mode'] for p in ctx.lock_flow}))}): 거래 성립 {sum(r['ok'] for r in rows_p)}건, 수량 부족 거절 {sum(r['short'] for r in rows_p)}건, "
              f"그 밖의 결과 {sum(r['other'] for r in rows_p)}건, 판매 수량을 초과한 상품 {sum(1 for r in rows_p if r['check'] == '초과')}개")
        print(f"대기 요청이 있는 상태의 락 해제 {sum(r['release'] for r in rows_p)}회, 그중 새 요청이 락을 요청한 횟수 {sum(r['near'] for r in rows_p)}회, "
              f"순서 역전 {sum(r['over'] for r in rows_p)}회, 기회 상실 {sum(len(r['loss']) for r in rows_p)}건, 기회 획득 {sum(len(r['gain']) for r in rows_p)}건, "
              f"기회를 잃은 수량 {sum(r['loss_qty'] or 0 for r in rows_p)}개, 기회 판정 제외 {sum(r['excl'] for r in rows_p)}건")
        for r in rows_p:
            if r['over'] or r['loss'] or r['gain']:
                print(f"  상품 번호 {r['no']}(상품 ID {r['pid']}): 순서 역전 {r['over']}회({', '.join(f'{i} {q}개' for i, q in zip(r['overtakers'], r['over_qty']))}), 기회 상실 {len(r['loss'])}건 {r['loss_qty']}개({', '.join(r['loss']) or '없음'})")
        unmatched = sum(p['unmatched'] for p in ctx.lock_flow)
        if unmatched:
            print(f'  대기열의 스레드 중 요청을 식별하지 못한 기록: {unmatched}개')
    elif ctx.lock_flow:
        for p in ctx.lock_flow:
            print(f"상품 {p['pid']}({p['mode']}): 대기 중인 스레드가 있을 때 락을 해제한 횟수 {p['n_wait']}회, 맨 앞 스레드가 다음 락을 획득한 횟수 {p['n_order']}회, 추월 {p['n_over']}회")
            print(f"  접수 순서와 획득 순서가 다른 요청 {sum(1 for x in p['detail'] if x['diff'])}건, 접수 순서를 확정할 수 없는 요청 {sum(1 for x in p['detail'] if x['unsure'])}건")
            if p['unmatched']:
                print(f"  대기열의 스레드 중 요청을 식별하지 못한 기록: {p['unmatched']}개")
    else:
        print('락 상태와 대기열 로그가 없는 요청이 있음: 00_상품별결과요약, 09_락동작흐름, 10_락획득결과 시트 미산출')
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
