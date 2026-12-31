#!/usr/bin/env python3
"""配置检查：标普500一边（VOO+CSPX+VUAA 合计）/ 比特币一边（IBIT 等）市值占比，按「比特币累积期」规则判定要不要提醒。

为什么有它（2026-10-29 建，2026-12-06 改规则）：目标 75/25（SGOV 当现金缓冲不计入）。
现行规则（用户 2026-12-06 拍板，细节在 trading/allocation-policy.json 的 btc_accumulation）：
  - 比特币累积期（持有比特币总数未满目标个数）：比特币一边低于下限才提醒「卖 CSPX 补回目标」；
    超过上限不提醒、不卖（目标是累积）。
  - 满目标个数之后：比特币一边不再参与再平衡提醒（不补），新钱全买标普那一边；高位卖出另见 check-drawdown.py。
  - 持有比特币数 = IBIT 股数 × 每股代表的比特币数，后者以参考日为基准按年费逐年递减。
人不会每天去算，所以交给 GitHub Actions 定期查，要提醒就开 issue（并走 Telegram）。零 Claude 用量。
补仓价位提醒（IBIT 收盘跌到预设价位）不在这里，在 check-drawdown.py（每个交易日跑）。

两种用法：
    python3 tools/check-allocation.py --selftest   # 自检：固定假持仓手算，不碰任何真数据
    python3 tools/check-allocation.py --run        # CI 用：解密 data-private.enc 现算，
                                                    # 把状态写进 $GITHUB_OUTPUT，并产出通知正文
    python3 tools/check-allocation.py --text KEY   # 印出通知文案（workflow 取标题用）

数据来源：data-private.enc（trading-daily 每小时用 Flex 刷新的持仓底数×最新收盘价），
用 Secret ANALYZER_PW 解密。**不另打 IBKR Flex**——Flex 按 token 限流，见 .claude/notes/trading.md。

铁则：公开仓库的 Actions 日志与 issue 都是公开的，所以 --run 模式**什么数字都不印**，
通知文案里也不得含任何数字（自检会逐字拦）。

三种状态：ok（在范围内）/ breach（超限）/ missing（数据缺失——缺了绝不能当通过）。

同一个脚本另管「美国资产遗产税提醒」（2026-10-29 加）：用户是马来西亚居民，美国资产超过
60,000 美元身故时要交美国遗产税，提醒线放 50,000（留缓冲）。判定从保守：持仓里不在
policy.us_situs.non_us_symbols 的代码一律算美国资产，账户美元现金也算（IB LLC 是美国券商，
现金是否算美国资产未查证）。状态 ok / over（>= 提醒线就算 over）/ missing，用 evaluate_us_situs()。
同样只印状态不印数字。
边界：恰好等于下限不提醒，严格低于才提醒。
"""
import argparse
import datetime
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
POLICY_PATH = os.path.join(REPO, "trading", "allocation-policy.json")
PRIVATE_PATH = os.environ.get("ALLOC_PRIVATE_PATH") or os.path.join(REPO, "trading", "data-private.enc")
EPS = 1e-9  # 浮点误差：恰好 5 个百分点（如 25% 对 20%）算出来可能是 0.05000000000000002

PAGE = "https://jarixhew-bit.github.io/skills-github-pages/trading/"

