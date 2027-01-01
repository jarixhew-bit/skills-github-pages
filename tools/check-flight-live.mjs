/**
 * 航班实时状态框的自检（2026-11-05 建）—— 真浏览器跑，Playwright。
 * 守四处：sg-jkt-trip/singapore.html、sg-jkt-trip/jakarta.html、seoul-trip/index.html（2026-11-22 加）
 * 的机票卡（.bpass 里的 .flive），以及老板 App boss/index.html 的航班条目。四处的 JS 是同一段
 * （FLIGHT-LIVE BEGIN～END；段里注释还写着「三处」，首尔是后来照抄的第四处），这里也比对它们一字不差。
 *
 * 跑法：
 *   python3 -m http.server 8899 &
 *   node tools/check-flight-live.mjs
 * 沙盒里要带 CHROMIUM_PATH=/opt/pw-browsers/chromium。
 * （`python3 tools/check-all.py` 会自动起 server 并带上 CHROMIUM_PATH。）
 *
 * 为什么要真浏览器：状态框是前端现抓 butler-bot 的 /flight-status 再自己画的，读代码看不出
 * 它在「延误／取消／没网／还早」时长什么样。真接口一律不打：route 拦截，给固定假资料；
 * 「现在」用 page.clock / freezeClock 钉死，结果不随跑的日子变。
 *
 * 最要紧的一条是**时区**：浏览器故意设成洛杉矶（America/Los_Angeles）。页面若偷懒用
 * new Date(iso).getHours() 按浏览器时区显示，12:55 会变成 20:55——老板人在金边看、
 * 手机在哪个时区都一样，屏幕上必须是出发机场的当地时刻。新加坡 +08:00、雅加达 +07:00 各验一个；
 * 首尔那本四段横跨金边 +07:00／香港 +08:00／首尔 +09:00，再验 +09:00 起飞与落地跨过午夜（00:44）。
 *
 * 情境：
 *   1. 准点（绿，「准点」）  2. 延误 25 分钟（琥珀，原定划线，新加坡与雅加达各一）
 *   3. 取消（红）  4. 已落地（蓝）；已起飞（蓝，实际起飞＋预计到达）
 *   5. 还没到 window_start（起飞前 48 小时）只印淡色提示
 *   6. 接口 500 又没缓存：整框隐藏，不出错误字样，没有 JS 错误
 *   7. 接口失败但有缓存：照样显示，标「上次更新 HH:MM（离线）」
 *   8. 两本手册都没有 FlightAware 链接、没有 .track 按钮；每张机票卡一个状态框，夹在 .route 与 .perf 之间
 *   9. 老板 App 用 viewer 身份打开，航班项也有状态框（admin 同样有，作对照）
 *  另：已落地超过 6 小时的航班不再抓（直接用缓存）；一次请求带上整页所有航班；回到前台会重抓。
 *
 * false-red 验证过（2026-11-05）：把 FLIGHT-LIVE 里的 hm() 改成按浏览器时区
 * （new Date(iso).getHours()）→ 延误／准点／更新时间那几条全红。
 */
import fs from 'node:fs';
import {
  browser, ok, finish, until, mountRoutes, forceZh, freezeClock, gotoTab, GOOD_TOKEN, PORT,
  URL as BOSS_URL,
} from './lib/boss-check-kit.mjs';

const BASE = `http://localhost:${PORT}/sg-jkt-trip/`;
const SG = BASE + 'singapore.html';
const JKT = BASE + 'jakarta.html';
const CNY = `http://localhost:${PORT}/penang-cny-trip/index.html`;
const SEOUL = `http://localhost:${PORT}/seoul-trip/index.html`;
const API = 'https://butler-bot.jarixhew.workers.dev/flight-status';
const TZ = 'America/Los_Angeles';   // 故意跟新加坡／雅加达都不一样
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');

const GREEN = 'rgb(63, 125, 92)', AMBER = 'rgb(138, 90, 18)', RED = 'rgb(163, 39, 31)', BLUE = 'rgb(54, 104, 156)';

/* ---------- 假资料：形状照 butler-bot /flight-status 的规格 ---------- */
const base = (no, date, extra) => ({
  no, date, tracked: true, status: '', state: 'scheduled',
  sched_dep: null, est_dep: null, act_dep: null, sched_arr: null, est_arr: null, act_arr: null,
  delay_min: null, terminal: null, gate: null, last_polled: null, window_start: null, ...extra,
});
const SQ958_LATE = base('SQ958', '2026-11-14', {
  state: 'delayed', status: 'Delayed', delay_min: 25,
  sched_dep: '2026-11-14T12:30:00+08:00', est_dep: '2026-11-14T12:55:00+08:00',
  sched_arr: '2026-11-14T13:20:00+07:00', est_arr: '2026-11-14T13:45:00+07:00',
  terminal: '2', gate: 'F53', last_polled: '2026-11-14T03:40:00Z', window_start: '2026-11-12T12:30:00+08:00',
});
const SQ153_LANDED = base('SQ153', '2026-11-11', {
  state: 'landed', status: 'Arrived',
  sched_dep: '2026-11-11T09:35:00+07:00', act_dep: '2026-11-11T09:41:00+07:00',
  sched_arr: '2026-11-11T12:50:00+08:00', act_arr: '2026-11-11T12:46:00+08:00',
  terminal: '1', gate: 'A2', last_polled: '2026-11-11T05:00:00Z', window_start: '2026-11-09T09:35:00+07:00',
});
const SQ133_CXL = base('SQ133', '2026-11-11', {
  state: 'cancelled', status: 'Canceled',
  sched_dep: '2026-11-11T12:00:00+08:00', sched_arr: '2026-11-11T13:35:00+08:00',
  last_polled: '2026-11-11T02:00:00Z', window_start: '2026-11-09T12:00:00+08:00',
});
const SQ957_ONTIME = base('SQ957', '2026-11-16', {
  state: 'scheduled', status: 'Expected',
  sched_dep: '2026-11-16T11:10:00+07:00', est_dep: '2026-11-16T11:10:00+07:00',
  sched_arr: '2026-11-16T13:55:00+08:00', terminal: '3', gate: null,
  last_polled: '2026-11-16T01:55:00Z', window_start: '2026-11-14T11:10:00+07:00',
});
const SQ957_LATE = { ...SQ957_ONTIME, state: 'delayed', est_dep: '2026-11-16T11:50:00+07:00', delay_min: null };
const SQ958_DEPARTED = { ...SQ958_LATE, state: 'departed', act_dep: '2026-11-14T12:41:00+08:00', est_arr: '2026-11-14T13:25:00+07:00' };
// 接口上线后 CI 实测拿到的原样回应（2026-11-05）：时间没有秒、window_start 是 UTC 带毫秒、
// terminal 是纯数字、last_polled 还是 null（还没真正查过）——四种「跟规格样例长得不一样」的地方都在这条里
const SQ958_REAL = {"no":"SQ958","date":"2026-11-14","tracked":true,"status":"unknown","state":"scheduled","sched_dep":"2026-11-14T12:30+08:00","est_dep":"2026-11-14T12:30+08:00","act_dep":null,"sched_arr":"2026-11-14T13:20+07:00","est_arr":"2026-11-14T13:20+07:00","act_arr":null,"delay_min":0,"terminal":"2","gate":null,"last_polled":null,"window_start":"2026-11-12T04:30:00.000Z"};

