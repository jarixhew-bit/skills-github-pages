#!/usr/bin/env python3
"""新手册要以首尔手册为底：首尔这本做出来的功能，之后的手册一样都不能少（2026-12-24 用户：
「改规定 以首尔这本为底 当然是越做越好的 不然将来做又要退步吗」）。

查谁：`tools/lib/trips.py` 里登记、行程最后一天在首尔那趟（2027-01-08）之后的手册，加上首尔本身。
  - 跳转页（<meta http-equiv="refresh">）不查。
  - 某几样功能真的不适用（例如自由行没有逐日行程）：写 `<!-- handbook-baseline: na 功能1,功能2 原因 -->`，
    只放行点名的那几样，其余照查；**价钱与离线不能点名放行**。2026-12-31 用户：「你就不要参考了旧的，
    然后把新的那些功能忘记啊」——槟城新年手册照旧版型做、整本写 skip，首尔的新功能全漏了。
    所以「照某本旧手册做」只能照版型，不能再用 skip。
  - 特殊页面（例如只有餐厅、没有行程的专页）在 HTML 里写一行
    `<!-- handbook-baseline: skip 原因 -->` 才放行；原因要写，免得变成随手关掉。
查什么（做法正本是 skill `new-city-trip` 第 5 节「必做清单」，这里只认得出来的标记）：
  ① 「今天」首页 `id="today"`
  ② 名字点了弹出卡 `id="lsh"`＋`lunchSheet`
  ③ 每天的今日摘要 `daySummary`
  ④ 行程只展开当天 `compactDays`；有玩乐区（`id="fun"`）就要清单 `compactFun`
  ⑤ 能点的会发亮：`tapGlow`＋`shineOnce`＋展开按钮呼吸 `clGlow`
  ⑥ 有登机牌（`class="bpass`）就要能翻面 `initFlipPasses`
     登机牌还要有座位图（`class="seatmap"`，格子与 .seats 文字一一对应）、不准留旧的 FlightAware／Flightradar24
     外部追踪链接（改用 `.flive` 实时状态框）——2026-12-31 用户：「为什么追踪航班还是旧版？飞机座位图也没有吗？」
  ⑦ 全手册搜索 `initGlobalSearch`
  ⑧ 离线：同资料夹有 sw.js 且页面有注册它
不准什么：⑨ 写价钱（票价、每局价钱、汇率）。2026-12-29 用户：「有关价钱都别放在里面」「多了价钱还占位置」。
跑法：python3 tools/check-handbook-baseline.py
自测：python3 tools/check-handbook-baseline.py --selftest（首尔要过、新加坡那本旧版型要被抓出来）
"""
import datetime
import os
import re
import sys
from urllib.parse import unquote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools", "lib"))
from trips import TRIPS  # noqa: E402

BASE = "seoul-trip/index.html"
BASE_END = datetime.date(2027, 1, 8)
def seat_diff(s):
    """座位文字与座位图对不上的登机牌（没座位图也算）。没选座位的人只有名字，不比。"""
    bad = []
    for c in re.split(r'(?=<div class="bpass)', s)[1:]:
        text = sorted(re.findall(r'class="seat[^"]*">[^<]*?\b(\d+[A-K])<', c))
        on = sorted(re.findall(r'class="st on"><span class="no">(\d+[A-K])<', c))
        # 名字也要对：格子里的名字（如 Chin Hooi）要出现在同一个座位号的乘客名里
        full = {n: w.upper() for w, n in re.findall(r'class="seat[^"]*">([^<]*?)\s*(\d+[A-K])<', c)}
        who = re.findall(r'class="st on"><span class="no">(\d+[A-K])</span><span class="who">([^<]+)<', c)
        swapped = any(w.upper() not in full.get(n, "") for n, w in who)
        if 'class="seatmap"' not in c or text != on or swapped:
            bad.append((text, on))
    return bad


RULES = [
    (lambda s: 'id="today"' in s, "「今天」首页（id=\"today\"）"),
    (lambda s: 'id="lsh"' in s and "lunchSheet" in s, "名字点了弹出卡（#lsh＋lunchSheet）"),
    (lambda s: "daySummary" in s, "每天的今日摘要（daySummary）"),
    (lambda s: "compactDays" in s, "行程只展开当天（compactDays）"),
    (lambda s: 'id="fun"' not in s or "compactFun" in s, "玩乐区改成清单（compactFun）"),
    (lambda s: "tapGlow" in s and "shineOnce" in s and "clGlow" in s, "能点的会发亮（tapGlow＋shineOnce＋clGlow）"),
    (lambda s: 'class="bpass' not in s or "initFlipPasses" in s, "登机牌能翻面（initFlipPasses）"),
    (lambda s: 'class="bpass' not in s or not seat_diff(s), "登机牌座位图（每张 .bpass 一个 .seatmap，座位号与 .seats 文字一致）"),
    (lambda s: 'class="bpass' not in s or ("FLIGHT-LIVE BEGIN" in s and not re.search(r"flightaware|flightradar24", s, re.I)), "航班实时状态框（不准留旧的外部追踪链接）"),
    (lambda s: "initGlobalSearch" in s, "全手册搜索（initGlobalSearch）"),
]

# 准许标「不适用」的只有跟逐日行程绑死的这两样；别的功能任何手册都用得上
NA_OK = ("daySummary", "compactDays")

