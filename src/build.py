# -*- coding: utf-8 -*-
"""把 herbs.json 打包进单文件网页 site/index.html（手机端复习站）"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
CH_NO = ['解表药', '清热药', '泻下药', '祛风湿药', '化湿药', '利水渗湿药', '温里药',
         '理气药', '消食药', '驱虫药', '止血药', '活血化瘀药', '化痰止咳平喘药',
         '安神药', '平肝息风药', '开窍药', '补虚药', '收涩药',
         '攻毒杀虫止痒药', '拔毒化腐生肌药']
CH_NUM = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 27, 28]
NO = dict(zip(CH_NO, CH_NUM))


def main():
    herbs = json.load(open(os.path.join(BASE, 'herbs.json'), encoding='utf-8'))
    chapters = []
    for i, h in enumerate(herbs):
        h['no'] = i
        h['chno'] = NO.get(h['chapter'], 0)
        key = h['chapter']
        if not chapters or chapters[-1]['name'] != key:
            if not any(c['name'] == key for c in chapters):
                chapters.append({'name': key, 'chno': h['chno'], 'n': 0})
        for c in chapters:
            if c['name'] == key:
                c['n'] += 1
                break
    missing = [h['chapter'] for h in herbs if not h['chno']]
    if missing:
        raise SystemExit('未映射章节: %s' % sorted(set(missing)))

    dist = []
    cpath = os.path.join(BASE, 'compare.json')
    if os.path.exists(cpath):
        dist = json.load(open(cpath, encoding='utf-8'))
    herbs = [{k: v for k, v in h.items() if not k.startswith('_')} for h in herbs]
    locs = []
    for h in herbs:
        for t, k in zip(h.get('loc') or [], h.get('locK') or []):
            locs.append({'n': h['no'], 't': t, 'k': k or '其他'})
    payload = {'herbs': herbs, 'chapters': chapters, 'dist': dist, 'locs': locs}
    data = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    tpl = open(os.path.join(BASE, 'site.template.html'), encoding='utf-8').read()
    html = tpl.replace('__DATA__', data)
    out_dir = os.path.join(BASE, 'site')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('written %s  %.0f KB  herbs=%d chapters=%d dist=%d locs=%d' %
          (out, os.path.getsize(out) / 1024, len(herbs), len(chapters), len(dist), len(locs)))


if __name__ == '__main__':
    main()
