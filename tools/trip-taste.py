#!/usr/bin/env python3
"""看老板 app 的行程是谁同行，自动决定选店套哪套口味规则。

为什么要有它（2026-12-14 用户：「其他都做」）：新城市流程原本每次都问「谁同行」，
但同行人老板 app 早就有了（每段航班的乘客名单）。规则只有两套，正本在
`.claude/notes/travel-pages.md`「选餐厅的口味规则」：
  - 有 Savry 同行 → 照首尔那团的整套选店规则（只吃午餐、日料四样、不吃牛……）
  - 只有 Chin Hooi（没有 Savry） → 不吃牛，其他都行，马来西亚地道菜也可以
找不到这趟行程、看不出同行人、或两人都不在，就回「要问用户」——不猜。

数据不住本仓库（本仓库公开）：先 add_repo jarixhew-bit/butler-bot（read），再
    gh api repos/jarixhew-bit/butler-bot/contents/data/boss-app/trips.json \\
        -H "Accept: application/vnd.github.raw" > /tmp/boss-trips.json

用法：
    python3 tools/trip-taste.py --date 2027-01-03
    python3 tools/trip-taste.py --city 首尔 --trips /tmp/boss-trips.json
退出码：0 = 已决定套哪套；2 = 要问用户（原因印在输出里）。
"""
import argparse
import json
import sys

RULES = {
    "savry": "有 Savry 同行：照首尔那团的整套选店规则（travel-pages.md「选餐厅的口味规则」）",
    "chinhooi": "只有 Chin Hooi 同行：不吃牛，其他都行，马来西亚地道菜也可以",
}


def travellers(trip: dict) -> list:
    """从每段航班的乘客名单收集同行人（去重、照出现顺序）。"""
    seen = []
    for it in trip.get("items") or []:
        for p in ((it.get("flight") or {}).get("pax") or []):
            n = str(p.get("name") or "").strip()
            if n and n not in seen:
                seen.append(n)
    return seen


def rule_for(names: list):
    low = [n.lower() for n in names]
    if any("savry" in n for n in low):
        return "savry"
    if any("chin hooi" in n for n in low):
        return "chinhooi"
    return None


def _matches_city(trip: dict, city: str) -> bool:
    city = city.strip().lower()
    hay = []
    for key in ("location", "title"):
        v = trip.get(key)
        hay += list(v.values()) if isinstance(v, dict) else [v]
    return any(city in str(h).lower() for h in hay if h)


def decide(data: dict, date: str = None, city: str = None) -> dict:
    """回传 {"rule": "savry"/"chinhooi"/None, "trip": id, "travellers": [...], "ask": 原因}。"""
    trips = data.get("trips") or []
    cand = [t for t in trips
            if (not date or (t.get("start") or "") <= date <= (t.get("end") or ""))
            and (not city or _matches_city(t, city))]
    if not date and not city:
        return {"rule": None, "trip": None, "travellers": [], "ask": "没给日期也没给城市，认不出是哪趟"}
    if not cand:
        return {"rule": None, "trip": None, "travellers": [], "ask": "老板 app 里找不到这趟行程"}
    if len(cand) > 1:
        ids = "、".join(t.get("id", "?") for t in cand)
        return {"rule": None, "trip": None, "travellers": [], "ask": f"对上不止一趟（{ids}），要问是哪趟"}
    t = cand[0]
    names = travellers(t)
    if not names:
        return {"rule": None, "trip": t.get("id"), "travellers": [],
                "ask": "这趟行程还没有航班乘客名单，看不出谁同行"}
    rule = rule_for(names)
    return {"rule": rule, "trip": t.get("id"), "travellers": names,
            "ask": None if rule else "同行人里没有 Savry 也没有 Chin Hooi，没有现成口味规则"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trips", default="/tmp/boss-trips.json")
    ap.add_argument("--date", help="行程中任何一天 YYYY-MM-DD")
    ap.add_argument("--city", help="城市名（中英都行，对 location／title）")
    a = ap.parse_args()
    try:
        data = json.load(open(a.trips, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"要问用户：读不到老板 app 行程（{e}）——先照档案说明用 gh api 抓下来")
        return 2
    r = decide(data, a.date, a.city)
    if r["trip"]:
        print(f"行程：{r['trip']}")
    if r["travellers"]:
        print(f"同行：{'、'.join(r['travellers'])}")
    if r["rule"]:
        print(f"口味规则：{RULES[r['rule']]}")
        return 0
    print(f"要问用户：{r['ask']}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