/* ---------- 共用：开一个手册 context（洛杉矶时区、钉死「现在」、拦掉所有外部请求）---------- */
async function bookCtx() {
  const ctx = await browser.newContext({ timezoneId: TZ, serviceWorkers: 'block', viewport: { width: 390, height: 900 } });
  await ctx.addInitScript(() => { try { localStorage.setItem('siteLangUser', 'cn'); } catch (e) {} });
  return ctx;
}
/** 拦 /flight-status：flights 是 {key: 记录}，status 可设 500。回 calls（每次请求的 f= 列表）。 */
async function routeApi(target, opts, apiOnly = false) {
  const calls = [];
  // apiOnly：老板 App 那边其它请求已由 mountRoutes 管，这里只接 /flight-status
  await target.route(apiOnly ? API + '**' : '**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (u.startsWith('https://lh3.googleusercontent.com/')) return r.fulfill({ status: 200, contentType: 'image/png', body: PNG });
    if (u.startsWith(API)) {
      const f = new globalThis.URL(u).searchParams.get('f') || '';
      calls.push(f.split(',').filter(Boolean));
      const h = { 'access-control-allow-origin': '*' };
      if (opts.status && opts.status !== 200) return r.fulfill({ status: opts.status, headers: h, body: 'boom' });
      const flights = f.split(',').filter(Boolean).map(k => {
        const rec = opts.flights[k];
        if (rec) return rec;
        const [no, date] = k.split('@');
        return { no, date, tracked: false };
      });
      return r.fulfill({ status: 200, headers: h, contentType: 'application/json',
        body: JSON.stringify({ flights, generated_at: '2026-11-14T03:41:00Z' }) });
    }
    return r.abort('failed');
  });
  return calls;
}
async function openBook(ctx, url, now, opts) {
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.clock.setFixedTime(new Date(now));
  const calls = await routeApi(page, opts);
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  // 等第一轮抓完（每个框都画过一次）
  await until(() => page.evaluate(() =>
    [...document.querySelectorAll('.flive')].every(b => b.getAttribute('data-fl-painted'))),
    { what: '状态框画完' });
  await page.waitForTimeout(150);
  return { page, errs, calls };
}
const box = (page, no) => page.locator(`.flive[data-flight="${no}"]`);
async function info(page, no) {
  return page.evaluate(n => {
    const b = document.querySelector(`.flive[data-flight="${n}"]`);
    if (!b) return null;
    const st = b.querySelector('.fl-st');
    const s = b.querySelector('.fl-was s');
    return {
      hidden: b.hidden || getComputedStyle(b).display === 'none',
      cls: b.className, text: b.innerText.replace(/\s+/g, ' ').trim(),
      color: st ? getComputedStyle(st).color : null,
      struck: s ? s.textContent.trim() : null,
      strikeStyle: s ? getComputedStyle(s).textDecorationLine : null,
    };
  }, no);
}

/* ============ 0. 三处 JS 一字不差 ============ */
{
  console.log('\n【0】四处 FLIGHT-LIVE 段一字不差');
  const grab = p => {
    const s = fs.readFileSync(p, 'utf8');
    const a = s.indexOf('/* ===== FLIGHT-LIVE BEGIN'), b = s.indexOf('/* ===== FLIGHT-LIVE END ===== */');
    return a >= 0 && b > a ? s.slice(a, b) : null;
  };
  const sg = grab('sg-jkt-trip/singapore.html'), jk = grab('sg-jkt-trip/jakarta.html'), bs = grab('boss/index.html');
  const se = grab('seoul-trip/index.html');
  ok('★四处都有这一段', !!(sg && jk && bs && se), [!!sg, !!jk, !!bs, !!se]);
  ok('★新加坡＝雅加达', sg === jk, 'diff');
  ok('★新加坡＝老板 App', sg === bs, 'diff');
  ok('★首尔＝老板 App', se === bs, 'diff');
  ok('★槟城新年＝老板 App', grab('penang-cny-trip/index.html') === bs, 'diff');
}