# 通知文案。**不得含任何数字**（金额、股数、百分比一律不写）——自检会检查。
TEXT = {
    "breach-title": "配置偏离超过门槛，请查看",
    "breach-body": (
        "比特币累积期：比特币一边（IBIT）的市值占比已低于下限。先查下跌原因：若是比特币的加密技术出事，先不要补；不是才卖 CSPX 补回目标。\n\n"
        "请打开页面查看当前占比，并对照政策书决定怎么补：\n"
        f"{PAGE}\n\n"
        "规则提示：累积期超过上限不提醒、不卖；持有的比特币满目标个数之后，比特币一边不再参与再平衡提醒。\n\n"
        "（本 issue 刻意不写任何数字，因为仓库是公开的。回到下限以上后会自动关闭。）\n"
    ),
    "breach-tg-bad": "比特币一边低于下限：先查下跌原因，若是加密技术出事就先不补，不是才卖 CSPX 补回目标，请打开交易页面查看（数字不外发）。",
    "breach-tg-ok": "比特币一边已回到下限以上。",
    "missing-title": "配置检查缺数据，请查看",
    "missing-body": (
        "配置偏离检查这次拿不到可用的持仓数据，所以没法判断有没有偏离。\n\n"
        "常见原因：IBKR 持仓同步（Flex）连续失败、密码 Secret 缺失或不对、持仓里标普一边（VOO／CSPX／VUAA）一只都没有，缺了比特币一边（IBIT），或缺 IBIT 股数。\n"
        "先看是否已有「持仓同步失败」的 issue，再看交易页面是否正常显示：\n"
        f"{PAGE}\n\n"
        "（本 issue 刻意不写任何数字。数据恢复后会自动关闭。）\n"
    ),
    "missing-tg-bad": "配置检查缺数据，没法判断是否偏离，请看仓库 issue。",
    "missing-tg-ok": "配置检查的数据已恢复。",
    # 美国资产遗产税提醒（文案同样不得含任何数字）
    "us-title": "美国资产已超过提醒线，请查看",
    "us-body": (
        "美国资产已超过提醒线：标普指数基金那一边若还持有美国上市的 VOO，先换成爱尔兰注册的 CSPX（不算美国资产）；比特币部分可考虑改买瑞士发行的 iShares Bitcoin ETP（BTCN）；先看政策书再决定。\n\n"
        "背景：马来西亚居民持有的美国资产超过免税额，身故时要交美国遗产税。\n"
        "本检查把持仓里所有非白名单代码和账户美元现金都保守地算作美国资产。\n"
        "对照政策书，决定要不要：一，把标普指数基金里美国上市的 VOO 换成爱尔兰注册的 CSPX；二，把美国上市的比特币基金换成瑞士发行的 BTCN：\n"
        f"{PAGE}\n\n"
        "（本 issue 刻意不写任何数字，因为仓库是公开的。回到提醒线以下后会自动关闭。）\n"
    ),
    "us-tg-bad": "美国资产已超过提醒线：标普指数基金那一边若还持有美国上市的 VOO，先换成爱尔兰注册的 CSPX（不算美国资产）；比特币部分可考虑改买瑞士发行的 iShares Bitcoin ETP（BTCN）；先看政策书再决定。",
    "us-tg-ok": "美国资产已回到提醒线以下。",
    "us-missing-title": "美国资产检查缺数据，请查看",
    "us-missing-body": (
        "美国资产提醒这次拿不到可用的持仓或现金数据，所以没法判断有没有超过提醒线。\n\n"
        "常见原因：IBKR 持仓同步（Flex）连续失败、密码 Secret 缺失或不对、现金字段缺失。\n"
        f"先看交易页面是否正常显示：\n{PAGE}\n\n"
        "（本 issue 刻意不写任何数字。数据恢复后会自动关闭。）\n"
    ),
    "us-missing-tg-bad": "美国资产检查缺数据，没法判断是否超线，请看仓库 issue。",
    "us-missing-tg-ok": "美国资产检查的数据已恢复。",
}


# ---------------- 纯函数 ----------------

