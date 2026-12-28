# -*- coding: utf-8 -*-
"""
가격 제안 수락과 등록 가격 결제의 처리 구간별 시간과 비중 집계 스크립트(실행08)

요청 한 건을 처리하는 코드를 로그 기록 지점에서 구간으로 나누고, 구간마다 걸린 시간과 전체에서 차지하는 비중을 계산한다.
구간마다 실행된 SQL의 건수와 실행 시간도 함께 집계한다. 측정 결과 집계 Excel(…_ReentrantLock비교_측정결과.xlsx)과는 별개의 Excel 파일을 만든다.

[실행 방법]
이 스크립트를 가공 결과 디렉터리(실행결과_가공\\{실행 폴더}\\{초당N건_구분값})에 두고, 로그 추출 CSV 두 개를 만든 뒤 인자 없이 실행한다.

    py -V:3.13 .\\003_세부작업04_실행08_ReentrantLock비교_처리구간별시간과비중집계_2026-12-22.py

[입력] 같은 디렉터리에 있는 파일을 찾아 읽기만 한다.
- *_웹애플리케이션로그_1_원본추출.csv : 단계 로그. 구간의 시작과 끝을 정한다
- *_DB로그_1_p6spy기록_원본추출.csv   : SQL과 커밋의 실행 기록
상태 알림을 락 해제 후에 전송하는 코드(rl01g 이후의 측정)의 로그에만 사용할 수 있다.

[출력] {실행 ID}_처리구간별시간과비중.xlsx. 같은 이름의 파일이 있으면 덮어쓰지 않고 중단한다.
- 1_구간별시간과비중 : 구간마다 평균 시간, 비중, 중앙값, P95, 최댓값, SQL 건수와 실행 시간
- 2_구간별SQL        : 구간마다 실행된 SQL의 종류, 건수, 실행 시간
- 3_시간대별변화     : 요청을 수신한 시각을 10초 단위로 묶은 구간별 평균 시간
- 4_요청별시간       : 요청 한 건마다 구간별 시간
- 5_집계제외요청     : 구간을 모두 계산할 수 없어 집계에서 제외한 요청. 제외한 요청이 있을 때만 만든다

[계산 방법]
- 구간 시간 = 종료 로그의 nanoTime − 시작 로그의 nanoTime.
  「상태 알림 전송」 로그에는 nanoTime이 없으므로 이 로그를 경계로 하는 두 구간은 로그 시각으로 나눈다. 이 경계의 오차는 약 1 ms다.
- 비중 = 구간 시간의 합계 ÷ 기준 시간의 합계. 기준 시간은 서버 처리 시간(요청수신 → 요청응답) 또는 잠금 보유 시간(잠금획득 → 잠금해제)이다.
- SQL은 요청을 처리한 서버 스레드의 기록 가운데 구간의 시작 로그와 종료 로그 사이에 기록된 것을 그 구간에 넣는다.
  p6spy는 실행 시간을 1 ms 단위로 기록하므로 1 ms 미만인 SQL은 0 ms로 집계된다.

[인자] --dir 입력과 출력 디렉터리(기본: 이 파일이 있는 디렉터리), --run-id 집계할 실행 ID(로그에 실행 ID가 여러 개일 때), --output 만들 Excel 파일
[필요한 패키지] xlsxwriter
"""
import argparse
import bisect
import csv
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import xlsxwriter

ACCEPT, PAY = '가격 제안 수락', '등록 가격 결제'
PREFIX = {'accept': ACCEPT, 'pay': PAY}          # 요청 ID의 앞부분 → 요청 유형
S_PRE, S_WAIT, S_HOLD, S_POST = '잠금 획득 시도 전 처리', '잠금 대기', '잠금 보유', '잠금 해제 후 처리'
STAGES = [S_PRE, S_WAIT, S_HOLD, S_POST]
TOTAL = '서버 처리 시간'
NOTIFY = '상태 알림 전송'                          # RealtimePublisher가 상태 알림을 전송하기 직전에 기록하는 로그
NOTIFY_TEXT = '[실시간 전달] 상품 대화 상태 전달'
BUCKET_SEC = 10

