#!/usr/bin/env node
// 查航班工具：向 SerpApi 的 Google Flights 接口（engine=google_flights）查某日某航线的单程，
// 列出每个选项的航班号、起降时间、总时长、转机机场与等候时间、价格。
//
// 为什么要有它（2026-10-30）：Claude 的云端沙盒打不开任何航班网站，WebSearch 只拿得到
// 聚合站的旧班表（冬夏季换班后时刻会差 10~60 分钟），所以固定成一个 CI 工具：
// 触发 .github/workflows/flight-probe.yml 填三个格子。
// 2026-12-24 起从「Playwright 开 Google Flights 网页」改成走 SerpApi：GitHub 机房 IP 常被
// Google 当机器人拦下，网页版型也会变；SerpApi 直接回 JSON。
//
// 用法（在 CI 上，密钥来自 repo secret SERPAPI_API_KEY，只从环境变量读、不印不存）：
//   node tools/flight-probe.mjs --from CGK --to KTI --date 2026-11-16 \
//        [--adults 2] [--airline MH] [--out 目录] [--smoke]
// 结果：stdout 印一份纯文字表（get_job_logs 读得到）；$GITHUB_STEP_SUMMARY 写 markdown 表；
//       --out 目录里放 result.json 与 summary.md。
// 退出码：0 = 抓到至少一个选项；1 = 其他（一个都没有／日期对不上／--smoke 门槛不过）；
//         3 = SerpApi 报错（含额度用完、密钥不对、连不上、超时）。
//
// ⚠️ 省额度（免费方案每月 250 次）：**一次执行只打一次 SerpApi，失败也不在这里重试。**
//
// 解析逻辑全部是下面导出的纯函数，自检 tools/check-flight-probe.mjs 拿样本 JSON 去验，不连网。
// 回传格式（用到的部分）：best_flights[] / other_flights[]，每个选项有 flights[]（逐段：
// departure_airport/arrival_airport {id,name,time:"YYYY-MM-DD HH:MM" 当地时间}、duration 分钟、
// airline、airplane、flight_number "MH 710"）、layovers[] {id,duration}、total_duration、price（整数）。

import { pathToFileURL } from 'node:url';

export const ENDPOINT = 'https://serpapi.com/search.json';
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

