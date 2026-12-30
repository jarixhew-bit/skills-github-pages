#!/usr/bin/env python3
"""候选清单页产生器的自检——用假候选实跑 tools/build-shortlist.py。

为什么要它（2026-09-19）：这张页面是「你按编号挑」的唯一凭据。它出错的方式
都不会报错，但每一种都会让人挑错：
  - 编号跳号或重号 → 你说「要 7」，我改到别家
  - 评分/地图链接漏印 → 你凭一张照片就要拍板
  - 低于门槛的悄悄混进来 → 你以为都过了筛
  - 没照片的卡片塌掉 → 看起来像坏页，你会以为是我漏做
  - 评论太少的高分店排在前面 → 2 则评论的 5.0 骗过你（2026-12-14 加）
  - 日料店菜单缺炸鸡块／白饭／生鱼片／牛肉饭套餐却没标 → 到店才发现（2026-12-14 加）

跑法：python3 tools/check-shortlist.py
退出码 0 = 全过，1 = 有没过的。
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails, ok = [], []


def check(cond, label):
    (ok if cond else fails).append(label)


spec = importlib.util.spec_from_file_location(
    "build_shortlist", os.path.join(REPO, "tools", "build-shortlist.py"))
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)

MAP1 = "https://maps.google.com/?cid=111"
MAP2 = "https://maps.google.com/?cid=222"
MAP3 = "https://maps.google.com/?cid=333"
PIC = "https://lh3.googleusercontent.com/gps-cs-s/AAA%d=s4800-w800-h600"

DATA = {
    "city": "曼谷", "dates": "2026-12-05~09", "pax": 4, "notes": "有小孩、不吃牛",
    "places": [
        {"name": "Somtum Der", "cn": "东北菜", "cat": "餐厅", "rating": 4.4,
         "reviews": 3120, "map": MAP1, "why": "辣度可调，小孩能吃",
         "hours": "每日 11:00–22:00", "addr": "5/5 Sala Daeng Rd"},
        # 评分低于 4.2：该标红、但不能消失
        {"name": "Mediocre Cafe", "cat": "餐厅", "rating": 3.9, "reviews": 88,
         "map": MAP2, "why": "全城唯一一家有婴儿椅的"},
        # 游艺场所门槛放宽到 3.8：4.0 应该算过关
        {"name": "Molly Fantasy", "cat": "游艺", "rating": 4.0, "reviews": 210,
         "map": MAP3, "why": "商场内亲子游乐"},
        # 没照片、没地图：页面仍要完整，且要明讲缺什么
        {"name": "No Data Place", "cat": "景点", "rating": None, "why": ""},
    ],
}
PHOTOS = "\n".join(
    "RESULT " + json.dumps({"query": q, "urls": [PIC % 1, PIC % 2, PIC % 3, PIC % 4]},
                           ensure_ascii=False)
    for q in (MAP1, MAP2, MAP3))

tmp = tempfile.mkdtemp()
jpath = os.path.join(tmp, "cand.json")
ppath = os.path.join(tmp, "photos.txt")
opath = os.path.join(tmp, "out.html")
open(jpath, "w", encoding="utf-8").write(json.dumps(DATA, ensure_ascii=False))
open(ppath, "w", encoding="utf-8").write(PHOTOS + "\n")

r = subprocess.run([sys.executable, os.path.join(REPO, "tools", "build-shortlist.py"),
                    jpath, "--photos", ppath, "-o", opath],
                   capture_output=True, text=True)
check(r.returncode == 0, f"正常输入要能跑完（实得 {r.returncode}：{r.stderr[-200:]}）")
page = open(opath, encoding="utf-8").read() if os.path.exists(opath) else ""

# ---- 编号：连续、不重号、跟候选一一对应 ----
import re  # noqa: E402
nums = [int(n) for n in re.findall(r'data-n="(\d+)"', page)]
check(nums == [1, 2, 3, 4], f"编号要 1..N 连续不重号（实得 {nums}）")

# ---- 每张卡都要有挑选需要的信息 ----
check(page.count("⭐4.4") == 1 and "3,120 评价" in page, "有评分的要把评分与评价数印出来")
check("没有评分" in page, "没有评分的要明讲，不能留空让人以为是满分")
check(page.count('class="btn"') == 3, "有地图链接的三家都要有地图按钮")
check("没有地图链接" in page, "缺地图链接要明讲（现场找不到店就是这条漏的）")

# ---- 门槛：低分标红但不消失；游艺场所门槛放宽 ----
check("Mediocre Cafe" in page, "低于门槛的候选不能被悄悄删掉")
# 数卡片上的红字，不要数页面里出现几次「低于评分门槛」——页首说明里也有这几个字，
# 照字面数会永远多一个（写这条自检时就这么错过一次）
warns = page.count('<div class="warn">')
check(warns == 1, f"应该只有 1 家标红（实得 {warns}）")
check("Molly Fantasy" in page and page.count("低于评分门槛 3.8") == 0,
      "游艺场所门槛是 3.8，4.0 分不该被标红")
check(bs.threshold("餐厅") == 4.2 and bs.threshold("游艺") == 3.8,
      "门槛函数本身要跟 CLAUDE.md 一致（餐厅 4.2、游艺 3.8）")

# ---- 照片：有就排进去，没有也要有话讲 ----
check(page.count("<img") == 9, f"三家有照片的各放 3 张（实得 {page.count('<img')}）")
check("还没抓到照片" in page, "没照片的卡片要明讲，不能塌成空白")

# ---- 没写理由的要点出来，不能装作有 ----
check("研究员没写理由" in page, "缺推荐理由要点出来（没理由的候选等于没做功课）")

# ---- HTML 结构要过得了仓库的检查 ----
hp = os.path.join(tmp, "shortlist.html")
open(hp, "w", encoding="utf-8").write(page)
r2 = subprocess.run([sys.executable, os.path.join(REPO, "tools", "check-html.py"), hp],
                    capture_output=True, text=True)
check(r2.returncode == 0, f"产出的 HTML 要过 check-html（实得：{(r2.stdout + r2.stderr)[-200:]}）")

# ---- 评论数门槛（2026-12-14 用户：「评论100以上吧」，城市、度假区一样）----
# 少于 100 则要标红但不消失；用户点名的店（own）不受限；先按评论数排、再看分数
D2 = {"city": "吉隆坡", "places": [
    {"name": "Five Star Few", "cat": "餐厅", "rating": 5.0, "reviews": 2, "map": MAP1, "why": "x"},
    {"name": "Big Crowd", "cat": "餐厅", "rating": 4.3, "reviews": 3000, "map": MAP2, "why": "x"},
    {"name": "Mid Crowd", "cat": "餐厅", "rating": 4.8, "reviews": 450, "map": MAP3, "why": "x"},
    {"name": "Own Pick", "cat": "餐厅", "rating": 4.6, "reviews": 24, "own": True, "why": "x"},
    {"name": "Edge Hundred", "cat": "餐厅", "rating": 4.4, "reviews": 100, "why": "x"},
    {"name": "No Count", "cat": "餐厅", "rating": 4.9, "why": "x"},
]}
p2 = bs.build(D2, {})
order = re.findall(r'<h2>([^<·]+?)(?: · [^<]*)?</h2>', p2)
check(order == ["Big Crowd", "Mid Crowd", "Edge Hundred", "Own Pick", "Five Star Few", "No Count"],
      f"要先按评论数从多到少排，没写评论数的最后（实得 {order}）")
cards2 = dict(zip(order, re.split(r'<section class="card', p2)[1:]))
check(cards2["Five Star Few"].startswith(' low') and "低于 100 则门槛" in cards2["Five Star Few"],
      "2 则评论的 5.0 分要标红，且写明评论数不够")
check(not cards2["Edge Hundred"].startswith(' low'), "刚好 100 则算过关，不该标红")
check(not cards2["Own Pick"].startswith(' low') and "你点名的店" in cards2["Own Pick"],
      "用户自己点名的店不受评论数限制，不该标红")
check("评论数未查证" in cards2["No Count"] and not cards2["No Count"].startswith(' low'),
      "没写评论数要标「评论数未查证」，不当成不够")

# ---- 日料菜单四样（2026-12-13 用户定：炸鸡块、白饭、生鱼片、牛肉饭套餐）----
D3 = {"city": "吉隆坡", "places": [
    {"name": "Full Jp", "cat": "日料", "rating": 4.5, "reviews": 900, "why": "x",
     "jp_menu": {"炸鸡块": True, "白饭": True, "生鱼片": True, "牛肉饭套餐": True}},
    {"name": "Miss Jp", "cat": "居酒屋", "rating": 4.5, "reviews": 800, "why": "x",
     "jp_menu": {"炸鸡块": True, "白饭": True, "生鱼片": False, "牛肉饭套餐": None}},
    {"name": "Blank Jp", "cat": "日料", "rating": 4.5, "reviews": 700, "why": "x"},
    {"name": "Not Jp", "cat": "餐厅", "rating": 4.5, "reviews": 600, "why": "x"},
]}
p3 = bs.build(D3, {})
cards3 = dict(zip(re.findall(r'<h2>([^<·]+?)(?: · [^<]*)?</h2>', p3),
                  re.split(r'<section class="card', p3)[1:]))
check(cards3["Full Jp"].count('class="jp yes"') == 4 and not cards3["Full Jp"].startswith(' low'),
      "四样都有的日料店：四格都写「有」、不标红")
check(cards3["Miss Jp"].startswith(' low') and "日料菜单缺：生鱼片" in cards3["Miss Jp"]
      and "牛肉饭套餐：未查证" in cards3["Miss Jp"],
      "缺一样要标红并点名缺什么；没查到的写「未查证」")
check(cards3["Blank Jp"].count('class="jp unk"') == 4 and not cards3["Blank Jp"].startswith(' low'),
      "日料店没交菜单资料：四格都是「未查证」，不能装作有")
check("jpmenu" not in cards3["Not Jp"], "不是日料的店不显示菜单四格")
for nm, pg in (("评论数", p2), ("日料", p3)):
    hp2 = os.path.join(tmp, f"{nm}.html")
    open(hp2, "w", encoding="utf-8").write(pg)
    r4 = subprocess.run([sys.executable, os.path.join(REPO, "tools", "check-html.py"), hp2],
                        capture_output=True, text=True)
    check(r4.returncode == 0, f"{nm}那页的 HTML 也要过 check-html（{(r4.stdout + r4.stderr)[-150:]}）")

# ---- 同行人 → 口味规则（tools/trip-taste.py，2026-12-14）----
# 读老板 app 行程的航班乘客：有 Savry 套首尔整套；只有 Chin Hooi 套「不吃牛其他都行」；
# 认不出就回「要问用户」，绝不猜
spec2 = importlib.util.spec_from_file_location(
    "trip_taste", os.path.join(REPO, "tools", "trip-taste.py"))
tt = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(tt)


def fl(*names):
    return {"flight": {"no": "XX1", "pax": [{"name": n} for n in names]}}


TRIPS = {"trips": [
    {"id": "t-a", "start": "2027-03-01", "end": "2027-03-05",
     "location": {"zh": "大阪", "en": "Osaka"}, "items": [fl("Tan Chin Hooi", "Thun Savry"), fl("Thun Savry")]},
    {"id": "t-b", "start": "2027-04-01", "end": "2027-04-03",
     "location": {"zh": "槟城", "en": "Penang"}, "items": [fl("Tan Chin Hooi", "Hew Chern Yang")]},
    {"id": "t-c", "start": "2027-05-01", "end": "2027-05-02",
     "location": {"zh": "曼谷", "en": "Bangkok"}, "items": [{"title": {"zh": "酒店"}}]},
    {"id": "t-d", "start": "2027-06-01", "end": "2027-06-02",
     "location": {"zh": "胡志明", "en": "Ho Chi Minh"}, "items": [fl("Someone Else")]},
    {"id": "t-e", "start": "2027-04-02", "end": "2027-04-09",
     "location": {"zh": "新加坡", "en": "Singapore"}, "items": [fl("Tan Chin Hooi")]},
]}
r = tt.decide(TRIPS, city="osaka")
check(r["rule"] == "savry" and r["travellers"] == ["Tan Chin Hooi", "Thun Savry"],
      f"有 Savry 就套首尔整套规则，同行人去重（实得 {r}）")
check(tt.decide(TRIPS, date="2027-03-03")["rule"] == "savry", "用行程中间任何一天也要认得出")
check(tt.decide(TRIPS, city="槟城")["rule"] == "chinhooi", "只有 Chin Hooi（没 Savry）套「不吃牛其他都行」")
for kw, why in (({"city": "东京"}, "找不到行程"), ({"city": "曼谷"}, "没有航班乘客名单"),
                ({"city": "胡志明"}, "两人都不在"), ({"date": "2027-04-02"}, "同一天对上两趟"),
                ({}, "什么都没给")):
    r = tt.decide(TRIPS, **kw)
    check(r["rule"] is None and r["ask"], f"{why}：要回「要问用户」，不能猜一套规则（实得 {r}）")

# ---- 空候选：要干净报错，不要生出一张空页 ----
epath = os.path.join(tmp, "empty.json")
open(epath, "w", encoding="utf-8").write('{"city":"x","places":[]}')
r3 = subprocess.run([sys.executable, os.path.join(REPO, "tools", "build-shortlist.py"),
                     epath, "-o", os.path.join(tmp, "e.html")],
                    capture_output=True, text=True)
check(r3.returncode == 1 and "没有 places" in r3.stdout,
      "候选是空的要干净报错，不要生出一张空页让人以为没找到地方")

# ---- 韩国候选把关工具（2026-12-30 用户抓到：把已停业的店发给他）----
r4 = subprocess.run([sys.executable, os.path.join(REPO, "tools", "vet-restaurants.py"), "--selftest"], capture_output=True, text=True)
check(r4.returncode == 0, f"vet-restaurants.py 自测要过：{r4.stdout.strip()}")

print(f"通过 {len(ok)} 项")
if fails:
    print(f"\n未通过 {len(fails)} 项：")
    for f in fails:
        print("  ✗ " + f)
    sys.exit(1)
print("候选清单页自检全部通过")
