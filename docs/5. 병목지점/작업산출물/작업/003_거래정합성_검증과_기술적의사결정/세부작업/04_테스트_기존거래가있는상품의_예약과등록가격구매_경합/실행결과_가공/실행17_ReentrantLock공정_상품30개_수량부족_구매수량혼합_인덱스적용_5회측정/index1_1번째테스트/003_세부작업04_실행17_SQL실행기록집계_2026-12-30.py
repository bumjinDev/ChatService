# -*- coding: utf-8 -*-
"""
요청별 SQL 실행 기록 집계 스크립트

실행16의 스크립트를 복사해 다음 두 가지를 바꿨다(2026-12-30). 나머지 집계 방법은 실행16과 같다.
- 원본 결과 폴더를 찾는 방법: 실행 폴더 아래에 테스트별 폴더가 있는 구성도 처리한다.
- INSERT의 SQL_ID를 계산하는 방법: JDBC 드라이버가 문장 끝에 붙이는 RETURNING 구문을 포함해 계산한다.
  계산한 값이 V$SQL의 값과 같아졌으므로, 값이 다를 수 있다는 3번, 4번 시트의 설명과 INSERT의 흐린 글자 표시를 없앴다.

요청마다 어떤 SQL을 어떤 순서로 실행했고 각각 얼마나 걸렸는지 확인하기 위해 만든다.
응답 시간, 처리량, 거래 정합성, 순서 역전은 기존 집계 스크립트의 Excel(ReentrantLock비교_측정결과)에 있으므로 다루지 않는다.

[입력 파일] 읽기만 한다.
- 가공 결과 폴더: {회원 구분값}_웹애플리케이션로그_1_원본추출.csv, {회원 구분값}_DB로그_1_p6spy기록_원본추출.csv
- 원본 결과 폴더: {회원 구분값}_실행정보.csv, chatservice-{회원 구분값}.log(값 자리가 ?인 SQL을 읽어 SQL_ID를 계산한다),
  {회원 구분값}_SQL실행계획.csv(SQL Developer에서 조회한 실행 계획 화면을 옮겨 적은 파일)

[출력 파일] {실행 ID}_SQL실행기록집계.xlsx. 같은 이름의 파일이 있으면 덮어쓰지 않고 중단한다.
- 1_수락요청별SQL, 2_결제요청별SQL: SQL 하나를 한 행으로 적는다.
- 3_스레드별수락요청SQL, 4_스레드별결제요청SQL: 서버 스레드가 처리한 요청마다, 락 진입 전과 락 진입 후 ~ 해제 직전에 실행한 SQL의
  종류, 테이블, 설명, 파라미터 값, 기록 시각, 실행 시간, SQL_ID, SQL 원문을 적는다. 락을 해제한 뒤에 실행한 SQL은 넣지 않는다.
- 5_수락요청SQL실행계획, 6_결제요청SQL실행계획: 3번 시트와 4번 시트의 SQL 가운데 실행 계획을 조회한 SQL의 실행 계획을,
  SQL Developer의 조회 결과 화면과 같은 모양으로 적는다.

[요청과 SQL을 연결하는 방법]
p6spy 기록에는 요청 ID가 없다. 웹 애플리케이션 로그에서 요청마다 서버 스레드와, 요청수신 줄부터 요청응답 줄까지의 범위를 구하고,
같은 스레드가 그 범위 안에서 남긴 p6spy 기록을 그 요청의 SQL로 본다.
실행 위치는 SQL의 줄 번호를 락획득상태로그, 락해제상태로그의 줄 번호와 비교해 정한다.

[SQL_ID를 구하는 방법]
Oracle이 받은 SQL 원문 뒤에 널 문자를 붙여 MD5를 구하고, 마지막 8바이트를 13자리 문자로 바꾼다.
서버 로그의 ?는 JDBC 드라이버가 Oracle에 보내는 형식(:1과 뒤 공백)으로 바꾼 뒤 계산한다.
키를 DB가 만드는 INSERT(값에 default가 있는 INSERT)는 드라이버가 문장 끝에 키를 돌려받는 구문( RETURNING 키 열 INTO :번호 )을 붙이므로,
서버 로그의 SQL에 이 구문을 더한 뒤 계산한다.

[실행 방법] 이 파일을 가공 결과 폴더에 두고 인자 없이 실행한다. 경로의 「실행결과_가공」을 「실행결과_원본」으로 바꾼 폴더에서 입력 파일을 읽는다.

    py -V:3.13 .\\003_세부작업04_실행17_SQL실행기록집계_2026-12-30.py

[필요한 패키지] xlsxwriter
"""
import bisect
import collections
import csv
import datetime
import glob
import hashlib
import os
import re
import struct
import sys

