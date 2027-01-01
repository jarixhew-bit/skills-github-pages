#!/usr/bin/env python3
"""找餐厅的把关工具：候选要先过这里，才准发给用户看。

为什么要有它（2026-12-30，同一天连错三次）：没读选店规则就找（给了寿司专门店）；把 Google 标「永久停业」的店
（주람，Naver 还写营业中）发给用户；只发 Google 链接没发 Naver。用户：「怎么又出现这种错误」「你应该把 google和naver都发给我」。
靠自己记得没用，所以由程序判：任何一边写停业就淘汰、类别不对就淘汰、中午没开就淘汰、少一个链接就淘汰。
**只给韩国用**：韩国的营业时间、菜单看 Naver，所以每家要附 Google＋Naver 两个链接（用户：「你也要看国家」）。别的国家没有 Naver：
只附 Google 链接（中国大陆另附高德），候选走 tools/build-shortlist.py。
规则正本在 .claude/notes/travel-pages.md「选餐厅的口味规则」，这里只是把它写成机器判得出来的形式。

用法（抓图 workflow fetch-photos.yml 分别用 source=google、source=naver 跑，把日志里的 RESULT 行存成 jsonl）：
    python3 tools/vet-restaurants.py --results a.jsonl b.jsonl --pairs "Google 店名=Naver 店名" … --dow 水
    --dow 用韩文星期字：월 화 수 목 금 토 일；--menu "Naver 店名:炸鸡块=有,牛肉饭套餐=没有" 补人工看过菜单的结果
输出：合格／要用户拍板／淘汰 三段 markdown，每家附 Google 与 Naver 菜单两个链接。
自测：python3 tools/vet-restaurants.py --selftest
"""
import argparse
import json
import re
import sys

