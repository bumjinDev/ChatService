# -*- coding: utf-8 -*-
"""
ReentrantLock 공정·비공정 모드 비교 테스트(유형 4, 상품 30개 · 수량 부족 · 구매 수량 1~5개) 5회 종합 집계 스크립트

[하는 일]
비공정 모드 5회(rl07f~rl07j, 실행14)와 공정 모드 5회(rl08f~rl08j, 실행15)의 원본 자료를 읽어 같은 기준으로 집계하고,
Excel 파일 하나를 만든다. 원본 자료는 읽기만 하고 수정하지 않는다. 측정별 결과 Excel은 읽지 않는다.

[유형 3의 종합 집계 스크립트(실행12와실행13, 2026-12-28)와 다른 점]
- 기회 상실: 접수 순번이 30번째 이내인지로 판정하지 않는다. 최초 수량에서 접수 순서대로 구매 수량을 빼며 다시 계산해,
  성립했을 요청이 실제로 거절되었는지로 판정한다. 같은 계산을 처리 순서로도 해서 서버의 거래 결과와 같은지 확인한다.
- 순서 역전이 일어날 수 있었던 락 해제: 새 요청의 로그 시각으로 구한 횟수에, 그 방법으로 빠진 순서 역전을 더한다.
- 순서 역전별 구매 수량, 추월당한 요청이 겪은 결과, 처리 순번 구간별 시간을 추가한다.
- 서버에 도달하지 않은 요청(서버 로그에 기록이 없는 요청)은 시간 초과로 집계하고, 서버 로그를 사용하는 집계에서 제외한다.

[읽는 자료] 측정마다 「실행결과_원본」의 결과 폴더와 「테스트데이터」 폴더에서 읽는다
- chatservice-{구분값}.log            서버 로그. 요청 수신·응답, 락 상태, 대기열, 구매 수량, 자원 사용량
- {실행 ID}_JMeter요청별결과.jtl      응답 시간, 연결 시간, 응답 코드
- {구분값}_배정.csv                   요청마다 배정한 상품, 회원, 가격 제안, 구매 수량
- {구분값}_실행정보.csv               측정 시작 시각
- 종료후_DB_주문·예약·잔액·상품별수량대조.csv
- {구분값}_준비결과.csv               준비 종료 시각
- access_log-{구분값}.log             요청이 아이폰 핫스팟으로 전송되었는지 확인

[만드는 시트]
1_모드별종합            거래 정합성, 순서 역전, 응답 시간의 모드별 합계와 측정별 범위
2_측정별결과            측정 1회를 한 행으로 정리한 조건, 거래 결과, 순서 역전
3_응답시간              상품 11~30번의 응답 시간과 1초 초과, 처리 결과별 응답 시간
4_처리구간              응답 시간을 처리 구간으로 나눈 평균, 락 전달 시간, 처리 순번 구간별 시간
5_순서역전              순서 역전 1회를 한 행으로 정리, 상품별 영향, 추월한 요청의 구매 수량별 영향
6_기회상실              기회를 잃은 요청과 대신 구매한 요청 1건을 한 행으로 정리
7_추월당한요청의결과    추월당한 요청이 구매했는지, 거절되었는지, 얼마나 더 기다렸는지
8_상품별결과            상품 1개를 한 행으로 정리(10회 × 30개)
9_요청별자료            집계에 사용한 요청 1건을 한 행으로 정리
10_계산방법             값마다 사용한 자료와 계산 방법

[실행 방법] 이 스크립트가 있는 폴더에서 인자 없이 실행한다. 원본 폴더는 이 폴더의 위치를 기준으로 찾는다.

    py -V:3.13 .\\(이 파일 이름).py

출력 파일이 이미 있으면 덮어쓰지 않고 중단한다. 다른 이름으로 만들 때는 --output으로 전체 경로를 지정한다.

[필요한 패키지] xlsxwriter
"""
import argparse
import csv
import glob
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

RUNS = [('비공정', '실행14_ReentrantLock비공정_상품30개_수량부족_구매수량혼합', r) for r in ('rl07f', 'rl07g', 'rl07h', 'rl07i', 'rl07j')] + \
       [('공정', '실행15_ReentrantLock공정_상품30개_수량부족_구매수량혼합', r) for r in ('rl08f', 'rl08g', 'rl08h', 'rl08i', 'rl08j')]
MODES = ('공정', '비공정')
PRODUCTS, QUANTITY, PER_PRODUCT = 30, 30, 126
SLOW_PRODUCTS = 10        # 서버를 다시 시작한 직후라 처리가 느린 앞쪽 상품의 수. 처리 시간을 비교할 때 제외한다
LIMIT_MS = 1000           # 1초 초과를 나누는 응답 시간(ms)
TIMEOUT_MS = 10000        # JMeter의 응답 제한 시간(ms)
HOTSPOT = '118.235.'      # 아이폰 핫스팟으로 전송된 요청의 접속 주소 앞부분
ACCEPT, PAY = '가격 제안 수락', '등록 가격 결제'
UNIT_PRICE = 10000        # 등록 가격(원). 결제하는 구매자의 충전액은 「구매 수량 × 등록 가격」이다
TURN_GROUPS = ((1, 1), (2, 14), (15, 42), (43, 84), (85, 126))    # 처리 순번 구간

EVENT = re.compile(r'요청ID=(\S+) 단계=(\S+) \| ?(.*?)nanoTime=(\d+)')
THREAD = re.compile(r'\[(http-nio-\S+?)\]')
RESOURCE = re.compile(r'작업스레드사용중=(\d+).*?커넥션사용중=(\d+).*?커넥션대기스레드=(\d+)')
STEPS = ('요청수신', '락요청상태로그', '요청시대기열로그', '락획득상태로그', '획득시대기열로그', '락해제상태로그', '해제시대기열로그', '요청응답')
QUANTITY_STEPS = ('결제시작', '수락시작')    # 요청수량을 기록하는 단계


def percentile(values, p):
    """백분위수. 두 값 사이는 직선으로 보간한다."""
    v = sorted(values)
    x = (len(v) - 1) * p
    i = int(x)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (x - i)


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def one(pattern):
    found = [p for p in glob.glob(pattern) if not os.path.basename(p).startswith('~$')]
    if len(found) != 1:
        raise SystemExit(f'[중단] 파일이 {len(found)}개임(1개여야 함): {pattern}')
    return found[0]


def field(text, name):
    m = re.search(name + r'=(\S+)', text)
    return m.group(1) if m else None


def replay(order, quantity):
    """order의 순서대로 최초 수량에서 구매 수량을 뺀다. 남은 수량보다 많이 요청하면 전체를 거절한다.
    반환: 성립하는 요청의 집합, 요청마다 차례가 왔을 때 거래할 수 있는 수량"""
    left, good, before = QUANTITY, set(), {}
    for k in order:
        before[k] = left
        if quantity[k] <= left:
            left -= quantity[k]
            good.add(k)
    return good, before


def queue_of(text):
    q = field(text, '대기열')
    return [] if q in (None, '-') else q.split(',')


