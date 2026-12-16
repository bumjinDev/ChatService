"""
웹애플리케이션로그_1_CSV추출 스크립트가 만든 웹 애플리케이션 로그 CSV를 읽어, 실행07(서버 기본 처리 성능 측정)의
가격 제안 수락 요청과 등록 가격 결제 요청을 확인할 수 있게 엑셀 파일 하나로 정리한다.
실행05의 웹애플리케이션로그_2_엑셀정리.py를 가져와 실행06에 맞춰 고쳤다.
실행07 복제본은 실행06의 같은 스크립트에서 동작을 바꾸지 않고, 설명 문구의 실행 이름과 명령행 인자 도움말의 예시, 실행 방법 파일 이름만 실행07에 맞춰 고쳤다.

실행05와 다른 점
  - 서버 로그의 모든 테스트 로그 줄 끝에 nanoTime 항목이 있다. 서버 프로세스의 모노토닉 클럭 값이고,
    같은 서버 프로세스가 기록한 두 줄의 nanoTime 차이가 두 사건 사이의 경과 시간이다.
    시트 1의 로그 표마다 마지막 열에 nanoTime을 두고, 시트 3의 구간 제목에 두 로그의 nanoTime 차이를 ms로 둔다.
  - 서버 자원 사용량 로그(단계=자원사용량, 요청ID=-)가 1초 간격으로 남는다. 요청에 속하지 않는 로그이므로
    시트 4에 로그 원문을, 시트 5에 1초 한 행으로 정리한 값을 둔다.
  - 실행06은 요청을 여러 상품에 나누어 보낸다. 시트 2의 기대 값 계산은 상품별로 한다.
  - 실행06의 측정 계획은 종료후확인.log, 요청전_기준값.json, 검증요청_결과.csv를 만들지 않는다.
    기대 값은 준비 계획이 만든 상품·수락 요청 데이터·결제 요청 데이터 파일과 종료 후 DB 조회 CSV(가격 제안, 잔액 변동)에서 가져온다.
    종료후확인.log에서 가져오던 요청별종료후확인 표와 전체종료후확인 표는 두지 않는다.

시트 구성
  1_요청별로그              : 요청마다, 로그 종류마다 표 하나를 둔다. 표의 열은 공통 로그 포맷 순서대로 시각, 테스트명, 기능명,
                              파일명, 메소드명, 실행ID, 요청ID, 단계와 그 로그 종류의 항목, 마지막에 nanoTime이다. 값은 로그에 남은 글자 그대로다.
                              그 아래에 같은 요청 스레드에 남은 단계 로그가 아닌 서버 로그를 표 하나로 둔다.
  2_단계별기댓값과실제값    : 상품마다, 맨 위에 기대 값 계산 표와 합계 표를 둔다. 기대 값은 그 상품의 요청을 커밋 순서대로 하나씩 차례로
                              처리(순차 처리)했다면 나와야 하는 값이다. 그 아래에 요청마다 로그 종류별 표를 두고, 행에 기대 값·실제 값·문제 여부를 둔다.
  3_구간별다른요청로그      : 기준 요청의 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이를 구간으로 본다.
                              구간마다 그 사이에 남은 다른 요청(수락 요청과 결제 요청 모두)의 단계 로그를 시각 순서대로 표 하나에 둔다.
  4_서버자원사용량원본      : 서버 자원 사용량 로그를 CSV의 열 그대로 한 건에 한 행씩 둔다.
  5_서버자원사용량          : 서버 자원 사용량 로그를 한 건에 한 행씩, 시각·실행ID·일곱 항목·nanoTime 열로 둔다.
각 시트 아래에는 열마다 무슨 데이터인지 설명한 열 설명 표를 둔다.
입력 파일은 읽기만 한다. 출력 파일이 이미 있으면 덮어쓰지 않고 중단한다.
실행 방법은 같은 폴더의 003_세부작업04_실행07_서버기본처리성능측정_웹애플리케이션로그_2_엑셀정리_실행방법_2026-12-14.txt를 참고한다.
"""
import argparse
import bisect
import csv
import math
import re
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

# 이번 테스트에서 추가한 로그(공통 로그 형식)의 메시지.
# 2026-12-04T21:17:14.157056+09:00 - 서버 기본 처리 성능 측정 - 결제 - OrderService.java - placeOrder
#   | 실행ID=pre06-20261204-211700 요청ID=pay-00001 단계=잠금요구 | 상품ID=270165 구매자ID=pre06_paybuyer001 nanoTime=4877100019667170
TEST_LOG = re.compile(
    r'^(?P<time>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2}) - (?P<test>.*?) - (?P<feature>.*?) - '
    r'(?P<file>\S+) - (?P<method>.*?) \| 실행ID=(?P<run>\S+) 요청ID=(?P<request>\S+) 단계=(?P<stage>\S+)'
    r'(?: \| (?P<items>.*))?$'
)
# 항목은 「이름=값」이고, 값에는 공백이 들어갈 수 있다(실패사유 등). 그래서 공백으로 나누지 않고,
# 다음 「이름=」이 시작하는 곳에서 나눈다.
ITEM_START = re.compile(r'(?:^|(?<=\s))([^\s=|]+)=')
# 모든 테스트 로그 줄의 마지막 항목. 서버 프로세스의 모노토닉 클럭 값(나노초)이다.
NANO = 'nanoTime'

# 단계 로그가 아닌 서버 로그의 기능 구분. 메시지의 앞부분으로 정하며, 위에서부터 차례로 확인한다.
EXISTING_KINDS = [
    ('JWTAuthenticationFilter - 요청 처리 시작', '인증 필터 처리 시작'),
    ('HTTP Method:', '요청 메서드와 URL'),
    ('JWT 인증 성공: 사용자 ID', '인증 성공(사용자 ID)'),
    ('JWT 인증 성공: 사용자 이름', '인증 성공(사용자 이름)'),
    ('[가격 제안 응답]', '가격 제안 응답'),
    ('[예약 걸기]', '예약 걸기'),
    ('[대화 생성]', '대화 생성'),
    ('[구매 차감]', '구매 차감'),
    ('[재고 차감]', '재고 차감'),
    ('[결제 성공]', '결제 성공'),
    ('[실시간 전달]', '실시간 전달'),
    ('[업무 오류]', '업무 오류'),
]

# 요청의 종류. 수락 요청 데이터 파일에 있는 요청 ID는 수락 요청, 결제 요청 데이터 파일에 있는 요청 ID는 결제 요청이다.
ACCEPT = 'accept'      # 판매자가 수락용 구매 희망자의 가격 제안을 수락하는 요청
BUY = 'buy'            # 결제용 구매자가 등록 가격으로 결제하는 요청
# 준비 계획의 준비 결과 파일에 쓰인 역할 이름 그대로다.
ROLE_OF = {ACCEPT: '수락용 구매 희망자', BUY: '결제용 구매자'}
REQUEST_NAME = {ACCEPT: '가격 제안 수락 요청', BUY: '등록 가격 결제 요청'}
# 수락시작 로그의 제안상태 기대 값. 측정 전에 DB를 조회하지 않아 수락 전 상태를 담은 파일이 없으므로,
# 준비 계획이 새로 등록한 가격 제안의 상태로 고정한다.
OFFER_STATUS_BEFORE_ACCEPT = 'PENDING'
# 결제 요청의 요청 수량. 측정 계획의 결제 요청 본문은 「"quantity":1」로 고정되어 있다.
PURCHASE_QUANTITY = 1

# 요청 하나에서 서버 로그에 단계 로그가 남는 순서.
STAGE_ORDER = {
    ACCEPT: ['요청수신', '잠금요구', '잠금획득', '수락시작', '수량판단', '예약저장처리완료', '커밋전', '커밋완료', '롤백완료', '확정여부미확인',
             '잠금해제', '요청응답'],
    BUY: ['요청수신', '잠금요구', '잠금획득', '결제시작', '남은수량판단', '구매가능수량판단', '잔액판단', '주문저장처리완료', '차감처리완료', '커밋전',
          '커밋완료', '롤백완료', '확정여부미확인', '잠금해제', '요청응답'],
}
LOCK_STAGES = ['잠금요구', '잠금획득', '잠금해제']
START_STAGE = {ACCEPT: '수락시작', BUY: '결제시작'}
END_STAGES = ['커밋완료', '롤백완료', '확정여부미확인']
RESERVATION_SHORTAGE_CODE = 'RESERVATION_QUANTITY_EXCEEDED'   # 수락: 예약 가능 수량 부족
STOCK_SHORTAGE_CODE = 'INSUFFICIENT_STOCK'                    # 결제: 남은 수량 부족
RESERVED_CODE = 'PRODUCT_RESERVED'                            # 결제: 구매 가능 수량 부족
NOT_ON_SALE_CODE = 'PRODUCT_NOT_ON_SALE'                      # 수락·결제: 판매 종료
JUDGE_KINDS = {ACCEPT: ['수량판단'], BUY: ['남은수량판단', '구매가능수량판단']}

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


# 로그 종류. 커밋완료·롤백완료·확정여부미확인은 한 종류로 본다.
END_KIND = '커밋완료·롤백완료·확정여부미확인'
KIND_ORDER = {
    ACCEPT: ['요청수신', '잠금요구', '잠금획득', '수락시작', '수량판단', '예약저장처리완료', '커밋전', END_KIND, '잠금해제', '요청응답'],
    BUY: ['요청수신', '잠금요구', '잠금획득', '결제시작', '남은수량판단', '구매가능수량판단', '잔액판단', '주문저장처리완료', '차감처리완료', '커밋전',
          END_KIND, '잠금해제', '요청응답'],
}

# 로그 종류마다 표에 둘 항목: (로그의 항목 이름, 엑셀의 열 이름). 열 이름은 로그의 항목 이름 그대로 쓴다.
# 「단계」는 항목이 아니라 그 로그의 단계 이름(공통 항목)이다. nanoTime은 모든 로그에 있으므로 여기에 두지 않고 따로 다룬다.
LOG_ITEMS = {
    ACCEPT: {
        '요청수신': [('HTTP메소드', 'HTTP메소드'), ('경로', '경로'), ('스레드', '스레드')],
        '잠금요구': [('상품ID', '상품ID'), ('제안ID', '제안ID')],
        '잠금획득': [('상품ID', '상품ID'), ('제안ID', '제안ID')],
        '잠금해제': [('상품ID', '상품ID'), ('제안ID', '제안ID')],
        '수락시작': [('상품ID', '상품ID'), ('제안ID', '제안ID'), ('대화ID', '대화ID'), ('판매자ID', '판매자ID'),
                 ('구매자ID', '구매자ID'), ('요청수량', '요청수량'), ('제안상태', '제안상태')],
        '수량판단': [('상품ID', '상품ID'), ('제안ID', '제안ID'), ('구매자ID', '구매자ID'), ('요청수량', '요청수량'),
                 ('남은수량', '남은수량'), ('유효예약합계', '유효예약합계'), ('예약가능수량', '예약가능수량'),
                 ('판단기준시각', '판단기준시각'), ('판단결과', '판단결과')],
        '예약저장처리완료': [('예약ID', '예약ID'), ('제안ID', '제안ID'), ('상품ID', '상품ID'), ('구매자ID', '구매자ID'),
                     ('예약수량', '예약수량'), ('예약시각', '예약시각'), ('만료시각', '만료시각')],
        '커밋전': [('제안ID', '제안ID'), ('제안상태', '제안상태'), ('예약ID', '예약ID'), ('예약수량', '예약수량')],
        END_KIND: [('단계', '단계'), ('제안ID', '제안ID'), ('실패사유', '실패사유')],
        '요청응답': [('응답상태', '응답상태'), ('오류코드', '오류코드'), ('소요시간ms', '소요시간ms')],
    },
    BUY: {
        '요청수신': [('HTTP메소드', 'HTTP메소드'), ('경로', '경로'), ('스레드', '스레드')],
        '잠금요구': [('상품ID', '상품ID'), ('구매자ID', '구매자ID')],
        '잠금획득': [('상품ID', '상품ID'), ('구매자ID', '구매자ID')],
        '잠금해제': [('상품ID', '상품ID'), ('구매자ID', '구매자ID')],
        '결제시작': [('상품ID', '상품ID'), ('구매자ID', '구매자ID'), ('요청수량', '요청수량'), ('제안ID', '제안ID')],
        '남은수량판단': [('상품ID', '상품ID'), ('구매자ID', '구매자ID'), ('요청수량', '요청수량'), ('남은수량', '남은수량'),
                   ('판단결과', '판단결과')],
        '구매가능수량판단': [('상품ID', '상품ID'), ('구매자ID', '구매자ID'), ('요청수량', '요청수량'), ('남은수량', '남은수량'),
                     ('유효예약합계', '유효예약합계'), ('구매가능수량', '구매가능수량'), ('판단기준시각', '판단기준시각'),
                     ('판단결과', '판단결과')],
        '잔액판단': [('구매자ID', '구매자ID'), ('결제금액', '결제금액'), ('잔액', '잔액'), ('판단결과', '판단결과')],
        '주문저장처리완료': [('주문ID', '주문ID'), ('상품ID', '상품ID'), ('구매자ID', '구매자ID'), ('주문수량', '주문수량'),
                     ('결제금액', '결제금액')],
        '차감처리완료': [('주문ID', '주문ID'), ('주문수량', '주문수량'), ('차감후남은수량', '차감후남은수량'), ('상품상태', '상품상태')],
        '커밋전': [('주문ID', '주문ID')],
        END_KIND: [('단계', '단계'), ('상품ID', '상품ID'), ('구매자ID', '구매자ID'), ('실패사유', '실패사유')],
        '요청응답': [('응답상태', '응답상태'), ('오류코드', '오류코드'), ('소요시간ms', '소요시간ms')],
    },
}
# 서버 자원 사용량 로그
RESOURCE_STAGE = '자원사용량'
RESOURCE_ITEMS = ['작업스레드최대', '작업스레드현재', '작업스레드사용중', '커넥션전체', '커넥션사용중', '커넥션유휴', '커넥션대기스레드']
# 웹애플리케이션로그_1_CSV추출 스크립트가 만든 CSV의 열. 시트 4에 이 열 그대로 둔다.
CSV_HEADERS = ['원본 줄 번호', '원본 줄 수', '서버 시각', '로그 레벨', '프로세스 번호', '애플리케이션', '서버 스레드', '로그를 남긴 클래스', '메시지']