PRICE = re.compile(r"韩元|美元|KRW|USD|\bwon\b|参考价|票价|另收费|按台付费|入场费|[Rr]eference price|ticket price|entry fee|[Ff]ree entry|pay per|charged separately|[₩$]\s?\d|\d[\d,]*\s?원")


def check_page(path, src):
    bad = []
    if re.search(r'http-equiv="refresh"', src):
        return bad
    if re.search(r"<!-- handbook-baseline: skip \S", src):
        if 'class="bpass' not in src:
            return bad
        bad.append(f"{path}: 有航班的完整手册不准整本 skip，真不适用的用 na 点名（只限 {'、'.join(NA_OK)}）")
    m = re.search(r"<!-- handbook-baseline: na ([\w,]+) \S", src)
    na = [x for x in m.group(1).split(",") if x in NA_OK] if m else []
    src = re.sub(r"<!-- handbook-baseline:.*?-->", "", src, flags=re.S)   # 注释里写了功能名不算「有」
    for ok, label in RULES:
        if not ok(src) and not any(x in label for x in na):
            bad.append(f"{path}: 缺 {label}——新手册要以首尔手册为底（skill new-city-trip 第 5 节必做清单）")
    # 大标题用只取部分字的网络字体（Google Fonts text=）时，标题里的字要都在里面，不然同一行会混两种字体
    f = re.search(r"family=Ma\+Shan\+Zheng&amp;text=([^\"&]+)", src)
    if f:
        have = set(unquote(f.group(1)))
        need = set("".join(re.findall(r'<div class="sec-head">.*?<h2><span class="cn">(.*?)</span>', src)))
        # 「今天」标题在 todayHome 里：每天的 { cn: '…', en: '…', s: … } 与 td-h 那几行的 biH('中文', …)
        js = src[src.find("(function todayHome"):src.find("/* 分享地点")] if "(function todayHome" in src else ""
        need |= set("".join(re.findall(r"\{ cn: '([^']*)', en: '[^']*', s: ", js)))
        for line in re.findall(r'class="td-h">[\s\S]*?</div>', js):
            need |= set("".join(re.findall(r"biH\('([^']*)'", line)))
        miss = "".join(sorted(c for c in need - have if "\u4e00" <= c <= "\u9fff"))
        if miss:
            bad.append(f"{path}: 毛笔字体缺字「{miss}」——补进 Ma Shan Zheng 链接的 text=")
    vis = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", src, flags=re.S))
    m = PRICE.search(vis)
    if m:
        bad.append(f"{path}: 手册不写价钱，还有：…{vis[max(0, m.start() - 30):m.end() + 20].strip()}…")
    folder = os.path.dirname(path)
    if not os.path.exists(os.path.join(REPO, folder, "sw.js")) or "serviceWorker.register('sw.js')" not in src:
        bad.append(f"{path}: 缺离线（同资料夹 sw.js＋页面注册）——出发前打开一次就要能离线用")
    return bad


def targets():
    out = []
    for p, end in TRIPS.items():
        if not p.endswith(".html") or not end:
            continue
        if p == BASE or datetime.date.fromisoformat(end) > BASE_END:
            out.append(p)
    return sorted(set(out))


def main():
    if "--selftest" in sys.argv:
        good = check_page(BASE, open(os.path.join(REPO, BASE), encoding="utf-8").read())
        old = "sg-jkt-trip/singapore.html"
        badl = check_page(old, open(os.path.join(REPO, old), encoding="utf-8").read())
        cny = open(os.path.join(REPO, "penang-cny-trip/index.html"), encoding="utf-8").read()
        lost = check_page("penang-cny-trip/index.html", cny.replace("initGlobalSearch", "x"))
        cheat = check_page("penang-cny-trip/index.html", cny.replace("initGlobalSearch", "x").replace("na daySummary", "na initGlobalSearch,daySummary"))
        skip = check_page("penang-cny-trip/index.html", cny.replace("baseline: na daySummary,compactDays", "baseline: skip"))
        swap = cny.replace('49A</span><span class="who">Kuan Ze', '49A</span><span class="who">Yong Liang')
        if swap == cny or not check_page("penang-cny-trip/index.html", swap):
            print("✗ 自测失败：座位图名字写错人应该要红")
            return 1
        if check_page("penang-cny-trip/index.html", cny) or len(lost) != 1 or len(cheat) != 1 or not skip:
            print(f"✗ 自测失败：自由行手册应 0 处、拿掉搜索（含在 na 里谎报）应刚好 1 处、整本 skip 要被拦（实际 {lost}／{cheat}／{skip}）")
            return 1
        if good or len(badl) < 5:
            print(f"✗ 自测失败：首尔应 0 处（实际 {len(good)}），旧版型应 ≥5 处（实际 {len(badl)}）")
            return 1
        print(f"✓ 自测：首尔 0 处、旧版型 {len(badl)} 处")
        return 0
    bad = []
    for p in targets():
        fp = os.path.join(REPO, p)
        if not os.path.exists(fp):
            continue
        bad += check_page(p, open(fp, encoding="utf-8").read())
    if bad:
        print(f"✗ 手册基准 {len(bad)} 处不符：")
        for b in bad:
            print("  " + b)
        return 1
    print(f"✓ 手册基准：{len(targets())} 本（首尔与之后的手册）都有首尔那套必做功能")
    return 0


if __name__ == "__main__":
    sys.exit(main())