# 구간 정의: (처리 단계, 구간 이름, 구간에서 실행되는 동작, 시작 로그, 종료 로그). 앞 구간의 종료 로그가 다음 구간의 시작 로그다.
SEGMENTS = {
    ACCEPT: [
        (S_PRE, '인증과 상품 ID 조회', 'JWT 인증, DB 커넥션 획득, 가격 제안의 상품 ID 조회', '요청수신', '잠금요구'),
        (S_WAIT, '잠금 대기', '접수순번 부여, 다른 요청이 락을 해제할 때까지 대기', '잠금요구', '잠금획득'),
        (S_HOLD, '트랜잭션 시작과 가격 제안 조회', '획득순번 기록, 트랜잭션 시작, DB 커넥션 획득, 가격 제안 조회', '잠금획득', '수락시작'),
        (S_HOLD, '예약 가능 수량 확인', '상품·대화 조회, 같은 구매자의 기존 예약 조회, 예약 가능 수량 계산', '수락시작', '수량판단'),
        (S_HOLD, '예약 저장', '예약 INSERT', '수량판단', '예약저장처리완료'),
        (S_HOLD, '가격 제안 알림 등록', '커밋 후 전송할 가격 제안 알림을 JSON으로 변환해 등록', '예약저장처리완료', '커밋전'),
        (S_HOLD, '커밋', '가격 제안 상태 UPDATE, 커밋', '커밋전', '커밋완료'),
        (S_HOLD, '커밋 후 처리', '가격 제안 알림 전송, DB 커넥션 반환', '커밋완료', '잠금해제'),
        (S_POST, '상태 알림 준비', '락 해제, DB 커넥션 획득, 상품·대화·예약 조회, 대화별 구매 가능 수량 계산', '잠금해제', NOTIFY),
        (S_POST, '상태 알림 전송과 응답', '대화별 상태 알림을 JSON으로 변환해 전송, HTTP 응답 작성', NOTIFY, '요청응답'),
    ],
    PAY: [
        (S_PRE, '인증', 'JWT 인증, 요청 본문 변환과 검증', '요청수신', '잠금요구'),
        (S_WAIT, '잠금 대기', '접수순번 부여, 다른 요청이 락을 해제할 때까지 대기', '잠금요구', '잠금획득'),
        (S_HOLD, '트랜잭션 시작', '획득순번 기록, 트랜잭션 시작(DB 커넥션은 다음 구간의 첫 SQL을 실행할 때 획득)', '잠금획득', '결제시작'),
        (S_HOLD, '상품 조회와 남은 수량 확인', 'DB 커넥션 획득, 상품 조회, 판매 상태와 남은 수량 확인', '결제시작', '남은수량판단'),
        (S_HOLD, '구매 가능 수량 확인', '예약 조회, 구매 가능 수량 계산', '남은수량판단', '구매가능수량판단'),
        (S_HOLD, '결제 가격 결정과 잔액 확인', '구매자 본인의 예약 조회, 결제 금액 계산, 잔액 조회', '구매가능수량판단', '잔액판단'),
        (S_HOLD, '주문 저장', '주문 INSERT', '잔액판단', '주문저장처리완료'),
        (S_HOLD, '잔액과 재고 차감', '잔액 차감, 잔액 변동 내역 INSERT, 재고 차감(잔액과 재고의 UPDATE는 커밋 구간에서 실행)', '주문저장처리완료', '차감처리완료'),
        (S_HOLD, '구매자 예약 종료와 대화 생성', '구매자 본인의 예약 조회와 종료, 대화 조회, 대화가 없으면 INSERT', '차감처리완료', '커밋전'),
        (S_HOLD, '커밋', '상품·잔액 UPDATE, 커밋', '커밋전', '커밋완료'),
        (S_HOLD, '커밋 후 처리', 'DB 커넥션 반환', '커밋완료', '잠금해제'),
        (S_POST, '상태 알림 준비', '락 해제, DB 커넥션 획득, 상품·대화·예약 조회, 대화별 구매 가능 수량 계산', '잠금해제', NOTIFY),
        (S_POST, '상태 알림 전송과 응답', '대화별 상태 알림을 JSON으로 변환해 전송, 응답에 담을 주문 상세 조회, HTTP 응답 작성', NOTIFY, '요청응답'),
    ],
}

STEP_RE = re.compile(r'실행ID=(\S+) 요청ID=(\S+) 단계=(\S+) \|')
NANO_RE = re.compile(r'nanoTime=(\d+)\s*$')
TABLE_RE = re.compile(r'\b(?:from|into|update)\s+"?(\w+)', re.I)