export function fmtClock(min) {
  const h = Math.floor(min / 60), m = min % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

export function fmtDur(min) {
  if (min == null) return '?';
  const h = Math.floor(min / 60), m = min % 60;
  return m ? `${h}h${String(m).padStart(2, '0')}` : `${h}h`;
}

/** "2026-11-16" → "Mon, Nov 16" */
export function dateLabel(iso) {
  const d = new Date(`${iso}T00:00:00Z`);
  return `${WEEKDAYS[d.getUTCDay()]}, ${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}`;
}

/** 查询参数（不含密钥）。deep_search＋show_hidden：结果跟浏览器里点过「更多航班」一样全，仍只算一次查询。
 *  航司过滤在本地做（输入可能是航司名，SerpApi 的 include_airlines 只收代码）。 */
export function buildParams({ from, to, date, adults = 1 }) {
  return {
    engine: 'google_flights', type: '2', departure_id: from, arrival_id: to, outbound_date: date,
    adults: String(adults), currency: 'USD', hl: 'en', gl: 'us', deep_search: 'true', show_hidden: 'true',
  };
}

// "2026-11-16 11:10" → {min: 当天第几分钟, day: 相对查询日期的天数}
function parsePoint(p, date) {
  const m = String(p?.time || '').match(/^(\d{4}-\d{2}-\d{2}) (\d{1,2}):(\d{2})$/);
  if (!m || !p.id) return null;
  const day = Math.round((Date.parse(m[1]) - Date.parse(date)) / 86400000);
  return { min: +m[2] * 60 + +m[3], day, name: p.name || '', code: p.id };
}

/**
 * 一个选项 → 行程。字段不齐回 null。
 * 转机等待用「下一段起飞 − 上一段降落」重算（同一机场、同一时区），跟接口给的等待对一次；
 * 全程 = 各段飞行时间 ＋ 各次等待——**不能**拿两端当地时刻直接相减，跨时区会差整小时。
 */
export function parseOption(opt, date) {
  const segments = [];
  for (const f of opt?.flights || []) {
    const dep = parsePoint(f.departure_airport, date), arr = parsePoint(f.arrival_airport, date);
    if (!dep || !arr || !Number.isFinite(f.duration)) return null;
    segments.push({
      dep, arr, travelMin: f.duration,
      airline: f.airline || null, cabin: f.travel_class || null, aircraft: f.airplane || null,
      flight: f.flight_number ? String(f.flight_number).replace(/\s+/g, '') : null,
      oftenDelayed: !!f.often_delayed_by_over_30_min,
    });
  }
  if (!segments.length) return null;
  const it = { source: 'serpapi', price: null, segments: [], layovers: [], notes: [], mismatch: [] };
  if (Number.isFinite(opt.price)) it.price = `$${opt.price}`;
  else it.priceUnavailable = true;
  for (let i = 1; i < segments.length; i++) {
    const a = segments[i - 1].arr, d = segments[i].dep;
    const stated = opt.layovers?.[i - 1] || {};
    const statedMin = Number.isFinite(stated.duration) ? stated.duration : null;
    // 换机场时两地可能不同时区也可能相同；照当地时刻算，跟接口不符就标出来
    const min = (d.day * 1440 + d.min) - (a.day * 1440 + a.min);
    const lay = { at: a.code, depAt: d.code, min, statedMin, tag: stated.overnight ? 'Overnight' : '' };
    if (a.code !== d.code) { lay.changeAirport = true; it.notes.push('Change of airport'); }
    if (statedMin != null && statedMin !== min) {
      it.mismatch.push(`${a.code} 等待：接口写 ${fmtDur(statedMin)}，按时刻算 ${fmtDur(min)}`);
    }
    it.layovers.push(lay);
  }
  if (segments.some((s) => s.oftenDelayed)) it.notes.push('Often delayed');
  for (const s of segments) delete s.oftenDelayed;
  const first = segments[0], last = segments[segments.length - 1];
  it.segments = segments;
  it.dateLabel = dateLabel(new Date(Date.parse(date) + first.dep.day * 86400000).toISOString().slice(0, 10));
  it.from = first.dep.code;
  it.to = last.arr.code;
  it.dep = first.dep.min;
  it.depDay = first.dep.day;
  it.arr = last.arr.min;
  it.arrDay = last.arr.day;
  it.stops = segments.length - 1;
  it.durationMin = segments.reduce((s, x) => s + x.travelMin, 0) + it.layovers.reduce((s, x) => s + x.min, 0);
  if (Number.isFinite(opt.total_duration) && opt.total_duration !== it.durationMin) {
    it.mismatch.push(`全程：接口写 ${fmtDur(opt.total_duration)}，按各段算 ${fmtDur(it.durationMin)}`);
  }
  it.airlines = [...new Set(segments.map((s) => s.airline).filter(Boolean))];
  it.flights = segments.map((s) => s.flight);
  return it;
}

/** 整个回应 → 行程清单（best＋other，去重、按出发时间排）。airline 可填航司名或两码代码。 */
export function collectItineraries(res, { date, airline } = {}) {
  const seen = new Set();
  let out = [];
  for (const opt of [...(res?.best_flights || []), ...(res?.other_flights || [])]) {
    const it = parseOption(opt, date);
    if (!it) continue;
    const k = [it.flights.join('+'), it.dep, it.depDay, it.arr, it.arrDay].join('/');
    if (!seen.has(k)) { seen.add(k); out.push(it); }
  }
  if (airline) {
    const a = airline.toLowerCase();
    // 两个字符当代码比对（不然 "TR" 会误中 Austrian），更长的当航司名
    out = out.filter((it) => (a.length === 2
      ? it.flights.some((fl) => fl && fl.toLowerCase().startsWith(a))
      : it.airlines.some((x) => x.toLowerCase().includes(a))));
  }
  out.sort((x, y) => (x.depDay * 1440 + x.dep) - (y.depDay * 1440 + y.dep) || x.durationMin - y.durationMin);
  return out;
}

/** 这次回应算不算 SerpApi 出错：回错误说明字串；null = 接口正常。
 *  「Google Flights hasn't returned any results」是正常回应（这天没有航班），不算接口出错。 */
export function serpapiError(status, body) {
  const msg = body?.error ? String(body.error) : '';
  if (status === 200 && body && /hasn't returned any results/i.test(msg)) return null;
  if (status !== 200) return `HTTP ${status}${msg ? `：${msg}` : ''}`;
  if (!body) return '回应不是 JSON';
  if (msg) return msg;
  if (body.search_metadata?.status === 'Error') return 'search_metadata.status = Error';
  return null;
}

/** 任何要印出来或写进档案的外部文字都先过这里，免得密钥跟着错误讯息跑出去 */
export function scrub(text, key) {
  const s = String(text).replace(/api_key=[^&\s"']+/g, 'api_key=***');
  return key ? s.split(key).join('***') : s;
}

function dayTag(day) {
  return day ? `(${day > 0 ? '+' : ''}${day}天)` : '';
}

function stopText(it) {
  if (it.stops === 0) return '直飞';
  const parts = it.layovers.map((l) => {
    const t = l.min != null ? `${l.at} 等 ${fmtDur(l.min)}` : l.at;
    return l.changeAirport ? `${t}（换机场到 ${l.depAt}）` : t;
  });
  return `${it.stops} 次转机：${parts.join('，') || '?'}`;
}

function segText(s) {
  return `${s.flight || '?'} ${s.dep.code} ${fmtClock(s.dep.min)}${dayTag(s.dep.day)}→${s.arr.code} ${fmtClock(s.arr.min)}${dayTag(s.arr.day)}`;
}

/** 给人看的 markdown 表（写进 job summary） */
export function toMarkdown(itins, meta) {
  const L = [];
  L.push(`## 航班查询：${meta.from} → ${meta.to}，${meta.date}（${meta.adults || 1} 位成人）`);
  L.push('');
  L.push(`来源：Google Flights（经 SerpApi${meta.url ? `，${meta.url}` : ''}）。时间都是**当地时间**；全程＝各段飞行＋转机等待（已含时差）。`);
  if (meta.warnings?.length) for (const w of meta.warnings) L.push(`> ⚠️ ${w}`);
  L.push('');
  if (!itins.length) {
    L.push('**没有抓到任何航班。**');
    return L.join('\n') + '\n';
  }
  L.push('| # | 航段（航班号 起飞→降落） | 出发 | 到达 | 全程 | 转机 | 航司 | 价格 |');
  L.push('|---|---|---|---|---|---|---|---|');
  itins.forEach((it, i) => {
    const segs = it.segments.map(segText).join('<br>');
    const price = it.price || (it.priceUnavailable ? '无报价' : '—');
    const warn = it.mismatch?.length ? ' ⚠️' : '';
    L.push(`| ${i + 1} | ${segs}${warn} | ${fmtClock(it.dep)} ${it.from || meta.from} | ${fmtClock(it.arr)}${dayTag(it.arrDay)} ${it.to || meta.to} | ${fmtDur(it.durationMin)} | ${stopText(it)} | ${it.airlines.join('、')} | ${price} |`);
  });
  const mm = itins.filter((it) => it.mismatch?.length);
  if (mm.length) {
    L.push('');
    L.push('⚠️ 接口数字与按时刻重算的对不上（订票前再核对一次）：');
    for (const it of mm) L.push(`- ${it.flights.join('+')}：${it.mismatch.join('；')}`);
  }
  return L.join('\n') + '\n';
}

/** 给 job log 的纯文字版（get_job_logs 读得到，不必下载 artifact） */
export function toText(itins, meta) {
  const L = [`FLIGHTS ${meta.from}->${meta.to} ${meta.date} adults=${meta.adults || 1} count=${itins.length}`];
  for (const w of meta.warnings || []) L.push(`WARN ${w}`);
  itins.forEach((it, i) => {
    const segs = it.segments.map(segText).join(' / ');
    const price = it.price || (it.priceUnavailable ? '无报价' : '-');
    L.push(`${String(i + 1).padStart(2)}. ${fmtClock(it.dep)}→${fmtClock(it.arr)}${dayTag(it.arrDay)} 全程${fmtDur(it.durationMin)} | ${stopText(it)} | ${segs} | ${it.airlines.join(',')} | ${price}${it.mismatch?.length ? ' | ⚠️' + it.mismatch.join(';') : ''}`);
  });
  return L.join('\n');
}

/** 结果像不像正常（--smoke 用）：回传问题清单，空 = 正常 */
export function smokeProblems(itins, meta) {
  const p = [];
  if (itins.length < 3) p.push(`只抓到 ${itins.length} 个选项（热门航线至少应有 3 个）`);
  if (!itins.some((it) => it.flights.length && it.flights.every(Boolean))) p.push('没有任何一个选项拿到航班号（解析坏了或接口格式变了）');
  if (meta.dateMismatch) p.push(meta.dateMismatch);
  return p;
}

// ───────────────────────── 以下是真的连 SerpApi 的部分（只在 CI 跑） ─────────────────────────

function parseArgs(argv) {
  const a = { adults: 1 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const v = () => argv[++i];
    if (k === '--from') a.from = (v() || '').trim().toUpperCase();
    else if (k === '--to') a.to = (v() || '').trim().toUpperCase();
    else if (k === '--date') a.date = (v() || '').trim();
    else if (k === '--adults') a.adults = parseInt(v() || '1', 10) || 1;
    else if (k === '--airline') a.airline = (v() || '').trim();
    else if (k === '--out') a.out = v();
    else if (k === '--smoke') a.smoke = true;
  }
  return a;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const bad = [];
  if (!/^[A-Z]{3}$/.test(args.from || '')) bad.push('--from 要三码机场代码（例 CGK）');
  if (!/^[A-Z]{3}$/.test(args.to || '')) bad.push('--to 要三码机场代码（例 KTI）');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(args.date || '') || isNaN(Date.parse(args.date))) bad.push('--date 要 YYYY-MM-DD');
  if (args.adults < 1 || args.adults > 9) bad.push('--adults 要 1~9');
  if (bad.length) { console.error(bad.join('\n')); process.exit(1); }

  const fs = await import('node:fs');
  const path = await import('node:path');
  const key = (process.env.SERPAPI_API_KEY || '').trim();
  const meta = { from: args.from, to: args.to, date: args.date, adults: args.adults, url: null, warnings: [] };

  // 整个执行只有这一次请求，不重试（省额度）
  let res = null, error = null;
  if (!key) error = '没有拿到 SERPAPI_API_KEY（repo secret 没设，或 workflow 没传进来）';
  else {
    try {
      const r = await fetch(`${ENDPOINT}?${new URLSearchParams({ ...buildParams(args), api_key: key })}`,
        { signal: AbortSignal.timeout(150000) });
      res = await r.json().catch(() => null);
      error = serpapiError(r.status, res);
    } catch (e) {
      error = `连不上 SerpApi：${e.cause?.code || e.name}：${e.message}`;
    }
  }
  if (error) error = scrub(error, key);
  meta.url = res?.search_metadata?.google_flights_url || null;

  const itins = error ? [] : collectItineraries(res, args);
  const offDay = [...new Set(itins.filter((x) => x.depDay !== 0).map((x) => x.dateLabel))];
  if (offDay.length) {
    meta.dateMismatch = `结果里有 ${offDay.join('/')} 出发的航班，不是要查的 ${dateLabel(args.date)}——结果不能用`;
    meta.warnings.push(meta.dateMismatch);
  }
  if (args.airline) meta.warnings.push(`只列航司含「${args.airline}」的选项`);
  if (error) meta.warnings.push(`SerpApi 报错／额度用完：${error}（不代表没有航班）`);

  const md = toMarkdown(itins, meta);
  console.log(toText(itins, meta));
  if (error) console.log(`SERPAPI ERROR: ${error}`);
  else if (!itins.length) console.log('SerpApi 回应（前 2000 字）:\n' + scrub(JSON.stringify(res), key).slice(0, 2000));
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
  if (args.out) {
    fs.mkdirSync(args.out, { recursive: true });
    fs.writeFileSync(path.join(args.out, 'result.json'), JSON.stringify({ meta, itineraries: itins }, null, 2));
    fs.writeFileSync(path.join(args.out, 'summary.md'), md);
  }
  if (error) process.exit(3);
  if (!itins.length || meta.dateMismatch) process.exit(1);
  if (args.smoke) {
    const p = smokeProblems(itins, meta);
    if (p.length) { console.log('SMOKE FAIL: ' + p.join('；')); process.exit(1); }
    console.log('SMOKE OK');
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((e) => { console.error(e); process.exit(1); });
}