import xlsxwriter

RES_STATUS = '예약 조회(상품, 상태)'
RES_BUYER = '예약 조회(상품, 구매자, 상태)'
CONV_BUYER = '대화 조회(상품, 구매자)'
TARGETS = (RES_STATUS, RES_BUYER, CONV_BUYER)
BEFORE, HOLD, AFTER = '락 진입 전', '락 진입 후 ~ 해제 직전', '락 해제 후'
SUCCESS = '성립'
REASONS = {'PRODUCT_RESERVED': '거절(예약된 수량 때문에 부족)', 'INSUFFICIENT_STOCK': '거절(남은 수량 부족)',
           'PRODUCT_NOT_ON_SALE': '거절(판매 종료)'}
RESULT_ORDER = [SUCCESS] + list(REASONS.values())

# (구분, 테이블, 조회 조건 열) -> SQL 이름
SQL_NAMES = {
    ('select', 'PRICE_OFFER', 'OFFER_ID'): '가격 제안 조회',
    ('select', 'PRODUCT', 'PRODUCT_ID'): '상품 조회',
    ('select', 'RESERVATION', 'PRODUCT_ID,STATUS'): RES_STATUS,
    ('select', 'RESERVATION', 'PRODUCT_ID,BUYER_ID,STATUS'): RES_BUYER,
    ('select', 'CONVERSATION', 'PRODUCT_ID,BUYER_ID'): CONV_BUYER,
    ('select', 'CONVERSATION', 'CONVERSATION_ID'): '대화 조회(대화 ID)',
    ('select', 'CONVERSATION', 'PRODUCT_ID'): '상품의 대화 목록 조회',
    ('select', 'WALLET', 'MEMBER_ID'): '지갑 조회',
    ('select', 'PURCHASE_ORDER', 'ORDER_ID'): '주문 조회(주문 ID)',
    ('select', 'PURCHASE_ORDER', 'PRODUCT_ID,BUYER_ID,SELLER_ID'): '주문 조회(상품, 구매자, 판매자)',
    ('select', 'MEMBERTBL', 'ID'): '회원 조회',
    ('select', 'SHIPMENT', 'ORDER_ID'): '배송 조회',
    ('select', 'REFUND_REQUEST', 'ORDER_ID'): '환불 요청 조회',
    ('select', 'BALANCE_TRANSACTION', 'MEMBER_ID,ORDER_ID'): '잔액 변동 조회',
    ('insert', 'RESERVATION', ''): '예약 저장',
    ('insert', 'PURCHASE_ORDER', ''): '주문 저장',
    ('insert', 'BALANCE_TRANSACTION', ''): '잔액 변동 저장',
    ('insert', 'CONVERSATION', ''): '대화 저장',
    ('update', 'PRICE_OFFER', 'OFFER_ID'): '가격 제안 수정',
    ('update', 'PRODUCT', 'PRODUCT_ID'): '상품 수정',
    ('update', 'WALLET', 'MEMBER_ID'): '지갑 수정',
}


def die(message):
    print('중단:', message)
    sys.exit(1)


def one_file(folder, pattern):
    hits = [p for p in glob.glob(os.path.join(glob.escape(folder), pattern)) if not os.path.basename(p).startswith('~$')]
    if len(hits) != 1:
        die('{}에서 {} 파일을 하나만 찾아야 하는데 {}개를 찾았다.'.format(folder, pattern, len(hits)))
    return hits[0]


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as fp:
        yield from csv.DictReader(fp)