REQUEST_MAX_ITEMS = max(len(items) for kinds in LOG_ITEMS.values() for items in kinds.values())   # 표 하나에서 가장 많은 항목 수(9)
NO_RECORD = '기록 없음'
# csv 모듈의 칸 길이 한도(기본 131,072자)를 넘는 메시지가 있어도 CSV를 읽을 수 있게 한도를 늘린다.
csv.field_size_limit(2 ** 31 - 1)

TITLE_FONT = Font(bold=True, size=12)
REQUEST_FONT = Font(bold=True, size=12, color='FFFFFF')
REQUEST_FILL = PatternFill('solid', fgColor='305496')
# 시트 2의 상품 제목 줄: 요청 제목 줄(남색)과 구별되게 진한 회색 바탕에 흰 굵은 글씨로 쓴다.
PRODUCT_FILL = PatternFill('solid', fgColor='404040')
TABLE_FONT = Font(bold=True)
TABLE_TITLE_FONT = Font(bold=True, size=11, color='FFFFFF')
TABLE_TITLE_FILL = PatternFill('solid', fgColor='548235')
HEADER_FONT = Font(bold=True)
HEADER_FILL = PatternFill('solid', fgColor='DDEBF7')
PROBLEM_FILL = PatternFill('solid', fgColor='FCE4D6')
LINK_FONT = Font(color='0563C1', underline='single')
WRAP = Alignment(wrap_text=True, vertical='top')
NO_WRAP = Alignment(wrap_text=False, vertical='top')
THIN = Side(style='thin', color='A6A6A6')
CELL_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def items_of(request_type, kind):
    """요청 종류와 로그 종류에 맞는 항목 목록. 목록에 없는 로그 종류이면 빈 목록이다."""
    return LOG_ITEMS[request_type].get(kind, [])


# ---------------------------------------------------------------------
# 입력 파일 읽기
# ---------------------------------------------------------------------
def parse_items(text):
    """「이름=값 이름=값 …」 문자열을 이름 → 값 사전으로 바꾼다. 값의 앞뒤 공백은 지운다."""
    items = {}
    if not text:
        return items
    starts = list(ITEM_START.finditer(text))
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        items[match.group(1)] = text[match.end():end].strip()
    return items


def parse_test_log(text):
    """공통 로그 형식의 한 줄을 읽어 시각, 실행 ID, 요청 ID, 단계, 항목을 돌려준다. 형식이 아니면 None."""
    match = TEST_LOG.match(text)
    if not match:
        return None
    return {
        'time': datetime.fromisoformat(match.group('time')),
        'time_text': match.group('time'),
        'test_name': match.group('test'),
        'feature': match.group('feature'),
        'file': match.group('file'),
        'method': match.group('method'),
        'run': match.group('run'),
        'request': match.group('request'),
        'stage': match.group('stage'),
        'items': parse_items(match.group('items') or ''),
    }