# ----------------------------------------------------------------------------------------------------------------------
# 측정 1회 집계
# ----------------------------------------------------------------------------------------------------------------------
def read_run(args):
    base, mode, folder, tag = args
    raw = os.path.join(base, '실행결과_원본', folder, f'상품당{PER_PRODUCT}건_{tag}')
    # 로그인 단계에서 중단되어 거래 요청을 보내지 않은 실행의 JTL이 함께 있을 수 있으므로, 실행정보 CSV의 실행 ID로 찾는다
    info = {r[0]: r[1] for r in csv.reader(open(os.path.join(raw, f'{tag}_실행정보.csv'), encoding='utf-8-sig')) if len(r) > 1}
    run_id = info['실행 ID']
    jtl = one(glob.escape(os.path.join(raw, run_id)) + '_JMeter요청별결과.jtl')

    # 서버 로그. 로그에는 같은 날의 앞선 측정도 들어 있으므로 실행 ID가 같은 줄만 사용한다
    log, thread, logged, resource, started = defaultdict(dict), {}, {}, [], None
    key, start_key = ('실행ID=' + run_id).encode(), b'Started ChatServiceApplication'
    with open(os.path.join(raw, f'chatservice-{tag}.log'), 'rb') as f:
        for line in f:
            if key not in line:
                if start_key in line:
                    started = line[:19].decode()
                continue
            text = line.decode('utf-8', 'replace')
            m = EVENT.search(text)
            if m and m.group(2) in QUANTITY_STEPS:
                logged[m.group(1)] = int(field(m.group(3), '요청수량'))
            if m and m.group(2) in STEPS:
                log[m.group(1)][m.group(2)] = (int(m.group(4)) / 1e6, m.group(3))
                if m.group(2) == '락획득상태로그':
                    thread[m.group(1)] = THREAD.search(text).group(1)
            m = RESOURCE.search(text)
            if m:
                resource.append(tuple(map(int, m.groups())))

    jmeter = {r['traceRequestId']: r for r in read_csv(jtl) if r['traceRequestId']}
    assign = {r['traceRequestId']: r for r in read_csv(os.path.join(raw, f'{tag}_배정.csv'))}
    if not (len(jmeter) == len(assign) == PRODUCTS * PER_PRODUCT):
        raise SystemExit(f'[중단] {tag}: 요청 수가 {PRODUCTS * PER_PRODUCT}건이 아님(JTL {len(jmeter)}, 배정 {len(assign)})')
    everything = dict(assign)
    unreached = [k for k in assign if not log[k]]        # 서버 로그에 기록이 없는 요청
    assign = {k: a for k, a in assign.items() if log[k]}
    missing = [k for k in assign if any(s not in log[k] for s in STEPS)]
    if missing:
        raise SystemExit(f'[중단] {tag}: 서버 로그의 단계가 빠진 요청 {len(missing)}건. 예: {missing[:3]}')
    if any(jmeter[k]['responseCode'] in ('200', '201', '409') for k in unreached):
        raise SystemExit(f'[중단] {tag}: 서버 로그에 없는데 응답을 받은 요청이 있음: {unreached}')
    quantity = {k: int(a['quantity']) for k, a in assign.items()}
    different = [k for k in assign if logged.get(k) != quantity[k]]
    if different:
        raise SystemExit(f'[중단] {tag}: 서버 로그의 요청수량이 배정 파일과 다른 요청 {len(different)}건. 예: {different[:3]}')

    at = lambda k, s: log[k][s][0]
    lock_modes = {field(log[k][s][1], '잠금모드') for k in assign for s in ('락요청상태로그', '락획득상태로그', '락해제상태로그')}
    if lock_modes != {mode}:
        raise SystemExit(f'[중단] {tag}: 서버 로그의 잠금 모드가 {lock_modes}임')
    ok = {k: field(log[k]['락해제상태로그'][1], '거래결과') == '성립' for k in assign}

    by_product = defaultdict(list)
    for k, a in assign.items():
        by_product[int(a['productId'])].append(k)
    requests, products, passes = [], [], []
    for no, pid in enumerate(sorted(by_product), 1):
        ks = by_product[pid]
        turn = sorted(ks, key=lambda k: at(k, '락획득상태로그'))        # 락을 획득한 순서
        received = sorted(ks, key=lambda k: at(k, '요청수신'))
        by_thread = defaultdict(list)
        for k in ks:
            by_thread[thread[k]].append(k)

        def waiting(k, step):
            """대기열 로그의 스레드를, 그 시점에 그 스레드가 처리하던 요청으로 바꾼다."""
            t, out = at(k, step), []
            for name in queue_of(log[k][step][1]):
                c = [x for x in by_thread[name] if at(x, '락요청상태로그') <= t <= at(x, '락획득상태로그')]
                out.append(c[0] if c else None)
            return out

        # 접수 순서: 락을 획득한 순서대로 대기열 로그를 읽어 처음 나타난 순서. 대기열을 거치지 않은 요청은 락을 획득한 때를 접수로 본다
        order, seen, handover, releases, chances, unseen, unsure = [], set(), [], 0, 0, 0, set()

        def admit(k):
            if k is not None and k not in seen:
                seen.add(k)
                order.append(k)

        admit(turn[0])
        passed_by, extra, handed = Counter(), Counter(), {}
        for i, k in enumerate(turn):
            for x in waiting(k, '획득시대기열로그'):
                admit(x)
            queue = waiting(k, '해제시대기열로그')
            for x in queue:
                admit(x)
            if i + 1 == len(turn):
                break
            nxt, released = turn[i + 1], at(k, '해제시대기열로그')
            if queue:
                releases += 1
                handed[nxt] = at(nxt, '락획득상태로그') - released
                handover.append(handed[nxt])
                # 대기 요청이 있는 상태에서 락이 해제된 뒤, 다음 요청이 획득하기 전에 새 요청이 락을 요청했는지 확인한다
                new = any(released <= at(x, '요청시대기열로그') < at(nxt, '락획득상태로그') for x in ks)
                chances += new
                if queue[0] != nxt:
                    unseen += not new        # 추월한 요청의 로그가 해제 직전 로그보다 먼저 기록되어 위 조건에서 빠진 순서 역전
                    late = [x for x in waiting(nxt, '획득시대기열로그') if x is not None and x not in seen]
                    if late:
                        unsure.update([nxt] + late)        # 추월한 요청과 같은 사이에 대기열에 들어와 접수 순서를 구분할 수 없는 요청
                    passed = [x for x in queue if x != nxt]
                    passed_by.update(passed)
                    hold_nxt = at(nxt, '락해제상태로그') - at(nxt, '락획득상태로그')
                    for x in passed:
                        extra[x] += hold_nxt
                    passes.append([no, nxt, None, i + 2, len(passed), hold_nxt, ok[nxt], quantity[nxt]])
            admit(nxt)
        rank = {k: i for i, k in enumerate(order, 1)}
        if len(rank) != len(ks):
            raise SystemExit(f'[중단] {tag}: 상품 {no}번의 접수 순서를 {len(rank)}건만 구함')
        for p in passes:
            if p[0] == no:
                p[2] = rank[p[1]]
        sold = sum(ok[k] for k in ks)
        expect, left_expect = replay(order, quantity)        # 접수 순서대로 처리했을 때
        actual, left_actual = replay(turn, quantity)         # 실제로 처리한 순서
        if actual != {k for k in ks if ok[k]}:
            raise SystemExit(f'[중단] {tag}: 상품 {no}번에서 처리 순서로 계산한 결과가 서버의 거래 결과와 다름')
        by_receive, _ = replay(received, quantity)           # 서버가 수신한 순서대로 처리했을 때
        last_expect = max(rank[k] for k in expect)
        left_end = QUANTITY - sum(quantity[k] for k in expect)
        if unsure and not (min(rank[k] for k in unsure) > last_expect and left_end == 0):
            print(f'[확인 필요] {tag}: 상품 {no}번은 접수 순서를 구분할 수 없는 요청이 기회 상실 판정에 영향을 줄 수 있음')
        recv_rank = {k: i for i, k in enumerate(received, 1)}
        turn_rank = {k: i for i, k in enumerate(turn, 1)}
        last_ok = max(i for i, k in enumerate(turn) if ok[k])
        rows = []
        for k in turn:
            t = [at(k, s) for s in ('요청수신', '락요청상태로그', '락획득상태로그', '락해제상태로그', '요청응답')]
            j = jmeter[k]
            rows.append(dict(
                run=tag, mode=mode, no=no, pid=pid, id=k, type=assign[k]['requestTypeName'], ok=ok[k], code=field(log[k]['요청응답'][1], '오류코드'),
                recv=recv_rank[k], rank=rank[k], turn=turn_rank[k], passed=passed_by[k], extra=extra[k], handed=handed.get(k), quantity=quantity[k], expect=k in expect,
                left=left_actual[k], left_expect=left_expect[k], lost=k in expect and not ok[k], gained=k not in expect and ok[k], unsure=k in unsure,
                elapsed=int(j['elapsed']), connect=int(j['Connect']), http=j['responseCode'],
                before=t[1] - t[0], wait=t[2] - t[1], hold=t[3] - t[2], after=t[4] - t[3], outside=int(j['elapsed']) - (t[4] - t[0])))
        requests += rows
        reserved = any(r['ok'] and r['type'] == ACCEPT for r in rows)
        products.append(dict(
            run=tag, mode=mode, no=no, pid=pid, reserved=reserved, sold=sold, rejected=len(ks) - sold, releases=releases, chances=chances + unseen, unseen=unseen, expected=len(expect),
            sold_quantity=sum(quantity[k] for k in ks if ok[k]), sent=len(ks), unsure=len(unsure),
            lost_quantity=sum(r['quantity'] for r in rows if r['lost']), gained=sum(r['gained'] for r in rows),
            passes=sum(p[0] == no for p in passes), passed=len(passed_by), lost=sum(r['lost'] for r in rows), handover=handover,
            first=at(received[0], '요청수신'), end=at(turn[-1], '락해제상태로그'),
            work=at(turn[-1], '락해제상태로그') - at(turn[0], '락획득상태로그'),
            sold_out=at(turn[last_ok], '락해제상태로그') - at(turn[0], '락획득상태로그'),
            hold_ok=mean(r['hold'] for r in rows if r['ok']), hold_no=mean(r['hold'] for r in rows if not r['ok']),
            hold_no_sum=sum(r['hold'] for r in rows if not r['ok']), over=sum(r['elapsed'] > LIMIT_MS for r in rows),
            before=mean(r['before'] for r in rows), elapsed=mean(r['elapsed'] for r in rows),
            early_rejected=sum(not ok[k] for k in by_receive)))
    for i, p in enumerate(products[:-1]):
        p['overlap'] = p['end'] > products[i + 1]['first']
    products[-1]['overlap'] = False

    # 종료 후 DB와 서버 로그의 대조. 요청마다 주문, 예약, 결제하는 구매자의 잔액을 비교한다
    orders = {r['REQUEST_ID'] for r in read_csv(os.path.join(raw, '종료후_DB_주문.csv'))}
    offers = {r['OFFER_ID'] for r in read_csv(os.path.join(raw, '종료후_DB_예약.csv'))}
    wallet = {r['MEMBER_ID']: int(float(r['BALANCE'])) for r in read_csv(os.path.join(raw, '종료후_DB_잔액.csv'))}
    mismatch = 0
    for k in unreached:        # 서버에 도달하지 않은 요청은 주문·예약이 없고 잔액이 그대로여야 한다
        a = everything[k]
        mismatch += a['businessRequestId'] in orders if a['requestType'] == 'pay' else a['offerId'] in offers
        mismatch += a['requestType'] == 'pay' and wallet.get(a['senderMemberId']) != int(a['quantity']) * UNIT_PRICE
    for k, a in assign.items():
        if a['requestType'] == 'pay':
            mismatch += (a['businessRequestId'] in orders) != ok[k]
            mismatch += wallet.get(a['senderMemberId']) != (0 if ok[k] else quantity[k] * UNIT_PRICE)
        else:
            mismatch += (a['offerId'] in offers) != ok[k]
    mismatch += len(orders) != sum(ok[k] for k, a in assign.items() if a['requestType'] == 'pay')
    mismatch += len(offers) != sum(ok[k] for k, a in assign.items() if a['requestType'] == 'accept')
    stock = read_csv(os.path.join(raw, '종료후_DB_상품별수량대조.csv'))
    over_sale = sum(int(r['ORDER_PLUS_VALID_RSV']) > int(r['INITIAL_QUANTITY']) for r in stock)

    data = os.path.join(base, '테스트데이터', folder)
    prepared = [p for pat in ('/', '/*/') for p in glob.glob(glob.escape(data) + pat + f'{tag}_준비결과.csv')]
    prep = {r[0]: r[1] for r in csv.reader(open(prepared[0], encoding='utf-8-sig')) if len(r) > 1}
    t_prep, t_start = datetime.fromisoformat(prep['준비 종료 시각']), datetime.fromisoformat(info['테스트 시작 시각'])

    # 접근 로그. 거래 요청이 들어온 시각(시:분)의 결제·수락 요청이 모두 핫스팟 주소에서 왔는지 확인한다
    burst = datetime.fromisoformat(info['요청 발생 시작 예정 시각'])
    minutes = {burst.replace(second=0, microsecond=0).timestamp() + 60 * i for i in range(-1, 4)}
    stamps = {datetime.fromtimestamp(m, burst.tzinfo).strftime('%d/') + datetime.fromtimestamp(m, burst.tzinfo).strftime('%b') +
              datetime.fromtimestamp(m, burst.tzinfo).strftime('/%Y:%H:%M') for m in minutes}
    hot = other = 0
    for line in open(os.path.join(raw, f'access_log-{tag}.log'), encoding='utf-8', errors='replace'):
        m = re.search(r'\[(\d+/\w+/\d+:\d+:\d+)', line)
        if m and m.group(1) in stamps and re.search(r'POST /ChatService/api/(orders|offers/\d+/accept) ', line):
            hot, other = (hot + 1, other) if line.startswith(HOTSPOT) else (hot, other + 1)

    summary = dict(
        run=tag, mode=mode, run_id=run_id, server=started, prep=t_prep, start=t_start, gap=(t_start - t_prep).total_seconds() / 60,
        accept_ok=sum(ok[k] for k, a in assign.items() if a['requestType'] == 'accept'), pay_ok=sum(ok[k] for k, a in assign.items() if a['requestType'] == 'pay'),
        rejected=sum(not v for v in ok.values()), over_sale=over_sale, mismatch=mismatch,
        connect_fail=sum(x['responseCode'] not in ('200', '201', '409') and int(x['elapsed']) < TIMEOUT_MS for x in jmeter.values()),
        timeout=sum(int(x['elapsed']) >= TIMEOUT_MS for x in jmeter.values()), unreached=len(unreached),
        response_diff=sum((r['http'] in ('200', '201')) != r['ok'] for r in requests), codes=dict(Counter(r['code'] for r in requests if not r['ok'])),
        hot=hot, other=other, threads=max(r[0] for r in resource), connections=max(r[1] for r in resource), connection_wait=max(r[2] for r in resource))
    return summary, products, requests, [[tag, mode] + p for p in passes]


