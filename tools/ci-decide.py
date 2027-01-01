#!/usr/bin/env python3
"""看这次改动碰了哪些文件，决定哪几项检查需要跑。

跑法（CI 里用）：
    python3 tools/ci-decide.py origin/main...HEAD
本地想看某次改动会触发什么：
    python3 tools/ci-decide.py            # 拿工作区相对 origin/main 的改动

为什么要它（2026-08-11 用户要求：「不要再看到下一个指令就跑好几条一样的 workflow」）：
原本每项检查各是一个独立 workflow，Actions 页面上一个改动就摊开成五到八行，
看起来像在重复。现在合并成一个 workflow（checks.yml），用这个脚本先算出该跑哪几项，
不需要的 job 直接跳过——页面上永远只有一行，点进去才看得到里面跑了什么。

输出：每行 `名字=true|false`，直接写进 $GITHUB_OUTPUT。
"""
import subprocess
import sys
import os
import fnmatch
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))


def _sw_watched() -> list:
    """swver 要盯的文件直接读 check-sw-version.py 的 PWAS（SW 档＋归它管的页面/manifest），
    不在这里抄第二份——2026-11-12 发现抄的那份漏了 fitness 与全部 manifest，
    只改 fitness 页面忘了升版，PR 上 swver 根本不跑。"""
    spec = importlib.util.spec_from_file_location(
        "check_sw_version", os.path.join(HERE, "check-sw-version.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return sorted({f for sw, pages in mod.PWAS.items() for f in [sw, *pages]})


# 每项检查关心哪些路径。加新检查就在这里加一行，不要再开新的 workflow 文件。
RULES = {
    "html":      ["**/*.html", "tools/check-html.py", "tools/jargon-whitelist.txt"],
    "secrets":   ["**"],                       # 秘钥扫描每次都跑，很快
    "pwa":       ["**/*.webmanifest", "tools/check-pwa-scopes.py"],
    "swver":     ["**/*sw*.js", "xisui/sw.js", "boss/index.html", "expense-tracker.html",
                  "staff/index.html", "xisui/index.html", "sg-jkt-trip/*.html",
                  "tools/check-sw-version.py"] + _sw_watched(),
    "ainote":    ["trading/ai_note.py", "tools/check-ai-note.py"],
    "declog":    ["trading/analyzer.py", "tools/check-decision-log.py"],
    "flexstale": ["trading/index.html", "tools/check-flex-stale.mjs"],
    # 配置偏离检查：政策、算法、跑它的 workflow，动到任何一个都要重验
    "allocation": ["trading/allocation-policy.json", "tools/check-allocation.py",
                   ".github/workflows/allocation-check.yml", "trading/analyzer.py"],
    # 大跌开枪提醒：规则、行情档、跑它的 workflow、通知器
    "drawdown":  ["tools/check-drawdown.py", ".github/workflows/drawdown-check.yml",
                  "trading/history/VOO.json", "trading/history/IBIT.json",
                  "trading/allocation-policy.json", "tools/ci-notify.py"],
    "notify":    ["tools/ci-notify.py", "tools/check-ci-notify.py"],
    # 生成物漂移：源文件、成品、生成器、登记表，动到任何一个都要重验
    "generated": ["expense-tracker.html", "staff/**", "tools/build-*.py",
                  "tools/check-generated.py"],
    "rules":     [".claude/playbook/**", ".claude/skills/**", ".claude/agents/**",
                  "skills/**", "CLAUDE.md",
                  "tools/check-rules.py", "tools/check-rule-homes.py"],
    "workflows": [".github/workflows/**", ".github/actions/**", "tools/check-workflows.py",
                  "tools/ci-decide.py"],
    "company":   ["expense-tracker.html", "tools/check-expense-company.mjs", "tools/check-auto-bill.mjs"],
    "inventory": ["expense-tracker.html", "staff/index.html", "inventory/**",
                  "tools/check-inventory.mjs", "tools/build-staff-page.py"],
    "boss": ["boss/**", "tools/check-boss.mjs", "tools/check-boss-2.mjs", "tools/lib/**"],
    # SW 的推送处理：真浏览器发不出 push 事件，只能单独打桩跑
    "bosssw": ["boss/boss-sw.js", "tools/check-boss-sw.mjs"],
    # 作业系统简报页：页面本身、产出它数据的管线、以及自检脚本
    "fund": ["trading/fund.html", "trading/analyzer.py", "tools/check-fund.mjs",
             ".github/scripts/fetch_news.py"],
    # 券商风格自选股看板：涨跌/损益/合计/排序全是前端现算；数据档也盯（契约变了它会先红）
    "board": ["trading/board.html", "trading/analyzer.py", "trading/universe.json",
              "tools/check-board.mjs"],
    # 个人总入口首页：倒数天数按「今天」现算；trips.py 的日期变了、被收录的页面搬走了也要重验
    "home": ["home/**", "index.html", "tools/lib/trips.py", "tools/check-home.mjs"],
    "news": [".github/scripts/fetch_news.py", "tools/check-news.py"],
    "prices": ["trading/fetch_prices.py", "trading/analyzer.py", "trading/universe.json", "tools/check-prices.py"],
    "staff":     ["staff/**", "expense-tracker.html", "tools/build-staff-page.py",
                  "tools/check-staff-page.mjs"],
    # 手册的天气条与实时空气质量条：前端现抓 open-meteo / data.gov.sg，
    # 只有真浏览器验得了（check-weather.mjs 一支同时验新加坡、雅加达、首尔、槟城）
    "weather": ["singapore-trip/index.html", "sg-jkt-trip/singapore.html", "sg-jkt-trip/jakarta.html",
                "seoul-trip/index.html", "penang-trip/index.html", "penang-trip/v2.html",
                "penang-trip/v3.html", "penang-trip/v4.html", "penang-cny-trip/index.html", "tools/check-weather.mjs"],
    # 手册没网也打得开（sg-jkt-trip/sw.js、seoul-trip/sw.js）：只有真浏览器断网才验得了
    "tripoffline": ["sg-jkt-trip/**", "seoul-trip/**", "penang-cny-trip/**", "tools/check-trip-offline.mjs"],
    # 机票卡／老板 App 航班项的实时状态框：前端现抓 /flight-status 再画，时区最容易错，只有真浏览器验得了
    "flightlive": ["sg-jkt-trip/singapore.html", "sg-jkt-trip/jakarta.html", "seoul-trip/index.html", "penang-cny-trip/index.html",
                   "boss/index.html", "tools/check-flight-live.mjs", "tools/lib/boss-check-kit.mjs"],
    # 槟城 v3／v4 新版面（票券/今日模式/滑卡/给司机看；v4 是 v3 换皮）：全是 JS 现算，只有真浏览器验得了
    "penangv3": ["penang-trip/v3.html", "penang-trip/v4.html", "tools/check-penang-v3.mjs"],
    # 手册航班时长：跨时区那几段最容易直接拿两地时刻相减，差一小时看不出来
    "flights": ["*.html", "*/index.html", "tools/check-flight-times.py"],
    # 查航班工具的解析器：航班号与机型黏在一起、全程跨时区，切错就是订错票
    "flightprobe": ["tools/flight-probe.mjs", "tools/check-flight-probe.mjs",
                    ".github/workflows/flight-probe.yml"],
    # 抓图器的营业状态判断：认错就把关门的店当成营业，放进手册
    "placestatus": ["tools/fetch-photos.mjs", "tools/check-place-status.mjs"],
    # Naver 抓取器的解析（韩国手册的营业时间／营业状态／照片分类／菜单全靠它）：认错就把公休日写成营业、把菜单板放进卡片
    "naverparse": ["tools/fetch-photos-naver.mjs", "tools/lib/naver-parse.mjs",
                   "tools/check-naver-parse.mjs", "tools/fixtures/naver/**"],
    # 槟城总地图坐标：卡片加了坐标没补，那一家会安安静静不上图
    "mapcoords": ["penang-trip/index.html", "penang-trip/coords.json", "tools/check-map-coords.py"],
    # 手册地图链接：还没走完的手册不准用搜索链接／短链（会落到停车场、私人飞机点）
    "maplinks": ["*.html", "*/*.html", "tools/lib/trips.py", "tools/check-map-links.py"],
    # 手册营业时间：还没走完的手册不准写「营业时间请订位时确认」这类推给读者的话（2026-11-08 雅加达）
    "triphours": ["*.html", "*/*.html", "tools/lib/trips.py", "tools/check-trip-hours.py", "tools/check-handbook-baseline.py"],
    # 首尔手册专属：每张卡 4 张照片、窗棂纹带完整、每个地点 status 都是 open（2026-11-20 用户抓到）
    "seoultrip": ["seoul-trip/index.html", "seoul-trip/agency.html", "seoul-trip/sw.js", "tools/check-seoul-trip.py", "tools/lib/seoul-place-status.json", "tools/lib/seoul-agency.json"],
    # 自动补破图：它会自己动手改手册，所以改到它或它的自检都要重验。
    # 也盯所有 html 与 trips.py：这支自检里有全仓库唯一的「带照片的新手册有没有登记进 trips.py」，
    # 开新手册的 PR 必须跑到它（不到 1 秒、全打桩不联网，多跑不费事）。
    "refreshphotos": ["tools/refresh-photos.py", "tools/check-refresh-photos.py",
                      "tools/fetch-photos.mjs", "tools/fetch-photos-naver.mjs", "tools/check-images.py",
                      "*.html", "tools/lib/trips.py"],
    # 菜单照过滤：决定卡片上会不会出现菜单，只能在装了 OCR 的机器（CI）上验
    "photofilter": ["tools/photo-filter.py", "tools/check-photo-filter.py"],
    # 同一张卡里不准有重复照片（不同网址可能是同一张图）：要下载图片算感知哈希，只能在 CI 跑
    "photodupes": ["*.html", "*/*.html", "tools/lib/trips.py", "tools/check-photo-dupes.py"],
    # 候选清单页：用户就是靠它按编号挑地点，编号或评分印错等于挑错
    "shortlist": ["tools/build-shortlist.py", "tools/check-shortlist.py", "tools/trip-taste.py", "tools/vet-restaurants.py"],
    # 减脂训练 App：加重建议、减量周、备份导入全是前端现算，只有真浏览器验得了
    "fitness":   ["fitness/**", "vendor/three/**", "tools/check-fitness.mjs", "tools/render-fitness-anim.mjs", "tools/lib/fitness-render.html", "tools/lib/fitness-anim-spec.json"],
    "gamebot":   ["game-bot/**", "tools/check-gamebot.py",
                  "tools/check-gamebot-logic.mjs"],
}
# 浏览器类检查（慢）额外也盯着共用步骤：它坏了这几项全瞎
BROWSER = ["company", "inventory", "staff", "fund", "board", "weather", "tripoffline", "flightlive", "penangv3", "boss", "fitness", "home"]
SHARED = ".github/actions/browser-check-setup/action.yml"


def changed_files(rangespec: str) -> list:
    out = subprocess.run(["git", "diff", "--name-only", rangespec],
                         capture_output=True, text=True)
    if out.returncode != 0:
        # 拿不到 diff 时保守处理：全部都跑，宁可多跑也不要漏掉
        print(f"::warning::算不出改动范围（{out.stderr.strip()[:120]}），这次全部检查都跑",
              file=sys.stderr)
        return ["__ALL__"]
    return [l for l in out.stdout.splitlines() if l.strip()]


def matches(path: str, patterns: list) -> bool:
    for pat in patterns:
        if pat == "**":
            return True
        if fnmatch.fnmatch(path, pat):
            return True
        # fnmatch 的 ** 不跨目录，这里补上「前缀目录」写法：inventory/** 匹配 inventory/a/b
        if pat.endswith("/**") and path.startswith(pat[:-3] + "/"):
            return True
        if pat.startswith("**/") and fnmatch.fnmatch(os.path.basename(path), pat[3:]):
            return True
    return False


def main() -> int:
    rangespec = sys.argv[1] if len(sys.argv) > 1 else "origin/main...HEAD"
    files = changed_files(rangespec)
    force_all = files == ["__ALL__"]

    lines = []
    for name, patterns in RULES.items():
        pats = patterns + ([SHARED] if name in BROWSER else [])
        need = force_all or any(matches(f, pats) for f in files)
        lines.append(f"{name}={'true' if need else 'false'}")

    print(f"这次改了 {len(files)} 个文件" if not force_all else "算不出改动，全部都跑",
          file=sys.stderr)
    for l in lines:
        print(l)

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
