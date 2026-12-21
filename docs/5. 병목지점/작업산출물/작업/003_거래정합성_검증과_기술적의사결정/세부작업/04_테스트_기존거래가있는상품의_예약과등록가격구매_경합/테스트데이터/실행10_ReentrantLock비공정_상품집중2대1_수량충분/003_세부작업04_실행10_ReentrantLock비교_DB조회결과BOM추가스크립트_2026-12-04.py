# -*- coding: utf-8 -*-
"""지정한 디렉터리의 DB 조회 결과 CSV(*_DB_*.csv) 가운데 BOM이 없는 파일의 맨 앞에 UTF-8 BOM을 추가한다.
- 추가하기 전에 원래 파일을 백업 디렉터리에 같은 이름으로 복사한다(수정 시각 유지). 백업 파일이 이미 있으면 중단한다.
- 파일 내용이 UTF-8로 읽히지 않으면 그 파일은 바꾸지 않는다.
- 추가한 뒤 BOM 뒤의 내용이 원래 파일과 바이트 단위로 같은지 확인하고, 수정 시각과 접근 시각을 원래 값으로 되돌린다."""
import os
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
BOM = b'\xef\xbb\xbf'
backup_root = Path(sys.argv[1])
targets = [(Path(sys.argv[i]), sys.argv[i + 1]) for i in range(2, len(sys.argv), 2)]

for directory, backup_name in targets:
    backup_dir = backup_root / backup_name
    backup_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(directory.glob('*_DB_*.csv')):
        raw = path.read_bytes()
        if raw.startswith(BOM):
            print(f'건너뜀(이미 BOM 있음): {path.name}')
            continue
        try:
            raw.decode('utf-8')
        except UnicodeDecodeError:
            print(f'건너뜀(UTF-8 아님): {path.name}')
            continue
        backup = backup_dir / path.name
        if backup.exists() and backup.read_bytes() != raw:
            sys.exit(f'내용이 다른 백업 파일이 이미 있어 중단: {backup}')
        st = os.stat(path)
        if not backup.exists():
            shutil.copy2(path, backup)
        try:
            with open(path, 'r+b') as f:
                f.write(BOM + raw)
        except PermissionError:
            print(f'건너뜀(다른 프로그램이 파일을 열고 있음): {directory.name}/{path.name}')
            continue
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        after = path.read_bytes()
        ok = after == BOM + raw and backup.read_bytes() == raw and os.stat(path).st_mtime_ns == st.st_mtime_ns
        print(f'BOM 추가: {directory.name}/{path.name}  내용 동일·수정 시각 유지={ok}')