# ----------------------------------------------------------------------------------------------------------------------
# Excel
# ----------------------------------------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, book, fmt, name, title, notes, widths):
        self.ws, self.f, self.r = book.add_worksheet(name), fmt, 0
        self.ws.hide_gridlines(2)
        for c, w in enumerate(widths):
            self.ws.set_column(c, c, w)
        self.ws.write_string(0, 0, title, fmt['title'])
        for i, n in enumerate(notes, 1):
            self.ws.write_string(i, 0, n, fmt['note'])
        self.r = len(notes) + 2

    def table(self, name, head, rows, kinds, total=()):
        """head: 열 이름, kinds: 열마다 서식(t 글, i 정수, 1·2·3 소수 자릿수, p 비율), total: 굵게 표시할 행 번호(0부터)"""
        if name:
            self.ws.write_string(self.r, 0, name, self.f['sub'])
            self.r += 1
        for c, h in enumerate(head):
            self.ws.write_string(self.r, c, h, self.f['head'])
        first = self.r
        self.ws.set_row(self.r, 32)
        for n, row in enumerate(rows):
            self.r += 1
            for c, (v, k) in enumerate(zip(row, kinds)):
                fmt = self.f[k + ('b' if n in total else '')]
                if v is None or v == '':
                    self.ws.write_blank(self.r, c, None, fmt)
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    self.ws.write_number(self.r, c, v, fmt)
                else:
                    self.ws.write_string(self.r, c, str(v), self.f['t' + ('b' if n in total else '')])
        last = self.r
        self.r += 3
        return first, last


