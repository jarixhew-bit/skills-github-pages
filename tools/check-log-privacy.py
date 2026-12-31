#!/usr/bin/env python3
"""守住：trading/ 的脚本不准把净值、现金、点评原文印到日志。

为什么：本仓库是公开的，Actions 日志谁都看得到。2026-12-31 发现 trading-daily
一直把账户净值与现金印在日志里（数据文件有加密，日志没有）。
做法：用 AST 找每个 print()/sys.stdout|stderr.write()，参数里引用到敏感变量或字段就报错；
包在 len() 里的只泄露笔数，放行。
局限：只认下面 SENSITIVE 里的名字，换个变量名转手再印抓不到——新增金额变量时要加进来。
用法：python3 tools/check-log-privacy.py [--selftest]
"""
import ast, glob, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SENSITIVE = {"cash", "net_liq", "pv", "avail", "afford", "cash_pct", "navs", "nav",
             "market_value", "positionValue", "text", "old", "bad", "private", "state",
             "positions", "trades", "tips", "actions"}


def names(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len":
        return
    if isinstance(node, ast.Name):
        yield node.id
    elif isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
        # state['cash'] 看字段名；字段名不敏感时（如 out['date']）不追究容器
        yield str(node.slice.value)
        return
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "get" and node.args and isinstance(node.args[0], ast.Constant):
        yield str(node.args[0].value)
        return
    for c in ast.iter_child_nodes(node):
        yield from names(c)


def is_output(call):
    f = call.func
    if isinstance(f, ast.Name):
        return f.id == "print"
    return (isinstance(f, ast.Attribute) and f.attr == "write"
            and ast.unparse(f.value) in ("sys.stdout", "sys.stderr"))


def scan(src):
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and is_output(n):
            hit = sorted({x for a in n.args for x in names(a)} & SENSITIVE)
            if hit:
                out.append((n.lineno, hit))
    return out


def selftest():
    bad = ["print(f\"NAV={out['net_liq']}\")", "print(f\"{state['cash']}\")",
           "print(flex.get('net_liq'))", "print(round(net_liq))", "print(text[:60])",
           "sys.stdout.write(str(cash))"]
    ok = ["print(f\"{len(out['trades'])} 笔, 日期={out['date']}\")", "print('现金与 NAV 已刷新')"]
    fails = [s for s in bad if not scan(s)] + [s for s in ok if scan(s)]
    if fails:
        sys.exit("check-log-privacy 自检失败：" + "；".join(fails))


def main():
    selftest()
    if "--selftest" in sys.argv:
        print("check-log-privacy 自检通过")
        return
    files = sorted(glob.glob(os.path.join(REPO, "trading", "*.py")))
    if not files:
        sys.exit("trading/ 下找不到脚本，检查没有意义")
    errs = [f"{os.path.relpath(p, REPO)}:{ln} 会把 {', '.join(h)} 印到公开日志"
            for p in files for ln, h in scan(open(p, encoding="utf-8").read())]
    if errs:
        sys.exit("日志隐私检查失败：\n  " + "\n  ".join(errs))
    print(f"日志隐私检查通过（{len(files)} 个脚本）")


if __name__ == "__main__":
    main()
