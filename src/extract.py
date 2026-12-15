# -*- coding: utf-8 -*-
"""Build herbs.json from the courseware text dumps."""

import os, re, json, glob

RAW = r".\raw"

TAXONOMY = [
    (8, "解表药", [
        ("发散风寒药", [("掌握", ["麻黄", "桂枝", "紫苏", "荆芥", "防风", "羌活", "白芷"]),
                   ("熟悉", ["生姜", "香薷", "细辛", "藁本", "苍耳子", "辛夷"])]),
        ("发散风热药", [("掌握", ["薄荷", "牛蒡子", "桑叶", "菊花", "柴胡", "葛根"]),
                   ("熟悉", ["蝉蜕", "蔓荆子", "升麻"]),
                   ("了解", ["淡豆豉"])]),
    ]),
    (9, "清热药", [
        ("清热泻火药", [("掌握", ["石膏", "知母", "栀子", "夏枯草"]),
                    ("熟悉", ["芦根", "天花粉", "淡竹叶", "决明子"])]),
        ("清热燥湿药", [("掌握", ["黄芩", "黄连", "黄柏"]),
                    ("熟悉", ["龙胆", "苦参"]),
                    ("了解", ["秦皮", "白鲜皮"])]),
        ("清热解毒药", [("掌握", ["金银花", "连翘", "板蓝根", "蒲公英", "鱼腥草", "射干", "白头翁"]),
                    ("熟悉", ["穿心莲", "大青叶", "青黛", "贯众", "野菊花", "土茯苓", "山豆根", "白花蛇舌草", "熊胆"]),
                    ("了解", ["紫花地丁", "重楼", "大血藤", "败酱草"])]),
        ("清热凉血药", [("掌握", ["生地黄", "玄参", "牡丹皮", "赤芍"]),
                    ("熟悉", ["紫草", "水牛角"])]),
        ("清虚热药", [("掌握", ["青蒿", "地骨皮"]),
                   ("熟悉", ["银柴胡", "胡黄连"]),
                   ("了解", ["白薇"])]),
    ]),
    (10, "泻下药", [
        ("攻下药", [("掌握", ["大黄", "芒硝"]), ("了解", ["番泻叶", "芦荟"])]),
        ("润下药", [("了解", ["火麻仁", "郁李仁", "松子仁"])]),
        ("峻下逐水药", [("熟悉", ["甘遂", "巴豆"]), ("了解", ["牵牛子", "京大戟", "芫花", "商陆"])]),
    ]),
    (11, "祛风湿药", [
        ("祛风寒湿药", [("掌握", ["独活", "木瓜", "威灵仙"]), ("熟悉", ["川乌", "蕲蛇"])]),
        ("祛风湿热药", [("掌握", ["秦艽", "防己"]), ("了解", ["豨莶草", "络石藤", "雷公藤"])]),
        ("祛风湿强筋骨药", [("掌握", ["桑寄生"]), ("熟悉", ["五加皮"]), ("了解", ["狗脊"])]),
    ]),
    (12, "化湿药", [
        ("化湿药", [("掌握", ["藿香", "苍术", "厚朴"]), ("熟悉", ["砂仁", "豆蔻"]), ("了解", ["佩兰", "草果"])]),
    ]),
    (13, "利水渗湿药", [
        ("利水消肿药", [("掌握", ["茯苓", "薏苡仁", "泽泻"]), ("熟悉", ["猪苓"]), ("了解", ["香加皮"])]),
        ("利尿通淋药", [("掌握", ["车前子"]), ("熟悉", ["滑石", "木通", "石韦"]),
                    ("了解", ["瞿麦", "地肤子", "海金沙", "萆薢"])]),
        ("利湿退黄药", [("掌握", ["茵陈", "金钱草", "虎杖"])]),
    ]),
    (14, "温里药", [
        ("温里药", [("掌握", ["附子", "干姜", "肉桂", "吴茱萸"]), ("熟悉", ["小茴香", "丁香", "高良姜", "花椒"]),
                 ("了解", ["胡椒", "荜茇", "荜澄茄"])]),
    ]),
    (15, "理气药", [
        ("理气药", [("掌握", ["陈皮", "枳实", "木香", "香附"]), ("熟悉", ["青皮", "沉香", "川楝子", "薤白"]),
                 ("了解", ["檀香", "乌药", "荔枝核", "佛手", "柿蒂"])]),
    ]),
    (16, "消食药", [
        ("消食药", [("掌握", ["山楂", "六神曲", "麦芽"]), ("熟悉", ["莱菔子", "鸡内金"]), ("了解", ["稻芽"])]),
    ]),
    (17, "驱虫药", [
        ("驱虫药", [("掌握", ["使君子", "苦楝皮", "槟榔"]),
                 ("了解", ["南瓜子", "鹤草芽", "雷丸", "鹤虱", "榧子"])]),
    ]),
    (18, "止血药", [
        ("凉血止血药", [("掌握", ["小蓟", "地榆"]), ("熟悉", ["大蓟", "槐花", "侧柏叶", "白茅根"]),
                    ("了解", ["苎麻根"])]),
        ("化瘀止血药", [("掌握", ["三七", "茜草"]), ("熟悉", ["蒲黄"])]),
        ("收敛止血药", [("掌握", ["白及"]), ("了解", ["仙鹤草", "棕榈炭", "血余炭"])]),
        ("温经止血药", [("掌握", ["艾叶"]), ("了解", ["炮姜"])]),
    ]),
    (19, "活血化瘀药", [
        ("活血止痛药", [("掌握", ["川芎", "郁金", "延胡索"]), ("熟悉", ["姜黄", "乳香"]), ("了解", ["没药", "五灵脂"])]),
        ("活血调经药", [("掌握", ["丹参", "红花", "桃仁", "益母草", "牛膝"]), ("熟悉", ["鸡血藤"])]),
        ("活血疗伤药", [("掌握", ["土鳖虫", "马钱子"]), ("了解", ["自然铜", "苏木", "骨碎补", "血竭"])]),
        ("破血消癥药", [("掌握", ["莪术", "水蛭"]), ("了解", ["三棱"])]),
    ]),
    (20, "化痰止咳平喘药", [
        ("温化寒痰药", [("掌握", ["半夏"]), ("熟悉", ["天南星"]),
                    ("了解", ["禹白附", "白芥子", "皂荚", "旋覆花", "白前"])]),
        ("清化热痰药", [("掌握", ["川贝母", "浙贝母", "瓜蒌", "桔梗"]), ("熟悉", ["竹茹"]),
                    ("了解", ["竹沥", "天竺黄", "前胡", "海藻", "昆布", "黄药子", "海蛤壳"])]),
        ("止咳平喘药", [("掌握", ["苦杏仁", "紫苏子", "百部", "桑白皮", "葶苈子"]),
                    ("熟悉", ["紫菀", "款冬花", "马兜铃", "枇杷叶", "白果"])]),
    ]),
    (21, "安神药", [
        ("重镇安神药", [("掌握", ["朱砂", "龙骨"]), ("了解", ["磁石", "琥珀"])]),
        ("养心安神药", [("掌握", ["酸枣仁"]), ("了解", ["首乌藤", "合欢皮", "柏子仁", "远志"])]),
    ]),
    (22, "平肝息风药", [
        ("平抑肝阳药", [("掌握", ["石决明", "牡蛎", "代赭石"]), ("熟悉", ["珍珠母", "刺蒺藜", "罗布麻"])]),
        ("息风止痉药", [("掌握", ["羚羊角", "牛黄", "钩藤", "天麻"]), ("熟悉", ["地龙", "全蝎", "蜈蚣", "僵蚕"]),
                    ("了解", ["珍珠"])]),
    ]),
    (23, "开窍药", [
        ("开窍药", [("掌握", ["麝香", "石菖蒲"]), ("熟悉", ["冰片"]), ("了解", ["苏合香"])]),
    ]),
    (24, "补虚药", [
        ("补气药", [("掌握", ["人参", "党参", "黄芪", "白术", "甘草"]), ("熟悉", ["西洋参", "山药", "大枣"]),
                 ("了解", ["太子参", "白扁豆", "蜂蜜"])]),
        ("补阳药", [("掌握", ["鹿茸", "淫羊藿", "杜仲", "续断", "菟丝子"]), ("熟悉", ["紫河车", "巴戟天", "补骨脂"]),
                 ("了解", ["肉苁蓉", "益智仁", "沙苑子", "蛤蚧", "冬虫夏草"])]),
        ("补血药", [("掌握", ["当归", "熟地黄", "何首乌", "白芍", "阿胶"])]),
        ("补阴药", [("掌握", ["北沙参", "麦门冬", "龟甲", "鳖甲"]), ("熟悉", ["天门冬", "玉竹", "石斛", "百合", "枸杞子"]),
                 ("了解", ["南沙参", "黄精", "墨旱莲", "女贞子"])]),
    ]),
    (25, "收涩药", [
        ("固表止汗药", [("熟悉", ["麻黄根", "浮小麦"])]),
        ("敛肺涩肠药", [("掌握", ["五味子", "乌梅"]), ("熟悉", ["诃子", "肉豆蔻"]), ("了解", ["五倍子", "赤石脂"])]),
        ("固精缩尿止带药", [("掌握", ["山茱萸", "桑螵蛸", "莲子"]), ("熟悉", ["海螵蛸", "芡实"]),
                     ("了解", ["覆盆子", "金樱子"])]),
    ]),
    (27, "攻毒杀虫止痒药", [
        ("攻毒杀虫止痒药", [("掌握", ["硫黄", "雄黄"]),
                      ("了解", ["白矾", "蛇床子", "蟾酥", "土荆皮", "蜂房", "大蒜"])]),
    ]),
    (28, "拔毒化腐生肌药", [
        ("拔毒化腐生肌药", [("掌握", ["升药"]), ("熟悉", ["炉甘石", "硼砂"]), ("了解", ["砒石", "铅丹"])]),
    ]),
]