def formats(book):
    base = {'font_name': '맑은 고딕', 'font_size': 10, 'valign': 'vcenter'}
    f = {'title': book.add_format({**base, 'bold': True, 'font_size': 14}), 'note': book.add_format({**base, 'font_color': '#555555'}),
         'sub': book.add_format({**base, 'bold': True, 'font_size': 11}),
         'head': book.add_format({**base, 'bold': True, 'bg_color': '#DCE6F1', 'border': 1, 'border_color': '#BFBFBF', 'text_wrap': True, 'align': 'center'})}
    for k, nf in {'t': None, 'i': '#,##0', '1': '#,##0.0', '2': '#,##0.00', '3': '0.000', 'p': '0.0%', 'q': '0.00%'}.items():
        for b in ('', 'b'):
            d = {**base, 'border': 1, 'border_color': '#D9D9D9'}
            if nf:
                d['num_format'] = nf
            if b:
                d.update(bold=True, bg_color='#F2F2F2')
            f[k + b] = book.add_format(d)
    return f


def span(values, digits=0):
    v = list(values)
    return f'{min(v):,.{digits}f}~{max(v):,.{digits}f}'


def response_row(rows):
    e, over = [r['elapsed'] for r in rows], [r for r in rows if r['elapsed'] > LIMIT_MS]
    ok = [r for r in rows if r['ok']]
    excess = [r['elapsed'] - LIMIT_MS for r in over]
    n_ok, n_no = sum(r['ok'] for r in over), sum(not r['ok'] for r in over)
    return [len(rows), mean(e), percentile(e, .5), percentile(e, .95), percentile(e, .99), max(e), len(over), len(over) / len(rows),
            len(ok), n_ok, n_ok / len(ok), len(rows) - len(ok), n_no, n_no / (len(rows) - len(ok)), mean(excess), max(excess) if excess else None]


def segment_row(rows):
    return [len(rows)] + [mean(r[k] for r in rows) for k in ('elapsed', 'outside', 'before', 'wait', 'hold', 'after')] + \
           [sum(r['wait'] for r in rows) / sum(r['elapsed'] for r in rows)]


