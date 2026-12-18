"""
DB로그_1_p6spy기록_CSV추출 스크립트가 만든 p6spy 기록 CSV와 웹애플리케이션로그_1_CSV추출 스크립트가 만든 웹 애플리케이션 로그 CSV를 읽어,
실행07(서버 기본 처리 성능 측정)의 가격 제안 수락 요청과 등록 가격 결제 요청이 DB에 보낸 SQL과 커밋·롤백을 확인할 수 있게 엑셀 파일 하나로 정리한다.
가격 제안 수락 요청은 판매자가 수락용 구매 희망자의 가격 제안을 수락하는 요청이고, 등록 가격 결제 요청은 결제용 구매자가 등록 가격으로 1개를 결제하는 요청이다.
실행05의 DB로그_2_엑셀정리.py를 가져와 실행06에 맞춰 고쳤다.
실행07 복제본은 실행06의 같은 스크립트에서 동작을 바꾸지 않고, 설명 문구의 실행 이름과 명령행 인자 도움말의 예시, 실행 방법 파일 이름만 실행07에 맞춰 고쳤다.

실행05와 다른 점
  - 요청 목록, 상품, 구매자, 제안 ID, 대화 ID는 실행06에 없는 요청전_기준값.json과 검증요청_결과.csv 대신,
    준비 계획이 만든 수락 요청 데이터 파일과 결제 요청 데이터 파일에서 가져온다.
  - 시트 2 표 1은 출발 시점 대신 상품별 구분 줄 아래에 그 상품의 요청을 묶는다. 실행06은 상품마다 잠금이 따로 있다.
    시트 2 표 2의 출발 시점(초) 열은 상품 ID 열로 바꾼다.
  - 잠금을 기다린 시간과 잠금을 가진 시간은 로그의 nanoTime 차이로 계산한다. nanoTime은 서버 프로세스의 모노토닉 클럭 값이고,
    같은 서버 프로세스가 기록한 두 줄의 nanoTime 차이가 두 사건 사이의 경과 시간이다.
  - 잠금획득 로그부터 잠금해제 로그 사이에 다른 요청의 잠금획득 로그가 남았는지는 같은 상품의 요청끼리만 확인한다.
  - 표 제목에 넣는 코드 줄 번호를 실행06의 서버에 배포한 코드(origin/main)에 맞췄다.
  - 요청 수가 많아도 빨리 처리하도록, 요청마다 기록 전체를 다시 훑지 않고 줄 번호로 위치를 바로 찾는다. 엑셀에 들어가는 값은 같다.

요청과 p6spy 기록은 로깅 설계 문서(작업명세 04·05) 「1.1 애플리케이션 로그와 p6spy 기록」의 방법으로 잇는다.
같은 서버 스레드에서 그 요청의 요청수신 로그부터 요청응답 로그 사이에 남은 p6spy 기록이 그 요청의 것이다.
대상은 실행 ID가 --run-id와 같은 요청 가운데, 수락 요청 데이터 파일과 결제 요청 데이터 파일에 요청 ID(traceRequestId)가 있는 요청이다.
서버 자원 사용량 로그(요청ID=-)는 요청에 속하지 않으므로 넣지 않는다.
시트 1과 시트 3은 요청을 서버가 요청을 끝낸 순서(요청마다 커밋완료 로그나 롤백완료 로그가 서버 로그에 남은 시각이 이른 순서)로 둔다. 웹 애플리케이션 로그 정리 엑셀의 시트 1과 같은 순서다.

서버는 가격 제안 수락과 결제를 상품별 잠금(synchronized)으로 처리한다. 상품마다 하나인 잠금 객체로 synchronized 블록에 들어간 뒤
트랜잭션을 시작하고, 커밋이나 롤백이 끝난 뒤에 블록을 나간다. 요청 하나의 단계 로그는 요청수신, 잠금요구, 잠금획득,
수락시작(결제 요청은 결제시작)부터 커밋전까지의 로그, 커밋완료(거절되면 롤백완료), 잠금해제, 요청응답의 순서로 남는다.

구간은 웹 애플리케이션 로그 엑셀의 시트 3과 같다. 요청의 단계 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이다.
p6spy 기록이 어느 구간에 드는지는 서버 로그 파일의 줄 순서로 정한다. p6spy 기록의 시각은 1/1,000초까지라,
1/1,000,000초까지 있는 단계 로그 시각과 비교하면 같은 1/1,000초 안에서는 어느 쪽이 먼저 남았는지 정할 수 없기 때문이다.

시트 구성
  1_요청별SQL         : 요청마다, 구간마다 그 요청 자신의 p6spy 기록을 표 하나에 둔다.
  2_요청별시간        : 요청의 시간 값을 표 두 개에 요청마다 한 행씩 둔다. 두 표 모두 상품별로 묶고, 상품 안에서는 서버가 요청을 끝낸 순서다.
  3_구간별다른요청SQL : 기준 요청마다, 구간마다 그 사이에 남은 다른 요청(수락 요청과 결제 요청 모두)의 p6spy 기록을 줄 순서대로 표 하나에 둔다.
각 시트 아래에는 열마다 무슨 데이터인지 설명한 열 설명 표를 둔다.
입력 파일은 읽기만 한다. 출력 파일이 이미 있으면 덮어쓰지 않고 중단한다.
실행 방법은 같은 폴더의 003_세부작업04_실행07_서버기본처리성능측정_DB로그_2_엑셀정리_실행방법_2026-12-14.txt를 참고한다.
"""
import argparse
import bisect
import csv
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

# 이번 테스트에서 추가한 로그(공통 로그 형식)의 메시지. 웹애플리케이션로그_2_엑셀정리 스크립트와 같다.
TEST_LOG = re.compile(
    r'^(?P<time>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2}) - (?P<test>.*?) - (?P<feature>.*?) - '
    r'(?P<file>\S+) - (?P<method>.*?) \| 실행ID=(?P<run>\S+) 요청ID=(?P<request>\S+) 단계=(?P<stage>\S+)'
    r'(?: \| (?P<items>.*))?$'
)
# 모든 테스트 로그 줄의 마지막 항목. 서버 프로세스의 모노토닉 클럭 값(나노초)이다.
NANO_ITEM = re.compile(r'(?:^|\s)nanoTime=(\d+)')
AUTH_SUCCESS = 'JWT 인증 성공'          # 기존 로그 가운데 인증이 성공한 로그의 메시지 앞부분

# 요청의 종류. 수락 요청 데이터 파일에 있는 요청 ID는 수락 요청, 결제 요청 데이터 파일에 있는 요청 ID는 결제 요청이다.
ACCEPT = 'accept'      # 판매자가 수락용 구매 희망자의 가격 제안을 수락하는 요청
BUY = 'buy'            # 결제용 구매자가 등록 가격으로 결제하는 요청
# 준비 계획의 준비 결과 파일에 쓰인 역할 이름 그대로다.
ROLE_OF = {ACCEPT: '수락용 구매 희망자', BUY: '결제용 구매자'}

# 단계 로그를 남기는 코드 위치(자바 파일 이름.메서드 줄 번호). 실행06의 서버에 배포한 코드(origin/main)의 줄 번호다.
# 실행05와 다른 줄 번호는 요청수신(51→53), 요청응답(63→65), 커밋완료(163→213), 롤백완료·확정여부미확인(177→227)이다.
LOG_POSITIONS = {
    '요청수신': 'TradeTestLogFilter.doFilterInternal 53줄',
    '요청응답': 'TradeTestLogFilter.doFilterInternal 65줄',
    (ACCEPT, '잠금요구'): 'OfferService.respond 138줄',
    (ACCEPT, '잠금획득'): 'OfferService.respond 148줄',
    '수락시작': 'OfferService.respond 163줄',
    '수량판단': 'ReservationService.reserve 120줄',
    '예약저장처리완료': 'ReservationService.reserve 141줄',
    (ACCEPT, '커밋전'): 'OfferService.respond 212줄',
    (ACCEPT, '잠금해제'): 'OfferService.respond 226줄',
    (BUY, '잠금요구'): 'OrderService.placeOrder 99줄',
    (BUY, '잠금획득'): 'OrderService.placeOrder 103줄',
    '결제시작': 'OrderService.placeOrder 111줄',
    '남은수량판단': 'OrderService.placeOrder 138줄',
    '구매가능수량판단': 'OrderService.placeOrder 149줄',
    '잔액판단': 'OrderService.placeOrder 199줄',
    '주문저장처리완료': 'OrderService.placeOrder 215줄',
    '차감처리완료': 'OrderService.placeOrder 232줄',
    (BUY, '커밋전'): 'OrderService.placeOrder 250줄',
    (BUY, '잠금해제'): 'OrderService.placeOrder 262줄',
    '커밋완료': 'TradeTestLog.registerTransactionEnd 213줄',
    '롤백완료': 'TradeTestLog.registerTransactionEnd 227줄',
    '확정여부미확인': 'TradeTestLog.registerTransactionEnd 227줄',
}


