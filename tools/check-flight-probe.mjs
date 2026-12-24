#!/usr/bin/env node
// tools/flight-probe.mjs（查航班工具）的解析器自检。不连网、不花 SerpApi 额度，沙盒与 CI 都能跑。
//
// 为什么要它（2026-10-30）：查航班工具的输出会被直接拿去排行程，错一个数字等于订错票。
// 最容易错的是全程时长拿两端当地时刻相减：CGK（UTC+7）11:10 → PEN（UTC+8）17:05 看起来 5h55，
// 其实 4h55（check-flight-times 那边 2026-09-18 就这样错过两段）。
// 样本 JSON 照 SerpApi 文档的 google_flights 回传格式手写（航班时刻沿用 2026-10-30 实查的
// CGK 出发班次），不是接口原始回应。接口改格式由 flight-probe.yml 每周三的实跑（--smoke）守着。
//
// 跑法：node tools/check-flight-probe.mjs      退出码 0 = 全过；1 = 有不符
import {
  parseOption, collectItineraries, toMarkdown, toText, smokeProblems, serpapiError, scrub,
  buildParams, dateLabel, fmtDur,
} from './flight-probe.mjs';

let pass = 0;
const fails = [];
function eq(desc, got, want) {
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g === w) pass++;
  else fails.push(`${desc}\n      期望 ${w}\n      实际 ${g}`);
}
function ok(desc, cond) { eq(desc, !!cond, true); }

const D = '2026-11-16';
const seg = (from, dep, to, arr, duration, airline, flight_number, extra = {}) => ({
  departure_airport: { name: `${from} Airport`, id: from, time: dep },
  arrival_airport: { name: `${to} Airport`, id: to, time: arr },
  duration, airline, flight_number, airplane: 'Boeing 737MAX 8', travel_class: 'Economy', ...extra,
});
const opt = (flights, layovers, total_duration, price) => ({
  flights, ...(layovers.length ? { layovers: layovers.map(([id, duration, overnight]) => ({ id, duration, overnight })) } : {}),
  total_duration, ...(price == null ? {} : { price }),
});

const MH_PEN = opt([
  seg('CGK', `${D} 11:10`, 'KUL', `${D} 14:20`, 130, 'Malaysia Airlines', 'MH 710'),
  seg('KUL', `${D} 16:05`, 'PEN', `${D} 17:05`, 60, 'Malaysia Airlines', 'MH 1152'),
], [['KUL', 105]], 295, 161);
const MH_KTI = opt([
  seg('CGK', `${D} 11:10`, 'KUL', `${D} 14:20`, 130, 'Malaysia Airlines', 'MH 710'),
  seg('KUL', `${D} 16:40`, 'KTI', `${D} 17:30`, 110, 'Malaysia Airlines', 'MH 762'),
], [['KUL', 140]], 380, 166);
const SQ = opt([seg('CGK', `${D} 11:10`, 'SIN', `${D} 13:55`, 105, 'Singapore Airlines', 'SQ 957')], [], 105, 157);
const TR = opt([
  seg('CGK', `${D} 09:35`, 'SIN', `${D} 12:25`, 110, 'Scoot', 'TR 275', { often_delayed_by_over_30_min: true }),
  seg('SIN', '2026-11-17 06:50', 'PEN', '2026-11-17 08:30', 100, 'Scoot', 'TR 430'),
], [['SIN', 1105, true]], 1315, null);
const RES = { search_metadata: { status: 'Success' }, best_flights: [MH_PEN, SQ], other_flights: [TR, MH_KTI, SQ] };

// 1. 查询参数
{
  const p = buildParams({ from: 'CGK', to: 'KTI', date: D, adults: 2 });
  eq('引擎与单程', [p.engine, p.type], ['google_flights', '2']);
  eq('航线日期人数', [p.departure_id, p.arrival_id, p.outbound_date, p.adults], ['CGK', 'KTI', D, '2']);
  eq('美元、要完整结果', [p.currency, p.deep_search, p.show_hidden], ['USD', 'true', 'true']);
  ok('参数里不带密钥', !('api_key' in p));
  eq('日期写法', dateLabel(D), 'Mon, Nov 16');
}

// 2. 跨时区的全程陷阱、航班号、转机
{
  const it = parseOption(MH_PEN, D);
  eq('航班号去空格', it.flights, ['MH710', 'MH1152']);
  eq('起讫', [it.from, it.to], ['CGK', 'PEN']);
  eq('出发/到达当地分钟', [it.dep, it.arr], [670, 1025]);
  eq('KUL 等 1h45', it.layovers.map((l) => [l.at, l.min]), [['KUL', 105]]);
  eq('全程 4h55（不是两端当地时刻相减的 5h55）', it.durationMin, 295);
  eq('接口数字一致', it.mismatch, []);
  eq('价格', it.price, '$161');
  eq('机型、舱等', [it.segments[0].aircraft, it.segments[0].cabin], ['Boeing 737MAX 8', 'Economy']);
  eq('页面日期', it.dateLabel, 'Mon, Nov 16');
  const bad = parseOption({ ...MH_PEN, layovers: [{ id: 'KUL', duration: 45 }], total_duration: 355 }, D);
  eq('等待与全程对不上都标出来', bad.mismatch.length, 2);
  eq('以按时刻算的为准', [bad.layovers[0].min, bad.durationMin], [105, 295]);
}