FILE_MAP = {
    8: "第8章 解表药 副本", 9: None, 10: "第10章 泻下药 副本",
    11: "第11章 祛风湿药 副本(1)", 12: "第12章 化湿药 副本(1)",
    13: "第13章 利水渗湿药 副本", 14: "第14章 温里药 副本",
    15: "第15章 理气药 副本", 16: "第16章 消食药 副本",
    17: "第17章 驱虫药 副本", 18: "第18章 止血药 副本",
    19: "第19章 活血化瘀药 副本", 20: "第20章 化痰止咳平喘药 副本",
    21: "第21章 安神药 副本", 22: "第22章 平肝息风药 副本",
    23: "第23章 开窍药 副本", 24: None, 25: "第25章 收涩药 副本",
    27: "第27章 攻毒杀虫止痒药 副本", 28: "第28章",
}

CH9_FILES = ["第9章 清热药（一） 副本", "第9章 清热药（二） 副本", "第9章 清热药（三）副本"]
CH24_FILES = ["第24章 补虚药（一） 副本", "第24章 补虚药（二） 副本"]


def load_slides(fname):
    txt = open(os.path.join(RAW, fname + ".txt"), encoding="utf-8").read()
    out = []
    for s in re.split(r"### slide ", txt)[1:]:
        num, _, body = s.partition("\n")
        out.append((int(num), body))
    return out