/* ============ 8. 版面：没有 FlightAware、每张机票卡一个状态框 ============ */
for (const [name, url, nos] of [['新加坡', SG, ['SQ153', 'SQ133', 'SQ958']], ['雅加达', JKT, ['SQ958', 'SQ957', 'SQ138', 'SQ158']],
  ['首尔', SEOUL, ['CX608', 'CX426', 'CX417', 'CX605']], ['槟城新年', CNY, ['SQ155', 'SQ142', 'SQ131', 'SQ156', 'SQ131', 'SQ156']]]) {
  const ctx = await bookCtx();
  const { page } = await openBook(ctx, url, '2026-11-01T00:00:00Z', { flights: {} });
  console.log(`\n【8】${name}：版面`);
  const layout = await page.evaluate(() => ({
    fa: document.querySelectorAll('a[href*="flightaware" i]').length,
    track: document.querySelectorAll('.track, a.track').length,
    faText: /flightaware/i.test(document.documentElement.outerHTML),
    cards: [...document.querySelectorAll('.bpass')].map(c => {
      // 首尔手册的登机牌可翻面（2026-12-22）：状态框在正面 .bp-front 里，紧接 .route、后面是翻面提示 .bp-flip-cta（.perf 随座位移到背面）
      const fl = c.querySelector('.flive'), par = fl ? fl.parentElement : c;
      const kids = [...par.children].map(k => k.className.split(' ')[0]);
      const i = fl ? [...par.children].indexOf(fl) : -1;
      return { n: c.querySelectorAll('.flive').length, before: kids[i - 1], after: kids[i + 1],
        no: c.querySelector('.flive') && c.querySelector('.flive').dataset.flight,
        airline: (c.querySelector('.airline') || {}).textContent, emptyLinks: c.querySelectorAll('.links:empty').length };
    }),
  }));
  ok(`★${name}：没有 FlightAware 链接`, layout.fa === 0 && !layout.faText, layout.fa);
  ok(`★${name}：没有追踪按钮`, layout.track === 0, layout.track);
  ok(`★${name}：每张机票卡恰好一个状态框`, layout.cards.length === nos.length && layout.cards.every(c => c.n === 1), layout.cards);
  ok(`★${name}：状态框夹在 .route 与 .perf 之间`, layout.cards.every(c => c.before === 'route' && (c.after === 'perf' || (/首尔|槟城新年/.test(name) && c.after === 'bp-flip-cta'))), layout.cards);
  ok(`★${name}：航班号从卡片读（data-flight 对得上 .airline）`,
    layout.cards.every(c => c.airline.replace(/\s|^SQ(?=SQ)/g, '').endsWith(c.no)) && layout.cards.map(c => c.no).join() === nos.join(), layout.cards.map(c => [c.no, c.airline]));
  ok(`★${name}：没有留下空的 .links`, layout.cards.every(c => c.emptyLinks === 0), layout.cards);
  await ctx.close();
}

/* ============ 8b. 槟城新年（2026-12-31）：翻面登机牌＋「今天」都有状态框，时刻照槟城当地 ============ */
{
  const ctx = await bookCtx();
  const { page, errs } = await openBook(ctx, CNY, '2027-02-15T01:00:00Z', { flights: { 'SQ131@2027-02-15': base('SQ131', '2027-02-15', {
    state: 'delayed', status: 'Delayed', delay_min: 25, sched_dep: '2027-02-15T10:05:00+08:00', est_dep: '2027-02-15T10:30:00+08:00',
    sched_arr: '2027-02-15T11:35:00+08:00', est_arr: '2027-02-15T12:00:00+08:00', last_polled: '2027-02-15T00:55:00Z', window_start: '2027-02-13T10:05:00+08:00' }) } });
  console.log('\n【8b】槟城新年：状态框');
  const r = await page.evaluate(async () => { await new Promise(f => setTimeout(f, 600)); const t = q => { const e = document.querySelector(q); return e && !e.hidden ? e.textContent : ''; };
    return { n: [...document.querySelectorAll('.bpass')].map(c => c.querySelectorAll('.bp-front .flive').length).join(), card: t('#bp-sq131-0215 .flive'), other: t('#bp-sq131-0209 .flive'), today: t('#tdBox .flive[data-flight="SQ131"]') }; });
  ok('★槟城新年：6 张机票正面各一个状态框', r.n === '1,1,1,1,1,1', r.n);
  ok('★槟城新年：2/15 延误显示 10:30（槟城当地）', /10:30/.test(r.card), r.card);
  ok('★槟城新年：2/9 同班号的机票不会跟着写延误', !r.other, r.other);
  ok('★槟城新年：「今天」也显示同一笔延误', /10:30/.test(r.today), r.today);
  ok('★槟城新年：没有 JS 错误', errs.length === 0, errs);
  await ctx.close();
}

/* ============ 1–4、7、已落地不再抓：新加坡 ============ */
{
  const ctx = await bookCtx();
  // 11/14 11:00 新加坡时间（＝洛杉矶 11/13 19:00）
  const { page, errs, calls } = await openBook(ctx, SG, '2026-11-14T03:00:00Z',
    { flights: { 'SQ958@2026-11-14': SQ958_LATE, 'SQ153@2026-11-11': SQ153_LANDED, 'SQ133@2026-11-11': SQ133_CXL } });
  console.log('\n【2】新加坡 SQ958 延误 25 分钟（+08:00）');
  const d = await info(page, 'SQ958');
  ok('★看得见', d && !d.hidden, d);
  ok('★琥珀色', d && d.color === AMBER && /fl-late/.test(d.cls), d && d.color);
  ok('★写「延误 25 分钟」', /延误 25 分钟/.test(d.text), d.text);
  ok('★预计起飞按新加坡当地 12:55（不是浏览器时区）', /预计起飞 12:55/.test(d.text), d.text);
  ok('★原定 12:30 划线', d.struck === '12:30' && /line-through/.test(d.strikeStyle), [d.struck, d.strikeStyle]);
  ok('★航站楼 T2、登机口 F53', /航站楼 T2/.test(d.text) && /登机口 F53/.test(d.text), d.text);
  ok('★更新时间按出发机场时区：11:40 更新', /11:40 更新/.test(d.text), d.text);
  ok('★有 LIVE · 实时状态 标头', /LIVE · 实时状态/.test(d.text), d.text);
  ok('★一次请求带上整页三个航班', calls.length === 1 && calls[0].length === 3, calls);

  console.log('\n【3】取消');
  const c = await info(page, 'SQ133');
  ok('★红色、写「已取消」', c && !c.hidden && c.color === RED && /已取消/.test(c.text), c);
  ok('★取消了就不印登机口', !/登机口/.test(c.text), c.text);

  console.log('\n【4】已落地');
  const l = await info(page, 'SQ153');
  ok('★蓝色、写「已落地 12:46」', l && !l.hidden && l.color === BLUE && /已落地 12:46/.test(l.text), l);

  console.log('\n【双语】切英文');
  await page.evaluate(() => toggleLang());
  const de = await info(page, 'SQ958');
  ok('★英文：Delayed 25 min · Est. departure 12:55 · Gate F53 · Updated 11:40',
    /Delayed 25 min/.test(de.text) && /Est\. departure 12:55/.test(de.text) && /Gate F53/.test(de.text) && /Updated 11:40/.test(de.text) && !/延误/.test(de.text), de.text);
  await page.evaluate(() => toggleLang());

  console.log('\n【回到前台】visibilitychange 会重抓');
  const before = calls.length;
  await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await until(() => calls.length > before, { what: '回前台重抓' });
  ok('★回到前台重抓了一次', calls.length === before + 1, calls.length - before);
  await page.waitForTimeout(150);

  console.log('\n【7】接口失败但有缓存 → 显示上次的状态并标离线');
  await page.close();
  const r = await openBook(ctx, SG, '2026-11-14T03:00:00Z', { status: 500, flights: {} });
  const o = await info(r.page, 'SQ958');
  ok('★还看得见（缓存）', o && !o.hidden && /延误 25 分钟/.test(o.text), o);
  ok('★标「上次更新 11:40（离线）」', /上次更新 11:40（离线）/.test(o.text), o.text);
  ok('★没有 JS 错误', r.errs.length === 0, r.errs);

  console.log('\n【已落地超过 6 小时】不再抓');
  ok('★SQ153（11/11 落地，现在 11/14）不在请求里', r.calls.length >= 1 && r.calls.every(k => !k.includes('SQ153@2026-11-11')), r.calls);
  const l2 = await info(r.page, 'SQ153');
  ok('★照样显示缓存里的「已落地」，不标离线', l2 && !l2.hidden && /已落地 12:46/.test(l2.text) && !/离线/.test(l2.text), l2);
  ok('无 JS 报错（第一轮）', errs.length === 0, errs);
  await ctx.close();
}