// 3. 隔夜、无报价、常延误
{
  const it = parseOption(TR, D);
  eq('第二段是次日', [it.segments[1].dep.day, it.arrDay], [1, 1]);
  eq('隔夜等 18h25、全程 21h55', [it.layovers[0].min, fmtDur(it.durationMin), it.layovers[0].tag], [1105, '21h55', 'Overnight']);
  eq('无报价不当成价格', [it.price, it.priceUnavailable], [null, true]);
  eq('常延误记下来', it.notes, ['Often delayed']);
}

// 4. 换机场、字段不齐
{
  const it = parseOption(opt([
    seg('PEN', `${D} 08:00`, 'SZB', `${D} 09:00`, 60, 'Firefly', 'FY 1'),
    seg('KUL', `${D} 13:00`, 'SIN', `${D} 14:00`, 60, 'Scoot', 'TR 2'),
  ], [['SZB', 240]], 360, 90), D);
  eq('换机场标出来', [it.layovers[0].changeAirport, it.layovers[0].depAt], [true, 'KUL']);
  eq('缺时间的选项丢掉', parseOption(opt([seg('CGK', '', 'SIN', `${D} 13:55`, 105, 'X', 'X 1')], [], 105, 1), D), null);
  eq('没有 flights 丢掉', parseOption({ price: 1 }, D), null);
}

// 5. 整个回应：合并、去重、排序、过滤、输出
{
  const its = collectItineraries(RES, { date: D });
  eq('best＋other 去重后 4 个', its.length, 4);
  eq('按出发时间、再按全程排', its.map((x) => x.flights.join('+')), ['TR275+TR430', 'SQ957', 'MH710+MH1152', 'MH710+MH762']);
  eq('过滤：航司名', collectItineraries(RES, { date: D, airline: 'Singapore' }).length, 1);
  eq('过滤：两码代码', collectItineraries(RES, { date: D, airline: 'MH' }).length, 2);
  eq('没有结果字段 → 0 个', collectItineraries({}, { date: D }).length, 0);

  const meta = { from: 'CGK', to: 'KTI', date: D, adults: 1, url: 'https://example/', warnings: [] };
  const md = toMarkdown(its, meta);
  ok('markdown 有表头', md.includes('| # | 航段（航班号 起飞→降落） | 出发 | 到达 | 全程 | 转机 | 航司 | 价格 |'));
  ok('markdown 有 MH710 那一行', /MH710 CGK 11:10→KUL 14:20<br>MH762 KUL 16:40→KTI 17:30/.test(md));
  ok('markdown 写出转机等待', md.includes('KUL 等 2h20'));
  ok('无报价写明', md.includes('无报价'));
  ok('日志纯文字版有航班', toText(its, meta).includes('MH710 CGK 11:10→KUL 14:20 / MH762 KUL 16:40→KTI 17:30'));
  ok('空结果写明没抓到', toMarkdown([], meta).includes('没有抓到任何航班'));

  // smoke 门槛：正常结果过、坏结果一定红（绿灯要先被验证会红）
  eq('正常结果 smoke 通过', smokeProblems(its, meta), []);
  eq('拿不到航班号 smoke 会红', smokeProblems(its.map((x) => ({ ...x, flights: [null] })), meta).length, 1);
  eq('空结果 smoke 会红', smokeProblems([], meta).length, 2);
  eq('日期对不上 smoke 会红', smokeProblems(its, { dateMismatch: 'x' }).length, 1);
}

// 6. 失败分类与密钥保护
{
  eq('正常回应不算错', serpapiError(200, RES), null);
  ok('额度用完', /429.*run out/.test(serpapiError(429, { error: 'Your account has run out of searches.' })));
  ok('密钥不对', /401/.test(serpapiError(401, { error: 'Invalid API key.' })));
  ok('200 但带 error 也算', serpapiError(200, { error: 'Something broke' }));
  ok('200 但不是 JSON 也算', serpapiError(200, null));
  ok('500 没内容也算', serpapiError(500, null));
  eq('「这天没有航班」不算接口出错', serpapiError(200, { error: "Google Flights hasn't returned any results for this query." }), null);
  eq('密钥从文字里抹掉', scrub('url?api_key=abc123&x=1 abc123', 'abc123'), 'url?api_key=***&x=1 ***');
}

const total = pass + fails.length;
if (fails.length) {
  console.log(`不通过：${fails.length}/${total} 项不符`);
  for (const f of fails) console.log(`  ✗ ${f}`);
  process.exit(1);
}
console.log(`通过：查航班解析器 ${total} 项断言全部符合（SerpApi 样本 JSON）`);