def _num(v):
    """合法的市值：有限的数字（不含 bool）。其余一律当缺失。"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return float(v)


def btc_per_share(policy, today=None):
    """每股 IBIT 代表的比特币数：以参考日为基准，每年按年费复利递减（管理费从净值里扣）。"""
    acc = policy["btc_accumulation"]
    ref = datetime.date.fromisoformat(acc["reference_date"])
    t = today or datetime.date.today()
    years = max((t - ref).days, 0) / 365.25
    return float(acc["btc_per_ibit_share"]) * (1 - float(acc["annual_fee"])) ** years


def evaluate(values, policy, ibit_qty=None, today=None):
    """values: {symbol: 市值}；policy: 读自 allocation-policy.json 的 dict；ibit_qty: IBIT 股数。

    每一「边」（targets 的键）的市值 = members 里列出的代码市值合计（标普500一边可以
    是 VOO、CSPX、VUAA 任意组合）。没写 members 的边，就用边名本身当代码。
    规则（btc_accumulation，2026-12-06）：持有比特币数（IBIT 股数 × 每股比特币数，随年费递减）
    未满 goal_btc 个时，比特币一边占比严格低于 lower_alert 才算 breach，超过上限一律不提醒；
    满 goal_btc 个之后比特币一边不再参与提醒（一律 ok）。标普一边是补数，不单独提醒。
    回传 dict：status in {"ok","breach","missing"}，另有 shares（各边占比，缺失时为 None）、
    btc（估算持有比特币数）、goal_reached。SGOV 等 excluded 标的完全不参与。
    缺失判定：某一边的所有代码都拿不到合法市值才算 missing（换仓期间 VOO 没了但 CSPX 在，不算缺）；
    IBIT 股数不合法也判 missing（没法判断满没满一个，宁可报缺数据也不乱报）。
    """
    targets = policy["targets"]
    members = policy.get("members") or {}
    acc = policy["btc_accumulation"]
    vals = {}
    for side in targets:
        got = []
        for sym in members.get(side) or [side]:
            v = _num((values or {}).get(sym))
            if v is not None and v >= 0:
                got.append(v)
        if not got:
            return {"status": "missing", "shares": None,
                    "reason": f"{side} 一边的代码全部缺失或不合法"}
        vals[side] = sum(got)
    total = sum(vals.values())
    if total <= 0:
        return {"status": "missing", "shares": None, "reason": "两边合计不为正"}
    q = _num(ibit_qty)
    if q is None or q < 0:
        return {"status": "missing", "shares": None, "reason": "IBIT 股数缺失或不合法"}
    shares = {s: vals[s] / total for s in targets}
    btc = q * btc_per_share(policy, today)
    reached = btc >= float(acc["goal_btc"]) - EPS
    low = (not reached) and shares["IBIT"] < float(acc["lower_alert"]) - EPS
    return {"status": "breach" if low else "ok", "shares": shares, "btc": btc, "goal_reached": reached}


def evaluate_us_situs(values, cash, policy):
    """美国资产合计是否到提醒线。values: {代码: 市值}；cash: 账户现金（美元）；policy 读自政策文件。

    保守：不在 non_us_symbols 里的代码一律算美国资产（含未知代码）；现金也算（负现金/融资不抵扣，
    当 0）。>= 提醒线就是 over。
    missing：values 不是 dict 或为空；某个会计入的代码市值不合法；现金不合法。
    例外：已经确定 over 时（缺的东西只会让合计更大）直接回 over，不因缺现金漏报。
    """
    us = policy["us_situs"]
    line = float(us["alert_usd"])
    non_us = {str(x).upper() for x in us["non_us_symbols"]}
    if not isinstance(values, dict) or not values:
        return {"status": "missing", "reason": "持仓为空或格式不对"}
    total = 0.0
    for sym, v in values.items():
        if str(sym).upper() in non_us:
            continue
        n = _num(v)
        if n is None or n < 0:
            return {"status": "missing", "reason": "有美国资产代码的市值不合法"}
        total += n
    c = _num(cash)
    if c is None:
        if total >= line - EPS:
            return {"status": "over"}
        return {"status": "missing", "reason": "现金缺失"}
    total += max(c, 0.0)
    return {"status": "over" if total >= line - EPS else "ok"}


# ---------------- 取数（只在 --run 用） ----------------

def load_policy(path=POLICY_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_values_from_private(password):
    """解密 data-private.enc，回传 {symbol: value}。失败抛异常（由调用方判成 missing）。"""
    return load_private(password)[0]


def load_private(password):
    """解密 data-private.enc，回传 ({symbol: value}, 现金, IBIT 股数)。失败抛异常。
    IBIT 持仓不在时股数记 0；在但股数不是数字则记 None（evaluate 判缺失）。"""
    spec = importlib.util.spec_from_file_location("analyzer", os.path.join(REPO, "trading", "analyzer.py"))
    analyzer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(analyzer)
    with open(PRIVATE_PATH, encoding="utf-8") as f:
        data = analyzer.decrypt_json(f.read(), password)
    vals = {p["symbol"]: p.get("value") for p in data.get("positions") or []}
    qty = 0.0
    for p in data.get("positions") or []:
        if p.get("symbol") == "IBIT":
            qty = p.get("qty")
    return vals, (data.get("account") or {}).get("cash"), qty


def write_outputs(breach_state, missing_state, outdir, us_state="skip", us_missing_state="skip"):
    """各 state: ok | bad | skip。写 GITHUB_OUTPUT 与通知正文档。"""
    os.makedirs(outdir, exist_ok=True)
    for k in ("breach", "missing", "us", "us-missing"):
        with open(os.path.join(outdir, f"{k}-body.md"), "w", encoding="utf-8") as f:
            f.write(TEXT[f"{k}-body"])
    out = os.environ.get("GITHUB_OUTPUT")
    lines = [f"breach={breach_state}", f"missing={missing_state}",
             f"us={us_state}", f"usmissing={us_missing_state}"]
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("；".join(lines))


def run(outdir):
    pw = (os.environ.get("ANALYZER_PW") or "").strip()
    policy = None
    values = cash = qty = None
    try:
        policy = load_policy()
        if not pw:
            raise RuntimeError("no password")
        values, cash, qty = load_private(pw)
        res = evaluate(values, policy, qty)
    except Exception as e:  # 解密失败、文件缺失、格式变了：一律判数据缺失，不印细节（防泄漏）
        print(f"取数失败（{type(e).__name__}），判为数据缺失")
        res = {"status": "missing"}
    st = res["status"]
    print(f"状态：{st}")  # 只印状态，不印任何数字
    # 美国资产提醒：和配置偏离共用同一份数据，独立判定
    try:
        us = evaluate_us_situs(values, cash, policy)["status"]
    except Exception:
        us = "missing"
    print(f"美国资产状态：{us}")
    # missing：开缺数据 issue，over 的 issue 保持不动（不能因为看不到就把它关掉）
    us_state = {"ok": "ok", "over": "bad", "missing": "skip"}[us]
    us_missing = "bad" if us == "missing" else "ok"
    if st == "missing":
        write_outputs("skip", "bad", outdir, us_state, us_missing)
    elif st == "breach":
        write_outputs("bad", "ok", outdir, us_state, us_missing)
    else:
        write_outputs("ok", "ok", outdir, us_state, us_missing)
    return 0


# ---------------- 自检 ----------------

POL = {"targets": {"SP500": 0.75, "IBIT": 0.25},
       "members": {"SP500": ["VOO", "CSPX", "VUAA"], "IBIT": ["IBIT"]},
       "excluded": ["SGOV"],
       "btc_accumulation": {"goal_btc": 1, "btc_per_ibit_share": 0.000569, "reference_date": "2026-12-06",
                            "annual_fee": 0.0025, "lower_alert": 0.20, "upper_alert": None,
                            "topup_btc_usd": 30000, "topup_ibit_price": 17.08}}
D0 = datetime.date(2026, 12, 6)   # 自检固定「今天」，不随真实日期漂移
Q_ACC = 1000     # 假股数：约 0.57 个比特币，累积期（手算 1000 × 0.000569 = 0.569）
Q_FULL = 2000    # 假股数：约 1.14 个比特币，已满（2000 × 0.000569 = 1.138）


def selftest():
    fails = []

    def expect(name, cond, detail=""):
        if not cond:
            fails.append(f"{name} {detail}")

    def st(values, q=Q_ACC, today=D0):
        return evaluate(values, POL, q, today)["status"]

    # 1. 占比手算：82578 / 18414 → IBIT 占 18.2%（18414 / 100992 = 0.18233…），累积期低于 20% → 提醒
    r = evaluate({"VOO": 82578, "IBIT": 18414}, POL, Q_ACC, D0)
    expect("占比手算", abs(r["shares"]["IBIT"] - 0.1823) < 5e-4, str(r["shares"]))
    expect("占比合计 1", abs(sum(r["shares"].values()) - 1) < 1e-12)
    expect("18.2% 累积期提醒", r["status"] == "breach", r["status"])
    # 2. 累积期（未满 1 个）：低于 20% 才提醒；恰好 20% 不提醒；超过上限（40%、60%）不提醒
    expect("累积期 19.9% 提醒", st({"VOO": 80100, "IBIT": 19900}) == "breach")
    expect("累积期 20% 不提醒", st({"VOO": 80000, "IBIT": 20000}) == "ok")
    expect("累积期 20.1% 不提醒", st({"VOO": 79900, "IBIT": 20100}) == "ok")
    expect("累积期 25%（目标）不提醒", st({"VOO": 75000, "IBIT": 25000}) == "ok")
    expect("累积期 40% 不提醒", st({"VOO": 60000, "IBIT": 40000}) == "ok")
    expect("累积期 60% 不提醒", st({"VOO": 40000, "IBIT": 60000}) == "ok")
    expect("累积期 IBIT 清仓（0）提醒", st({"VOO": 80000, "IBIT": 0}, q=0) == "breach")
    # 3. 满 1 个之后：比特币一边不再参与提醒（10% 与 60% 都不提醒）
    expect("满 1 个 10% 不提醒", st({"VOO": 90000, "IBIT": 10000}, Q_FULL) == "ok")
    expect("满 1 个 19.9% 不提醒", st({"VOO": 80100, "IBIT": 19900}, Q_FULL) == "ok")
    expect("满 1 个 60% 不提醒", st({"VOO": 40000, "IBIT": 60000}, Q_FULL) == "ok")
    rf = evaluate({"VOO": 90000, "IBIT": 10000}, POL, Q_FULL, D0)
    expect("满 1 个标记", rf["goal_reached"] and rf["btc"] > 1, str(rf))
    expect("未满标记", not r["goal_reached"] and abs(r["btc"] - 0.569) < 1e-9, str(r))
    # 3b. 比特币数随年费递减：参考日 1758 股恰好略过 1 个；一年后 ×0.9975 掉到 1 个以下，回到累积期
    Q_EDGE = 1758    # 手算 1758 × 0.000569 = 1.000302
    expect("参考日每股比例", abs(btc_per_share(POL, D0) - 0.000569) < 1e-15)
    one_year = D0 + datetime.timedelta(days=365)
    exp1 = 0.000569 * (1 - 0.0025) ** (365 / 365.25)
    expect("一年后比例按年费递减", abs(btc_per_share(POL, one_year) - exp1) < 1e-15, str(btc_per_share(POL, one_year)))
    expect("一年后比例约少 0.25%", abs(btc_per_share(POL, one_year) / 0.000569 - 0.9975) < 1e-4)
    expect("参考日前不倒推", abs(btc_per_share(POL, D0 - datetime.timedelta(days=400)) - 0.000569) < 1e-15)
    low = {"VOO": 90000, "IBIT": 10000}
    expect("参考日 1758 股已满 1 个", evaluate(low, POL, Q_EDGE, D0)["goal_reached"])
    expect("参考日 1758 股满 1 个后 10% 不提醒", st(low, Q_EDGE, D0) == "ok")
    expect("一年后 1758 股被年费拉回 1 个以下", not evaluate(low, POL, Q_EDGE, one_year)["goal_reached"])
    expect("一年后回到累积期 10% 提醒", st(low, Q_EDGE, one_year) == "breach")
    expect("一年后 1765 股仍满（略过）", evaluate(low, POL, 1765, one_year)["goal_reached"])
    # 4. 缺失：标普一边或 IBIT 不在 / 为 None / 非数字，判缺失，不是通过；股数缺失同理
    expect("缺 IBIT", st({"VOO": 80000}) == "missing")
    expect("缺 VOO", st({"IBIT": 20000}) == "missing")
    expect("IBIT 为 None", st({"VOO": 80000, "IBIT": None}) == "missing")
    expect("IBIT 为字串", st({"VOO": 80000, "IBIT": "x"}) == "missing")
    expect("全空", st({}) == "missing")
    expect("None 输入", st(None) == "missing")
    expect("两者皆零", st({"VOO": 0, "IBIT": 0}) == "missing")
    expect("负值", st({"VOO": 80000, "IBIT": -5}) == "missing")
    expect("IBIT 股数 None 判缺失", st({"VOO": 80000, "IBIT": 20000}, None) == "missing")
    expect("IBIT 股数字串判缺失", st({"VOO": 80000, "IBIT": 20000}, "x") == "missing")
    expect("IBIT 股数负值判缺失", st({"VOO": 80000, "IBIT": 20000}, -1) == "missing")
    # 5. SGOV 不计入：再大的 SGOV 也不改变结果
    expect("SGOV 不计入", st({"VOO": 80000, "IBIT": 20000, "SGOV": 9_999_999}) == "ok")
    r2 = evaluate({"VOO": 82578, "IBIT": 18414, "SGOV": 5e6}, POL, Q_ACC, D0)
    expect("SGOV 不动占比", abs(r2["shares"]["IBIT"] - r["shares"]["IBIT"]) < 1e-12)
    # 5b. 标普500一边是多代码合计：VOO+CSPX 混持、只有 CSPX、VOO+CSPX+VUAA 三者都有
    r3 = evaluate({"VOO": 37500, "CSPX": 37500, "IBIT": 25000}, POL, Q_ACC, D0)
    expect("VOO+CSPX 混持合计", r3["status"] == "ok" and abs(r3["shares"]["SP500"] - 0.75) < 1e-12, str(r3))
    expect("只有 CSPX", st({"CSPX": 75000, "IBIT": 25000}) == "ok")
    expect("只有 VUAA", st({"VUAA": 75000, "IBIT": 25000}) == "ok")
    expect("三者合计", st({"VOO": 25000, "CSPX": 25000, "VUAA": 25000, "IBIT": 25000}) == "ok")
    expect("合计后低于下限仍提醒", st({"VOO": 30000, "CSPX": 30000, "VUAA": 20000, "IBIT": 15000}) == "breach")
    expect("S&P 三者全无判缺失", st({"IBIT": 20000, "SGOV": 50000}) == "missing")
    expect("S&P 三者全无但有别的代码", st({"SPY": 80000, "IBIT": 20000}) == "missing")
    expect("S&P 一边有但 IBIT 无", st({"CSPX": 80000}) == "missing")
    expect("S&P 某成员非法被忽略", st({"VOO": "x", "CSPX": 80000, "IBIT": 20000}) == "ok")
    # 5c. 比特币一边也认换仓后的 IB1T／BTCN（用政策里的成员表）
    PB = dict(POL, members={"SP500": ["VOO", "CSPX", "VUAA"], "IBIT": ["IBIT", "IB1T", "BTCN"]})
    expect("BTCN 计入比特币一边（低于 20% 提醒）", evaluate({"CSPX": 85000, "BTCN": 15000}, PB, 0, D0)["status"] == "breach")
    expect("BTCN 计入比特币一边（20% 不提醒）", evaluate({"CSPX": 80000, "BTCN": 20000}, PB, 0, D0)["status"] == "ok")

    # 7. 通知文案不得含任何数字（含全角数字）；两个 issue 的标题不能相同
    for k, t in TEXT.items():
        bad = [c for c in t if c.isdigit()]
        expect(f"文案无数字:{k}", not bad, f"含 {bad}")
    titles = [TEXT[k] for k in TEXT if k.endswith("-title")]
    expect("标题不重名", len(titles) == len(set(titles)))
    expect("US 文案含 BTCN 与 iShares Bitcoin ETP", "BTCN" in TEXT["us-tg-bad"] and "iShares Bitcoin ETP" in TEXT["us-tg-bad"])
    for k in ("us-body", "us-tg-bad"):
        t = TEXT[k]
        expect(f"US 文案先提 VOO→CSPX 再提 BTCN:{k}", 0 <= t.find("VOO") < t.find("CSPX") < t.find("BTCN"))

    # 8. 政策文件：目标合计 1、不含持仓数量/金额类字段
    try:
        pol = load_policy()
        expect("政策目标合计为 1", abs(sum(pol["targets"].values()) - 1) < 1e-12)
        expect("政策目标 75/25", abs(pol["targets"]["SP500"] - 0.75) < 1e-12 and abs(pol["targets"]["IBIT"] - 0.25) < 1e-12)
        expect("政策两边是 SP500+IBIT", set(pol["targets"]) == {"SP500", "IBIT"})
        expect("S&P 一边含 VOO/CSPX/VUAA", set(pol["members"]["SP500"]) == {"VOO", "CSPX", "VUAA"})
        expect("比特币一边含 IBIT/IB1T/BTCN", set(pol["members"]["IBIT"]) == {"IBIT", "IB1T", "BTCN"})
        expect("SGOV 不在任何一边", not ({"SGOV"} & {s for m in pol["members"].values() for s in m}))
        acc = pol["btc_accumulation"]
        expect("累积期目标 1 个", acc["goal_btc"] == 1)
        expect("累积期每股比例", abs(acc["btc_per_ibit_share"] - 0.000569) < 1e-12)
        expect("累积期参考日", acc["reference_date"] == "2026-12-06")
        expect("累积期年费", abs(acc["annual_fee"] - 0.0025) < 1e-12)
        expect("累积期下限 20%", abs(acc["lower_alert"] - 0.20) < 1e-12)
        expect("累积期上限关闭", acc["upper_alert"] is None)
        expect("补仓价位约等于 3 万美元的 IBIT 价", abs(acc["topup_ibit_price"] - acc["topup_btc_usd"] * acc["btc_per_ibit_share"]) < 0.02,
               f"{acc['topup_ibit_price']}")
        expect("补仓价位 17.08", abs(acc["topup_ibit_price"] - 17.08) < 1e-9)
        expect("累积期无多余字段（防混入持仓）",
               not (set(acc) - {"_说明", "goal_btc", "btc_per_ibit_share", "reference_date", "annual_fee",
                                "lower_alert", "upper_alert", "topup_btc_usd", "topup_ibit_price",
                                    "topup_max_share", "sell_btc_usd", "sell_ibit_price", "sell_to_share"}))
        expect("evaluate 吃真政策文件", evaluate({"CSPX": 75000, "IBIT": 25000}, pol, Q_ACC, D0)["status"] == "ok")
        expect("真政策累积期 19.9% 提醒", evaluate({"CSPX": 80100, "IBIT": 19900}, pol, Q_ACC, D0)["status"] == "breach")
        expect("SGOV 不计入", "SGOV" in pol.get("excluded", []))
        usp = pol["us_situs"]
        expect("US 提醒线为 50000", usp["alert_usd"] == 50000)
        expect("US 非美国清单", set(usp["non_us_symbols"]) == {"CSPX", "VUAA", "SXR8", "IB1T", "BTCN"})
        expect("US 保守：VOO/IBIT/SGOV 不在白名单",
               not ({"VOO", "IBIT", "SGOV"} & set(usp["non_us_symbols"])))
        expect("US 吃真政策文件", evaluate_us_situs({"IBIT": 49000}, 1000, pol)["status"] == "over")
        extra = set(pol) - {"_说明", "targets", "members", "excluded", "btc_accumulation", "us_situs"}
        expect("政策无多余字段（防混入持仓）", not extra, str(extra))
    except Exception as e:
        fails.append(f"政策文件读取失败：{e}")

    # 8b. 美国资产遗产税提醒（提醒线 50000，保守：未知代码与现金都算）
    UP = {"us_situs": {"alert_usd": 50000, "non_us_symbols": ["CSPX", "VUAA", "SXR8", "IB1T", "BTCN"]}}

    def us(values, cash):
        return evaluate_us_situs(values, cash, UP)["status"]

    expect("US IBIT+SGOV 低于线", us({"IBIT": 20000, "SGOV": 29000}, 0) == "ok")
    expect("US IBIT+SGOV+现金刚好线", us({"IBIT": 20000, "SGOV": 20000}, 10000) == "over")
    expect("US 差一块不到线", us({"IBIT": 20000, "SGOV": 20000}, 9999) == "ok")
    expect("US 现金单独计入", us({"IBIT": 1000}, 49000) == "over")
    expect("US CSPX 不计入", us({"CSPX": 900000, "IBIT": 20000}, 1000) == "ok")
    expect("US BTCN 不计入", us({"BTCN": 900000, "IB1T": 900000, "VUAA": 9e6, "SXR8": 9e6, "IBIT": 10}, 0) == "ok")
    expect("US VOO 计入", us({"VOO": 50000}, 0) == "over")
    expect("US 未知代码计入", us({"XYZ": 50000, "CSPX": 1}, 0) == "over")
    expect("US 代码大小写不敏感", us({"cspx": 900000}, 0) == "ok")
    expect("US 负现金不抵扣", us({"IBIT": 30000}, -999999) == "ok")
    expect("US 缺数据 None", us(None, 0) == "missing")
    expect("US 空持仓", us({}, 0) == "missing")
    expect("US 市值非法", us({"IBIT": "x"}, 0) == "missing")
    expect("US 缺现金且未到线", us({"IBIT": 100}, None) == "missing")
    expect("US 缺现金但持仓已超线仍报 over", us({"IBIT": 60000}, None) == "over")
    expect("US 全是非美国资产只有现金", us({"CSPX": 5}, 100) == "ok")

    # 9. --run 的失败路径：没密码 → 数据缺失 → 开缺数据 issue、偏离 issue 不动
    with tempfile.TemporaryDirectory() as d:
        gh = os.path.join(d, "out.txt")
        old = {k: os.environ.get(k) for k in ("ANALYZER_PW", "GITHUB_OUTPUT")}
        os.environ.pop("ANALYZER_PW", None)
        os.environ["GITHUB_OUTPUT"] = gh
        try:
            run(os.path.join(d, "o"))
            got = open(gh, encoding="utf-8").read()
            expect("无密码 → missing=bad", "missing=bad" in got and "breach=skip" in got
                   and "us=skip" in got and "usmissing=bad" in got, got)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    # 10. 端到端：用 analyzer 真实的加密函数造一个假 data-private.enc，走完整 --run 路径
    try:
        spec = importlib.util.spec_from_file_location("analyzer", os.path.join(REPO, "trading", "analyzer.py"))
        an = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(an)
        an.encrypt_json({}, "x")  # 缺 cryptography 会在这里抛
    except Exception as e:
        print(f"（跳过端到端：本机缺 cryptography？{type(e).__name__}）")
        an = None
    if an:
        cases = [("端到端 累积期 25% 不提醒", 75000, 25000, "breach=ok", "missing=ok"),
                 ("端到端 累积期 40% 不提醒", 60000, 40000, "breach=ok", "missing=ok"),
                 ("端到端 累积期 15% 提醒", 85000, 15000, "breach=bad", "missing=ok")]
        for name, voo, ibit, w1, w2 in cases:
            # 假持仓：VOO 全算美国资产，VOO+IBIT+SGOV 远超线 → us=bad
            with tempfile.TemporaryDirectory() as d:
                enc = os.path.join(d, "p.enc")
                fake = {"account": {"cash": 100}, "positions": [{"symbol": "VOO", "value": voo}, {"symbol": "IBIT", "value": ibit, "qty": Q_ACC},
                                      {"symbol": "SGOV", "value": 50000}]}
                open(enc, "w", encoding="utf-8").write(an.encrypt_json(fake, "pw-test"))
                gh = os.path.join(d, "out.txt")
                globals()["PRIVATE_PATH"] = enc
                old = {k: os.environ.get(k) for k in ("ANALYZER_PW", "GITHUB_OUTPUT")}
                os.environ["ANALYZER_PW"] = "pw-test"
                os.environ["GITHUB_OUTPUT"] = gh
                try:
                    run(os.path.join(d, "o"))
                    got = open(gh, encoding="utf-8").read()
                    expect(name, w1 in got and w2 in got and "us=bad" in got and "usmissing=ok" in got, got)
                    os.environ["ANALYZER_PW"] = "wrong"  # 密码不对 → 缺失，不是通过
                    open(gh, "w").close()
                    run(os.path.join(d, "o"))
                    expect(name + "（错密码）", "missing=bad" in open(gh, encoding="utf-8").read())
                finally:
                    for k, v in old.items():
                        if v is None:
                            os.environ.pop(k, None)
                        else:
                            os.environ[k] = v

    if fails:
        print("check-allocation 自检失败：")
        for f in fails:
            print("  -", f)
        return 1
    print("check-allocation 自检通过")
    return 0


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--selftest", action="store_true")
    g.add_argument("--run", action="store_true")
    g.add_argument("--text", metavar="KEY")
    ap.add_argument("--outdir", default=os.path.join(tempfile.gettempdir(), "allocation"))
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.text:
        print(TEXT[a.text])
        return 0
    return run(a.outdir)


if __name__ == "__main__":
    sys.exit(main())