/* ============ 1、2（+07:00）、已起飞：雅加达 ============ */
{
  const ctx = await bookCtx();
  // 11/16 09:00 雅加达时间
  const { page, errs } = await openBook(ctx, JKT, '2026-11-16T02:00:00Z',
    { flights: { 'SQ957@2026-11-16': SQ957_ONTIME, 'SQ958@2026-11-14': SQ958_DEPARTED } });
  console.log('\n【1】雅加达 SQ957 准点（+07:00）');
  const g = await info(page, 'SQ957');
  ok('★绿色、写「准点」', g && !g.hidden && g.color === GREEN && /准点/.test(g.text), g);
  ok('★预计起飞按雅加达当地 11:10', /预计起飞 11:10/.test(g.text), g.text);
  ok('★准点不印「原定」', !/原定/.test(g.text), g.text);
  ok('★登机口 null → 「登机口 未公布」', /登机口 未公布/.test(g.text), g.text);
  ok('★更新时间按雅加达：08:55 更新', /08:55 更新/.test(g.text), g.text);
  console.log('\n【已起飞】');
  const dp = await info(page, 'SQ958');
  ok('★蓝色、「实际起飞 12:41 · 预计到达 13:25」', dp && dp.color === BLUE && /实际起飞 12:41 · 预计到达 13:25/.test(dp.text), dp);
  console.log('\n【tracked:false 又没缓存】');
  const t = await info(page, 'SQ158');
  ok('★整框隐藏', t && t.hidden, t);
  ok('无 JS 报错', errs.length === 0, errs);

  console.log('\n【2】雅加达 SQ957 延误（delay_min 为 null，自己算）');
  await page.close();
  const r = await openBook(ctx, JKT, '2026-11-16T02:00:00Z', { flights: { 'SQ957@2026-11-16': SQ957_LATE } });
  const d = await info(r.page, 'SQ957');
  ok('★琥珀色、「延误 40 分钟」', d && d.color === AMBER && /延误 40 分钟/.test(d.text), d);
  ok('★预计起飞 11:50、原定 11:10 划线', /预计起飞 11:50/.test(d.text) && d.struck === '11:10', [d.text, d.struck]);
  await ctx.close();
}