def item(message, key):
    m = re.search(r'(?:^|\s)' + key + r'=(\S+)', message)
    return m[1] if m else None


def sql_name(kind, sql):
    if kind in ('commit', 'rollback'):
        return {'commit': '커밋', 'rollback': '롤백'}[kind]
    parts = re.split(r'\swhere\s', sql, maxsplit=1)
    verb = sql.split(None, 1)[0].lower()
    table = re.search(r'\b(?:from|into|update)\s+(\w+)', parts[0], re.I)
    # 바인드 값에 들어 있는 글자를 열 이름으로 잘못 읽지 않도록 따옴표 안의 값을 지운 뒤 조건 열을 찾는다.
    where = re.sub(r"'(?:[^']|'')*'", "''", parts[1]) if verb != 'insert' and len(parts) > 1 else ''
    columns = ','.join(c.upper() for c in re.findall(r'(\w+)\s*(?:=|\bin\s*\()', where))
    key = (verb, table[1].upper() if table else '', columns)
    if key not in SQL_NAMES:
        die('이름을 정하지 않은 SQL이 있다. SQL_NAMES에 추가해야 한다: {} / {}'.format(key, sql[:200]))
    return SQL_NAMES[key]


SQL_ID_LETTERS = '0123456789abcdfghjkmnpqrstuvwxyz'


def generated_key(template):
    """INSERT에서 값이 default인 열(DB가 값을 만드는 키 열)의 이름을 구한다. 없으면 None을 돌려준다."""
    m = re.match(r'insert into \w+ \((.*?)\) values \((.*)\)$', template, re.I | re.S)
    if not m:
        return None
    columns, values = split_outside(m[1], ','), split_outside(m[2], ',')
    keys = [c for c, v in zip(columns, values) if v.lower() == 'default']
    if len(columns) != len(values) or len(keys) > 1:
        die('INSERT의 키 열을 하나로 정할 수 없다: ' + template[:200])
    return keys[0] if keys else None


def sql_id(template):
    """값 자리가 ?인 SQL에서 Oracle의 SQL_ID를 계산한다."""
    text, quoted, number = [], False, 0
    for ch in template:
        if ch == "'":
            quoted = not quoted
        if ch == '?' and not quoted:
            number += 1
            text.append(':{} '.format(number))
        else:
            text.append(ch)
    key = generated_key(template)
    if key:
        text.append(' RETURNING {} INTO :{} '.format(key, number + 1))
    digest = hashlib.md5(''.join(text).encode('utf-8') + b'\0').digest()
    high, low = struct.unpack('<II', digest[8:16])
    value, out = (high << 32) | low, ''
    for _ in range(13):
        out = SQL_ID_LETTERS[value & 31] + out
        value >>= 5
    return out


def attach_sql_id(path, requests):
    """p6spy 기록의 다음 줄에 있는 ? 자리 SQL을 읽어 SQL_ID를 계산한다."""
    wanted = {q['line'] + 1: q for r in requests for q in r['sql'] if q['kind'] == 'statement'}
    cache, found = {}, 0
    with open(path, encoding='utf-8', errors='replace') as fp:
        for number, line in enumerate(fp, 1):
            q = wanted.get(number)
            if q is None:
                continue
            template = line.rstrip('\r\n')
            # ?를 뺀 나머지 글자가 값이 채워진 SQL에 같은 순서로 있는지 확인해, 다른 SQL의 줄을 읽지 않았음을 확인한다.
            position = 0
            for part in template.split('?'):
                position = q['text'].find(part, position)
                if position < 0:
                    die('{}번째 줄의 SQL이 값이 채워진 SQL과 다르다.'.format(number))
                position += len(part)
            if template not in cache:
                cache[template] = sql_id(template)
            q['sql_id'] = cache[template]
            found += 1
    if found != len(wanted):
        die('? 자리 SQL을 찾지 못한 기록이 {}건 있다.'.format(len(wanted) - found))