def norm(s):
    s = s.replace("\u3000", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def strip_inner_spaces(s):
    # 麻 黄 -> 麻黄 ; keep single spaces around latin
    return re.sub(r"(?<=[\u4e00-\u9fa5])\s+(?=[\u4e00-\u9fa5])", "", s).strip()


HERB_TITLE_RE = re.compile(r"^(?:\d+\s*[.．、]\s*)?([\u4e00-\u9fa5 ]{1,10}?)\s*(（附[^）]*）)?\s*《[^》]{1,30}》\s*$")
BOOK_ONLY_RE = re.compile(r"^《[^》]{1,30}》\s*$")
NAME_LINE_RE = re.compile(r"^(?:\d+\s*[.．、]\s*)?([\u4e00-\u9fa5 ]{1,10}?)\s*(（附[^）]*）)?\s*$")

ALIAS = {
    "藿香": "广藿香", "禹白附": "白附子", "白芥子": "芥子",
    "麦门冬": "麦冬", "天门冬": "天冬", "罗布麻": "罗布麻叶",
}


def find_title(body):
    """Return (names, source) for a title slide; names may hold several herbs."""
    lines = [norm(l) for l in body.splitlines() if norm(l)]
    for i, l in enumerate(lines):
        if "】" in l:
            continue
        m = HERB_TITLE_RE.match(l)
        if m:
            nm = strip_inner_spaces(m.group(1))
            if nm and len(nm) >= 2:
                return [nm], (m.group(2) or "")
        # two-line form: name line, next line is just the source book
        if i + 1 < len(lines) and BOOK_ONLY_RE.match(lines[i + 1]):
            m2 = NAME_LINE_RE.match(l)
            if m2:
                nm = strip_inner_spaces(m2.group(1))
                if nm and 2 <= len(nm) <= 10:
                    return [nm], lines[i + 1]
        # multi-herb line: 稻芽、谷芽
        if "、" in l and i + 1 < len(lines) and BOOK_ONLY_RE.match(lines[i + 1]) is None:
            pass
    # multi-herb line such as 稻芽、谷芽 is handled by the caller's fallback
    return None, None


def extract_sections(slides, section_names):
    """Return list of (section, [(slide_no, body)]) following section headers."""
    sections = []
    cur_name = section_names[0] if section_names else ""
    cur = []
    for num, body in slides:
        lines = [norm(x) for x in body.splitlines() if norm(x)]
        head = lines[0] if lines else ""
        matched = None
        for sn in section_names:
            if re.fullmatch(r"(第[一二三四五六七八九十]+节\s*)?" + re.escape(sn) + r"\s*", strip_inner_spaces(head)):
                matched = sn
                break
        if matched:
            if cur:
                sections.append((cur_name, cur))
            cur_name, cur = matched, []
            continue
        cur.append((num, body))
    if cur:
        sections.append((cur_name, cur))
    return sections


def clean_block(t):
    t = t.replace("\u00a0", " ")
    lines = [norm(l) for l in t.splitlines()]
    lines = [l for l in lines if l]
    return "\n".join(lines)


FIELD_RE = {
    "nature": r"【(?:药性|药效|性味)】\s*([\s\S]*?)(?=【|$)",
    "effect": r"【功效】\s*([\s\S]*?)(?=【|$)",
    "apply": r"【应用】\s*([\s\S]*?)(?=【|$)",
    "usage": r"【用法用量】\s*([\s\S]*?)(?=【|$)",
    "caution": r"【使用注意】\s*([\s\S]*?)(?=【|$)",
    "source": r"【来源】\s*([\s\S]*?)(?=【|$)",
}


def one_line(s, limit=160):
    s = re.sub(r"\s*\n\s*", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s[:limit]


def smart_trim(txt, limit):
    """按句号收口，别把句子砍一半"""
    txt = (txt or "").strip()
    if len(txt) <= limit:
        return re.sub(r"[，、；\s]+$", "", txt)
    cut = txt[:limit]
    for sep in ("。", "；"):
        j = cut.rfind(sep)
        if j > limit * 0.5:
            return cut[:j + 1]
    for sep in ("，", "、", "：", "；", "。"):
        j = cut.rfind(sep)
        if j > limit * 0.3:
            return cut[:j + (1 if sep in "。；" else 0)]
    return cut


def cjk_semis(s):
    s = re.sub(r"(?<=[\u4e00-\u9fa5]{2})[ \t\u3000]+(?=[\u4e00-\u9fa5]{2})", "；", s)
    s = re.sub(r"(?<=[\u4e00-\u9fa5])\s+(?=[\u4e00-\u9fa5])", "", s)
    s = re.sub(r"\s*([，。；：、）])\s*", r"\1", s)
    return s.strip()

def cjk_clean(s):
    s = re.sub(r"(?<=[\u4e00-\u9fa5])\s+(?=[\u4e00-\u9fa5])", "", s)
    s = re.sub(r"\s*([，。；：、）])\s*", r"\1", s)
    return s.strip()


def cjk_commas(s):
    """空白在汉字之间时视为并列项分隔，换成逗号（用于功效/性味）"""
    s = re.sub(r"(?<=[\u4e00-\u9fa5])[ \t\u3000]+(?=[\u4e00-\u9fa5])", "，", s)
    s = re.sub(r"\s*([，。；：、）])\s*", r"\1", s)
    return s.strip()


def join_lines(block, joiner="，", limit=None):
    parts = [cjk_commas(p.strip()) for p in block.split("\n") if p.strip()]
    out = joiner.join(parts)
    out = re.sub(r"([，；])\1+", r"\1", out).strip("，； ")
    if limit:
        out = out[:limit]
    return out


def paragraphs(block, n):
    parts = [cjk_clean(p.strip()) for p in block.split("\n") if p.strip()]
    return "".join(parts[:n])


CASE_RX = re.compile(r"(?=[\u4e00-\u9fa5]某[，,]|患者[，、]|病案|治验|按[:：]|连服|服后"
                      r"|舌如|舌质|脉象|脉[弦数滑细沉浮]|今喉|刻诊|初诊|复诊|二诊|三诊"
                      r"|上方|此证|该患|继服|再服)")

CAUTION_KW = ("慎用", "慎服", "忌用", "忌服", "忌", "不宜", "禁用", "禁服", "孕妇", "注意",
              "不可", "勿", "不宜用", "有毒", "大毒", "小毒", "中毒", "月经过多", "过敏")


def trim_caution(block):
    """使用注意只留讲禁忌的句子；医案、病案句子丢掉"""
    txt = paragraphs(block, 4).replace("\n", "")
    sents = [x.strip() for x in re.split(r"(?<=[。；!？])", txt) if x.strip()]
    keep = []
    for sent in sents:
        if CASE_RX.search(sent):
            continue
        if re.search(r"掌握|熟悉|了解|教学大纲|大纲要求|性能特点|适应范围", sent):
            continue
        if any(k in sent for k in CAUTION_KW):
            keep.append(sent)
            if len("".join(keep)) > 110:
                break
    out = "".join(keep).strip("，。； ")
    out = re.sub(r"(十八反|十九畏|十八反十九畏|配伍禁忌|妊娠禁忌)[。；，、\s]*$", "", out)
    out = re.sub(r"[。；，、\s]+$", "", out)
    if not out:      # 一句禁忌词都没有时，退回第一句
        out = sents[0].strip("，。； ") if sents else ""
    return out[:140]


LOC_RX = re.compile(r"要药|常用药|首选药|圣药|专药|主药")


CUT_MARKS = ("鉴别用药", "本章要求", "【鉴别用药】")
SECTION_RX = re.compile(r"^第[一二三四五六七八九十]+[节章]\s*\S{0,8}$")


def cut_zone(txt):
    """把区块切到表格/小结之前；表格行（含 |）和小节标题之后的内容丢掉"""
    if not txt:
        return ""
    for m in CUT_MARKS:
        i = txt.find(m)
        if i > 0:
            txt = txt[:i]
    keep = []
    for line in txt.split("\n"):
        st = line.strip()
        if "|" in st:
            continue
        if SECTION_RX.match(st) and keep:
            break
        if re.match(r"^(掌握|熟悉|了解)\s*[:：]", st) and keep:
            break
        m_out = re.search(r"第[一二三四五六七八九十]+[节章]|(?:掌握|熟悉|了解)(?:[:：]|[\u4e00-\u9fa5]{2})", st)
        if m_out and keep and m_out.start() > 0:
            keep.append(line[:m_out.start()])
            break
        keep.append(line)
    return "\n".join(keep)


def normalize_parens(txt):
    """半角括号统一成全角，避免「（补血活血)」这种"""
    if not txt:
        return txt
    txt = re.sub(r"\(([^()\n]{1,60})\)", r"（\1）", txt)
    txt = txt.replace(")", "）")
    return txt


def parse_herb(blob, name=""):
    d = {}
    for k, rx in FIELD_RE.items():
        m = re.search(rx, blob)
        d[k] = m.group(1) if m else ""
    # 功效: 截到数字序号（应用）之前，去重
    eff = join_lines(d["effect"], "，", 160)
    m = re.search(r"(?<![\d.．])\d{1,2}[.．、]", eff)
    if m and m.start() > 4:
        eff = eff[:m.start()]
    STOP = re.compile(r"甘寒|辛温|苦寒|苦温|辛凉|甘温|质润|质坚|之品|功效|应用|Effection|Application|善|既|凡|均")
    toks, seen_t = [], set()
    for t in re.split(r"[，,、]", eff):
        t = re.sub(r"[A-Za-z]{3,}", "", t).strip(" 。；")
        if not t or t in seen_t:
            continue
        if STOP.search(t):   # 后面已经是性能/说明性文字了
            break
        seen_t.add(t)
        toks.append(t)
    toks = [t for t in toks if not re.match(r"^[而且并又]", t)]
    eff = "，".join(toks).replace("制：", "制用：", 1)
    if name:
        pos = eff.find(name)
        if pos > 2:
            eff = eff[:pos]
    eff = re.sub(r"[，；。]+$", "", eff)
    eff = re.sub(r"^(功效|【功效】)[:：]?", "", eff)
    eff = cut_zone(eff)
    i = eff.find("《")
    if i > 2:
        eff = eff[:i]
    eff = re.sub(r"[“”\"：\s]+$", "", eff)
    eff = re.sub(r"^(功效|【功效】|Effection)[:：\s]*", "", eff)
    d["effect"] = eff.strip("，。； 、“”")
    d["usage"] = normalize_parens(smart_trim(paragraphs(cut_zone(d["usage"]), 3), 170))
    d["caution"] = normalize_parens(trim_caution(cut_zone(d["caution"])))
    # 性味 / 归经 split
    nat = join_lines(d["nature"], "，", 100)
    nat = re.split(r"[。]", nat, 1)[0].strip("，。、 ")
    m = re.match(r"(.*?)(?:归|入)([\u4e00-\u9fa5、，\s]{1,20}?经)", nat)
    if m:
        d["taste"] = m.group(1).strip(" 。，、")
        d["meridian"] = "归" + cjk_clean(m.group(2))
    else:
        d["taste"] = nat.strip(" 。，、")
        d["meridian"] = ""
    if not d["meridian"]:
        head = blob.split("【应用】")[0]
        m2 = re.search(r"(?:归|入)([\u4e00-\u9fa5、，\s]{1,20}?经)", head)
        if m2:
            d["meridian"] = "归" + cjk_clean(m2.group(1))
            d["taste"] = re.sub(r"(?:归|入)[\u4e00-\u9fa5、，\s]{1,20}?经.*$", "", d["taste"]).strip("，。、 ")
    # 功效里混进来的归经残句
    d["effect"] = re.sub(r"(?:归|入)[\u4e00-\u9fa5、，]{1,20}?经[。；，]?", "", d.get("effect") or "").strip("，。；、 ")
    # 应用: numbered items and 应用要点
    apps = []
    app_zone = blob
    for cut_tok in ("【用法用量】", "【使用注意】"):
        _c = app_zone.find(cut_tok)
        if _c > 0:
            app_zone = app_zone[:_c]
    app_zone = cut_zone(app_zone)
    for m in re.finditer(r"(?<![\d.．])(\d{1,2})\s*[.．、]\s*([^\n。]{2,24})[。．]?", app_zone):
        n, title = m.group(1), cjk_clean(norm(m.group(2)))
        title = re.sub(r"^[\d.．、\s]+", "", title).strip("。． ，")
        if not title or len(title) < 2 or re.search(r"[【】]", title):
            continue
        if len(re.findall(r"[\u4e00-\u9fa5]", title)) < 2:   # 「～1g」这类
            continue
        if re.match(r"^[～~]", title):
            continue
        if re.match(r"^(本品|凡|其|该|据|此|若|故|又|如|方中|二者)", title):
            continue
        if re.search(r"[%％]|制法|混匀|成糊", title):
            continue
        if re.search(r"再过|每次|服下|此后|至治愈|[0-9]\s*g", title):
            continue
        tail = app_zone[m.end():m.end() + 120]
        key = re.search(r"应用要点[:：]\s*([^\n]{2,40})", tail)
        pair = re.search(r"(?:经典|常用)配伍[:：]\s*([^\n]{2,60})", tail)
        item = {"t": title, "k": cjk_clean(key.group(1)) if key else ""}
        if pair:
            item["p"] = cjk_semis(pair.group(1))
        apps.append(item)
    # dedupe by title
    seen, out = set(), []
    for a in apps:
        if a["t"] in seen:
            continue
        seen.add(a["t"])
        out.append(a)
    if not out:
        out = parse_labeled_apps(app_zone or d.get("apply", ""))
    if not out:
        out = parse_plain_apps(d.get("apply", ""))
    clean = []
    for a in out:
        t = (a.get("t") or "").strip("。．， 、；")
        if not t:
            continue
        item = {"t": t, "k": smart_trim((a.get("k") or "").strip("。．， 、；"), 120)}
        if a.get("p"):
            item["p"] = cjk_semis(a["p"]).strip("。．， 、；")
        clean.append(item)
    eff_toks = [t for t in re.split(r"[，、；]", d.get("effect") or "") if 2 <= len(t) <= 4]
    for a in clean:
        t = a["t"].lstrip("，、；。：”’\"' ")
        t = re.sub(r"^(应用要点|应用|要点|本章要求)[：:]\s*", "", t)
        for _ in range(4):
            hit = False
            for tk in eff_toks:
                if t.startswith(tk):
                    t = t[len(tk):].lstrip("，、； ")
                    hit = True
                    break
            if not hit:
                break
        a["t"] = t
    d["apps"] = [a for a in clean if a["t"]][:8]
    d["_lab"] = {
        "usage": "【用法用量】" in blob,
        "caution": "【使用注意】" in blob,
        "effect": "【功效】" in blob,
        "nature": "【药性】" in blob,
        "apply": "【应用】" in blob,
    }
    return d


LOC_KINDS = ("首选药", "圣药", "要药", "常用药", "专药", "主药")


def loc_kind(text):
    """给定位语归类：首选药 / 圣药 / 要药 / 常用药 / 专药 / 主药"""
    for k in LOC_KINDS:
        if k in text:
            return k
    return "其他"


CURATED_LOCS = {
    # 应用页单独一行，所在页没有药名，解析器挂不上
    "三七": ["伤科要药", "外伤首选药"],
    # 表格单元格跨行断开
    "鸡血藤": ["为治疗经脉不畅，络脉不和病证的常用药"],
    "赤石脂": ["为久泻久痢，下痢脓血之常用药物"],
    # 2026-12-15 逐条核对原文后的修正（全部照抄原文）
    "附子": ["用治亡阳证的主药"],              # 第14章 slide34 鉴别用药表 附子格
    "芡实": ["故为虚、实带下证之常用药物"],    # 第25章 slide108 鉴别表 芡实格
    "连翘": ["为疮家圣药"],                    # 第9章二 slide15 原文
    "紫河车": ["为滋补强壮之要药"],            # 第24章一 slide113 同 行
    "肉桂": ["治命门火衰之要药", "故为脾肾阳虚，寒凝诸痛，气血虚寒等证之要药"],  # 第14章 slide26/27
    "熟地黄": ["为养血补虚之要药和滋补肝肾之阴的主药"],  # 第24章二 slide52
    "鸡内金": ["为消食健胃之良药和治疗小儿疳积之要药"],  # 第16章 slide39
    "鹿茸": ["为滋补强壮之要药"],              # 第24章一 slide113 同 行（同紫河车）
}


def loc_ok(seg):
    """判断一个分句能不能当定位语：要带定位关键词，短，且不含字段名"""
    seg = seg.strip(" ：:（()）　|。，、；;")
    if not seg or len(seg) > 18:
        return False
    if not LOC_RX.search(seg):
        return False
    if re.search(r"功效|应用|共性|个性|来源|处方名|配伍|【|】|辅药", seg):
        return False
    if re.match(r"^(尤|亦|故|而|均|皆|又|最|为|系|是|乃)", seg):
        core = re.sub(r"^(尤|亦|故|而|均|皆|又|最|为|系|是|乃)+", "", seg)
        return len(core) >= 5
    return bool(re.search(r"^[^，。；、]{2,16}(要药|常用药|首选药|圣药|专药|主药)$", seg))


def dedupe_locs(locs):
    """「为治膏淋要药」「为治膏淋之要药」「膏淋要药」只留一条，保留更完整的写法"""
    def norm(x):
        x = re.sub(r"^(尤|亦|故|而|均|皆|又|最|为|系|是|乃)+", "", x)
        x = re.sub(r"^(为治|治疗|治|用于|对|于)+", "", x)
        x = x.replace("之", "").replace("的", "").replace("尤", "").replace("最", "")
        x = re.sub(r"(要药|常用药物|常用药|首选药|圣药|专药|主药)$", "", x)
        return x.strip("，。；、 ")
    out = []
    for x in sorted(locs, key=len):
        k = norm(x)
        if not k:
            continue
        if any(k in norm(y) or norm(y) in k for y in out):
            continue
        out.append(x)
    return out[:3]


def chapter_table_locs(all_slides, name_set):
    """章末「共性/个性」对照表：第一列是药名，后面几列里带定位语"""
    out = {}
    for raw in all_slides:
        for line in raw.splitlines():
            if "|" not in line or not LOC_RX.search(line):
                continue
            cells = [cjk_clean(c) for c in re.split(r"\|", line)]
            if not cells:
                continue
            owner = None
            for c in cells[:2]:
                c = c.strip(" 　：:")
                if c in name_set:
                    owner = c
                    break
            if not owner:
                continue
            found = []
            for cell in cells:
                for seg in re.split(r"[；;，,。]", cell):
                    seg = seg.strip(" ：:（()）　|。，、；;")
                    if not seg or not LOC_RX.search(seg) or len(seg) > 16:
                        continue
                    if not loc_ok(seg):
                        continue
                    if seg not in found:
                        found.append(seg)
            if found:
                out.setdefault(owner, [])
                for f in sorted(found, key=len):
                    if f not in out[owner]:
                        out[owner].append(f)
    return out


def row_locs(all_slides, name_set):
    """任何表格行里带定位语，就归给这一行里出现的药名（跨行拆开的另说）"""
    out = {}
    ordered = [n for n in sorted(name_set, key=len, reverse=True)]
    for raw in all_slides:
        for line in raw.splitlines():
            if "|" not in line or not LOC_RX.search(line):
                continue
            cells = [cjk_clean(c) for c in re.split(r"\|", line)]
            owners = []
            for c in cells[:2]:
                c = c.strip(" 　：:")
                hit = next((n for n in ordered if c == n or c.startswith(n)), None)
                if hit:
                    owners.append(hit)
            if not owners:
                continue
            got = []
            for cell in cells:
                for seg in re.split(r"[；;，,。]", cell):
                    if loc_ok(seg):
                        got.append(seg.strip(" ：:（()）　|。，、；;"))
            if not got:
                continue
            for o in owners:
                out.setdefault(o, [])
                for g in got:
                    if g not in out[o]:
                        out[o].append(g)
    return out


def nearest_loc_lines(all_slides, name_set):
    """独立的短行（表格拆行）按「往上最近的药名」归属"""
    out = {}
    ordered = [n for n in sorted(name_set, key=len, reverse=True)]
    lines = []
    for raw in all_slides:
        lines.extend(cjk_clean(l).strip() for l in raw.splitlines())
    if True:
        for i, line in enumerate(lines):
            if not line or len(line) > 20 or not LOC_RX.search(line):
                continue
            if "|" in line or "【" in line or "】" in line or "本品" in line:
                continue
            parts = [x for x in re.split(r"[；;。，,]", line) if x.strip()]
            if not parts or len(parts) > 3 or not all(loc_ok(x) for x in parts):
                continue
            owner = None
            for j in range(i - 1, max(-1, i - 40), -1):
                hit = next((n for n in ordered if n in lines[j]), None)
                if hit:
                    owner = hit
                    break
            if not owner:
                continue
            for x in parts:
                x = x.strip(" ：:（()）　|。，、；;")
                if x and x not in out.setdefault(owner, []):
                    out[owner].append(x)
    return out


def table_tail_locs(all_slides, name_set):
    """表格被拆行时，单独一行的「伤科要药；外伤首选药」跟着上一行有药名的表格走"""
    out = {}
    for raw in all_slides:
        owner = None
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            if "|" in line:
                cells = [cjk_clean(c).strip(" 　：:") for c in re.split(r"\|", line)]
                for c in cells[:2]:
                    if c in name_set:
                        owner = c
                        break
                continue
            if not owner or len(line) > 20 or not LOC_RX.search(line):
                continue
            if "|" in line or "【" in line or "】" in line:
                continue
            parts = [x for x in re.split(r"[；;。，,]", line) if x.strip()]
            if len(parts) > 3:
                continue
            good = [x for x in parts if loc_ok(x)]
            if len(good) != len(parts) or not good:
                continue
            for g in good:
                g = g.strip(" ：:（()）　|。，、；;")
                if g and g not in out.setdefault(owner, []):
                    out[owner].append(g)
    return out


def find_locs_table(slide_texts, key, all_names):
    """表格行里的定位语：单元格里常直接写「伤科要药」「外伤首选药」"""
    out = []
    aliases = {a for a in (key, ALIAS.get(key, "")) if a}
    others = {n for n in all_names if n not in aliases}
    for raw in slide_texts:
        for line in raw.splitlines():
            if "|" not in line or not LOC_RX.search(line):
                continue
            txt = cjk_clean(line)
            if not any(a in txt for a in aliases):
                continue
            if any(o in txt for o in others):
                continue
            for cell in re.split(r"[|｜]", line):
                cell = cjk_clean(cell)
                for seg in re.split(r"[；;，,。]", cell):
                    seg = seg.strip(" ：:（()）　|。，、；;")
                    if not seg or not LOC_RX.search(seg) or len(seg) > 16:
                        continue
                    if not loc_ok(seg):
                        continue
                    if seg not in out:
                        out.append(seg)
    return out


def find_locs(slide_texts, key, all_names):
    """只在这味药自己的幻灯片里找定位语，取关键词所在分句原文，不改写"""
    locs = []
    aliases = {a for a in (key, ALIAS.get(key, "")) if a}
    others = {n for n in all_names if n not in aliases}
    for raw in slide_texts:
        txt = cjk_clean(raw)
        first = next((norm(x) for x in raw.splitlines() if norm(x)), "")
        title_ok = any(first.startswith(a) for a in aliases)
        on_slide = {n for n in all_names if n in txt}
        solo = len(on_slide) == 1 and key in on_slide
        for sent in re.split(r"[。；!！?？\n]", txt):
            if not LOC_RX.search(sent):
                continue
            if "【" in sent or "】" in sent or "|" in sent:
                continue
            if not (title_ok or solo or "本品" in sent or any(a in sent for a in aliases)):
                continue
            if any(o in sent for o in others):
                continue
            segs = [x.strip() for x in re.split(r"[，,；;]", sent) if x.strip()]
            for i, seg in enumerate(segs):
                if not LOC_RX.search(seg):
                    continue
                head = seg.strip(" ：:（()）　|。，、；;")
                if "|" in head or "配伍" in head or "功效" in head or "Effection" in head:
                    continue
                if not re.match(r"^(尤|亦|故|而|均|皆|又|最|为|系|是|乃|本|该)", head):
                    if not any(a in head for a in aliases):
                        continue
                    # 原文完整句：往前补分句，直到句首或带(故/而/凡/诸/均/皆/最/又/为/本/该)的分句开头
                    start = i
                    while start > 0:
                        prev = segs[start - 1].strip(" ：:（()）　|。，、；;")
                        if not prev:
                            break
                        cand = prev + "，" + head
                        if len(cand) > 40:
                            break
                        head = cand
                        start -= 1
                        if re.match(r"^(故|而|尤|亦|凡|诸|所|其|均|皆|最|又|为|本品|系|是|乃|本|该)", prev):
                            break
                if re.match(r"^(均|皆|都|也|既|最|本|该)", head):
                    start = i
                    while start > 0 and not re.match(r"^(凡|诸|所|其)", head) and i - start < 2:
                        start -= 1
                        head = segs[start].strip(" ：:（()）　|。，、；;") + "，" + head
                head = head.strip(" ：:（()）　|。，、；;")
                if not head or len(head) > 40:
                    continue
                if head not in locs:
                    locs.append(head)
    locs.sort(key=len)
    return locs[:3]


def parse_labeled_apps(zone):
    """应用没编号、只有「应用要点 / 常用配伍」标签时，合成一条应用条目"""
    if not zone or not re.search(r"应用要点[:：]|常用配伍[:：]", zone):
        return []
    lines = [cjk_clean(l) for l in zone.split("\n") if l.strip()]
    # 标题：应用要点之前，最靠后的一条病症行
    title, key, pair = "", "", ""
    cut = len(lines)
    for i, l in enumerate(lines):
        if re.search(r"应用要点[:：]|常用配伍[:：]", l):
            cut = i
            break
    for l in reversed(lines[:cut]):
        if len(l) < 8:
            continue
        if re.search(r"来源|采制|处方名|药性|功效|本品|产地|归经|应用|Effection|Application|【|】|《|》|”", l):
            continue
        title = l[:40]
        break
    for i, l in enumerate(lines):
        m = re.search(r"应用要点[:：]\s*(.+)$", l)
        if m:
            key = m.group(1)[:40]
        if re.search(r"(经典|常用)配伍[:：]", l):
            raw_lines = [x.strip() for x in zone.split(chr(10)) if x.strip()]
            rest = [raw_lines[i]] + raw_lines[i + 1:]
            parts = []
            for r in rest:
                if re.search(r"^(功效|应用|Effection|Application)", r.strip()):
                    break
                r = re.sub(r"^(经典|常用)配伍[:：]\s*", "", r).strip()
                for seg in re.split(r"\s+", r):
                    seg = seg.strip()
                    if seg:
                        parts.append(seg)
            pair = "；".join(parts)[:200]
            break
    if not title:
        return []
    item = {"t": title, "k": key}
    if pair:
        item["p"] = pair
    return [item]


def parse_plain_apps(block):
    """无编号应用：一行一条「病症。说明」；标题和说明只隔空格时按空格拆"""
    if not block:
        return []
    lines = [cjk_clean(l) for l in cut_zone(block).split("\n") if l.strip()]
    items = []
    STOP = re.compile(r"应用要点|常用配伍|功效|本品|凡|其性|故|此|若")
    for l in lines:
        if re.match(r"^(功效|应用|Effection|Application|【)", l):
            continue
        title, detail = "", ""
        if "。" in l:
            pre, rest = l.split("。", 1)
            pre = pre.strip("，、；。 ")
            parts = [p for p in re.split(r"\s+", pre) if p]
            DOSE = re.compile(r"服|每次|调服|研末|顿服|两小时|半小时|后服|煎液")
            if 2 <= len(pre) <= 40 and not STOP.search(pre) and not DOSE.search(pre):
                title, detail = pre, rest
            elif (len(parts) >= 2 and 2 <= len(parts[0]) <= 40
                  and not STOP.search(parts[0])
                  and not re.search(r"服|每次|调服|研末|顿服|两小时|半小时", parts[0])):
                title = parts[0]
                detail = "".join(parts[1:]) + "。" + rest
            if title:
                items.append({"t": title.replace(" ", ""), "k": detail.strip()[:90]})
                continue
        if items and len(items[-1].get("k", "")) < 90:
            items[-1]["k"] = (items[-1].get("k", "") + l)[:90]
        elif not items and 4 <= len(l) <= 40:
            items.append({"t": l.replace(" ", ""), "k": ""})
    return items


CH28_DATA = {
    "升药": dict(book="《外科大成》", taste="辛，热。有大毒", meridian="归肺、脾经",
             effect="拔毒，去腐",
             apps=[{"t": "痈疽溃后，脓出不畅，或腐肉不去，新肉难生",
                    "k": "只供外用的外科常用药，常与煅石膏同用"},
                   {"t": "湿疮、黄水疮、顽癣及梅毒等（外用）", "k": ""}],
             usage="外用适量。本品只供外用，不能内服。不用纯品，多配煅石膏外用；用时研极细粉末，干掺或调敷，或以药捻沾药粉使用。与煅石膏用量比 1∶9 称九一丹、2∶8 八二丹、3∶7 七三丹、1∶1 五五丹、9∶1 九转丹，拔毒提脓之力逐步增强。",
             caution="本品有大毒，外用亦不可过量或持续使用。外疡腐肉已去或脓水已尽者，不宜用。"),
    "炉甘石": dict(book="《外丹本草》", taste="甘，平", meridian="归肝、胃经",
              effect="解毒明目退翳，收湿止痒敛疮",
              apps=[{"t": "目赤翳障", "k": ""}, {"t": "溃疡不敛，湿疮，湿疹，眼睑溃烂", "k": ""}],
              usage="外用适量，研末撒布或调敷。水飞点眼、吹喉。一般不内服。",
              caution="宜炮制后用。"),
    "硼砂": dict(book="《日华子本草》", taste="甘，咸，凉", meridian="归肺、胃经",
             effect="外用清热解毒，内服清肺化痰",
             apps=[{"t": "咽喉肿痛，口舌生疮，目赤翳障", "k": ""}, {"t": "痰热咳嗽", "k": ""}],
             usage="外用适量，研极细末干撒或调敷患处；或化水含漱。内服 1.5～3g，入丸、散用。",
             caution="本品以外用为主，内服宜慎。"),
    "砒石": dict(book="《日华子本草》", taste="辛，大热。有大毒", meridian="归肺、肝经",
             effect="外用攻毒杀虫，蚀疮去腐；内服劫痰平喘，截疟",
             apps=[{"t": "腐肉不脱之恶疮，瘰疬，顽癣，牙疳，痔疮", "k": ""},
                   {"t": "寒痰哮喘", "k": ""}],
             usage="外用适量，研末撒敷，宜作复方散剂或入膏药、药捻用。内服一次 0.002～0.004g，入丸、散服。",
             caution="本品剧毒，内服宜慎；外用亦应注意，以防局部吸收中毒。孕妇忌服。不可作酒剂服。忌火煅。"),
    "铅丹": dict(book="《神农本草经》", taste="辛，微寒。有毒", meridian="归心、肝经",
             effect="拔毒生肌，杀虫止痒",
             apps=[{"t": "疮疡溃烂，湿疹瘙痒，疥癣，狐臭，酒齄鼻（外用）", "k": ""}],
             usage="外用适量，研末撒布或熬膏贴敷。内服每次 0.3～0.6g，入丸、散服。",
             caution="本品有毒，用之不当可引起铅中毒，宜慎用；不可持续使用以防蓄积中毒。"),
}


def apply_ch28(hs):
    for h in hs:
        d = CH28_DATA.get(h["name"])
        if not d:
            continue
        h.update(d)
        h["found"] = True
        h["source"] = ""
        if d.get("loc"):
            h["loc"] = d["loc"]


def main():
    herbs = []
    report = []
    for no, chapter, sections in TAXONOMY:
        if no == 9:
            files = CH9_FILES
        elif no == 24:
            files = CH24_FILES
        else:
            files = [FILE_MAP[no]]
        for sec_name, levels in sections:
            for level, names in levels:
                for name in names:
                    herbs.append({"chapter": chapter, "no": no, "section": sec_name,
                                  "name": name, "level": level})
    # locate each herb's slides
    slides_by_file = {}
    for no in {h["no"] for h in herbs}:
        if no == 9:
            fs = CH9_FILES
        elif no == 24:
            fs = CH24_FILES
        else:
            fs = [FILE_MAP[no]]
        for f in fs:
            slides_by_file[f] = load_slides(f)

    all_names = set()
    for h in herbs:
        all_names.add(h["name"])
        if ALIAS.get(h["name"]):
            all_names.add(ALIAS[h["name"]])
    by_no = {}
    for h in herbs:
        by_no.setdefault(h["no"], []).append(h)
    # 章末汇总表里的定位语（按第一列药名归属）
    table_locs = {}
    for no in {h["no"] for h in herbs}:
        if no == 28:
            continue
        fs = CH9_FILES if no == 9 else (CH24_FILES if no == 24 else [FILE_MAP[no]])
        chapter_slides = []
        for f in fs:
            chapter_slides.extend(slides_by_file[f])
        for owner, vals in table_tail_locs([b for _, b in chapter_slides], all_names).items():
            table_locs.setdefault(owner, [])
            for v in vals:
                if v not in table_locs[owner]:
                    table_locs[owner].append(v)
        for owner, vals in chapter_table_locs([b for _, b in chapter_slides], all_names).items():
            table_locs.setdefault(owner, [])
            for v in vals:
                if v not in table_locs[owner]:
                    table_locs[owner].append(v)

    for no, hs in by_no.items():
        if no == 28:
            apply_ch28(hs)
            continue
        fs = CH9_FILES if no == 9 else (CH24_FILES if no == 24 else [FILE_MAP[no]])
        # gather all slides of these files in order
        all_slides = []
        for f in fs:
            all_slides.extend(slides_by_file[f])
        # find title positions
        positions = []
        for idx, (num, body) in enumerate(all_slides):
            nms, src = find_title(body)
            if nms:
                positions.append((idx, nms, src))
        by_name = {}
        for j, (idx, nms, src) in enumerate(positions):
            for nm in nms:
                by_name.setdefault(nm, []).append(j)
        for h in hs:
            key = h["name"]
            cands = list(by_name.get(key, [])) or list(by_name.get(ALIAS.get(key, ""), []))
            if not cands:
                cands = [j for j, (idx, nms, src) in enumerate(positions)
                         if any(nm.startswith(key) or key.startswith(nm) for nm in nms)]
            if not cands:
                # fallback: a slide whose first line starts with the herb name (e.g. 稻芽、谷芽)
                for idx, (num, body) in enumerate(all_slides):
                    first = next((norm(x) for x in body.splitlines() if norm(x)), "")
                    if first.startswith(key) and len(first) <= 10 and "【" in body:
                        start = idx
                        end = next((p[0] for p in positions if p[0] > idx), len(all_slides))
                        chunk = [b for _, b in all_slides[start:end]]
                        h.update(parse_herb("\n".join(chunk), key))
                        h["found"] = True
                        h["book"] = ""
                        locs = find_locs(chunk, key, all_names) or find_locs_table(chunk, key, all_names)
                        if locs:
                            h["loc"] = locs
                        h["fallback"] = True
                        break
                else:
                    report.append(f"MISS {no} {h['section']} {h['name']}")
                    h["found"] = False
                continue
            best = None
            for found in cands:
                start = positions[found][0]
                end = positions[found + 1][0] if found + 1 < len(positions) else len(all_slides)
                chunk = [b for _, b in all_slides[start:end]]
                rec = parse_herb("\n".join(chunk), key)
                score = (1 if rec.get("effect") else 0) * 2 + (1 if rec.get("taste") else 0)
                if best is None or score > best[0]:
                    best = (score, rec, positions[found][2], chunk)
                if score >= 3:
                    break
            h.update(best[1])
            h["found"] = True
            h["book"] = best[2]
            locs = find_locs(best[3], key, all_names)
            for raw in best[3]:
                for line in cjk_clean(raw).splitlines():
                    line = line.strip()
                    if not line or len(line) > 20 or not LOC_RX.search(line):
                        continue
                    if "|" in line or "【" in line or "】" in line or "本品" in line:
                        continue
                    parts = [x for x in re.split(r"[；;。，,]", line) if x.strip()]
                    if not parts or len(parts) > 3:
                        continue
                    if all(loc_ok(x) for x in parts):
                        for x in parts:
                            x = x.strip(" ：:（()）　|。，、；;")
                            if x and x not in locs:
                                locs.append(x)
            if not locs:
                locs = find_locs_table(best[3], key, all_names)
            for v in table_locs.get(key, []):
                if v not in locs:
                    locs.append(v)
            locs = dedupe_locs(locs)
            for extra in CURATED_LOCS.get(key, []):
                if extra not in locs:
                    locs.append(extra)
            if locs:
                h["loc"] = locs
                h["locK"] = [loc_kind(x) for x in locs]
            if not h["effect"]:
                report.append(f"NO-EFFECT {no} {h['name']}")
            if not h["taste"]:
                report.append(f"NO-NATURE {no} {h['name']}")
    # 课件里的药物标题和教学大纲不完全一致，以课件标题为准（大纲只是等级来源）
    NAME_FIX = {"紫苏": "紫苏叶"}
    for h in herbs:
        if h["name"] in NAME_FIX:
            h["name"] = NAME_FIX[h["name"]]

    with open(r".\herbs.json", "w", encoding="utf-8") as f:
        json.dump(herbs, f, ensure_ascii=False, indent=1)
    with open(r".\report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(report) + f"\n\ntotal {len(herbs)} found {sum(1 for h in herbs if h.get('found'))}\n")
    print("herbs", len(herbs), "found", sum(1 for h in herbs if h.get("found")), "issues", len(report))


if __name__ == "__main__":
    main()