/* ============ 首尔：四段横跨 +07:00／+08:00／+09:00（2026-11-22 加） ============ */
const CX608_LANDED = base('CX608', '2027-01-02', {
  state: 'landed', status: 'Arrived',
  sched_dep: '2027-01-02T11:45:00+07:00', act_dep: '2027-01-02T11:52:00+07:00',
  sched_arr: '2027-01-02T15:30:00+08:00', act_arr: '2027-01-02T15:22:00+08:00',
  terminal: '1', last_polled: '2027-01-02T07:30:00Z', window_start: '2026-12-31T04:45:00.000Z',
});
const CX426_DEPARTED = base('CX426', '2027-01-02', {
  state: 'departed', status: 'Departed',
  sched_dep: '2027-01-02T20:05:00+08:00', act_dep: '2027-01-02T20:11:00+08:00',
  sched_arr: '2027-01-03T00:40:00+09:00', est_arr: '2027-01-03T00:44:00+09:00',
  terminal: '1', gate: '23', last_polled: '2027-01-02T12:25:00Z', window_start: '2026-12-31T12:05:00.000Z',
});
const CX417_LATE = base('CX417', '2027-01-08', {
  state: 'delayed', status: 'Delayed', delay_min: 35,
  sched_dep: '2027-01-08T10:00:00+09:00', est_dep: '2027-01-08T10:35:00+09:00',
  sched_arr: '2027-01-08T13:15:00+08:00', est_arr: '2027-01-08T13:50:00+08:00',
  terminal: '1', gate: '47', last_polled: '2027-01-08T00:20:00Z', window_start: '2027-01-06T01:00:00.000Z',
});
const CX605_ONTIME = base('CX605', '2027-01-08', {
  state: 'scheduled', status: 'Expected',
  sched_dep: '2027-01-08T16:00:00+08:00', est_dep: '2027-01-08T16:00:00+08:00',
  sched_arr: '2027-01-08T17:45:00+07:00', terminal: '1', gate: null,
  last_polled: '2027-01-08T00:25:00Z', window_start: '2027-01-06T08:00:00.000Z',
});
{
  const ctx = await bookCtx();
  // 1/2 20:30 香港时间（＝洛杉矶 1/2 04:30）：CX608 落地 5 小时、CX426 刚起飞，回程两班还没到起飞前 48 小时
  const { page, errs, calls } = await openBook(ctx, SEOUL, '2027-01-02T12:30:00Z', { flights: {
    'CX608@2027-01-02': CX608_LANDED, 'CX426@2027-01-02': CX426_DEPARTED,
    'CX417@2027-01-08': CX417_LATE, 'CX605@2027-01-08': CX605_ONTIME } });
  console.log('\n【首尔·去程日】+08:00 落地、+09:00 跨午夜到达');
  ok('★一次请求带上整页四个航班', calls.length === 1 && calls[0].length === 4, calls);
  const l = await info(page, 'CX608');
  ok('★CX608 蓝色「已落地 15:22」（香港当地，不是浏览器时区）', l && !l.hidden && l.color === BLUE && /已落地 15:22/.test(l.text), l);
  const d = await info(page, 'CX426');
  ok('★CX426「实际起飞 20:11 · 预计到达 00:44」（起飞按香港、到达按首尔，跨过午夜）',
    d && !d.hidden && d.color === BLUE && /实际起飞 20:11 · 预计到达 00:44/.test(d.text), d);
  for (const no of ['CX417', 'CX605']) {
    const w = await info(page, no);
    ok(`★${no} 还没到起飞前 48 小时：淡色提示、不写准点／延误`,
      w && !w.hidden && /fl-wait/.test(w.cls) && /起飞前 2 天开始显示实时状态/.test(w.text) && !/准点|延误/.test(w.text), w);
  }
  ok('无 JS 报错（首尔去程日）', errs.length === 0, errs);
  await ctx.close();
}
{
  const ctx = await bookCtx();
  // 1/8 09:30 首尔时间：CX417 延误 35 分钟（+09:00 起飞）、CX605 准点（+08:00 起飞）
  const { page, errs } = await openBook(ctx, SEOUL, '2027-01-08T00:30:00Z', { flights: {
    'CX417@2027-01-08': CX417_LATE, 'CX605@2027-01-08': CX605_ONTIME } });
  console.log('\n【首尔·回程日】+09:00 延误、+08:00 准点');
  const d = await info(page, 'CX417');
  ok('★CX417 琥珀色「延误 35 分钟」', d && !d.hidden && d.color === AMBER && /延误 35 分钟/.test(d.text), d);
  ok('★预计起飞按首尔当地 10:35、原定 10:00 划线', /预计起飞 10:35/.test(d.text) && d.struck === '10:00', [d.text, d.struck]);
  ok('★航站楼 T1、登机口 47、更新时间按首尔 09:20', /航站楼 T1/.test(d.text) && /登机口 47/.test(d.text) && /09:20 更新/.test(d.text), d.text);
  const g = await info(page, 'CX605');
  ok('★CX605 绿色「准点」、预计起飞按香港当地 16:00', g && !g.hidden && g.color === GREEN && /准点/.test(g.text) && /预计起飞 16:00/.test(g.text), g);
  ok('★CX605 更新时间按香港 08:25、登机口未公布', /08:25 更新/.test(g.text) && /登机口 未公布/.test(g.text), g.text);
  for (const no of ['CX608', 'CX426']) {
    const t = await info(page, no);
    ok(`★${no}（接口回 tracked:false、又没缓存）整框隐藏`, t && t.hidden, t);
  }
  await page.evaluate(() => toggleLang());
  const de = await info(page, 'CX417');
  ok('★英文：Delayed 35 min · Est. departure 10:35 · Gate 47 · Updated 09:20',
    /Delayed 35 min/.test(de.text) && /Est\. departure 10:35/.test(de.text) && /Gate 47/.test(de.text) && /Updated 09:20/.test(de.text) && !/延误/.test(de.text), de.text);
  ok('无 JS 报错（首尔回程日）', errs.length === 0, errs);
  await ctx.close();
}