def load_requests(path, run_id):
    """웹 애플리케이션 로그에서 요청별 스레드, 줄 범위, 락 시각을 읽는다."""
    stages = ('요청수신', '락획득상태로그', '락해제상태로그', '요청응답')
    found = {}
    for row in read_csv(path):
        msg = row['메시지']
        if item(msg, '실행ID') != run_id:
            continue
        rid, stage = item(msg, '요청ID'), item(msg, '단계')
        if not rid or not re.match(r'(pay|accept)-\d+$', rid) or stage not in stages:
            continue
        req = found.setdefault(rid, {'id': rid, 'pay': rid.startswith('pay'), 'thread': row['서버 스레드'], 'sql': []})
        if stage in req:
            die('{}의 {} 기록이 두 번 이상 있다.'.format(rid, stage))
        nano = item(msg, 'nanoTime')
        req[stage] = (int(row['원본 줄 번호']), int(nano) if nano else None)
        if stage == '락해제상태로그':
            req['product_id'] = int(item(msg, '상품ID'))
            reason = item(msg, '거절사유')
            if reason != '-' and reason not in REASONS:
                die('이름을 정하지 않은 거절 사유가 있다: {}'.format(reason))
            req['result'] = SUCCESS if reason == '-' else REASONS[reason]
    incomplete = [r['id'] for r in found.values() if any(s not in r for s in stages)]
    if incomplete:
        die('요청수신부터 요청응답까지의 기록이 모두 있지 않은 요청 {}건: {}'.format(len(incomplete), incomplete[:5]))
    requests = list(found.values())
    order = {p: i + 1 for i, p in enumerate(sorted({r['product_id'] for r in requests}))}
    by_product = collections.defaultdict(list)
    for r in requests:
        r['product'] = order[r['product_id']]
        by_product[r['product']].append(r)
    for rows in by_product.values():
        for i, r in enumerate(sorted(rows, key=lambda x: x['락획득상태로그'][1])):
            r['acquire'] = i + 1
    requests.sort(key=lambda r: (RESULT_ORDER.index(r['result']), r['product'], r['acquire']))
    return requests


def attach_sql(path, requests):
    """p6spy 기록을 같은 스레드의 요청수신~요청응답 줄 범위로 요청에 연결한다."""
    spans = collections.defaultdict(list)
    for r in requests:
        spans[r['thread']].append((r['요청수신'][0], r['요청응답'][0], r))
    starts = {}
    for t, v in spans.items():
        v.sort(key=lambda x: x[0])
        if any(a[1] > b[0] for a, b in zip(v, v[1:])):
            die('스레드 {}에서 요청의 줄 범위가 겹친다.'.format(t))
        starts[t] = [x[0] for x in v]
    for row in read_csv(path):
        t, line = row['스레드 이름'], int(row['원본 줄 번호'])
        k = bisect.bisect(starts.get(t, []), line) - 1
        if k < 0 or line > spans[t][k][1]:
            continue
        r = spans[t][k][2]
        where = BEFORE if line < r['락획득상태로그'][0] else HOLD if line < r['락해제상태로그'][0] else AFTER
        sql = row['바인드 값을 넣은 SQL']
        r['sql'].append({'line': line, 'kind': row['구분'], 'where': where, 'name': sql_name(row['구분'], sql), 'ms': float(row['SQL 실행에 걸린 시간']),
                         'time': datetime.datetime.fromisoformat(row['시각']).replace(tzinfo=None), 'text': sql})
    for r in requests:
        r['sql'].sort(key=lambda x: x['line'])


class Book:
    def __init__(self, path):
        self.wb = xlsxwriter.Workbook(path, {'strings_to_formulas': False, 'strings_to_urls': False, 'strings_to_numbers': False})
        self.cache = {}

    def f(self, **e):
        key = tuple(sorted(e.items()))
        if key not in self.cache:
            self.cache[key] = self.wb.add_format(dict({'font_name': '맑은 고딕', 'font_size': 10, 'valign': 'vcenter'}, **e))
        return self.cache[key]

    def sheet(self, name, title, notes, widths):
        ws = self.wb.add_worksheet(name)
        ws.hide_gridlines(2)
        for i, w in enumerate(widths):
            ws.set_column(i, i, w, self.f())
        ws.write(0, 0, title, self.f(bold=True, font_size=14))
        for i, n in enumerate(notes):
            ws.write(1 + i, 0, n, self.f(font_color='#404040'))
        return ws, len(notes) + 2

    def head(self, ws, row, names):
        ws.set_row(row, 34)
        for i, n in enumerate(names):
            ws.write(row, i, n, self.f(bold=True, bg_color='#DDEBF7', border=1, border_color='#BFBFBF', text_wrap=True, align='center'))


