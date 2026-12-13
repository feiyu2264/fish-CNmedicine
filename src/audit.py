# -*- coding: utf-8 -*-
"""全量体检 v2：区分「课件本来没有」和「该有却被解析丢了」"""
import json
import re
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

HERBS = json.load(open('herbs.json', encoding='utf-8'))

NUMISH = re.compile(r"[0-9０-９%％～~]")
LABEL = re.compile(r"应用要点|常用配伍|经典配伍|Effection|Application|用法用量")
SENT_START = re.compile(r"^(本品|凡|其|该|据|此|若|故|又|如|方中|二者|总之|是以)")
TRAIL = re.compile(r"[，、；：,]$")

FIELDS = (("usage", "用法用量", 4), ("caution", "使用注意", 4),
          ("effect", "功效", 2), ("taste", "性味", 2), ("meridian", "归经", 2))


def bad_app(a):
    t, k, p = a.get("t", ""), a.get("k", ""), a.get("p", "")
    out = []
    if len(t) < 2:
        out.append("标题过短")
    if NUMISH.search(t):
        out.append("标题含数字")
    if LABEL.search(t):
        out.append("标题混入标签")
    if SENT_START.match(t):
        out.append("标题是整句")
    if len(t) > 48:
        out.append("标题过长")
    if LABEL.search(k):
        out.append("要点混入标签")
    if LABEL.search(p):
        out.append("配伍混入标签")
    if TRAIL.search(k):
        out.append("要点被截断")
    return out


def bad_text(v, minlen):
    out = []
    if not v:
        return ["空"]
    if LABEL.search(v):
        out.append("混入标签")
    if TRAIL.search(v):
        out.append("结尾截断")
    if len(v) < minlen:
        out.append("过短")
    if v.count("（") != v.count("）"):
        out.append("括号不配对")
    if v.count("“") != v.count("”"):
        out.append("引号不配对")
    return out


def main():
    real, missing = {}, {}
    for h in HERBS:
        name = h["name"]
        lab = h.get("_lab") or {}
        probs, gaps = [], []
        if not h.get("apps"):
            (probs if lab.get("apply") else gaps).append(("应用", "整条缺失", ""))
        for i, a in enumerate(h.get("apps") or []):
            for tag in bad_app(a):
                probs.append(("应用%d" % (i + 1), tag, a.get("t", "")))
        for field, label, minlen in FIELDS:
            tags = bad_text(h.get(field) or "", minlen)
            for tag in tags:
                if tag == "空" and not lab.get(field):
                    gaps.append((label, "课件未给", ""))
                elif tag == "空":
                    probs.append((label, "该有内容却空", ""))
                elif not (field in ("taste", "meridian") and tag == "空"):
                    probs.append((label, tag, (h.get(field) or "")[:34]))
        if probs:
            real[name] = probs
        if gaps:
            missing[name] = gaps

    print("=== 真问题: %d 味 | 课件本来就没有: %d 味 ===" % (len(real), len(missing)))
    counter = {}
    for probs in real.values():
        for _, tag, _ in probs:
            counter[tag] = counter.get(tag, 0) + 1
    for tag, n in sorted(counter.items(), key=lambda x: -x[1]):
        print("  %-12s %d" % (tag, n))
    print()
    for name, probs in real.items():
        print("%s：%s" % (name, " / ".join(sorted(set(t for _, t, _ in probs)))))
        if "--all" in sys.argv:
            for f, t, s in probs[:8]:
                print("    %s %s → %s" % (f, t, s))


if __name__ == "__main__":
    main()