/* ============ 首尔「今天」航线图跟着实时状态走（2026-12-23 用户：「把实时状态接进航线图」） ============ */
{
  const F1 = x => base('CX608', '2027-01-02', { sched_dep: '2027-01-02T11:45:00+07:00', sched_arr: '2027-01-02T15:30:00+08:00', terminal: null, last_polled: null, window_start: '2026-12-31T04:45:00.000Z', ...x });
  const F2 = x => base('CX426', '2027-01-02', { sched_dep: '2027-01-02T20:05:00+08:00', sched_arr: '2027-01-03T00:40:00+09:00', window_start: '2026-12-31T12:05:00.000Z', ...x });
  const F4 = x => base('CX605', '2027-01-08', { sched_dep: '2027-01-08T16:00:00+08:00', sched_arr: '2027-01-08T17:45:00+07:00', window_start: '2027-01-06T08:00:00.000Z', ...x });
  const late1 = F1({ state: 'delayed', delay_min: 40, est_dep: '2027-01-02T12:25:00+07:00', gate: '12' });
  const hero = page => page.evaluate(() => { const t = s => [...document.querySelectorAll('#tdHero ' + s)].map(e => e.textContent).join('｜'); return { tag: t('.td-now .cn'), n: t('h3 .cn'), w: t('.td-when .cn'), t: t('.td-note .cn'), planes: document.querySelectorAll('#tdHero .td-plane').length, sky: t('svg text'), list: [...document.querySelectorAll('.td-line small .cn')].map(e => e.textContent).join('｜'), en: t('.td-now .en') + '/' + t('.td-when .en') + '/' + t('.td-note .en') }; });
  const CASES = [
    ['起飞前延误 40 分', '2027-01-02T04:00:00Z', 'Asia/Phnom_Penh', { 'CX608@2027-01-02': late1 }, h => h.tag === '延误 40 分钟' && /^12:25 起飞/.test(h.w) && /登机口 12；原定 11:45/.test(h.t) && !h.planes && /12:25 飞/.test(h.sky) && /16:10 到/.test(h.sky)],
    ['过了原定时间还没飞：飞机不准上路', '2027-01-02T05:10:00Z', 'Asia/Phnom_Penh', { 'CX608@2027-01-02': late1 }, h => h.tag === '延误 40 分钟' && !h.planes],
    ['已起飞、预计 16:05 到', '2027-01-02T07:00:00Z', 'Asia/Phnom_Penh', { 'CX608@2027-01-02': F1({ state: 'departed', act_dep: '2027-01-02T12:27:00+07:00', est_arr: '2027-01-02T16:05:00+08:00' }) }, h => h.tag === '飞行中' && /16:05 抵达香港/.test(h.w) && /原定 15:30 到/.test(h.t) && h.planes === 1 && /已起飞/.test(h.sky)],
    ['过了原定 15:30 还没落地：仍是飞行中', '2027-01-02T07:45:00Z', 'Asia/Hong_Kong', { 'CX608@2027-01-02': F1({ state: 'departed', act_dep: '2027-01-02T12:27:00+07:00', est_arr: '2027-01-02T16:05:00+08:00' }) }, h => h.tag === '飞行中' && h.planes === 1],
    ['早到：落地就换下一站', '2027-01-02T07:20:00Z', 'Asia/Hong_Kong', { 'CX608@2027-01-02': F1({ state: 'landed', act_dep: '2027-01-02T11:40:00+07:00', act_arr: '2027-01-02T15:12:00+08:00' }) }, h => h.n === '起飞去首尔' && /20:05/.test(h.w) && !h.planes && /已落地/.test(h.sky)],
    ['取消', '2027-01-02T03:00:00Z', 'Asia/Phnom_Penh', { 'CX608@2027-01-02': F1({ state: 'cancelled' }) }, h => h.n !== '飞往香港' && /已取消/.test(h.sky)],
    ['取消后过了原定时间：不说在飞', '2027-01-02T07:00:00Z', 'Asia/Phnom_Penh', { 'CX608@2027-01-02': F1({ state: 'cancelled' }) }, h => h.tag === '航班取消' && h.n === '起飞去香港' && !/抵达/.test(h.w) && /以旅行社通知为准/.test(h.t) && !h.planes],
    ['第二段取消：1/3 凌晨不报 03:45 到酒店', '2027-01-02T18:00:00Z', 'Asia/Seoul', { 'CX426@2027-01-02': F2({ state: 'cancelled' }) }, h => h.tag === '航班取消' && !/03:45|02:45/.test(h.w + h.list) && /以旅行社通知为准/.test(h.t + h.list)],
    ['回程赶不上下一班', '2027-01-08T04:00:00Z', 'Asia/Seoul', { 'CX417@2027-01-08': base('CX417', '2027-01-08', { state: 'departed', sched_dep: '2027-01-08T10:00:00+09:00', act_dep: '2027-01-08T13:00:00+09:00', sched_arr: '2027-01-08T13:15:00+08:00', est_arr: '2027-01-08T16:15:00+08:00', window_start: '2027-01-06T01:00:00.000Z' }) }, h => h.tag === '飞行中' && /赶不上下一班/.test(h.t)],
    ['回程落地后仍停在赶不上（下一班显示准点）', '2027-01-08T08:20:00Z', 'Asia/Hong_Kong', { 'CX417@2027-01-08': base('CX417', '2027-01-08', { state: 'landed', sched_dep: '2027-01-08T10:00:00+09:00', act_dep: '2027-01-08T13:00:00+09:00', sched_arr: '2027-01-08T13:15:00+08:00', act_arr: '2027-01-08T16:15:00+08:00', window_start: '2027-01-06T01:00:00.000Z' }), 'CX605@2027-01-08': F4({ state: 'departed', act_dep: '2027-01-08T16:00:00+08:00' }) }, h => h.tag === '赶不上这一班' && /以旅行社通知为准/.test(h.t) && !h.planes && !/17:45/.test(h.w)],
    ['去程落地后仍停在赶不上（下一班没资料）', '2027-01-02T12:50:00Z', 'Asia/Hong_Kong', { 'CX608@2027-01-02': F1({ state: 'landed', act_dep: '2027-01-02T17:00:00+07:00', act_arr: '2027-01-02T20:45:00+08:00' }) }, h => h.tag === '赶不上这一班' && h.n === '起飞去首尔' && !h.planes && /赶不上/.test(h.sky)],
    ['去程赶不上：1/3 凌晨不报到酒店', '2027-01-02T18:00:00Z', 'Asia/Hong_Kong', { 'CX608@2027-01-02': F1({ state: 'landed', act_dep: '2027-01-02T17:00:00+07:00', act_arr: '2027-01-02T20:45:00+08:00' }) }, h => h.tag === '赶不上这一班' && !/03:45|02:45/.test(h.w + h.list)],
    ['晚到 03:00：mart 往后顺延，不跳到 Galaxy', '2027-01-02T18:25:00Z', 'Asia/Seoul', { 'CX426@2027-01-02': F2({ state: 'landed', act_dep: '2027-01-02T22:25:00+08:00', act_arr: '2027-01-03T03:00:00+09:00' }) }, h => h.n === 'Hanaro Mart 良才店' && /约 05:05/.test(h.w)],
    ['晚到 03:00：06:00 时下一站是酒店、时间也顺延', '2027-01-02T21:00:00Z', 'Asia/Seoul', { 'CX426@2027-01-02': F2({ state: 'landed', act_dep: '2027-01-02T22:25:00+08:00', act_arr: '2027-01-03T03:00:00+09:00' }) }, h => h.n === '索菲特酒店' && /约 06:05/.test(h.w)],
    ['转机停多久按实际两班算', '2027-01-02T08:30:00Z', 'Asia/Hong_Kong', { 'CX608@2027-01-02': F1({ state: 'landed', act_dep: '2027-01-02T12:27:00+07:00', act_arr: '2027-01-02T16:05:00+08:00' }), 'CX426@2027-01-02': F2({ state: 'delayed', delay_min: 125, est_dep: '2027-01-02T22:10:00+08:00' }) }, h => h.n === '起飞去首尔' && h.tag === '延误 125 分钟' && /停 6 小时 5 分钟/.test(h.list) && /16:05 已落地/.test(h.list)],
    ['跨午夜延误：1/3 00:50 还在飞', '2027-01-02T15:50:00Z', 'Asia/Seoul', { 'CX426@2027-01-02': F2({ state: 'departed', act_dep: '2027-01-02T20:50:00+08:00', est_arr: '2027-01-03T01:20:00+09:00' }) }, h => /还有 30 分钟/.test(h.tag) && h.n === '抵达仁川 T1' && /^01:20/.test(h.w)],
    ['回程落地：旅程结束', '2027-01-08T10:35:00Z', 'Asia/Phnom_Penh', { 'CX605@2027-01-08': F4({ state: 'landed', act_dep: '2027-01-08T16:00:00+08:00', act_arr: '2027-01-08T17:30:00+07:00' }) }, h => h.tag === '旅程结束' && !h.planes],
    ['抓不到：照时刻表', '2027-01-02T07:00:00Z', 'Asia/Phnom_Penh', {}, h => h.tag === '飞行中' && /15:30 抵达香港/.test(h.w) && h.planes === 1 && !/准点|延误|已起飞/.test(h.sky)],
  ];
  for (const [name, now, tz, flights, good] of CASES) {
    const ctx = await browser.newContext({ locale: 'zh-CN', timezoneId: tz, viewport: { width: 390, height: 844 }, serviceWorkers: 'block' });
    const { page, errs } = await openBook(ctx, SEOUL, now, { flights });
    await page.waitForTimeout(300);
    const h = await hero(page);
    ok(`★首尔航线图·${name}`, good(h) && errs.length === 0, [h, errs]);
    await ctx.close();
  }
}