TARGET_BG = '#FCE4D6'
PRODUCT_FORMAT = '"상품 "0"번"'
ORDER_FORMAT = '0"번째"'


def sheet_sql(book, name, title, requests):
    heads = ['요청 ID', '상품', '거래 결과', 'SQL 실행 순서', '실행 구간', '실행한 SQL', '실행 시간(ms)', '기록 시각', '서버 로그 줄 번호', 'SQL 원문']
    total = sum(len(r['sql']) for r in requests)
    ws, top = book.sheet(name, title, [
        '요청 {:,}건이 실행한 SQL {:,}개를 한 행에 하나씩 적었다. 거래가 성립한 요청을 먼저 적고, 상품 번호 순서로 정렬했다. 굵은 선은 요청이 바뀌는 위치이다.'.format(len(requests), total),
        '상품은 측정에 사용한 상품을 1번부터 번호로 나타낸 것이다. SQL 실행 순서는 요청 1건을 처리하는 동안 그 SQL을 몇 번째로 실행했는지를 나타낸다.',
        '실행한 SQL의 괄호 안은 조회 조건이다. 예를 들어 예약 조회(상품, 상태)는 상품과 예약 상태를 조건으로 예약을 조회하는 SQL이다.',
        '배경색은 락 진입 후 ~ 해제 직전에 실행한 예약 조회 두 종류와 대화 조회(상품, 구매자)를 나타낸다.',
        '실행 시간은 서버가 SQL을 실행하고 응답을 받을 때까지의 시간이며, 로그가 1 ms 단위의 정수로 기록하므로 1 ms보다 짧으면 0으로 표시된다.',
    ], [14, 11, 27, 14, 22, 30, 14, 14, 18, 110])
    book.head(ws, top, heads)
    row = top + 1
    for r in requests:
        for i, q in enumerate(r['sql']):
            e = {'top': 2, 'top_color': '#7F7F7F'} if i == 0 else {}
            if q['where'] == HOLD and q['name'] in TARGETS:
                e = dict(e, bg_color=TARGET_BG)
            left, mid = book.f(**e), book.f(align='center', **e)
            ws.write(row, 0, r['id'], mid)
            ws.write(row, 1, r['product'], book.f(num_format=PRODUCT_FORMAT, align='center', **e))
            ws.write(row, 2, r['result'], left)
            ws.write(row, 3, i + 1, book.f(num_format=ORDER_FORMAT, align='center', **e))
            ws.write(row, 4, q['where'], mid)
            ws.write(row, 5, q['name'], left)
            ws.write(row, 6, q['ms'], book.f(num_format='#,##0', **e))
            ws.write_datetime(row, 7, q['time'], book.f(num_format='hh:mm:ss.000', align='center', **e))
            ws.write(row, 8, q['line'], book.f(num_format='0', **e))
            ws.write(row, 9, q['text'], left)
            row += 1
    ws.autofilter(top, 0, row - 1, len(heads) - 1)
    ws.freeze_panes(top + 1, 3)
    return total


def split_outside(text, sep):
    """따옴표와 괄호 밖에 있는 구분자로만 나눈다."""
    out, depth, quoted, start, i = [], 0, False, 0, 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            quoted = not quoted
        elif not quoted and ch in '()':
            depth += 1 if ch == '(' else -1
        elif not quoted and depth == 0 and text[i:i + len(sep)].lower() == sep:
            out.append(text[start:i].strip())
            i += len(sep)
            start = i
            continue
        i += 1
    out.append(text[start:].strip())
    return out