def stage_with_position(request_type, stage):
    """단계 이름 뒤에 그 로그를 남기는 코드 위치를 붙인다. 예) 수락시작 - OfferService.respond 163줄"""
    position = LOG_POSITIONS.get((request_type, stage)) or LOG_POSITIONS.get(stage)
    return f'{stage} - {position}' if position else stage


# 커밋·롤백이 끝난 뒤 남는 단계. 이 단계로 끝나는 구간에 수락·결제 트랜잭션의 커밋·롤백 기록이 든다.
END_STAGES = ['커밋완료', '롤백완료', '확정여부미확인']
# 수락 요청의 커밋전 구간(예약저장처리완료부터 커밋전까지)의 SQL. 작업명세 04 「2.1」의 이름이다.
CONVERSATION_EVENT_QUERY = '대화 상태 이벤트를 만들기 위한 조회'
# 결제 요청의 커밋전 구간에서 대화 상태 이벤트를 만들려고 대화마다 반복하는 예약 조회. 작업명세 05 「2.1」의 이름이다.
REPEATED_QUERY = '대화마다 예약 조회'
# 결제 요청이 커밋할 때 상품의 남은 수량과 상태를 DB에 쓰는 SQL. 작업명세 05 「2.1」의 이름이다.
PRODUCT_UPDATE = '상품 UPDATE'
# 상품 UPDATE 기록의 바인드 값을 넣은 SQL에서 남은 수량 값을 꺼낸다. 예) …,REMAINING_QUANTITY=5,…
REMAINING_IN_UPDATE = re.compile(r'REMAINING_QUANTITY=(-?\d+)', re.IGNORECASE)
# 잠금 시각 로그의 단계. 요청마다 한 건씩 남는다.
LOCK_STAGES = ['잠금요구', '잠금획득', '잠금해제']
# 수락 요청이 잠금을 요구하기 전에 가격 제안 ID로 상품 ID만 조회하는 SQL. 요청수신 로그부터 잠금요구 로그까지의 구간에 남는다.
# 작업명세 04 「2.1」에 없는 SQL이어서 실행05 스크립트에서 붙인 이름이다. 예) select po1_0.PRODUCT_ID from PRICE_OFFER po1_0 where po1_0.OFFER_ID=851;
PRODUCT_ID_QUERY = '가격 제안의 상품 ID 조회'

TITLE_FONT = Font(bold=True, size=12)
REQUEST_FONT = Font(bold=True, size=12, color='FFFFFF')
REQUEST_FILL = PatternFill('solid', fgColor='305496')
TABLE_TITLE_FONT = Font(bold=True, size=11, color='FFFFFF')
TABLE_TITLE_FILL = PatternFill('solid', fgColor='548235')
HEADER_FONT = Font(bold=True)
HEADER_FILL = PatternFill('solid', fgColor='DDEBF7')
GROUP_FILL = PatternFill('solid', fgColor='E2EFDA')     # 시트 2의 상품 구분 줄
LINK_FONT = Font(color='0563C1', underline='single')
WRAP = Alignment(wrap_text=True, vertical='top')
NO_WRAP = Alignment(wrap_text=False, vertical='top')
THIN = Side(style='thin', color='A6A6A6')
CELL_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WHOLE_NUMBER = re.compile(r'-?(?:0|[1-9]\d*)')
ZERO_PADDED = re.compile(r'0\d+')

SQL_HEADERS = ['chatservice.log 줄 번호', 'p6spy 기록 시각', 'SQL 실행에 걸린 시간', 'p6spy 기록 구분', 'DB 연결 번호', 'SQL 이름', '바인드 값을 넣은 SQL']
# 서버 로그에는 바인드 값을 넣은 SQL이 매우 긴 기록이 있을 수 있다(실행01의 서버 로그에는 25만 자를 넘는 예약 조회 기록이 있었다).
# csv 모듈의 칸 길이 한도(기본 131,072자)를 넘으면 CSV를 읽지 못하므로 한도를 늘린다.
csv.field_size_limit(2 ** 31 - 1)


# ---------------------------------------------------------------------
# 입력 파일 읽기
# ---------------------------------------------------------------------
def read_p6spy(path):
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            rows.append({'line': int(row['원본 줄 번호']), 'thread': row['스레드 이름'],
                         'time': datetime.fromisoformat(row['시각']), 'took': int(row['SQL 실행에 걸린 시간']),
                         'category': row['구분'], 'connection': int(row['연결 번호']), 'sql': row['바인드 값을 넣은 SQL']})
    return rows