/* ============ 5. 还没到 window_start ============ */
{
  const ctx = await bookCtx();
  const { page, errs } = await openBook(ctx, SG, '2026-11-10T00:00:00Z', { flights: { 'SQ958@2026-11-14': SQ958_REAL } });
  console.log('\n【5】还没到起飞前 48 小时');
  const w = await info(page, 'SQ958');
  ok('★看得见、淡色提示', w && !w.hidden && /fl-wait/.test(w.cls), w);
  ok('★写「起飞前 2 天开始显示实时状态」', /起飞前 2 天开始显示实时状态/.test(w.text), w.text);
  ok('★不写准点／延误', !/准点|延误/.test(w.text), w.text);
  await page.evaluate(() => toggleLang());
  const we = await info(page, 'SQ958');
  ok('★英文同义', /Live status starts 2 days before departure/.test(we.text), we.text);
  ok('无 JS 报错', errs.length === 0, errs);
  await ctx.close();
}

/* ============ 真接口原样回应：过了 window_start ============ */
{
  const ctx = await bookCtx();
  // 11/13 08:00 新加坡时间：已过 window_start（11/12 12:30 SGT）
  const { page, errs } = await openBook(ctx, SG, '2026-11-13T00:00:00Z', { flights: { 'SQ958@2026-11-14': SQ958_REAL } });
  console.log('\n【真回应】时间无秒、terminal 纯数字、last_polled 为 null');
  const r = await info(page, 'SQ958');
  ok('★看得见、绿色「准点」', r && !r.hidden && r.color === GREEN && /准点/.test(r.text), r);
  ok('★「预计起飞 12:30」（无秒的时间也解析得了）', /预计起飞 12:30/.test(r.text), r.text);
  ok('★terminal "2" 显示成「航站楼 T2」', /航站楼 T2/.test(r.text) && !/TT2/.test(r.text), r.text);
  ok('★gate null →「登机口 未公布」', /登机口 未公布/.test(r.text), r.text);
  ok('★last_polled null → 不写「几点更新」', !/更新|离线/.test(r.text), r.text);
  ok('无 JS 报错', errs.length === 0, errs);
  await ctx.close();
}

/* ============ 6. 接口 500 且没缓存 ============ */
for (const [name, url] of [['新加坡', SG], ['雅加达', JKT], ['首尔', SEOUL]]) {
  const ctx = await bookCtx();
  const { page, errs } = await openBook(ctx, url, '2026-11-14T03:00:00Z', { status: 500, flights: {} });
  console.log(`\n【6】${name}：接口 500、没缓存`);
  const all = await page.evaluate(() => [...document.querySelectorAll('.flive')].map(b => ({ hidden: b.hidden || getComputedStyle(b).display === 'none', text: b.textContent })));
  ok(`★${name}：状态框全部隐藏`, all.length > 0 && all.every(b => b.hidden), all);
  const txt = await page.locator('#flights').innerText();
  ok(`★${name}：航班区块没有错误字样`, !/错误|失败|抓不到|error|failed|unavailable/i.test(txt), txt.slice(0, 200));
  ok(`★${name}：没有 JS 错误`, errs.length === 0, errs);
  await ctx.close();
}