def describe(kind, sql):
    """SQL 원문에서 종류, 테이블, 파라미터 값을 구한다."""
    if kind in ('commit', 'rollback'):
        return kind.upper(), '', '', ''
    text = sql.strip().rstrip(';')
    verb = text.split(None, 1)[0].lower()
    strip = lambda items: ', '.join(re.sub(r'^\w+\.(?=\w)', '', x) for x in items)
    if verb == 'insert':
        m = re.match(r'insert into (\w+) \((.*?)\) values \((.*)\)$', text, re.I | re.S)
        columns, values = split_outside(m[2], ','), split_outside(m[3], ',')
        if len(columns) != len(values):
            die('INSERT의 열 수와 값 수가 다르다: ' + sql[:200])
        # default는 DB가 정하는 값이므로 파라미터가 아니다.
        return 'INSERT', m[1], ', '.join('{}={}'.format(c, v) for c, v in zip(columns, values) if v.lower() != 'default'), sql
    head, where = (split_outside(text, ' where ') + [''])[:2]
    where = strip(split_outside(split_outside(where, ' order by ')[0], ' and '))
    if verb == 'update':
        table, sets = re.match(r'update (\w+) set (.*)$', head, re.I | re.S).groups()
        return 'UPDATE', table, '조건 {} / 변경 {}'.format(where, strip(split_outside(sets, ','))), sql
    if verb == 'select':
        return 'SELECT', re.search(r'\sfrom (\w+)', head, re.I)[1], where, sql
    die('종류를 정하지 않은 SQL이 있다: ' + sql[:200])


# (구간, SQL 이름) -> 그 SQL을 실행하는 이유. 한 요청에서 두 번 실행하고 이유가 다르면 차례대로 적는다.
ACCEPT_REASONS = {
    (BEFORE, '가격 제안 조회'): ('상품 ID 확인',),
    (BEFORE, '커밋'): ('조회 종료',),
    (HOLD, '가격 제안 조회'): ('가격 제안 확인',),
    (HOLD, '상품 조회'): ('판매 상태 확인',),
    (HOLD, '대화 조회(대화 ID)'): ('대화 당사자 확인',),
    (HOLD, RES_BUYER): ('중복 예약 확인',),
    (HOLD, RES_STATUS): ('예약 수량 확인',),
    (HOLD, '예약 저장'): ('예약 생성',),
    (HOLD, '가격 제안 수정'): ('가격 제안 수락 처리',),
    (HOLD, '커밋'): ('수락 확정',),
    (HOLD, '롤백'): ('수락 거절',),
}
PAY_REASONS = {
    (HOLD, '상품 조회'): ('판매 상태, 남은 수량 확인',),
    (HOLD, RES_STATUS): ('예약 수량 확인',),
    (HOLD, RES_BUYER): ('구매자 예약 확인', '완료 처리할 예약 확인'),
    (HOLD, '지갑 조회'): ('잔액 확인',),
    (HOLD, '주문 저장'): ('주문 생성',),
    (HOLD, '잔액 변동 저장'): ('잔액 차감 내역 저장',),
    (HOLD, CONV_BUYER): ('기존 대화 확인',),
    (HOLD, '대화 저장'): ('대화 생성',),
    (HOLD, '상품 수정'): ('남은 수량 차감',),
    (HOLD, '지갑 수정'): ('잔액 차감',),
    (HOLD, '커밋'): ('결제 확정',),
    (HOLD, '롤백'): ('결제 거절',),
}