def read_web(path, run_id):
    """웹 애플리케이션 로그 CSV를 읽어, 서버 로그 전체 기록과 실행 ID가 run_id인 단계 로그를 돌려준다."""
    records = []
    with path.open(encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            message = row['메시지']
            first_line = message.split('\n', 1)[0]
            match = TEST_LOG.match(first_line)
            test = None
            if match and match.group('run') == run_id:
                nano = NANO_ITEM.search(match.group('items') or '')
                test = {'time': datetime.fromisoformat(match.group('time')), 'request': match.group('request'),
                        'stage': match.group('stage'), 'nano': int(nano.group(1)) if nano else None}
            records.append({'line': int(row['원본 줄 번호']), 'server_time': datetime.fromisoformat(row['서버 시각']),
                            'thread': row['서버 스레드'], 'message': message, 'test': test})
    return records


def read_table(path):
    """UTF-8 CSV(BOM이 있어도 된다)를 읽어 행 사전 목록으로 돌려준다."""
    with path.open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def read_prepare(accept_path, pay_path):
    """준비 계획이 만든 수락 요청 데이터 파일과 결제 요청 데이터 파일을 읽어, 요청 ID → 요청 정보 사전과 상품 ID 목록을 돌려준다.
    상품 ID 목록은 수락 요청 데이터 파일, 결제 요청 데이터 파일 순서로 처음 나온 순서다(수락 전용 상품, 결제 전용 상품의 순번 순서)."""
    by_request, products = {}, []
    for row in read_table(accept_path):
        by_request[row['traceRequestId']] = {'type': ACCEPT, 'product_id': row['productId'], 'buyer_id': row['offerBuyerId'],
                                             'sender_id': row['sellerId'], 'offer_id': row['offerId'],
                                             'conversation_id': row['conversationId']}
        if row['productId'] not in products:
            products.append(row['productId'])
    for row in read_table(pay_path):
        by_request[row['traceRequestId']] = {'type': BUY, 'product_id': row['productId'], 'buyer_id': row['payBuyerId'],
                                             'sender_id': row['payBuyerId'], 'offer_id': '', 'conversation_id': ''}
        if row['productId'] not in products:
            products.append(row['productId'])
    return by_request, products


# ---------------------------------------------------------------------
# 요청별로 묶기
# ---------------------------------------------------------------------
def accept_sql_name(end_stage, record):
    """수락 요청의 p6spy 기록 하나에 붙일 이름. 작업명세 04 「2.1」의 「직전에 실행되는 SQL」 열의 이름을 쓴다.

    커밋전 구간의 SQL은 모두 대화 상태 이벤트를 만들기 위한 조회다. 그 가운데 예약 조회는 수량판단 구간의 「상품의 예약 조회」와
    SQL 문장이 같으므로, 이름은 SQL 문장이 아니라 그 기록이 든 구간으로 정한다. 정하지 못하면 「-」다.
    잠금요구 구간(요청수신 로그부터 잠금요구 로그까지)의 가격 제안 테이블 조회는 가격 제안 ID로 상품 ID만 조회하는 SQL이다.
    수락시작 구간의 가격 제안 조회와 다른 SQL이고 작업명세 04에 없으므로 「가격 제안의 상품 ID 조회」로 둔다.
    이 조회는 수락 트랜잭션 밖에서 실행되어 바로 뒤에 commit 기록이 한 건 남는다. 그 기록의 이름도 COMMIT이다.
    """
    if record['category'] == 'commit':
        return 'COMMIT'
    if record['category'] == 'rollback':
        return 'ROLLBACK'
    if end_stage == '커밋전':
        return CONVERSATION_EVENT_QUERY
    sql = record['sql'].lower()
    where = sql.split(' where ', 1)[1] if ' where ' in sql else ''
    if end_stage == '잠금요구' and ' from price_offer ' in sql:
        return PRODUCT_ID_QUERY
    if sql.startswith('insert into reservation'):
        return '예약 INSERT'
    if sql.startswith('update price_offer'):
        return '가격 제안 UPDATE'
    if ' from price_offer ' in sql:
        return '가격 제안 조회'
    if ' from product ' in sql:
        return '상품 조회'
    if ' from conversation ' in sql and 'conversation_id=' in where:
        return '대화 조회'
    if ' from reservation ' in sql and 'buyer_id=' in where:
        return '같은 구매자의 예약 조회'
    if ' from reservation ' in sql:
        return '상품의 예약 조회'
    return '-'


def buy_sql_name(end_stage, record):
    """결제 요청의 p6spy 기록 하나에 붙일 이름. 작업명세 05 「2.1」의 「앞 로그부터 이 로그까지 p6spy에 남는 SQL」 열의 이름을 쓴다.

    같은 SQL 문장이 여러 구간에 나오는 것이 있다. 상품의 예약 조회(상품 ID와 예약 상태로 조회)는 구매가능수량판단 구간에서는
    구매 가능 수량 계산의 조회이고, 커밋전 구간에서는 대화 상태 이벤트를 만들려고 대화마다 반복하는 조회다. 상품 조회도 남은수량판단 구간과
    요청응답 구간에 나온다. 그래서 이름은 SQL 문장과 그 기록이 든 구간(끝 로그의 단계)으로 함께 정한다. 정하지 못하면 「-」다.
    요청응답 구간은 잠금해제 로그부터 요청응답 로그까지이고, 커밋된 결제 요청의 응답 본문을 만드는 조회가 이 구간에 남는다.
    """
    if record['category'] == 'commit':
        return 'COMMIT'
    if record['category'] == 'rollback':
        return 'ROLLBACK'
    sql = record['sql'].lower()
    where = sql.split(' where ', 1)[1] if ' where ' in sql else ''
    if sql.startswith('insert into purchase_order'):
        return '주문 INSERT'
    if sql.startswith('insert into balance_transaction'):
        return '잔액 변동 내역 INSERT'
    if sql.startswith('insert into conversation'):
        return '대화 INSERT'
    if sql.startswith('update product'):
        return PRODUCT_UPDATE
    if sql.startswith('update wallet'):
        return '지갑 UPDATE'
    if end_stage == '요청응답':
        for table, name in [(' from purchase_order ', '주문 조회'), (' from product ', '상품 조회'), (' from membertbl ', '회원 닉네임 조회'),
                            (' from shipment ', '발송 정보 조회'), (' from refund_request ', '환불 요청 조회'),
                            (' from balance_transaction ', '잔액 변동 내역 조회')]:
            if table in sql:
                return name
        return '-'
    if ' from product ' in sql:
        return '상품 조회'
    if ' from wallet ' in sql:
        return '지갑 조회'
    if ' from reservation ' in sql and 'buyer_id=' in where:
        return '같은 구매자의 예약 조회'
    if ' from reservation ' in sql:
        return REPEATED_QUERY if end_stage == '커밋전' else '상품의 예약 조회'
    if ' from conversation ' in sql and 'buyer_id=' in where:
        return '대화 조회'
    if ' from conversation ' in sql:
        return '상품의 대화 조회'
    if ' from purchase_order ' in sql and end_stage == '커밋전':
        return '대화마다 주문 조회'
    return '-'


def sql_name(request_type, end_stage, record):
    """p6spy 기록 하나에 붙일 이름. 요청 종류에 따라 작업명세 04(수락)나 05(결제)의 「2.1」 이름을 쓴다."""
    return accept_sql_name(end_stage, record) if request_type == ACCEPT else buy_sql_name(end_stage, record)


def lock_logs(request):
    """요청의 잠금 시각 로그. 단계 이름(잠금요구, 잠금획득, 잠금해제) → 그 단계의 로그 목록(서버 로그의 줄 순서)을 돌려준다."""
    return {stage: [r for r in request['logs'] if r['test']['stage'] == stage] for stage in LOCK_STAGES}


def by_thread_index(records):
    """서버 스레드 → (그 스레드의 기록 목록, 줄 번호 목록). 기록은 줄 번호 순서다. 줄 번호로 범위를 바로 찾는 데 쓴다."""
    grouped = {}
    for record in sorted(records, key=lambda r: r['line']):
        grouped.setdefault(record['thread'], []).append(record)
    return {thread: (rows, [r['line'] for r in rows]) for thread, rows in grouped.items()}


def between(index, thread, low, high):
    """그 서버 스레드의 기록 가운데 줄 번호가 low보다 크고 high보다 작은 기록."""
    rows, lines = index.get(thread, ([], []))
    return rows[bisect.bisect_right(lines, low):bisect.bisect_left(lines, high)]


def finish_key(request):
    """서버가 요청을 끝낸 순서. 커밋완료·롤백완료·확정여부미확인 로그의 시각(같으면 줄 번호)이 이른 순서이고, 끝 로그가 없는 요청은 뒤에 둔다."""
    end = next((r for r in request['logs'] if r['test']['stage'] in END_STAGES), None)
    return (0, end['test']['time'], end['line']) if end else (1, datetime.max, 0)


def group_requests(p6spy, web, prepare):
    """요청(prepare에 있는 요청 ID)마다 단계 로그, 그 요청의 p6spy 기록, 구간, 인증 성공 시각을 묶는다.
    서버 자원 사용량 로그(요청ID=-)는 묶지 않는다."""
    designed = {}
    for record in web:
        if record['test'] and record['test']['request'] in prepare:
            designed.setdefault(record['test']['request'], []).append(record)
    p6spy_index = by_thread_index(p6spy)
    web_index = by_thread_index(web)
    requests = []
    for request_id, logs in designed.items():
        logs.sort(key=lambda r: r['line'])
        stages = {r['test']['stage']: r for r in logs}
        prep = prepare[request_id]
        request_type = prep['type']
        thread = stages['요청수신']['thread']
        low, high = stages['요청수신']['line'], stages['요청응답']['line']
        own = between(p6spy_index, thread, low, high)
        own_lines = [r['line'] for r in own]
        intervals = []
        for previous, current in zip(logs, logs[1:]):
            inside = own[bisect.bisect_right(own_lines, previous['line']):bisect.bisect_left(own_lines, current['line'])]
            for r in inside:
                r['name'] = sql_name(request_type, current['test']['stage'], r)
                r['request'] = request_id
            intervals.append({'start': previous, 'end': current, 'records': inside})
        auth = next((r for r in between(web_index, thread, low, high)
                     if not r['test'] and r['message'].startswith(AUTH_SUCCESS)), None)
        requests.append({'id': request_id, 'type': request_type, 'product_id': prep['product_id'],
                         'buyer_id': prep['buyer_id'], 'sender_id': prep['sender_id'], 'offer_id': prep['offer_id'],
                         'conversation_id': prep['conversation_id'], 'thread': thread, 'logs': logs, 'own': own,
                         'intervals': intervals, 'auth': auth})
    # 서버가 요청을 끝낸 순서로 둔다. 웹 애플리케이션 로그 정리 엑셀의 시트 1과 같은 순서다.
    requests.sort(key=finish_key)
    return requests


def repeated_records(request):
    """대화 상태 이벤트를 만들려고 대화마다 반복하는 예약 조회 기록.

    커밋전 구간에 남은 예약 조회 가운데 상품 ID와 예약 상태로 조회한 기록이다(같은 구매자의 예약 조회는 뺀다).
    결제 요청은 직전에 실행되는 SQL이 「대화마다 예약 조회」인 기록이고, 수락 요청은 「대화 상태 이벤트를 만들기 위한 조회」 가운데 예약 조회 기록이다.
    """
    if request['type'] == BUY:
        return [r for r in request['own'] if r.get('name') == REPEATED_QUERY]
    found = []
    for interval in request['intervals']:
        if interval['end']['test']['stage'] != '커밋전':
            continue
        for r in interval['records']:
            sql = r['sql'].lower()
            where = sql.split(' where ', 1)[1] if ' where ' in sql else ''
            if r['category'] == 'statement' and ' from reservation ' in sql and 'buyer_id=' not in where:
                found.append(r)
    return found


# ---------------------------------------------------------------------
# 엑셀 쓰기 도구(웹애플리케이션로그_2_엑셀정리 스크립트와 같은 모양)
# ---------------------------------------------------------------------
def time_us(moment):
    return moment.strftime('%H:%M:%S.%f') if moment else '-'


def time_ms(moment):
    return moment.strftime('%H:%M:%S.') + f'{moment.microsecond // 1000:03d}' if moment else '-'


def ms_between(start, end):
    return round((end - start).total_seconds() * 1000)


def ms_between_nano(start, end):
    """단계 로그 두 건의 nanoTime 차이를 밀리초로 바꾼다. 소수 셋째 자리까지 둔다. 둘 중 하나라도 nanoTime이 없으면 None."""
    if start is None or end is None:
        return None
    return round((end - start) / 1_000) / 1000


def put(sheet, row, col, value, font=None, fill=None, alignment=WRAP, border=None):
    cell = sheet.cell(row=row, column=col, value=value)
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    if border:
        cell.border = border
    cell.alignment = alignment
    return cell


def put_request_title(sheet, row, text, width):
    put(sheet, row, 1, text, font=REQUEST_FONT, fill=REQUEST_FILL, alignment=NO_WRAP)
    for col in range(2, width + 1):
        sheet.cell(row=row, column=col).fill = REQUEST_FILL


def put_table_title(sheet, row, text, width):
    put(sheet, row, 1, text, font=TABLE_TITLE_FONT, fill=TABLE_TITLE_FILL, alignment=NO_WRAP)
    for col in range(2, width + 1):
        sheet.cell(row=row, column=col).fill = TABLE_TITLE_FILL


def put_header(sheet, row, headers):
    for offset, header in enumerate(headers):
        put(sheet, row, 1 + offset, header, font=HEADER_FONT, fill=HEADER_FILL, border=CELL_BORDER)


def put_values(sheet, row, values, no_wrap_last=False):
    """값 행 하나를 테두리를 둘러 쓴다. 숫자 문자열은 숫자로 넣고, 앞에 0이 붙은 값은 표시 형식으로 자릿수를 맞춘다.
    소수 값(nanoTime 차이로 계산한 시간)은 소수 셋째 자리까지 보이게 한다."""
    for offset, value in enumerate(values):
        number_format = None
        if isinstance(value, float):
            number_format = '0.000'
        elif isinstance(value, str) and WHOLE_NUMBER.fullmatch(value):
            value = int(value)
        elif isinstance(value, str) and ZERO_PADDED.fullmatch(value):
            number_format = '0' * len(value)
            value = int(value)
        last = offset == len(values) - 1
        cell = put(sheet, row, 1 + offset, value, border=CELL_BORDER,
                   alignment=NO_WRAP if (no_wrap_last and last) else WRAP)
        if number_format:
            cell.number_format = number_format


def write_notes(sheet, row, notes):
    put(sheet, row, 1, '열 설명', font=TITLE_FONT, alignment=NO_WRAP)
    row += 1
    put_header(sheet, row, ['열', '내용'])
    for name, text in notes:
        row += 1
        put(sheet, row, 1, name, border=CELL_BORDER)
        put(sheet, row, 2, text, alignment=NO_WRAP, border=CELL_BORDER)
    return row + 2


def set_widths(sheet, widths):
    for offset, width in enumerate(widths):
        sheet.column_dimensions[get_column_letter(1 + offset)].width = width


def group_rows(sheet, start, end):
    if end >= start:
        sheet.row_dimensions.group(start, end, outline_level=1, hidden=False)


def buyer_label(request):
    """구매자 칸의 값. 예) 수락용 구매 희망자 pre06_offerbuyer01, 결제용 구매자 pre06_paybuyer001"""
    return f"{ROLE_OF[request['type']]} {request['buyer_id']}"


def request_title(request):
    """요청 제목 줄. 웹 애플리케이션 로그 정리 엑셀 시트 1의 요청 제목 줄과 같다."""
    if request['type'] == ACCEPT:
        return (f"판매자가 {buyer_label(request)}의 가격 제안을 수락하는 요청 · JMeter 헤더 로그용 요청 ID {request['id']}"
                f" · 상품 ID {request['product_id']} · 요청을 보낸 판매자 ID {request['sender_id']}"
                f" · 가격 제안을 낸 {ROLE_OF[ACCEPT]} ID {request['buyer_id']}"
                f" · 제안 ID {request['offer_id']} · 대화 ID {request['conversation_id']} · 서버 스레드 {request['thread']}")
    return (f"{buyer_label(request)}의 결제 요청 · JMeter 헤더 로그용 요청 ID {request['id']}"
            f" · 상품 ID {request['product_id']} · 요청을 보낸 {ROLE_OF[BUY]} ID {request['buyer_id']} · 서버 스레드 {request['thread']}")


def interval_title(request_type, interval):
    """구간 제목. 시작 로그와 끝 로그마다 단계 이름, 그 로그를 남기는 코드 위치, 로그 시각을 둔다.
    예) 구간: 수락시작 - OfferService.respond 163줄 - 21:17:14.552372 → 수량판단 - ReservationService.reserve 120줄 - 21:17:14.559177"""
    start, end = interval['start']['test'], interval['end']['test']
    return (f"구간: {stage_with_position(request_type, start['stage'])} - {time_us(start['time'])}"
            f" → {stage_with_position(request_type, end['stage'])} - {time_us(end['time'])}")


def sql_values(record):
    return [record['line'], time_ms(record['time']), record['took'], record['category'], record['connection'],
            record.get('name', '-'), record['sql']]


REQUEST_ID_NOTE = ('JMeter 헤더 로그용 요청 ID는 JMeter가 요청마다 정해 X-Test-Log-Request-Id 헤더로 보낸 값이다. '
                   '서버가 만든 번호가 아니며, 서버는 이 값을 단계 로그의 요청ID 항목에 그대로 기록한다. 회원 ID가 아니고, '
                   '결제 요청 본문에 담는 업무용 요청 ID(주문 테이블의 REQUEST_ID)와도 다른 값이다. '
                   '수락 요청 데이터 파일과 결제 요청 데이터 파일의 traceRequestId 열과 같은 값이다')


# ---------------------------------------------------------------------
# 시트 1: 요청별 SQL
# ---------------------------------------------------------------------
def build_sheet_sql(workbook, requests):
    """1_요청별SQL 시트를 쓰고, 원본 줄 번호 → 그 기록이 있는 시트 1 행 번호 사전을 돌려준다(시트 3의 링크에 쓴다)."""
    sheet = workbook.active
    sheet.title = '1_요청별SQL'
    sheet.sheet_properties.outlinePr.summaryBelow = False
    row, row_of_line = 1, {}
    width = len(SQL_HEADERS)
    for request in requests:
        title_row = row
        put_request_title(sheet, row, request_title(request), width)
        row += 1
        for interval in request['intervals']:
            put_table_title(sheet, row, interval_title(request['type'], interval), width)
            row += 1
            put_header(sheet, row, SQL_HEADERS)
            if not interval['records']:
                row += 1
                put_values(sheet, row, ['-'] * (width - 1) + ['이 구간에 남은 p6spy 기록 없음'], no_wrap_last=True)
            for record in interval['records']:
                row += 1
                put_values(sheet, row, sql_values(record), no_wrap_last=True)
                row_of_line[record['line']] = row
            row += 2
        group_rows(sheet, title_row + 1, row - 1)
    set_widths(sheet, [22, 14, 12, 11, 10, 34, 120])
    write_notes(sheet, row, [
        ('요청 제목 줄', '가격 제안 수락 요청은 수락용 구매 희망자, JMeter 헤더 로그용 요청 ID, 상품 ID, 요청을 보낸 판매자 ID, 가격 제안을 낸 수락용 구매 희망자 ID, 제안 ID, 대화 ID, 그 요청을 처리한 서버 스레드. '
                     '등록 가격 결제 요청은 결제용 구매자, JMeter 헤더 로그용 요청 ID, 상품 ID, 요청을 보낸 결제용 구매자 ID, 그 요청을 처리한 서버 스레드. '
                     + REQUEST_ID_NOTE + '. 웹 애플리케이션 로그 정리 엑셀 시트 1의 요청 제목 줄과 같다'),
        ('요청을 둔 순서', '서버가 요청을 끝낸 순서. 요청마다 커밋완료 로그나 롤백완료 로그가 서버 로그에 남은 시각이 이른 순서이고, 웹 애플리케이션 로그 정리 엑셀 시트 1과 같은 순서다. 시트 3의 기준 요청도 같은 순서다'),
        ('구간', '그 요청의 단계 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이. '
               '구간 제목은 시작 로그 → 끝 로그이고, 로그마다 「단계 이름 - 그 로그를 남기는 코드 위치(자바 파일 이름.메서드 줄 번호) - 서버가 그 로그를 남긴 시각」을 두었다. '
               '줄 번호는 실행06의 서버에 배포한 코드의 줄 번호다. '
               '웹 애플리케이션 로그 정리 엑셀 시트 3의 구간과 같다'),
        ('잠금요구·잠금획득·잠금해제 로그로 끝나는 구간', '잠금요구 로그로 끝나는 구간은 요청수신 로그부터 그 요청이 상품의 잠금을 요구하기까지다. '
                                         '수락 요청은 이 구간에 가격 제안의 상품 ID 조회와 그 조회의 COMMIT이 남고, 결제 요청은 p6spy 기록이 남지 않는다. '
                                         '잠금획득 로그로 끝나는 구간은 잠금을 요구한 뒤 잠금을 획득하기까지이고, 다른 요청이 같은 상품의 잠금을 가지고 있으면 이 구간에서 대기한다. '
                                         '잠금해제 로그로 끝나는 구간은 커밋완료 로그나 롤백완료 로그부터 잠금을 해제하기 직전까지다. '
                                         '뒤의 두 구간에는 그 요청의 p6spy 기록이 남지 않는다'),
        ('구간 안의 기록', '그 요청을 처리한 서버 스레드의 p6spy 기록 가운데, 서버 로그 파일에서 구간의 시작 로그 줄과 끝 로그 줄 사이에 있는 기록. '
                     '로깅 설계 문서 「1.1 애플리케이션 로그와 p6spy 기록」의 방법이다'),
        ('chatservice.log 줄 번호', '서버 로그 파일(chatservice.log)에서 그 p6spy 기록이 시작되는 줄 번호'),
        ('p6spy 기록 시각', '서버 로그 줄 맨 앞의 시각(1/1,000초까지). p6spy가 그 기록을 남긴 시각이며, 그 SQL·커밋·롤백의 실행이 끝난 뒤에 남는다'),
        ('SQL 실행에 걸린 시간', 'p6spy 기록의 「took」 값. 단위는 밀리초(ms)다'),
        ('p6spy 기록 구분', 'p6spy 기록의 구분을 로그에 남은 그대로 두었다. statement는 SQL 실행, commit은 커밋, rollback은 롤백이다'),
        ('DB 연결 번호', 'p6spy 기록의 「connection」 값. 서버가 그 SQL을 보낸 DB 연결의 번호다'),
        ('SQL 이름(수락 요청)', '작업명세 04 「2.1 요청 하나에서 로그가 남는 순서」의 「직전에 실행되는 SQL」 열의 이름. '
                                 '커밋전 구간의 SQL은 SQL 문장이 수량판단 구간의 상품의 예약 조회와 같은 것이 있어, SQL 문장이 아니라 구간으로 이름(대화 상태 이벤트를 만들기 위한 조회)을 붙였다. '
                                 '잠금요구 구간의 「가격 제안의 상품 ID 조회」는 수락 요청이 잠금을 요구하기 전에 가격 제안 ID로 상품 ID만 조회하는 SQL이다. '
                                 '작업명세 04에 없는 SQL이어서 실행05 스크립트에서 붙인 이름이고, 수락 트랜잭션 밖에서 실행되어 바로 뒤에 COMMIT이 한 건 남는다'),
        ('SQL 이름(결제 요청)', '작업명세 05 「2.1 요청 하나에서 로그가 남는 순서」의 「앞 로그부터 이 로그까지 p6spy에 남는 SQL」 열의 이름. '
                                 '커밋전 구간의 대화마다 예약 조회는 SQL 문장이 구매가능수량판단 구간의 상품의 예약 조회와 같고, 요청응답 구간의 상품 조회는 남은수량판단 구간의 상품 조회와 '
                                 '같은 상품 테이블 조회여서, SQL 문장과 그 기록이 든 구간으로 함께 이름을 붙였다. '
                                 '요청응답 구간은 잠금해제 로그부터 요청응답 로그까지이고, 커밋된 결제 요청의 응답 본문을 만드는 조회가 이 구간에 남는다. '
                                 '거절된 결제 요청은 수량을 판단한 구간까지의 SQL과 롤백완료 구간의 ROLLBACK만 남는다'),
        ('바인드 값을 넣은 SQL', 'p6spy 기록에서 값 자리에 실제 값을 넣은 SQL. 커밋·롤백 기록에는 SQL 문장이 없어 「-」'),
    ])
    return row_of_line


# ---------------------------------------------------------------------
# 시트 2: 요청별 시간
# ---------------------------------------------------------------------
def build_sheet_times(workbook, requests, products):
    """2_요청별시간 시트를 쓰고, 요청 ID → 잠금 로그 단계별 건수 사전을 돌려준다.
    두 표 모두 상품 ID 목록(products)의 순서로 상품을 두고, 상품 안에서는 서버가 요청을 끝낸 순서로 요청을 둔다."""
    sheet = workbook.create_sheet('2_요청별시간')
    # 표 1의 열. 요청이 처리되는 순서로 둔다. 상품 ID는 구분 줄에 둔다.
    lock_headers = ['JMeter 헤더 로그용 요청 ID', '구매자',
                    '잠금요구 로그 시각', '잠금획득 로그 시각', '잠금해제 로그 시각',
                    '잠금요구 로그부터 잠금획득 로그까지의 시간', '잠금획득 로그부터 잠금해제 로그까지의 시간',
                    '커밋 기록 시각', '롤백 기록 시각']
    # 표 2의 열. 표 1에 두지 않은 값이다.
    other_headers = ['JMeter 헤더 로그용 요청 ID', '구매자', '상품 ID', '첫 SQL 기록 시각',
                     '첫 SQL 기록부터 커밋 기록까지의 시간', '첫 SQL 기록부터 롤백 기록까지의 시간',
                     '인증 성공 시각', '첫 SQL 시작 시각', 'DB 연결 대기',
                     '커밋 전 대화마다 예약 조회 실행 횟수', '대화마다 예약 조회 전체에 걸린 시간(첫 조회부터 마지막 조회까지, ms)',
                     '대화마다 예약 조회의 SQL 실행 시간 합계(ms)',
                     '상품 남은 수량 UPDATE 완료 시각', '상품 남은 수량 UPDATE의 SQL 실행 시간(ms)', '상품 UPDATE로 DB에 저장한 남은 수량(개)']
    position = {product_id: index for index, product_id in enumerate(products)}
    ordered = sorted(requests, key=lambda r: (position.get(r['product_id'], len(products)), r['product_id']))   # 안정 정렬이므로 상품 안에서는 끝낸 순서가 유지된다
    lock_counts = {}
    lock_rows, other_rows = [], []
    for request in ordered:
        own = request['own']
        # 잠금 시각 로그: 요청마다 잠금요구, 잠금획득, 잠금해제가 한 건씩 남는다. 여러 건이면 처음 남은 로그를 쓴다.
        locks = lock_logs(request)
        lock_counts[request['id']] = {stage: len(locks[stage]) for stage in LOCK_STAGES}
        asked, acquired, released = (locks[stage][0] if locks[stage] else None for stage in LOCK_STAGES)
        # 수락·결제 트랜잭션의 SQL은 잠금획득 로그 뒤에 남는다. 수락 요청이 잠금을 요구하기 전에 실행한 가격 제안의 상품 ID 조회와
        # 그 조회의 commit 기록은 트랜잭션 밖의 기록이므로 첫 SQL로 보지 않는다.
        in_transaction = [r for r in own if r['line'] > acquired['line']] if acquired else own
        first = in_transaction[0] if in_transaction else None
        # 수락·결제 트랜잭션의 커밋·롤백 기록: 커밋완료·롤백완료·확정여부미확인으로 끝나는 구간의 기록이다.
        # 결제 요청은 요청응답 구간에도 응답 본문을 조회한 읽기 전용 트랜잭션의 commit 기록이 남으므로, 그 기록은 쓰지 않는다.
        end = next((r for i in request['intervals'] if i['end']['test']['stage'] in END_STAGES
                    for r in i['records'] if r['category'] in ('commit', 'rollback')), None)
        first_start = first['time'] - timedelta(milliseconds=first['took']) if first else None
        auth = request['auth']['server_time'] if request['auth'] else None
        repeated = repeated_records(request)
        # 상품 UPDATE 기록: 결제 요청이 커밋할 때 상품의 남은 수량을 DB에 쓰는 SQL이다. 수락 요청에는 없다.
        product_update = next((r for r in own if r.get('name') == PRODUCT_UPDATE), None)
        saved_remaining = REMAINING_IN_UPDATE.search(product_update['sql']) if product_update else None
        # 끝 기록의 p6spy 기록 구분이 commit이면 커밋 쪽 열에, rollback이면 롤백 쪽 열에 값을 두고 다른 쪽 칸은 「-」로 둔다.
        committed = bool(end) and end['category'] == 'commit'
        rolled_back = bool(end) and end['category'] == 'rollback'
        from_first = ms_between(first['time'], end['time']) if first and end else '-'
        # 잠금을 기다린 시간과 잠금을 가진 시간은 잠금 시각 로그의 nanoTime 차이로 계산한다.
        waited = ms_between_nano(asked['test']['nano'], acquired['test']['nano']) if asked and acquired else None
        held = ms_between_nano(acquired['test']['nano'], released['test']['nano']) if acquired and released else None
        lock_rows.append((request['product_id'], [
            request['id'], buyer_label(request),
            time_us(asked['test']['time']) if asked else '-',
            time_us(acquired['test']['time']) if acquired else '-',
            time_us(released['test']['time']) if released else '-',
            '-' if waited is None else waited, '-' if held is None else held,
            time_ms(end['time']) if committed else '-', time_ms(end['time']) if rolled_back else '-',
        ]))
        # DB 연결 대기(추정): 요청은 잠금을 획득한 뒤에 트랜잭션을 시작하므로, 잠금획득 로그의 서버 시각부터 첫 SQL이 시작되기까지로 본다.
        acquired_at = acquired['server_time'] if acquired else None
        other_rows.append([
            request['id'], buyer_label(request), request['product_id'],
            time_ms(first['time']) if first else '-',
            from_first if committed else '-', from_first if rolled_back else '-',
            time_ms(auth), time_ms(first_start), ms_between(acquired_at, first_start) if acquired_at and first_start else '-',
            len(repeated), ms_between(repeated[0]['time'], repeated[-1]['time']) if repeated else '-',
            sum(r['took'] for r in repeated) if repeated else '-',
            time_ms(product_update['time']) if product_update else '-',
            product_update['took'] if product_update else '-',
            saved_remaining.group(1) if saved_remaining else '-',
        ])

    # 표 1: 요청별 잠금 시간. 상품이 바뀔 때마다 구분 줄을 둔다.
    put_table_title(sheet, 1, '요청별 잠금 시간: 요청마다 상품의 잠금을 획득하기까지 대기한 시간과 잠금을 가진 시간', len(lock_headers))
    put_header(sheet, 2, lock_headers)
    row, current = 2, None
    for product_id, values in lock_rows:
        if product_id != current:
            current = product_id
            row += 1
            put(sheet, row, 1, f'상품 ID {product_id}', font=HEADER_FONT, fill=GROUP_FILL, alignment=NO_WRAP, border=CELL_BORDER)
            for col in range(2, len(lock_headers) + 1):
                put(sheet, row, col, None, fill=GROUP_FILL, border=CELL_BORDER)
        row += 1
        put_values(sheet, row, values)

    # 표 2: 요청별 그 밖의 시간
    row += 3
    put_table_title(sheet, row, '요청별 그 밖의 시간: 처리 전체 시간, DB 연결 대기, 대화마다 예약 조회, 상품 UPDATE', len(other_headers))
    row += 1
    put_header(sheet, row, other_headers)
    for values in other_rows:
        row += 1
        put_values(sheet, row, values)
    set_widths(sheet, [28, 34, 18, 18, 18, 22, 22, 22, 16, 12, 22, 22, 14, 14, 14])
    write_notes(sheet, row + 3, [
        ('표 1 요청별 잠금 시간', '요청마다 잠금요구·잠금획득·잠금해제 로그의 시각과 그 요청의 커밋 기록이나 롤백 기록의 시각을 한 행에 두었다. 열은 요청이 처리되는 순서다. '
                          '같은 상품의 요청을 「상품 ID 270161」 같은 구분 줄 아래에 묶었고, 상품 안의 행은 서버가 요청을 끝낸 순서다. '
                          '상품은 수락 요청 데이터 파일, 결제 요청 데이터 파일의 순서로 두었다. '
                          '서버는 가격 제안 수락과 결제를 상품마다 하나인 잠금 객체의 synchronized 블록 안에서 처리하고, 블록에 들어간 뒤 트랜잭션을 시작해 커밋이나 롤백이 끝난 뒤에 블록을 나간다. '
                          '상품마다 잠금이 따로 있으므로, 잠금 대기는 같은 구분 줄 아래의 요청끼리만 일어난다'),
        ('JMeter 헤더 로그용 요청 ID·구매자', REQUEST_ID_NOTE + '. 구매자는 수락 요청이 가격 제안을 수락받는 수락용 구매 희망자, 결제 요청이 결제하는 결제용 구매자와 그 회원 ID다'),
        ('잠금요구 로그 시각', '그 요청의 잠금요구 로그 메시지 맨 앞의 서버 시각(1/1,000,000초까지). 요청이 상품의 잠금 객체로 synchronized 블록에 들어가기 바로 앞에서 남긴 로그다. '
                        '다른 요청이 같은 상품의 잠금을 가지고 있으면 이 로그를 남긴 뒤 블록 앞에서 대기한다'),
        ('잠금획득 로그 시각', '그 요청의 잠금획득 로그 메시지 맨 앞의 서버 시각(1/1,000,000초까지). 요청이 블록에 들어온 직후, 트랜잭션을 시작하기 전에 남긴 로그다'),
        ('잠금해제 로그 시각', '그 요청의 잠금해제 로그 메시지 맨 앞의 서버 시각(1/1,000,000초까지). 커밋이나 롤백이 끝난 뒤 블록을 나가기 직전에 남긴 로그다. '
                        '블록 안에서 남기므로, 다음에 잠금을 획득하는 요청의 잠금획득 로그는 이 로그보다 뒤에 남는다'),
        ('잠금요구 로그부터 잠금획득 로그까지의 시간', '잠금획득 로그의 nanoTime − 잠금요구 로그의 nanoTime을 밀리초(ms)로 바꾼 값이고, 소수 셋째 자리까지 두었다. 그 요청이 상품의 잠금을 대기한 시간이다. '
                                    'nanoTime은 서버 프로세스의 모노토닉 클럭 값(나노초)이고, 같은 서버 프로세스가 기록한 두 줄의 nanoTime 차이가 두 사건 사이의 경과 시간이다'),
        ('잠금획득 로그부터 잠금해제 로그까지의 시간', '잠금해제 로그의 nanoTime − 잠금획득 로그의 nanoTime을 밀리초(ms)로 바꾼 값이고, 소수 셋째 자리까지 두었다. 그 요청이 상품의 잠금을 가지고 있던 시간이고, '
                                    '트랜잭션의 시작부터 커밋이나 롤백까지가 이 시간 안에 들어 있다'),
        ('커밋 기록 시각·롤백 기록 시각', '그 요청의 p6spy 기록 가운데 커밋완료(또는 롤백완료, 확정여부미확인) 구간에 남은, p6spy 기록 구분이 commit이나 rollback인 기록의 시각(1/1,000초까지). '
                        'p6spy 기록 구분이 commit이면 「커밋 기록 시각」 칸에, rollback이면 「롤백 기록 시각」 칸에 두고 다른 쪽 칸은 「-」로 두었다. '
                        '수락 요청의 잠금요구 구간에 남은 가격 제안의 상품 ID 조회의 commit 기록과 결제 요청의 요청응답 구간에 남은 응답 조회 트랜잭션의 commit 기록은 쓰지 않았다'),
        ('표 2 요청별 그 밖의 시간', '표 1에 두지 않은 값을 요청마다 한 행에 두었다. 행은 표 1과 같은 순서다'),
        ('상품 ID', '그 요청의 상품 ID. 수락 요청 데이터 파일과 결제 요청 데이터 파일의 값이다'),
        ('첫 SQL 기록 시각', '그 요청의 p6spy 기록 가운데 잠금획득 로그 뒤에 처음 남은 기록의 시각. 수락·결제 트랜잭션의 첫 SQL이다. '
                       '수락 요청이 잠금을 요구하기 전에 실행한 가격 제안의 상품 ID 조회는 트랜잭션 밖의 SQL이어서 첫 SQL로 보지 않았다'),
        ('첫 SQL 기록부터 커밋 기록까지의 시간·첫 SQL 기록부터 롤백 기록까지의 시간', '커밋된 요청은 커밋 기록 시각 − 첫 SQL 기록 시각을 「첫 SQL 기록부터 커밋 기록까지의 시간」 칸에, 롤백된 요청은 롤백 기록 시각 − 첫 SQL 기록 시각을 「첫 SQL 기록부터 롤백 기록까지의 시간」 칸에 두고 다른 쪽 칸은 「-」로 두었다. 단위는 밀리초(ms)다. 첫 SQL 기록 시각은 그 SQL의 실행이 끝난 뒤의 시각이므로 첫 SQL의 실행에 걸린 시간은 들어 있지 않다. 결제 요청의 첫 SQL은 상품 조회이고, 수락 요청의 첫 SQL은 가격 제안 조회다'),
        ('인증 성공 시각', '같은 서버 스레드에서 요청수신 로그 뒤에 처음 남은 「JWT 인증 성공」 로그의 서버 시각'),
        ('첫 SQL 시작 시각', '첫 SQL 기록 시각 − 그 기록의 SQL 실행에 걸린 시간'),
        ('DB 연결 대기', '첫 SQL 시작 시각 − 잠금획득 로그의 서버 시각(서버 로그 줄 맨 앞의 시각, 1/1,000초까지). 단위는 밀리초(ms)다. '
                     '요청은 잠금을 획득한 뒤에 트랜잭션을 시작하므로, 잠금획득 로그부터 첫 SQL이 시작되기까지를 DB 커넥션 획득 대기 시간으로 추정했다. '
                     '추정한 값이며, 대기 시간을 직접 기록한 값이 아니다'),
        ('커밋 전 대화마다 예약 조회 실행 횟수', '커밋전 구간에 남은 예약 조회 가운데, 대화 상태 이벤트를 만들려고 대화마다 반복하는 조회(상품 ID와 예약 상태로 조회한 기록)의 수. '
                         '수락 요청은 예약저장처리완료 로그부터 커밋전 로그 사이의 「대화 상태 이벤트를 만들기 위한 조회」 가운데 예약 조회 기록이고(작업명세 04 「1.1」), '
                         '결제 요청은 차감처리완료 로그부터 커밋전 로그 사이의 「대화마다 예약 조회」 기록이다(작업명세 05 「2.1」)'),
        ('대화마다 예약 조회 전체에 걸린 시간(첫 조회부터 마지막 조회까지, ms)', '위 예약 조회 기록 가운데 마지막 기록의 시각 − 첫 기록의 시각. 단위는 밀리초(ms)다'),
        ('대화마다 예약 조회의 SQL 실행 시간 합계(ms)', '위 예약 조회 기록마다의 SQL 실행에 걸린 시간을 더한 값. 단위는 밀리초(ms)다'),
        ('상품 남은 수량 UPDATE 완료 시각', '결제 요청의 커밋완료 구간에 남은 상품 UPDATE 기록의 시각(1/1,000초까지). p6spy가 그 SQL의 실행을 마친 뒤 기록을 남긴 시각이다. '
                           '수락 요청은 상품을 고치지 않고, 거절된 결제 요청은 상품 UPDATE 기록이 남지 않으므로 「-」'),
        ('상품 남은 수량 UPDATE의 SQL 실행 시간(ms)', '그 상품 UPDATE 기록의 「took」 값. 단위는 밀리초(ms)다. 다른 요청이 같은 상품 행을 먼저 고치고 아직 커밋하지 않았으면, '
                                     '그 커밋을 대기한 시간이 이 값에 남는다고 추론한다(작업명세 05 「2.1 요청 하나에서 로그가 남는 순서」)'),
        ('상품 UPDATE로 DB에 저장한 남은 수량(개)', '그 상품 UPDATE 기록의 바인드 값을 넣은 SQL에 들어 있는 REMAINING_QUANTITY 값. 그 요청이 DB에 쓴 상품의 남은 수량이다'),
    ])
    return lock_counts


# ---------------------------------------------------------------------
# 시트 3: 구간별 다른 요청 SQL
# ---------------------------------------------------------------------
def build_sheet_others(workbook, requests, row_of_line):
    sheet = workbook.create_sheet('3_구간별다른요청SQL')
    sheet.sheet_properties.outlinePr.summaryBelow = False
    headers = ['구간 안 순번', '다른 요청의 JMeter 헤더 로그용 요청 ID', '구매자'] + SQL_HEADERS
    width = len(headers)
    request_of = {r['id']: r for r in requests}
    all_records = sorted((record for request in requests for record in request['own']), key=lambda r: r['line'])
    all_lines = [r['line'] for r in all_records]
    row, total = 1, 0
    for base in requests:
        title_row = row
        put_request_title(sheet, row, '기준 요청: ' + request_title(base), width)
        row += 1
        for interval in base['intervals']:
            low, high = interval['start']['line'], interval['end']['line']
            put_table_title(sheet, row, interval_title(base['type'], interval), width)
            row += 1
            put_header(sheet, row, headers)
            candidates = all_records[bisect.bisect_right(all_lines, low):bisect.bisect_left(all_lines, high)]
            inside = [r for r in candidates if r['request'] != base['id']]
            if not inside:
                row += 1
                put_values(sheet, row, ['-'] * (width - 1) + ['이 구간에 남은 다른 요청의 p6spy 기록 없음'], no_wrap_last=True)
            for number, record in enumerate(inside, start=1):
                row += 1
                put_values(sheet, row, [number, record['request'], buyer_label(request_of[record['request']])] + sql_values(record),
                           no_wrap_last=True)
                link = sheet.cell(row=row, column=4)
                link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'1_요청별SQL'!A{row_of_line[record['line']]}")
                link.font = LINK_FONT
            total += len(inside)
            row += 2
        group_rows(sheet, title_row + 1, row - 1)
    set_widths(sheet, [10, 36, 34, 22, 14, 12, 11, 10, 34, 120])
    write_notes(sheet, row, [
        ('기준 요청 제목 줄', '구간을 나누는 기준이 되는 요청. 시트 1의 요청 제목 줄과 같다'),
        ('구간', '기준 요청의 단계 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이. 시트 1의 구간과 같다'),
        ('구간에 넣은 기록', '다른 요청(기준 요청이 아닌 가격 제안 수락 요청과 등록 가격 결제 요청, 다른 상품의 요청 포함)의 p6spy 기록 가운데, 서버 로그 파일에서 '
                    '기준 요청의 구간 시작 로그 줄과 끝 로그 줄 사이에 있는 기록. 시각이 아니라 서버 로그 파일의 줄 순서로 정했다. '
                    '바인드 값을 넣은 SQL의 상품 ID로 기준 요청과 같은 상품의 요청인지 확인한다'),
        ('구간 안 순번', '구간 안의 다른 요청 기록을 서버 로그 파일의 줄 순서로 매긴 번호'),
        ('다른 요청의 JMeter 헤더 로그용 요청 ID·구매자', '그 기록을 남긴 요청의 JMeter 헤더 로그용 요청 ID와 그 요청의 구매자. 수락 요청은 가격 제안을 수락받는 수락용 구매 희망자, 결제 요청은 결제하는 결제용 구매자다'),
        ('chatservice.log 줄 번호', '서버 로그 파일(chatservice.log)에서 그 기록이 시작되는 줄 번호. 누르면 시트 1에서 그 기록이 있는 행으로 이동한다'),
        ('시각·SQL 실행에 걸린 시간·구분·연결 번호·바인드 값을 넣은 SQL', '시트 1과 같다'),
        ('SQL 이름', '그 기록을 남긴 요청에서 그 기록이 든 구간으로 붙인 이름. 시트 1과 같다'),
    ])
    return total


def main():
    parser = argparse.ArgumentParser(description='p6spy 기록 CSV와 웹 애플리케이션 로그 CSV를 실행07의 수락·결제 요청 확인용 엑셀 파일로 정리한다.')
    parser.add_argument('--p6spy', required=True, help='DB로그_1_p6spy기록_CSV추출 스크립트가 만든 p6spy 기록 CSV')
    parser.add_argument('--web-csv', required=True, help='웹애플리케이션로그_1_CSV추출 스크립트가 만든 웹 애플리케이션 로그 CSV')
    parser.add_argument('--run-id', required=True, help='정리할 측정 실행의 실행 ID. 예) run07-20261214-150000')
    parser.add_argument('--accept-data', required=True, help='준비 계획이 만든 수락 요청 데이터 파일. 예) 실행07_run07_수락요청데이터.csv')
    parser.add_argument('--pay-data', required=True, help='준비 계획이 만든 결제 요청 데이터 파일. 예) 실행07_run07_결제요청데이터.csv')
    parser.add_argument('--output', required=True, help='만들 엑셀 파일. 같은 이름의 파일이 있으면 중단한다')
    args = parser.parse_args()

    output = Path(args.output)
    if output.exists():
        sys.exit(f'출력 파일이 이미 있습니다. 다른 이름을 지정하세요: {output}')

    p6spy = read_p6spy(Path(args.p6spy))
    web = read_web(Path(args.web_csv), args.run_id)
    prepare, products = read_prepare(Path(args.accept_data), Path(args.pay_data))
    requests = group_requests(p6spy, web, prepare)
    if not requests:
        sys.exit(f'실행 ID {args.run_id}의 요청 로그가 없습니다.')

    workbook = Workbook()
    row_of_line = build_sheet_sql(workbook, requests)
    lock_counts = build_sheet_times(workbook, requests, products)
    total = build_sheet_others(workbook, requests, row_of_line)
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)

    unnamed = sum(1 for request in requests for r in request['own'] if r.get('name', '-') == '-')
    accept_count = sum(1 for r in requests if r['type'] == ACCEPT)
    print(f'실행 ID {args.run_id}의 요청: {len(requests)}건(가격 제안 수락 요청 {accept_count}건, 등록 가격 결제 요청 {len(requests) - accept_count}건)')
    sent = {r['id'] for r in requests}
    unsent = sorted(request_id for request_id in prepare if request_id not in sent)
    print(f'요청 데이터 파일에 있지만 서버 로그에 없는 요청: {len(unsent)}건' + (f" ({', '.join(unsent)})" if unsent else ''))
    unknown_ids = sorted({r['test']['request'] for r in web if r['test'] and r['test']['request'] not in prepare
                          and r['test']['stage'] != '자원사용량'})
    print(f'서버 로그에 있지만 요청 데이터 파일에 없는 요청: {len(unknown_ids)}건' + (f" ({', '.join(unknown_ids)})" if unknown_ids else ''))
    for request in requests:
        parts = [f"{i['end']['test']['stage']} {len(i['records'])}" for i in request['intervals']]
        print(f"  {request['id']} (상품 {request['product_id']}, {buyer_label(request)}, {request['thread']}): p6spy 기록 {len(request['own'])}건 "
              f"[구간별 {', '.join(parts)}], 대화마다 예약 조회 {len(repeated_records(request))}건")
    print(f'요청 {len(requests)}건의 p6spy 기록 합계: {sum(len(r["own"]) for r in requests)}건')
    one_each = [request_id for request_id, counts in lock_counts.items() if all(counts[stage] == 1 for stage in LOCK_STAGES)]
    not_one = [f"{request_id}({', '.join(f'{stage} {counts[stage]}건' for stage in LOCK_STAGES)})"
               for request_id, counts in lock_counts.items() if request_id not in one_each]
    print(f'잠금요구·잠금획득·잠금해제 로그가 한 건씩 남은 요청: {len(one_each)}건')
    if not_one:
        print(f"잠금요구·잠금획득·잠금해제 로그가 한 건씩이 아닌 요청: {', '.join(not_one)}")
    missing_nano = [r['id'] for r in requests if any(log['test']['nano'] is None for log in r['logs'] if log['test']['stage'] in LOCK_STAGES)]
    if missing_nano:
        print(f"주의: 잠금 로그에 nanoTime이 없어 잠금 시간을 계산하지 못한 요청: {', '.join(missing_nano)}")
    # 한 요청이 잠금을 가지고 있는 동안(잠금획득 로그부터 잠금해제 로그까지, 서버 로그의 줄 순서) 같은 상품의 다른 요청의 잠금획득 로그가 남았는지 확인한다.
    # 상품마다 잠금이 따로 있으므로 다른 상품의 요청은 비교하지 않는다.
    holds = []
    for request in requests:
        locks = lock_logs(request)
        if locks['잠금획득'] and locks['잠금해제']:
            holds.append((request['id'], request['product_id'], locks['잠금획득'][0]['line'], locks['잠금해제'][0]['line']))
    overlapped = sorted({request_id for request_id, product_id, low, high in holds
                         for other_id, other_product, other_low, _ in holds
                         if other_id != request_id and other_product == product_id and low < other_low < high})
    print(f'잠금획득 로그부터 잠금해제 로그 사이에 같은 상품의 다른 요청의 잠금획득 로그가 남은 요청: {len(overlapped)}건'
          + (f" ({', '.join(overlapped)})" if overlapped else ''))
    for_update = sum(1 for request in requests for r in request['own']
                     if r['category'] == 'statement' and r['sql'].lower().rstrip().rstrip(';').rstrip().endswith('for update'))
    print(f'SQL 끝에 for update가 붙은 p6spy 기록: {for_update}건')
    if unnamed:
        print(f'SQL 이름을 정하지 못한 기록: {unnamed}건(「-」로 둠)')
    print(f'시트 3에 넣은 다른 요청의 p6spy 기록: {total}행')
    print(f'저장한 파일: {output}')


if __name__ == '__main__':
    main()