def read_csv_records(csv_path):
    """웹애플리케이션로그_1_CSV추출 스크립트의 CSV를 읽는다. 이번 테스트에서 추가한 로그는 실행 ID, 요청 ID, 단계, 항목을 꺼내 둔다."""
    records = []
    with csv_path.open(encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            message = row['메시지']
            records.append({
                'line': int(row['원본 줄 번호']),
                'server_time': datetime.fromisoformat(row['서버 시각']),
                'thread': row['서버 스레드'],
                'pid': row['프로세스 번호'],
                'message': message,
                'row': [row[header] for header in CSV_HEADERS],
                'test': parse_test_log(message.split('\n', 1)[0]),
            })
    return records


def read_table(path):
    """UTF-8 CSV(BOM이 있어도 된다)를 읽어 행 사전 목록으로 돌려준다."""
    with path.open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def read_prepare(products_path, accept_path, pay_path, db_offers_path, db_balance_path):
    """준비 계획이 만든 상품·수락 요청 데이터·결제 요청 데이터 파일과 종료 후 DB 조회 CSV를 읽어,
    요청 ID → 기대 값 계산에 쓰는 값 사전과, 상품 ID → 상품 정보 사전(상품 파일의 순서)을 돌려준다.

    상품 파일: 상품 ID, 수락 전용·결제 전용 구분, 판매자 ID, 최초 수량, 등록 가격
    수락 요청 데이터 파일: 요청 ID(traceRequestId), 상품 ID, 판매자 ID, 수락용 구매 희망자 ID, 대화 ID, 제안 ID
    결제 요청 데이터 파일: 요청 ID(traceRequestId), 상품 ID, 판매자 ID, 결제용 구매자 ID
    종료 후 DB 가격 제안 CSV: 제안 ID별 제안 수량(수락 요청의 요청수량 기대 값)
    종료 후 DB 잔액 변동 CSV: 결제용 구매자별 충전 기록의 충전 뒤 잔액(잔액판단의 잔액 기대 값)
    """
    products = {}
    for row in read_table(products_path):
        products[row['productId']] = {
            'product_id': row['productId'], 'type_name': row['productTypeName'], 'seq': row['productSeq'],
            'seller_id': row['sellerId'], 'sale_quantity': int(row['quantity']), 'price': int(row['price']),
        }
    offer_quantity = {row['OFFER_ID']: row['QUANTITY'] for row in read_table(db_offers_path)}
    # 회원별로 마지막 충전 기록의 충전 뒤 잔액. 거래 번호(TRANSACTION_ID) 순서로 읽어 뒤의 기록이 앞의 기록을 덮는다.
    charged = {}
    for row in sorted(read_table(db_balance_path), key=lambda r: int(r['TRANSACTION_ID'])):
        if row['TYPE'] == 'CHARGE':
            charged[row['MEMBER_ID']] = row['BALANCE_AFTER']

    by_request = {}
    for row in read_table(accept_path):
        by_request[row['traceRequestId']] = {
            'type': ACCEPT, 'allocation_no': row['allocationNo'], 'product_id': row['productId'],
            'seller_id': row['sellerId'], 'sender_id': row['sellerId'], 'buyer_id': row['offerBuyerId'],
            'conversation_id': row['conversationId'], 'offer_id': row['offerId'],
            'offer_status': OFFER_STATUS_BEFORE_ACCEPT, 'offer_quantity': offer_quantity.get(row['offerId'], ''),
        }
    for row in read_table(pay_path):
        price = products[row['productId']]['price'] if row['productId'] in products else None
        by_request[row['traceRequestId']] = {
            'type': BUY, 'allocation_no': row['allocationNo'], 'product_id': row['productId'],
            'seller_id': row['sellerId'], 'sender_id': row['payBuyerId'], 'buyer_id': row['payBuyerId'],
            'purchase_quantity': str(PURCHASE_QUANTITY),
            'payment_amount': str(PURCHASE_QUANTITY * price) if price is not None else '',
            'balance': charged.get(row['payBuyerId'], ''),
        }
    return by_request, products


# ---------------------------------------------------------------------
# 요청별로 묶기와 계산
# ---------------------------------------------------------------------
def existing_kind(message):
    """단계 로그가 아닌 서버 로그의 기능 구분을 메시지 앞부분으로 정한다. 목록에 없으면 「그 밖의 로그」다."""
    for prefix, kind in EXISTING_KINDS:
        if message.startswith(prefix):
            return kind
    return '그 밖의 로그'


def kind_of(stage):
    """단계 이름을 로그 종류로 바꾼다. 커밋완료·롤백완료·확정여부미확인은 한 종류(END_KIND)다."""
    return END_KIND if stage in END_STAGES else stage


def number_or_none(text):
    return int(text) if text and str(text).lstrip('-').isdigit() else None


def group_requests(records, run_id, prepare):
    """실행 ID가 run_id인 요청 가운데 수락 요청 데이터 파일과 결제 요청 데이터 파일에 있는 요청을 요청 ID별로 묶는다.
    서버 자원 사용량 로그(요청ID=-)는 묶지 않는다.

    요청 하나의 로그는 그 요청의 요청수신 로그를 남긴 서버 스레드에서, 요청수신 로그부터 요청응답 로그까지 남은 로그다.
    서버 스레드는 요청 하나를 끝까지 처리한 뒤 다음 요청을 받으므로, 이 범위의 로그는 모두 그 요청의 로그다.
    """
    by_thread = {}
    for record in records:
        by_thread.setdefault(record['thread'], []).append(record)
    lines_of_thread = {thread: [r['line'] for r in rows] for thread, rows in by_thread.items()}
    own_of = {}
    for record in records:
        test = record['test']
        if test and test['run'] == run_id and test['request'] in prepare:
            own_of.setdefault(test['request'], []).append(record)

    requests = []
    for request_id, own in own_of.items():
        stages = {r['test']['stage']: r for r in own}
        received = stages.get('요청수신')
        thread = received['thread'] if received else own[0]['thread']
        first_line = received['line'] if received else own[0]['line']
        responded = stages.get('요청응답')
        last_line = responded['line'] if responded else own[-1]['line']
        lines = lines_of_thread[thread]
        window = by_thread[thread][bisect.bisect_left(lines, first_line):bisect.bisect_right(lines, last_line)]
        prep = prepare[request_id]
        request_type = prep['type']
        requests.append({
            'id': request_id,
            'type': request_type,
            'product_id': prep['product_id'],
            'seller_id': prep['seller_id'],
            'buyer_id': prep['buyer_id'],
            'sender_id': prep['sender_id'],
            'conversation_id': prep.get('conversation_id', ''),
            'offer_id': prep.get('offer_id', ''),
            'offer_status': prep.get('offer_status', ''),
            'qty': number_or_none(prep.get('offer_quantity' if request_type == ACCEPT else 'purchase_quantity', '')),
            'payment': number_or_none(prep.get('payment_amount', '')),
            'balance': number_or_none(prep.get('balance', '')),
            'thread': thread,
            'records': window,
            'designed': [r for r in window if r['test'] and r['test']['request'] == request_id],
            'stages': stages,
        })
    return requests


def stage_time(request, stage):
    """그 요청의 단계 로그가 남은 서버 시각. 그 단계의 로그가 없으면 None."""
    record = request['stages'].get(stage)
    return record['test']['time'] if record else None


def end_stage(request):
    """트랜잭션이 끝난 뒤 남은 단계(커밋완료, 롤백완료, 확정여부미확인) 가운데 그 요청에 남은 것. 없으면 None."""
    return next((stage for stage in END_STAGES if stage in request['stages']), None)


def item(request, stage, name):
    """그 요청의 단계 로그에서 항목 값을 꺼낸다. 로그나 항목이 없으면 None."""
    record = request['stages'].get(stage)
    if not record:
        return None
    return record['test']['items'].get(name)


def buyer_label(request):
    """구매자 칸의 값. 예) 수락용 구매 희망자 pre06_offerbuyer01, 결제용 구매자 pre06_paybuyer001"""
    return f"{ROLE_OF[request['type']]} {request['buyer_id']}"


def finish(request):
    """서버가 그 요청을 끝낸 시각과 줄 번호. 커밋완료·롤백완료·확정여부미확인 로그가 없으면 요청응답 로그, 그것도 없으면 None."""
    stage = end_stage(request) or '요청응답'
    record = request['stages'].get(stage)
    return (record['test']['time'], record['line']) if record else None


def finish_key(request):
    return (finish(request) is None, finish(request) or (datetime.max, 0))


def calculate(requests, sale_qty, base):
    """상품 하나의 요청(requests)으로 수량을 두 가지로 계산해 요청마다 넣는다. 실행05의 계산과 같다.

    출발 상태(base): 측정 전의 기존 주문(건수 base['order_count'], 수량 base['ordered'])과
      기존 유효 예약(건수 base['reserved_count'], 수량 base['reserved']). 실행07은 상품을 준비 계획에서 새로 등록하므로 모두 0이다.
    기대 값(request['serial']): 커밋 순서(커밋완료·롤백완료 로그 시각의 순서, 같은 시각이면 서버 로그의 줄 순서)대로
      그 상품의 수락 요청과 결제 요청을 출발 상태 위에서 하나씩 차례로 처리했다고 놓는다.
      - 남은 수량 = 판매 수량 − 앞서 주문된 수량. 예약은 상품의 남은 수량을 줄이지 않는다.
      - 앞서 수락된 예약은 모두 만료 전인 예약(유효 예약)으로 본다.
      - 수락: 남은 수량이 0개이면 판매 중 확인에서 거절(판매 종료)한다.
              예약 가능 수량 = 남은 수량 − 앞서 수락된 예약. 요청수량이 예약 가능 수량보다 많으면 수량판단에서 거절, 그 밖에는 통과다.
      - 결제: 남은 수량이 0개이면 판매 중 확인에서 거절(판매 종료), 요청수량이 남은 수량보다 많으면 남은수량판단에서 거절한다.
              구매 가능 수량 = 남은 수량 − 결제하는 회원 본인에게 걸리지 않은 유효 예약(앞서 수락된 예약 모두).
              요청수량이 구매 가능 수량보다 많으면 구매가능수량판단에서 거절한다. 잔액은 결제 금액과 같아 잔액판단은 통과한다.
      - 통과한 수락은 예약 수량을 다음 요청의 「앞서 수락된 예약」에, 통과한 결제는 주문 수량을 다음 요청의 「앞서 주문된 수량」에 더한다.
    판단 시점 정상 기대 값(request['at_judge'][로그 종류]): 그 요청이 판단할 때 이미 커밋된 예약과 주문을 반영한 값을 읽었다면 나와야 하는 값.
    """
    def qty_of(request):
        return int(item(request, START_STAGE[request['type']], '요청수량'))

    started = [r for r in requests if START_STAGE[r['type']] in r['stages']]
    order = sorted(started, key=finish_key)
    ordered_sum, ordered_count = base['ordered'], base['order_count']
    reserved_sum, reserved_count = base['reserved'], base['reserved_count']
    serial = []
    for position, request in enumerate(order, start=1):
        qty = qty_of(request)
        remaining = sale_qty - ordered_sum
        available = remaining - reserved_sum
        if remaining <= 0:
            passes, reject_code = False, NOT_ON_SALE_CODE
        elif request['type'] == ACCEPT:
            passes, reject_code = (True, None) if qty <= available else (False, RESERVATION_SHORTAGE_CODE)
        elif qty > remaining:
            passes, reject_code = False, STOCK_SHORTAGE_CODE
        elif qty > available:
            passes, reject_code = False, RESERVED_CODE
        else:
            passes, reject_code = True, None
        request['serial'] = {'position': position, 'before': ordered_sum, 'before_count': ordered_count,
                             'reserved': reserved_sum, 'reserved_count': reserved_count,
                             'remaining': remaining, 'available': available, 'passes': passes, 'reject_code': reject_code,
                             'finish_time': finish(request)[0] if finish(request) else None, 'base': base}
        if passes and request['type'] == ACCEPT:
            reserved_sum += qty
            reserved_count += 1
        elif passes:
            ordered_sum += qty
            ordered_count += 1
        request['serial']['after'] = ordered_sum
        request['serial']['after_reserved'] = reserved_sum
        serial.append(request)

    def committed_before(moment, request_type, exclude):
        others = [o for o in started if o is not exclude and o['type'] == request_type and stage_time(o, '커밋완료')
                  and stage_time(o, '커밋완료') < moment]
        return len(others), sum(qty_of(o) for o in others)

    for request in started:
        qty = qty_of(request)
        request['at_judge'] = {}
        if request['type'] == ACCEPT:
            moment = stage_time(request, '수량판단')
            if moment is None:
                continue
            order_count, order_sum = committed_before(moment, BUY, request)
            res_count, res_sum = committed_before(moment, ACCEPT, request)
            remaining = sale_qty - base['ordered'] - order_sum
            reserved = base['reserved'] + res_sum
            request['at_judge']['수량판단'] = {'count': order_count, 'sum': order_sum, 'remaining': remaining,
                                             'reserved_count': res_count, 'reserved_new': res_sum, 'reserved': reserved,
                                             'available': remaining - reserved, 'passes': qty <= remaining - reserved}
            continue
        moment = stage_time(request, '남은수량판단')
        if moment is None:
            continue
        order_count, order_sum = committed_before(moment, BUY, request)
        remaining = sale_qty - base['ordered'] - order_sum
        request['at_judge']['남은수량판단'] = {'count': order_count, 'sum': order_sum, 'remaining': remaining,
                                           'passes': qty <= remaining}
        moment = stage_time(request, '구매가능수량판단')
        if moment is None:
            continue
        res_count, res_sum = committed_before(moment, ACCEPT, request)
        reserved = base['reserved'] + res_sum
        request['at_judge']['구매가능수량판단'] = {'count': order_count, 'sum': order_sum, 'remaining': remaining,
                                             'reserved_count': res_count, 'reserved_new': res_sum, 'reserved': reserved,
                                             'available': remaining - reserved, 'passes': qty <= remaining - reserved}
    return serial


def log_values(items, test):
    """로그 한 줄에서 그 로그 종류의 항목 값을 표의 열 순서대로 꺼낸다. 로그에 없는 항목은 「-」다."""
    return [test['stage'] if name == '단계' else test['items'].get(name, '-') for name, _ in items]


def extra_items(items, test):
    """로그에 남았지만 항목 목록(items)에 정하지 않은 항목 이름. nanoTime은 따로 다루므로 넣지 않는다."""
    known = {name for name, _ in items} | {NANO}
    return [name for name in test['items'] if name not in known]


def nano_of(record):
    """그 로그의 nanoTime 값(정수). 없으면 None."""
    return number_or_none(record['test']['items'].get(NANO, ''))


# 시트 1의 로그 표 앞부분. 공통 로그 포맷 「시각 - 테스트명 - 기능명 - 파일명 - 메소드명 | 실행ID=… 요청ID=… 단계=…」의 순서와 이름 그대로 둔다.
FORMAT_COLUMNS = ['시각', '테스트명', '기능명', '파일명', '메소드명', '실행ID', '요청ID', '단계']
SHEET1_TITLE_WIDTH = len(FORMAT_COLUMNS) + REQUEST_MAX_ITEMS + 1   # 요청 제목 줄을 칠할 열 수. 항목 열과 nanoTime 열까지 덮는다


def format_values(test):
    """로그 한 줄의 공통 로그 포맷 부분을 FORMAT_COLUMNS 순서대로, 로그에 남은 글자 그대로 꺼낸다."""
    return [test['time_text'], test['test_name'], test['feature'], test['file'], test['method'],
            test['run'], test['request'], test['stage']]


def sheet1_items(items):
    """시트 1의 항목 열. 「단계」는 공통 로그 포맷 부분에 있으므로 항목 열에서 뺀다."""
    return [(name, column) for name, column in items if name != '단계']


# ---------------------------------------------------------------------
# 엑셀 쓰기 도구
# ---------------------------------------------------------------------
def time_us(moment):
    """마이크로초까지의 시:분:초. 예) 21:17:14.157056"""
    return moment.strftime('%H:%M:%S.%f') if moment else '-'


def time_ms(moment):
    """밀리초까지의 시:분:초. 예) 21:17:14.157"""
    return moment.strftime('%H:%M:%S.') + f'{moment.microsecond // 1000:03d}' if moment else '-'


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


def put_request_title(sheet, row, text, width, fill=REQUEST_FILL):
    """요청 제목 줄. width 열까지 배경색을 칠한다."""
    put(sheet, row, 1, text, font=REQUEST_FONT, fill=fill, alignment=NO_WRAP)
    for col in range(2, width + 1):
        sheet.cell(row=row, column=col).fill = fill


def put_table_title(sheet, row, start_col, text, width):
    """표 제목 줄. 그 표의 열 수(width)만큼 배경색을 칠한다."""
    put(sheet, row, start_col, text, font=TABLE_TITLE_FONT, fill=TABLE_TITLE_FILL, alignment=NO_WRAP)
    for col in range(start_col + 1, start_col + width):
        sheet.cell(row=row, column=col).fill = TABLE_TITLE_FILL


def put_header(sheet, row, headers, start_col=1):
    for offset, header in enumerate(headers):
        put(sheet, row, start_col + offset, header, font=HEADER_FONT, fill=HEADER_FILL, border=CELL_BORDER)


WHOLE_NUMBER = re.compile(r'-?(?:0|[1-9]\d*)')
ZERO_PADDED = re.compile(r'0\d+')
# 엑셀은 숫자를 유효 숫자 15자리까지만 저장한다. 16자리인 nanoTime(예: 4877112152687923)을 숫자로 넣으면 끝자리가 0으로 바뀌므로,
# 숫자가 15자리를 넘는 값은 글자로 넣는다.
EXCEL_MAX_DIGITS = 15


def put_values(sheet, row, values, start_col=1, fill=None, alignment=WRAP):
    """값 행 하나를 테두리를 둘러 쓴다.

    로그에서 읽은 숫자 문자열(예: 「10171」)은 숫자로 바꿔 넣는다. 엑셀이 「텍스트로 저장된 숫자」 표시를 붙이지 않게 하려는 것이다.
    앞에 0이 붙은 값은 숫자로 넣고 표시 형식으로 자릿수를 맞춰, 화면에는 원래 글자로 보이게 한다.
    숫자가 15자리를 넘는 값(nanoTime)은 엑셀이 끝자리를 잃지 않도록 글자 그대로 넣는다.
    """
    for offset, value in enumerate(values):
        number_format = None
        if isinstance(value, str) and len(value.lstrip('-')) > EXCEL_MAX_DIGITS and value.lstrip('-').isdigit():
            pass
        elif isinstance(value, str) and WHOLE_NUMBER.fullmatch(value):
            value = int(value)
        elif isinstance(value, str) and ZERO_PADDED.fullmatch(value):
            number_format = '0' * len(value)
            value = int(value)
        cell = put(sheet, row, start_col + offset, value, fill=fill, border=CELL_BORDER, alignment=alignment)
        if number_format:
            cell.number_format = number_format


def write_simple_table(sheet, row, title, headers, rows, start_col=1, long_text_col=None):
    """제목·머리글·행으로 된 표를 쓰고, 표 다음 빈 줄을 하나 둔 행 번호를 돌려준다.

    long_text_col(표 안의 열 순서, 0부터)의 칸은 줄을 바꾸지 않아 오른쪽 빈 칸으로 이어 보이게 한다.
    """
    if title:
        put_table_title(sheet, row, start_col, title, len(headers))
        row += 1
    put_header(sheet, row, headers, start_col)
    for values in rows:
        row += 1
        put_values(sheet, row, values, start_col)
        if long_text_col is not None:
            sheet.cell(row=row, column=start_col + long_text_col).alignment = NO_WRAP
    return row + 2


def write_notes(sheet, row, notes):
    """열 설명 표. 내용 칸은 줄을 바꾸지 않아 오른쪽 빈 칸으로 이어 보이게 한다."""
    put(sheet, row, 1, '열 설명', font=TITLE_FONT, alignment=NO_WRAP)
    row += 1
    put_header(sheet, row, ['열', '내용'])
    for name, text in notes:
        row += 1
        put(sheet, row, 1, name, border=CELL_BORDER)
        put(sheet, row, 2, text, alignment=NO_WRAP, border=CELL_BORDER)
    return row + 2


def set_widths(sheet, widths, start_col=1):
    for offset, width in enumerate(widths):
        sheet.column_dimensions[get_column_letter(start_col + offset)].width = width


def group_rows(sheet, start, end, level=1):
    """start~end 행을 엑셀의 행 그룹으로 묶는다. 접는 단추는 그룹 위쪽(제목 줄)에 둔다."""
    if end >= start:
        sheet.row_dimensions.group(start, end, outline_level=level, hidden=False)


def request_title(request, thread=True):
    if request['type'] == ACCEPT:
        text = (f"판매자가 {buyer_label(request)}의 가격 제안을 수락하는 요청 · JMeter 헤더 로그용 요청 ID {request['id']}"
                f" · 상품 ID {request['product_id']} · 요청을 보낸 판매자 ID {request['sender_id']}"
                f" · 가격 제안을 낸 {ROLE_OF[ACCEPT]} ID {request['buyer_id']}"
                f" · 제안 ID {request['offer_id']} · 대화 ID {request['conversation_id']}")
    else:
        text = (f"{buyer_label(request)}의 결제 요청 · JMeter 헤더 로그용 요청 ID {request['id']}"
                f" · 상품 ID {request['product_id']} · 요청을 보낸 {ROLE_OF[BUY]} ID {request['buyer_id']}")
    return text + (f" · 서버 스레드 {request['thread']}" if thread else '')


REQUEST_ID_NOTE = ('JMeter 헤더 로그용 요청 ID는 JMeter가 요청마다 정해 X-Test-Log-Request-Id 헤더로 보낸 값이다. '
                   '서버가 만든 번호가 아니며, 서버는 이 값을 단계 로그의 요청ID 항목에 그대로 기록한다. 회원 ID가 아니고, '
                   '결제 요청 본문에 담는 업무용 요청 ID(주문 테이블의 REQUEST_ID)와도 다른 값이다. '
                   '수락 요청 데이터 파일과 결제 요청 데이터 파일의 traceRequestId 열과 같은 값이다')


# ---------------------------------------------------------------------
# 시트 1: 요청별 로그
# ---------------------------------------------------------------------
def build_sheet_requests(workbook, requests):
    """1_요청별로그 시트를 쓰고, 원본 줄 번호 → 그 로그의 값이 있는 시트 1 행 번호 사전을 돌려준다(시트 3의 링크에 쓴다)."""
    sheet = workbook.active
    sheet.title = '1_요청별로그'
    sheet.sheet_properties.outlinePr.summaryBelow = False
    row = 1
    row_of_line = {}

    def log_table(row, test, request_type):
        """로그 한 줄을 공통 로그 포맷 순서의 표 하나로 쓴다. 열은 공통 로그 포맷 부분, 그 로그 종류의 항목, nanoTime이다."""
        all_items = items_of(request_type, kind_of(test['stage']))
        extras = extra_items(all_items, test)
        items = sheet1_items(all_items)
        headers = FORMAT_COLUMNS + [column for _, column in items] + extras + [NANO]
        values = (format_values(test) + [test['items'].get(name, '-') for name, _ in items]
                  + [test['items'][name] for name in extras] + [test['items'].get(NANO, '-')])
        return write_simple_table(sheet, row, stage_with_position(request_type, test['stage']), headers, [values])

    for request in requests:
        title_row = row
        put_request_title(sheet, row, request_title(request), SHEET1_TITLE_WIDTH)
        row += 1
        sequence_of = {record['line']: index for index, record in enumerate(request['records'], start=1)}
        designed_lines = {r['line'] for r in request['designed']}

        # 단계 로그: 로그 종류마다 표 하나
        for record in request['designed']:
            row_of_line[record['line']] = row + 2
            row = log_table(row, record['test'], request['type'])

        # 단계 로그가 아닌 서버 로그: 표 하나
        existing_rows = []
        for record in request['records']:
            if record['line'] in designed_lines:
                continue
            previous = [r for r in request['designed'] if r['line'] < record['line']]
            existing_rows.append([sequence_of[record['line']], record['line'], time_ms(record['server_time']),
                                  existing_kind(record['message']), previous[-1]['test']['stage'] if previous else '-',
                                  record['message']])
        row = write_simple_table(sheet, row, '단계 로그가 아닌 서버 로그', ['로그 순번', 'chatservice.log 줄 번호', '서버 시각', '기능 구분', '바로 앞 단계 로그', '메시지 원문'],
                                 existing_rows, long_text_col=5)
        group_rows(sheet, title_row + 1, row - 1)

    set_widths(sheet, [34, 26, 14, 22, 28, 24, 13, 16] + [17] * (REQUEST_MAX_ITEMS + 1))
    write_notes(sheet, row, [
        ('요청 제목 줄', '가격 제안 수락 요청은 수락용 구매 희망자, JMeter 헤더 로그용 요청 ID, 상품 ID, 요청을 보낸 판매자 ID, 가격 제안을 낸 수락용 구매 희망자 ID, 제안 ID, 대화 ID, 그 요청을 처리한 서버 스레드. '
                     '등록 가격 결제 요청은 결제용 구매자, JMeter 헤더 로그용 요청 ID, 상품 ID, 요청을 보낸 결제용 구매자 ID, 그 요청을 처리한 서버 스레드. '
                     + REQUEST_ID_NOTE + '. 상품 ID, 회원 ID, 제안 ID, 대화 ID는 수락 요청 데이터 파일과 결제 요청 데이터 파일에서 가져온 값이다. '
                     '요청은 서버가 요청을 끝낸 순서로 두었다. 요청마다 커밋완료 로그나 롤백완료 로그가 서버 로그에 남은 시각이 이른 순서이고, 시트 3과 같은 순서다'),
        ('로그 종류별 표', '표 제목은 「단계 이름 - 그 로그를 남기는 코드 위치(자바 파일 이름.메서드 줄 번호)」다. 줄 번호는 실행06의 서버에 배포한 코드의 줄 번호다. 표 하나가 로그 한 줄이다. '
                     '열은 공통 로그 포맷의 순서대로 시각, 테스트명, 기능명, 파일명, 메소드명, 실행ID, 요청ID, 단계를 두고, 그 뒤에 그 로그 종류가 기록하는 항목과 nanoTime을 둔다. '
                     '값은 로그에 남은 글자 그대로이고, 열 이름은 로그의 항목 이름 그대로다. 표는 서버 로그에 남은 순서대로 두었다'),
        ('시각', '로그 메시지 맨 앞의 서버 시각'),
        ('nanoTime', '그 로그 줄을 기록하기 시작한 순간의 서버 프로세스 모노토닉 클럭 값(나노초). 값 하나로는 의미가 없고, 같은 서버 프로세스가 기록한 두 줄의 nanoTime 차이가 두 사건 사이의 경과 시간이다. '
                     '예를 들어 잠금획득 로그의 nanoTime에서 잠금요구 로그의 nanoTime을 빼면 그 요청이 상품별 잠금을 기다린 시간이다'),
        ('잠금요구·잠금획득·잠금해제', '서버는 가격 제안 수락과 결제를 상품마다 하나인 잠금 객체의 synchronized 블록 안에서 처리한다. '
                             '잠금요구는 블록에 들어가기 바로 앞에서, 잠금획득은 블록에 들어온 직후 트랜잭션을 시작하기 전에, 잠금해제는 커밋이나 롤백이 끝난 뒤 블록을 나가기 직전에 남는 로그다. '
                             '항목은 수락 요청이 상품ID와 제안ID, 결제 요청이 상품ID와 구매자ID다'),
        ('단계 로그가 아닌 서버 로그 표', '테스트 전부터 코드에 있던 로그(로그인 확인, 가격 제안 응답, 예약 걸기, 대화 생성, 구매 차감, 재고 차감, 결제 성공, 실시간 전달 등). '
                    '같은 요청 스레드에서 요청수신 로그부터 요청응답 로그 사이에 남은 것이다'),
        ('단계 로그가 아닌 서버 로그 표의 로그 순번', '그 요청의 서버 로그(단계 로그와 단계 로그가 아닌 서버 로그) 가운데 몇 번째로 남은 로그인지'),
        ('단계 로그가 아닌 서버 로그 표의 chatservice.log 줄 번호', '서버 로그 파일(chatservice.log)에서 그 로그가 시작되는 줄 번호'),
        ('단계 로그가 아닌 서버 로그 표의 서버 시각', '서버 로그 줄 맨 앞의 시각(1/1,000초까지)'),
        ('기능 구분', '단계 로그가 아닌 서버 로그의 메시지 앞부분으로 정한 이름'),
        ('바로 앞 단계 로그', '그 단계 로그가 아닌 서버 로그 바로 앞에 같은 요청 스레드에서 남은 단계 로그의 단계. 단계 로그가 아닌 서버 로그가 요청 처리의 어디에서 남았는지 알려 준다'),
        ('판단기준시각·예약시각·만료시각', '로그에 남은 값 그대로'),
        ('「-」', '그 로그에 해당하지 않는 칸'),
    ])
    return row_of_line


# ---------------------------------------------------------------------
# 시트 2: 단계별 기대 값과 실제 값
# ---------------------------------------------------------------------
def expected_rows(request, kind):
    """로그 종류 하나의 기대 값을 표의 열 순서대로 돌려준다.

    None은 기대 값을 정하지 않은 칸(스레드, 시각, 예약 ID, 주문 ID 등)이다. 화면에는 「-」로 두고 문제 여부는 따지지 않는다.
    문자열 「-」는 값이 없어야 하는 칸(제안ID, 오류코드, 실패사유)이다. 실제 값과 비교한다.
    순차 처리에서 그 로그가 남지 않아야 하면 모든 칸을 「기록 없음」으로 돌려준다.
    """
    if request['type'] == ACCEPT:
        return expected_accept(request, kind)
    return expected_buy(request, kind)


def expected_accept(request, kind):
    """가격 제안 수락 요청의 기대 값."""
    serial = request.get('serial')
    passes = serial['passes'] if serial else None
    qty = request['qty']
    offer_id = request['offer_id']
    buyer_id = request['buyer_id']
    product_id = request['product_id']
    saved_id = item(request, '예약저장처리완료', '예약ID')
    columns = len(LOG_ITEMS[ACCEPT][kind])
    if kind == '요청수신':
        return ['POST', f'/ChatService/api/offers/{offer_id}/accept', None]
    if kind in LOCK_STAGES:
        # 잠금요구·잠금획득·잠금해제는 수락이 통과하든 거절되든 남는다. 트랜잭션 밖에서 남기는 로그다.
        return [product_id, offer_id]
    if kind == '수락시작':
        return [product_id, offer_id, request['conversation_id'], request['seller_id'], buyer_id, qty, request['offer_status']]
    if not serial:
        return [None] * columns
    code = serial['reject_code']
    if kind == '수량판단':
        if code == NOT_ON_SALE_CODE:
            return [NO_RECORD] * columns
        return [product_id, offer_id, buyer_id, qty, serial['remaining'], serial['reserved'], serial['available'], None,
                '통과' if passes else '거절']
    if kind == '예약저장처리완료':
        return [None, offer_id, product_id, buyer_id, qty, None, None] if passes else [NO_RECORD] * columns
    if kind == '커밋전':
        return [offer_id, 'ACCEPTED', saved_id or None, qty] if passes else [NO_RECORD] * columns
    if kind == END_KIND:
        return ['커밋완료', offer_id, '-'] if passes else ['롤백완료', offer_id, code]
    if kind == '요청응답':
        return ['200', '-', None] if passes else ['409', code, None]
    return [None] * columns


def expected_buy(request, kind):
    """등록 가격 결제 요청의 기대 값."""
    serial = request.get('serial')
    passes = serial['passes'] if serial else None
    qty = request['qty']
    pay = request['payment']
    balance = request['balance']
    buyer_id = request['buyer_id']
    product_id = request['product_id']
    saved_id = item(request, '주문저장처리완료', '주문ID')
    columns = len(LOG_ITEMS[BUY][kind])
    if kind == '요청수신':
        return ['POST', '/ChatService/api/orders', None]
    if kind in LOCK_STAGES:
        # 잠금요구·잠금획득·잠금해제는 결제가 통과하든 거절되든 남는다. 트랜잭션 밖에서 남기는 로그다.
        return [product_id, buyer_id]
    if kind == '결제시작':
        return [product_id, buyer_id, qty, '-']
    if not serial:
        return [None] * columns
    remaining = serial['remaining']
    code = serial['reject_code']
    if kind == '남은수량판단':
        if code == NOT_ON_SALE_CODE:
            return [NO_RECORD] * columns
        return [product_id, buyer_id, qty, remaining, '거절' if code == STOCK_SHORTAGE_CODE else '통과']
    if kind == '구매가능수량판단':
        if code in (NOT_ON_SALE_CODE, STOCK_SHORTAGE_CODE):
            return [NO_RECORD] * columns
        return [product_id, buyer_id, qty, remaining, serial['reserved'], serial['available'], None,
                '거절' if code == RESERVED_CODE else '통과']
    if kind == '잔액판단':
        return [buyer_id, pay, balance, '통과'] if passes else [NO_RECORD] * columns
    if kind == '주문저장처리완료':
        return [None, product_id, buyer_id, qty, pay] if passes else [NO_RECORD] * columns
    if kind == '차감처리완료':
        after = remaining - qty
        return [saved_id or None, qty, after, 'SOLD' if after == 0 else 'ON_SALE'] if passes else [NO_RECORD] * columns
    if kind == '커밋전':
        return [saved_id or None] if passes else [NO_RECORD] * columns
    if kind == END_KIND:
        return ['커밋완료', product_id, buyer_id, '-'] if passes else ['롤백완료', product_id, buyer_id, code]
    if kind == '요청응답':
        return ['201', '-', None] if passes else ['409', code, None]
    return [None] * columns


def actual_values(request, kind):
    """로그 종류 하나의 실제 값과, 그 로그의 제목 정보(서버 시각, 원본 줄 번호)를 돌려준다. 로그가 없으면 모든 칸이 「기록 없음」이다."""
    items = items_of(request['type'], kind)
    stage = end_stage(request) if kind == END_KIND else kind
    record = request['stages'].get(stage) if stage else None
    if not record:
        return [NO_RECORD] * len(items), f"{stage_with_position(request['type'], kind)} · 로그 없음"
    return (log_values(items, record['test']),
            f"{stage_with_position(request['type'], stage)} · 서버 시각 {time_us(record['test']['time'])} · chatservice.log {record['line']}번째 줄")


# 순차 처리에서 요청이 거절되는 곳. 거절된 요청은 이 확인 뒤의 로그를 남기지 않는다.
REJECT_POINT = {NOT_ON_SALE_CODE: '판매 중 확인', RESERVATION_SHORTAGE_CODE: '수량판단', STOCK_SHORTAGE_CODE: '남은수량판단',
                RESERVED_CODE: '구매가능수량판단'}


def explain(request, kind, columns, expected, actual, problems):
    """문제 여부가 「있음」인 칸마다 설명 문장을 만든다."""
    serial = request.get('serial')
    passes = serial['passes'] if serial else None
    qty = request['qty']
    accept = request['type'] == ACCEPT
    # 로그가 남았는지부터 다른 경우: 표 전체에 문장 하나
    if all(value == NO_RECORD for value in expected) and any(value != NO_RECORD for value in actual):
        where = REJECT_POINT.get(serial['reject_code'], '판단') if serial else '판단'
        return [f'순차 처리에서 이 요청은 {where}에서 거절되므로 이 로그가 없어야 하지만, 로그가 남았다.']
    if all(value == NO_RECORD for value in actual) and any(value not in (NO_RECORD, None) for value in expected):
        return [f"순차 처리였다면 {expected[0] if kind == END_KIND else kind} 로그가 남아야 하지만, 로그가 없다."]

    sentences = []
    for index, column in enumerate(columns):
        if not problems[index]:
            continue
        e, a = expected[index], actual[index]
        sentence = f'{column}: 기대 값 「{e}」, 실제 값 「{a}」.'
        if kind in JUDGE_KINDS[request['type']] and serial:
            committed = request.get('at_judge', {}).get(kind) or {'count': 0, 'sum': 0, 'reserved_count': 0, 'reserved_new': 0}
            available_name = '예약가능수량' if accept else '구매가능수량'
            if column == '남은수량':
                when = '수량판단' if accept else '남은수량판단'
                sentence = (f"{column}: 커밋 순서로 이 요청보다 앞서 주문된 결제 요청이 {serial['before_count']}건"
                            f"(주문 {serial['before']}개) 있다. "
                            f"순차 처리였다면 {serial['remaining']}개여야 하지만 {a}개로 남았다. "
                            f"이 요청의 {when} 로그보다 먼저 커밋완료 로그가 남은 결제 요청은 {committed['count']}건(주문 {committed['sum']}개)이다.")
            elif column == '유효예약합계':
                sentence = (f"{column}: 커밋 순서로 이 요청보다 앞서 수락된 요청이 {serial['reserved_count']}건"
                            f"(예약 {serial['reserved']}개) 있다. "
                            f"순차 처리였다면 {serial['reserved']}개여야 하지만 {a}개로 남았다. "
                            f"이 요청의 {kind} 로그보다 먼저 커밋완료 로그가 남은 수락 요청은 "
                            f"{committed.get('reserved_count', 0)}건(예약 {committed.get('reserved_new', 0)}개)이다.")
            elif column == available_name and str(a).lstrip('-').isdigit():
                diff = int(a) - serial['available']
                sentence = (f"{column}: 남은수량 {serial['remaining']}개에서 앞서 수락된 예약 {serial['reserved']}개를 빼면 "
                            f"{serial['available']}개여야 하지만, {a}개로 남아 {abs(diff)}개 {'많다' if diff > 0 else '적다'}.")
            elif column == '판단결과':
                limit_name, limit = (('남은수량', serial['remaining']) if kind == '남은수량판단'
                                     else (available_name, serial['available']))
                if e == '통과':
                    sentence = f"{column}: {limit_name} {limit}개 안에 요청수량 {qty}개가 들어가므로 통과여야 하지만, {a}로 남았다."
                else:
                    sentence = f"{column}: {limit_name} {limit}개보다 요청수량 {qty}개가 많으므로 거절이어야 하지만, {a}로 남았다."
        elif kind == '차감처리완료' and serial and column == '차감후남은수량':
            sentence = (f"{column}: 순차 처리였다면 남은수량 {serial['remaining']}개에서 주문수량 {qty}개를 빼 {e}개여야 하지만, "
                        f"{a}개로 남았다.")
        elif kind == '차감처리완료' and serial and column == '상품상태':
            sentence = f"{column}: 순차 처리였다면 차감 뒤 남은 수량이 {serial['remaining'] - qty}개이므로 {e}여야 하지만, {a}로 남았다."
        elif kind == END_KIND and column == '단계':
            if passes:
                sentence = f'{column}: 순차 처리에서 통과하는 요청은 커밋되어야 하지만, 실제로 남은 단계는 {a}이다.'
            else:
                undone = '수락과 예약이' if accept else '주문 저장과 차감이'
                sentence = f'{column}: 순차 처리에서 거절되는 요청은 롤백되어 {undone} 함께 취소되어야 하지만, 실제로 남은 단계는 {a}이다.'
        elif kind == '요청응답' and column == '응답상태':
            sentence = (f"{column}: 순차 처리에서 {'통과하는' if passes else '거절되는'} 요청이다. "
                        f"기대 값 「{e}」, 실제 값 「{a}」.")
        elif kind == '요청응답' and column == '오류코드' and not passes and a == '-':
            sentence = f'{column}: 순차 처리에서 거절되는 요청은 오류코드 「{e}」로 응답해야 하지만, 오류코드가 없다.'
        sentences.append(sentence)
    return sentences


def write_check_table(sheet, row, title, columns, expected, actual, sentences_of):
    """기대 값·실제 값 표 하나를 쓴다. 다음 빈 줄 행 번호와 문제 여부를 돌려준다."""
    problems = []
    for e, a in zip(expected, actual):
        problems.append(False if e is None else str(e) != str(a))
    put_table_title(sheet, row, 1, title, 1 + len(columns))
    row += 1
    put_header(sheet, row, ['구분'] + columns)
    row += 1
    put_values(sheet, row, ['기대 값'] + ['-' if e is None else e for e in expected])
    row += 1
    put_values(sheet, row, ['실제 값'] + actual)
    row += 1
    put(sheet, row, 1, '문제 여부')
    for index, (e, problem) in enumerate(zip(expected, problems)):
        cell = put(sheet, row, 2 + index, '-' if e is None else ('있음' if problem else '없음'))
        if problem:
            cell.fill = PROBLEM_FILL
    sentences = sentences_of(problems) if any(problems) else []
    if sentences:
        row = write_explanations(sheet, row + 1, columns, sentences)
    return row + 2, any(problems)


# 시트 2의 열 너비. 설명 칸의 줄 수를 어림해 행 높이를 정할 때도 쓴다. 구분 열 뒤에 21개 열까지 둔다(기대 값 계산 표 21열).
SHEET2_WIDTHS = [24] + [16] * 21
SHEET2_TITLE_WIDTH = 1 + REQUEST_MAX_ITEMS           # 요청 제목 줄을 칠할 열 수
EXPLAIN_LAST_COL = 11          # 설명 문장 칸은 적어도 K열까지 합친다(열이 적은 표에서도 문장이 너무 여러 줄로 꺾이지 않게)
EXPLAIN_LABEL_FILL = PatternFill('solid', fgColor='FCE4D6')
EXPLAIN_NAME_FILL = PatternFill('solid', fgColor='F2F2F2')


def text_width(text):
    """엑셀 열 너비 단위로 어림한 글자 폭. 한글과 전각 문자는 영문·숫자의 약 1.8배로 본다."""
    return sum(1.8 if ord(ch) >= 0x1100 else 1.0 for ch in str(text))


def write_explanations(sheet, row, columns, sentences):
    """표 아래 설명 묶음을 쓰고, 마지막 설명 행 번호를 돌려준다.

    A열은 「설명」 칸 하나(설명 행 전체를 세로로 합친다), B열은 설명하는 항목 이름, C열부터는 설명 문장(가로로 합치고 줄을 바꾼다)이다.
    합친 칸은 엑셀이 행 높이를 맞추지 않으므로 문장 길이로 줄 수를 어림해 행 높이를 정한다.
    """
    last_col = max(1 + len(columns), EXPLAIN_LAST_COL)
    text_span = sum(SHEET2_WIDTHS[col - 1] for col in range(3, last_col + 1))
    first_row = row
    for index, sentence in enumerate(sentences):
        current = first_row + index
        name, separator, text = sentence.partition(': ')
        if not separator or name not in columns:
            name, text = '로그 전체', sentence
        put(sheet, current, 2, name, font=TABLE_FONT, fill=EXPLAIN_NAME_FILL, border=CELL_BORDER)
        put(sheet, current, 3, text, border=CELL_BORDER)
        for col in range(4, last_col + 1):
            sheet.cell(row=current, column=col).border = CELL_BORDER
        sheet.merge_cells(start_row=current, start_column=3, end_row=current, end_column=last_col)
        lines = max(math.ceil(text_width(text) / (text_span * 0.9)), math.ceil(text_width(name) / (SHEET2_WIDTHS[1] * 0.9)), 1)
        sheet.row_dimensions[current].height = 15 * lines + 3
    last_row = first_row + len(sentences) - 1
    put(sheet, first_row, 1, '설명', font=TABLE_FONT, fill=EXPLAIN_LABEL_FILL, border=CELL_BORDER)
    for current in range(first_row + 1, last_row + 1):
        sheet.cell(row=current, column=1).border = CELL_BORDER
    if last_row > first_row:
        sheet.merge_cells(start_row=first_row, start_column=1, end_row=last_row, end_column=1)
    return last_row


def in_finish_order(requests, serial):
    """요청을 서버가 끝낸 순서로 돌려준다. serial은 calculate가 그 순서로 만든 목록이다.
    수락시작·결제시작 로그가 없어 serial에 없는 요청은 원래 순서대로 뒤에 둔다."""
    done = {request['id'] for request in serial}
    return list(serial) + [request for request in requests if request['id'] not in done]


def product_title(product, requests):
    accept_count = sum(1 for r in requests if r['type'] == ACCEPT)
    return (f"상품 ID {product['product_id']} · {product['type_name']} {product['seq']}번 상품 · 판매자 ID {product['seller_id']}"
            f" · 최초 수량 {product['sale_quantity']}개 · 등록 가격 {product['price']:,}원"
            f" · 요청 {len(requests)}건(가격 제안 수락 요청 {accept_count}건, 등록 가격 결제 요청 {len(requests) - accept_count}건)")


def build_sheet_checks(workbook, requests, products):
    """2_단계별기댓값과실제값 시트를 상품마다 쓰고, 요청 ID → 문제 여부 사전과 상품 ID → 기대 값 계산 결과 사전을 돌려준다."""
    sheet = workbook.create_sheet('2_단계별기댓값과실제값')
    sheet.sheet_properties.outlinePr.summaryBelow = False
    row = 1
    problem_of, serial_of = {}, {}
    base = {'order_count': 0, 'ordered': 0, 'reserved_count': 0, 'reserved': 0}

    for product_id, product in products.items():
        product_requests = [r for r in requests if r['product_id'] == product_id]
        if not product_requests:
            continue
        sale_qty = product['sale_quantity']
        serial = calculate(product_requests, sale_qty, base)
        serial_of[product_id] = serial
        product_row = row
        put_request_title(sheet, row, product_title(product, product_requests), 1 + len(SERIAL_HEADERS), fill=PRODUCT_FILL)
        row += 1

        # 상품의 맨 위: 기대 값 계산 표와 합계 표
        serial_rows, deduct_problem_rows = [], []
        for request in serial:
            s = request['serial']
            accept = request['type'] == ACCEPT
            qty = int(item(request, START_STAGE[request['type']], '요청수량'))
            # 차감후남은수량은 결제 요청만 기록한다. 기대 값은 순차 처리에서 통과하면 남은수량 − 요청수량이고,
            # 거절되면 차감처리완료 로그가 남지 않아야 하므로 「기록 없음」이다. 실제 값은 차감처리완료 로그의 값이다.
            if accept:
                deduct_expected, deduct_actual, deduct_problem = '-', '-', '-'
            else:
                deduct_expected = s['remaining'] - qty if s['passes'] else NO_RECORD
                deduct_actual = item(request, '차감처리완료', '차감후남은수량') or NO_RECORD
                deduct_problem = '없음' if str(deduct_expected) == str(deduct_actual) else '있음'
            # 수량을 판단한 로그의 실제 값. 수락 요청은 수량판단 로그, 결제 요청은 구매가능수량판단 로그에서 꺼낸다.
            judge = '수량판단' if accept else '구매가능수량판단'
            actual_remaining = item(request, judge, '남은수량') or NO_RECORD
            actual_reserved = item(request, judge, '유효예약합계') or NO_RECORD
            actual_available = item(request, judge, '예약가능수량' if accept else '구매가능수량') or NO_RECORD
            if deduct_problem == '있음':
                deduct_problem_rows.append(len(serial_rows))
            serial_rows.append([s['position'], request['id'], buyer_label(request), qty,
                                time_us(s['finish_time']) if end_stage(request) == '커밋완료' else '-',
                                time_us(s['finish_time']) if end_stage(request) == '롤백완료' else '-',
                                s['before'], s['reserved'], s['remaining'],
                                s['available'] if accept else '-', '-' if accept else s['available'],
                                '통과' if s['passes'] else '거절', s['after'], s['after_reserved'],
                                deduct_expected, deduct_actual, deduct_problem, actual_remaining, actual_reserved,
                                actual_available if accept else '-', '-' if accept else actual_available])
        accept_count = sum(1 for r in serial if r['type'] == ACCEPT)
        serial_first_row = row + 2      # 표 제목 줄과 머리글 다음 줄이 첫 값 행이다
        row = write_simple_table(sheet, row, f'기대 값 계산 표(상품 ID {product_id}의 가격 제안 수락 요청 {accept_count}건과 등록 가격 결제 요청 '
                                             f'{len(serial) - accept_count}건을 커밋완료·롤백완료 로그 순서대로 순차 처리)', SERIAL_HEADERS, serial_rows)
        for index in deduct_problem_rows:
            sheet.cell(row=serial_first_row + index, column=SERIAL_HEADERS.index('차감후남은수량 문제 여부') + 1).fill = PROBLEM_FILL
        committed = [r for r in product_requests if end_stage(r) == '커밋완료']
        actual_reserved_sum = sum(int(item(r, '예약저장처리완료', '예약수량')) for r in committed
                                  if r['type'] == ACCEPT and '예약저장처리완료' in r['stages'])
        actual_ordered_sum = sum(int(item(r, '주문저장처리완료', '주문수량')) for r in committed
                                 if r['type'] == BUY and '주문저장처리완료' in r['stages'])
        serial_reserved = serial[-1]['serial']['after_reserved'] if serial else 0
        serial_ordered = serial[-1]['serial']['after'] if serial else 0
        rejected = [r for r in serial if not r['serial']['passes']]
        rejected_qty = sum(int(item(r, START_STAGE[r['type']], '요청수량')) for r in rejected)
        row = write_simple_table(sheet, row, f'합계 표(상품 ID {product_id})', ['구분', '값', '계산 방법'], [
            ['판매 수량(개)', sale_qty, '상품 파일(준비 계획이 등록한 상품)의 최초 수량'],
            ['실제 커밋된 예약 합계(개)', actual_reserved_sum, '커밋완료 로그가 남은 수락 요청의 예약저장처리완료 로그의 예약수량 합계'],
            ['실제 커밋된 주문 수량 합계(개)', actual_ordered_sum, '커밋완료 로그가 남은 결제 요청의 주문저장처리완료 로그의 주문수량 합계'],
            ['순차 처리 시 수락되는 예약 합계(개)', serial_reserved, '기대 값 계산 표의 마지막 행의 「이 요청까지 수락된 예약(개)」'],
            ['순차 처리 시 주문되는 수량 합계(개)', serial_ordered, '기대 값 계산 표의 마지막 행의 「이 요청까지 주문된 수량(개)」'],
            ['순차 처리 시 거절되는 요청', f'{len(rejected)}건, {rejected_qty}개', '기대 값 계산 표에서 판단결과가 「거절」인 요청의 건수와 수량 합계'],
            ['판매 수량을 넘은 예약과 주문(개)', actual_reserved_sum + actual_ordered_sum - sale_qty,
             '실제 커밋된 예약 합계 + 실제 커밋된 주문 수량 합계 − 판매 수량. 0보다 작으면 판매 수량 안에 있다는 뜻이다'],
        ], long_text_col=2)

        # 요청마다 로그 종류별 표. 서버가 요청을 끝낸 순서로 둔다(기대 값 계산 표의 행 순서와 같다).
        request_ranges = []
        for request in in_finish_order(product_requests, serial):
            title_row = row
            put_request_title(sheet, row, request_title(request, thread=False), SHEET2_TITLE_WIDTH)
            row += 1
            found = False
            for kind in KIND_ORDER[request['type']]:
                columns = [column for _, column in items_of(request['type'], kind)]
                expected = expected_rows(request, kind)
                actual, title = actual_values(request, kind)
                row, problem = write_check_table(
                    sheet, row, title, columns, expected, actual,
                    lambda problems, k=kind, c=columns, e=expected, a=actual, r=request: explain(r, k, c, e, a, problems))
                found = found or problem
            problem_of[request['id']] = found
            request_ranges.append((title_row + 1, row - 1))
        # 상품 하나를 수준 1로, 그 안의 요청 하나를 수준 2로 묶는다. 수준 1을 먼저 정해야 수준 2가 덮어쓰지 않는다.
        group_rows(sheet, product_row + 1, row - 1, level=1)
        for start, end in request_ranges:
            group_rows(sheet, start, end, level=2)

    set_widths(sheet, SHEET2_WIDTHS)
    write_notes(sheet, row, [
        ('상품 제목 줄', '상품 ID, 상품 파일의 수락 전용·결제 전용 구분과 순번, 판매자 ID, 최초 수량, 등록 가격, 그 상품에 보낸 요청 건수. '
                     '상품은 상품 파일의 순서로 두었다. 상품 제목 줄 왼쪽의 단추로 그 상품 전체를, 요청 제목 줄 왼쪽의 단추로 그 요청을 접었다 펼 수 있다'),
        ('기대 값 계산 표', '상품마다, 그 상품의 커밋완료 로그와 롤백완료 로그가 남은 시각의 순서대로 가격 제안 수락 요청과 등록 가격 결제 요청을 하나씩 처리(순차 처리)했다고 놓고 계산했다. '
                      '시각이 같으면 서버 로그 파일(chatservice.log)의 줄 순서를 따랐다. '
                      '「커밋완료·롤백완료 로그 순서」 칸에는 커밋된 요청은 커밋완료 로그의 순서를, 거절되어 롤백된 요청은 롤백완료 로그의 순서를 넣었다. '
                      '커밋된 요청은 「커밋완료 로그 시각」 칸에 커밋완료 로그의 시각을, 거절되어 롤백된 요청은 「롤백완료 로그 시각」 칸에 롤백완료 로그의 시각을 넣고 다른 쪽 칸은 「-」로 두었다. '
                      + REQUEST_ID_NOTE + '. '
                      '실행07의 상품은 준비 계획이 새로 등록했으므로 측정 전의 주문과 예약은 0건으로 놓았다. '
                      '통과한 수락 요청의 요청수량만 다음 요청의 「앞서 수락된 예약(개)」에, 통과한 결제 요청의 요청수량만 다음 요청의 「앞서 주문된 수량(개)」에 더했다'),
        ('구매자', '수락 요청은 가격 제안을 수락받는 수락용 구매 희망자, 결제 요청은 결제하는 결제용 구매자와 그 회원 ID'),
        ('남은수량', '판매 수량 − 앞서 주문된 수량(개). 예약은 상품의 남은 수량을 줄이지 않으므로 앞서 수락된 예약은 빼지 않았다'),
        ('앞서 주문된 수량(개)·앞서 수락된 예약(개)', '같은 상품에서 커밋완료·롤백완료 로그 순서로 이 요청보다 앞서 통과한 결제 요청의 주문 수량 합계와, '
                                          '앞서 통과한 수락 요청의 예약 수량 합계. 앞서 수락된 예약은 모두 만료 전인 유효 예약으로 보았다(예약 기간 20분)'),
        ('예약가능수량', '수락 요청의 행에만 넣었다. 남은수량 − 앞서 수락된 예약(개). 수락의 예약 생성은 판매자 ID로 계산하고 판매자에게 걸린 예약은 없으므로, 만료 전인 예약을 모두 뺀다'),
        ('구매가능수량', '결제 요청의 행에만 넣었다. 남은수량 − 앞서 수락된 예약(개). 결제는 결제하는 회원 본인에게 걸린 예약만 빼지 않는데, 결제용 구매자에게 걸린 예약은 없으므로 앞서 수락된 예약을 모두 뺀다'),
        ('판단결과(수락 요청)', '남은수량이 0개이면 상품이 판매 종료이므로 거절, 요청수량이 예약가능수량보다 많으면 거절, 그 밖에는 통과로 보았다'),
        ('판단결과(결제 요청)', '남은수량이 0개이면 상품이 판매 종료이므로 거절, 요청수량이 남은수량보다 많으면 거절, 요청수량이 구매가능수량보다 많으면 거절, '
                          '그 밖에는 통과로 보았다. 결제용 구매자의 잔액은 결제 금액과 같으므로 잔액판단은 통과로 보았다'),
        ('차감후남은수량(기대 값)·차감후남은수량(실제 값)·차감후남은수량 문제 여부',
         '결제 요청의 행에만 넣었다. 기대 값은 순차 처리에서 통과하는 요청이면 남은수량 − 요청수량이고, 거절되는 요청이면 차감처리완료 로그가 남지 않아야 하므로 「기록 없음」이다. '
         '실제 값은 그 요청의 차감처리완료 로그의 차감후남은수량이다. 두 값이 다르면 문제 여부가 「있음」이고 그 칸에 배경색을 칠했다'),
        ('남은수량(실제 값)·유효예약합계(실제 값)·예약가능수량(실제 값)·구매가능수량(실제 값)',
         '그 요청이 수량을 판단한 로그의 값. 수락 요청은 수량판단 로그, 결제 요청은 구매가능수량판단 로그의 값이다. '
         '같은 행의 남은수량, 앞서 수락된 예약(개), 예약가능수량, 구매가능수량은 순차 처리였다면 나와야 하는 값이므로, 그 열과 나란히 비교한다'),
        ('합계 표', '상품마다 판매 수량, 실제로 커밋된 예약 합계와 주문 수량 합계, 순차 처리였다면 수락되는 예약 합계와 주문되는 수량 합계, '
                 '순차 처리였다면 거절되는 요청, 실제로 커밋된 예약과 주문이 판매 수량을 넘은 수량'),
        ('요청 제목 줄', '시트 1의 요청 제목 줄에서 서버 스레드를 뺀 것과 같다'),
        ('요청을 둔 순서', '상품마다, 서버가 요청을 끝낸 순서. 요청마다 커밋완료 로그나 롤백완료 로그가 서버 로그에 남은 시각이 이른 순서이고, 그 상품의 기대 값 계산 표의 행 순서와 같다'),
        ('로그 종류별 표의 제목', '로그 종류 - 그 로그를 남기는 코드 위치(자바 파일 이름.메서드 줄 번호, 실행06의 서버에 배포한 코드의 줄 번호), 그 로그가 남은 서버 시각과 서버 로그 파일(chatservice.log)에서 그 로그가 시작되는 줄 번호'),
        ('기대 값', '순차 처리였다면 나와야 하는 값. 요청수신의 경로, 잠금요구·잠금획득·잠금해제, 수락시작·결제시작의 상품 ID·제안 ID·대화 ID·판매자 ID·구매자 ID는 '
                 '수락 요청 데이터 파일과 결제 요청 데이터 파일의 값이다. 수락 요청의 요청수량은 종료 후 DB 가격 제안 CSV의 그 제안의 수량이고, '
                 '수락시작의 제안상태는 준비 계획이 새로 등록한 가격 제안의 상태인 PENDING으로 고정했다(측정 전에 DB를 조회하지 않아 수락 전 상태를 담은 파일이 없다). '
                 '결제 요청의 요청수량은 측정 계획의 결제 요청 본문에 고정된 1개이고, 결제금액은 요청수량 × 상품 파일의 등록 가격이다. '
                 '잔액판단의 잔액은 종료 후 DB 잔액 변동 CSV에서 그 결제용 구매자의 충전 기록의 충전 뒤 잔액이다. '
                 '수량을 판단하는 로그(수락 요청의 수량판단, 결제 요청의 남은수량판단과 구매가능수량판단) 이후의 값은 기대 값 계산 표에서 정한 통과·거절에 따른 값이다'),
        ('기대 값의 「-」', '문제 여부도 「-」인 칸은 기대 값을 정하지 않은 항목(스레드, 판단기준시각·예약시각·만료시각, 서버가 정하는 예약ID·주문ID, 소요시간ms)이다. '
                       '문제 여부가 「없음」이나 「있음」인 칸은 값이 없어야 하는 항목(제안ID, 오류코드, 실패사유 등)이다'),
        ('기록 없음', '기대 값에서는 순차 처리였다면 그 로그가 남지 않아야 한다는 뜻이고, 실제 값에서는 그 로그가 남지 않았다는 뜻이다'),
        ('실제 값', '그 로그에 남은 값'),
        ('문제 여부', '기대 값과 실제 값이 같으면 「없음」, 다르면 「있음」이고 「있음」 칸에 배경색을 칠했다. 기대 값을 정하지 않은 칸은 「-」'),
        ('설명', '표 아래의 설명 묶음. 문제 여부가 「있음」인 항목마다 항목 이름과, 기대 값과 실제 값이 어떻게 다른지 넣었다. '
               '로그가 남았는지부터 기대와 다르면 항목 이름 칸에 「로그 전체」로 넣었다'),
    ])
    return problem_of, serial_of


SERIAL_HEADERS = ['커밋완료·롤백완료 로그 순서', 'JMeter 헤더 로그용 요청 ID', '구매자', '요청수량', '커밋완료 로그 시각', '롤백완료 로그 시각',
                  '앞서 주문된 수량(개)', '앞서 수락된 예약(개)',
                  '남은수량', '예약가능수량', '구매가능수량', '판단결과', '이 요청까지 주문된 수량(개)', '이 요청까지 수락된 예약(개)',
                  '차감후남은수량(기대 값)', '차감후남은수량(실제 값)', '차감후남은수량 문제 여부',
                  '남은수량(실제 값)', '유효예약합계(실제 값)', '예약가능수량(실제 값)', '구매가능수량(실제 값)']


# ---------------------------------------------------------------------
# 시트 3: 구간별 다른 요청 로그
# ---------------------------------------------------------------------
def nano_gap_text(previous, current):
    """구간의 두 로그의 nanoTime 차이(ms). 두 로그 가운데 하나라도 nanoTime이 없으면 빈 글자다."""
    start, end = nano_of(previous), nano_of(current)
    if start is None or end is None:
        return ''
    return f' · nanoTime 차이 {(end - start) / 1_000_000:.3f}ms'


def interval_title(request_type, previous, current):
    """구간 제목. 시작 로그와 끝 로그마다 단계 이름, 그 로그를 남기는 코드 위치, 로그 시각을 두고, 끝에 두 로그의 nanoTime 차이를 둔다.
    예) 구간: 잠금요구 - OrderService.placeOrder 99줄 - 21:17:14.157056 → 잠금획득 - OrderService.placeOrder 103줄 - 21:17:14.157499 · nanoTime 차이 0.446ms"""
    start, end = previous['test'], current['test']
    return (f"구간: {stage_with_position(request_type, start['stage'])} - {time_us(start['time'])}"
            f" → {stage_with_position(request_type, end['stage'])} - {time_us(end['time'])}"
            + nano_gap_text(previous, current))


def item_pairs(items, test):
    """시트 3의 「로그 항목」 칸들. 그 로그에 남은 항목을 항목 목록(items)의 순서대로 (열 이름, 값)으로 돌려주고, 마지막에 nanoTime을 둔다.
    순서와 이름이 시트 1의 그 로그 종류 표와 같으므로, 같은 종류의 로그는 같은 항목이 같은 칸에 놓인다."""
    pairs = [(column, test['items'][name]) for name, column in items
             if name != '단계' and name in test['items']]
    pairs += [(name, test['items'][name]) for name in extra_items(items, test)]
    if NANO in test['items']:
        pairs.append((NANO, test['items'][NANO]))
    return pairs


ITEM_NAME_FONT = InlineFont(sz=9, color='808080')
ITEM_VALUE_FONT = InlineFont(b=True, sz=11)


def item_cell_value(name, value):
    """항목 칸 하나의 값. 항목 이름은 작은 회색 글씨, 값은 굵은 글씨로 한 칸에 넣는다."""
    return CellRichText(TextBlock(ITEM_NAME_FONT, f'{name} '), TextBlock(ITEM_VALUE_FONT, str(value)))


def build_sheet_intervals(workbook, requests, row_of_line):
    """3_구간별다른요청로그 시트를 쓴다.

    기준 요청의 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이를 구간으로 본다(요청수신은 구간이 없다).
    구간마다 그 사이(두 로그의 시각 포함)에 남은 다른 요청(수락 요청과 결제 요청 모두)의 단계 로그를 시각 순서대로 표 하나에 둔다.
    """
    sheet = workbook.create_sheet('3_구간별다른요청로그')
    sheet.sheet_properties.outlinePr.summaryBelow = False
    row = 1
    request_of = {r['id']: r for r in requests}
    all_logs = sorted((record for request in requests for record in request['designed']),
                      key=lambda record: (record['test']['time'], record['line']))
    all_times = [record['test']['time'] for record in all_logs]

    def pairs_of(record):
        request_type = request_of[record['test']['request']]['type']
        return item_pairs(items_of(request_type, kind_of(record['test']['stage'])), record['test'])

    fixed_headers = ['구간 안 순번', '다른 요청의 JMeter 헤더 로그용 요청 ID', '구매자', '로그 시각', '단계 이름', 'chatservice.log 줄 번호']
    first_item_col = len(fixed_headers) + 1
    item_count = max((len(pairs_of(r)) for r in all_logs), default=1)
    width = len(fixed_headers) + item_count
    item_widths = [10] * item_count     # 항목 칸마다 가장 긴 「이름 값」에 맞춰 넓힌다
    interval_count = {}

    def put_item_header(row):
        put_header(sheet, row, fixed_headers)
        for col in range(first_item_col, width + 1):
            put(sheet, row, col, '로그 항목' if col == first_item_col else None, font=HEADER_FONT, fill=HEADER_FILL, border=CELL_BORDER)
        if width > first_item_col:
            sheet.merge_cells(start_row=row, start_column=first_item_col, end_row=row, end_column=width)

    for base in requests:
        title_row = row
        put_request_title(sheet, row, '기준 요청: ' + request_title(base), width)
        row += 1
        own = base['designed']
        interval_count[base['id']] = max(len(own) - 1, 0)
        for previous, current in zip(own, own[1:]):
            start, end = previous['test']['time'], current['test']['time']
            put_table_title(sheet, row, 1, interval_title(base['type'], previous, current), width)
            row += 1
            put_item_header(row)
            candidates = all_logs[bisect.bisect_left(all_times, start):bisect.bisect_right(all_times, end)]
            inside = [record for record in candidates if record['test']['request'] != base['id']]
            if not inside:
                row += 1
                put_values(sheet, row, ['-'] * len(fixed_headers) + ['이 구간에 남은 다른 요청의 로그 없음'] + [None] * (item_count - 1))
            for number, record in enumerate(inside, start=1):
                row += 1
                test = record['test']
                other = request_of[test['request']]
                put_values(sheet, row, [number, test['request'], buyer_label(other), time_us(test['time']),
                                        test['stage'], record['line']])
                pairs = pairs_of(record)
                for index in range(item_count):
                    col = first_item_col + index
                    if index < len(pairs):
                        name, value = pairs[index]
                        put(sheet, row, col, item_cell_value(name, value), alignment=NO_WRAP, border=CELL_BORDER)
                        item_widths[index] = max(item_widths[index], text_width(name) * 0.85 + text_width(value) + 3)
                    else:
                        put(sheet, row, col, None, border=CELL_BORDER)
                target = row_of_line.get(record['line'])
                if target:
                    link = sheet.cell(row=row, column=len(fixed_headers))
                    # 같은 파일 안의 위치로 가는 링크는 location에 「'시트 이름'!셀」을 넣는다.
                    link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'1_요청별로그'!A{target}")
                    link.font = LINK_FONT
            row += 2
        group_rows(sheet, title_row + 1, row - 1)

    set_widths(sheet, [12, 36, 34, 16, 17, 22] + [min(round(w), 48) for w in item_widths])
    write_notes(sheet, row, [
        ('기준 요청 제목 줄', '구간을 나누는 기준이 되는 요청. 시트 1의 요청 제목 줄과 같다'),
        ('기준 요청을 둔 순서', '서버가 요청을 끝낸 순서. 요청마다 커밋완료 로그나 롤백완료 로그가 서버 로그에 남은 시각이 이른 순서이고, 시트 1과 같은 순서다'),
        ('구간', '기준 요청의 로그 하나와, 같은 요청에서 그 바로 앞에 남은 로그 사이. 요청수신은 바로 앞 로그가 없어 구간이 없다'),
        ('구간 제목', '시작 로그 → 끝 로그. 로그마다 「단계 이름 - 그 로그를 남기는 코드 위치(자바 파일 이름.메서드 줄 번호) - 서버가 그 로그를 남긴 시각」을 두고, '
                  '끝에 두 로그의 nanoTime 차이(끝 로그의 nanoTime − 시작 로그의 nanoTime)를 ms로 두었다. 이 차이가 그 구간의 경과 시간이다. '
                  '잠금요구부터 잠금획득까지의 구간은 기준 요청이 상품별 잠금을 기다린 구간이고, 잠금획득부터 잠금해제까지의 구간들은 기준 요청이 잠금을 가지고 처리한 구간이다'),
        ('구간에 넣은 로그', '다른 요청(기준 요청이 아닌 가격 제안 수락 요청과 등록 가격 결제 요청, 다른 상품의 요청 포함)이 남긴 단계 로그 가운데 '
                  '구간의 시작 시각부터 끝 시각 사이에 남은 것. 두 시각에 남은 로그도 넣었다. 단계 로그가 아닌 서버 로그, p6spy 기록, 서버 자원 사용량 로그는 넣지 않았다'),
        ('구간 안 순번', '구간 안의 다른 요청 로그를 시각 순서(같은 시각이면 chatservice.log 줄 번호 순서)로 매긴 번호'),
        ('다른 요청의 JMeter 헤더 로그용 요청 ID·구매자', '그 로그를 남긴 요청의 JMeter 헤더 로그용 요청 ID와 그 요청의 구매자. 수락 요청은 가격 제안을 수락받는 수락용 구매 희망자, 결제 요청은 결제하는 결제용 구매자다'),
        ('로그 시각', '그 로그의 서버 시각'),
        ('단계 이름', '그 로그의 단계 이름(요청수신, 수량판단 등)'),
        ('chatservice.log 줄 번호', '서버 로그 파일(chatservice.log)에서 그 로그가 시작되는 줄 번호. 누르면 시트 1에서 그 로그가 있는 표로 이동한다'),
        ('로그 항목', '그 로그에 남은 항목을 칸마다 하나씩 넣었다. 칸 안의 작은 회색 글씨가 항목 이름이고 굵은 글씨가 값이다. 마지막 칸은 nanoTime이다. '
                   '항목의 순서와 이름은 시트 1의 그 로그 종류 표와 같아서, 같은 요청 종류의 같은 로그 종류는 같은 항목이 같은 열에 놓인다. 상품ID 항목으로 기준 요청과 같은 상품의 요청인지 확인한다'),
    ])
    return interval_count


# ---------------------------------------------------------------------
# 시트 4, 5: 서버 자원 사용량
# ---------------------------------------------------------------------
def build_sheet_resource_raw(workbook, resource_records):
    """4_서버자원사용량원본 시트: 서버 자원 사용량 로그를 CSV의 열 그대로 한 건에 한 행씩 둔다."""
    sheet = workbook.create_sheet('4_서버자원사용량원본')
    row = write_simple_table(sheet, 1, '서버 자원 사용량 로그 원본', CSV_HEADERS,
                             [record['row'] for record in resource_records], long_text_col=len(CSV_HEADERS) - 1)
    set_widths(sheet, [13, 11, 31, 10, 13, 14, 26, 36, 60])
    write_notes(sheet, row, [
        ('서버 자원 사용량 로그 원본', '서버 로그에서 단계가 자원사용량이고 실행ID가 이번 실행인 로그. 웹애플리케이션로그_1_CSV추출 스크립트가 만든 CSV의 행을 열 그대로 옮겼다. '
                            '서버는 테스트 요청을 마지막으로 수신한 뒤 120초 동안 1초 간격으로 이 로그를 기록한다'),
        ('원본 줄 번호·원본 줄 수', '서버 로그 파일(chatservice.log)에서 그 로그가 시작되는 줄 번호와 그 로그가 차지한 줄 수'),
        ('서버 시각', '서버가 로그 줄 맨 앞에 기록한 시각(1/1,000초까지)'),
        ('메시지', '로그 메시지 원문'),
    ])


def build_sheet_resource(workbook, resource_records):
    """5_서버자원사용량 시트: 서버 자원 사용량 로그를 한 건에 한 행씩, 시각·실행ID·일곱 항목·nanoTime 열로 둔다."""
    sheet = workbook.create_sheet('5_서버자원사용량')
    headers = ['chatservice.log 줄 번호', '시각', '실행ID'] + RESOURCE_ITEMS + [NANO]
    rows = [[record['line'], record['test']['time_text'], record['test']['run']]
            + [record['test']['items'].get(name, '-') for name in RESOURCE_ITEMS] + [record['test']['items'].get(NANO, '-')]
            for record in resource_records]
    row = write_simple_table(sheet, 1, '서버 자원 사용량(1초 간격)', headers, rows)
    set_widths(sheet, [13, 34, 24] + [14] * len(RESOURCE_ITEMS) + [20])
    write_notes(sheet, row, [
        ('chatservice.log 줄 번호', '서버 로그 파일(chatservice.log)에서 그 로그가 시작되는 줄 번호. 시트 4의 원본 줄 번호와 같다'),
        ('시각', '로그 메시지 맨 앞의 서버 시각'),
        ('작업스레드최대·작업스레드현재·작업스레드사용중', 'Tomcat 요청 처리 스레드 풀의 최대 스레드 수, 현재 생성된 스레드 수, 요청을 처리하고 있는 스레드 수'),
        ('커넥션전체·커넥션사용중·커넥션유휴·커넥션대기스레드', 'HikariCP 커넥션 풀의 전체 커넥션 수, 사용 중인 커넥션 수, 유휴 커넥션 수, 커넥션 획득 대기 스레드 수'),
        ('nanoTime', '그 로그 줄을 기록하기 시작한 순간의 서버 프로세스 모노토닉 클럭 값(나노초). 시트 1의 단계 로그와 같은 클럭이다'),
        ('열 이름', '로그의 항목 이름 그대로'),
    ])


def main():
    parser = argparse.ArgumentParser(description='웹 애플리케이션 로그 CSV를 실행07의 수락·결제 요청 확인용 엑셀 파일로 정리한다.')
    parser.add_argument('--csv', required=True, help='웹애플리케이션로그_1_CSV추출 스크립트가 만든 웹 애플리케이션 로그 CSV')
    parser.add_argument('--run-id', required=True, help='정리할 측정 실행의 실행 ID. 예) run07-20261214-150000')
    parser.add_argument('--products', required=True, help='준비 계획이 만든 상품 파일. 예) 실행07_run07_상품.csv')
    parser.add_argument('--accept-data', required=True, help='준비 계획이 만든 수락 요청 데이터 파일. 예) 실행07_run07_수락요청데이터.csv')
    parser.add_argument('--pay-data', required=True, help='준비 계획이 만든 결제 요청 데이터 파일. 예) 실행07_run07_결제요청데이터.csv')
    parser.add_argument('--db-offers', required=True, help='종료 후 DB 조회의 가격 제안 CSV. 예) 종료후_DB_가격제안.csv')
    parser.add_argument('--db-balance-changes', required=True, help='종료 후 DB 조회의 잔액 변동 CSV. 예) 종료후_DB_잔액변동.csv')
    parser.add_argument('--output', required=True, help='만들 엑셀 파일. 같은 이름의 파일이 있으면 중단한다')
    args = parser.parse_args()

    output = Path(args.output)
    if output.exists():
        sys.exit(f'출력 파일이 이미 있습니다. 다른 이름을 지정하세요: {output}')

    records = read_csv_records(Path(args.csv))
    prepare, products = read_prepare(Path(args.products), Path(args.accept_data), Path(args.pay_data),
                                     Path(args.db_offers), Path(args.db_balance_changes))
    requests = group_requests(records, args.run_id, prepare)
    if not requests:
        sys.exit(f'실행 ID {args.run_id}의 요청 로그가 없습니다.')
    resource_records = [r for r in records if r['test'] and r['test']['run'] == args.run_id and r['test']['stage'] == RESOURCE_STAGE]

    # 시트 1과 시트 3은 요청을 서버가 끝낸 순서로 둔다. 시트 2는 상품마다 그 상품의 요청을 같은 순서로 둔다.
    requests.sort(key=finish_key)
    workbook = Workbook()
    row_of_line = build_sheet_requests(workbook, requests)
    problem_of, serial_of = build_sheet_checks(workbook, requests, products)
    interval_count = build_sheet_intervals(workbook, requests, row_of_line)
    build_sheet_resource_raw(workbook, resource_records)
    build_sheet_resource(workbook, resource_records)
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)

    accept_count = sum(1 for r in requests if r['type'] == ACCEPT)
    print(f'실행 ID {args.run_id}의 요청: {len(requests)}건(가격 제안 수락 요청 {accept_count}건, 등록 가격 결제 요청 {len(requests) - accept_count}건)')
    sent = {r['id'] for r in requests}
    unsent = sorted(request_id for request_id in prepare if request_id not in sent)
    print(f'요청 데이터 파일에 있지만 서버 로그에 없는 요청: {len(unsent)}건' + (f" ({', '.join(unsent)})" if unsent else ''))
    unknown_ids = sorted({r['test']['request'] for r in records if r['test'] and r['test']['run'] == args.run_id
                          and r['test']['request'] not in prepare and r['test']['stage'] != RESOURCE_STAGE})
    print(f'서버 로그에 있지만 요청 데이터 파일에 없는 요청: {len(unknown_ids)}건' + (f" ({', '.join(unknown_ids)})" if unknown_ids else ''))
    pids = sorted({r['pid'] for request in requests for r in request['designed']})
    print(f"단계 로그를 남긴 서버 프로세스 번호: {', '.join(pids)}")
    for request in requests:
        stages = [r['test']['stage'] for r in request['designed']]
        print(f"  {request['id']} (상품 {request['product_id']}, {buyer_label(request)}, {request['thread']}): "
              f"단계 로그 {len(request['designed'])}건, 단계 로그가 아닌 서버 로그 {len(request['records']) - len(request['designed'])}건, "
              f"단계 {'→'.join(stages)}, 시트 2 {'문제 있음' if problem_of.get(request['id']) else '문제 없음'}, "
              f"시트 3 구간 {interval_count[request['id']]}개")
    for product_id, serial in serial_of.items():
        rejected = [r for r in serial if not r['serial']['passes']]
        print(f"상품 {product_id} 순차 처리의 커밋 순서: " + ', '.join(f"{r['id']}({'통과' if r['serial']['passes'] else '거절'})" for r in serial)
              + f" / 순차 처리 시 거절되는 요청 {len(rejected)}건")
    other_kinds = sum(1 for request in requests for r in request['records']
                      if not (r['test'] and r['test']['request'] == request['id']) and existing_kind(r['message']) == '그 밖의 로그')
    print(f'단계 로그가 아닌 서버 로그 가운데 기능 구분이 「그 밖의 로그」인 로그: {other_kinds}건')
    unknown = sorted({f"{ROLE_OF[request['type']]} {kind_of(r['test']['stage'])}: {name}" for request in requests
                      for r in request['designed']
                      for name in extra_items(items_of(request['type'], kind_of(r['test']['stage'])), r['test'])})
    if unknown:
        print('로그 종류별 항목 목록에 없는 항목(시트 1의 표 오른쪽 열로 더함): ' + ', '.join(unknown))
    missing_balance = [r['id'] for r in requests if r['type'] == BUY and r['balance'] is None]
    if missing_balance:
        print('주의: 잔액 변동 CSV에 충전 기록이 없어 잔액 기대 값을 정하지 못한 결제 요청: ' + ', '.join(missing_balance))
    missing_qty = [r['id'] for r in requests if r['type'] == ACCEPT and r['qty'] is None]
    if missing_qty:
        print('주의: 가격 제안 CSV에 제안이 없어 요청수량 기대 값을 정하지 못한 수락 요청: ' + ', '.join(missing_qty))
    # 기대 값 계산은 앞서 수락된 예약을 모두 유효 예약으로 더한다. 마지막 커밋·롤백 로그보다 먼저 만료된 예약이 있으면 알린다.
    expiries = [datetime.fromisoformat(item(r, '예약저장처리완료', '만료시각')) for r in requests
                if r['type'] == ACCEPT and item(r, '예약저장처리완료', '만료시각')]
    finishes = [r['serial']['finish_time'] for serial in serial_of.values() for r in serial if r['serial']['finish_time']]
    if expiries and finishes and min(expiries) <= max(finishes):
        print('주의: 마지막 커밋·롤백 로그보다 먼저 만료된 예약이 있다. 기대 값 계산 표는 그 예약도 유효 예약으로 더했다.')
    if resource_records:
        print(f"서버 자원 사용량 로그: {len(resource_records)}건 ({resource_records[0]['test']['time_text']} ~ {resource_records[-1]['test']['time_text']})")
    else:
        print('서버 자원 사용량 로그: 0건')
    print(f'저장한 파일: {output}')


if __name__ == '__main__':
    main()