def sheet_thread(book, name, title, requests):
    """요청마다 구간별로 실행한 SQL의 종류, 테이블, 파라미터 값, 기록 시각, 실행 시간, 원문을 적는다."""
    threads = {r['thread'] for r in requests}
    counts = {z: sum(1 for r in requests for q in r['sql'] if q['where'] == z) for z in (BEFORE, HOLD)}
    ws, top = book.sheet(name, title, [
        '서버 스레드 {:,}개가 처리한 요청 {:,}건을 스레드 번호와 요청을 받은 순서로 적었다. 배경색이 바뀌면 다음 요청이다.'.format(len(threads), len(requests)),
        '한 행이 SQL 하나이며, 요청마다 실행한 순서대로 적었다. 파라미터 값과 SQL 원문은 서버 로그(p6spy)에 기록된 값이다.',
        '주황색은 분석 대상인 예약 조회와 대화 조회이다. 1 ms보다 짧게 걸린 SQL은 실행 시간이 0으로 표시된다.',
        'SQL_ID는 서버 로그의 SQL로 계산한 값이다.',
    ] + (['이 시트의 요청은 모두 락 진입 전에 실행한 SQL이 없다.'] if not counts[BEFORE] else []),
        [25, 14, 11, 29, 24, 11, 24, 28, 72, 14, 13, 17, 150])
    heads = ['서버 스레드', '요청 ID', '상품', '거래 결과', '구간', '종류', '테이블', '설명', '파라미터 값', '기록 시각', '실행 시간(ms)', 'SQL_ID', 'SQL 원문']
    book.head(ws, top, heads)
    row, previous, shade = top + 1, None, False
    for r in sorted(requests, key=lambda x: (int(x['thread'].rsplit('-', 1)[1]), x['요청수신'][0])):
        back = '#F2F2F2' if shade else '#FFFFFF'
        shade = not shade
        reasons, seen = PAY_REASONS if r['pay'] else ACCEPT_REASONS, collections.Counter()
        for i, q in enumerate(q for q in r['sql'] if q['where'] in (BEFORE, HOLD)):
            key = (q['where'], q['name'])
            if key not in reasons or seen[key] >= len(reasons[key]):
                die('{}의 {} 구간에서 실행한 {}의 설명이 없다.'.format(r['id'], q['where'], q['name']))
            reason = reasons[key][seen[key]]
            seen[key] += 1
            e = dict(bg_color=back)
            # 요청 정보는 첫 행에만 보이게 하고, 나머지 행에는 배경과 같은 색으로 적어 필터를 걸었을 때 요청 전체가 남게 한다.
            info = e if i == 0 else dict(e, font_color=back)
            ws.write(row, 0, r['thread'], book.f(**dict(info, bold=i == 0 and r['thread'] != previous)))
            ws.write(row, 1, r['id'], book.f(align='center', **info))
            ws.write(row, 2, r['product'], book.f(num_format=PRODUCT_FORMAT, align='center', **info))
            ws.write(row, 3, r['result'], book.f(align='center', bold=r['result'] == SUCCESS, **info))
            ws.write(row, 4, q['where'], book.f(**dict(e, align='center', font_color='#548235' if q['where'] == BEFORE else '#2F5597')))
            target = q['where'] == HOLD and q['name'] in TARGETS
            x = dict(bg_color=TARGET_BG) if target else e
            kind, table, values, text = describe(q['kind'], q['text'])
            ws.write(row, 5, kind, book.f(align='center', **x))
            ws.write(row, 6, table, book.f(bold=True, **x))
            ws.write(row, 7, reason, book.f(**x))
            ws.write(row, 8, values, book.f(**x))
            ws.write_datetime(row, 9, q['time'], book.f(num_format='hh:mm:ss.000', align='center', **x))
            ws.write(row, 10, q['ms'], book.f(num_format='#,##0', bold=target, **x))
            ws.write(row, 11, q.get('sql_id', ''), book.f(**x))
            ws.write(row, 12, text, book.f(**x))
            row += 1
        previous = r['thread']
    ws.autofilter(top, 0, row - 1, len(heads) - 1)
    ws.freeze_panes(top + 1, 2)
    return counts