/* ============ 9. 老板 App：viewer 也有状态框（admin 对照） ============ */
function bossTrips() {
  return [{
    id: 'trip-jkt', title: { zh: '雅加达 · 11月14–16日', en: 'Jakarta · 14–16 Nov' }, start: '2026-11-14', end: '2026-11-16',
    location: { zh: '雅加达', en: 'Jakarta' }, guideUrl: 'https://example.com/jkt', items: [
      { date: '2026-11-14', time: '12:30', title: { zh: 'SQ958 樟宜 → 雅加达', en: 'SQ958 Changi → Jakarta' }, note: { zh: '', en: '' }, mapUrl: '',
        flight: { no: 'SQ958', date: '2026-11-14', pax: [{ name: 'Tan Chin Hooi', seat: '14A' }], live: {
          from: 'SIN', to: 'CGK', status: 'scheduled', sched_dep: '2026-11-14 12:30+08:00', sched_arr: '2026-11-14 13:20+07:00' } } },
      { date: '2026-11-16', time: '11:10', title: { zh: 'SQ957 雅加达 → 樟宜', en: 'SQ957 Jakarta → Changi' }, note: { zh: '', en: '' }, mapUrl: '',
        flight: { no: 'SQ957', date: '2026-11-16', live: null } },
      // 旧胶囊对照组：SQ138 接口回 tracked:false（新框隐藏）、SQ139 还没到 window_start（新框只是提示）——两班的「未起飞」胶囊都必须还在
      { date: '2026-11-16', time: '15:20', title: { zh: 'SQ138 樟宜 → 槟城', en: 'SQ138' }, note: { zh: '', en: '' }, mapUrl: '',
        flight: { no: 'SQ138', date: '2026-11-16', live: { from: 'SIN', to: 'PEN', status: 'scheduled', sched_dep: '2026-11-16 15:20+08:00', sched_arr: '2026-11-16 16:55+08:00' } } },
      { date: '2026-11-16', time: '17:30', title: { zh: 'SQ139 樟宜 → 槟城', en: 'SQ139' }, note: { zh: '', en: '' }, mapUrl: '',
        flight: { no: 'SQ139', date: '2026-11-16', live: { from: 'SIN', to: 'PEN', status: 'scheduled', sched_dep: '2026-11-16 17:30+08:00', sched_arr: '2026-11-16 19:05+08:00' } } },
    ],
  }];
}
for (const role of ['viewer', 'admin']) {
  const ctx = await browser.newContext({ timezoneId: TZ, viewport: { width: 390, height: 900 } });
  await forceZh(ctx);
  await freezeClock(ctx, '2026-11-14');   // 11/14 12:00 UTC
  mountRoutes(ctx, { role, trips: bossTrips() });
  const calls = await routeApi(ctx, { flights: { 'SQ958@2026-11-14': SQ958_LATE, 'SQ957@2026-11-16': SQ957_ONTIME,
    'SQ139@2026-11-16': { ...SQ957_ONTIME, no: 'SQ139', window_start: '2026-11-15T09:30:00.000Z' } } }, true);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  await page.addInitScript(t => localStorage.setItem('bossApp_token', t), GOOD_TOKEN);
  await page.goto(BOSS_URL);
  await until(() => page.evaluate(() => !document.getElementById('app').classList.contains('app-hidden')), { what: 'App 加载完成' });
  console.log(`\n【9】老板 App（${role}）`);
  await until(() => page.evaluate(() => {
    const b = document.querySelector('#tab-today .flive[data-flight="SQ958"]');
    return !!b && !b.hidden;
  }), { what: `${role}：今天页的状态框画出来` });
  const t = await page.evaluate(() => {
    const b = document.querySelector('#tab-today .flive[data-flight="SQ958"]');
    return b && { hidden: b.hidden, text: b.innerText.replace(/\s+/g, ' '), color: getComputedStyle(b.querySelector('.fl-st') || b).color,
      role: typeof role !== 'undefined' ? role : null };
  });
  ok(`★${role}：今天页 SQ958 有状态框`, t && !t.hidden, t);
  ok(`★${role}：延误 25 分钟、琥珀色`, t && /延误 25 分钟/.test(t.text) && t.color === AMBER, t);
  ok(`★${role}：预计起飞 12:55（新加坡当地）、原定 12:30`, t && /预计起飞 12:55/.test(t.text) && /原定 12:30/.test(t.text), t && t.text);
  ok(`★${role}：身份确实是 ${role}`, t && t.role === role, t && t.role);
  // 新框有实时数据 → 旧的 feed 状态胶囊（「未起飞」）要收起；航班号／路线／时间／座位照留
  const pill = await page.evaluate(() => {
    const row = document.querySelector('#tab-today .flive[data-flight="SQ958"]').closest('.item-body');
    const p = row.querySelector('.flight-info .flight-status');
    return { exists: !!p, visible: !!p && getComputedStyle(p).display !== 'none' && p.offsetParent !== null,
      info: row.querySelector('.flight-info').innerText.replace(/\s+/g, ' ') };
  });
  ok(`★${role}：有实时数据时旧「未起飞」胶囊不可见`, pill.exists && !pill.visible, pill);
  ok(`★${role}：航班号／路线／起降时间／座位照留`, /SQ958/.test(pill.info) && /SIN → CGK/.test(pill.info) && /12:30/.test(pill.info) && /14A/.test(pill.info), pill.info);
  // 行程分页重画之后，框直接用手上的状态填，不再多打一次
  const n0 = calls.length;
  await gotoTab(page, 'trips');
  await page.locator('.trip-card-hd').first().click();
  await until(() => page.evaluate(() => {
    const b = document.querySelector('#tab-trips .flive[data-flight="SQ957"]');
    return !!b && !b.hidden;
  }), { what: `${role}：行程页 SQ957 状态框` });
  const t2 = await page.evaluate(() => {
    const b = document.querySelector('#tab-trips .flive[data-flight="SQ957"]');
    return b && { text: b.innerText.replace(/\s+/g, ' '), color: getComputedStyle(b.querySelector('.fl-st') || b).color };
  });
  ok(`★${role}：行程页 SQ957 准点、绿色、11:10（雅加达当地）`, t2 && /准点/.test(t2.text) && /11:10/.test(t2.text) && t2.color === GREEN, t2);
  ok(`★${role}：重画不会多打接口`, calls.length === n0, [n0, calls.length]);
  // 对照组：新框没数据（tracked:false 隐藏／还没到 window_start 只有提示）时，旧胶囊照常显示
  const ctl = await page.evaluate(() => ['SQ138', 'SQ139'].map(no => {
    const b = document.querySelector(`#tab-trips .flive[data-flight="${no}"]`);
    const p = b && b.closest('.item-body').querySelector('.flight-info .flight-status');
    return { no, boxHidden: !b || b.hidden, wait: !!b && b.classList.contains('fl-wait'),
      pillVisible: !!p && getComputedStyle(p).display !== 'none' && p.offsetParent !== null };
  }));
  ok(`★${role}：对照组 SQ138（tracked:false，新框隐藏）旧胶囊还在`, ctl[0].boxHidden && ctl[0].pillVisible, ctl[0]);
  ok(`★${role}：对照组 SQ139（还没到 window_start，只有提示）旧胶囊还在`, ctl[1].wait && ctl[1].pillVisible, ctl[1]);
  ok(`★${role}：状态框里没有任何按钮／输入框（只读）`,
    await page.locator('.flive button, .flive input, .flive select, .flive textarea, .flive a').count() === 0);
  ok(`${role}：无 JS 报错`, errs.length === 0, errs.slice(0, 3));
  await ctx.close();
}

await finish('航班实时状态');
