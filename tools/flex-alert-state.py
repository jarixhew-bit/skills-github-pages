#!/usr/bin/env python3
"""IBKR Flex 同步这一轮要不要叫人：印出 ok / bad / skip（给 trading-daily.yml 的通知步骤用）。

为什么：IBKR 会临时回 1001／1018（繁忙、限流），下一轮自己就好。原本一失败就开 issue＋Telegram，
2027-01-01 白天才同步成功，01-02 凌晨一次 1001 又报「持仓停止更新」——天天误报，真过期那次反而没人看。
规则：
  成功                                   → ok（自动关 issue）
  错误码不是临时类（如 1012 token 过期）  → bad（马上叫人，等也不会好）
  临时类或没有错误码（断线），且最近 MAX_DAYS 天内抓到过 → skip（不吵，下一轮再试）
  临时类但已超过 MAX_DAYS 天没抓到、或从没抓到过       → bad
MAX_DAYS=4：撑得住「周五抓到、周一美股假日、周二才抓」。
用法：python3 tools/flex-alert-state.py --ok true|false [--log flex.log] ；--selftest
"""
import argparse, datetime, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = os.path.join(REPO, "trading", ".flex-fetched")
TRANSIENT = {"1001", "1004", "1005", "1006", "1007", "1008", "1009", "1018", "1019", "1021"}
MAX_DAYS = 4


def decide(ok, log, mark, today):
    if ok:
        return "ok"
    codes = set(re.findall(r"<ErrorCode>(\d+)</ErrorCode>", log or ""))
    if codes - TRANSIENT:
        return "bad"
    try:
        age = (today - datetime.date.fromisoformat((mark or "").strip())).days
    except ValueError:
        return "bad"
    return "skip" if age <= MAX_DAYS else "bad"


def selftest():
    d = datetime.date
    e = lambda c: f"<Status>Fail</Status>\n<ErrorCode>{c}</ErrorCode>"
    cases = [
        ("成功", True, "", "2026-12-02", d(2027, 1, 2), "ok"),
        ("01-02 凌晨误报那次", False, e(1001), "2027-01-01\n", d(2027, 1, 2), "skip"),
        ("限流", False, e(1018), "2027-01-01", d(2027, 1, 2), "skip"),
        ("token 过期要马上叫", False, e(1012), "2027-01-01", d(2027, 1, 2), "bad"),
        ("刚好 4 天不叫", False, e(1001), "2027-01-15", d(2027, 1, 19), "skip"),
        ("第 5 天要叫", False, e(1001), "2027-01-15", d(2027, 1, 20), "bad"),
        ("断线没错误码、刚抓过", False, "ConnectionError", "2027-01-01", d(2027, 1, 2), "skip"),
        ("从没抓到过", False, e(1001), "", d(2027, 1, 2), "bad"),
    ]
    bad = [f"{n}：要 {w}，得 {decide(o, l, m, t)}" for n, o, l, m, t, w in cases if decide(o, l, m, t) != w]
    if bad:
        sys.exit("flex-alert-state 自检失败：\n  " + "\n  ".join(bad))
    print(f"flex-alert-state 自检通过（{len(cases)} 例）")


def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--ok", default="false")
    a.add_argument("--log", default="flex.log")
    a.add_argument("--selftest", action="store_true")
    a = a.parse_args()
    if a.selftest:
        selftest()
    else:
        print(decide(a.ok == "true", read(a.log), read(MARK), datetime.datetime.now(datetime.timezone.utc).date()))