def sheet_plan(book, name, title, requests, plans):
    """요청이 락을 보유한 동안 실행한 SQL의 실행 계획을 SQL Developer의 조회 결과 화면(PLAN_TABLE_OUTPUT)과 같은 모양으로 적는다."""
    used = {q.get('sql_id') for r in requests for q in r['sql'] if q['where'] in (BEFORE, HOLD)}
    names = {q['sql_id']: q['name'] for r in requests for q in r['sql'] if q['where'] == HOLD and q.get('sql_id')}
    reasons = PAY_REASONS if requests[0]['pay'] else ACCEPT_REASONS
    blocks = collections.OrderedDict()
    for p in plans:
        if p['SQL_ID'] in used:
            blocks.setdefault(p['SQL_ID'], []).append(p)
    ws, row = book.sheet(name, title, [
        '측정이 끝난 뒤 SQL Developer에서 조회한 실행 계획 {}개를 화면 그대로 옮겼다.'.format(len(blocks)),
    ], [5, 92])
    mono = dict(font_name='Courier New', font_size=10)
    grid = dict(bottom=1, bottom_color='#E4E4E4')
    number = book.f(align='right', bg_color='#F0F0F0', right=1, right_color='#C8C8C8', **grid)
    line = book.f(right=1, right_color='#C8C8C8', **dict(mono, **grid))
    for sid, rows in blocks.items():
        # 3번, 4번 시트의 설명과 같은 말을 표 바로 위에 적는다.
        ws.write(row, 0, ', '.join(reasons[HOLD, names[sid]]), book.f(bold=True))
        row += 1
        head = dict(bg_color='#E4E4E4', border=1, border_color='#C8C8C8')
        ws.write(row, 0, '', book.f(**head))
        ws.write(row, 1, 'PLAN_TABLE_OUTPUT', book.f(**head))
        row += 1
        for p in rows:
            ws.write(row, 0, int(p['줄 번호']), number)
            ws.write_string(row, 1, p['PLAN_TABLE_OUTPUT'], line)
            row += 1
        row += 2
    return len(blocks)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    csv.field_size_limit(10 ** 9)
    done = os.path.dirname(os.path.abspath(__file__))
    parts = done.split(os.sep)
    if '실행결과_가공' not in parts:
        die('이 파일을 실행결과_가공 폴더 아래에 두고 실행해야 한다: ' + done)
    i = len(parts) - 1 - parts[::-1].index('실행결과_가공')
    raw = os.sep.join(parts[:i] + ['실행결과_원본'] + parts[i + 1:])
    if not os.path.isdir(raw):
        die('원본 결과 폴더가 없다: ' + raw)
    info = {r['항목']: r['값'] for r in read_csv(one_file(raw, '*_실행정보.csv'))}
    run_id, tag = info['실행 ID'], info['회원 ID 구분값(memberTag)']
    out = os.path.join(done, run_id + '_SQL실행기록집계.xlsx')
    if os.path.exists(out):
        die('출력 파일이 이미 있다: ' + out)

    plans = list(read_csv(one_file(raw, tag + '_SQL실행계획.csv')))
    requests = load_requests(one_file(done, tag + '_웹애플리케이션로그_1_원본추출.csv'), run_id)
    attach_sql(one_file(done, tag + '_DB로그_1_p6spy기록_원본추출.csv'), requests)
    attach_sql_id(one_file(raw, 'chatservice-' + tag + '.log'), requests)
    accept, pay = [r for r in requests if not r['pay']], [r for r in requests if r['pay']]

    book = Book(out)
    n1 = sheet_sql(book, '1_수락요청별SQL', '가격 제안 수락 요청의 SQL 실행 기록', accept)
    n2 = sheet_sql(book, '2_결제요청별SQL', '등록 가격 결제 요청의 SQL 실행 기록', pay)
    c3 = sheet_thread(book, '3_스레드별수락요청SQL', '서버 스레드별 가격 제안 수락 요청의 SQL', accept)
    c4 = sheet_thread(book, '4_스레드별결제요청SQL', '서버 스레드별 등록 가격 결제 요청의 SQL', pay)
    p5 = sheet_plan(book, '5_수락요청SQL실행계획', '가격 제안 수락 요청 SQL의 실행 계획', accept, plans)
    p6 = sheet_plan(book, '6_결제요청SQL실행계획', '등록 가격 결제 요청 SQL의 실행 계획', pay, plans)
    book.wb.close()

    print('저장:', out)
    print('요청: 수락 {}건(SQL {:,}개), 결제 {:,}건(SQL {:,}개)'.format(len(accept), n1, len(pay), n2))
    for label, c in (('수락', c3), ('결제', c4)):
        print('{} 요청의 구간별 SQL: 락 진입 전 {:,}개, 락 진입 후 ~ 해제 직전 {:,}개'.format(label, c[BEFORE], c[HOLD]))
    print('실행 계획: 수락 요청 SQL {}개, 결제 요청 SQL {}개'.format(p5, p6))


if __name__ == '__main__':
    main()