MIN_RATING, MIN_REVIEWS, LUNCH_IN, LUNCH_OUT = 4.2, 100, 12.5, 13.5
EN_DAY = dict(zip("월화수목금토일", ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")))
BAN_CAT = re.compile(r"초밥|롤|생선회|돈가스|라멘|라면|우동|소바|국수|오마카세|뷔페|치킨|중식")          # Naver 业态类别
BAN_NAME = re.compile(r"초밥|스시|카츠|라멘|소바|우동|오마카세|오코노미|무한리필")                       # 店名就写着的
FOUR = {"炸鸡块": r"(?<!대구)(?<!문어)(?<!복어)(?<!굴)(?:가라아게|카라아게)|난반|치킨튤립|닭(?:고기)?튀김", "白饭": r"덮밥|동\b|동\(|돈부리|정식|공기밥|솥밥|벤토|규동|사케동|밥",
        "生鱼片": r"사시미|모듬회|모둠회|숙성회|카이센|모리와세|모리아와세", "牛肉饭套餐": r"규동|스테이크동|스테[이끼]크?벤토|스테이크 ?덮밥|차돌[^,]*(?:돈부리|덮밥)|우삼겹덮밥|와규[^,]*덮밥|소고기|스키야키|스끼야끼"}


def hours_ok(hours, dow):
    """当天 12:30 能进、13:30 还没休息。回传 True／False／None（没写）。"""
    for h in hours or []:
        if h.startswith("备注"):
            continue
        if re.match(rf"({dow}|매일|{EN_DAY[dow]})", h):
            if re.search(r"휴무|Closed", h):
                return False
            t = [int(a) + int(b) / 60 for a, b in re.findall(r"(\d{1,2}):(\d{2})", h)]
            if len(t) < 2:
                return None
            op, cl = t[0], t[1] if t[1] > t[0] else t[1] + 24
            br = re.search(r"브레이크 (\d{1,2}):(\d{2})", h)
            end = min(cl, int(br[1]) + int(br[2]) / 60) if br else cl
            return op <= LUNCH_IN and end >= LUNCH_OUT
    return None


def vet(g, n, dow, menu=None):
    out, ask, four = [], [], {}
    if g.get("status") != "open":
        out.append(f"Google 营业状态是 {g.get('status') or '没读到'}")
    if n.get("business_status") != "营业中":
        out.append(f"Naver 营业状态是 {n.get('business_status') or '没读到'}")
    m = re.match(r"([\d.]+) \(([\d,]+)\)", g.get("rating") or "")
    rate, rev = (float(m[1]), int(m[2].replace(",", ""))) if m else (None, None)
    if rate is None or rate < MIN_RATING:
        out.append(f"Google 评分 {rate if rate is not None else '没有'}（要 ≥{MIN_RATING}）")
    elif rev < MIN_REVIEWS:
        ask.append(f"Google 只有 {rev} 则评论（要 ≥{MIN_REVIEWS}）")
    cat, name = n.get("category") or "", n.get("place_title") or ""
    if BAN_CAT.search(cat) or BAN_NAME.search(name):
        out.append(f"类别不要：{cat}／{name}")
    ok = hours_ok(n.get("hours"), dow)
    if ok is False:
        out.append("中午 12:30–13:30 没开")
    elif ok is None:
        ask.append("Naver 没写当天营业时间")
    if "google.com/maps/place" not in (g.get("place_url") or "") and "?cid=" not in (g.get("place_url") or ""):
        out.append("缺 Google 店家链接")
    if not n.get("naver_id"):
        out.append("缺 Naver 链接")
    text = ", ".join(x["name"] for x in n.get("menu") or [])
    for k, pat in FOUR.items():
        four[k] = (menu or {}).get(k) or ("有" if re.search(pat, text) else "没看到")
        if four[k] != "有":
            ask.append(f"{k}{four[k]}")
    return {"name": name, "rate": rate, "rev": rev, "nrev": n.get("naver_reviews"), "four": four, "out": out, "ask": ask,
            "google": g.get("place_url"), "naver": f"https://m.place.naver.com/restaurant/{n.get('naver_id')}/menu/list?locale=zh_CN"}


def selftest():
    g = {"status": "open", "rating": "4.5 (300)", "place_url": "https://www.google.com/maps/place/x"}
    n = {"business_status": "营业中", "category": "일식당", "place_title": "가게", "naver_id": "1", "hours": ["수 11:00–22:00（브레이크 15:00–17:00）"],
         "menu": [{"name": x} for x in ("치킨 가라아게", "규동", "모둠사시미", "정식")]}
    cases = [("好店要合格", g, n, "수", False), ("Google 永久停业、Naver 写营业中（주람）", {**g, "status": "permanently_closed"}, n, "수", True),
             ("没读到营业状态也不放行", {**g, "status": None}, n, "수", True), ("Naver 歇业", g, {**n, "business_status": "歇业"}, "수", True),
             ("寿司专门店", g, {**n, "category": "초밥,롤"}, "수", True), ("只开晚上", g, {**n, "hours": ["수 17:00–01:00"]}, "수", True),
             ("当天休息", g, {**n, "hours": ["수(12/30) 휴무"]}, "수", True), ("13:00 就午休", g, {**n, "hours": ["매일 11:00–22:00（브레이크 13:00–17:00）"]}, "수", True),
             ("评分不到", {**g, "rating": "4.1 (900)"}, n, "수", True), ("没有 Google 链接", {**g, "place_url": ""}, n, "수", True), ("没有 Naver 编号", g, {**n, "naver_id": ""}, "수", True)]
    bad = [c[0] for c in cases if bool(vet(*c[1:4])["out"]) != c[4]]
    if vet({**g, "rating": "4.8 (4)"}, n, "수")["ask"] != ["Google 只有 4 则评论（要 ≥100）"] or vet(g, n, "수")["ask"]:
        bad.append("评论太少要交用户拍板、四样齐全不该有疑问")
    if vet(g, {**n, "menu": [{"name": "우동"}]}, "수")["four"]["炸鸡块"] != "没看到":
        bad.append("菜单没有炸鸡块要标出来")
    if vet(g, {**n, "menu": [{"name": "제철 대구가라아게"}]}, "수")["four"]["炸鸡块"] != "没看到":
        bad.append("炸鳕鱼块不能当炸鸡块（2026-12-30 误判过）")
    if vet(g, {**n, "menu": [{"name": "스테끼벤토"}]}, "수")["four"]["牛肉饭套餐"] != "有":
        bad.append("牛排便当要算牛肉饭套餐")
    print("✓ 餐厅把关工具：停业、类别、午餐时间、评分、链接、菜单四样都判得出来" if not bad else "✗ 餐厅把关工具判错：" + "；".join(bad))
    return 1 if bad else 0


def main():
    a = argparse.ArgumentParser(); a.add_argument("--selftest", action="store_true"); a.add_argument("--results", nargs="*", default=[])
    a.add_argument("--pairs", nargs="*", default=[]); a.add_argument("--dow", default="수"); a.add_argument("--menu", nargs="*", default=[]); o = a.parse_args()
    if o.selftest:
        sys.exit(selftest())
    rows = [json.loads(l) for f in o.results for l in open(f, encoding="utf-8") if l.strip()]
    G = {r["place_title"]: r for r in rows if r.get("place_title") and r.get("rating") and "status" in r}
    N = {r["place_title"]: r for r in rows if r.get("place_title") and r.get("naver_id")}
    menu = {x.split(":", 1)[0]: dict(p.split("=") for p in x.split(":", 1)[1].split(",")) for x in o.menu}
    res = []
    for p in o.pairs:
        gn, nn = p.split("=", 1)
        if gn not in G or nn not in N:
            print(f"✗ 找不到资料：{p}（Google {'有' if gn in G else '没有'}／Naver {'有' if nn in N else '没有'}）"); continue
        res.append(vet(G[gn], N[nn], o.dow, menu.get(nn)))
    for title, f in (("合格", lambda r: not r["out"] and not r["ask"]), ("要用户拍板", lambda r: not r["out"] and r["ask"]), ("淘汰", lambda r: r["out"])):
        print(f"\n## {title}")
        for r in sorted(filter(f, res), key=lambda r: -(r["rev"] or 0)):
            print(f"- {r['name']}｜Google {r['rate']}（{r['rev']}）｜Naver {r['nrev']} 则｜" + "、".join(f"{k}{v}" for k, v in r["four"].items()) + ("｜" + "；".join(r["out"] or r["ask"]) if r["out"] or r["ask"] else ""))
            if not r["out"]:
                print(f"  - Google：{r['google']}\n  - Naver 菜单：{r['naver']}")


if __name__ == "__main__":
    main()
