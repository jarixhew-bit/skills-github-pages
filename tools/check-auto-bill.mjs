/**
 * 记账 App「每月自动发账单」的自检（真浏览器跑，2027-01-01 建）。
 *
 * 跑法：python3 -m http.server 8899 & node tools/check-auto-bill.mjs
 *
 * 守两头：
 *  A. buildBossBillFor()：butler-bot 的 scripts/auto-bill/run.mjs 每月 1 号在无头浏览器里叫它出账单。
 *     App 自己从来不叫它，改坏了平常完全看不出来，要到下个月 1 号才炸——所以在这里守。
 *  B. 设置页的开通／关闭：登录凭证只在按「开通」时送、没登录不许送、同事版没有入口。
 */
import { chromium } from 'playwright';

const PORT = process.env.CHECK_PORT || 8899;
const BASE = `http://localhost:${PORT}/`;
const BOSS_API = 'https://butler-bot.jarixhew.workers.dev/boss';
let pass = 0; const fails = [];
const ok = (n, c, got) => { if (c) { pass++; console.log(`  ✅ ${n}`); } else { fails.push(n); console.log(`  ❌ ${n} — 实际: ${JSON.stringify(got)}`); } };
const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});

async function open(path, calls, reply) {
  const ctx = await browser.newContext({ viewport: { width: 375, height: 812 }, serviceWorkers: 'block' });
  await ctx.addInitScript(() => {
    window.html2canvas = async () => ({ width: 100, height: 100, toDataURL: () => 'data:image/jpeg;base64,ZmFrZQ==' });
    const P = function () { }; P.prototype = { internal: { pageSize: { getWidth: () => 210, getHeight: () => 297 } } };
    for (const k of ['addImage', 'addPage', 'setDrawColor', 'setLineWidth', 'rect', 'setFillColor', 'save']) P.prototype[k] = () => { };
    P.prototype.output = () => 'data:application/pdf;base64,ZmFrZXBkZg==';
    window.jspdf = { jsPDF: P };
  });
  await ctx.route('**/*', r => {
    const u = r.request().url();
    if (u.startsWith(BASE)) return r.continue();
    if (u === BOSS_API) {
      const b = JSON.parse(r.request().postData() || '{}'); calls.push(b);
      const [status, body] = reply(b);
      return r.fulfill({ status, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': '*' }, body: JSON.stringify(body) });
    }
    return r.abort();
  });
  const page = await ctx.newPage(); const errs = [];
  page.on('pageerror', e => errs.push(String(e))); page.on('dialog', d => d.accept());
  await page.goto(BASE + path, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => typeof data !== 'undefined' && data.accounts.length > 0);
  return { ctx, page, errs };
}

console.log('\n【A】机器人叫的 buildBossBillFor');
{
  const calls = []; const { ctx, page, errs } = await open('expense-tracker.html', calls, () => [200, { status: 'ok' }]);
  const r = await page.evaluate(async () => {
    const tx = (id, d, type, amount, acc, x) => ({ id, accountId: acc || 'B', date: d, type, amount, description: id, categoryId: 'cat_food', ...x });
    data.accounts.push({ id: 'B', name: 'Boss', currency: 'USD', color: '#111', createdAt: 1 });
    data.transactions = [tx('a', '2026-11-30', 'income', 1000), tx('b', '2026-12-01', 'expense', 120.5, 0, { attachmentId: 'p1' }),
      tx('c', '2026-12-31', 'expense', 33.33, 0, { attachmentId: 'p2' }), tx('d', '2027-01-01', 'expense', 999), tx('e', '2026-12-05', 'expense', 777, data.accounts[0].id)];
    // 故意让页面停在别的账户、别的月份、还勾着自订期间：机器人那份不许被这些影响
    data.currentAccountId = data.accounts[0].id; state.anYear = 2020; state.anMonth = 3;
    document.getElementById('stmt-range-on').checked = true;
    const c = document.createElement('canvas'); c.width = c.height = 8;
    const asked = [];
    const out = await buildBossBillFor('2026-12', 'B', async id => { asked.push(id); return id === 'p1' ? c.toDataURL('image/jpeg') : null; });
    return { out, asked };
  });
  const p = r.out.payload;
  ok('★月份、账户、种类对', p.period === '2026-12' && p.account === 'Boss' && p.kind === 'month', p);
  ok('★金额只算这个账户这个月', Math.abs(p.summary.expense - 153.83) < 1e-9 && p.summary.count === 2 && Math.abs(p.summary.closing - 846.17) < 1e-9 && p.summary.currency === 'USD', p.summary);
  ok('标题双语', p.title.zh === '2026年12月 Boss 账单' && p.title.en === 'December 2026 · Boss', p.title);
  ok('PDF 内容不带 data: 前缀', p.contentBase64 === 'ZmFrZXBkZg==', p.contentBase64);
  ok('★收据向外要、拿不到的列进 missing', r.asked.join() === 'p1,p2' && r.out.missing.join() === 'c', r);
  ok('它自己不上传（传不传由机器人决定）', calls.length === 0, calls);
  ok('无 JS 报错', errs.length === 0, errs);
  await ctx.close();
}

console.log('\n【B】设置页');
{
  const calls = []; let on = false;
  const st = () => ({ status: 'ok', enabled: on, accountName: on ? 'Boss' : '', bossWa: '', lastRun: null, next: on ? { date: '2027-02-01', month: '2027-01' } : null });
  const { ctx, page, errs } = await open('expense-tracker.html', calls, b => {
    if (b.action === 'autoBillEnable') { on = true; return [200, { ...st(), testStarted: true }]; }
    if (b.action === 'autoBillDisable') on = false;
    return [200, st()];
  });
  // 内建的 acc_boss 改了名：要认名字叫 Boss 的那个，不是认 id
  await page.evaluate(() => { const d = data.accounts.find(a => a.id === 'acc_boss'); if (d) d.name = '旧账户';
    data.accounts.push({ id: 'B', name: 'Boss', currency: 'USD', color: '#111', createdAt: 1 }); });
  await page.click('#nav-settings');
  await page.click('#autobill-row');
  await page.waitForFunction(() => document.getElementById('autobill-msg')?.textContent.includes('公司报账密钥'));
  ok('没填公司密钥：讲清楚，不打网络', calls.length === 0, calls);
  await page.evaluate(() => localStorage.setItem('expenseTracker_companyToken', 'KEY'));
  await page.click('#autobill-row'); await page.click('#autobill-row');
  await page.waitForSelector('#autobill-acc');
  const picked = await page.$eval('#autobill-acc', e => e.value);
  ok('预设选中名字叫 Boss 的账户', picked === 'B', picked);
  const btn = page.locator('#autobill-box button', { hasText: '开通' });
  await btn.click();
  ok('★没登录云同步：不送、讲怎么办', !calls.some(c => c.action === 'autoBillEnable') && (await page.textContent('#autobill-msg')).includes('登录云同步'));
  await page.evaluate(() => { currentUser = { uid: 'u', refreshToken: 'RT' }; });
  ok('★按开通之前，凭证从没送出去过', !JSON.stringify(calls).includes('RT'), calls);
  await page.fill('#autobill-wa', '855 12 345 678');
  await btn.click();
  await page.waitForFunction(() => document.getElementById('autobill-msg')?.textContent.includes('试跑'));
  const en = calls.find(c => c.action === 'autoBillEnable');
  ok('开通送出凭证、账户、号码', en.refreshToken === 'RT' && en.accountId === 'B' && en.accountName === 'Boss' && en.bossWa === '855 12 345 678', en);
  ok('显示下次哪天发哪个月', (await page.textContent('#autobill-box')).includes('2027-02-01 09:00 发 2027-01'));
  ok('375px 不横向溢出', await page.evaluate(() => { const e = document.getElementById('autobill-box'); return e.scrollWidth <= e.clientWidth; }));
  if (process.env.SHOT) await page.locator('#autobill-row').locator('..').screenshot({ path: process.env.SHOT });
  await page.locator('#autobill-box button', { hasText: '关闭' }).click();
  await page.waitForSelector('#autobill-acc');
  ok('关闭之后回到没开通的样子', calls.some(c => c.action === 'autoBillDisable'));
  if (process.env.SHOT) await page.locator('#autobill-row').locator('..').screenshot({ path: process.env.SHOT.replace('.png', '-off.png') });
  ok('无 JS 报错', errs.length === 0, errs);
  await ctx.close();
}

console.log('\n【C】同事版没有这个入口');
{
  const { ctx, page } = await open('staff/index.html', [], () => [403, {}]);
  ok('★同事版页面里找不到', await page.$('#autobill-row') === null && await page.$('#autobill-box') === null);
  await ctx.close();
}

await browser.close();
console.log(`\n${pass} 通过，${fails.length} 失败`);
if (fails.length) process.exit(1);