def write(path, results):
    import xlsxwriter
    S = [r[0] for r in results]
    P = [p for r in results for p in r[1]]
    Q = [q for r in results for q in r[2]]
    V = [v for r in results for v in r[3]]        # 측정, 모드, 상품, 추월한 요청, 접수 순번, 처리 순번, 추월당한 요청 수, 락 보유, 성립, 구매 수량
    late = lambda rows: [x for x in rows if x['no'] > SLOW_PRODUCTS]
    of = lambda rows, **kw: [x for x in rows if all(x[k] == v for k, v in kw.items())]
    tags = [s['run'] for s in S]
    order = [t for m in MODES for t in tags if of(S, run=t)[0]['mode'] == m]
    product_of = {(p['run'], p['no']): p for p in P}
    book = xlsxwriter.Workbook(path)
    fmt = formats(book)
    rng = f'상품 {SLOW_PRODUCTS + 1}~{PRODUCTS}번'
    col = lambda fn: [fn(m) for m in MODES]
    total = lambda key: col(lambda m: sum(p[key] for p in of(P, mode=m)))
    run_total = lambda key: col(lambda m: sum(x[key] for x in of(S, mode=m)))

    # 1
    s = Sheet(book, fmt, '1_모드별종합', '공정 모드와 비공정 모드의 5회 종합 비교(요청마다 구매 수량 1~5개)',
              [f'측정 1회마다 상품 {PRODUCTS}개에 {PER_PRODUCT}건씩 {PRODUCTS * PER_PRODUCT:,}건을 전송했다. 상품마다 최초 수량은 {QUANTITY}개이고, 126건의 구매 수량 합계는 302개다.',
               f'처리 시간은 {rng}, 거래 정합성과 순서 역전은 상품 1~{PRODUCTS}번 전체로 집계했다. 서버에 도달하지 않은 요청은 서버 로그를 사용하는 집계에서 제외했다.'], [66, 26, 26])
    s.table('거래 정합성(5회 합계)', ['항목'] + list(MODES), [
        ['거래 성립(건)'] + col(lambda m: sum(x['accept_ok'] + x['pay_ok'] for x in of(S, mode=m))),
        ['성립한 거래의 구매 수량 합계(개)'] + total('sold_quantity'),
        ['수량 부족 거절(건)'] + run_total('rejected'),
        ['최초 수량을 초과해 판매한 상품(개)'] + run_total('over_sale'),
        ['종료 후 DB와 서버 로그의 불일치(건)'] + run_total('mismatch'),
        ['연결 실패(건)'] + run_total('connect_fail'),
        ['응답 제한 시간 초과(건)'] + run_total('timeout'),
        ['시간 초과 가운데 서버에 도달하지 않은 요청(건)'] + run_total('unreached')], 'tii')
    s.table('순서 역전과 기회 상실(5회 합계)', ['항목'] + list(MODES), [
        ['대기 요청이 있는 상태의 락 해제(회)'] + total('releases'),
        ['순서 역전이 일어날 수 있었던 락 해제(회)'] + total('chances'),
        ['순서 역전(회)'] + total('passes'),
        ['추월당한 요청(건, 한 요청이 여러 번 추월당해도 1건)'] + total('passed'),
        ['접수 순서대로 처리했을 때 성립하는 거래(건)'] + total('expected'),
        ['기회 상실(건)'] + total('lost'),
        ['기회를 잃은 요청의 구매 수량 합계(개)'] + total('lost_quantity'),
        ['기회 획득(건)'] + total('gained'),
        ['기회 상실이 생긴 상품(개)'] + col(lambda m: sum(p['lost'] > 0 for p in of(P, mode=m))),
        ['서버 수신 순서대로 처리했다면 성립했을 요청 중 거절된 요청(건, 락 요청 전의 순서)'] + total('early_rejected')], 'tii')
    s.table('기회 상실의 비율', ['항목'] + list(MODES), [
        ['기회 상실 ÷ 접수 순서대로 처리했을 때 성립하는 거래'] + col(lambda m: sum(p['lost'] for p in of(P, mode=m)) / sum(p['expected'] for p in of(P, mode=m)))], 'tqq')
    rr = {m: response_row(late(of(Q, mode=m))) for m in MODES}
    s.table(f'응답 시간({rng}, 5회의 요청을 합해 계산)', ['항목'] + list(MODES), [
        ['요청 수(건)'] + [rr[m][0] for m in MODES], ['평균(ms)'] + [rr[m][1] for m in MODES], ['P50(ms)'] + [rr[m][2] for m in MODES],
        ['P95(ms)'] + [rr[m][3] for m in MODES], ['P99(ms)'] + [rr[m][4] for m in MODES], ['1초 초과(건)'] + [rr[m][6] for m in MODES],
        ['성립한 요청 중 1초 초과(건)'] + [rr[m][9] for m in MODES], ['거절된 요청 중 1초 초과(건)'] + [rr[m][12] for m in MODES],
        ['1초 초과가 나온 상품(개, 모드마다 100개 중)'] + col(lambda m: sum(p['over'] > 0 for p in late(of(P, mode=m)))),
        ['1초를 초과한 시간의 평균(ms)'] + [rr[m][14] for m in MODES]], 'tii')
    s.table('1초 초과의 비율', ['항목'] + list(MODES), [
        ['전체 요청 중'] + [rr[m][7] for m in MODES], ['성립한 요청 중'] + [rr[m][10] for m in MODES], ['거절된 요청 중'] + [rr[m][13] for m in MODES]], 'tpp')
    lq = {t: late(of(Q, run=t)) for t in tags}
    lp = {t: late(of(P, run=t)) for t in tags}
    mt = lambda m: [t for t in tags if of(S, run=t)[0]['mode'] == m]
    s.table(f'측정별 값의 최솟값~최댓값({rng})', ['항목'] + list(MODES), [
        ['평균 응답 시간(ms)'] + col(lambda m: span(mean(r['elapsed'] for r in lq[t]) for t in mt(m))),
        ['평균 락 대기 시간(ms)'] + col(lambda m: span(mean(r['wait'] for r in lq[t]) for t in mt(m))),
        ['1초 초과 비율(%)'] + col(lambda m: span((100 * mean(r['elapsed'] > LIMIT_MS for r in lq[t]) for t in mt(m)), 1)),
        ['평균 락 전달 시간(ms)'] + col(lambda m: span((mean(h for p in lp[t] for h in p['handover']) for t in mt(m)), 3)),
        ['상품당 평균 성립 건수(건)'] + col(lambda m: span((mean(p['sold'] for p in lp[t]) for t in mt(m)), 2))], 'ttt')

    # 2
    s = Sheet(book, fmt, '2_측정별결과', '측정별 조건과 거래 결과, 순서 역전(상품 1~30번)',
              ['시각은 한국 시각이다. 준비 종료와 측정 시작은 노트북, 서버 시작은 미니PC의 시계를 기준으로 한다.'],
              [10, 9, 26, 20, 20, 20, 13] + [11] * 26)
    s.table(None, ['측정', '잠금 모드', '실행 ID', '서버 시작', '준비 종료', '측정 시작', '준비 후 경과(분)', '성립(건)', '성립: 결제', '성립: 수락', '성립한 구매 수량(개)', '거절(건)', '초과 판매 상품(개)',
                   'DB 불일치(건)', '연결 실패(건)', '시간 초과(건)', '서버에 도달하지 않은 요청(건)', '핫스팟으로 수신(건)', '다른 주소로 수신(건)', '역전 가능 락 해제(회)', '그중 로그 시각으로 빠졌던 순서 역전(회)', '순서 역전(회)', '추월당한 요청(건)',
                   '접수 순서대로일 때 성립(건)', '기회 상실(건)', '기회를 잃은 요청의 구매 수량(개)', '기회 획득(건)', '접수 순서를 구분할 수 없는 요청(건)', '수신 순서대로면 성립했을 요청 중 거절(건)', '작업 스레드 최대(개)', '커넥션 사용 최대(개)', '커넥션 대기 최대(개)'],
            [[x['run'], x['mode'], x['run_id'], (x['server'] or '').replace('T', ' '), x['prep'].strftime('%Y-%m-%d %H:%M:%S'), x['start'].strftime('%Y-%m-%d %H:%M:%S'), x['gap'],
              x['pay_ok'] + x['accept_ok'], x['pay_ok'], x['accept_ok'], sum(p['sold_quantity'] for p in of(P, run=t)), x['rejected'], x['over_sale'], x['mismatch'], x['connect_fail'], x['timeout'], x['unreached'], x['hot'], x['other']] +
             [sum(p[k] for p in of(P, run=t)) for k in ('chances', 'unseen', 'passes', 'passed', 'expected', 'lost', 'lost_quantity', 'gained', 'unsure', 'early_rejected')] + [x['threads'], x['connections'], x['connection_wait']]
             for t in order for x in of(S, run=t)], 'tttttt1' + 'i' * 25)

    # 3
    head = ['구분', '잠금 모드', '요청 수(건)', '평균(ms)', 'P50(ms)', 'P95(ms)', 'P99(ms)', '최대(ms)', '1초 초과(건)', '1초 초과 비율', '성립(건)', '성립 중 1초 초과(건)', '성립 중 비율',
            '거절(건)', '거절 중 1초 초과(건)', '거절 중 비율', '초과 시간 평균(ms)', '초과 시간 최대(ms)']
    kinds = 'tti' + 'iiiiii' + 'p' + 'iip' + 'iip' + 'ii'
    s = Sheet(book, fmt, '3_응답시간', '응답 시간과 1초 초과', ['응답 시간은 JMeter가 요청을 보내기 시작한 때부터 응답을 모두 받을 때까지의 시간이다.',
                                                        '1초를 초과한 시간은 응답 시간에서 1,000 ms를 뺀 값이며, 1초를 넘은 요청만으로 계산했다. 서버에 도달하지 않은 요청은 제외했다.'], [16, 10] + [11] * 16)
    for name, sel in ((f'{rng}(처리 시간의 비교 기준)', late), (f'상품 1~{PRODUCTS}번 전체', lambda x: x)):
        rows = [[t, of(S, run=t)[0]['mode']] + response_row(sel(of(Q, run=t))) for t in order] + [[f'{m} 5회 합계', m] + response_row(sel(of(Q, mode=m))) for m in MODES]
        s.table(name, head, rows, kinds, total=(len(order), len(order) + 1))
    rows = []
    for label, sel in [(t, dict(run=t)) for t in order] + [(f'{m} 5회 합계', dict(mode=m)) for m in MODES]:
        for good, name in ((True, '성립'), (False, '거절')):
            e = [r['elapsed'] for r in late(of(Q, **sel)) if r['ok'] == good]
            rows.append([label, of(S, **sel)[0]['mode'], name, len(e), mean(e), percentile(e, .5), percentile(e, .95), percentile(e, .99), max(e)])
    s.table(f'처리 결과별 응답 시간({rng})', ['구분', '잠금 모드', '처리 결과', '요청 수(건)', '평균(ms)', 'P50(ms)', 'P95(ms)', 'P99(ms)', '최대(ms)'], rows, 'ttt' + 'i' * 6, total=range(len(rows) - 4, len(rows)))
    s.table(f'1초 초과가 나온 상품({rng})', ['측정', '잠금 모드', '상품 번호', '1초 초과(건)', '상품의 요청 수(건)', '평균 응답 시간(ms)'],
            [[p['run'], p['mode'], p['no'], p['over'], p['sent'], p['elapsed']] for t in order for p in lp[t] if p['over']], 'ttiiii')
    slow = [q for q in Q if q['connect'] >= 900]
    s.table('연결에 0.9초 이상 걸린 요청(상품 1~30번)', ['측정', '잠금 모드', '상품 번호', '요청 ID', '연결 시간(ms)', '응답 시간(ms)'],
            [[q['run'], q['mode'], q['no'], q['id'], q['connect'], q['elapsed']] for q in slow], 'ttitii')

    # 4
    s = Sheet(book, fmt, '4_처리구간', f'응답 시간을 처리 구간으로 나눈 평균과 락 전달 시간({rng})',
              ['응답 시간 = 서버 밖 시간 + 락 요청 전 처리 + 락 대기 + 락 보유 + 락 해제 후 처리'], [18, 12] + [13] * 9)
    head = ['측정', '잠금 모드', '요청 수(건)', '응답 시간', '서버 밖 시간', '락 요청 전 처리', '락 대기', '락 보유', '락 해제 후 처리', '락 대기의 비중']
    for name, sel in (('전체 요청(평균, ms)', lambda r: True), ('1초를 넘은 요청(평균, ms)', lambda r: r['elapsed'] > LIMIT_MS)):
        rows = [[t, of(S, run=t)[0]['mode']] + segment_row([r for r in lq[t] if sel(r)]) for t in order if any(sel(r) for r in lq[t])] + \
               [[f'{m} 5회 합계', m] + segment_row([r for r in late(of(Q, mode=m)) if sel(r)]) for m in MODES]
        s.table(name, head, rows, 'tti' + '1' * 4 + '2' + '1' + 'p', total=(len(rows) - 2, len(rows) - 1))
    s.table('락 전달 시간과 상품 하나의 처리 시간', ['측정', '잠금 모드', '대기 요청이 있는 락 해제(회)', '락 전달 평균(ms)', '락 전달 P50(ms)', '상품당 락 보유 합계 평균(ms)', '상품당 락 전달 합계 평균(ms)', '마지막 거래 성립까지 평균(ms)', '이후 남은 요청 거절까지 평균(ms)'],
            [[t, of(S, run=t)[0]['mode'], sum(len(p['handover']) for p in lp[t]), mean(h for p in lp[t] for h in p['handover']), percentile([h for p in lp[t] for h in p['handover']], .5),
              sum(r['hold'] for r in lq[t]) / len(lp[t]), mean(sum(p['handover']) for p in lp[t]),
              mean(p['sold_out'] for p in lp[t]), mean(p['work'] - p['sold_out'] for p in lp[t])] for t in order] +
            [[f'{m} 5회 합계', m, sum(len(p['handover']) for p in x), mean(h for p in x for h in p['handover']), percentile([h for p in x for h in p['handover']], .5),
              sum(r['hold'] for r in late(of(Q, mode=m))) / len(x), mean(sum(p['handover']) for p in x), mean(p['sold_out'] for p in x), mean(p['work'] - p['sold_out'] for p in x)] for m in MODES for x in [late(of(P, mode=m))]],
            'tti33i1ii', total=(len(order), len(order) + 1))
    rows = []
    for m in MODES:
        for a, b in TURN_GROUPS:
            g = [r for r in late(of(Q, mode=m)) if a <= r['turn'] <= b]
            by_run = lambda key: span((mean(r[key] for r in g if r['run'] == t) for t in mt(m)), 2)
            hand = {t: [r['handed'] for r in g if r['run'] == t and r['handed'] is not None] for t in mt(m)}
            every = [h for v in hand.values() for h in v]
            rows.append([m, f'{a}번째' if a == b else f'{a}~{b}번째', len(g), sum(r['ok'] for r in g), mean(r['wait'] for r in g), by_run('wait'), mean(r['hold'] for r in g), by_run('hold'),
                         mean(every), span((mean(v) for v in hand.values() if v), 3) if every else ''])
    s.table('처리 순번 구간별 시간(5회의 요청을 합해 계산, 범위는 측정별 평균의 최솟값~최댓값)', ['잠금 모드', '처리 순번', '요청 수(건)', '성립(건)', '락 대기 평균(ms)', '락 대기 범위(ms)', '락 보유 평균(ms)', '락 보유 범위(ms)', '락 전달 평균(ms)', '락 전달 범위(ms)'], rows, 'ttii2t2t3t')

    # 5
    s = Sheet(book, fmt, '5_순서역전', '순서 역전 1회마다 1행(상품 1~30번)', ['공정 모드에서는 순서 역전이 일어나지 않았다.' if not any(v[1] == '공정' for v in V) else '',
                                                                   '한 상품에서 순서 역전이 두 번 일어나면 기회 상실을 역전마다 나눌 수 없으므로 아래의 상품별 영향으로 확인한다.'], [10, 11, 10, 24, 18, 12, 12, 14, 34, 16, 34, 14])
    s.table(None, ['측정', '잠금 모드', '상품 번호', '추월한 요청', '추월한 요청의 구매 수량(개)', '접수 순번', '처리 순번', '추월당한 요청(건)', '추월한 요청의 락 보유(ms)', '추월한 요청의 결과'],
            [[v[0], v[1], v[2], v[3], v[9], v[4], v[5], v[6], v[7], '성립' if v[8] else '거절'] for v in V], 'ttitiiii1t')
    say = lambda rows: ', '.join(f"{r['id']}({r['quantity']}개, 접수 {r['rank']}번째)" for r in sorted(rows, key=lambda r: r['rank']))
    hit = [p for t in order for p in of(P, run=t) if p['passes']]
    s.table('순서 역전이 일어난 상품별 영향', ['측정', '잠금 모드', '상품 번호', '추월한 요청의 구매 수량(개)', '순서 역전(회)', '추월당한 요청(건)', '기회 상실(건)', '기회를 잃은 요청의 구매 수량(개)', '기회를 잃은 요청', '기회 획득(건)', '대신 구매한 요청', '성립 건수: 실제 − 접수 순서대로'],
            [[p['run'], p['mode'], p['no'], ', '.join(str(v[9]) for v in V if v[0] == p['run'] and v[2] == p['no']), p['passes'], p['passed'], p['lost'], p['lost_quantity'],
              say(of(Q, run=p['run'], no=p['no'], lost=True)), p['gained'], say(of(Q, run=p['run'], no=p['no'], gained=True)), p['sold'] - p['expected']] for p in hit], 'ttitiiiititi')
    single = [p for p in hit if p['passes'] == 1]
    rows = []
    for n in range(1, 6):
        x = [p for p in single if [v[9] for v in V if v[0] == p['run'] and v[2] == p['no']] == [n]]
        if x:
            rows.append([f'{n}개', len(x), sum(p['lost'] for p in x), mean(p['lost'] for p in x), max(p['lost'] for p in x), sum(p['lost_quantity'] for p in x)])
    rows.append(['합계', len(single), sum(p['lost'] for p in single), mean(p['lost'] for p in single) if single else None, max(p['lost'] for p in single) if single else None, sum(p['lost_quantity'] for p in single)])
    s.table('추월한 요청의 구매 수량별 영향(순서 역전이 한 번만 일어난 상품)', ['구매 수량', '순서 역전(회)', '기회 상실 합계(건)', '한 번당 평균(건)', '한 번당 최대(건)', '구매 수량 합계(개)'], rows, 'tii1ii', total=(len(rows) - 1,))

    # 6
    s = Sheet(book, fmt, '6_기회상실', '순서 역전 때문에 구매 결과가 바뀐 요청 1건마다 1행(상품 1~30번)',
              ['남은 수량은 그 요청의 차례가 왔을 때 거래할 수 있는 수량이다. 「접수 순서대로」는 접수 순번대로 처리했다고 계산한 값이다.'], [10, 10, 10, 13, 17, 11, 11, 11, 15, 15, 14, 14, 22])
    head = ['측정', '잠금 모드', '상품 번호', '요청 ID', '요청 유형', '구매 수량(개)', '접수 순번', '처리 순번', '남은 수량: 접수 순서대로(개)', '남은 수량: 실제(개)', '락 대기 시간(ms)', '응답 시간(ms)', '거절 사유(오류 코드)']
    line = lambda q: [q['run'], q['mode'], q['no'], q['id'], q['type'], q['quantity'], q['rank'], q['turn'], q['left_expect'], q['left'], q['wait'], q['elapsed'], '' if q['ok'] else q['code']]
    s.table('기회를 잃은 요청(접수 순서대로 처리했다면 성립했을 요청이 거절됨)', head, [line(q) for q in Q if q['lost']], 'ttitt' + 'i' * 7 + 't')
    s.table('대신 구매한 요청(접수 순서대로 처리했다면 거절되었을 요청이 성립함)', head[:-1] + ['순서 역전을 일으킨 요청'],
            [line(q)[:-1] + ['예' if any(v[0] == q['run'] and v[3] == q['id'] for v in V) else ''] for q in Q if q['gained']], 'ttitt' + 'i' * 7 + 't')

    # 7
    s = Sheet(book, fmt, '7_추월당한요청의결과', '추월당한 요청이 겪은 결과(상품 1~30번, 비공정 모드 5회 합계)',
              ['더 기다린 시간은 그 요청을 추월한 요청이 락을 보유한 시간의 합이다. 락을 전달하는 시간은 포함하지 않는다.'], [58, 14, 12, 20, 20, 20])
    hurt = [q for q in Q if q['passed']]
    groups = (('접수 순서대로 처리해도, 실제로도 구매함(더 기다리기만 함)', lambda q: q['expect'] and q['ok']), ('접수 순서대로 처리해도, 실제로도 거절됨(더 기다린 뒤 거절됨)', lambda q: not q['expect'] and not q['ok']),
              ('기회 상실: 구매했을 요청이 거절됨', lambda q: q['lost']), ('기회 획득: 거절되었을 요청이 구매함', lambda q: q['gained']))
    rows = [[n, len(x), len(x) / len(hurt), mean(q['extra'] for q in x), min((q['extra'] for q in x), default=None), max((q['extra'] for q in x), default=None)] for n, f in groups for x in [[q for q in hurt if f(q)]]]
    rows.append(['합계', len(hurt), 1, mean(q['extra'] for q in hurt), min(q['extra'] for q in hurt), max(q['extra'] for q in hurt)])
    s.table(None, ['결과', '요청 수(건)', '비율', '더 기다린 시간의 평균(ms)', '더 기다린 시간의 최소(ms)', '더 기다린 시간의 최대(ms)'], rows, 'tip111', total=(4,))
    x = late(hurt)
    rows = [[n, len(y), len(y) / len(x), mean(q['extra'] for q in y), min((q['extra'] for q in y), default=None), max((q['extra'] for q in y), default=None)] for n, f in groups for y in [[q for q in x if f(q)]]]
    s.table(f'{rng}만 집계', ['결과', '요청 수(건)', '비율', '더 기다린 시간의 평균(ms)', '더 기다린 시간의 최소(ms)', '더 기다린 시간의 최대(ms)'], rows + [['합계', len(x), 1, mean(q['extra'] for q in x), min(q['extra'] for q in x), max(q['extra'] for q in x)]], 'tip111', total=(4,))

    # 8, 9
    s = Sheet(book, fmt, '8_상품별결과', '상품 1개마다 1행(측정 10회 × 상품 30개)', ['다음 상품과 겹침: 이 상품의 마지막 락 해제보다 다음 상품의 첫 요청이 먼저 수신된 경우다.'], [10, 10, 9, 11, 12] + [12] * 22)
    first, last = s.table(None, ['측정', '잠금 모드', '상품 번호', '상품 ID', '도달한 요청(건)', '성립(건)', '접수 순서대로일 때 성립(건)', '성립한 구매 수량(개)', '거절(건)', '성립한 수락 유무', '역전 가능 락 해제(회)', '순서 역전(회)', '추월당한 요청(건)', '기회 상실(건)', '기회를 잃은 요청의 구매 수량(개)', '기회 획득(건)',
                                 '접수 순서를 구분할 수 없는 요청(건)', '처리 시간(ms)', '마지막 거래 성립까지(ms)', '성립 1건의 락 보유 평균(ms)', '거절 1건의 락 보유 평균(ms)', '락 요청 전 처리 평균(ms)', '평균 응답 시간(ms)', '1초 초과(건)', '다음 상품과 겹침'],
                          [[p['run'], p['mode'], p['no'], p['pid'], p['sent'], p['sold'], p['expected'], p['sold_quantity'], p['rejected'], '있음' if p['reserved'] else '', p['chances'], p['passes'], p['passed'], p['lost'], p['lost_quantity'], p['gained'], p['unsure'],
                            p['work'], p['sold_out'], p['hold_ok'], p['hold_no'], p['before'], p['elapsed'], p['over'], '겹침' if p['overlap'] else ''] for t in order for p in of(P, run=t)], 'ttiiiiiii' + 't' + 'i' * 9 + '12' + 'iii' + 't')
    s.ws.autofilter(first, 0, last, 24)
    s.ws.freeze_panes(first + 1, 3)
    s = Sheet(book, fmt, '9_요청별자료', f'요청 1건마다 1행(측정 10회, {len(Q):,}건)', ['다른 시트의 값은 이 시트의 열로 다시 계산할 수 있다. 시간의 단위는 ms다. 서버에 도달하지 않은 요청은 포함하지 않는다.',
              '기회 상실을 다시 계산하는 방법: 측정과 상품 번호가 같은 요청을 접수 순번으로 정렬하고, 30개에서 구매 수량을 차례로 뺀다. 남은 수량보다 많이 요청하면 전체를 거절한다. 이렇게 성립하는데 「결과」가 거절인 요청이 기회 상실이다.'],
              [9, 9, 9, 13, 16, 9, 9, 24, 12, 26] + [11] * 14)
    first, last = s.table(None, ['측정', '잠금 모드', '상품 번호', '요청 ID', '요청 유형', '구매 수량(개)', '결과', '접수 순서대로 처리했을 때의 결과', '기회 판정', '거절 사유(오류 코드)', '수신 순번', '접수 순번', '처리 순번', '남은 수량: 실제(개)', '추월당한 횟수', '응답 시간', '연결 시간', '서버 밖 시간', '락 요청 전 처리', '락 대기', '락 보유', '락 해제 후 처리'],
                          [[q['run'], q['mode'], q['no'], q['id'], q['type'], q['quantity'], '성립' if q['ok'] else '거절', '성립' if q['expect'] else '거절', '기회 상실' if q['lost'] else '기회 획득' if q['gained'] else '', '' if q['ok'] else q['code'], q['recv'], q['rank'], q['turn'], q['left'], q['passed'], q['elapsed'], q['connect'],
                            q['outside'], q['before'], q['wait'], q['hold'], q['after']] for t in order for q in of(Q, run=t)], 'ttittitttt' + 'iiiii' + 'ii' + '11122')
    s.ws.autofilter(first, 0, last, 21)
    s.ws.freeze_panes(first + 1, 4)

    # 10
    s = Sheet(book, fmt, '10_계산방법', '값마다 사용한 자료와 계산 방법', ['로그 이름은 서버 로그의 「단계」 값이다.'], [38, 56, 110])
    s.table(None, ['값', '사용한 자료', '계산 방법'], [
        ['구매 수량', '배정 CSV의 quantity, 결제시작·수락시작의 요청수량', '배정 CSV의 값을 사용한다. 서버 로그의 요청수량과 다른 요청이 있으면 집계를 중단한다.'],
        ['접수 순번', '획득시대기열로그, 해제시대기열로그', '상품마다 락을 획득한 순서대로 대기열을 읽어 처음 나타난 순서로 1부터 매긴다. 대기열을 거치지 않고 락을 획득한 요청은 획득한 때를 접수로 본다.'],
        ['처리 순번', '락획득상태로그', '상품마다 락을 획득한 순서로 1부터 매긴다.'],
        ['수신 순번', '요청수신', '상품마다 서버의 테스트 로그 필터가 요청을 기록한 순서로 1부터 매긴다. 접수 순번과 다르다.'],
        ['순서 역전', '해제시대기열로그, 락획득상태로그', '대기 요청이 있는 상태에서 락이 해제된 뒤, 대기열의 첫 번째가 아닌 요청이 다음 락을 획득한 횟수다.'],
        ['순서 역전이 일어날 수 있었던 락 해제', '해제시대기열로그, 요청시대기열로그, 락획득상태로그', '대기 요청이 있는 락 해제 가운데, 해제 직전부터 다음 요청이 락을 획득하기 전까지 새 요청의 요청시대기열로그가 있는 횟수다. 추월한 요청의 요청시대기열로그가 해제시대기열로그보다 먼저 기록되어 빠진 순서 역전을 더한다.'],
        ['추월당한 요청', '해제시대기열로그', '순서 역전이 일어난 때 대기열에 있던 요청이다. 같은 요청이 여러 번 추월당해도 1건으로 집계한다.'],
        ['접수 순서대로 처리했을 때의 결과', '접수 순번, 구매 수량', f'최초 수량 {QUANTITY}개에서 접수 순번대로 구매 수량을 뺀다. 구매 수량이 남은 수량 이하이면 성립, 많으면 전체를 거절한다.'],
        ['계산 방법의 확인', '처리 순번, 구매 수량, 락해제상태로그의 거래결과', '같은 계산을 처리 순번으로 해서 서버의 거래 결과와 비교한다. 다른 상품이 있으면 집계를 중단한다.'],
        ['기회 상실, 기회 획득', '접수 순서대로 처리했을 때의 결과, 거래결과', '접수 순서대로 처리했다면 성립했을 요청이 거절되면 기회 상실, 거절되었을 요청이 성립하면 기회 획득이다.'],
        ['추월당한 요청이 더 기다린 시간', '락획득상태로그, 락해제상태로그', '그 요청을 추월한 요청이 락을 보유한 시간을 더한다.'],
        ['접수 순서를 구분할 수 없는 요청', '해제시대기열로그, 획득시대기열로그', '순서 역전이 일어난 때, 추월한 요청과 같은 사이에 대기열에 새로 나타난 요청과 추월한 요청이다. 이 요청들의 접수 순번이 모두 마지막 성립보다 뒤이고 그때 남은 수량이 0개인지 확인하고, 아니면 경고를 출력한다.'],
        ['수신 순서대로면 성립했을 요청 중 거절', '요청수신, 구매 수량, 거래결과', '수신 순번대로 구매 수량을 빼며 계산해 성립하는 요청 가운데 실제로 거절된 요청이다. 락 요청 전에 바뀐 순서가 포함되므로 순서 역전에 따른 기회 상실이 아니다.'],
        ['응답 시간, 연결 시간', 'JTL의 elapsed, Connect', 'JMeter가 기록한 값을 그대로 사용한다. 응답 시간에는 연결 시간이 포함된다.'],
        ['서버 밖 시간', 'JTL의 elapsed, 요청수신, 요청응답', '응답 시간에서 요청수신부터 요청응답까지의 시간을 뺀다. 네트워크 전송과 작업 스레드를 배정받기까지의 시간이 포함된다.'],
        ['락 요청 전 처리', '요청수신, 락요청상태로그', '요청수신부터 락요청상태로그까지의 시간이다.'],
        ['락 대기', '락요청상태로그, 락획득상태로그', '락요청상태로그부터 락획득상태로그까지의 시간이다. 락 요청 직전의 대기열 조회와 로그 기록 시간이 포함된다.'],
        ['락 보유', '락획득상태로그, 락해제상태로그', '락획득상태로그부터 락해제상태로그까지의 시간이다.'],
        ['락 해제 후 처리', '락해제상태로그, 요청응답', '락해제상태로그부터 요청응답까지의 시간이다. 락 해제 직전의 대기열 조회와 로그 기록 시간이 포함된다.'],
        ['락 전달 시간', '해제시대기열로그, 락획득상태로그', '대기 요청이 있는 락 해제마다, 앞 요청의 해제시대기열로그부터 다음 요청의 락획득상태로그까지의 시간이다.'],
        ['백분위수', '응답 시간', '크기순으로 정렬한 값에서 해당 위치의 값을 구하고, 두 값 사이는 직선으로 보간한다.'],
        ['DB 불일치', '종료후_DB_주문·예약·잔액.csv, 배정 CSV, 락해제상태로그', '성립한 결제마다 주문이 있고 구매자의 잔액이 0원인지, 성립한 수락마다 예약이 있는지, 거절된 요청은 주문과 예약이 없고 구매자의 잔액이 「구매 수량 × 10,000원」인지 비교한다. 서버에 도달하지 않은 요청도 거절된 요청과 같은 방법으로 비교한다.'],
        ['초과 판매 상품', '종료후_DB_상품별수량대조.csv', '주문 수량과 유효 예약 수량의 합이 최초 수량보다 많은 상품의 수다.'],
        ['서버에 도달하지 않은 요청', 'JTL, 서버 로그', 'JTL에는 있지만 서버 로그에 기록이 한 줄도 없는 요청이다. 응답 코드 200·201·409를 받은 요청이 여기에 해당하면 집계를 중단한다.']], 'ttt')
    book.close()


