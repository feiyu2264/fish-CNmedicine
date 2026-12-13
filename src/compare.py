# -*- coding: utf-8 -*-
"""修订版：清理表格噪声、章节取 herbs.json、剔除空项"""
import glob
import io
import json
import os
import re

RAW = sorted(glob.glob('raw/*.txt'))
HERBS = json.load(io.open('herbs.json', encoding='utf-8'))
NAMES = {h['name'] for h in HERBS}
BY_NAME = {h['name']: h for h in HERBS}

CJK = re.compile(r'([\u4e00-\u9fa5，。；：、（）“”‘’！？])\s+([\u4e00-\u9fa5，。；：、（）“”‘’！？])')
JUNK = re.compile(r'(【?鉴别用药】?|鉴别用药|本章要求|作用特点|其他功效|共性|个\s*性|个　性)')


def clean(s):
    s = s.replace('\t', ' ').replace('\u3000', ' ')
    s = JUNK.sub('', s)
    s = re.sub(r'[ \u3000]+', ' ', s).strip()
    for _ in range(3):
        s = CJK.sub(r'\1\2', s)
    s = re.sub(r'\s*([，。；：、）])\s*', r'\1', s)
    s = re.sub(r'[，、；•·]\s*(?=[，。；、])', '', s)
    s = s.lstrip('，；、。•·| 　')
    s = s.rstrip('，；、| 　')
    return s.strip()


def slides(text):
    out, cur = [], None
    for line in text.split('\n'):
        if line.startswith('### slide'):
            if cur is not None:
                out.append('\n'.join(cur))
            cur = []
        elif cur is not None:
            cur.append(line)
    if cur is not None:
        out.append('\n'.join(cur))
    return out


def grid(lines):
    rows = []
    for line in lines:
        if '|' not in line:
            if rows:
                rows[-1][-1] = (rows[-1][-1] + '\n' + line).strip()
            elif line.strip():
                rows.append([line])
            continue
        cells = [c.strip() for c in line.split('|')]
        if cells and cells[0] == '':
            cells = cells[1:]
        rows.append(cells)
    return rows


def known(name):
    name = re.sub(r'\s+', '', clean(name))
    if name in NAMES:
        return name
    for n in NAMES:
        if n and n in name and len(name) <= len(n) + 3:
            return n
    return ''


def pairs_from_slide(s):
    if '同' not in s or '异' not in s:
        return []
    rows = grid(s.split('\n'))
    names, same, diffs = [], '', []
    for cells in rows:
        head = clean(cells[0]) if cells else ''
        if head == '同':
            same = clean(' '.join(cells[1:]))
        elif head == '异':
            diffs = [clean(c) for c in cells[1:]]
        elif not names and 2 <= len([c for c in cells if clean(c)]) <= 3:
            cand = [known(c) for c in cells if clean(c)]
            if cand and all(cand) and len(cand) >= 2:
                names = cand
    if len(names) < 2 or len(same) < 6:
        return []
    out = []
    for i, n in enumerate(names):
        if i >= len(diffs):
            break
        d = diffs[i]
        if len(d) < 4:
            continue
        out.append({'name': n, 'same': same, 'diff': d})
    return out if len(out) >= 2 else []


def table_from_slide(s):
    if '共性' not in s:
        return []
    rows = grid(s.split('\n'))
    out, shared = [], ''
    for cells in rows:
        if not cells:
            continue
        if '共性' in ''.join(cells[:3]) or '个' in ''.join(cells[:3]):
            continue
        name = known(cells[0])
        if not name:
            continue
        body = [clean(c) for c in cells[1:]]
        if len(body) < 2:
            continue
        common = body[0]
        diff = '；'.join(x for x in body[1:] if x)
        if common:
            shared = common
        if len(diff) < 4:
            continue
        out.append({'name': name, 'same': shared, 'diff': diff})
    if not shared:
        for x in out:
            if x['same']:
                shared = x['same']
                for y in out:
                    y['same'] = shared
                break
    return out if len(out) >= 2 else []


def order_key(name):
    h = BY_NAME.get(name)
    return h['no'] if h else 9999


def main():
    entries, seen = [], set()
    for fn in RAW:
        text = io.open(fn, encoding='utf-8').read()
        for s in slides(text):
            got, kind = [], 'diff'
            if '鉴别用药' in s:
                got = pairs_from_slide(s) or table_from_slide(s)
            elif '共性' in s:
                got = table_from_slide(s)
                kind = 'common'
            if not got:
                continue
            key = (tuple(x['name'] for x in got), got[0]['same'][:24], got[0]['diff'][:16])
            if key in seen:
                continue
            seen.add(key)
            first = BY_NAME.get(got[0]['name'], {})
            entries.append({
                'chapter': first.get('chapter', ''),
                'section': first.get('section', ''),
                'kind': kind,
                'herbs': got,
            })
    entries.sort(key=lambda e: order_key(e['herbs'][0]['name']))
    io.open('compare.json', 'w', encoding='utf-8').write(
        json.dumps(entries, ensure_ascii=False, indent=1))
    names = {h['name'] for e in entries for h in e['herbs']}
    print('entries', len(entries), 'herbs', len(names))
    for e in entries:
        print('-', e['chapter'][:10], '/', e['section'], '::', ' · '.join(h['name'] for h in e['herbs']))
        print('   同:', e['herbs'][0]['same'][:60])
        for h in e['herbs']:
            print('    ', h['name'], '异:', h['diff'][:70])


main()