def pctl(v, p):
    """정렬된 값의 백분위수를 선형 보간으로 계산한다(Excel PERCENTILE.INC와 같다)."""
    pos = (len(v) - 1) * p
    lo = math.floor(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (pos - lo) * (v[hi] - v[lo])


def mean(v):
    return sum(v) / len(v)


def find_one(folder, pattern):
    found = sorted(folder.glob(pattern))
    if len(found) != 1:
        sys.exit(f'{folder}에서 {pattern} 파일을 하나만 찾아야 하는데 {len(found)}개입니다. 로그 추출 CSV를 먼저 만들었는지 확인하세요.')
    return found[0]


def read_steps(path):
    """웹 애플리케이션 로그에서 요청별 단계 로그를 읽는다. 단계마다 원본 줄 번호, nanoTime, 로그 시각(ms)을 보관한다."""
    requests, current = {}, {}                   # current: 서버 스레드가 지금 처리하는 요청
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            line, thread, message = int(row['원본 줄 번호']), row['서버 스레드'], row['메시지']
            wall = datetime.fromisoformat(row['서버 시각']).timestamp() * 1000
            m = STEP_RE.search(message)
            if m:
                run_id, req_id, step = m.groups()
                if req_id.split('-')[0] not in PREFIX:
                    continue
                r = requests.setdefault((run_id, req_id), {'id': req_id, 'run': run_id, 'thread': thread, 'steps': {}})
                nano = NANO_RE.search(message)
                r['steps'].setdefault(step, (line, int(nano[1]) if nano else None, wall))
                if step == '요청수신':
                    current[thread] = r
                    r['received'] = row['서버 시각']
                elif step == '요청응답':
                    current.pop(thread, None)
            elif message.startswith(NOTIFY_TEXT) and thread in current and '잠금해제' in current[thread]['steps']:
                current[thread]['steps'].setdefault(NOTIFY, (line, None, wall))
    return requests


def choose_run(requests, wanted, folder):
    counts = Counter(run for run, _ in requests)
    if wanted:
        if wanted not in counts:
            sys.exit(f'실행 ID {wanted}의 요청 로그가 없습니다. 로그에 있는 실행 ID: {dict(counts)}')
        return wanted
    # 로그에 이전 측정의 기록이 함께 있으면 디렉터리 이름(초당N건_{구분값})과 구분값이 같은 실행을 고른다
    tag = folder.name.split('_')[-1]
    runs = [r for r in counts if r.startswith(tag + '-')] or list(counts)
    if len(runs) != 1:
        sys.exit(f'집계할 실행 ID를 하나로 정할 수 없습니다. --run-id로 지정하세요. 로그에 있는 실행 ID: {dict(counts)}')
    return runs[0]


def segment_times(r):
    """요청 한 건의 구간별 시간(ms)과 구간 경계의 원본 줄 번호를 계산한다. 필요한 로그가 없으면 이유를 반환한다."""
    segs, steps = SEGMENTS[r['type']], r['steps']
    names = [segs[0][3]] + [s[4] for s in segs]
    if '롤백완료' in steps:
        return '트랜잭션이 롤백됨'
    missing = [n for n in names if n not in steps]
    if missing:
        return '기록되지 않은 로그: ' + ', '.join(missing)
    release, notify, end = steps['잠금해제'], steps[NOTIFY], steps['요청응답']
    post = (end[1] - release[1]) / 1e6
    before_notify = min(max(notify[2] - release[2], 0.0), post)
    r['ms'] = []
    for _, _, _, a, b in segs:
        if b == NOTIFY:
            r['ms'].append(before_notify)
        elif a == NOTIFY:
            r['ms'].append(post - before_notify)
        else:
            r['ms'].append((steps[b][1] - steps[a][1]) / 1e6)
    r['total'] = (end[1] - steps['요청수신'][1]) / 1e6
    r['bounds'] = [steps[n][0] for n in names]
    r['sql'] = [[] for _ in segs]                # 구간마다 (SQL 종류, 실행 시간 ms)
    if any(x < y for x, y in zip(r['bounds'][1:], r['bounds'])) or min(r['ms']) < 0:
        return '로그의 순서가 코드의 실행 순서와 다름'
    return None


def attach_sql(path, requests):
    """p6spy 기록을 같은 서버 스레드에서 실행 중이던 요청의 구간에 넣는다."""
    by_thread = defaultdict(list)
    for r in requests:
        by_thread[r['thread']].append(r)
    starts = {}
    for thread, rs in by_thread.items():
        rs.sort(key=lambda r: r['bounds'][0])
        starts[thread] = [r['bounds'][0] for r in rs]
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            thread = row['스레드 이름']
            if thread not in starts:
                continue
            line = int(row['원본 줄 번호'])
            i = bisect.bisect_right(starts[thread], line) - 1
            if i < 0 or line > by_thread[thread][i]['bounds'][-1]:
                continue
            r = by_thread[thread][i]
            if row['구분'] == 'statement':
                sql = row['바인드 값을 넣은 SQL'].strip()
                table = TABLE_RE.search(sql)
                kind = f"{sql.split(None, 1)[0].upper()} {table[1] if table else ''}".strip()
            else:
                kind = row['구분'].upper()
            r['sql'][bisect.bisect_right(r['bounds'], line) - 1].append((kind, int(row['SQL 실행에 걸린 시간'])))


def summarize(rs, segs):
    """처리 단계마다 단계 합계 행과 구간 행을 만든다. 마지막 행은 서버 처리 시간이다."""
    total = sum(r['total'] for r in rs)
    hold_idx = [i for i, s in enumerate(segs) if s[0] == S_HOLD]
    hold = sum(r['ms'][i] for r in rs for i in hold_idx)

    def row(level, stage, name, action, logs, idx):
        times = sorted(sum(r['ms'][i] for i in idx) for r in rs)
        sql = [[t for i in idx for _, t in r['sql'][i]] for r in rs]
        db = mean([sum(x) for x in sql])
        in_hold = all(i in hold_idx for i in idx)
        return {'level': level, 'cells': [stage, name, action, logs, mean(times), sum(times) / total, sum(times) / hold if in_hold else None,
                                          pctl(times, .5), pctl(times, .95), times[-1], mean([len(x) for x in sql]), db, mean(times) - db]}

    rows = []
    for stage in STAGES:
        idx = [i for i, s in enumerate(segs) if s[0] == stage]
        rows.append(row('stage', stage, '', '', f'{segs[idx[0]][3]} → {segs[idx[-1]][4]}', idx))
        if len(idx) > 1 or segs[idx[0]][1] != stage:
            rows += [row('segment', '', segs[i][1], segs[i][2], f'{segs[i][3]} → {segs[i][4]}', [i]) for i in idx]
        else:
            rows[-1]['cells'][2] = segs[idx[0]][2]
    rows.append(row('total', TOTAL, '', '', '요청수신 → 요청응답', list(range(len(segs)))))
    return rows


def write_excel(path, run_id, data, excluded):
    wb = xlsxwriter.Workbook(str(path))
    base = {'font_name': '맑은 고딕', 'font_size': 10, 'valign': 'vcenter'}
    F = lambda **k: wb.add_format({**base, **k})
    title, note = F(bold=True, font_size=14), F(font_color='#595959')
    sub = F(bold=True, font_size=12)
    head = F(bold=True, bg_color='#1F3864', font_color='white', border=1, border_color='#BFBFBF', text_wrap=True, align='center')
    look = {'stage': {'bold': True, 'bg_color': '#DDE6F3'}, 'segment': {}, 'total': {'bold': True, 'bg_color': '#F2F2F2', 'top': 2}}
    cell = {(lv, k): F(border=1, border_color='#D9D9D9', **({'num_format': nf} if nf else {'text_wrap': True}), **opt)
            for lv, opt in look.items() for k, nf in (('text', None), ('ms', '#,##0.00'), ('pct', '0.0%'), ('int', '#,##0'))}

    def table(ws, r0, headers, rows, kinds):
        for c, h in enumerate(headers):
            ws.write(r0, c, h, head)
        for i, (level, values) in enumerate(rows, start=1):
            for c, (v, k) in enumerate(zip(values, kinds)):
                if v is None:
                    ws.write_blank(r0 + i, c, None, cell[level, k])
                else:
                    ws.write(r0 + i, c, v, cell[level, k])
        return r0 + len(rows) + 1

    # 1_구간별시간과비중
    ws = wb.add_worksheet('1_구간별시간과비중')
    ws.set_column(0, 0, 22); ws.set_column(1, 1, 30); ws.set_column(2, 2, 76); ws.set_column(3, 3, 30); ws.set_column(4, 12, 12)
    ws.write(0, 0, '처리 구간별 시간과 비중', title)
    notes = [f'실행 ID: {run_id}',
             '파란색 행은 처리 단계의 합계이고, 그 아래 흰색 행은 단계를 이루는 구간이다. 시간의 단위는 ms다.',
             '서버 처리 시간 대비 비중은 구간 시간의 합계를 서버 처리 시간의 합계로, 잠금 보유 시간 대비 비중은 잠금 보유 시간의 합계로 나눈 값이다.',
             'SQL·커밋 실행 시간은 p6spy가 1 ms 단위로 기록한 값이다. 그 외 시간에는 락 대기, DB 커넥션 획득 대기, 조회 결과 변환, Java 코드 실행, 로그 기록 시간이 포함된다.']
    for i, n in enumerate(notes, start=1):
        ws.write(i, 0, n, note)
    headers = ['처리 단계', '구간', '실행되는 동작', '시작 로그 → 종료 로그', '평균 시간(ms)', '서버 처리 시간 대비 비중', '잠금 보유 시간 대비 비중', '중앙값(ms)', 'P95(ms)',
               '최댓값(ms)', '요청당 SQL·커밋 건수', '평균 SQL·커밋 실행 시간(ms)', '평균 그 외 시간(ms)']
    kinds = ['text'] * 4 + ['ms', 'pct', 'pct'] + ['ms'] * 6
    r = 6
    for t, rs in data.items():
        rows = summarize(rs, SEGMENTS[t])
        ws.write(r, 0, f'{t} · 요청 {len(rs)}건', sub)
        ws.set_row(r + 1, 44)
        end = table(ws, r + 1, headers, [(x['level'], x['cells']) for x in rows], kinds)
        for col, color in ((5, '#8FAADC'), (6, '#B4A0D0')):
            ws.conditional_format(r + 2, col, end - 2, col, {'type': 'data_bar', 'bar_solid': True, 'bar_color': color,
                                                              'min_type': 'num', 'min_value': 0, 'max_type': 'num', 'max_value': 1})
        r = end + 2

    # 2_구간별SQL
    ws = wb.add_worksheet('2_구간별SQL')
    ws.set_column(0, 1, 30); ws.set_column(2, 2, 30); ws.set_column(3, 7, 14)
    ws.write(0, 0, '처리 구간별 SQL', title)
    ws.write(1, 0, 'SQL 종류는 명령과 첫 번째 테이블의 이름이다. 같은 테이블을 다른 조건으로 조회한 SQL도 한 종류로 집계한다.', note)
    r = 3
    for t, rs in data.items():
        rows = []
        for i, seg in enumerate(SEGMENTS[t]):
            kinds_ms = defaultdict(list)
            for q in rs:
                for kind, ms in q['sql'][i]:
                    kinds_ms[kind].append(ms)
            for kind, v in sorted(kinds_ms.items(), key=lambda kv: -sum(kv[1])):
                rows.append(('segment', [seg[0], seg[1], kind, len(v), len(v) / len(rs), sum(v), mean(v), max(v)]))
        ws.write(r, 0, f'{t} · 요청 {len(rs)}건', sub)
        ws.set_row(r + 1, 32)
        r = table(ws, r + 1, ['처리 단계', '구간', 'SQL 종류', '전체 건수', '요청당 건수', '전체 실행 시간(ms)', '한 건 평균(ms)', '한 건 최댓값(ms)'],
                  rows, ['text'] * 3 + ['int', 'ms', 'int', 'ms', 'int']) + 2

    # 3_시간대별변화
    ws = wb.add_worksheet('3_시간대별변화')
    ws.set_column(0, 1, 14); ws.set_column(2, 20, 15)
    ws.write(0, 0, f'{BUCKET_SEC}초 단위 구간별 평균 시간', title)
    ws.write(1, 0, '첫 요청을 수신한 시각을 0초로 하고, 요청을 수신한 시각이 속한 시간대에 요청을 넣었다. 단위는 ms다.', note)
    t0 = min(q['steps']['요청수신'][1] for rs in data.values() for q in rs)
    r = 3
    for t, rs in data.items():
        buckets = defaultdict(list)
        for q in rs:
            buckets[int((q['steps']['요청수신'][1] - t0) / 1e9) // BUCKET_SEC].append(q)
        rows = [('segment', [f'{b * BUCKET_SEC}~{(b + 1) * BUCKET_SEC}초', len(v)] + [mean([q['ms'][i] for q in v]) for i in range(len(SEGMENTS[t]))]
                 + [mean([q['total'] for q in v])]) for b, v in sorted(buckets.items())]
        ws.write(r, 0, t, sub)
        ws.set_row(r + 1, 44)
        r = table(ws, r + 1, ['시간대', '요청 수(건)'] + [s[1] for s in SEGMENTS[t]] + [TOTAL], rows,
                  ['text', 'int'] + ['ms'] * (len(SEGMENTS[t]) + 1)) + 2

    # 4_요청별시간: 유형마다 구간이 다르므로 표를 따로 만든다
    for t, rs in data.items():
        ws = wb.add_worksheet('4_요청별시간_' + ('수락' if t == ACCEPT else '결제'))
        ws.set_column(0, 0, 15); ws.set_column(1, 1, 32); ws.set_column(2, 20, 15)
        ws.set_row(0, 44)
        rows = [('segment', [q['id'], q['received']] + q['ms'] + [q['total'], sum(len(x) for x in q['sql']), sum(ms for x in q['sql'] for _, ms in x)])
                for q in sorted(rs, key=lambda q: q['bounds'][0])]
        headers = ['요청 ID', '요청수신 시각'] + [s[1] + '(ms)' for s in SEGMENTS[t]] + [TOTAL + '(ms)', 'SQL·커밋 건수', 'SQL·커밋 실행 시간(ms)']
        end = table(ws, 0, headers, rows, ['text', 'text'] + ['ms'] * (len(SEGMENTS[t]) + 1) + ['int', 'int'])
        ws.autofilter(0, 0, end - 1, len(headers) - 1)
        ws.freeze_panes(1, 1)

    if excluded:
        ws = wb.add_worksheet('5_집계제외요청')
        ws.set_column(0, 1, 18); ws.set_column(2, 3, 80)
        table(ws, 0, ['요청 ID', '요청 유형', '제외한 이유', '기록된 로그'],
              [('segment', [q['id'], q['type'], why, ' → '.join(q['steps'])]) for q, why in excluded], ['text'] * 4)
    wb.close()


def print_summary(data):
    for t, rs in data.items():
        print(f'\n[{t}] 요청 {len(rs)}건')
        print('   평균(ms)  서버 처리 대비  잠금 보유 대비  SQL 건수  구간')
        for x in summarize(rs, SEGMENTS[t]):
            c = x['cells']
            hold = f'{c[6]:>13.1%}' if c[6] is not None else ' ' * 13
            print(f"{c[4]:>11,.2f}{c[5]:>15.1%} {hold} {c[10]:>9.1f}  {c[0] or '   ' + c[1]}")


def main():
    parser = argparse.ArgumentParser(description='가격 제안 수락과 등록 가격 결제의 처리 구간별 시간과 비중을 집계한다.')
    parser.add_argument('--dir', default=str(Path(__file__).resolve().parent), help='로그 추출 CSV가 있고 결과를 저장할 디렉터리')
    parser.add_argument('--run-id', help='집계할 실행 ID')
    parser.add_argument('--output', help='만들 Excel 파일')
    args = parser.parse_args()
    folder = Path(args.dir).resolve()

    web, db = find_one(folder, '*_웹애플리케이션로그_1_원본추출.csv'), find_one(folder, '*_DB로그_1_p6spy기록_원본추출.csv')
    requests = read_steps(web)
    if not requests:
        sys.exit(f'{web.name}에 테스트 요청의 단계 로그가 없습니다.')
    run_id = choose_run(requests, args.run_id, folder)
    output = Path(args.output) if args.output else folder / f'{run_id}_처리구간별시간과비중.xlsx'
    if output.exists():
        sys.exit(f'출력 파일이 이미 있습니다. 파일을 옮기거나 --output으로 다른 이름을 지정하세요: {output}')

    data, excluded = {ACCEPT: [], PAY: []}, []
    for (run, req_id), r in requests.items():
        if run != run_id:
            continue
        r['type'] = PREFIX[req_id.split('-')[0]]
        why = segment_times(r)
        if why:
            excluded.append((r, why))
        else:
            data[r['type']].append(r)
    data = {t: rs for t, rs in data.items() if rs}
    if not data:
        sys.exit('구간을 모두 계산할 수 있는 요청이 없습니다. 제외한 이유: ' + str(Counter(why for _, why in excluded)))
    attach_sql(db, [r for rs in data.values() for r in rs])

    print(f'실행 ID: {run_id}')
    print_summary(data)
    print(f'\n집계에서 제외한 요청: {len(excluded)}건' + ''.join(f'\n  {n}건: {why}' for why, n in Counter(w for _, w in excluded).items()))
    write_excel(output, run_id, data, excluded)
    print(f'저장한 파일: {output}')


if __name__ == '__main__':
    main()