def main():
    parser = argparse.ArgumentParser(description='ReentrantLock 공정·비공정 모드 5회 종합 집계')
    here = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument('--output', default=os.path.join(here, '실행14와실행15_ReentrantLock비교_5회종합집계결과.xlsx'))
    a = parser.parse_args()
    if os.path.exists(a.output):
        raise SystemExit('[중단] 출력 파일이 이미 있음: ' + a.output)
    base = os.path.dirname(os.path.dirname(here))
    with ProcessPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(read_run, [(base,) + r for r in RUNS]))
    for x, p, q, v in results:
        print(f"{x['mode']} {x['run_id']}: 성립 {x['accept_ok'] + x['pay_ok']}, 거절 {x['rejected']}, 순서 역전 {len(v)}, 기회 상실 {sum(r['lost'] for r in q)}, "
              f"기회 획득 {sum(r['gained'] for r in q)}, 도달하지 않은 요청 {x['unreached']}, DB 불일치 {x['mismatch']}, 응답과 서버 결과의 차이 {x['response_diff']}, 핫스팟 {x['hot']}, 다른 주소 {x['other']}")
    write(a.output, results)
    print('저장한 파일: ' + a.output)


if __name__ == '__main__':
    if sys.stdout.encoding.lower() != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    main()
