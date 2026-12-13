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

    # 配伍跳转：只有真正有内容的药才给索引（松子仁这种课件没展开的不跳）
    name2i = {}
    for h in herbs:
        has = bool(h.get('effect')) or bool(h.get('apps')) or bool(h.get('ap'))
        if not has:
            continue
        name2i[h['name']] = h['no']
    for short, full in [('藿香', '广藿香'), ('禹白附', '白附子'), ('白芥子', '芥子'),
                        ('麦门冬', '麦冬'), ('天门冬', '天冬'), ('罗布麻', '罗布麻叶'),
                        ('神曲', '六神曲')]:
        if short not in name2i and full in name2i:
            name2i[short] = name2i[full]
    html = html.replace('__NAME2I__', json.dumps(name2i, ensure_ascii=False, separators=(',', ':')))

    # 日志页数据：版本更新 + 历史公告（随发包更新，App 里离线也能看）
    hist_path = os.path.join(BASE, 'repo-data', 'history.json')
    hist = {'versions': [], 'announcements': []}
    if os.path.exists(hist_path):
        hist = json.load(open(hist_path, encoding='utf-8'))
    log_json = json.dumps(hist, ensure_ascii=False, separators=(',', ':'))
    log_json = log_json.replace('</', '<' + chr(92) + '/')
    html = html.replace('__LOCAL_LOG__', log_json)
    out_dir = os.path.join(BASE, 'site')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('written %s  %.0f KB  herbs=%d chapters=%d dist=%d locs=%d' %
          (out, os.path.getsize(out) / 1024, len(herbs), len(chapters), len(dist), len(locs)))


if __name__ == '__main__':
    main()
