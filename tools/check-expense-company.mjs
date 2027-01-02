/**
 * expense-tracker.html 公司报账功能的自检（真浏览器跑）。
 *
 * 跑法：
 *   npm i playwright && npx playwright install chromium   （首次）
 *   python3 -m http.server 8899 &
 *   node tools/check-expense-company.mjs
 * CI：.github/workflows/expense-company-check.yml，改到 expense-tracker.html 就跑。
 *
 * 为什么要用真浏览器而不是读代码判断：这里管的是钱。送去公司账本的金额、币种、
 * 算谁头上，错一个就是账目对不上，光看代码"看起来对"不算数（见 judgment.md 第 5 节）。
 *
 * 测试全程把 localhost 以外的网域全部断掉，等于把「酒店/商家白名单 WiFi」在本地复现：
 * 那种网络是这个 App 反复踩坑的场景（2026-07-24 图像引擎、2026-08-02 本地 OCR、
 * 2026-08-03 Firebase SDK，全是同一类），所以基线就设成最恶劣的网络。
 */
import { chromium } from 'playwright';
import fs from 'node:fs';

const PORT = process.env.CHECK_PORT || 8899;
const URL = `http://localhost:${PORT}/expense-tracker.html`;
const BUTLER = 'https://butler-bot.jarixhew.workers.dev/company-expense';

let pass = 0; const fails = [];
/**
 * 等条件成立，而不是死等固定时间（2026-08-11 提速改造）。
 * 原本整份自检有 84 秒是纯粹在 waitForTimeout 里睡觉，其中大半是
 * 「送出一笔之后等 1.5 秒」——实际上零点几秒就到了。
 * 注意：断言「某件事没有发生」的地方不能用它（等一件不会发生的事只能真的等），
 * 那些 waitForTimeout 都留着，并在原地注明理由。
 */
async function until(fn, { timeout = 6000, interval = 20, what = '条件' } = {}) {
  const t0 = Date.now();
  for (;;) {
    if (await fn()) return;
    if (Date.now() - t0 > timeout) throw new Error(`等不到「${what}」（超时 ${timeout}ms）`);
    await new Promise(r => setTimeout(r, interval));
  }
}

/**
 * 「让 App 把服务端回应写回本机记录」不能用固定 waitForTimeout(120) 赌——
 * 2026-08-28 用真实数据抓到根因：check-all.py 并发 6，这台沙盒只有 4 核，
 * 7 个 chromium 同时跑时 company 这份自检稳定复现失败（5 次里 2 次红，
 * 都红在这类「送出后立刻读本机状态」的断言）。120ms 是「机器不忙」时的
 * 经验值，机器忙的时候 JS 事件循环被抢占，这段回写可能要几百 ms 才跑到，
 * 断言读早了就看到半成品状态。改成轮询实际写回的条件（复用 until()，
 * 6 秒超时）——机器快就几十 ms 通过，机器慢就多等一会，不假设固定时长。
 */
async function untilWriteback(page, evalFn, what) {
  await until(() => page.evaluate(evalFn), { what: what || '服务端回应写回本机记录' });
}

/** fill() 之后确认值真的留在框里——页面可能在两次操作之间重渲染把输入清掉
 *  （2026-08-29：check-all 并行跑时「描述作为备注送出」偶发假红，单独跑就过）。
 *  值没留住就补填一次，再等它稳定；等条件而不是等固定时长。 */
async function fillStable(page, sel, val) {
  await page.fill(sel, val);
  try {
    await until(async () => (await page.inputValue(sel)) === val,
      { timeout: 2000, what: `${sel} 的值稳定在「${val}」` });
  } catch (e) {
    await page.fill(sel, val);
    await until(async () => (await page.inputValue(sel)) === val,
      { what: `${sel} 补填后的值稳定在「${val}」` });
  }
}

const ok = (n, c, got) => {
  if (c) { pass++; console.log(`  ✅ ${n}`); }
  else { fails.push(n); console.log(`  ❌ ${n} — 实际: ${JSON.stringify(got)}`); }
};

// CHROMIUM_PATH 是给「浏览器装在别处」的环境用的（例如本仓库的沙盒把 chromium
// 预装在 /opt/pw-browsers/chromium）。CI 里用 npx playwright install 装的话不用设。
const launchOpts = process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {};
const browser = await chromium.launch(launchOpts);

// ---------- 场景一：外部网域全挡（酒店 WiFi） ----------
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  let posted = []; let butlerMode = 'ok';
  // edit（就地改）单独记一份：验「有没有重复记账」要看的是**有没有再来一次 add**，
  // 不能把 edit 也算进去（2026-08-13 加 edit 时分出来的）
  let edited = [];
  const todayStr = new Date().toISOString().slice(0,10);
  const serverBook = []; let recSeq = 0;   // 假的公司账本，用来验证删除真的删到了远端
  // 假的备用金：跟真服务端同一个形状——事件流 + 余额现算（绝不存一个「当前余额」字段）
  const pettyEvents = [];
  const pettyCalls = { add: 0 };
  // 假的待claim：同样是事件流 + 现算总数，不存一个「当前总数」的字段
  const claimEvents = [];
  const claimTotal = () => Math.round(claimEvents.reduce((t,e)=>t+e.amountUsd,0)*100)/100;
  const pettyRows = () => ['Seryi','Kuang','Yang'].map(person => {
    let openIdx = -1;
    pettyEvents.forEach((e,i)=>{ if(e.person===person && e.type==='open') openIdx = i; });
    if (openIdx === -1) return { person, status:'unset', balance:null, topups:[], spent:0 };
    const open = pettyEvents[openIdx];
    const after = pettyEvents.filter((e,i)=> e.person===person && e.type!=='open' && i>openIdx);
    const added = after.reduce((t,e)=>t+e.amountUsd, 0);
    const r2 = n => Math.round(n*100)/100;
    return { person, status:'ok', opened:r2(open.amountUsd), openedDate:open.date,
             spent:0, balance:r2(open.amountUsd + added),
             topups: after.slice().reverse().map(e=>({ date:e.date, amountUsd:r2(e.amountUsd), type:e.type })) };
  });
  await ctx.route('**/*', async route => {
    const u = route.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return route.continue();
    if (u.startsWith(BUTLER)) {
      if (butlerMode === 'offline') return route.abort('failed');
      const h = { 'Access-Control-Allow-Origin': '*' };
      if (route.request().method() === 'GET')
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({
            categories:['Bank','Beverage','Car Wash','Dinner','Driver Meal','Home Internet','Lunch','Meal Subscription','Parking','Petrol','Postage','Store'],
            plateCategories:['Car Wash','Driver Meal','Parking','Petrol'],
            // 括号里填什么由服务端说了算：车牌那几类不给（App 按默认的车牌处理），
            // 司机餐给「司机名字」——这条就是这次要验的差别
            plateFields:{'Driver Meal':{what:'司机名字', whatEn:'Driver name', example:'Phal'}},
            // 正餐清单 + 「这一餐是老板的」该送什么原文（butler 的 BOSS_MEAL_RAW）。
            // 故意只给 Lunch/Dinner：清单是服务端说了算，App 不许自己补齐四餐。
            mealCategories:[{label:'Lunch', bossRaw:'老板午餐'}, {label:'Dinner', bossRaw:'老板晚餐'}],
            // 人员名册由服务端给（butler 的 config/people.json），App 的下拉框照它渲染
            people:[
              {code:'Boss', label:'Boss（老板自己）'},
              {code:'Seryi', label:'Seryi', ownMeals:['Breakfast','Lunch','Dinner']},
              {code:'Kuang', label:'Kuang', ownMeals:['Breakfast','Lunch']},
              {code:'Yang', label:'Yang', ownMeals:['Breakfast','Lunch','Dinner']},
            ],
          }) });
      const req = JSON.parse(route.request().postData() || '{}');
      // action:'ledger'（首屏那张「公司账本·今天」的卡）跟记账无关，
      // 别混进 posted——不然「送出 1 个请求」这类断言会被它污染（踩过）。
      // 备用金的三个 action 也不进 posted（跟 ledger 同理，别污染「送出几个请求」的断言）
      if (req.action === 'petty') {
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', scope:'owner', people: pettyRows(),
            lastEvent: pettyEvents.length ? pettyEvents[pettyEvents.length-1] : null }) });
      }
      if (req.action === 'pettyAdd') {
        pettyCalls.add++;
        // 真服务端会拒的，假的也要拒——不然 App 送了坏数据这边照单全收，测了个寂寞
        if (!['Seryi','Kuang','Yang'].includes(req.person) ||
            !['open','topup','adjust'].includes(req.type) || !Number.isFinite(Number(req.amount)) ||
            (req.type === 'topup' && Number(req.amount) < 0)) {
          return route.fulfill({ status:400, contentType:'application/json', headers:h,
            body: JSON.stringify({ status:'error', message:'假服务端拒绝了这笔备用金' }) });
        }
        const ev = { id:'pe'+pettyEvents.length, person:req.person, type:req.type,
                     amountUsd:Number(req.amount), date:todayStr, at:new Date().toISOString(), note:null };
        pettyEvents.push(ev);
        const row = pettyRows().find(r=>r.person===req.person);
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', event:ev, balance:row }) });
      }
      if (req.action === 'pettyUndo') {
        if (!pettyEvents.length) return route.fulfill({ status:400, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'error', message:'没得撤销' }) });
        const removed = pettyEvents.pop();
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', removed, people: pettyRows() }) });
      }
      if (req.action === 'pendingClaim') {
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', total: claimTotal(),
            history: claimEvents.slice().reverse().slice(0,20),
            lastEvent: claimEvents.length ? claimEvents[claimEvents.length-1] : null }) });
      }
      if (req.action === 'pendingClaimAdjust') {
        // 真服务端拒 0 和非数字，假的也要拒
        if (!Number.isFinite(Number(req.amount)) || Number(req.amount) === 0) {
          return route.fulfill({ status:400, contentType:'application/json', headers:h,
            body: JSON.stringify({ status:'error', message:'假服务端拒绝了这笔待claim' }) });
        }
        const ev = { id:'pc'+claimEvents.length, amountUsd:Number(req.amount),
                     note:req.note||null, date:todayStr, at:new Date().toISOString() };
        claimEvents.push(ev);
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', event:ev, total: claimTotal() }) });
      }
      if (req.action === 'pendingClaimUndo') {
        if (!claimEvents.length) return route.fulfill({ status:400, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'error', message:'没得撤销' }) });
        const removed = claimEvents.pop();
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', removed, total: claimTotal() }) });
      }
      if (req.action === 'ledger') {
        const days = new Map();
        for (const r of serverBook) {
          const d = r.date || todayStr;
          if (!days.has(d)) days.set(d, []);
          days.get(d).push({ id:r.id, date:d, categoryEn:r.categoryEn || 'Store', billNo:String(r.refTag || 1),
            side: r.person === 'Boss' ? 'boss' : 'assist', person:r.person, reporter:r.reporter,
            amountUsd:Number(r.amountUsd) || 0, originalAmount:null, note:null, hasPhoto:true });
        }
        const mk = rows => Math.round(rows.reduce((s,x)=>s+x.amountUsd,0)*100)/100;
        const all = [...days.values()].flat();
        // 每天再按「谁记的」分块——真服务端从 2026-08-07 起就是这个形状
        // （companyExpenseLedgerForApp 的 byReporter），假的这边要跟着，
        // 不然测的是一个线上不存在的响应
        const grp = rows => {
          const m = new Map();
          for (const r of rows) { if (!m.has(r.reporter)) m.set(r.reporter, []); m.get(r.reporter).push(r); }
          return [...m.entries()].map(([name, rs]) =>
            ({ name, count:rs.length, total:mk(rs), missingPhoto:0, records:rs }));
        };
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', month: todayStr.slice(0,7), scope:'owner',
            days:[...days.entries()].sort((a,b)=>b[0].localeCompare(a[0]))
              .map(([date, rows])=>({ date, count:rows.length, total:mk(rows), missingPhoto:0,
                                      byReporter:grp(rows), records:rows })),
            count: all.length, total: mk(all), missingPhoto:0,
            byPerson:[], byReporter:[], orphan:0 }) });
      }
      posted.push(req);
      if (req.action === 'edit') edited.push(req);
      // 「找回本月记录」用的接口：回指定报账人这个月记过的那些（老板的钥匙可以指定谁）
      if (req.action === 'mine') {
        const who = req.reporter || 'Boss';
        const rows = serverBook.filter(r => r.reporter === who).map(r => ({
          id: r.id, date: todayStr, categoryEn: r.categoryEn || 'Store',
          billNo: r.refTag, side: r.person === 'Boss' ? 'boss' : 'assist',
          amountUsd: Number(r.amountUsd) || 0, note: null,
        }));
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', reporter: who, records: rows }) });
      }
      if (req.action === 'edit') {
        // 就地改，照 butler 的 companyExpenseEditFromApp：只换金额/类别/备注，
        // person 按新类别重算，id / refTag / reporter 一律不动。
        const i = serverBook.findIndex(r => r.id === req.recordId);
        if (i === -1) return route.fulfill({ status:400, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'not_found', message:'账本里没有这条' }) });
        const OWN = { Seryi:['breakfast','lunch','dinner'], Kuang:['breakfast','lunch'],
                      Yang:['breakfast','lunch','dinner'] };
        const c = String(req.categoryRaw || '').toLowerCase();
        const rep = serverBook[i].reporter;
        const isMine = !/老板|boss/i.test(c) && (OWN[rep] || []).includes(c);
        serverBook[i] = { ...serverBook[i], person: isMine ? rep : 'Boss',
                          amount: req.amount, amountUsd: Number(req.amount) || 0 };
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', record: serverBook[i] }) });
      }
      if (req.action === 'delete') {
        const i = serverBook.findIndex(r => r.id === req.recordId);
        if (i === -1) return route.fulfill({ status:400, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'not_found', message:'账本里没有这条' }) });
        const [removed] = serverBook.splice(i, 1);
        return route.fulfill({ status:200, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'ok', removed }) });
      }
      // 假服务端照 butler 的规则算 person 回传（真规则住在 butler，这里只是替身）：
      // 名册里各人的 ownMeals 算他自己，其余一律 Boss。
      const OWN_MEALS = { Seryi:['breakfast','lunch','dinner'], Kuang:['breakfast','lunch'],
                          Yang:['breakfast','lunch','dinner'] };
      const cat = String(req.items?.[0]?.categoryRaw || '').toLowerCase();
      const rep = req.reporter;
      // 原文带「老板」两字的一律 Boss（butler 的 forceBoss），即使是同事自己那几餐
      const mine = !/老板|boss/i.test(cat) && (OWN_MEALS[rep] || []).includes(cat);
      const person = mine ? rep : 'Boss';
      const id = 'rec' + (++recSeq);
      // 照 butler 的规则派号：一个月从 1 排到底，左右两张表分开排
      const table = person === 'Boss' ? 'boss' : 'assist';
      const refTag = req.items?.[0]?.refTag
        || String(serverBook.filter(r => r.table === table).length + 1);
      // reporter / amountUsd 也要存下来：账本清单按「谁记的」分块、每块带小计，
      // 不存的话拉回来的每一笔都是「没有名字、0 块钱」，分块那几条断言等于没测
      serverBook.push({ id, person, table, refTag, reporter: rep,
                        // categoryEn 存下来：action:'mine'（找回本月记录）要照原样回给 App
                        categoryEn: req.items?.[0]?.categoryRaw || 'Store',
                        amount: req.items?.[0]?.amount,
                        amountUsd: Number(req.items?.[0]?.amount) || 0 });
      return route.fulfill({ status:200, contentType:'application/json', headers:h,
        body: JSON.stringify({ status:'ok', records:[{id, person, refTag}], total:0 }) });
    }
    return route.abort('failed');
  });
  const errs = []; page.on('pageerror', e => errs.push(e.message));

  console.log('【1】所有外部网域被挡时，App 仍能完整启动');
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  // 这条锁住 2026-08-03 修的 bug：Firebase SDK 从 gstatic.com 加载，挡掉后原本
  // firebase.initializeApp() 会当场抛错，整个脚本停在第一行，App 完全打不开。
  ok('无 JS 报错（云同步连不上不能拖垮整个 App）', errs.length===0, errs.slice(0,3));
  ok('主界面渲染出来', await page.locator('.fab').isVisible());
  ok('退化成纯本地模式', await page.evaluate(()=>cloudAvailable===false));

  console.log('\n【1b】设置页要能看到版本号（排查「是不是旧版」时靠它）');
  await page.evaluate(()=>switchTab('settings'));
  await page.waitForTimeout(600);
  const buildText = await page.textContent('#app-build-info');
  ok('版本号显示出来了', /版本\s+\d{4}-\d{2}-\d{2}/.test(buildText||''), buildText);
  ok('跟代码里的常量一致',
     (buildText||'').includes(await page.evaluate(()=>APP_BUILD)), buildText);
  ok('强制更新按钮存在', await page.evaluate(()=>typeof forceReload==='function'));

  console.log('\n【2】公司账户的币种闸门（公司账本是美元记账）');
  await page.evaluate(()=>localStorage.setItem('expenseTracker_companyToken','test-token-123'));
  ok('非美元账户不准设成公司账户', await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.currency!=='USD'); if(!a) return true;
    toggleCompanyAccount(a.id); return !data.accounts.find(x=>x.id===a.id).isCompany;
  }));
  ok('美元账户可以设成公司账户', await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.currency==='USD');
    toggleCompanyAccount(a.id); data.currentAccountId = a.id; saveData();
    return !!data.accounts.find(x=>x.id===a.id).isCompany;
  }));

  console.log('\n【2b】账户卡片的余额：负数必须看得出是负的（普通个人账户）');
  // 2026-08-07 用户发现卡片把负余额显示成正数——大字用了 Math.abs()，负号被丢到
  // 下面那行小字的末尾（"HKD · 总结余 −"），后面还没跟东西，看起来像被截断了。
  // 钱的正负看错是最要命的一类显示错误。用非公司账户测——公司账户从 2026-08-09
  // 起不再显示这种本地加总的「结余」，见下面【2c】。
  await page.evaluate(()=>{
    const a = data.accounts.find(x=>!x.isCompany);
    data.transactions = data.transactions.filter(t=>t.accountId!==a.id);
    data.transactions.push({id:'neg1', accountId:a.id, type:'expense', amount:1234,
      categoryId:(data.categories[0]||{}).id, date:'2026-08-01', desc:'测试'});
    saveData(); switchTab('overview'); renderAccCards();
  });
  await page.waitForTimeout(400);
  const cardBal = await page.evaluate(()=>{
    const a = data.accounts.find(x=>!x.isCompany);
    const cards = [...document.querySelectorAll('.acc-card')];
    const c = cards.find(el=>(el.textContent||'').includes(a.name));
    return { bal: c.querySelector('.acc-card-bal').textContent.trim(),
             cur: c.querySelector('.acc-card-cur').textContent.trim() };
  });
  ok('负余额的大字带负号（不是显示成正数）', /^[-−]/.test(cardBal.bal), cardBal);
  ok('金额本身还是对的（1234.00）', cardBal.bal.includes('1234.00'), cardBal);
  // 负号不能孤零零挂在小字末尾——那是这次 bug 的具体形态
  ok('小字那行末尾没有孤立的负号', !/[-−]\s*$/.test(cardBal.cur), cardBal);
  await page.evaluate(()=>{
    data.transactions = data.transactions.filter(t=>t.id!=='neg1'); saveData();
  });

  console.log('\n【2c】公司账户卡片不能再显示本地加总的「结余」，改显示 Yang 的备用金余额');
  // 2026-08-09 用户发现公司账户卡片显示 -246.35——公司账户只记支出、本地历史加总
  // 只会一路往负的方向跑，跟真实情况毫无关系。用户接着说明：负责转钱给 Seryi/Kuang
  // 的是 Yang，「主要财务都是他在负责」，改成显示他的备用金余额（还没拉到就显示
  // 「点击查看」占位，不能显示任何自己算出来的数字）。
  await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.isCompany);
    data.transactions.push({id:'neg2', accountId:a.id, type:'expense', amount:246.35,
      categoryId:(data.categories[0]||{}).id, date:'2026-08-01', desc:'测试'});
    pettyState.data = null;
    saveData(); switchTab('overview'); renderAccCards();
  });
  await page.waitForTimeout(400);
  const companyCardEmpty = await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.isCompany);
    const cards = [...document.querySelectorAll('.acc-card')];
    const c = cards.find(el=>(el.textContent||'').includes(a.name));
    return { bal: c.querySelector('.acc-card-bal').textContent.trim(),
             cur: c.querySelector('.acc-card-cur').textContent.trim() };
  });
  ok('还没拉到服务端数据时，不显示任何自己算出来的数字', companyCardEmpty.bal === '点击查看', companyCardEmpty);
  ok('也不再是「总结余」这个说法', !companyCardEmpty.cur.includes('总结余'), companyCardEmpty);

  // Yang 有余额时：正常显示
  await page.evaluate(()=>{
    pettyState.data = [
      { person:'Seryi', status:'unset', balance:null, topups:[], spent:0 },
      { person:'Kuang', status:'unset', balance:null, topups:[], spent:0 },
      { person:'Yang', status:'ok', balance:88.8, opened:100, openedDate:'2026-08-01', topups:[], spent:11.2 },
    ];
    renderAccCards();
  });
  await page.waitForTimeout(200);
  let companyCardLoaded = await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.isCompany);
    const cards = [...document.querySelectorAll('.acc-card')];
    const c = cards.find(el=>(el.textContent||'').includes(a.name));
    return { bal: c.querySelector('.acc-card-bal').textContent.trim(),
             cur: c.querySelector('.acc-card-cur').textContent.trim() };
  });
  ok('显示的是 Yang 的备用金余额（88.80），不是本地加总', companyCardLoaded.bal.includes('88.80'), companyCardLoaded);
  ok('小字注明是 Yang 的备用金', companyCardLoaded.cur.includes('Yang'), companyCardLoaded);

  // Yang 垫了钱、余额是负数时：负号不能被 Math.abs() 弄丢（跟【2b】同一类 bug）
  await page.evaluate(()=>{
    pettyState.data[2] = { person:'Yang', status:'ok', balance:-52.25, opened:0, openedDate:'2026-08-01', topups:[], spent:52.25 };
    renderAccCards();
  });
  await page.waitForTimeout(200);
  companyCardLoaded = await page.evaluate(()=>{
    const a = data.accounts.find(x=>x.isCompany);
    const cards = [...document.querySelectorAll('.acc-card')];
    const c = cards.find(el=>(el.textContent||'').includes(a.name));
    return c.querySelector('.acc-card-bal').textContent.trim();
  });
  ok('Yang 垫钱时余额带负号，不是显示成正数', /^[-−]/.test(companyCardLoaded), companyCardLoaded);
  ok('负余额金额本身还是对的（52.25）', companyCardLoaded.includes('52.25'), companyCardLoaded);

  await page.evaluate(()=>{ pettyState.data = null; });
  await page.evaluate(()=>{
    data.transactions = data.transactions.filter(t=>t.id!=='neg2'); saveData();
    ledState.data = null; ledState.month = null;
  });

  console.log('\n【3】类别清单来自服务端，不是 App 里硬编的');
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  const cats = await page.evaluate(()=>getCompanyCats());
  ok('拿到服务端返回的类别（含用户教过的自定义类别）', cats.includes('Car Wash') && cats.includes('Postage'), cats);
  // 车牌类也要在清单里——只能回 Telegram 记的话，App 里公司账户的合计会少一块
  ok('含车牌类（Petrol / Car Wash）', cats.includes('Petrol') && cats.includes('Car Wash'), cats);
  ok('车牌类清单也是服务端给的，不是 App 判断的',
     JSON.stringify(await page.evaluate(()=>getCompanyPlateCats()))===JSON.stringify(['Car Wash','Driver Meal','Parking','Petrol']),
     await page.evaluate(()=>getCompanyPlateCats()));

  console.log('\n【4】记一笔公司账 —— 送出去的内容必须原样，不能在本地算');
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('公司字段显示', await page.locator('#tx-company-wrap').isVisible());
  ok('App 的类别宫格隐藏（避免看起来要选两次）', !(await page.locator('#tx-cat-wrap').isVisible()));
  // 描述会给公司看，标签必须说明白，别让用户以为只存在手机里
  ok('描述栏标签写明会进公司 Excel',
     (await page.textContent('#tx-desc-label')).includes('公司 Excel'),
     await page.textContent('#tx-desc-label'));
  ok('说明文字显示出来', await page.locator('#tx-desc-note').isVisible());
  // 「谁报的账」的选项由服务端名册渲染（butler 的 config/people.json）——App 里不写死
  // 人名，所以以后加人/改名只改 butler 一处。这里锁住「服务端说谁在册，下拉就有谁」。
  const repOpts = await page.$$eval('#tx-company-reporter option',
    els => els.map(e => ({ v: e.value, t: e.textContent })));
  // 2026-08-13 用户要求拿掉 Boss：主 App 的使用者是 Yang，以 Boss 身份报账会让他
  // 自己吃的正餐也被判成公司的（Boss 不在名册、没有 ownMeals），等于永远放弃
  // 「这一餐算谁的」这个区分。买给老板的餐改走那个开关，不靠报账人选 Boss。
  ok('下拉框只列名册里的人，不含 Boss',
     JSON.stringify(repOpts.map(o=>o.v))===JSON.stringify(['Seryi','Kuang','Yang']), repOpts);
  ok('预设是 Yang（主 App 的主要使用者）',
     await page.inputValue('#tx-company-reporter')==='Yang',
     await page.inputValue('#tx-company-reporter'));
  // 括号里标出各人哪几餐算自己，省得用户去记规则；Kuang 只有早/午，不能写成早/午/晚
  ok('Seryi 标注早/午/晚餐', repOpts[0].t.includes('自己的 早/午/晚餐进右表'), repOpts[0]);
  ok('Kuang 标注早/午餐（不是三餐）',
     repOpts[1].t.includes('自己的 早/午餐进右表') && !repOpts[1].t.includes('晚'), repOpts[1]);
  ok('清单里没有 Boss（买给老板的餐走「这一餐算谁的」那个开关）',
     !repOpts.some(o=>o.v==='Boss'), repOpts);

  await fillStable(page, '#tx-amount', '12.34');
  await fillStable(page, '#tx-desc', '跟客户午餐');
  await page.selectOption('#tx-company-category', 'Lunch');
  await page.selectOption('#tx-company-reporter', 'Seryi');
  await fillStable(page, '#tx-company-reftag', '7');
  // 送出前再确认一次这几格都还在——重渲染清空过就会在这里被逮到，而不是
  // 让断言在「note 是空的」上假红，看不出真因。
  await until(async () => (await page.inputValue('#tx-desc')) === '跟客户午餐'
    && (await page.inputValue('#tx-amount')) === '12.34',
    { what: '金额与描述在送出前都还在框里' });
  const _sent1 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent1, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => data.transactions[data.transactions.length-1]?.company?.status==='sent',
    '12.34 那笔写回 sent 状态');
  const p = posted[0] || {};
  ok('送出 1 个请求', posted.length===1, posted.length);
  ok('带了密钥', p.token==='test-token-123', p.token);
  ok('reporter 原样送出', p.reporter==='Seryi', p.reporter);
  ok('金额是用户填的原始值（换算交给 butler）', p.items?.[0]?.amount===12.34, p.items?.[0]);
  ok('币种原样送出', p.items?.[0]?.currency==='USD', p.items?.[0]?.currency);
  ok('类别原样送出', p.items?.[0]?.categoryRaw==='Lunch', p.items?.[0]?.categoryRaw);
  ok('收据编号原样送出', p.items?.[0]?.refTag==='7', p.items?.[0]?.refTag);
  // 描述要一并送去公司账本——它会显示在 Excel 的 DETAILS 后面
  ok('描述作为备注送出', p.items?.[0]?.note==='跟客户午餐', p.items?.[0]);
  ok('日期格式 YYYY-MM-DD', /^\d{4}-\d{2}-\d{2}$/.test(p.date||''), p.date);
  const tx = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('本机也留了一份并标记已送达', tx?.company?.status==='sent', tx?.company);
  ok('自动对应到 App 的类别（用户不用选两次）', tx?.categoryId==='cat_food', tx?.categoryId);
  // Seryi 的 Lunch → 算 Seryi 自己 → Excel 右边。App 只转述服务端算的结果，不自己算。
  ok('存下服务端算的 person（Seryi 的 Lunch → Seryi）', tx?.company?.person==='Seryi', tx?.company);

  console.log('\n【4d】单据号：留空由服务端派，App 只负责转述给用户');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '6.60');
  await page.selectOption('#tx-company-category', 'Dinner');
  // 原本这里选 Boss；Boss 已从清单拿掉（2026-08-13），改用 Kuang——他的 ownMeals
  // 只有早/午餐，选 Dinner 时服务端照样判成 Boss，这一组要验的行为没变
  await page.selectOption('#tx-company-reporter', 'Kuang');
  const _sent2 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent2, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => !!data.transactions.filter(t=>t.amount===6.6).pop()?.company?.refTag,
    '服务端派的单号写回本机');
  ok('留空时不往服务端塞编号', posted[0]?.items?.[0]?.refTag===null, posted[0]?.items?.[0]);
  const numbered = await page.evaluate(()=>data.transactions.filter(t=>t.amount===6.6).pop());
  ok('存下服务端派的单号', !!numbered?.company?.refTag, numbered?.company);
  // 提示只闪 2.2 秒，单号必须能在明细里长期看到，否则抄不到纸上就对不了账
  await page.evaluate(()=>switchTab('transactions'));
  await page.waitForTimeout(600);
  const listText = await page.textContent('#tx-list');
  ok('明细列表里能看到单据号', listText.includes(`📄${numbered.company.refTag}号`), listText?.slice(0,200));
  // 送达是异步的，回来后必须重画——否则入账成功了列表还标着「待送出」
  ok('入账成功后列表不再显示「待送出」', !listText.includes('待送出'), listText?.slice(0,200));
  // toast 不能超出手机屏幕（原本 white-space:nowrap 会直接跑出去）
  const toastFits = await page.evaluate(()=>{
    const el = document.getElementById('toast');
    el.style.whiteSpace='pre-line';
    el.textContent = '✅ 已入账 Boss（左表）\n📄 单据写 12 号';
    el.classList.add('show');
    const r = el.getBoundingClientRect();
    const ok_ = r.left >= 0 && r.right <= window.innerWidth;
    el.classList.remove('show');
    return {ok_, left:Math.round(r.left), right:Math.round(r.right), vw:window.innerWidth};
  });
  ok('长提示不会超出手机屏幕', toastFits.ok_, toastFits);
  ok('单号是服务端给的那个（App 不自己编）',
     numbered?.company?.refTag === serverBook.slice(-1)[0]?.refTag,
     [numbered?.company?.refTag, serverBook.slice(-1)[0]?.refTag]);

  console.log('\n【4a】收据编号只收 1~2 位数字（非数字会让整份月度 Excel 生成失败）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '10');
  await page.selectOption('#tx-company-category', 'Lunch');
  await page.evaluate(()=>{ document.getElementById('tx-company-reftag').value = 'A1'; });
  await page.evaluate(()=>saveTx());
  await page.waitForTimeout(1000);
  ok('非数字编号被挡下，什么都没送出', posted.length===0, posted);
  ok('这笔也没被存进本机（保存整个中止）',
     !(await page.evaluate(()=>data.transactions.some(t=>t.amount===10 && t.company))));
  await page.evaluate(()=>{ document.getElementById('tx-company-reftag').value = '12'; });
  const _sent3 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent3, { what: '这一笔送到服务端' });
  await page.waitForTimeout(120);   // 让 App 把服务端回应写回本机记录
  ok('改成合法编号后正常送出', posted.length===1, posted.length);
  ok('编号原样送到服务端', posted[0]?.items?.[0]?.refTag==='12', posted[0]?.items?.[0]);
  await page.evaluate(()=>closeModal('modal-add-tx'));

  console.log('\n【4c】车牌类项目：选了才出现车牌栏，没填不准送出');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('一般类别下车牌栏是藏着的', !(await page.locator('#tx-company-plate-wrap').isVisible()));
  await page.selectOption('#tx-company-category', 'Petrol');
  ok('选了汽油，车牌栏出现', await page.locator('#tx-company-plate-wrap').isVisible());
  await page.fill('#tx-amount', '60');
  await page.evaluate(()=>saveTx());
  await page.waitForTimeout(1000);
  ok('没填车牌不准送出', posted.length===0, posted);
  await page.fill('#tx-company-plate', 'ns6868');
  const _sent4 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent4, { what: '这一笔送到服务端' });
  await page.waitForTimeout(120);   // 让 App 把服务端回应写回本机记录
  ok('填了车牌就送得出去', posted.length===1, posted.length);
  ok('车牌转成大写送出', posted[0]?.items?.[0]?.plate==='NS6868', posted[0]?.items?.[0]);
  ok('类别原样送出（拼接交给 butler）', posted[0]?.items?.[0]?.categoryRaw==='Petrol', posted[0]?.items?.[0]);
  // 保存成功后弹窗会自动关闭，重开一个再验「换类别时车牌栏跟着收起」
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.selectOption('#tx-company-category', 'Petrol');
  ok('重开后选汽油，车牌栏还是会出现', await page.locator('#tx-company-plate-wrap').isVisible());
  await page.selectOption('#tx-company-category', 'Lunch');
  ok('换回一般类别，车牌栏收起来', !(await page.locator('#tx-company-plate-wrap').isVisible()));
  await page.evaluate(()=>closeModal('modal-add-tx'));

  console.log('\n【4d】司机餐：括号里填的是司机名字，不是车牌（2026-08-19 用户要求）');
  // 为什么单独验：这栏原本写死「车牌号」，规则一改就有两个静静出错的地方——
  // 提示还写车牌（同事照着填车牌，Excel 印出 DRIVER MEAL (2AH9988)），
  // 以及名字被车牌那套规则强制大写（Phal → PHAL）／被挡下来（车牌规则不收纯字母外的字）。
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.selectOption('#tx-company-category', 'Driver Meal');
  ok('选了司机餐，那一栏出现', await page.locator('#tx-company-plate-wrap').isVisible());
  ok('标题写的是「司机名字」不是「车牌号」',
     (await page.textContent('#tx-company-plate-label') || '').includes('司机名字'),
     await page.textContent('#tx-company-plate-label'));
  ok('说明里不再提车牌',
     !/车牌/.test(await page.textContent('#tx-company-plate-hint') || ''),
     await page.textContent('#tx-company-plate-hint'));
  await page.fill('#tx-amount', '3');
  await page.evaluate(()=>saveTx());
  await page.waitForTimeout(800);
  ok('没填司机名字不准送出', posted.length===0, posted);
  await page.fill('#tx-company-plate', 'Phal');
  const _sentD = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sentD, { what: '这一笔送到服务端' });
  await page.waitForTimeout(120);
  ok('名字不被转成大写（送出的是 Phal 不是 PHAL）',
     posted[0]?.items?.[0]?.plate==='Phal', posted[0]?.items?.[0]);
  ok('类别原样送出（拼接交给 butler）', posted[0]?.items?.[0]?.categoryRaw==='Driver Meal',
     posted[0]?.items?.[0]);
  // 切回汽油，那一栏要变回问车牌——两套规矩不能互相沾染
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.selectOption('#tx-company-category', 'Petrol');
  ok('换回汽油，标题变回「车牌号」',
     (await page.textContent('#tx-company-plate-label') || '').includes('车牌号'),
     await page.textContent('#tx-company-plate-label'));
  await page.evaluate(()=>closeModal('modal-add-tx'));

  console.log('\n【4h】停车费也要填车牌（2026-11-18 用户：「parking 直接变 boss 了，不可以这样」）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.selectOption('#tx-company-category', 'Parking');
  ok('★选了 Parking，车牌栏出现', await page.locator('#tx-company-plate-wrap').isVisible());
  ok('标题是「车牌号」', (await page.textContent('#tx-company-plate-label') || '').includes('车牌号'));
  await page.fill('#tx-amount', '0.5');
  await page.evaluate(()=>saveTx());
  await page.waitForTimeout(800);
  ok('★没填车牌不准送出（不能再静静变成 PARKING (BOSS)）', posted.length===0, posted);
  await page.fill('#tx-company-plate', '1lb-0044');
  const _sentP = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sentP, { what: 'Parking 那笔送到服务端' });
  ok('填了车牌就送出，车牌转大写', posted[0]?.items?.[0]?.plate === '1LB-0044', posted[0]?.items?.[0]);
  ok('★没连过 butler 时的兜底清单也把 Parking 当车牌类',
     await page.evaluate(() => COMPANY_PLATE_CATS_FALLBACK.includes('Parking')));

  console.log('\n【4b】同一个人报的非正餐要算到 Boss 头上（Excel 换到左边）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '20');
  await page.selectOption('#tx-company-category', 'Store');
  await page.selectOption('#tx-company-reporter', 'Seryi');
  const _sent5 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent5, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => data.transactions[data.transactions.length-1]?.company?.person==='Boss',
    '服务端算的 person 写回本机');
  const txStore = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('reporter 仍原样送出 Seryi', posted[0]?.reporter==='Seryi', posted[0]?.reporter);
  ok('但 person 是服务端算的 Boss（→ Excel 左边）', txStore?.company?.person==='Boss', txStore?.company);

  console.log('\n【4e】Meal Subscription（2026-10-08 用户加的公司类别）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('★下拉里有 Meal Subscription',
     (await page.$$eval('#tx-company-category option', els => els.map(e => e.value))).includes('Meal Subscription'));
  await page.fill('#tx-amount', '45');
  await page.selectOption('#tx-company-category', 'Meal Subscription');
  const _sentMs = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sentMs, { what: 'Meal Subscription 那笔送到服务端' });
  const txMs = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('★送出去的类别是 Meal Subscription', posted[0]?.items?.[0]?.categoryEn === 'Meal Subscription'
     || posted[0]?.items?.[0]?.categoryRaw === 'Meal Subscription', posted[0]?.items?.[0]);
  ok('★本机个人记账算「餐饮」，不是掉进「其他支出」', txMs?.categoryId === 'cat_food', txMs?.categoryId);
  ok('★没连过 butler 时的兜底清单也有它',
     await page.evaluate(() => COMPANY_CATS_FALLBACK.includes('Meal Subscription')));

  console.log('\n【4f】Bank（2026-11-01 用户加的公司类别）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('★下拉里有 Bank',
     (await page.$$eval('#tx-company-category option', els => els.map(e => e.value))).includes('Bank'));
  await page.fill('#tx-amount', '3');
  await page.selectOption('#tx-company-category', 'Bank');
  const _sentBk = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sentBk, { what: 'Bank 那笔送到服务端' });
  const txBk = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('★送出去的类别是 Bank', posted[0]?.items?.[0]?.categoryEn === 'Bank'
     || posted[0]?.items?.[0]?.categoryRaw === 'Bank', posted[0]?.items?.[0]);
  ok('本机个人记账归「其他支出」', txBk?.categoryId === 'cat_other_exp', txBk?.categoryId);
  ok('★没连过 butler 时的兜底清单也有它',
     await page.evaluate(() => COMPANY_CATS_FALLBACK.includes('Bank')));

  console.log('\n【4g】Home Internet（2026-11-16 用户加的公司类别：家里网费）');
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('★下拉里有 Home Internet',
     (await page.$$eval('#tx-company-category option', els => els.map(e => e.value))).includes('Home Internet'));
  await page.fill('#tx-amount', '25');
  await page.selectOption('#tx-company-category', 'Home Internet');
  const _sentHi = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sentHi, { what: 'Home Internet 那笔送到服务端' });
  const txHi = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('★送出去的类别是 Home Internet', posted[0]?.items?.[0]?.categoryEn === 'Home Internet'
     || posted[0]?.items?.[0]?.categoryRaw === 'Home Internet', posted[0]?.items?.[0]);
  ok('★本机个人记账归「水电费」（不是其他支出）', txHi?.categoryId === 'cat_utilities', txHi?.categoryId);
  ok('★没连过 butler 时的兜底清单也有它',
     await page.evaluate(() => COMPANY_CATS_FALLBACK.includes('Home Internet')));

  console.log('\n【5】送不出去时不能丢账：进队列，恢复后补送');
  butlerMode = 'offline'; posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '5.60');
  await page.selectOption('#tx-company-category', 'Store');
  // 这一段是断线情境（butlerMode='offline'），请求根本到不了服务端——
  // 所以要等的不是「送出去了」，而是「进了本机的待送队列」
  await page.evaluate(()=>saveTx());
  await until(async () => (await page.evaluate(
       ()=>JSON.parse(localStorage.getItem('expenseTracker_companyQueue')||'[]'))).length === 1,
     { what: '这一笔进了待送队列' });
  ok('进了待送队列', (await page.evaluate(()=>JSON.parse(localStorage.getItem('expenseTracker_companyQueue')||'[]'))).length===1);
  const tx2 = await page.evaluate(()=>data.transactions[data.transactions.length-1]);
  ok('本机记录标成 pending', tx2?.company?.status==='pending', tx2?.company);
  ok('金额没丢', tx2?.amount===5.6, tx2?.amount);
  butlerMode = 'ok';
  const _sent7 = posted.length;
  await page.evaluate(()=>flushCompanyQueue({loud:true}));
  await until(() => posted.length > _sent7, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => JSON.parse(localStorage.getItem('expenseTracker_companyQueue')||'[]').length===0,
    '补送后队列清空写回本机');
  ok('恢复后队列清空', (await page.evaluate(()=>JSON.parse(localStorage.getItem('expenseTracker_companyQueue')||'[]'))).length===0);
  ok('补送的正是那笔 5.60 Store', posted.some(x=>x.items?.[0]?.amount===5.6 && x.items?.[0]?.categoryRaw==='Store'), posted);

  console.log('\n【5b】编辑已送出的公司账：两边一起改，但绝不能再 add 一次（会金额翻倍）');
  // 三代契约，别再改回去：
  // - 2026-08-08 之前：只改本机、不动账本 → 两边静静分叉（Seryi 8/2 那笔本机 11.76、
  //   账本 11.78），这是当初出事的写法。
  // - 2026-08-08：整张表单锁死、本机也不许改。挡住了分叉，代价是改一个数字要删掉重记。
  // - 2026-08-13（现在）：服务端有了 action:'edit'，改金额/类别会**先改账本、成功了
  //   才改本机**。分叉照样挡住（失败就整个中止，见【16】那组），而且不用删掉重记。
  // 这一组守住的仍是最要命的那条：不管怎么改，都不许再走一次 add。
  posted = []; edited = [];
  const sentId = await page.evaluate(()=>{
    const t = data.transactions.filter(x=>x.company && x.company.status==='sent').pop();
    return t ? t.id : null;
  });
  ok('找得到一笔已送出的公司账', !!sentId, sentId);
  const amtBefore = await page.evaluate(id=>data.transactions.find(t=>t.id===id)?.amount, sentId);
  await page.evaluate(id=>editTx(id), sentId);
  await page.waitForTimeout(600);
  await page.evaluate(()=>{                        // 硬改金额再保存
    const el = document.getElementById('tx-amount');
    el.disabled = false; el.value = '99.99';
    saveTx();
  });
  await page.waitForTimeout(1500);
  ok('没有再走一次 add（不会重复记账）', posted.filter(x=>!x.action).length===0, posted);
  ok('走的是 edit，而且只送了一次', edited.length===1, edited);
  ok('改的正是账本里那一条（带上了记录编号）', !!edited[0]?.recordId, edited[0]);
  ok('本机金额跟着改成 99.99（两边一致，不分叉）',
     await page.evaluate(id=>data.transactions.find(t=>t.id===id)?.amount, sentId) === 99.99,
     [amtBefore, await page.evaluate(id=>data.transactions.find(t=>t.id===id)?.amount, sentId)]);
  ok('账本那边也真的改了（不是只改本机）',
     serverBook.find(r=>r.id===edited[0]?.recordId)?.amountUsd === 99.99,
     serverBook.find(r=>r.id===edited[0]?.recordId));
  ok('状态仍是 sent（没退回 pending）', await page.evaluate(id=>data.transactions.find(t=>t.id===id)?.company?.status==='sent', sentId));
  await page.evaluate(()=>closeModal('modal-add-tx'));
  ok('也没混进补送队列', (await page.evaluate(()=>JSON.parse(localStorage.getItem('expenseTracker_companyQueue')||'[]'))).length===0);

  console.log('\n【5c】App 里删记录会同步删掉公司账本那条');
  // 确认框：默认一律「确定」。要测「按取消会怎样」时把 dialogAction 改成 'dismiss'
  // ——不能再挂第二个 once 处理器，playwright 会报「dialog already handled」。
  let dialogAction = 'accept';
  page.on('dialog', d => dialogAction === 'dismiss' ? d.dismiss() : d.accept());
  posted = [];
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '33.33');
  await page.selectOption('#tx-company-category', 'Dinner');
  const _sent8 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent8, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => !!data.transactions.filter(t=>t.amount===33.33).pop()?.company?.recordId,
    '服务端记录 id 写回本机');
  const delTx = await page.evaluate(()=>data.transactions.filter(t=>t.amount===33.33).pop());
  ok('入账后存下了服务端的记录 id', !!delTx?.company?.recordId, delTx?.company);
  const bookBefore = serverBook.length;
  ok('公司账本里确实有这条', serverBook.some(r=>r.id===delTx.company.recordId), serverBook);

  await page.evaluate(id=>deleteTxById(id), delTx.id);
  await page.waitForTimeout(1500);
  ok('本机已删除', !(await page.evaluate(id=>data.transactions.some(t=>t.id===id), delTx.id)));
  ok('公司账本那条也删了', !serverBook.some(r=>r.id===delTx.company.recordId), serverBook);
  ok('账本少了一条（没误删别的）', serverBook.length===bookBefore-1, serverBook.length);

  console.log('\n【5d】连不上时不准只删本机（那正是要消灭的状态）');
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  await page.fill('#tx-amount', '44.44');
  await page.selectOption('#tx-company-category', 'Dinner');
  const _sent9 = posted.length;
  await page.evaluate(()=>saveTx());
  await until(() => posted.length > _sent9, { what: '这一笔送到服务端' });
  await untilWriteback(page,
    () => !!data.transactions.filter(t=>t.amount===44.44).pop()?.company?.recordId,
    '服务端记录 id 写回本机');
  const keepTx = await page.evaluate(()=>data.transactions.filter(t=>t.amount===44.44).pop());
  butlerMode = 'offline';
  await page.evaluate(id=>deleteTxById(id), keepTx.id);
  await page.waitForTimeout(1500);
  ok('连不上时本机这条保留着', await page.evaluate(id=>data.transactions.some(t=>t.id===id), keepTx.id));
  ok('公司账本那条也还在', serverBook.some(r=>r.id===keepTx.company.recordId), serverBook);
  butlerMode = 'ok';
  await page.evaluate(id=>deleteTxById(id), keepTx.id);
  await page.waitForTimeout(1500);
  ok('恢复后两边都删掉', !(await page.evaluate(id=>data.transactions.some(t=>t.id===id), keepTx.id))
     && !serverBook.some(r=>r.id===keepTx.company.recordId), serverBook);

  console.log('\n【5e】删掉的记录不许被云端合并回来（「删了又出现」的真正病根）');
  // 合并是取并集：本机删掉后，只要云端那份还带着这条（推送失败、并发被挡、或另一台
  // 设备的旧副本先上传），下次启动一合并就并回来。墓碑机制就是堵这个洞。
  // 这里直接测 mergeData 这个纯函数——它是同步路径上唯一决定「谁活下来」的地方。
  const tombOk = await page.evaluate(()=>{
    const gone = data.deletedTxIds.map(x=>x.id);
    if(gone.length === 0) return {err:'删除后没有留下墓碑'};
    const deadId = gone[gone.length-1];
    // 云端那份是删除之前的旧副本：还带着那条已删的，另外多一条别的设备记的新账
    const cloud = {
      accounts: data.accounts, categories: data.categories, recurring: [],
      deletedTxIds: [],
      transactions: [
        {id: deadId, amount: 33.33, date: '2026-08-03', type:'expense'},
        {id: 'from_other_device', amount: 7.77, date: '2026-08-03', type:'expense'}
      ]
    };
    const merged = mergeData(data, cloud);
    return {
      resurrected: merged.transactions.some(t=>t.id===deadId),
      newKept: merged.transactions.some(t=>t.id==='from_other_device'),
      tombKept: merged.deletedTxIds.some(x=>x.id===deadId),
      deadId
    };
  });
  ok('删除时留下了墓碑', !tombOk.err, tombOk);
  ok('云端的旧副本不会把删掉的那条并回来', tombOk.resurrected===false, tombOk);
  ok('别的设备新记的账照样合并进来（没把并集改坏）', tombOk.newKept===true, tombOk);
  ok('墓碑本身也会同步出去（另一台设备才会跟着删）', tombOk.tombKept===true, tombOk);
  // 墓碑无限增长会把 localStorage 和云端 payload 撑大，180 天后要自动清掉
  ok('过期墓碑会被清掉（不会无限膨胀）', await page.evaluate(()=>{
    const old = {id:'ancient', at: Date.now() - 200*24*3600*1000};
    const merged = mergeData({...data, deletedTxIds:[...data.deletedTxIds, old]},
                             {transactions:[], deletedTxIds:[]});
    return !merged.deletedTxIds.some(x=>x.id==='ancient');
  }));
  // 删整个账户走的是另一条代码路径，漏了同样会复活
  ok('删账户时旗下记录也留墓碑', await page.evaluate(()=>{
    // 用一个临时账户测，别动主流程用到的那两个
    data.accounts.push({id:'acc_tmp_del', name:'临时', currency:'USD', color:'#888', createdAt:Date.now()});
    data.transactions.push({id:'tmp_for_acc_del', accountId:'acc_tmp_del', amount:1, date:'2026-08-03', type:'expense'});
    deleteAccount('acc_tmp_del');
    return data.deletedTxIds.some(x=>x.id==='tmp_for_acc_del')
        && !data.transactions.some(t=>t.id==='tmp_for_acc_del');
  }));

  console.log('\n【6】普通账户完全不受影响');
  await page.evaluate(()=>{ const a=data.accounts.find(x=>!x.isCompany); data.currentAccountId=a.id; saveData(); });
  await page.evaluate(()=>showAddTx());
  await until(() => page.evaluate(() => {
    const m = document.getElementById('modal-add-tx');
    return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
  }), { what: '记账弹窗打开' });
  ok('公司字段隐藏', !(await page.locator('#tx-company-wrap').isVisible()));
  ok('App 的类别宫格回来了', await page.locator('#tx-cat-wrap').isVisible());
  ok('普通账户下描述栏标签恢复原样',
     (await page.textContent('#tx-desc-label')) === '描述（选填）',
     await page.textContent('#tx-desc-label'));
  posted = [];
  await page.fill('#tx-amount', '88');
  await page.evaluate(()=>selectCat(data.categories.find(c=>c.type==='expense').id));
  await page.evaluate(()=>saveTx());
  await page.waitForTimeout(1200);
  ok('普通账不会送去公司账本', posted.length===0, posted.length);
  ok('普通账正常保存', await page.evaluate(()=>data.transactions.some(t=>t.amount===88 && !t.company)));
  console.log('\n【6b】首屏的「公司账本（全员）」：同事记的账也要看得到');
  // 为什么要有这组：同事改用 App 记账之后，他们记的账在他们自己的手机里，
  // 这台手机上一笔都没有。老板每天要拿「当天合计」跟纸单核对，看不到就等于没法对账。
  await page.evaluate(()=>{ const a=data.accounts.find(x=>x.isCompany); data.currentAccountId=a.id; saveData(); });
  await page.evaluate(()=>{ ledState.data=null; ledState.fetchedAt=0; });
  await page.evaluate(()=>fetchCompanyLedger(null,{force:true}));
  await page.evaluate(()=>switchTab('overview'));
  await page.waitForTimeout(600);
  ok('首屏出现公司账本卡', await page.locator('#ov-company').isVisible());
  const ovTxt = await page.textContent('#ov-company');
  ok('卡上写着「今天」', /今天/.test(ovTxt), ovTxt);
  // 服务端算的合计，App 一个数都不许自己算（单号/合计要跟月底 Excel 完全一致）
  const srvTotal = await page.evaluate(()=>ledState.data.total);
  ok('卡上的本月合计跟服务端给的一致', ovTxt.includes(srvTotal.toFixed(2)), {ovTxt, srvTotal});
  await page.click('#ov-company');
  await page.waitForTimeout(900);
  ok('点开是完整清单', await page.locator('#modal-company-ledger').isVisible());
  const ledTxt = await page.textContent('#led-body');
  const srv = await page.evaluate(()=>ledState.data);
  // 取具体那几个元素来比，不能用「整段文字里出现过这个数」——只有一天时
  // 当天小计跟月合计是同一个数，那种写法删掉小计也照样通过（踩过，负向测试才发现）
  const dayTotals = await page.$$eval('.led-day-total', els => els.map(e => e.textContent.trim()));
  const dayDates = await page.$$eval('.led-day-date', els => els.map(e => e.textContent.trim()));
  ok('每天一个分组，日期按服务端的顺序',
     dayDates.length === srv.days.length && srv.days.every((d,i) => dayDates[i].startsWith(d.date)),
     {dayDates, srv: srv.days.map(d=>d.date)});
  ok('每天都有当天小计，数值跟服务端一致',
     dayTotals.length === srv.days.length
     && srv.days.every((d,i) => dayTotals[i].includes(d.total.toFixed(2))),
     {dayTotals, srv: srv.days.map(d=>d.total)});
  const nos = await page.$$eval('.led-no', els => els.map(e => e.textContent.trim()));
  // 顺序跟着页面走：一天里先按「谁记的」分块，块内才是那几笔（2026-08-07 起的排法）
  const srvNos = srv.days.flatMap(d => d.byReporter.flatMap(g => g.records.map(r => r.billNo)));
  ok('单号照抄服务端给的（App 不自己编）',
     JSON.stringify(nos) === JSON.stringify(srvNos), {nos, srvNos});
  // 2026-08-07 起：一天里按「谁记的」分块，一个人一块（他那几笔＋他的小计），
  // 最后才是当天总账（用户明确要的顺序，对账是一个人一叠纸单地对）
  const reporters = [...new Set(srv.days.flatMap(d => d.records.map(r => r.reporter)))];
  ok('看得到是谁记的（每个人自成一块）',
     reporters.length > 0 && reporters.every(n => ledTxt.includes(n)), {reporters, ledTxt: ledTxt.slice(0,200)});
  ok('当天总账排在人的后面，不是摆最前面',
     srv.days.every(() => true) && ledTxt.indexOf('当天总账') > ledTxt.indexOf(reporters[0]),
     ledTxt.slice(0,200));
  ok('每块的小计加起来等于当天总账',
     srv.days.every(d => Math.abs(d.byReporter.reduce((t,g)=>t+g.total,0) - d.total) < 0.005),
     srv.days.map(d => [d.total, d.byReporter.map(g=>g.total)]));
  await page.evaluate(()=>closeModal('modal-company-ledger'));

  // 同事的钥匙调这个会被服务端拒（forbidden）——那就不该摆这张卡出来
  await page.evaluate(()=>{ ledState.data=null; ledState.error='forbidden'; renderOvCompany(); });
  await page.waitForTimeout(200);
  ok('钥匙是同事的（服务端拒绝）→ 不摆这张卡', !(await page.locator('#ov-company').isVisible()));
  await page.evaluate(()=>{ ledState.error=null; });

  console.log('\n【14】备用金：老板在 App 里看余额、转钱给同事');
{
  // 这块直接改钱，而且写进去同事那边当场就看得到。守三条：
  // 1. 余额照抄服务端（App 一个数都不算）
  // 2. 送出去的 person/type/amount 必须是他填的那个（人选错、金额少个小数点都是钱的事故）
  // 3. 每一次写入都要经过确认框；取消就一个请求都不许发
  await page.evaluate(()=>{ pettyState.data = null; pettyState.fetchedAt = 0; });
  await page.evaluate(()=>fetchPetty({force:true}).then(()=>renderOvPetty()));
  await page.waitForTimeout(600);
  const card = page.locator('#ov-petty');
  ok('还没设起点：卡在，但给的是「去设定」而不是一堆 0',
     (await card.isVisible()) && /还没设起点/.test(await card.textContent() || ''),
     await card.textContent());
  ok('这时候不许出现任何金额', !/US\$/.test(await card.textContent() || ''), await card.textContent());

  // 设起点：Seryi 手上还剩 320
  await page.evaluate(()=>pettyOpenAdd('Seryi','open'));
  await page.waitForTimeout(300);
  await page.fill('#petty-amount', '320');
  const _pev1 = pettyEvents.length;
  await page.evaluate(()=>pettySubmit());
  await until(() => pettyEvents.length > _pev1, { what: '备用金这一笔写进服务端' });
  ok('起点写进服务端了', pettyEvents.length===1 && pettyEvents[0].type==='open'
     && pettyEvents[0].person==='Seryi' && pettyEvents[0].amountUsd===320, pettyEvents);
  await page.evaluate(()=>renderOvPetty());
  ok('卡上出现余额', /US\$320\.00/.test(await card.textContent() || ''), await card.textContent());

  // 转钱：金额用逗号打（手机键盘打不出小数点那台）
  await page.evaluate(()=>pettyOpenAdd('Seryi','topup'));
  await page.waitForTimeout(250);
  await page.fill('#petty-amount', '12,50');
  const _pev2 = pettyEvents.length;
  await page.evaluate(()=>pettySubmit());
  await until(() => pettyEvents.length > _pev2, { what: '备用金这一笔写进服务端' });
  const ev = pettyEvents[pettyEvents.length-1];
  ok('逗号当小数点，12,50 = 12.5（不是 1250）', ev.amountUsd===12.5, ev);
  ok('人和类型都对', ev.person==='Seryi' && ev.type==='topup', ev);
  await page.evaluate(()=>renderOvPetty());
  ok('余额跟着变成 332.50', /US\$332\.50/.test(await card.textContent() || ''), await card.textContent());

  // 确认框按取消：一个请求都不许发
  const before = pettyEvents.length;
  dialogAction = 'dismiss';
  await page.evaluate(()=>pettyOpenAdd('Kuang','open'));
  await page.waitForTimeout(250);
  await page.fill('#petty-amount', '999');
  await page.evaluate(()=>pettySubmit());
  await page.waitForTimeout(600);
  ok('取消确认后什么都没写进去', pettyEvents.length===before, pettyEvents.length);
  dialogAction = 'accept';
  await page.evaluate(()=>closeModal('modal-petty-add'));

  // 转钱不许负数——挡在送出之前
  await page.evaluate(()=>pettyOpenAdd('Seryi','topup'));
  await page.waitForTimeout(250);
  const callsBefore = pettyCalls.add;
  await page.fill('#petty-amount', '-50');
  await page.evaluate(()=>pettySubmit());
  // 这里断言的是「负数根本没送出去」——等一件不会发生的事只能真的等
  await page.waitForTimeout(500);
  // 数请求次数而不是数事件数：假服务端也会拒负数，只看「账本没变」的话，
  // App 那道闸拿掉了这条依然是绿的（2026-08-08 验假绿灯时抓到）。
  ok('负数根本没送出去（不是靠服务端拒）', pettyCalls.add===callsBefore, [pettyCalls.add, callsBefore]);
  ok('账本也确实没变', pettyEvents.length===before, pettyEvents.length);
  ok('并且当场说明为什么',
     /负数/.test(await page.textContent('#petty-add-note') || ''),
     await page.textContent('#petty-add-note'));
  await page.evaluate(()=>closeModal('modal-petty-add'));

  // 负数起点：上个月他垫了钱，结转过来是负的（2026-08-08 用户实际遇到的场景——
  // 一开始把负起点也挡掉了，他填 -52.25 存不进去，卡片也就不出现）
  const negBefore = pettyCalls.add;
  await page.evaluate(()=>pettyOpenAdd('Yang','open'));
  await page.waitForTimeout(250);
  await page.fill('#petty-amount', '-52.25');
  const _pev4 = pettyEvents.length;
  await page.evaluate(()=>pettySubmit());
  await until(() => pettyEvents.length > _pev4, { what: '备用金这一笔写进服务端' });
  ok('负数起点送得出去（不再被前端挡）', pettyCalls.add===negBefore+1, [pettyCalls.add, negBefore]);
  const negEv = pettyEvents[pettyEvents.length-1];
  ok('存进去的就是 -52.25', negEv && negEv.person==='Yang' && negEv.amountUsd===-52.25, negEv);
  await page.evaluate(()=>renderOvPetty());
  await page.waitForTimeout(250);
  const negTxt = await card.textContent() || '';
  ok('卡片出得来（不是空白）', await card.isVisible());
  ok('负余额说的是「垫了」不是「快用完了」',
     /Yang 垫了 US\$52\.25/.test(negTxt), negTxt);
  ok('垫的数写成正的，不让人对着两个负号读', !/垫了 US\$-/.test(negTxt), negTxt);
  // 「转钱」仍然不许负数——那是往回收钱，该走「调整」
  const t2 = pettyCalls.add;
  await page.evaluate(()=>pettyOpenAdd('Yang','topup'));
  await page.waitForTimeout(250);
  await page.fill('#petty-amount', '-10');
  await page.evaluate(()=>pettySubmit());
  // 这里断言的是「负数根本没送出去」——等一件不会发生的事只能真的等
  await page.waitForTimeout(500);
  ok('转钱依旧挡负数，且没送出去', pettyCalls.add===t2, [pettyCalls.add, t2]);
  await page.evaluate(()=>closeModal('modal-petty-add'));
  // 撤销掉这两笔实验，别影响后面的断言
  await page.evaluate(()=>pettyUndo());
  await page.waitForTimeout(600);

  // 撤销：把刚才那笔 12.50 撤掉，余额回到 320
  await page.evaluate(()=>pettyUndo());
  await page.waitForTimeout(700);
  ok('撤销真的从服务端拿掉了', pettyEvents.length===1, pettyEvents);
  await page.evaluate(()=>renderOvPetty());
  ok('余额回到 320', /US\$320\.00/.test(await card.textContent() || ''), await card.textContent());

  // 见底要点名（老板一眼看出该给谁转钱）
  await page.evaluate(()=>pettyOpenAdd('Kuang','open'));
  await page.waitForTimeout(250);
  await page.fill('#petty-amount', '42.5');
  const _pev6 = pettyEvents.length;
  await page.evaluate(()=>pettySubmit());
  await until(() => pettyEvents.length > _pev6, { what: '备用金这一笔写进服务端' });
  await page.evaluate(()=>renderOvPetty());
  const txt = await card.textContent() || '';
  ok('余额低的那位被点名', /Kuang[^]*快用完/.test(txt) || /快用完[^]*Kuang/.test(txt), txt);
  ok('余额够的那位不被点名', !/Seryi\s*快用完/.test(txt), txt);
  ok('无 JS 报错', errs.length===0, errs.slice(0,3));
}

  console.log('\n【15】买给老板的餐：要能标出来，且真的记到 Boss 头上');
  // 2026-08-08 用户发现：同事买了老板的午餐也只能选 Lunch，会按 ownMeals 记成他自己的，
  // 老板的餐费算进了同事那栏。这一组守的是「钱记对人」。
  {
    await page.evaluate(()=>switchTab('transactions'));
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    // 非正餐类别不该问这个问题——问了会让人以为有得选
    await page.selectOption('#tx-company-category', 'Store');
    await page.waitForTimeout(200);
    ok('选 Store 时不出现「这一餐算谁的」',
       !(await page.locator('#tx-company-whose-wrap').isVisible()));
    await page.selectOption('#tx-company-category', 'Lunch');
    await page.waitForTimeout(200);
    ok('选 Lunch 时出现「这一餐算谁的」',
       await page.locator('#tx-company-whose-wrap').isVisible());
    ok('默认是「自己吃的」（不改变原来的行为）',
       await page.evaluate(()=>state.companyWhose==='self'), await page.evaluate(()=>state.companyWhose));
    // 正餐清单是服务端给的，App 不许自己补：假服务端只给了 Lunch/Dinner
    ok('餐别清单照服务端给的（Breakfast 不在里面就不问）', await page.evaluate(()=>{
      document.getElementById('tx-company-category').value='Lunch';
      return bossRawFor('Lunch')==='老板午餐' && bossRawFor('Breakfast')===null && bossRawFor('Store')===null;
    }));

    await page.fill('#tx-amount', '8.80');
    await page.selectOption('#tx-company-reporter', 'Seryi');
    await page.evaluate(()=>setCompanyWhose('boss'));
    await page.waitForTimeout(150);
    ok('点了「老板的」按钮会亮起来',
       await page.evaluate(()=>document.getElementById('whose-boss').classList.contains('active')));
    const _sent10 = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > _sent10, { what: '这一笔送到服务端' });
    await untilWriteback(page,
      () => data.transactions.filter(x=>x.amount===8.8).pop()?.company?.person==='Boss',
      '服务端算的 person 写回本机');
    const pb = posted[0] || {};
    ok('送出去的 categoryRaw 是服务端给的「老板午餐」',
       pb.items?.[0]?.categoryRaw==='老板午餐', pb.items?.[0]?.categoryRaw);
    ok('服务端据此算成 Boss（不是 Seryi）', await page.evaluate(()=>{
      const t = data.transactions.filter(x=>x.amount===8.8).pop(); return t?.company?.person;
    })==='Boss');
    const txBoss = await page.evaluate(()=>data.transactions.filter(x=>x.amount===8.8).pop());
    ok('本机的 categoryEn 仍是标准类别 Lunch（App 自己的分类才对得上）',
       txBoss?.company?.categoryEn==='Lunch', txBoss?.company);
    ok('对应到 App 的餐饮类别，不是「其他」', txBoss?.categoryId==='cat_food', txBoss?.categoryId);
    ok('存下 forBoss，重开 App 也看得出来', txBoss?.company?.forBoss===true, txBoss?.company);
    await page.evaluate(()=>{ switchTab('transactions'); renderTxList(); });
    await page.waitForTimeout(400);
    ok('明细列表上标出「老板的」',
       (await page.textContent('#tx-list') || '').includes('👔老板的'));

    // 对照组：同一个类别不点「老板的」，仍要记回 Seryi 自己（别把原行为改坏）
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.fill('#tx-amount', '7.70');
    await page.selectOption('#tx-company-category', 'Lunch');
    await page.selectOption('#tx-company-reporter', 'Seryi');
    const _sent11 = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > _sent11, { what: '这一笔送到服务端' });
    await untilWriteback(page,
      () => data.transactions.filter(x=>x.amount===7.7).pop()?.company?.person==='Seryi',
      '服务端算的 person 写回本机');
    ok('对照：不点「老板的」就送标准类别 Lunch',
       posted[0]?.items?.[0]?.categoryRaw==='Lunch', posted[0]?.items?.[0]?.categoryRaw);
    ok('对照：仍记到 Seryi 头上', await page.evaluate(()=>{
      const t = data.transactions.filter(x=>x.amount===7.7).pop(); return t?.company?.person;
    })==='Seryi');

    // 换成非正餐类别时，「老板的」这个选择必须被清掉——留着就是个看不见的错默认值
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.selectOption('#tx-company-category', 'Lunch');
    await page.evaluate(()=>setCompanyWhose('boss'));
    await page.selectOption('#tx-company-category', 'Store');
    await page.waitForTimeout(250);
    ok('切到非正餐类别后，选择被清回「自己吃的」',
       await page.evaluate(()=>state.companyWhose==='self'), await page.evaluate(()=>state.companyWhose));
    await page.evaluate(()=>closeModal('modal-add-tx'));
  }

  console.log('\n【16】已经报进账本的那笔不给改（改了两边会静静分叉）');
  // 2026-08-08 真出过事：Seryi 8/2 那笔本机 11.76、账本 11.78，靠肉眼比对才发现。
  // 根因是公司账本没有「改」这个操作（saveRecords 是追加，重送会翻倍），所以以前
  // 编辑已送出的记录只改本机、不动账本。现在从源头断掉：锁住表单，只留删除。
  {
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.fill('#tx-amount', '11.78');
    await page.selectOption('#tx-company-category', 'Store');
    await page.selectOption('#tx-company-reporter', 'Seryi');
    const _sent12 = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > _sent12, { what: '这一笔送到服务端' });
    await untilWriteback(page,
      () => data.transactions.filter(x=>x.amount===11.78).pop()?.company?.status==='sent',
      '11.78 那笔写回 sent 状态');
    const txId = await page.evaluate(()=>{
      const t = data.transactions.filter(x=>x.amount===11.78).pop(); return t && t.id;
    });
    ok('先记一笔并确认已送达',
       await page.evaluate(id=>{
         const t = data.transactions.find(x=>x.id===id); return t && t.company && t.company.status;
       }, txId) === 'sent');

    await page.evaluate(id=>editTx(id), txId);
    await page.waitForTimeout(600);
    ok('打开编辑：顶上说明哪些能改哪些不能', await page.locator('#tx-sent-lock').isVisible());
    // 2026-08-13 起金额和类别可以改（会同步改账本），锁的只剩服务端 edit 不给改的那三栏
    ok('金额栏可以改', !(await page.evaluate(()=>document.getElementById('tx-amount').disabled)));
    ok('类别可以改', !(await page.evaluate(()=>document.getElementById('tx-company-category').disabled)));
    ok('日期、单据号、报账人仍锁着（服务端 edit 不给改这三样）', await page.evaluate(()=>
      ['tx-date','tx-company-reftag','tx-company-reporter']
        .every(id=>document.getElementById(id).disabled)));
    ok('保存键在（现在按下去是有用的）', await page.locator('#tx-save-btn').isVisible());
    ok('删除键还在', await page.locator('#tx-delete-wrap').isVisible());

    // 最要紧的一条：账本那边改失败时，本机绝不能偷偷改掉——那就又回到两边分叉了。
    // 用 butlerMode='offline' 制造失败，再确认本机原封不动。
    // 「记一笔」的请求带 items，edit/delete/ledger 都不带——用它数 add 最直接
    const addsBefore = posted.filter(x=>x.items).length;
    butlerMode = 'offline';
    await page.evaluate(()=>{ document.getElementById('tx-amount').value = '99.99'; saveTx(); });
    await page.waitForTimeout(800);
    ok('账本改不成时：本机金额没变（宁可不改，也不许分叉）',
       await page.evaluate(id=>{
         const t = data.transactions.find(x=>x.id===id); return t && t.amount;
       }, txId) === 11.78);
    ok('账本改不成时：状态仍是 sent',
       await page.evaluate(id=>data.transactions.find(x=>x.id===id)?.company?.status==='sent', txId));
    ok('全程没有再走一次 add（重送会翻倍）',
       posted.filter(x=>x.items).length===addsBefore,
       [posted.filter(x=>x.items).length, addsBefore]);
    butlerMode = 'ok';
    await page.evaluate(()=>closeModal('modal-add-tx'));

    // 还没送出去的（排队中）必须照旧能改——队列送出去的是改完那一版
    butlerMode = 'offline';
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    ok('新增记录时锁是解开的（别把锁留在上一笔的状态）',
       !(await page.locator('#tx-sent-lock').isVisible()) &&
       !(await page.evaluate(()=>document.getElementById('tx-amount').disabled)));
    await page.fill('#tx-amount', '3.33');
    await page.selectOption('#tx-company-category', 'Store');
    await page.evaluate(()=>saveTx());
    await page.waitForTimeout(1200);
    const pendId = await page.evaluate(()=>{
      const t = data.transactions.filter(x=>x.amount===3.33).pop(); return t && t.id;
    });
    ok('这笔是排队中', await page.evaluate(id=>{
      const t = data.transactions.find(x=>x.id===id); return t && t.company && t.company.status;
    }, pendId) === 'pending');
    await page.evaluate(id=>editTx(id), pendId);
    await page.waitForTimeout(500);
    ok('排队中的可以改（账本里还没有这一笔）',
       !(await page.locator('#tx-sent-lock').isVisible()) &&
       !(await page.evaluate(()=>document.getElementById('tx-amount').disabled)));
    await page.evaluate(()=>closeModal('modal-add-tx'));
    butlerMode = 'ok';
  }

  console.log('\n【17】照片认出来的金额，没人核对过不准保存');
  // 2026-08-08 用户要求「不要再有数目不对」。识别把 77.76 认成 77.78 这种错不会报错、
  // 不会变色，只会静静进账本，最后要靠人拿收据比对才发现——而账本收下了就只能删掉重记。
  // 所以这里是一道硬闸门，不是一句提示。
  {
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.selectOption('#tx-company-category', 'Store');
    // 模拟识别填进去的金额（真实路径是 OCR/AI 填完调 markAmountUnconfirmed）
    await page.evaluate(()=>{
      document.getElementById('tx-amount').value = '77.78';
      markAmountUnconfirmed();
    });
    await page.waitForTimeout(200);
    ok('金额栏旁边出现「请跟收据核对」', await page.locator('#tx-amount-check').isVisible());
    await page.evaluate(()=>saveTx());
    await page.waitForTimeout(900);
    ok('没核对就保存 → 挡下来，什么都没送出去', posted.length===0, posted);
    ok('也没存进本机（保存整个中止）',
       !(await page.evaluate(()=>data.transactions.some(t=>t.amount===77.78))));
    ok('保存键上方写清楚为什么按不动',
       /核对/.test(await page.textContent('#tx-save-note') || ''),
       await page.textContent('#tx-save-note'));

    // 按「对的」＝核对过了
    await page.click('#tx-amount-ok');
    await page.waitForTimeout(200);
    ok('按了「对的」提示就收起来', !(await page.locator('#tx-amount-check').isVisible()));
    const _sent13 = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > _sent13, { what: '这一笔送到服务端' });
    await page.waitForTimeout(120);   // 让 App 把服务端回应写回本机记录
    ok('核对过之后存得进去', posted.length===1, posted.length);
    ok('金额原样送出（闸门不许改数字）', posted[0]?.items?.[0]?.amount===77.78, posted[0]?.items?.[0]);

    // 自己动手改金额也算核对过——不该逼他多按一次
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.selectOption('#tx-company-category', 'Store');
    await page.evaluate(()=>{
      document.getElementById('tx-amount').value = '77.78';
      markAmountUnconfirmed();
    });
    await page.fill('#tx-amount', '77.76');      // 照着收据改成对的那个数
    await page.waitForTimeout(200);
    ok('自己改过金额就算核对过（提示自动收起）',
       !(await page.locator('#tx-amount-check').isVisible()));
    const _sent14 = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > _sent14, { what: '这一笔送到服务端' });
    await page.waitForTimeout(120);   // 让 App 把服务端回应写回本机记录
    ok('改完存得进去，送的是改后的 77.76', posted[0]?.items?.[0]?.amount===77.76, posted[0]?.items?.[0]);

    // 闸门不能留到下一笔（新增/编辑都要复位）
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    ok('开新记录时闸门是解开的',
       !(await page.locator('#tx-amount-check').isVisible()) &&
       !(await page.evaluate(()=>state.amountFromOcr)));
    await page.evaluate(()=>closeModal('modal-add-tx'));
  }

  console.log('\n【18】双击「保存」不能生出两条一样的记录');
  // 2026-08-08 用户实机遇到：用主记账 App 记账会出现两条一样的。saveTxInner() 全程
  // 同步，双击时第一下点击的事件处理函数会完整跑完（含把按钮重新变回可点）后，
  // 浏览器才轮到派发第二下点击——这就是「两条一样的」的成因，跟网络快慢无关。
  //
  // 测试手法：用 DOM 原生 el.click()（不是 page.click()，Playwright 的高阶 click 会
  // 帮你等按钮变回可点再点，那样永远测不出「按钮当下是 disabled」这件事）连打两下，
  // 这才是真实双击的样子：disabled 的按钮浏览器根本不会把 click 派给它，
  // 第二下 onclick 都不会被调用——这行为不看 JS 代码是测不出来的，只能真浏览器测。
  {
    posted = [];
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.fill('#tx-amount', '4.44');
    await page.selectOption('#tx-company-category', 'Store');
    await page.evaluate(()=>{
      const btn = document.getElementById('tx-save-btn');
      btn.click(); btn.click();   // 同一拍连打两下，模拟真实双击
    });
    await page.waitForTimeout(1500);
    const matches = await page.evaluate(()=>data.transactions.filter(t=>t.amount===4.44));
    ok('本机只留一笔，不是两笔', matches.length===1, matches.length);
    ok('公司账本也只收到一次（不会金额翻倍）',
       posted.filter(r=>!r.action && r.items?.[0]?.amount===4.44).length===1,
       posted.filter(r=>!r.action).map(r=>r.items?.[0]?.amount));

    // 按钮短暂锁住之后要能解开——不是永久锁死，改完东西还得点得动
    await page.waitForTimeout(500);
    ok('短暂延迟之后按钮解锁了',
       !(await page.evaluate(()=>document.getElementById('tx-save-btn').disabled)));

    // 开新记录时强制解锁（保底，理由见 showAddTx 里的注释）
    await page.evaluate(()=>{ document.getElementById('tx-save-btn').disabled = true; });
    await page.evaluate(()=>showAddTx());
    await page.waitForTimeout(400);
    ok('新开一笔时保存键保底解锁',
       !(await page.evaluate(()=>document.getElementById('tx-save-btn').disabled)));
    await page.evaluate(()=>closeModal('modal-add-tx'));
  }

  console.log('\n【19】公司账户没有「收入」——记了会被当成一笔支出静静塞进 Excel');
  // 2026-08-08 用户问「用老板 App 记收入会不会出现在 Excel 里」，查代码发现：
  // butler 的公司账本（Boss_Expenses.xlsx）从数据结构到 Excel 整个是纯支出报表，
  // 没有收入这个字段——选「收入」保存，会跟支出走同一条路送进账本，被当成一笔
  // 支出记进去，money 记错方向、月底按公式对总数会对不上，而且没有任何报错。
  {
    ok('公司账户下「收入/支出」切换整块藏起来', await page.evaluate(()=>{
      const a = data.accounts.find(x=>x.currency==='USD' && x.isCompany);
      data.currentAccountId = a.id; saveData();
      showAddTx();
      return document.getElementById('tx-type-tabs').style.display === 'none';
    }));
    ok('打开公司账户的新增记录，类型强制是「支出」', await page.evaluate(()=>state.txType==='expense'));

    // 绕过 UI 把类型硬掰成「收入」，模拟切换被绕过的情况——闸门必须还是挡得住
    posted = [];
    await page.fill('#tx-amount', '55.55');
    await page.selectOption('#tx-company-category', 'Store');
    await page.evaluate(()=>{ state.txType = 'income'; });
    await page.evaluate(()=>saveTx());
    await page.waitForTimeout(800);
    ok('绕过切换硬记「收入」→ 挡下来，一个字都没送出去',
       posted.filter(r=>!r.action).length===0, posted);
    ok('也没存进本机', !(await page.evaluate(()=>data.transactions.some(t=>t.amount===55.55))));
    await page.evaluate(()=>closeModal('modal-add-tx'));

    // 切回个人账户，收入/支出切换要恢复正常，不能被公司账户那次隐藏卡住
    await page.evaluate(()=>{
      const a = data.accounts.find(x=>!x.isCompany);
      data.currentAccountId = a.id; saveData();
      showAddTx();
    });
    await page.waitForTimeout(300);
    ok('个人账户下切换正常显示（没被公司账户那次隐藏卡住）',
       (await page.evaluate(()=>document.getElementById('tx-type-tabs').style.display)) !== 'none');
    await page.click('#type-inc');
    ok('个人账户下能正常选「收入」', await page.evaluate(()=>state.txType==='income'));
    await page.evaluate(()=>closeModal('modal-add-tx'));
  }

  console.log('\n【20】对账：三人余额+本月开销+待claim 加起来该等于固定盘子');
  // 2026-08-08 用户自己描述的月度对账法：三块加起来应该正好等于公司给的一万。
  // 前两块（备用金余额、本月开销）系统本来就有，待claim 是新加的第三块——
  // App 是那天才开始用的，之前欠着没结清的钱（还有老板自己垫的钱）系统看不到，
  // 只能他自己记一笔。这里守四样：算术对不对、missing 警告对不对、
  // 记一笔/撤销之后数字有没有正确联动、还没设起点的人不该被算进「三人余额」。
  {
    await page.evaluate(()=>{
      const a = data.accounts.find(x=>x.currency==='USD' && x.isCompany);
      data.currentAccountId = a.id; saveData();
    });
    // 先给 Seryi、Kuang 设起点（Yang 故意不设——要测「missing」那条警告）
    for(const [person, amt] of [['Seryi', 200], ['Kuang', 300]]){
      await page.evaluate(p=>pettyOpenAdd(p,'open'), person);
      await page.waitForTimeout(200);
      await page.fill('#petty-amount', String(amt));
      await page.evaluate(()=>pettySubmit());
      await page.waitForTimeout(600);
    }
    await page.evaluate(()=>closeModal('modal-petty'));

    await page.evaluate(()=>openReconcile());
    await page.waitForTimeout(1200);
    const r0 = await page.evaluate(()=>reconcileCompute());
    ok('三人余额只算 Seryi+Kuang（Yang 没起点不算）', r0.pettySum===500, r0);
    ok('missing 里点名 Yang', JSON.stringify(r0.missing)==='["Yang"]', r0.missing);
    ok('待claim 一开始是 0', r0.claim===0, r0.claim);
    ok('合计 = 三块加起来（算术不是编的）',
       r0.sum === Math.round((r0.pettySum+r0.monthTotal+r0.claim)*100)/100, r0);
    ok('差额 = 一万 - 合计', r0.diff === Math.round((10000-r0.sum)*100)/100, r0);
    const bodyTxt0 = (await page.textContent('#reconcile-body') || '');
    ok('明细里显示 missing 警告', bodyTxt0.includes('Yang') && bodyTxt0.includes('还没设起点'), bodyTxt0.slice(0,300));

    console.log('\n【20b】记一笔待claim（上个月的历史欠账），数字要正确联动');
    await page.evaluate(()=>reconcileOpenAdd());
    await until(() => page.evaluate(() => {
      const el = document.getElementById('modal-reconcile-add');
      return !!el && el.classList.contains('open');
    }), { what: '对账弹窗打开' });
    await page.fill('#reconcile-add-amount', '3123.45');
    await page.fill('#reconcile-add-note-input', '上个月开销，还没claim');
    await page.evaluate(()=>reconcileSubmit());
    await page.waitForTimeout(1200);
    const r1 = await page.evaluate(()=>reconcileCompute());
    ok('待claim 变成 3123.45', r1.claim===3123.45, r1.claim);
    ok('合计跟着涨了 3123.45', Math.round((r1.sum-r0.sum)*100)/100===3123.45, [r0.sum, r1.sum]);
    ok('差额跟着少了 3123.45（离一万更近了）',
       Math.round((r0.diff-r1.diff)*100)/100===3123.45, [r0.diff, r1.diff]);
    const bodyTxt1 = (await page.textContent('#reconcile-body') || '');
    ok('明细里的历史记录带备注', bodyTxt1.includes('上个月开销，还没claim'), bodyTxt1.slice(0,400));

    console.log('\n【20c】0 不许记——闸门要挡住，不能留一条没意义的历史');
    await page.evaluate(()=>reconcileOpenAdd());
    await until(() => page.evaluate(() => {
      const el = document.getElementById('modal-reconcile-add');
      return !!el && el.classList.contains('open');
    }), { what: '对账弹窗打开' });
    await page.fill('#reconcile-add-amount', '0');
    await page.evaluate(()=>reconcileSubmit());
    await page.waitForTimeout(500);
    ok('0 被挡下来，弹窗还开着（没当成保存成功关掉）',
       await page.locator('#modal-reconcile-add').isVisible());
    ok('总数没被 0 打扰', (await page.evaluate(()=>reconcileCompute())).claim===3123.45);
    await page.evaluate(()=>closeModal('modal-reconcile-add'));

    console.log('\n【20d】撤销：只撤最后一笔，数字退回去');
    await page.evaluate(()=>reconcileUndo());
    await page.waitForTimeout(1000);
    const r2 = await page.evaluate(()=>reconcileCompute());
    ok('撤销后待claim退回 0', r2.claim===0, r2.claim);
    ok('合计也退回去了', r2.sum===r0.sum, [r0.sum, r2.sum]);

    console.log('\n【20d2】claim 回来了不许在这边再记一笔——同一笔钱不能数两次');
    // 2026-08-09 做过一版「顺手记进自己账户」的勾选框，当天撤掉：butler 那边
    // pendingClaimAdjust 收到负数时，已经自动给 Yang 的备用金记一笔等额加款
    //（butler-bot/src/handlers/pending_claim.js），而首屏「公司」那张卡显示的就是
    // Yang 的余额——钱已经回到公司户口了。再在 App 这边记一笔收入就是重复计账，
    // 而且是那种月底对账才会发现、发现了也查不出哪来的错。
    // 这条守的是「别再长回来」：弹窗里不许出现任何往账户记账的入口。
    {
      await page.evaluate(()=>reconcileOpenAdd());
      await until(() => page.evaluate(() => {
        const el = document.getElementById('modal-reconcile-add');
        return !!el && el.classList.contains('open');
      }), { what: '对账弹窗打开' });
      await page.fill('#reconcile-add-amount', '-500');
      await page.waitForTimeout(200);
      ok('弹窗里没有「记进我的账户」那块（重复计账的入口不许回来）',
         await page.evaluate(()=>!document.getElementById('reconcile-transfer-row')));
      const before = await page.evaluate(()=>data.transactions.length);
      await page.evaluate(()=>reconcileSubmit());
      await page.waitForTimeout(1200);
      ok('待claim 扣掉了 500', (await page.evaluate(()=>reconcileCompute())).claim === -500);
      ok('本机账本一笔都没多（钱由服务端镜像进 Yang，不在这边记）',
         (await page.evaluate(()=>data.transactions.length)) === before,
         [before, await page.evaluate(()=>data.transactions.length)]);
      ok('也没有留下 claimBack 标记的旧记录',
         await page.evaluate(()=>!data.transactions.some(t=>t.claimBack)));
      await page.evaluate(()=>reconcileUndo());
      await page.waitForTimeout(900);
      ok('撤销后待claim退回 0', (await page.evaluate(()=>reconcileCompute())).claim === 0);
    }

    console.log('\n【20e】首屏「对账」卡：数字跟明细一致，missing 也要写出来');
    await page.evaluate(()=>closeModal('modal-reconcile'));
    // 前面几步一路操作弹窗，没保证还站在「概览」这个 tab 上——卡片藏在这个 tab 底下，
    // tab 本身不在当前显示时，卡片就算 innerHTML 是对的，isVisible() 也会是 false
    // （这不是 bug，是「你压根没在看那一屏」）。显式切回去，跟真实操作路径一致。
    await page.evaluate(()=>switchTab('overview'));
    await page.evaluate(()=>renderOverview());
    await page.waitForTimeout(300);
    const cardVisible = await page.locator('#ov-reconcile').isVisible();
    ok('公司账户下卡片出现', cardVisible, cardVisible);
    const cardTxt = (await page.textContent('#ov-reconcile') || '').replace(/\s+/g,' ');
    ok('卡片上的合计数字跟明细算的一致', cardTxt.includes(String(r2.sum.toFixed(2))), cardTxt);
    ok('卡片也点名 Yang 没设起点', cardTxt.includes('Yang') && cardTxt.includes('还没设起点'), cardTxt);

    console.log('\n【20f】切到私人账户：卡不出现');
    await page.evaluate(()=>{
      const a = data.accounts.find(x=>!x.isCompany);
      switchAccount(a.id);
    });
    await page.waitForTimeout(300);
    ok('私人账户下对账卡不出现', !(await page.locator('#ov-reconcile').isVisible()));
  }

  ok('全程无 JS 报错', errs.length===0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 场景二：SDK 正常加载时，云同步路径没被上面的兜底改坏 ----------
{
  const ctx = await browser.newContext();
  await ctx.addInitScript(() => {
    const calls = window.__fb = { init:0, authCbs:0 };
    const fakeAuth = { onAuthStateChanged(cb){ calls.authCbs++; setTimeout(()=>cb(null),0); },
      signInWithPopup(){return Promise.resolve();}, signOut(){return Promise.resolve();} };
    function auth(){ return fakeAuth; }
    auth.GoogleAuthProvider = function(){};
    window.firebase = { initializeApp(){calls.init++;}, auth,
      firestore: Object.assign(()=>({collection:()=>({doc:()=>({set:async()=>{},get:async()=>({exists:false})})})}),
        {FieldValue:{serverTimestamp:()=>null}}) };
  });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e=>errs.push(e.message));
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`) ? r.continue() : r.abort('failed'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  console.log('\n【7】Firebase SDK 正常时，云同步照常初始化');
  const st = await page.evaluate(()=>({a:cloudAvailable, auth:!!auth, db:!!db, fb:window.__fb}));
  ok('cloudAvailable = true', st.a===true, st);
  ok('auth / db 都拿到', st.auth && st.db, st);
  ok('initializeApp 调用 1 次', st.fb.init===1, st.fb);
  ok('登录状态监听照常注册', st.fb.authCbs===1, st.fb);
  ok('无 JS 报错', errs.length===0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【22】从公司账本找回某人本月记的账 ----------
// 2026-08-13 用户：Yang 一直用同事版记账，改用主 App 后要「把同事 app yang 的记录
// 同步来主 App」。这一组守住三条：拉回来的一定带 recordId 且标成 sent（少了会被当成
// 还没报过，一编辑就再送一次账本、金额翻倍）、已经有的不重复加、这个动作只拉不推。
{
  console.log('\n【22】从公司账本找回某人本月记的账');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e=>errs.push(e.message));
  const posted = [];
  const serverBook = []; let recSeq = 0;
  const todayStr = new Date().toISOString().slice(0,10);   // 上面那个在别的区块作用域里，这边自己来一份
  await ctx.route('**/*', async route => {
    const u = route.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return route.continue();
    if (!u.startsWith(BUTLER)) return route.abort('failed');   // 外部网域一律挡掉
    const h = { 'Access-Control-Allow-Origin': '*' };
    if (route.request().method() === 'GET') {
      return route.fulfill({ status:200, contentType:'application/json', headers:h,
        body: JSON.stringify({ categories:['Lunch','Store'], plateCategories:[],
          mealCategories:[{label:'Lunch', bossRaw:'老板午餐'}],
          people:[{code:'Boss',label:'Boss'},
                  {code:'Seryi',label:'Seryi',ownMeals:['Breakfast','Lunch','Dinner']},
                  {code:'Yang',label:'Yang',ownMeals:['Breakfast','Lunch','Dinner']}] }) });
    }
    const req = JSON.parse(route.request().postData() || '{}');
    posted.push(req);
    if (req.action === 'mine') {
      const who = req.reporter || 'Boss';
      const rows = serverBook.filter(r => r.reporter === who).map(r => ({
        id: r.id, date: todayStr, categoryEn: r.categoryEn,
        billNo: r.refTag, side: r.person === 'Boss' ? 'boss' : 'assist',
        amountUsd: r.amountUsd, note: null,
      }));
      return route.fulfill({ status:200, contentType:'application/json', headers:h,
        body: JSON.stringify({ status:'ok', reporter: who, records: rows }) });
    }
    if (req.action) return route.fulfill({ status:200, contentType:'application/json', headers:h,
      body: JSON.stringify({ status:'ok' }) });
    // 记一笔：照 butler 的规则算归属（自己吃的正餐算自己，其余算 Boss）
    const cat = String(req.items?.[0]?.categoryRaw || '');
    const person = (!/老板|boss/i.test(cat) && ['Breakfast','Lunch','Dinner'].includes(cat))
      ? req.reporter : 'Boss';
    const id = 'rec' + (++recSeq);
    serverBook.push({ id, person, reporter: req.reporter, categoryEn: cat,
                      refTag: String(recSeq), amountUsd: Number(req.items?.[0]?.amount) || 0 });
    return route.fulfill({ status:200, contentType:'application/json', headers:h,
      body: JSON.stringify({ status:'ok', records:[{ id, person, refTag:String(recSeq) }], total:0 }) });
  });
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_companyToken', 'boss-token');
    const acc = data.accounts[0]; acc.isCompany = true; saveData();
  });
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 重新启动完成' });

  // 先用 Seryi 的名义记两笔进假账本，再清掉本机记录，模拟「换了台手机/换了个 App」
  for (const [amt, cat] of [['4.49','Lunch'], ['20','Store']]) {
    await page.evaluate(()=>showAddTx());
    await until(() => page.evaluate(() => {
      const m = document.getElementById('modal-add-tx');
      return !!m && m.classList.contains('open') && !!document.getElementById('tx-amount');
    }), { what: '记账弹窗打开' });
    await page.fill('#tx-amount', amt);
    await page.selectOption('#tx-company-category', cat);
    await page.selectOption('#tx-company-reporter', 'Seryi');
    const n = posted.length;
    await page.evaluate(()=>saveTx());
    await until(() => posted.length > n, { what: '这一笔送到服务端' });
    await page.waitForTimeout(120);
  }
  await page.evaluate(()=>{ data.transactions = []; saveData(); });
  ok('前提：本机清单已经清空', await page.evaluate(()=>data.transactions.length)===0);

  // 「记一笔」的请求带 items，mine/edit/delete 都不带——用它数 add 最直接
  const addsBefore = posted.filter(x=>x.items).length;
  await page.evaluate(()=>{
    document.getElementById('import-reporter-select').value = 'Seryi';
    return importMyCompanyRecords();
  });
  await page.waitForTimeout(400);
  const txs = await page.evaluate(()=>data.transactions);
  ok('找回两笔', txs.length===2, txs.length);
  ok('金额对得上', JSON.stringify(txs.map(t=>t.amount).sort())===JSON.stringify([20,4.49].sort()), txs.map(t=>t.amount));
  ok('每一笔都带着账本那条的 id（删除/去重都靠它）',
     txs.every(t=>t.company && t.company.recordId), txs.map(t=>t.company?.recordId));
  ok('每一笔都标成 sent（不标的话一编辑就会再送一次、金额翻倍）',
     txs.every(t=>t.company && t.company.status==='sent'), txs.map(t=>t.company?.status));
  ok('报账人记成 Seryi', txs.every(t=>t.company?.reporter==='Seryi'), txs.map(t=>t.company?.reporter));
  ok('自己吃的午餐算他自己、Store 算 Boss',
     txs.some(t=>t.company?.person==='Seryi') && txs.some(t=>t.company?.person==='Boss'),
     txs.map(t=>t.company?.person));
  ok('只拉不推：没往账本写任何东西',
     posted.filter(x=>x.items).length===addsBefore,
     [posted.filter(x=>x.items).length, addsBefore]);

  // 再按一次不该变成四笔
  await page.evaluate(()=>importMyCompanyRecords());
  await page.waitForTimeout(400);
  ok('再按一次不会重复（还是两笔）', await page.evaluate(()=>data.transactions.length)===2,
     await page.evaluate(()=>data.transactions.length));
  ok('无 JS 报错', errs.length===0, errs);
  await ctx.close();
}

// ---------- 【21】老板账：把 butler 中央账本同步下来 ----------
// 2026-09-11 改造：同事记的老板账原本走 Firestore 投递箱（他写一份、老板收一份，
// 两边各存各算，对不上账）。现在 butler 那本是唯一真相，这里只负责同步下来。
//
// 要守的都是「静静出错」的那几种：
//   · 同一笔同步两次不能变两笔（这是旧版栽过最多次的坑）
//   · 账本里改了、删了，本机要跟上（删了不跟＝账目多一笔，永远对不平）
//   · **只能动账本来的那些**——老板自己手记的账不许被这条路删掉（对照组）
//   · 老板在 App 里删/改：先动账本，账本没成功就不许动本机（不留分叉）
console.log('\n【21】老板账：把 butler 中央账本同步下来');
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e=>errs.push(e.message));
  page.on('dialog', d => d.accept());

  // 假 butler：ledger 回 book[month]，photo 回一张 1×1 的图。
  // fail = true 模拟连不上（用来验「账本没删成就不许删本机」）。
  const book = { '2026-08': [], '2026-09': [] };
  const api = { fail: false, editFail: false, deleteFail: false, calls: [] };
  const PNG1 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (!u.includes('/boss-expense')) return r.abort('failed');
    if (api.fail) return r.abort('failed');
    const req = JSON.parse(r.request().postData() || '{}');
    api.calls.push(req);
    const h = { 'Access-Control-Allow-Origin': '*' };
    const json = (o, st=200) => r.fulfill({ status:st, contentType:'application/json',
      headers:h, body: JSON.stringify(o) });
    if (req.action === 'ledger') return json({ status:'ok', month:req.month,
      records: book[req.month] || [] });
    if (req.action === 'photo') return json({ status:'ok', path:req.path,
      mime:'image/png', base64: PNG1 });
    if (req.action === 'delete') {
      if (api.deleteFail) return json({ status:'error', message:'假服务端故意不给删' }, 400);
      for (const m of Object.keys(book)) book[m] = book[m].filter(x => x.id !== req.recordId);
      return json({ status:'ok' });
    }
    if (req.action === 'edit') {
      if (api.editFail) return json({ status:'error', message:'假服务端故意不给改' }, 400);
      for (const m of Object.keys(book)) {
        const hit = (book[m] || []).find(x => x.id === req.recordId);
        if (hit) Object.assign(hit, { amount:req.amount, date:req.date,
          description:req.description, type:req.type });
      }
      return json({ status:'ok' });
    }
    return json({ status:'error', message:'假服务端不认得：' + req.action }, 400);
  });
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  // 钥匙：这条路靠它认身份（跟公司报账同一把）
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_companyToken', 'boss-token');
    // 照片备份走 users/{uid}/attachments，给个空壳免得 uploadAttachmentToCloud 报错
    cloudAvailable = true; currentUser = { uid:'boss' };
    db = { collection: () => ({ doc: () => ({ collection: () => ({ doc: () => ({ set: async () => {} }) }) }) }) };
  });

  const nowMonth = await page.evaluate(() => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
  });
  const today = await page.evaluate(() => today());
  book[nowMonth] = book[nowMonth] || [];
  const fetchNow = () => page.evaluate(() => fetchInbox());

  const bossAcc = await page.evaluate(() => getInboxAccountId());
  ok('默认收进 Boss（USD）那个账户', bossAcc === 'acc_boss', bossAcc);

  // ---- 收一笔 ----
  book[nowMonth] = [{ id:'r1', srcId:'s1', date: today, reporter:'Seryi', type:'expense',
    amount:12.34, currency:'USD', categoryId:'cat_food', description:'老板的咖啡',
    photoPath:null, createdAt:'2026-09-11T00:00:00.000Z' }];
  await fetchNow(); await page.waitForTimeout(300);
  let tx = await page.evaluate(() => data.transactions.find(t => t.id === 'bl_r1'));
  ok('收进来了，id 对得回账本那一条', !!tx, tx);
  ok('金额原样', tx?.amount === 12.34, tx?.amount);
  ok('进了指定账户', tx?.accountId === 'acc_boss', tx?.accountId);
  ok('记下是谁记的', tx?.fromStaff?.by === 'Seryi', tx?.fromStaff);
  ok('记下对应账本里哪一条（改/删要靠它找回去）',
     tx?.bossRec?.id === 'r1' && tx?.bossRec?.month === nowMonth, tx?.bossRec);
  ok('列表上标出「Seryi记的」',
     (await page.evaluate(() => staffTxNote(data.transactions.find(t=>t.id==='bl_r1')))).includes('Seryi'));

  // ---- 再同步一次：不能变两笔 ----
  await fetchNow(); await page.waitForTimeout(300);
  ok('同步两次还是一笔，不是两笔',
     await page.evaluate(() => data.transactions.filter(t => t.id === 'bl_r1').length) === 1);

  // ---- 账本里改了金额：本机要跟上 ----
  book[nowMonth][0].amount = 20;
  book[nowMonth][0].description = '老板的咖啡（改过）';
  await fetchNow(); await page.waitForTimeout(300);
  tx = await page.evaluate(() => data.transactions.find(t => t.id === 'bl_r1'));
  ok('账本改了金额，本机跟着改', tx?.amount === 20, tx?.amount);
  ok('描述也跟着改', String(tx?.description).includes('改过'), tx?.description);

  // ---- 老板标过「已付清」：不许被同步冲掉（那是他这边的状态，账本不知道）----
  await page.evaluate(() => {
    const t = data.transactions.find(x => x.id === 'bl_r1');
    t.fromStaff = Object.assign({}, t.fromStaff, { paidAt: 1757400000000 });
    saveData();
  });
  await fetchNow(); await page.waitForTimeout(300);
  ok('已付清的标记不会被同步冲掉（冲掉就会重复付一次钱）',
     await page.evaluate(() =>
       data.transactions.find(t => t.id === 'bl_r1').fromStaff.paidAt) === 1757400000000);

  // ---- 账本里那条没了：本机要删掉，而且落墓碑 ----
  book[nowMonth] = [];
  await fetchNow(); await page.waitForTimeout(300);
  ok('账本里删了，本机也删掉',
     (await page.evaluate(() => data.transactions.some(t => t.id === 'bl_r1'))) === false);
  ok('落了墓碑（不落的话云端旧快照一合并又并回来）',
     await page.evaluate(() => (data.deletedTxIds || []).some(d => d.id === 'bl_r1')));

  // ---- 改了「收件收进哪个账户」：已经收下来的不许被搬走 ----
  // 用户出国会另开一个账户（例如「日本行程」）再把收件账户改过去。已经收在 Boss
  // 账户里的旧记录如果跟着被搬进新账户，两个月的账当场混在一起——而且他不会想到
  // 是「改了一个下拉」造成的。所以：收进哪个账户只在第一次收的时候决定。
  book[nowMonth] = [{ id:'r9', srcId:'s9', date: today, reporter:'Kuang', type:'expense',
    amount:7, currency:'USD', categoryId:'cat_food', description:'出国前记的',
    photoPath:null, createdAt:'2026-09-11T00:00:00.000Z' }];
  await fetchNow(); await page.waitForTimeout(300);
  ok('先收进原本那个账户',
     await page.evaluate(() => (data.transactions.find(t=>t.id==='bl_r9')||{}).accountId) === 'acc_boss');
  const newAccId = await page.evaluate(() => {
    const a = { id:'acc_trip_jp', name:'日本行程', currency:'JPY', balance:0 };
    data.accounts.push(a);
    setInboxAccount('acc_trip_jp');
    return getInboxAccountId();
  });
  ok('收件账户确实改过去了', newAccId === 'acc_trip_jp', newAccId);
  await fetchNow(); await page.waitForTimeout(300);
  ok('改了收件账户之后，已经收下来的那笔留在原账户（不会被搬走）',
     await page.evaluate(() => (data.transactions.find(t=>t.id==='bl_r9')||{}).accountId) === 'acc_boss');
  // 对照组：新的一笔要进新账户，否则「改那个下拉」就完全没作用了
  book[nowMonth].push({ id:'r10', srcId:'s10', date: today, reporter:'Kuang', type:'expense',
    amount:9, currency:'JPY', categoryId:'cat_food', description:'出国后记的',
    photoPath:null, createdAt:'2026-09-11T00:00:00.000Z' });
  await fetchNow(); await page.waitForTimeout(300);
  ok('对照组：改完之后新收的那笔进新账户',
     await page.evaluate(() => (data.transactions.find(t=>t.id==='bl_r10')||{}).accountId) === 'acc_trip_jp');
  await page.evaluate(() => setInboxAccount('acc_boss'));
  book[nowMonth] = [];
  await fetchNow(); await page.waitForTimeout(300);

  // ---- 对照组：老板自己手记的账，绝不能被这条路删掉 ----
  await page.evaluate(() => {
    data.transactions.push({ id:'own1', accountId:'acc_boss', amount:99, type:'expense',
      categoryId:'cat_food', date: today(), description:'我自己记的' });
    saveData();
  });
  await fetchNow(); await page.waitForTimeout(300);
  ok('对照组：老板自己手记的账不受影响（账本里没有它，也不许删）',
     await page.evaluate(() => data.transactions.some(t => t.id === 'own1')));

  // ---- 收据照片：账本里有 photoPath 就取回来存成附件 ----
  book[nowMonth] = [{ id:'r2', srcId:'s2', date: today, reporter:'Kuang', type:'expense',
    amount:8, currency:'USD', categoryId:'cat_food', description:'带收据的',
    photoPath:'data/boss-expenses/photos/x.png', createdAt:'2026-09-11T00:00:00.000Z' }];
  await fetchNow();
  await until(() => page.evaluate(() =>
    !!(data.transactions.find(t => t.id === 'bl_r2') || {}).attachmentId),
    { what: '收据照片取回来' });
  ok('照片取回来了，挂在那笔账上（月底账单的凭证页就靠它）',
     await page.evaluate(() =>
       (data.transactions.find(t => t.id === 'bl_r2') || {}).attachmentId === 'att_bl_r2'));
  const photoCalls = api.calls.filter(c => c.action === 'photo').length;
  await fetchNow(); await page.waitForTimeout(400);
  ok('已经有图就不重复拉（每次开 App 都重拉一遍是白等）',
     api.calls.filter(c => c.action === 'photo').length === photoCalls, photoCalls);

  // ---- 老板在 App 里删一笔：先删账本，账本没删成就不许动本机 ----
  await page.evaluate(() => { window.confirm = () => true; });
  api.deleteFail = true;
  await page.evaluate(() => deleteTxById('bl_r2'));
  await page.waitForTimeout(300);
  ok('账本没删成时，本机那笔留着（不留「本机没了、账本还在」）',
     await page.evaluate(() => data.transactions.some(t => t.id === 'bl_r2')));
  api.deleteFail = false;
  await page.evaluate(() => deleteTxById('bl_r2'));
  await page.waitForTimeout(300);
  ok('账本删成了，本机才跟着删',
     (await page.evaluate(() => data.transactions.some(t => t.id === 'bl_r2'))) === false);
  ok('账本那边真的少了那一条', (book[nowMonth] || []).length === 0, book[nowMonth]);

  // ---- 老板改一笔：账本没改成要回退，不留分叉 ----
  book[nowMonth] = [{ id:'r3', srcId:'s3', date: today, reporter:'Seryi', type:'expense',
    amount:30, currency:'USD', categoryId:'cat_food', description:'原本的',
    photoPath:null, createdAt:'2026-09-11T00:00:00.000Z' }];
  await fetchNow(); await page.waitForTimeout(300);
  api.editFail = true;
  await page.evaluate(() => {
    editTx('bl_r3');
    document.getElementById('tx-amount').value = '55';
    saveTx();
  });
  await until(() => page.evaluate(() =>
    (data.transactions.find(t => t.id === 'bl_r3') || {}).amount === 30),
    { what: '改不成时回退成原样' });
  ok('账本没改成：本机这笔回退成原样（不留「本机改了、账本还是旧的」）',
     await page.evaluate(() => data.transactions.find(t => t.id === 'bl_r3').amount) === 30);
  api.editFail = false;
  await page.evaluate(() => {
    editTx('bl_r3');
    document.getElementById('tx-amount').value = '55';
    saveTx();
  });
  await page.waitForTimeout(400);
  ok('账本改成了，本机就是新的金额',
     await page.evaluate(() => data.transactions.find(t => t.id === 'bl_r3').amount) === 55);
  ok('账本那边也是新的金额（两边不会分叉）', book[nowMonth][0].amount === 55, book[nowMonth][0]);

  // ---- 连不上：不许把本机已经收下来的账清掉 ----
  const nBeforeOffline = await page.evaluate(() => data.transactions.length);
  api.fail = true;
  await page.evaluate(() => fetchInbox({ loud:true }));
  await page.waitForTimeout(400);
  ok('连不上时，本机的账一笔都没少（拉不到 ≠ 账本空了）',
     await page.evaluate(() => data.transactions.length) === nBeforeOffline,
     { before: nBeforeOffline, after: await page.evaluate(() => data.transactions.length) });
  api.fail = false;
  // ---- 该付同事多少：投递箱这些是他们垫的钱 ----
  await page.evaluate(() => {
    // 重来一份干净的：两个人、三笔垫付，外加一笔老板自己记的（不该算进去）
    data.transactions = [
      { id:'ix_p1', accountId:'acc_boss', amount:10, type:'expense', categoryId:'cat_food',
        date:'2026-08-01', fromStaff:{ by:'Seryi', at:1 } },
      { id:'ix_p2', accountId:'acc_boss', amount:5.5, type:'expense', categoryId:'cat_food',
        date:'2026-08-02', fromStaff:{ by:'Seryi', at:1 } },
      { id:'ix_p3', accountId:'acc_boss', amount:7, type:'expense', categoryId:'cat_food',
        date:'2026-08-03', fromStaff:{ by:'Kuang', at:1 } },
      // 老板给的现金＝钱进同事口袋，不是垫付，不能算进「该付他多少」
      { id:'ix_p4', accountId:'acc_boss', amount:50, type:'income', categoryId:'cat_other_inc',
        date:'2026-08-04', fromStaff:{ by:'Seryi', at:1 } },
      // 老板自己记的那笔跟投递箱无关
      { id:'own1', accountId:'acc_boss', amount:99, type:'expense', categoryId:'cat_food',
        date:'2026-08-05' },
    ];
    renderInboxOwed();
  });
  let owed = await page.evaluate(() => inboxOwedByPerson());
  ok('按人分开算', owed.length === 2, owed);
  ok('Seryi 垫了 15.50（两笔）',
     owed[0].who === 'Seryi' && owed[0].total === 15.5 && owed[0].count === 2, owed[0]);
  ok('Kuang 垫了 7.00', owed[1].who === 'Kuang' && owed[1].total === 7, owed[1]);
  ok('老板自己记的那笔不算进去',
     owed.reduce((n, r) => n + r.total, 0) === 22.5, owed);
  const owedHtml = await page.innerHTML('#inbox-owed');
  ok('画出来了，写着人名和金额',
     owedHtml.includes('Seryi') && owedHtml.includes('15.50'), owedHtml.slice(0, 300));

  // 「已付」只盖时间戳：金额一分不动、也不会新增一笔支出（那会把同一笔钱数两次）
  // 直接把 confirm 打桩成「按了确定」。不用 Playwright 的 dialog 事件——
  // 这一页别处已经挂过 dialog 处理，两个都去 accept 会互相打架。
  await page.evaluate(() => { window.confirm = () => true; });
  const beforeN = await page.evaluate(() => data.transactions.length);
  const beforeSum = await page.evaluate(() =>
    data.transactions.filter(t=>t.type==='expense').reduce((n,t)=>n+t.amount,0));
  await page.evaluate(() => inboxMarkPaid(0));
  await page.waitForTimeout(200);
  owed = await page.evaluate(() => inboxOwedByPerson());
  ok('标了已付之后 Seryi 不再出现', !owed.some(r => r.who === 'Seryi'), owed);
  ok('Kuang 的 7.00 不受影响', owed.length === 1 && owed[0].total === 7, owed);
  ok('没有新增任何记录', await page.evaluate(() => data.transactions.length) === beforeN);
  ok('支出总额一分没变（不是又记一笔）',
     await page.evaluate(() =>
       data.transactions.filter(t=>t.type==='expense').reduce((n,t)=>n+t.amount,0)) === beforeSum);
  ok('那两笔身上盖了 paidAt',
     await page.evaluate(() =>
       ['ix_p1','ix_p2'].every(id => !!data.transactions.find(t=>t.id===id).fromStaff.paidAt)));

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【23】换机准备：把只存在这台手机的几样列得出来 ----------
{
  console.log('\n【23】换机准备：公司密钥 / AI key / 交易密码要列得出来');
  // 为什么要验：这三样的正本在 Cloudflare 的 secret 里，谁都读不回来；输入框又是
  // password 型的、不回填。这块要是列不出来，用户换机之后就真的只能全部重新申请。
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_companyToken', 'company-key-abc');
    localStorage.setItem('expenseTracker_aiKey_qwen', 'qwen-key-xyz');
    localStorage.setItem('tradingAnalyzerPw', 'ibkr-pw-789');
  });
  await page.evaluate(()=>switchTab('settings'));
  // 换机准备 2026-09-13 起收在「更多设置」里，默认折起来——先展开，否则底下
  // 那个按钮点不到（Playwright 会等它可见然后超时）。
  await page.click('#more-settings-toggle');
  await page.waitForTimeout(150);
  // 展开失败的话，下面每一次 page.click 都会卡到超时、整份自检直接中断（看不出是哪红的）。
  // 所以先断言一次、断言不过就干脆利落地收场。
  const moreOpen = await page.locator('#migrate-toggle').isVisible();
  ok('「更多设置」展开之后，换机准备那块点得到', moreOpen);
  if(!moreOpen){ await ctx.close(); } else {
  ok('没点开之前不显示', !(await page.locator('#migrate-keys').isVisible()));

  await page.click('#migrate-toggle');
  await page.waitForTimeout(200);
  const shown = (await page.textContent('#migrate-keys')) || '';
  ok('列出公司报账密钥', shown.includes('company-key-abc'), shown.slice(0,200));
  ok('列出 AI key', shown.includes('qwen-key-xyz'), shown.slice(0,200));
  ok('列出交易分析器密码', shown.includes('ibkr-pw-789'), shown.slice(0,200));
  // 光给一串字没用——他要知道新手机填到哪里去
  ok('每一样都写了新手机填在哪', (shown.match(/新手机/g) || []).length >= 3, shown.slice(0,300));

  // 收起来要真的清掉，别留在 DOM 里让人截图时误拍进去
  await page.click('#migrate-toggle');
  await page.waitForTimeout(200);
  ok('收起来之后不显示', !(await page.locator('#migrate-keys').isVisible()));
  ok('收起来之后 DOM 里也不留',
     !((await page.evaluate(() => document.getElementById('migrate-keys').innerHTML)) || '').includes('company-key-abc'));

  // 没设过的那几样要说「不用抄」，不能显示成空白让人以为坏了
  await page.evaluate(() => { localStorage.removeItem('tradingAnalyzerPw'); });
  await page.click('#migrate-toggle');
  await page.waitForTimeout(200);
  const shown2 = (await page.textContent('#migrate-keys')) || '';
  ok('没设过的写明「不用抄」', shown2.includes('不用抄'), shown2.slice(0,300));
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
  }
}

// ---------- 【24】清单空的时候要说清楚「为什么空」 ----------
{
  console.log('\n【24】空清单：分清「真的没记」和「这台设备没接上云端」');
  // 为什么要验：2026-08-23 用户在备用机上看到一片空白，第一反应是「记录丢了」。
  // 帐其实好好在云端，差的只是那台设备没登录。空清单只写「这个月还没有记录」，
  // 等于把一个一键可解的问题伪装成数据丢失。
  const ctx = await browser.newContext();
    // 只放行本地那台 http server：CI 的 runner 有外网，Firebase SDK 会真的从 gstatic
  // 载进来、把 cloudAvailable / db / currentUser 抢回去，本地沙盒却连不出去——同一份
  // 测试在两边跑出不同结果（2026-08-24 就是这样 CI 红、本地绿）。这两组要自己摆布
  // 云同步的状态，所以把外网整个掐掉，两边环境一致。
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  const emptyText = async () => (await page.textContent('#tx-list')) || '';

  // ① 连得上云端、没登录 → 要说「没登录」，还要给得出登录按钮
  await page.evaluate(() => { cloudAvailable = true; currentUser = null; switchTab('transactions'); renderTxList(); });
  let t = await emptyText();
  ok('没登录时说明帐在云端', t.includes('还没登录'), t.slice(0,160));
  ok('没登录时给得出登录按钮',
     await page.locator('#tx-list button:has-text("登录")').count() > 0);

  // ② 登录了但云端也空 → 要把当前帐号显示出来（登错帐号是最常见的原因）
  await page.evaluate(() => { currentUser = { email:'someone@example.com' }; renderTxList(); });
  t = await emptyText();
  ok('登录后显示当前帐号', t.includes('someone@example.com'), t.slice(0,160));
  ok('登录后不再叫人去登录', !t.includes('还没登录'), t.slice(0,160));

  // ③ 连不上 Google → 别叫人重记一遍（重记会变成两笔）
  await page.evaluate(() => { cloudAvailable = false; currentUser = null; renderTxList(); });
  t = await emptyText();
  ok('连不上时叫人别急着重记', t.includes('别重记'), t.slice(0,160));
  ok('连不上时不叫人去登录（登不了）', !t.includes('还没登录'), t.slice(0,160));

  // ④ 有记录时不要出现这些话
  await page.evaluate(() => {
    cloudAvailable = true; currentUser = null;
    const acc = data.accounts[0];
    data.transactions.push({ id:'t_hint', accountId:acc.id, type:'expense', amount:1,
      date:new Date().toISOString().slice(0,10), categoryId:(data.categories[0]||{}).id, desc:'' });
    saveData(); renderTxList();
  });
  t = await emptyText();
  ok('有记录时不显示这些提示', !t.includes('还没登录') && !t.includes('别重记'), t.slice(0,160));
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【25】拉云端失败时，绝不许把本机这份推上去覆盖 ----------
{
  console.log('\n【25】没成功读到云端，就一次都不许往上推（推上去=整份覆盖）');
  // 这一组守的是**丢账**那条路，不是显示问题：saveToCloud 是 .set 整份 payload，
  // 不是合并。开 App → 拉云端失败 → data 还是空的 → 随手记一笔 → 空的那份盖掉云端 →
  // 从此每台设备拉下来都是空的，并集合并也救不回来（空 ∪ 空 还是空）。
  // 2026-08-24 用户回报「主机 Chrome 里过往记录一笔都没有」之后补的。
  const ctx = await browser.newContext();
    // 只放行本地那台 http server：CI 的 runner 有外网，Firebase SDK 会真的从 gstatic
  // 载进来、把 cloudAvailable / db / currentUser 抢回去，本地沙盒却连不出去——同一份
  // 测试在两边跑出不同结果（2026-08-24 就是这样 CI 红、本地绿）。这两组要自己摆布
  // 云同步的状态，所以把外网整个掐掉，两边环境一致。
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // 装一个假的 Firestore：记下每一次 set 上去的内容
  await page.evaluate(() => {
    window.__pushes = [];
    window.__pullMode = 'fail';          // 先演「拉不到」
    // saveToCloud 里会用 firebase.firestore.FieldValue.serverTimestamp()；
    // 沙盒里没载入 Firebase SDK，不打桩的话它抛错、被 saveToCloud 自己的 catch 吞掉，
    // 于是「没推上去」这件事会因为错的理由成立——假绿灯。
    window.firebase = { firestore: { FieldValue: { serverTimestamp: () => 'ts' } } };
    currentUser = { uid:'u1', email:'y@example.com' };
    cloudAvailable = true;
    cloudPulledOk = false;
    db = { collection: () => ({ doc: () => ({
      get: async () => {
        if(window.__pullMode === 'fail') throw new Error('unavailable');
        return { exists:true, data: () => ({ payload: JSON.stringify(window.__cloud) }) };
      },
      set: async (o) => { window.__pushes.push(JSON.parse(o.payload)); },
      collection: () => ({ doc: () => ({ set: async()=>{}, get: async()=>({exists:false}) }) }),
    }) }) };
  });

  // ① 拉失败之后记一笔：本机要存下来，但一个字都不许上传
  await page.evaluate(async () => { await syncFromCloud(); });
  await page.waitForTimeout(200);
  ok('拉失败后闸门是关着的', await page.evaluate(()=>cloudPulledOk === false));
  await page.evaluate(() => {
    const acc = data.accounts[0];
    data.transactions.push({ id:'t_local', accountId:acc.id, type:'expense', amount:9,
      date:new Date().toISOString().slice(0,10), categoryId:(data.categories[0]||{}).id, desc:'' });
    saveData();
  });
  await page.waitForTimeout(300);
  ok('拉失败后没有往云端推任何东西', await page.evaluate(()=>window.__pushes.length) === 0,
     await page.evaluate(()=>window.__pushes.length));
  ok('但本机确实存下来了（不是把这笔丢掉）',
     await page.evaluate(()=>JSON.parse(localStorage.getItem('expenseTracker_v2')).transactions.some(t=>t.id==='t_local')));

  // ② 云端恢复得上之后：拉下来要合并，且推上去的那份必须两边都在
  await page.evaluate(async () => {
    window.__cloud = { accounts:data.accounts, categories:data.categories, recurring:[],
      transactions:[{ id:'t_cloud', accountId:data.accounts[0].id, type:'expense', amount:5,
        date:new Date().toISOString().slice(0,10), categoryId:(data.categories[0]||{}).id, desc:'' }],
      deletedTxIds:[], currentAccountId:data.accounts[0].id };
    window.__pullMode = 'ok';
    await syncFromCloud();
  });
  await page.waitForTimeout(300);
  ok('拉成功后闸门打开', await page.evaluate(()=>cloudPulledOk === true));
  const pushed = await page.evaluate(()=>window.__pushes[window.__pushes.length-1]);
  const ids = (pushed?.transactions || []).map(t=>t.id);
  ok('推上去的那份带着云端原有那笔', ids.includes('t_cloud'), ids);
  ok('推上去的那份也带着刚才攒下的那笔', ids.includes('t_local'), ids);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【26】一台空设备的预设账户，不许把「公司账户」这个身份洗掉 ----------
{
  console.log('\n【26】空设备的预设账户不许盖掉云端的账户设定');
  // 账户和类别在 mergeById 里是「本机无条件盖过云端」。一台本机还空着的设备，data 是
  // 内建 DEFAULT_DATA，那份 acc_boss 身上没有 isCompany——它盖过云端之后「公司账户」
  // 这个身份就没了，而且会被推回云端：从此每台设备的公司账那块都不见了，私人记录却
  // 完好无损。2026-08-24 用户回报的正是这个症状。
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  const merged = await page.evaluate(() => {
    // 本机＝刚开机的空设备（内建预设，acc_boss 没有 isCompany）
    const fresh = JSON.parse(JSON.stringify(DEFAULT_DATA));
    // 云端＝他真正在用的那份：acc_boss 被设成公司账户、还改了名
    const cloud = JSON.parse(JSON.stringify(DEFAULT_DATA));
    cloud.accounts = cloud.accounts.map(a => a.id === 'acc_boss'
      ? { ...a, isCompany: true, name: '公司账' } : a);
    cloud.transactions = []; cloud.deletedTxIds = []; cloud.recurring = [];
    fresh.transactions = []; fresh.deletedTxIds = []; fresh.recurring = [];
    const out = mergeData(fresh, cloud);
    return out.accounts.find(a => a.id === 'acc_boss');
  });
  ok('公司账户的身份没被空设备洗掉', merged && merged.isCompany === true, merged);
  ok('账户名也保住了', merged && merged.name === '公司账', merged && merged.name);

  // 反过来：他自己按了「取消公司」，那是真的改动，必须赢过云端
  const afterOptOut = await page.evaluate(() => {
    const local = JSON.parse(JSON.stringify(DEFAULT_DATA));
    local.accounts = local.accounts.map(a => a.id === 'acc_boss'
      ? { ...a, name: '公司账' } : a);          // 动过名字＝不是原封不动的预设
    const cloud = JSON.parse(JSON.stringify(DEFAULT_DATA));
    cloud.accounts = cloud.accounts.map(a => a.id === 'acc_boss'
      ? { ...a, isCompany: true, name: '公司账' } : a);
    for(const d of [local, cloud]){ d.transactions=[]; d.deletedTxIds=[]; d.recurring=[]; }
    return mergeData(local, cloud).accounts.find(a => a.id === 'acc_boss');
  });
  ok('他自己取消公司时，本机那份仍然赢', afterOptOut && !afterOptOut.isCompany, afterOptOut);

  // 记录本身照旧取并集，不受这条影响
  const txIds = await page.evaluate(() => {
    const local = JSON.parse(JSON.stringify(DEFAULT_DATA));
    local.transactions = [{id:'t_a', accountId:'acc_boss', amount:1}];
    local.deletedTxIds = []; local.recurring = [];
    const cloud = JSON.parse(JSON.stringify(DEFAULT_DATA));
    cloud.transactions = [{id:'t_b', accountId:'acc_boss', amount:2}];
    cloud.deletedTxIds = []; cloud.recurring = [];
    return mergeData(local, cloud).transactions.map(t=>t.id).sort();
  });
  ok('记录仍然取并集（两边的都在）', JSON.stringify(txIds) === '["t_a","t_b"]', txIds);

  // 删掉的账户不许从云端并回来——用户 2026-08-24 回报「我没建，是无端端跑出来的
  // 两个公司账」，病根就是这个：账户删除没有墓碑，下次同步原样并回来，还被推给每台设备。
  const afterDelete = await page.evaluate(() => {
    const local = JSON.parse(JSON.stringify(DEFAULT_DATA));
    local.accounts = local.accounts.filter(a => a.id !== 'acc_boss');   // 这台删掉了
    local.deletedAccountIds = [{ id:'acc_boss', at: Date.now() }];
    local.transactions=[]; local.deletedTxIds=[]; local.recurring=[]; local.deletedCategoryIds=[];
    const cloud = JSON.parse(JSON.stringify(DEFAULT_DATA));   // 云端还留着
    cloud.transactions=[]; cloud.deletedTxIds=[]; cloud.recurring=[];
    cloud.deletedAccountIds=[]; cloud.deletedCategoryIds=[];
    const out = mergeData(local, cloud);
    return { ids: out.accounts.map(a=>a.id), tombs: (out.deletedAccountIds||[]).map(t=>t.id) };
  });
  ok('删掉的账户没有被云端并回来', !afterDelete.ids.includes('acc_boss'), afterDelete.ids);
  ok('没删的那个还在（不是把账户全清了）', afterDelete.ids.includes('acc_yang'), afterDelete.ids);
  ok('墓碑本身也跟着同步（其他设备才知道要删）',
     afterDelete.tombs.includes('acc_boss'), afterDelete.tombs);
  // 类别同理
  const catAfter = await page.evaluate(() => {
    const local = JSON.parse(JSON.stringify(DEFAULT_DATA));
    local.categories = local.categories.filter(c => c.id !== 'cat_food');
    local.deletedCategoryIds = [{ id:'cat_food', at: Date.now() }];
    local.transactions=[]; local.deletedTxIds=[]; local.recurring=[]; local.deletedAccountIds=[];
    const cloud = JSON.parse(JSON.stringify(DEFAULT_DATA));
    cloud.transactions=[]; cloud.deletedTxIds=[]; cloud.recurring=[];
    cloud.deletedAccountIds=[]; cloud.deletedCategoryIds=[];
    return mergeData(local, cloud).categories.map(c=>c.id);
  });
  ok('删掉的类别也没有被并回来', !catAfter.includes('cat_food'), catAfter.slice(0,4));
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【27】发给老板（billUpload 直送 /boss）----------
// 2026-08-27 新功能：账户明细 PDF 生成后旁边多一个「📤 发给老板」，直接 POST 到
// butler 的 /boss（action:billUpload），省掉「导出→存手机→开老板App→找文件→上传」。
// buildStatementPDF() 依赖 html2canvas / jsPDF 两个 CDN 库——这份自检的基线是把
// localhost 以外全部断掉（模拟白名单 WiFi），真去连 cdnjs 在这个环境里本来就连不上，
// 所以用 addInitScript 打两个最小桩替身：只实现 buildStatementPDF() 真正调用到的
// 几个方法（没有收据附件时用不到 addPage 之外的绘图细节），行为本身（发不发请求、
// 发的是什么、失败提示说什么）才是这份自检要守的，不是 PDF 渲染像不像。
const BOSS_API = 'https://butler-bot.jarixhew.workers.dev/boss';
function stubPdfLibs(ctx){
  return ctx.addInitScript(() => {
    window.__pdfSaves = 0;
    window.html2canvas = async () => ({
      width: 100, height: 100,
      toDataURL: () => 'data:image/jpeg;base64,ZmFrZQ=='
    });
    function FakeJsPDF(){}
    FakeJsPDF.prototype.internal = { pageSize: { getWidth: () => 210, getHeight: () => 297 } };
    // 记下每一张嵌进 PDF 的图（【30】要靠它量体积和像素尺寸；对 27 那几块无影响）
    window.__pdfImages = [];
    FakeJsPDF.prototype.addImage = function(d, fmt, x, y, w, h){
      window.__pdfImages.push({ d: String(d || ''), fmt, x, y, w, h });
    };
    FakeJsPDF.prototype.addPage = function(){};
    FakeJsPDF.prototype.setDrawColor = function(){};
    FakeJsPDF.prototype.setLineWidth = function(){};
    FakeJsPDF.prototype.rect = function(){};
    // 真实的 datauristring 会带 data:application/pdf;base64, 前缀——
    // sendStatementToBoss() 自己会 slice 掉，这里保留前缀正是为了验证那一步真的做了。
    FakeJsPDF.prototype.output = function(type){
      return type === 'datauristring' ? 'data:application/pdf;base64,ZmFrZXBkZg==' : '';
    };
    FakeJsPDF.prototype.save = function(){ window.__pdfSaves++; };  // 不触发真实下载
    window.jspdf = { jsPDF: FakeJsPDF };
  });
}
/** 挂路由：localhost 放行，/boss 按 bossMode 给假回应，其余（含另一个公司账 API）一律挡掉。 */
function mountBossRoutes(ctx, calls, bossModeRef){
  return ctx.route('**/*', async route => {
    const u = route.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return route.continue();
    // ⚠️ 要**精确**比对，不能用 startsWith：老板账那条路是 /boss-expense，
    // 它也以 /boss 开头——用前缀匹配会把它的请求一起收进 calls，
    // 下面那些「只发了一个请求」「action 是 billUpload」当场全红（2026-09-11 踩过）。
    if (u === BOSS_API || u.startsWith(BOSS_API + '?')) {
      calls.push(JSON.parse(route.request().postData() || '{}'));
      const h = { 'Access-Control-Allow-Origin': '*' };
      if (bossModeRef.v === '401')
        return route.fulfill({ status:401, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'error', message:'access denied' }) });
      if (bossModeRef.v === '400big')
        return route.fulfill({ status:400, contentType:'application/json', headers:h,
          body: JSON.stringify({ status:'error', message:'账单文件太大，服务器拒收了这份' }) });
      return route.fulfill({ status:200, contentType:'application/json', headers:h,
        body: JSON.stringify({ status:'ok' }) });
    }
    return route.abort('failed');
  });
}
async function setupCompanyAccount(page, token){
  await page.evaluate((tk) => {
    if (tk) localStorage.setItem('expenseTracker_companyToken', tk);
    const acc = data.accounts[0]; acc.isCompany = true; saveData();
  }, token);
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 重新启动完成' });
}
async function gotoAnalyticsWithBossBtn(page){
  await page.click('#nav-analytics');
  await page.waitForSelector('button[onclick="sendStatementToBoss()"]', { state:'visible' });
}
/** 包一层 toast()，记下最后一次弹的文字——toast 只显示 2.2 秒，
 * #send-boss-status 常驻栏位有时只留精简版，「可以手动发」这句完整版只在 toast 里。 */
async function installToastSpy(page){
  await page.evaluate(() => {
    window.__lastToast = null;
    const orig = window.toast;
    window.toast = (m) => { window.__lastToast = m; return orig(m); };
  });
}
async function lastToast(page){ return page.evaluate(() => window.__lastToast); }

// ---- 27a：点「发给老板」会发出 action:billUpload，字段形状对得上 ----
{
  console.log('\n【27a】点「发给老板」：billUpload 请求的字段形状');
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'ok' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'boss-token');
  await gotoAnalyticsWithBossBtn(page);

  await page.click('button[onclick="sendStatementToBoss()"]');
  await until(() => calls.length > 0, { what:'billUpload 请求送出' });

  ok('只发了一个请求', calls.length === 1, calls.length);
  const req = calls[0];
  ok('action 是 billUpload', req.action === 'billUpload', req.action);
  ok('period 形如 YYYY-MM（两位月份）', /^\d{4}-\d{2}$/.test(req.period || ''), req.period);
  ok('kind 是 month', req.kind === 'month', req.kind);
  ok('contentBase64 非空', typeof req.contentBase64 === 'string' && req.contentBase64.length > 0, req.contentBase64);
  ok('contentBase64 不含 data:application/pdf;base64, 前缀（已经 slice 掉了）',
     !(req.contentBase64 || '').includes('data:application/pdf;base64,'), req.contentBase64);
  // 2026-08-28 修：calls.length>0 只说明请求被 route 拦截、进了 calls 数组——
  // 这发生在 route.fulfill() 把假回应送回页面**之前**。真正的状态栏文字要等
  // sendStatementToBoss() 里 `await fetch(...)` 拿到回应、走到 setStatus() 才写上。
  // 原本这里拦截后立刻同步读 #send-boss-status，机器不忙时两件事间隔够小看不出来，
  // 机器忙（并发跑很多个 chromium）时 JS 事件循环被抢占，读的时候文字还没写上，
  // 这条断言就稳定复现失败——单独跑永远绿，并发跑偶发红，正是这个原因。改成轮询
  // 实际状态，而不是假设"请求进了 calls 数组=页面已经处理完响应"。
  await untilWriteback(page,
    () => (document.getElementById('send-boss-status')?.textContent || '').includes('已发给老板'),
    '状态栏写上「已发给老板」');
  const statusText = await page.textContent('#send-boss-status');
  ok('状态栏显示已发给老板', (statusText || '').includes('已发给老板'), statusText);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---- 27b：只点「导出账户明细」——不许有任何请求打到 /boss（导出是自己看的草稿）----
{
  console.log('\n【27b】不点「发给老板」就不发：只导出不该有任何 /boss 请求');
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'ok' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'boss-token');
  await gotoAnalyticsWithBossBtn(page);

  await page.click('button[onclick="exportStatementPDF()"]');
  await until(() => page.evaluate(() => window.__pdfSaves > 0), { what:'PDF 导出完成（save 被调用）' });
  // 断言「没有发生」只能真的等一下，等不到条件就用固定等待（跟本文件其它地方同一个理由）
  await page.waitForTimeout(500);

  ok('导出账户明细本身会走到 pdf.save()', await page.evaluate(() => window.__pdfSaves) > 0);
  ok('没有任何请求打到 /boss', calls.length === 0, calls);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---- 27c：服务端回 401 —— 提示说钥匙问题，且告诉用户 PDF 已下载可以手动发 ----
{
  console.log('\n【27c】服务端 401：提示是钥匙问题，且说明 PDF 已下载、能手动发');
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'401' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'wrong-token');
  await gotoAnalyticsWithBossBtn(page);
  await installToastSpy(page);

  await page.click('button[onclick="sendStatementToBoss()"]');
  await until(() => calls.length > 0, { what:'billUpload 请求送出' });
  await until(() => page.evaluate(() =>
    (document.getElementById('send-boss-status').textContent || '').startsWith('❌')),
    { what:'状态栏出现失败提示' });

  const statusText = await page.textContent('#send-boss-status');
  const toastText = await lastToast(page);
  ok('提示说的是钥匙问题', (statusText || '').includes('钥匙'), statusText);
  ok('状态栏说明 PDF 已下载到本机', (statusText || '').includes('已下载'), statusText);
  ok('toast 完整版告诉用户可以手动发（2.2 秒那条比常驻栏位多这句话）',
     (toastText || '').includes('已下载') && (toastText || '').includes('手动发'), toastText);
  ok('确实已经 pdf.save() 过（不是白说）', await page.evaluate(() => window.__pdfSaves) > 0);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---- 27d：服务端回 400「PDF 太大」—— 提示翻成了人话（不是原始 JSON）----
{
  console.log('\n【27d】服务端 400（PDF 太大）：提示翻成人话，不是甩一坨原始 JSON');
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'400big' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'boss-token');
  await gotoAnalyticsWithBossBtn(page);

  await page.click('button[onclick="sendStatementToBoss()"]');
  await until(() => calls.length > 0, { what:'billUpload 请求送出' });
  await until(() => page.evaluate(() =>
    (document.getElementById('send-boss-status').textContent || '').startsWith('❌')),
    { what:'状态栏出现失败提示' });

  const statusText = await page.textContent('#send-boss-status');
  ok('提示里带着服务端给的人话原因', (statusText || '').includes('账单文件太大'), statusText);
  ok('不是甩一坨原始 JSON（不含花括号）', !(statusText || '').includes('{'), statusText);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---- 27e：没配公司钥匙——提示去设置里填，且压根不发请求 ----
{
  console.log('\n【27e】没配公司钥匙：提示去设置里填，且不发请求');
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'ok' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  // 故意不设公司钥匙——注意账户也不必标 isCompany，未配钥匙本来就该在最前面拦下
  await gotoAnalyticsWithBossBtn(page);

  await page.click('button[onclick="sendStatementToBoss()"]');
  await page.waitForTimeout(500);   // 断言「没发生」，只能真的等（同上）

  const statusText = await page.textContent('#send-boss-status');
  ok('提示说去设置里填', (statusText || '').includes('设置') && (statusText || '').includes('钥匙'), statusText);
  ok('没发任何请求到 /boss', calls.length === 0, calls);
  ok('压根没走到生成 PDF 那一步', await page.evaluate(() => window.__pdfSaves) === 0);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---- 27f：自订期间导出的（跨月行程）发给老板时，算 trip 不算某个月的账单 ----
{
  console.log('\n【27f】自订期间发给老板：kind 是 trip，period 用起讫日期');
  // butler 的 doBillUpload 只收 kind 'month' 或 'trip'，并按 kind+period 去重。
  // 一段 10/28~11/03 的行程要是照旧报成 kind:'month'、period:'2026-10'，
  // 老板那边会看到一份标着「2026年10月账单」的东西，还会把真正的 10 月账单顶掉。
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'ok' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'boss-token');
  await gotoAnalyticsWithBossBtn(page);

  await page.check('#stmt-range-on');
  await page.fill('#stmt-range-from', '2026-10-28');
  await page.fill('#stmt-range-to', '2026-11-03');
  await page.fill('#stmt-range-name', '2026 日本行');
  await page.click('button[onclick="sendStatementToBoss()"]');
  await until(() => calls.length > 0, { what:'billUpload 请求送出' });

  const req = calls[0];
  ok('kind 是 trip，不是 month', req.kind === 'trip', req.kind);
  ok('period 用起讫日期（同一段重传会替换掉旧的那份）',
     req.period === '2026-10-28_2026-11-03', req.period);
  ok('抬头带行程名字', (req.title && req.title.zh || '').includes('2026 日本行'), req.title);
  ok('抬头不会写成某年某月的账单', !/^\d{4}年\d{2}月/.test((req.title && req.title.zh) || ''), req.title);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【27g】发给老板时带上金额摘要 ----------
{
  console.log('\n【27g】发给老板：带上金额摘要（老板那一屏直接看得到花了多少）');
  // 2026-09-05 加。老板的账单列表在这之前一个数字都没有，他得点进 PDF 自己找总额。
  // 这里验的是**那个数字是真的账**——不是随便凑一个：故意在期间前后各埋一笔不该算的，
  // 摘要里的总额必须刚好等于期间内那几笔。**币别也必须带**（Boss 是 USD、Yang 是 HKD，
  // 光一个数字会让人照着错的币别下判断）。
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  const calls = []; const bossMode = { v:'ok' };
  await mountBossRoutes(ctx, calls, bossMode);
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what:'App 启动完成' });
  await setupCompanyAccount(page, 'boss-token');

  const seeded = await page.evaluate(() => {
    const acc = data.accounts[0];
    acc.currency = 'USD';
    data.currentAccountId = acc.id;
    const mk = (date, amount, type) => ({ id:'t_'+date+'_'+amount, accountId:acc.id,
      type: type || 'expense', amount, date, categoryId:null, description:'d'+date });
    data.transactions = [
      mk('2026-09-30', 999),          // 上个月，不该算进 10 月这一张
      mk('2026-10-02', 100.25),
      mk('2026-10-11', 20),
      mk('2026-10-20', 5.75),
      mk('2026-11-02', 888),          // 下个月，不该算
      mk('2026-10-05', 500, 'income'),// 收入不算进「花了多少」
    ];
    state.anYear = 2026; state.anMonth = 9;   // 停在 10 月
    if (typeof Chart === 'undefined') {
      window.Chart = function(){ return { destroy(){}, update(){}, data:{}, options:{} }; };
    }
    return { currency: acc.currency };
  });
  await gotoAnalyticsWithBossBtn(page);
  await page.click('button[onclick="sendStatementToBoss()"]');
  await until(() => calls.length > 0, { what:'billUpload 请求送出' });

  const req = calls[0];
  ok('★请求里带了摘要', !!req.summary, req.summary);
  // 100.25 + 20 + 5.75 = 126，前后两笔和那笔收入都不该算进来
  ok('★★金额是期间内支出的真实总额（126，不是把前后那两笔也算进去）',
     req.summary && Math.abs(req.summary.expense - 126) < 0.001, req.summary);
  ok('★收入没有被算成「花了多少」', req.summary && req.summary.expense !== 626, req.summary);
  ok('★笔数对得上（3 笔支出）', req.summary && req.summary.count === 3, req.summary);
  ok('★★币别跟着账户走', req.summary && req.summary.currency === seeded.currency, req.summary);
  ok('顺带把收入和期末结余也带上（以后要用）',
     req.summary && typeof req.summary.income === 'number' && typeof req.summary.closing === 'number', req.summary);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【28】账户明细可以导一整段行程，不必按月切成两张 ----------
{
  console.log('\n【28】导出账户明细：自订期间（跨月的旅游行程出成一张）');
  // 2026-09-01 用户要求：行程跨月（例如 10/28 出发、11/03 回来）按月导会变成两张单，
  // 期初/期末余额还得自己接。勾「自订期间」填起讫日期，整段出一张。
  // 这里验的是**挑哪些账进这张单**和**抬头/档名怎么写**——PDF 长相不在这份自检范围内。
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // 造一段跨月行程：10/28 出发、11/03 回来，前后各埋一笔不该被算进去的
  await page.evaluate(() => {
    const acc = data.accounts[0];
    data.currentAccountId = acc.id;
    const mk = (date, amount) => ({ id:'t_'+date+'_'+amount, accountId:acc.id, type:'expense',
      amount, date, categoryId:null, description:'d'+date });
    data.transactions = [
      mk('2026-10-20', 100),   // 行程前，不算（但要进期初余额）
      mk('2026-10-28', 10),    // 出发当天，含头
      mk('2026-10-31', 20),
      mk('2026-11-01', 30),    // 跨到下个月
      mk('2026-11-03', 40),    // 回来当天，含尾
      mk('2026-11-05', 200),   // 行程后，不算
    ];
    state.anYear = 2026; state.anMonth = 9;   // 统计页停在 10 月
  });
  // 导出那一块住在统计分页里，不切过去它是隐藏的，点不到。
  // 统计页会画饼图，而 Chart.js 是 CDN 来的、在这份自检里被断网挡掉了——
  // 打个桩让它别炸；这一块要验的是日期范围，不是图表。
  await page.evaluate(() => {
    if (typeof Chart === 'undefined') {
      window.Chart = function(){ return { destroy(){}, update(){}, data:{}, options:{} }; };
    }
    switchTab('analytics');
  });
  await page.waitForSelector('#stmt-range-on', { state:'visible' });

  // 不勾＝照旧按统计页选的那个月
  const byMonth = await page.evaluate(() => {
    const r = stmtRange();
    return { r, ids: rangeTxs(data.currentAccountId, r.from, r.to).map(t=>t.date) };
  });
  ok('不勾时仍是整月（起讫日对）',
     byMonth.r.from === '2026-10-01' && byMonth.r.to === '2026-10-31', byMonth.r);
  ok('不勾时抬头照旧写月份', byMonth.r.label === '2026年10月', byMonth.r.label);
  ok('不勾时只收当月那几笔',
     JSON.stringify(byMonth.ids) === JSON.stringify(['2026-10-20','2026-10-28','2026-10-31']),
     byMonth.ids);

  // 勾开：起讫日期要预填成当前那个月，省得从空白点起
  await page.check('#stmt-range-on');
  const prefill = await page.evaluate(() => ({
    shown: document.getElementById('stmt-range-box').style.display !== 'none',
    from: document.getElementById('stmt-range-from').value,
    to: document.getElementById('stmt-range-to').value,
  }));
  ok('勾开之后日期栏出现', prefill.shown, prefill);
  ok('起讫日期预填成当前月份', prefill.from === '2026-10-01' && prefill.to === '2026-10-31', prefill);

  // 填成行程的日期
  await page.fill('#stmt-range-from', '2026-10-28');
  await page.fill('#stmt-range-to', '2026-11-03');
  await page.fill('#stmt-range-name', '2026 日本行');
  const trip = await page.evaluate(() => {
    const r = stmtRange();
    return { r, dates: rangeTxs(data.currentAccountId, r.from, r.to).map(t=>t.date) };
  });
  // 这是这一整块的重点：跨月的四笔一次到齐，前后两笔不进来
  ok('跨月四笔一次到齐、含头含尾、前后两笔不算',
     JSON.stringify(trip.dates) === JSON.stringify(['2026-10-28','2026-10-31','2026-11-01','2026-11-03']),
     trip.dates);
  ok('抬头带行程名字和起讫日', trip.r.label === '2026 日本行 · 2026-10-28 ~ 2026-11-03', trip.r.label);
  ok('档名用行程名字', trip.r.fileTag === '2026 日本行', trip.r.fileTag);
  ok('自订期间时文案改用「本期」', trip.r.isMonth === false && trip.r.periodWord === '本期', trip.r);

  // 期初余额＝起始日之前的累计（行程前那笔 100 要算进来，之后的 200 不算）
  const opening = await page.evaluate(() => {
    const r = stmtRange();
    let o = 0;
    data.transactions.forEach(t => {
      if (t.accountId !== data.currentAccountId) return;
      if (t.date < r.from) o += (t.type === 'income' ? t.amount : -t.amount);
    });
    return o;
  });
  ok('期初余额只算起始日之前的（-100）', opening === -100, opening);

  // 名字留空就用日期当抬头和档名
  await page.fill('#stmt-range-name', '');
  const noName = await page.evaluate(() => stmtRange());
  ok('没填名字就用起讫日当抬头', noName.label === '2026-10-28 ~ 2026-11-03', noName.label);
  ok('没填名字时档名也用日期', noName.fileTag === '2026-10-28_2026-11-03', noName.fileTag);

  // 档名里不能留下 Windows 存不下的字元
  await page.fill('#stmt-range-name', 'A/B:C*?"<>|D');
  const dirty = await page.evaluate(() => stmtRange().fileTag);
  ok('档名把非法字元清掉', dirty === 'ABCD', dirty);

  // 填错要挡住，而且要说得出哪里错
  await page.fill('#stmt-range-name', '');
  await page.fill('#stmt-range-to', '');
  ok('少填一头就挡住', (await page.evaluate(() => stmtRange().error || '')).length > 0);
  await page.fill('#stmt-range-from', '2026-11-03');
  await page.fill('#stmt-range-to', '2026-10-28');
  const reversed = await page.evaluate(() => stmtRange().error || '');
  ok('起讫填反了要挡住', reversed.includes('晚'), reversed);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【29】「claim 回来了」一键填好，但金额仍然改得动 ----------
{
  console.log('\n【29】对账：一键 claim 回来（填好，不代按保存）');
  // 2026-09-01 用户要求：「claim 回来的再做个一键 claim 回来，输入数额也保留以防数目有错误」。
  // 这一块守的正是那句「也保留」——公司实际给回来的数常常跟系统里的不一样（少给一笔、
  // 汇率差、扣了什么）。要是做成「按一下直接存」，对不上就得先撤销再重记，比手打还麻烦。
  // 所以这颗按钮只负责把数字填好，保存仍走原本那条路（同一个确认框、同一个接口）。
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // 摆好三块数据：三人余额、本月开销、待claim——对账那块要三样齐了才算得出来
  const setup = (claim) => page.evaluate((c) => {
    pettyState.data = [{ person:'Seryi', status:'ok', balance: 100 }];
    ledState.data = { total: 200 };
    pendingClaimState.total = c;
    pendingClaimState.history = [];
    pendingClaimState.last = null;
    showModal('modal-reconcile');    // 按钮住在对账弹窗里，不开它点不到
    renderReconcile();
  }, claim);

  await setup(1763.59);
  const html = await page.innerHTML('#reconcile-body');
  ok('待claim > 0 时按钮出现，并写着金额',
     html.includes('claim 回来了') && html.includes('1763.59'), html.slice(0, 400));

  await page.click('button[onclick="reconcileOpenClaimBack()"]');
  const filled = await page.evaluate(() => ({
    amount: document.getElementById('reconcile-add-amount').value,
    note: document.getElementById('reconcile-add-note-input').value,
    title: document.getElementById('reconcile-add-title').textContent,
    hint: document.getElementById('reconcile-add-note').textContent,
    disabled: document.getElementById('reconcile-add-amount').disabled,
    readOnly: document.getElementById('reconcile-add-amount').readOnly,
    hidden: document.getElementById('reconcile-add-amount').offsetParent === null,
  }));
  // 这是这一整块的重点：填的是**负数**（负数才是「claim 回来了」），而且是整笔
  ok('金额自动填成负的整笔（-1763.59）', filled.amount === '-1763.59', filled.amount);
  ok('备注也带上了', filled.note === 'claim 回来', filled.note);
  ok('弹窗标题改成「claim 回来了」', filled.title === 'claim 回来了', filled.title);
  // 用户明确要的那半：数目可能有错，所以输入框必须还在、还能改
  ok('金额栏没有被禁用', filled.disabled === false, filled);
  ok('金额栏不是只读', filled.readOnly === false, filled);
  ok('金额栏看得见（不是藏起来只留个按钮）', filled.hidden === false, filled);
  ok('提示告诉他数字可以改', filled.hint.includes('改'), filled.hint);
  // 提示这一栏平时是错误红，填好了不该也印成红的
  const hintColor = await page.evaluate(() =>
    getComputedStyle(document.getElementById('reconcile-add-note')).color);
  const errColor = await page.evaluate(() => {
    const d = document.createElement('div');
    d.style.color = 'var(--exp)'; document.body.appendChild(d);
    const c = getComputedStyle(d).color; d.remove(); return c;
  });
  ok('填好了的提示不是错误红', hintColor !== errColor, { hintColor, errColor });

  // 改成公司实际给的数，仍然走得通原本那条保存路（这里只验它读得到改后的值）
  await page.fill('#reconcile-add-amount', '-1700');
  ok('改得动金额', await page.inputValue('#reconcile-add-amount') === '-1700');

  // 没有待claim时不该出现这颗按钮——按了只会记出一笔莫名其妙的负数
  await page.evaluate(() => closeModal('modal-reconcile-add'));
  await setup(0);
  const html0 = await page.innerHTML('#reconcile-body');
  ok('待claim是 0 时按钮不出现', !html0.includes('claim 回来了'), html0.slice(0, 300));
  // 就算硬调它也要挡住（按钮藏了不等于函数调不到）
  await setup(0);
  const guarded = await page.evaluate(() => {
    reconcileOpenClaimBack();
    return document.getElementById('modal-reconcile-add').classList.contains('open');
  });
  ok('硬调也不会开出一个填了 0 的弹窗', guarded === false, guarded);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【30】账户明细 PDF 不把印不出来的像素也塞进去 ----------
{
  console.log('\n【30】账户明细 PDF：收据按印出来的尺寸压过再嵌');
  // 2026-09-02 用户要求「要的都压」。附件多的月份这份 PDF 会到十几 MB，
  // 发给老板那一步要么被服务端 20MB 挡下，要么在手机上传半天。
  // 胖的地方是「塞进去的像素远多于印得出来的像素」，所以这一块守三件事：
  //   1. 收据缩到 A4 上实际占位对应的 120dpi（3000px 宽的手机照片印出来跟 900px 一样）
  //   2. 但不许缩过头——低于目标精度就是把单据压到看不清，账单就废了
  //   3. 本来就小的收据原样通过（只缩不放，放大只会糊）
  // 外加一条底线：压缩这一步出任何差错，账单都还是要生得出来（用原图）。
  //
  // 这份自检验过会红（2026-09-02 实测四种改法）：
  //   · shrinkPhotoForPDF 末行改成 return dataUrl（等于没压）→「宽度已经缩到」「体积明显小于原图」失败
  //   · PDF_PHOTO_DPI 改成 40（压过头）→「但没缩过头」失败
  //   · PDF_BAND_PX 改回 2400 →「横条不再画成 2400px」失败
  // 注：「小图不会被放大」有两道保险（scale 的 `,1` 上限，和「重编码更大就用原图」那一步），
  // 只拆掉其中一道不会红——这是对的，两道都在守同一个结果。
  const ctx = await browser.newContext();
  await stubPdfLibs(ctx);
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  /** 摆一笔带收据的支出，收据是 w×h 的噪点图（噪点压不掉，体积假不了）。
   *  回传原图 base64 长度，好跟嵌进 PDF 的那张比。 */
  const runWithPhoto = (w, h) => page.evaluate(async ({ w, h }) => {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const cx = c.getContext('2d');
    const im = cx.createImageData(w, h);
    for (let i = 0; i < im.data.length; i += 4) {
      im.data[i] = Math.random()*255; im.data[i+1] = Math.random()*255;
      im.data[i+2] = Math.random()*255; im.data[i+3] = 255;
    }
    cx.putImageData(im, 0, 0);
    const src = c.toDataURL('image/jpeg', 0.92);

    const acc = data.accounts[0];
    const today = new Date();
    const d = `${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}-15`;
    data.transactions = [{ id:'pdfimg1', accountId:acc.id, type:'expense', amount:12.5,
      date:d, description:'收据压缩测试', categoryId:(data.categories[0]||{}).id,
      attachmentId:'att-pdfimg1' }];
    state.anYear = today.getFullYear(); state.anMonth = today.getMonth();
    state.currentAccountId = acc.id;
    // 附件本来住 IndexedDB，这里直接给回一个 blob，省掉写库那一圈
    window.getAttachmentBlob = async () => await (await fetch(src)).blob();

    window.__pdfImages = [];
    await buildStatementPDF();

    // 量出每张嵌进 PDF 的图的真实像素尺寸
    const sized = [];
    for (const rec of window.__pdfImages) {
      const px = await new Promise(res => {
        const i2 = new Image();
        i2.onload = () => res({ w:i2.naturalWidth, h:i2.naturalHeight });
        i2.onerror = () => res(null);
        i2.src = rec.d;
      });
      sized.push({ len:rec.d.length, mmW:rec.w, mmH:rec.h, px });
    }
    return { srcLen: src.length, srcW: w, images: sized };
  }, { w, h });

  // ---- 大图：手机拍的那种 ----
  const big = await runWithPhoto(2400, 1800);
  // 收据是唯一一张不铺满整页宽（210mm）的图，其余是横幅/标题条/页脚
  const photo = big.images.find(im => im.mmW && Math.abs(im.mmW - 210) > 1);
  // 铺满页宽的图有两种：正表那张长图（html2canvas 是打的桩，解不出像素）和三条中文横条
  const bands = big.images.filter(im => im.mmW && Math.abs(im.mmW - 210) <= 1 && im.px);
  ok('收据确实嵌进 PDF 了', !!(photo && photo.px), big.images.map(i=>i.mmW));
  if (photo && photo.px) {
    const target = photo.mmW / 25.4 * 120;   // 120dpi 下这个占位该有多少像素
    ok('收据宽度已经缩到印得出来的尺寸（≤120dpi）',
       photo.px.w <= Math.ceil(target) + 1, { got: photo.px.w, target });
    ok('但没缩过头——单据还得看得清（≥目标的 80%）',
       photo.px.w >= target * 0.8, { got: photo.px.w, target });
    ok('体积明显小于原图（少于四成）',
       photo.len < big.srcLen * 0.4, { after: photo.len, before: big.srcLen });
    ok('长宽比没被拉歪',
       Math.abs((photo.px.w / photo.px.h) - (2400 / 1800)) < 0.02,
       photo.px);
  }
  ok('三条中文横条都在（横幅/标题条/页脚）', bands.length === 3, bands.length);
  ok('横条不再画成 2400px（210mm 上那是 290dpi，印不出来）',
     bands.every(b => b.px && b.px.w === 1200), bands.map(b => b.px && b.px.w));

  // ---- 小图：本来就小的收据不许被放大糊掉 ----
  const small = await runWithPhoto(120, 90);
  const smallPhoto = small.images.find(im => im.mmW && Math.abs(im.mmW - 210) > 1);
  ok('小图不会被放大（只缩不放）',
     !!(smallPhoto && smallPhoto.px && smallPhoto.px.w <= 120),
     smallPhoto && smallPhoto.px);

  // ---- 底线：压不动也不能让账单生不出来 ----
  const fallback = await page.evaluate(async () => {
    const bogus = 'data:image/jpeg;base64,bm90LWFuLWltYWdl';
    const out = await shrinkPhotoForPDF(bogus, { w:100, h:100 }, 100, 100);
    return out === bogus;
  });
  ok('图片读不出来时退回原图，不让整份账单挂掉', fallback === true, fallback);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【31】编辑一笔账，不该把「谁记的、送到了没」弄丢 ----------
{
  console.log('\n【31】编辑记录：同事的标记与投递状态要保住');
  // 2026-09-11 用户实机踩到：同事 Kuang 送来两笔账（晚餐 168、午餐 21），
  // 老板打开那两笔补了张收据照片，存完之后「🙋Kuang记的」就不见了，变成自己记的。
  // 这不只是显示难看——「该付同事多少」正是数 fromStaff 算出来的，标记一丢，
  // 那两笔就不算他垫的钱，欠款少算 189 块，当天为此来回误判了好几轮。
  // 根因：saveTx() 编辑时是**整笔换掉**，编辑表单管不到的字段一并被抹。
  //
  // 这一块守两个方向，缺一不可：
  //   · 表单管不到的字段（fromStaff / inbox）编辑后必须还在；
  //   · 但**故意清掉**的东西不许复活——所以带一组对照：把收据照片按掉再存，
  //     照片要真的没了。没有这组对照的话，把修法写成整份合并（Object.assign）
  //     也会「通过」，而那种写法会让用户永远删不掉一张照片。
  //
  // 这份自检验过会红（2026-09-11 实测）：
  //   · 拿掉 `if(prevTx && prevTx.fromStaff)` 那行 →「Kuang记的标记还在」「已付清的时间戳还在」失败
  //   · 拿掉 `if(prevTx && prevTx.inbox)` 那行 →「已送老板的状态还在」失败
  //   · 改成 tx = Object.assign({}, prevTx, tx) →「按掉的收据照片不会自己回来」失败
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // 摆一笔「同事送来的、已送到老板、已标记付清、带收据」的支出
  const seed = () => page.evaluate(() => {
    const acc = data.accounts.find(a => !a.isCompany) || data.accounts[0];
    const cat = data.categories.find(c => c.type === 'expense');
    data.transactions = [{
      id: 'edit-keep-1', accountId: acc.id, type: 'expense', amount: 168,
      date: today(), description: 'Boss dinner', categoryId: cat.id,
      attachmentId: 'att-keep-1',
      fromStaff: { by: 'Kuang', at: 1757000000000, paidAt: 1757400000000 },
      inbox: { status: 'sent' },
      bossRec: { id: 'brec_9', month: '2026-09', photoPath: null }
    }];
    state.currentAccountId = acc.id;
    // 附件本来住 IndexedDB，这里给回一张一像素图，省掉写库那一圈
    window.getAttachmentBlob = async () =>
      await (await fetch('data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEAAAAALAAAAAABAAEAAAIBAAA=')).blob();
    // 这一笔带 bossRec（账本来的），存档时会顺手去改 butler 那一条。这块测的是
    // 「表单管不到的字段有没有被保住」，不是那条网络路——打桩成成功，让它别插话。
    // （真的那条路怎么验：见【21】「账本没改成要回退」那两条。）
    window.editBossLedgerRecord = async () => true;
  });

  // ---- 正路：改描述（等同用户补照片那个动作：只动表单里的东西）----
  await seed();
  await page.evaluate(() => editTx('edit-keep-1'));
  await until(() => page.evaluate(() => document.getElementById('tx-desc').value === 'Boss dinner'),
    { what: '编辑弹窗把旧内容填好' });
  await page.fill('#tx-desc', 'Boss dinner（补收据）');
  await page.evaluate(() => saveTx());
  await page.waitForTimeout(200);

  const kept = await page.evaluate(() => {
    const t = data.transactions.find(x => x.id === 'edit-keep-1');
    return t ? { by: t.fromStaff && t.fromStaff.by, paidAt: t.fromStaff && t.fromStaff.paidAt,
                 inbox: t.inbox && t.inbox.status, desc: t.description,
                 rec: t.bossRec && t.bossRec.id,
                 att: t.attachmentId || null, n: data.transactions.length } : null;
  });
  ok('改描述真的存进去了', kept && kept.desc === 'Boss dinner（补收据）', kept);
  ok('没多记出一笔（是改不是新增）', kept && kept.n === 1, kept);
  ok('「Kuang记的」标记还在', kept && kept.by === 'Kuang', kept);
  ok('已付清的时间戳还在（丢了会被当成还欠他钱，重复付一次）',
     kept && kept.paidAt === 1757400000000, kept);
  ok('「已送老板」的状态还在', kept && kept.inbox === 'sent', kept);
  // bossRec 丢了就再也对不回 butler 账本里那一条：本机这笔变无主记录，
  // 下次收件账本那条又同步下来，同一笔就变成两笔
  ok('「这笔是账本里哪一条」的标记还在（丢了会变成同一笔出现两次）',
     kept && kept.rec === 'brec_9', kept);
  ok('收据照片没被动到', kept && kept.att === 'att-keep-1', kept);

  // ---- 对照组：故意按掉收据，就不许自己回来 ----
  await seed();
  await page.evaluate(() => editTx('edit-keep-1'));
  await until(() => page.evaluate(() => state.pendingAttachmentId === 'att-keep-1'),
    { what: '编辑弹窗认得这笔有收据' });
  await page.evaluate(() => { removePendingAttachment(); saveTx(); });
  await page.waitForTimeout(200);
  const dropped = await page.evaluate(() => {
    const t = data.transactions.find(x => x.id === 'edit-keep-1');
    return { att: t && t.attachmentId ? t.attachmentId : null, by: t && t.fromStaff && t.fromStaff.by };
  });
  ok('按掉的收据照片不会自己回来', dropped.att === null, dropped);
  ok('删照片也没顺手把「Kuang记的」弄丢', dropped.by === 'Kuang', dropped);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【32】手动改「这笔是谁记的」 ----------
{
  console.log('\n【32】编辑弹窗里可以把一笔账改成「同事垫的」，也可以改回自己');
  // 2026-09-11 用户要求：「你要把我编辑过的改成他的账啊 不然永远少钱」。
  // 背景：同事垫的账靠 fromStaff 这个标记算欠款，而这个标记只在投递箱收件时自动写上，
  // 一旦丢了（旧版编辑一笔账会抹掉它，已修）或者是老板自己代同事补记的一笔，
  // 就没有任何地方能把它加回来——那笔钱就永远不算他垫的，欠他的钱永远少一截。
  //
  // 这一块守四件事：标得上、标完真的进欠款清单、改得回自己、换人时不把「已付清」
  // 跟着带走（带走的话等于白付一次钱）。
  //
  // 这份自检验过会红（2026-09-11 实测三种改法）：
  //   · saveTx 里改回只认 prevTx.fromStaff（等于这一栏没接上）→「标成 Kuang 垫的」失败
  //   · fromStaffFromForm 选「我自己」时回 prev 而不是 null →「改回自己」那两条失败
  //   · 换人时把整个 prev 带过去（连 paidAt）→「换人之后不算已付清」失败
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  /** 摆一笔账；who 为空＝没有「谁记的」标记（就是用户那两笔被抹掉的状态）。 */
  const seed = (who, paidAt) => page.evaluate(({ who, paidAt }) => {
    const acc = data.accounts.find(a => !a.isCompany) || data.accounts[0];
    const cat = data.categories.find(c => c.type === 'expense');
    const t = { id:'whotx', accountId: acc.id, type:'expense', amount:168,
                date: today(), description:'Boss dinner', categoryId: cat.id };
    if(who) t.fromStaff = paidAt ? { by: who, at: 1757000000000, paidAt }
                                 : { by: who, at: 1757000000000 };
    data.transactions = [t];
    state.currentAccountId = acc.id;
  }, { who, paidAt });

  const editPick = async (value) => {
    await page.evaluate(() => editTx('whotx'));
    await until(() => page.evaluate(
      () => document.getElementById('tx-fromstaff-wrap').style.display === 'block'),
      { what: '「这笔是谁记的」那一栏出现' });
    await page.selectOption('#tx-fromstaff', value);
    await page.evaluate(() => saveTx());
    await page.waitForTimeout(150);
    return page.evaluate(() => {
      const t = data.transactions.find(x => x.id === 'whotx');
      const owed = inboxOwedByPerson();
      return { fs: t.fromStaff || null, amount: t.amount, desc: t.description,
               owed: owed.map(o => ({ who:o.who, total:o.total })) };
    });
  };

  // ---- 标上：一笔「没有标记」的账改成 Kuang 垫的 ----
  await seed(null);
  const marked = await editPick('Kuang');
  ok('标成 Kuang 垫的', marked.fs && marked.fs.by === 'Kuang', marked.fs);
  ok('新标上的不带「已付清」（＝还欠他，这正是用户要的）',
     marked.fs && !marked.fs.paidAt, marked.fs);
  ok('标完真的进了「该付同事」那份清单',
     marked.owed.length === 1 && marked.owed[0].who === 'Kuang' && marked.owed[0].total === 168,
     marked.owed);
  ok('只动标记，金额和描述一个字不改',
     marked.amount === 168 && marked.desc === 'Boss dinner', marked);

  // ---- 改回自己：标记要真的拿掉，清单里也不能再有他 ----
  await seed('Kuang');
  const unmarked = await editPick('');
  ok('改回「我自己记的」，标记拿掉', unmarked.fs === null, unmarked.fs);
  ok('改回自己之后欠款清单里不再有他', unmarked.owed.length === 0, unmarked.owed);

  // ---- 换人：已经付清给 Kuang 的时间戳，不许跟着送给 Seryi ----
  // （跟过去的话 Seryi 那笔一上来就算「已经还过了」，等于白付一次钱）
  await seed('Kuang', 1757400000000);
  const swapped = await editPick('Seryi');
  ok('换成 Seryi 垫的', swapped.fs && swapped.fs.by === 'Seryi', swapped.fs);
  ok('换人之后不算已付清（付给 Kuang 的记录不能算成付给 Seryi）',
     swapped.fs && !swapped.fs.paidAt, swapped.fs);
  ok('换人之后欠的是 Seryi',
     swapped.owed.length === 1 && swapped.owed[0].who === 'Seryi', swapped.owed);

  // ---- 对照组：同一个人不改，「已付清」要留着（不然编辑一下就又欠一次）----
  await seed('Kuang', 1757400000000);
  const same = await editPick('Kuang');
  ok('对照组：人没换时「已付清」留着，不会因为编辑一下又欠一次',
     same.fs && same.fs.paidAt === 1757400000000, same.fs);
  ok('对照组：已付清的不出现在欠款清单里', same.owed.length === 0, same.owed);

  // ---- 新增记录时这一栏不该出现（新记的本来就是自己记的）----
  const onAdd = await page.evaluate(() => {
    showAddTx();
    return document.getElementById('tx-fromstaff-wrap').style.display;
  });
  ok('新增记录时「这笔是谁记的」不出现', onAdd === 'none', onAdd);
  await page.evaluate(() => closeModal('modal-add-tx'));

  // ---- 名字是同事那边送上来的自由文本，不能撑破选项 ----
  await page.evaluate(() => {
    data.transactions.push({ id:'xsstx', accountId: data.transactions[0].accountId,
      type:'expense', amount:5, date: today(), description:'x',
      categoryId:(data.categories.find(c=>c.type==='expense')||{}).id,
      fromStaff:{ by: '"><img src=x onerror=alert(1)>', at: 1 } });
  });
  const safe = await page.evaluate(() => {
    renderFromStaffPicker(data.transactions.find(t => t.id === 'xsstx'));
    const sel = document.getElementById('tx-fromstaff');
    return { imgs: sel.querySelectorAll('img').length,
             hit: [...sel.options].some(o => o.value === '"><img src=x onerror=alert(1)>') };
  });
  ok('带引号尖括号的名字不会撑破下拉（没有多出标签）', safe.imgs === 0, safe);
  ok('这种名字仍然选得到（只是被转义，不是被丢掉）', safe.hit === true, safe);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【33】老板账备用金：转现金套用公司账那一套 ----------
// 2026-09-11 用户拍板：「转现金那边就套用公司账那一套」。核心产出是**垫付不再需要
// 任何配平记录**——余额算出来是负数，那就是他垫的钱。旧版那一套配平腿被用户当垃圾
// 删掉过，一删账就乱，前后改了五六版最后整套退回。
//
// 这一块守四件事：
//   1. 数字照抄服务端，App 不自己算（自己算就又变成「两边各算一份」）
//   2. 负数要说成「他先垫了多少」，不能显示成「手上现金 -189」
//   3. 还没设起点的人也要列得出来（否则没有入口去设）
//   4. 转钱/设起点真的送到 /boss-expense，而且**不会误送进公司备用金那条路**
console.log('\n【33】老板账备用金：转现金套用公司账那一套');
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  page.on('dialog', d => d.accept());

  const api = { people: [], holder: 'Yang', last: null, counts: [], calls: [], fail: false, needsOpen: false };
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    const h2 = { 'Access-Control-Allow-Origin': '*' };
    const json = (o, st = 200) => r.fulfill({ status: st, contentType: 'application/json',
      headers: h2, body: JSON.stringify(o) });
    if (!u.includes('/boss-expense')) {
      // 公司账那条路也接住，好证明备用金这些动作**没有**误送过去
      if (u.includes('/company-expense')) {
        api.calls.push({ where: 'company', body: JSON.parse(r.request().postData() || '{}') });
        return json({ status: 'ok', people: [] });
      }
      return r.abort('failed');
    }
    if (api.fail) return r.abort('failed');
    const req = JSON.parse(r.request().postData() || '{}');
    api.calls.push({ where: 'boss', body: req });
    if (req.action === 'petty') return json({ status:'ok', scope:'owner',
      people: api.people, holder: api.holder, lastEvent: api.last });
    if (req.action === 'pettyAdd') {
      if (api.needsOpen && req.type !== 'open') return json({ status:'needs_open',
        message: req.person + ' 还没设起点——先填一次他现在手上还剩多少' }, 400);
      api.people = [{ person: req.person, status:'ok', balance: 500, opened: 500, spent: 0 }];
      api.last = { person: req.person, type: req.type, amountUsd: req.amount, date:'2026-09-11' };
      return json({ status:'ok', event: api.last, people: api.people });
    }
    if (req.action === 'pettyUndo') { api.last = null; return json({ status:'ok', people: api.people }); }
    // 盘点：真服务端存什么这边就回什么，差额由服务端算（App 只负责送两个数）
    if (req.action === 'count')
      return json({ status:'ok', last: api.counts[api.counts.length-1] || null,
                    counts: api.counts.slice().reverse() });
    if (req.action === 'countAdd') {
      const ev = { id:'c'+api.counts.length, date:'2026-09-19', countedUsd:req.counted,
                   expectedUsd: req.expected == null ? null : req.expected,
                   diffUsd: req.expected == null ? null
                            : Math.round((req.counted - req.expected)*100)/100 };
      api.counts.push(ev);
      return json({ status:'ok', count:ev, last:ev, counts: api.counts.slice().reverse() });
    }
    if (req.action === 'ledger') return json({ status:'ok', month:req.month, records: [] });
    return json({ status:'ok' });
  });
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(() => localStorage.setItem('expenseTracker_companyToken', 'boss-token'));

  // ---- 还没设起点：要列得出来，而且不许编一个 0 ----
  api.people = [{ person:'Kuang', status:'unset' }, { person:'Seryi', status:'unset' }];
  // 这张卡现在住在首屏，而且只在「收件账户」被选中时出现（2026-09-11 用户要求
  // 从设置页移到老板账那一页）——摆在公司账或他私人账户上全是不相干的数字
  await page.evaluate(() => { data.currentAccountId = getInboxAccountId(); });
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  // 这里原本用 until 等卡片出现——卡片整个不画时它会抛异常、把后面几十条一起弄哑
  //（做假故障时踩到：明明该红一整串，屏幕上一条 ❌ 都没有）。
  // 改成给它时间、然后让断言自己说话；画不出来就当场收场，红得完整。
  await page.waitForTimeout(1200);
  const cardUp = await page.evaluate(() => {
    const el = document.getElementById('boss-petty');
    return !!el.closest('#tab-overview') && el.style.display === 'block'
           && el.innerHTML.includes('Kuang');
  });
  ok('卡片出现在首屏（不是设置页）', cardUp);
  if(!cardUp){ await ctx.close(); } else {
  // 对照组：切到别的账户就不该出现。
  // ⚠️ 2026-09-19 一度把这条翻成「每个账户都显示」，当天就被用户退回来了
  //（「只显示在 boss 账户的那一页，不是让你全部户口都显示」）。别再翻。
  const otherAcc = await page.evaluate(() => {
    const other = data.accounts.find(a => a.id !== getInboxAccountId());
    if(!other) return null;
    data.currentAccountId = other.id;
    renderBossPetty();
    return document.getElementById('boss-petty').style.display;
  });
  ok('★切到别的账户这张卡就收起来', otherAcc === 'none' || otherAcc === null, otherAcc);
  // 第二个收起来的条件：没填公司报账密钥（那时候根本拉不到数据，摆个空卡没意义）
  const noToken = await page.evaluate(() => {
    const t = localStorage.getItem('expenseTracker_companyToken');
    localStorage.removeItem('expenseTracker_companyToken');
    renderBossPetty();
    const d = document.getElementById('boss-petty').style.display;
    localStorage.setItem('expenseTracker_companyToken', t);
    data.currentAccountId = getInboxAccountId();
    renderBossPetty();
    return d;
  });
  ok('没填密钥时也收起来', noToken === 'none', noToken);
  // 上面两条都是「该收起来」。**必须有一条正向的**——不然把卡片写成永远隐藏，
  // 这一组照样全绿。正向那条在上面「首屏那张卡在概览里」，这里再确认一次它回得来。
  ok('★对照组：切回 Boss 账户、密钥还在，卡片要回得来',
     await page.evaluate(() => document.getElementById('boss-petty').style.display) === 'block');
  await page.evaluate(() => { data.currentAccountId = getInboxAccountId(); renderBossPetty(); });
  let html = await page.innerText('#boss-petty');
  ok('没设起点的人也列得出来（否则没有入口去设）',
     html.includes('Kuang') && html.includes('Seryi'), html);
  ok('不编一个 0 出来（0 读起来像「花光了」）', html.includes('还没设起点'), html);

  // ---- 有余额：数字照抄服务端 ----
  api.people = [{ person:'Kuang', status:'ok', balance: 311, opened: 0, spent: 189 },
                { person:'Seryi', status:'unset' }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await until(async () => (await page.innerText('#boss-petty')).includes('311'),
              { what: '余额更新' });
  html = await page.innerText('#boss-petty');
  ok('余额照抄服务端（App 不自己算）', html.includes('311'), html);
  ok('把起点和花掉多少摊开', html.includes('189'), html);

  // ---- 还钱算一轮结束（2026-10-26 用户要的：还清后底下那排字归 0，不再一直叠上去）----
  // 旧的 opened/spent 故意填很大：画面上要是还出现它们，就是没换成「这一轮」那组
  api.people = [{ person:'Kuang', status:'ok', balance: 0, opened: -994.71, spent: 8568.9,
                  since:'2026-10-26', base: 0, given: 0, adjusted: 0, spentSince: 0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(600);
  html = await page.innerText('#boss-petty');
  ok('★还清后讲「10/26 还清后」', html.includes('10/26 还清后'), html);
  ok('★还清后转了／花了都是 0', /转了 US\$0\.00 · 花了 US\$0\.00/.test(html), html);
  ok('★不再讲累计的起点和花掉多少（8568.90 不能出现）',
     !html.includes('8568.90') && !html.includes('994.71'), html);
  api.people = [{ person:'Kuang', status:'ok', balance: 380, opened: -994.71, spent: 8688.9,
                  since:'2026-10-26', base: 0, given: 500, adjusted: 0, spentSince: 120 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(600);
  html = await page.innerText('#boss-petty');
  ok('★下一轮只讲还清之后的：转了 500、花了 120',
     html.includes('转了 US$500.00') && html.includes('花了 US$120.00'), html);
  // 对照组：服务端还没升级（没有 given）→ 照旧讲起点，不能讲成「还清后 $0」
  api.people = [{ person:'Kuang', status:'ok', balance: 311, opened: 0, spent: 189 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(600);
  html = await page.innerText('#boss-petty');
  ok('对照组：旧服务端照旧讲「起点 · 之后花了」', html.includes('之后花了') && !html.includes('还清后'), html);

  // ---- 负数 = 他垫的钱 ----
  api.people = [{ person:'Kuang', status:'ok', balance: -189, opened: 0, spent: 189 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await until(async () => (await page.innerText('#boss-petty')).includes('垫'),
              { what: '垫付提示出现' });
  html = await page.innerText('#boss-petty');
  ok('负数说成「他自己先垫了多少」，不是「手上 -189」', html.includes('自己先垫了'), html);
  ok('告诉他转钱就会自动抵掉（不用另外记一笔）', html.includes('自动抵掉'), html);

  // ---- 转钱：真的送到 /boss-expense，不会误送进公司备用金 ----
  api.calls.length = 0;
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'topup'); });
  await page.fill('#boss-petty-amount', '500');
  await page.evaluate(() => bossPettySubmit());
  await until(() => api.calls.some(c => c.body.action === 'pettyAdd'), { what: '转钱送出去' });
  const add = api.calls.find(c => c.body.action === 'pettyAdd');
  ok('送到老板账那条路（不是公司备用金）', add.where === 'boss', add);
  ok('送的是 topup、人和金额都对',
     add.body.type === 'topup' && add.body.person === 'Kuang' && add.body.amount === 500, add.body);
  // 2026-09-19 起不送 mirror 了：「你手上」是算出来的（账户余额 − 同事手上），
  // Kuang 那格 +500 已经自动让你少 500，服务端再补一笔就是同一笔钱扣两次
  ok('★转钱不再送 mirror（补了就是同一笔钱扣两次）', !add.body.mirror, add.body);
  ok('**一次都没打到公司账那条路**（两本账的钱不能串）',
     api.calls.every(c => c.where === 'boss'), api.calls.map(c => c.where));

  // ---- 还没设起点的人：点「转钱」要被拉回「设起点」，不能按了没反应 ----
  // 2026-09-11 用户实机踩到：按了转钱 5000，服务端写进去了但算不出余额（没有起点），
  // 卡片什么都没变 → 他以为没成功，又按一次 → 两笔 5000。
  api.people = [{ person:'Kuang', status:'unset' }];
  api.calls.length = 0;
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(300);
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'topup'); });
  await page.waitForTimeout(200);
  ok('没设起点时点「转钱」，被拉回「设起点」',
     await page.evaluate(() => bossPettyForm.type) === 'open',
     await page.evaluate(() => bossPettyForm.type));
  ok('而且说明白为什么（不是默默换个 tab）',
     (await page.innerText('#boss-petty-add-note')).includes('起点'),
     await page.innerText('#boss-petty-add-note'));

  // 服务端那一侧也要接得住：页面可能开着好几天没重载，跑的还是旧代码
  api.people = [{ person:'Kuang', status:'ok', balance: 0, opened: 0, spent: 0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(300);
  api.needsOpen = true;
  api.calls.length = 0;
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'topup'); });
  await page.fill('#boss-petty-amount', '5000');
  await page.evaluate(() => bossPettySubmit());
  await page.waitForTimeout(400);
  ok('服务端说 needs_open 时，直接把人带到「设起点」',
     await page.evaluate(() => bossPettyForm.type) === 'open',
     await page.evaluate(() => bossPettyForm.type));
  ok('弹窗没关掉（关掉的话他又得自己找回来）',
     await page.evaluate(() => document.getElementById('modal-boss-petty-add').classList.contains('open')));
  api.needsOpen = false;

  // ---- 转钱不许负数（要往回收钱用「调整」）----
  api.calls.length = 0;
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'topup'); });
  await page.fill('#boss-petty-amount', '-50');
  await page.evaluate(() => bossPettySubmit());
  await page.waitForTimeout(300);
  ok('转钱填负数被挡下来，一个请求都没送出去',
     !api.calls.some(c => c.body.action === 'pettyAdd'), api.calls.map(c => c.body.action));
  ok('而且讲清楚该怎么做', (await page.innerText('#boss-petty-add-note')).includes('调整'),
     await page.innerText('#boss-petty-add-note'));

  // ---- 对照组：拿掉 mirror，别把别的字段一起弄丢 ----
  // 「不送 mirror」这种否定断言，把整个请求体删空也会全绿。所以同一个请求
  // 要再验一次人、类型、金额都还在——否则这组测试测了个寂寞。
  api.people = [{ person:'Kuang', status:'ok', balance: 100, opened: 100, spent: 0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(300);
  api.calls.length = 0;
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'adjust'); });
  await page.fill('#boss-petty-amount', '-12.5');
  await page.evaluate(() => bossPettySubmit());
  await until(() => api.calls.some(c => c.body.action === 'pettyAdd'), { what: '调整送出去' });
  const adj = api.calls.find(c => c.body.action === 'pettyAdd');
  ok('对照组：手工调整也不带 mirror', !adj.body.mirror, adj.body);
  ok('对照组：人、类型、金额一样都没少',
     adj.body.person === 'Kuang' && adj.body.type === 'adjust' && adj.body.amount === -12.5, adj.body);

  // ---- 起点**要**收得下负数：上线之前垫的钱只能靠它带进来 ----
  // 2026-09-11 一度写成不许，当场卡住用户：Kuang 之前垫了 189，那两笔账在老板
  // 自己手机里、不在新账本里，备用金数不到。起点不让填负数的话，这笔历史欠款
  // 就永远进不来，只能手工记在别处——那正是这次改造要消灭的东西。
  api.people = [{ person:'Kuang', status:'unset' }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(300);
  api.calls.length = 0;
  await page.evaluate(() => { bossPettyOpenAdd('Kuang', 'open'); });
  await page.fill('#boss-petty-amount', '-189');
  await page.evaluate(() => bossPettySubmit());
  await until(() => api.calls.some(c => c.body.action === 'pettyAdd'), { what: '起点送出去' });
  const openCall = api.calls.find(c => c.body.action === 'pettyAdd');
  ok('起点收得下负数（他垫了钱、你欠他）',
     openCall.body.type === 'open' && openCall.body.amount === -189, openCall.body);
  ok('提示里讲明白负数是什么意思',
     (await page.evaluate(() => document.getElementById('boss-petty-hint').textContent)).includes('负数'),
     await page.evaluate(() => document.getElementById('boss-petty-hint').textContent));

  // ---- 类别同步：推上去的那份要带删除名单 ----
  // 同事版是「只补不删」，光靠「新的列表里没有它」，老板删掉的类别在同事那边
  // 不会消失。少了这条断言，把 deleted 改成永远送空阵列也全绿（2026-09-11 踩过）。
  await page.evaluate(() => {
    tombstoneOf('category', 'cat_gone');
    saveData();
  });
  api.calls.length = 0;
  await page.evaluate(() => pushBossCategories());
  await until(() => api.calls.some(c => c.body.action === 'categoriesPut'),
              { what: '类别推上去' });
  const put = api.calls.find(c => c.body.action === 'categoriesPut');
  ok('推上去的是自己那份类别（至少有内建那些）',
     Array.isArray(put.body.categories) && put.body.categories.length >= 15,
     put.body.categories && put.body.categories.length);
  ok('删除名单一起送（不然老板删掉的类别在同事那边不会消失）',
     Array.isArray(put.body.deleted) && put.body.deleted.includes('cat_gone'),
     put.body.deleted);
  ok('送的是 id 的阵列，不是整个墓碑物件',
     put.body.deleted.every(x => typeof x === 'string'), put.body.deleted);

  // ---- 对账：大家手上加起来要等于账户余额 ----
  // 2026-09-11 用户要求「我们都填上了，那个总合要对上老板总账」。
  // 老板的钱只有两种去向：花掉了（账本有记录），或还在某个人手上。
  await page.evaluate(() => {
    const acc = getAcc(getInboxAccountId());
    data.transactions = [
      { id:'seed_in', accountId:acc.id, type:'income', amount:10000, date: today(),
        description:'老板注资', categoryId:'cat_other_inc' },
      { id:'seed_out', accountId:acc.id, type:'expense', amount:1000, date: today(),
        description:'花掉的', categoryId:(data.categories.find(c=>c.type==='expense')||{}).id },
    ];
    saveData();
  });
  // 有同事没设起点：**不给数**，把 unset 当 0 减会得出一个看起来像真的、其实少算一个人的数
  api.people = [{ person:'Kuang', status:'ok', balance:4000, opened:4000, spent:0 },
                { person:'Seryi', status:'unset' }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await until(async () => (await page.innerText('#boss-petty')).includes('没设起点'),
              { what: '提示还差谁' });
  let card = await page.innerText('#boss-petty');
  ok('有人没设起点时不给数（unset 当 0 会少算一个人）',
     !card.includes('你（Yang）手上'), card);
  ok('但要说清楚还差谁', card.includes('Seryi'), card);

  // 同事都填上了 → 「你手上」＝ 账户余额 − 同事手上合计
  // 账户：注资 10000 − 花掉 1000 = 9000；同事手上 4000+0 → 你手上 5000
  api.people = [{ person:'Kuang', status:'ok', balance:4000, opened:4000, spent:0 },
                { person:'Seryi', status:'ok', balance:0, opened:0, spent:0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await until(async () => (await page.innerText('#boss-petty')).includes('你（Yang）手上'),
              { what: '「你手上」那一行出现' });
  card = await page.innerText('#boss-petty');
  // 这个 App 的 fmt() 不加千分位，写成 9,000.00 会红——红的是断言不是产品
  ok('账户余额 10000−1000 = 9000', card.includes('9000.00'), card);
  ok('同事手上合计 4000', card.includes('4000.00'), card);
  const mineLine = /你（Yang）手上\s*US\$(-?[\d.]+)/;
  ok('★你手上 = 9000 − 4000 = 5000',
     (card.match(mineLine) || [])[1] === '5000.00', (card.match(mineLine) || [])[1]);
  ok('三个数都摆出来（只给答案的话，对不上时没法自己查）',
     card.includes('账户余额') && card.includes('同事手上合计'), card);
  ok('★管钱的人不再出现在持有人清单里（那正是这次要拆掉的双重记账）',
     !/Yang[\s\S]{0,40}起点/.test(card), card);

  // 对照组：同事手上一变，你手上要跟着变——不是写死的数
  // 少了这组，把「你手上」直接印成账户余额也会全绿，而那正是算错的那一版
  api.people = [{ person:'Kuang', status:'ok', balance:4500, opened:4500, spent:0 },
                { person:'Seryi', status:'ok', balance:0, opened:0, spent:0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(600);
  card = await page.innerText('#boss-petty');
  ok('★对照组：同事多拿 500，你手上就少 500（4500）',
     (card.match(mineLine) || [])[1] === '4500.00', (card.match(mineLine) || [])[1]);

  // 同事手上比账户余额还多 → 算出来是负的，要摆出来说明可能是什么原因
  api.people = [{ person:'Kuang', status:'ok', balance:9500, opened:9500, spent:0 },
                { person:'Seryi', status:'ok', balance:0, opened:0, spent:0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  // 不用 until 等：等不到会当场抛异常、把后面十几条一起弄哑（做 false-red 时踩到）。
  // 给它时间，然后让断言自己说话——红要红得完整。
  await page.waitForTimeout(800);
  card = await page.innerText('#boss-petty');
  ok('算出来是负的时候摆出来（-500）',
     /^[-−]500\.00$/.test(((card.match(mineLine) || [])[1] || '')),
     (card.match(mineLine) || [])[1]);
  ok('讲明白可能是什么原因，不是干摆一个负数',
     card.includes('起点填多了') || card.includes('收入还没记'), card);

  // ---- 一键归还：他把钱还回来，余额归零 ----
  // 2026-09-11 用户要求。底下走的是 adjust 取负——不另开一种事件类型，
  // 省得算余额时又多一条分支（多一条分支就多一个地方会算错）。
  api.people = [{ person:'Kuang', status:'ok', balance: 4005.29, opened: -994.71, spent: 0 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(300);
  await page.evaluate(() => openBossPetty());
  await until(async () => (await page.innerHTML('#boss-petty-body')).includes('已还清'),
              { what: '「已还清」那颗出现' });
  ok('手上还有钱的人才有「已还清」那颗',
     (await page.innerHTML('#boss-petty-body')).includes('已还清'));
  api.calls.length = 0;
  await page.evaluate(() => bossPettyPick(0, 'return'));
  await page.waitForTimeout(200);
  ok('预设填的是他手上全部（最常见的是全额还清）',
     await page.inputValue('#boss-petty-amount') === '4005.29',
     await page.inputValue('#boss-petty-amount'));
  ok('提示说清楚可以只填实收的数',
     (await page.evaluate(() => document.getElementById('boss-petty-hint').textContent)).includes('实际收到'),
     await page.evaluate(() => document.getElementById('boss-petty-hint').textContent));

  // 只还一部分：剩的要继续留在他名下
  await page.fill('#boss-petty-amount', '4000');
  await page.evaluate(() => bossPettySubmit());
  await until(() => api.calls.some(c => c.body.action === 'pettyAdd'), { what: '归还送出去' });
  const back = api.calls.find(c => c.body.action === 'pettyAdd');
  ok('送出去的是 adjust（不另开一种事件类型）', back.body.type === 'adjust', back.body);
  ok('★归还也不送 mirror（钱自动回到你手上，靠的是减法不是补记）',
     !back.body.mirror, back.body);
  ok('金额取负：收回 4000 → -4000', back.body.amount === -4000, back.body);
  ok('备注写明是归还（以后翻记录看得出来这不是随手调的）',
     String(back.body.note || '').includes('归还'), back.body);
  ok('送到老板账那条路', back.where === 'boss', back.where);

  // 归还不许填 0 或负数
  api.calls.length = 0;
  await page.evaluate(() => bossPettyPick(0, 'return'));
  await page.fill('#boss-petty-amount', '0');
  await page.evaluate(() => bossPettySubmit());
  await page.waitForTimeout(300);
  ok('归还填 0 被挡下来，一个请求都没送出去',
     !api.calls.some(c => c.body.action === 'pettyAdd'), api.calls.map(c => c.body.action));

  // 他手上没钱（垫了钱）时，不该出现「已还清」——没东西可还
  api.people = [{ person:'Kuang', status:'ok', balance: -189, opened: 0, spent: 189 }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>{ renderBossPetty(); renderBossPettyBody(); }));
  await page.waitForTimeout(300);
  ok('对照组：他垫了钱的时候没有「已还清」那颗（没东西可还）',
     !(await page.innerHTML('#boss-petty-body')).includes('已还清'));
  await page.evaluate(() => closeModal('modal-boss-petty'));

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
  }
}

// ---------- 【34】类别补齐：新版加的类别，老设备也要有 ----------
// 2026-09-11 用户要求「消费项目老板有的都加下去」。同事那几台手机装得早，
// localStorage 里存的是**第一次打开时**的类别表，之后版本新增的他们永远不会有——
// 选类别时就比老板少好几个。云同步那条路有 mergeSettings 会补，但同事版不接云同步。
//
// 这一块守两件事：缺的要补上；**删过的绝不补回来**（不看墓碑的话，用户嫌用不到
// 删掉的类别会在下次开 App 时全部长回来，而且他会以为是自己没删成）。
console.log('\n【34】内建类别自动补齐，但删过的不复活');
{
  const ctx = await browser.newContext();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.categories) && data.categories.length > 0),
    { what: 'App 启动完成' });

  const total = await page.evaluate(() => DEFAULT_DATA.categories.length);
  ok('内建类别不只一两个（不然这条测试等于没测）', total >= 15, total);

  // 模拟一台装得早的设备：只留前三个类别
  await page.evaluate(() => {
    const keep = data.categories.slice(0, 3).map(c => c.id);
    const trimmed = data.categories.filter(c => keep.includes(c.id));
    localStorage.setItem('expenseTracker_v2', JSON.stringify(
      Object.assign({}, data, { categories: trimmed, deletedCategoryIds: [] })));
  });
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.categories)), { what: '重开完成' });
  const after = await page.evaluate(() => data.categories.length);
  ok('开 App 时把缺的类别补齐了', after === total, { after, total });
  ok('补的是内建那些（id 对得上）',
     await page.evaluate(() => DEFAULT_DATA.categories.every(
       c => data.categories.some(x => x.id === c.id))));
  // 补齐发生在 loadData() 里，本身不写盘——存回本机的时机是下一次 saveData()。
  // 这里断言的是「记一笔账之后，补好的那份真的落到本机了」，那才是用户看得到的效果。
  await page.evaluate(() => saveData());
  ok('记一笔之后补好的类别真的落到本机了',
     await page.evaluate(() => {
       const raw = JSON.parse(localStorage.getItem('expenseTracker_v2') || '{}');
       return (raw.categories || []).length;
     }) === total, await page.evaluate(() => {
       const raw = JSON.parse(localStorage.getItem('expenseTracker_v2') || '{}');
       return (raw.categories || []).length;
     }));

  // ---- 对照组：自己删掉的类别，绝不复活 ----
  const killed = await page.evaluate(() => {
    const victim = data.categories.find(c => c.type === 'expense' && c.id !== 'cat_other_exp');
    // 照 deleteCategory 的做法落墓碑＋移除，不依赖那颗按钮长什么样
    tombstoneOf('category', victim.id);
    data.categories = data.categories.filter(c => c.id !== victim.id);
    saveData();
    return victim.id;
  });
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.categories)), { what: '再重开一次' });
  ok('对照组：删过的类别不会被补回来',
     (await page.evaluate(id => data.categories.some(c => c.id === id), killed)) === false, killed);
  ok('对照组：其他类别还在（不是整份没补）',
     await page.evaluate(() => data.categories.length) === total - 1,
     await page.evaluate(() => data.categories.length));

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【35】设置页「更多设置」折叠：收起来不等于弄丢 ----------
{
  console.log('\n【35】设置页折叠：收着的那五块要点得开，展开状态要记住');
  // 为什么要验：2026-09-13 把 12 个区块压成「常用 + 更多设置」。折叠最怕两件事——
  // 一是收进去的东西再也找不回来（等于功能没了），二是常用的那几块被误收进去。
  // 所以这里既验「点开之后每一样都在」，也**带对照组**验「常用那几块一直看得见」。
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(()=>switchTab('settings'));

  // 常用那几块：任何时候都看得见（对照组——没有这一组的话，整个设置页被折没了也会「通过」）
  const always = ['#sync-status','#inbox-acc-select','#settings-accs',
                  '#settings-recurring','#app-build-info'];
  for(const sel of always){
    ok(`常用区一直看得见 ${sel}`, await page.locator(sel).isVisible(), sel);
  }
  for(const t of ['请假登记','行程管理','老板的访问码']){
    ok(`「老板与员工」那组入口看得见：${t}`,
       await page.locator(`#tab-settings .setting-item:has-text("${t}")`).first().isVisible(), t);
  }

  // 收着的那五块：默认看不见
  const folded = ['#company-token-input','#ai-advanced','#migrate-toggle'];
  for(const sel of folded){
    ok(`默认收着 ${sel}`, !(await page.locator(sel).isVisible()), sel);
  }
  ok('默认收着：导出 CSV',
     !(await page.locator('#more-settings button:has-text("导出 CSV")').isVisible()));

  // 点开 → 每一样都要出来
  await page.click('#more-settings-toggle');
  await page.waitForTimeout(200);
  for(const sel of folded){
    ok(`★点开之后出得来 ${sel}`, await page.locator(sel).isVisible(), sel);
  }
  ok('★点开之后出得来：导出 CSV',
     await page.locator('#more-settings button:has-text("导出 CSV")').isVisible());
  ok('展开时箭头状态跟着改',
     await page.getAttribute('#more-settings-toggle','aria-expanded') === 'true');

  // 消费类别那块也折起来了：默认收着，但标题底下必须写清楚里面有几项，
  // 否则看起来就像「类别整个不见了」。
  ok('消费类别默认收着', !(await page.locator('#settings-cats').isVisible()));
  const catHint = (await page.textContent('#cats-hint')) || '';
  ok('★折起来也看得出里面有几项',
     /支出\s*\d+\s*项/.test(catHint) && /收入\s*\d+\s*项/.test(catHint), catHint);
  ok('类别项数跟数据对得上', catHint.includes(
     String(await page.evaluate(()=>data.categories.filter(c=>c.type==='expense').length))), catHint);
  await page.click('#cats-toggle');
  await page.waitForTimeout(200);
  ok('★点开之后类别列得出来', await page.locator('#settings-cats').isVisible());
  ok('★点开之后「新增类别」点得到',
     await page.locator('#cats-body button:has-text("新增类别")').isVisible());

  // 再点一次收回去
  await page.click('#more-settings-toggle');
  await page.waitForTimeout(200);
  ok('再点一次收回去', !(await page.locator('#company-token-input').isVisible()));

  // 展开状态要记住：重开 App 还是展开的
  await page.click('#more-settings-toggle');
  await page.waitForTimeout(200);
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts)), { what: '重开 App' });
  await page.evaluate(()=>switchTab('settings'));
  ok('★重开 App 还记得展开过', await page.locator('#company-token-input').isVisible());

  // 公司账本送不进去的警示：搬到最上面了，不能跟着折叠一起被收起来
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_moreSettingsOpen','0');
  });
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.transactions)), { what: '再重开一次' });
  await page.evaluate(() => {
    data.transactions.unshift({ id:'qq1', type:'expense', amount:10, date:'2026-09-01',
      categoryId:data.categories[0].id, accountId:data.accounts[0].id,
      company:{ status:'failed', categoryEn:'Meal', error:'密钥不对' } });
    switchTab('settings');
    renderCompanySettings();
  });
  await page.waitForTimeout(150);
  ok('★收着的时候，送不进公司账本的警示照样看得见',
     await page.locator('#company-queue-status').isVisible()
     && ((await page.textContent('#company-queue-status')) || '').includes('没能进公司账本'),
     await page.textContent('#company-queue-status'));

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【36】盘点：拿手上真实的现金去对账面 ----------
{
  console.log('\n【36】盘点：账面 vs 实际数到，差额只记录不抹平');
  // 2026-09-19 用户要的。同一天把「你手上有多少」改成算出来的（账户余额 − 同事手上），
  // 对账那一行就没了——同一个数不再算两遍，就没有第二个数可以对。
  // 盘点是把那道保护换个正确的方式装回来：拿人数出来的真实现金去对账面。
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  const api = { people: [], holder:'Yang', counts: [], calls: [] };
  const json = (o, st=200) => ({ status:st, contentType:'application/json',
    headers:{'Access-Control-Allow-Origin':'*'}, body: JSON.stringify(o) });
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (!/boss-expense/.test(u)) return r.abort('failed');
    const req = JSON.parse(r.request().postData() || '{}');
    api.calls.push(req);
    if (req.action === 'petty')
      return r.fulfill(json({ status:'ok', scope:'owner', people: api.people, holder: api.holder }));
    if (req.action === 'count')
      return r.fulfill(json({ status:'ok', last: api.counts[api.counts.length-1] || null,
                              counts: api.counts.slice().reverse() }));
    if (req.action === 'countAdd') {
      const ev = { id:'c'+api.counts.length, date:'2026-09-19', countedUsd:req.counted,
                   expectedUsd: req.expected == null ? null : req.expected,
                   diffUsd: req.expected == null ? null
                            : Math.round((req.counted - req.expected)*100)/100 };
      api.counts.push(ev);
      return r.fulfill(json({ status:'ok', count:ev, last:ev, counts: api.counts.slice().reverse() }));
    }
    return r.fulfill(json({ status:'ok', records: [] }));
  });
  page.on('dialog', d => d.accept());
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  // 账户：注资 10000 − 花掉 1000 = 9000；同事手上 4000 → 账面你手上 5000
  api.people = [{ person:'Kuang', status:'ok', balance:4000, opened:4000, spent:0 },
                { person:'Seryi', status:'ok', balance:0, opened:0, spent:0 }];
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_companyToken', 'boss-token');
    // 投递箱账户由 getInboxAccountId() 说了算（没设过时它自己猜 acc_boss）。
    // 这里直接问它，别自己挑 accounts[0]——挑错的话账户余额是 0，
    // 红的是测试不是产品（写这组时正是这样红了一片）。
    const acc = getAcc(getInboxAccountId());
    data.currentAccountId = acc.id;
    data.transactions = [
      { id:'s_in', accountId:acc.id, type:'income', amount:10000, date: today(),
        description:'注资', categoryId:(data.categories.find(c=>c.type==='income')||{}).id },
      { id:'s_out', accountId:acc.id, type:'expense', amount:1000, date: today(),
        description:'花掉', categoryId:(data.categories.find(c=>c.type==='expense')||{}).id },
    ];
    saveData();
  });
  await page.evaluate(() => Promise.all([fetchBossPetty({force:true}), fetchBossCount({force:true})])
    .then(()=>renderBossPetty()));
  await page.waitForTimeout(800);

  ok('★账面你手上 = 9000 − 4000 = 5000',
     await page.evaluate(() => bossExpectedOnHand().mine) === 5000,
     await page.evaluate(() => bossExpectedOnHand().mine));
  let card = await page.innerText('#boss-petty');
  ok('没盘过时卡片上劝他盘一次（不是留白）', card.includes('还没盘过点'), card);
  ok('卡片上有盘点按钮', await page.locator('#boss-petty button:has-text("盘点现金")').count() === 1);

  // ---- 数到的比账面少：差额是负的，而且讲明白方向 ----
  await page.evaluate(() => openBossCount());
  await page.waitForTimeout(400);
  ok('弹窗先告诉他账面该有多少（不然他不知道在对什么）',
     (await page.innerText('#boss-count-expected')).includes('5000.00'),
     await page.innerText('#boss-count-expected'));
  await page.fill('#boss-count-amount', '4800');
  await page.waitForTimeout(200);
  const echo = await page.innerText('#boss-count-echo');
  ok('★边打边算差额（按下去才知道的话他会先自己心算一遍）',
     /[-−]200\.00/.test(echo), echo);
  ok('讲明白方向：手上比账面少', echo.includes('有开销还没记'), echo);

  api.calls.length = 0;
  await page.evaluate(() => bossCountSubmit());
  await until(() => api.calls.some(c => c.action === 'countAdd'), { what: '盘点送出去' });
  const add = api.calls.find(c => c.action === 'countAdd');
  ok('★送出去的是「数到多少」和「账面多少」两个数',
     add.counted === 4800 && add.expected === 5000, add);
  // 这是这个功能的命根子：差额只记录，**绝不自动抹平**
  ok('★★盘点一个备用金事件都没生（差额绝不自动抹平）',
     !api.calls.some(c => c.action === 'pettyAdd'), api.calls.map(c => c.action));
  ok('本机账本也没多出一笔「对账调整」',
     await page.evaluate(() => data.transactions.length) === 2,
     await page.evaluate(() => data.transactions.map(t=>t.description)));

  await page.waitForTimeout(500);
  card = await page.innerText('#boss-petty');
  ok('★卡片上留着那个差额（找到那几笔之前，留着比抹掉安全）',
     /[-−]200\.00/.test(card), card);
  ok('卡片上也讲方向', card.includes('有开销还没记'), card);

  // ---- 对照组：对得上时要说「对得上」，不能也摆一个警告 ----
  // 少了这组，把卡片写成「永远显示差额警告」也会全绿
  await page.evaluate(() => openBossCount());
  await page.waitForTimeout(400);
  await page.fill('#boss-count-amount', '5000');
  await page.waitForTimeout(200);
  ok('对照组：对得上时边打边算说「对得上」',
     (await page.innerText('#boss-count-echo')).includes('对得上'),
     await page.innerText('#boss-count-echo'));
  await page.evaluate(() => bossCountSubmit());
  await page.waitForTimeout(700);
  card = await page.innerText('#boss-petty');
  ok('★对照组：对得上时卡片说对得上，不摆警告',
     card.includes('对得上') && !/差 US\$/.test(card), card);

  // ---- 有同事没设起点：账面算不出来，只记「数到多少」，不许拿 0 当账面算假差额 ----
  api.people = [{ person:'Kuang', status:'ok', balance:4000, opened:4000, spent:0 },
                { person:'Seryi', status:'unset' }];
  await page.evaluate(() => fetchBossPetty({force:true}).then(()=>renderBossPetty()));
  await page.waitForTimeout(500);
  ok('★算不出来时 mine 是 null（不拿 0 顶替少算一个人）',
     await page.evaluate(() => bossExpectedOnHand().mine) === null,
     await page.evaluate(() => bossExpectedOnHand().mine));
  await page.evaluate(() => openBossCount());
  await page.waitForTimeout(400);
  ok('弹窗说清楚这次不算差额',
     (await page.innerText('#boss-count-expected')).includes('不算差额'),
     await page.innerText('#boss-count-expected'));
  api.calls.length = 0;
  await page.fill('#boss-count-amount', '123');
  await page.evaluate(() => bossCountSubmit());
  await until(() => api.calls.some(c => c.action === 'countAdd'), { what: '盘点送出去（无账面）' });
  const bare = api.calls.find(c => c.action === 'countAdd');
  ok('★算不出账面时 expected 送 null（不送 0）', bare.expected === null, bare);

  // ---- 负数挡下来：手上的现金不会是负的 ----
  await page.evaluate(() => openBossCount());
  await page.waitForTimeout(300);
  api.calls.length = 0;
  await page.fill('#boss-count-amount', '-5');
  await page.evaluate(() => bossCountSubmit());
  await page.waitForTimeout(400);
  ok('填负数被挡下来，一个请求都没送出去',
     !api.calls.some(c => c.action === 'countAdd'), api.calls.map(c => c.action));
  ok('而且说清楚为什么',
     (await page.innerText('#boss-count-note')).includes('负数'),
     await page.innerText('#boss-count-note'));

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【37】出国：新币跟美金各算各的 ----------
{
  console.log('\n【37】出国开新币账户：卡片、转钱、盘点跟着那种币走，收件按币种分流');
  // 2026-09-23 用户去新加坡前开了一个新币的「Singapore trip」账户，转钱给同事那里
  // 却还是显示美金。查下去更糟：服务端不分币种全加在一起，收件也不看币种——
  // S$50 进了美金账户就变成 US$50。现金是实物，两种钱是两个钱包，不能混。
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  const api = { calls: [], records: [] };
  const json = (o) => ({ status:200, contentType:'application/json',
    headers:{'Access-Control-Allow-Origin':'*'}, body: JSON.stringify(o) });
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (!/boss-expense/.test(u)) return r.abort('failed');
    const req = JSON.parse(r.request().postData() || '{}');
    api.calls.push(req);
    const c = req.currency || 'USD';
    // 假服务端照真服务端的样子：每种币一个钱包
    if (req.action === 'petty') return r.fulfill(json({ status:'ok', holder:'Yang', currency:c,
      people: c === 'SGD'
        ? [{ person:'Kuang', status:'ok', currency:'SGD', balance:800, opened:0, spent:200 },
           { person:'Seryi', status:'ok', currency:'SGD', balance:0, opened:0, spent:0 }]
        : [{ person:'Kuang', status:'ok', currency:'USD', balance:0, opened:-994.71, spent:332.9 },
           { person:'Seryi', status:'ok', currency:'USD', balance:0, opened:0, spent:0 }] }));
    if (req.action === 'count') return r.fulfill(json({ status:'ok', last:null, counts:[] }));
    if (req.action === 'countAdd') {
      const ev = { id:'c1', date:'2026-09-23', countedUsd:req.counted, expectedUsd:req.expected,
                   currency:c, diffUsd: Math.round((req.counted-req.expected)*100)/100 };
      return r.fulfill(json({ status:'ok', count:ev, last:ev, counts:[ev] }));
    }
    if (req.action === 'pettyAdd') return r.fulfill(json({ status:'ok', currency:c, people:[] }));
    if (req.action === 'ledger') return r.fulfill(json({ status:'ok', month:req.month,
      records: api.records.filter(x => x.month === req.month) }));
    return r.fulfill(json({ status:'ok' }));
  });
  page.on('dialog', d => d.accept());
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // 开一个新币账户，把投递箱切过去（用户实际的做法）
  await page.evaluate(() => {
    localStorage.setItem('expenseTracker_companyToken', 'boss-token');
    data.accounts.push({ id:'acc_sg', name:'Singapore trip', currency:'SGD', color:'#e11d48',
                         createdAt: Date.now() });
    setInboxAccount('acc_sg');
    data.currentAccountId = 'acc_sg';
    data.transactions = [{ id:'sg_in', accountId:'acc_sg', type:'income', amount:3000,
      date: today(), description:'带去的新币', categoryId:(data.categories.find(c=>c.type==='income')||{}).id }];
    saveData();
  });
  api.calls.length = 0;
  await page.evaluate(() => Promise.all([fetchBossPetty({force:true}), fetchBossCount({force:true})])
    .then(() => renderBossPetty()));
  await page.waitForTimeout(700);

  ok('★投递箱是新币账户时，bossCur() 是 SGD',
     await page.evaluate(() => bossCur()) === 'SGD', await page.evaluate(() => bossCur()));
  const pettyReq = api.calls.find(c => c.action === 'petty');
  ok('★向服务端要的是新币那个钱包', pettyReq && pettyReq.currency === 'SGD', pettyReq);
  let card = await page.innerText('#boss-petty');
  ok('★卡片上是 S$，不是 US$', card.includes('S$') && !card.includes('US$'), card);
  ok('卡片标题写明是哪种币（同一张卡在两页长得一样，容易看错页）', card.includes('SGD'), card);
  ok('Kuang 的新币余额 S$800', /S\$\s*800\.00/.test(card), card);
  // 你手上 = 新币账户余额 3000 − 同事手上 800 = 2200（全部是新币，没有混美金）
  ok('★你手上用的是新币账户余额减新币钱包（3000 − 800 = 2200）',
     /你（Yang）手上\s*S\$\s*2200\.00/.test(card), card);

  // 转钱：标签写新币、送出去带新币
  await page.evaluate(() => bossPettyOpenAdd('Kuang', 'topup'));
  await page.waitForTimeout(300);
  const lbl = await page.innerText('#boss-petty-amount-label');
  ok('★转钱弹窗的金额标签写着 SGD', lbl.includes('SGD'), lbl);
  api.calls.length = 0;
  await page.fill('#boss-petty-amount', '500');
  await page.evaluate(() => bossPettySubmit());
  await page.waitForTimeout(500);
  const add = api.calls.find(c => c.action === 'pettyAdd');
  ok('★转钱送出去带 currency: SGD', add && add.currency === 'SGD' && add.amount === 500, add);

  // 盘点：标签和送出去的都是新币
  await page.evaluate(() => openBossCount());
  await page.waitForTimeout(400);
  ok('盘点弹窗标签写着 SGD',
     (await page.innerText('#boss-count-amount-label')).includes('SGD'),
     await page.innerText('#boss-count-amount-label'));
  ok('盘点里的账面是新币',
     (await page.innerText('#boss-count-expected')).includes('S$'),
     await page.innerText('#boss-count-expected'));
  api.calls.length = 0;
  await page.fill('#boss-count-amount', '2200');
  await page.evaluate(() => bossCountSubmit());
  await page.waitForTimeout(500);
  const cnt = api.calls.find(c => c.action === 'countAdd');
  ok('★盘点送出去带 currency: SGD', cnt && cnt.currency === 'SGD', cnt);

  // ---- 对照组：切回美金账户，要重拉美金那个钱包，不能拿新币的缓存当美金显示 ----
  // 少了这组，把 bossCur() 写死成 SGD 也会全绿
  const bossId = await page.evaluate(() => {
    const b = data.accounts.find(a => a.id === 'acc_boss') || data.accounts.find(a => a.currency === 'USD');
    setInboxAccount(b.id); data.currentAccountId = b.id; saveData(); return b.id;
  });
  api.calls.length = 0;
  await page.evaluate(() => fetchBossPetty().then(() => renderBossPetty()));   // 不 force：验缓存按币种失效
  await page.waitForTimeout(600);
  const usdReq = api.calls.find(c => c.action === 'petty');
  ok('★对照组：切回美金账户时自己重拉（缓存按币种失效）', !!usdReq, api.calls.map(c => c.action));
  ok('★对照组：重拉的是美金钱包', usdReq && usdReq.currency === 'USD', usdReq);
  card = await page.innerText('#boss-petty');
  ok('★对照组：美金那页显示 US$', card.includes('US$') && !/S\$\s*800/.test(card), card);

  // ---- 收件按币种分流 ----
  // 投递箱在新币账户；同事一个记新币、一个记美金。新币进新加坡那本、美金进 Boss，
  // 而且**数字原样**（S$50 就是 50，不换算，也不会变成 US$50）
  await page.evaluate(() => { setInboxAccount('acc_sg'); saveData(); });
  const month = await page.evaluate(() => today().slice(0, 7));
  const day = await page.evaluate(() => today());
  api.records = [
    { id:'r_sgd', month, reporter:'Kuang', type:'expense', amount:50, currency:'SGD',
      date:day, description:'新加坡打车', createdAt:new Date().toISOString() },
    { id:'r_usd', month, reporter:'Seryi', type:'expense', amount:20, currency:'USD',
      date:day, description:'金边午餐', createdAt:new Date().toISOString() },
  ];
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const placed = await page.evaluate(() => {
    const f = rid => data.transactions.find(t => t.bossRec && t.bossRec.id === rid);
    const a = f('r_sgd'), b = f('r_usd');
    return { sgd: a && { acc: a.accountId, amt: a.amount }, usd: b && { acc: b.accountId, amt: b.amount } };
  });
  ok('★新币那笔进新加坡那本', placed.sgd && placed.sgd.acc === 'acc_sg', placed);
  ok('★美金那笔进 Boss（没有因为投递箱切到新币就被塞进新币账户）',
     placed.usd && placed.usd.acc === bossId, placed);
  ok('数字原样不换算（S$50 就是 50）', placed.sgd && placed.sgd.amt === 50, placed);

  // ---- 没有那种币的账户：先不收，而且要一直讲清楚 ----
  api.records.push({ id:'r_jpy', month, reporter:'Kuang', type:'expense', amount:3000,
    currency:'JPY', date:day, description:'日本拉面', createdAt:new Date().toISOString() });
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  ok('★没有日元账户时，日元那笔先不收（不把 ¥3000 当成新币塞进去）',
     await page.evaluate(() => !data.transactions.some(t => t.bossRec && t.bossRec.id === 'r_jpy')));
  await page.evaluate(() => { switchTab('settings'); renderInboxSettings(); });
  await page.waitForTimeout(300);
  const st = await page.evaluate(() => document.getElementById('inbox-status').innerText);
  // 设置页那句要等登录 Google 才画得出来（沙盒里没登录），所以同时看 inboxState 本身
  const noAcc = await page.evaluate(() => inboxState.noAcc);
  ok('★记住了有几笔日元没地方放（设置页靠这个一直挂着）', noAcc && noAcc.JPY === 1, noAcc);
  // 对照组：开了日元账户之后，下一次收件自动收进去
  await page.evaluate(() => { data.accounts.push({ id:'acc_jp', name:'Japan trip', currency:'JPY',
    createdAt: Date.now() }); saveData(); });
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const jp = await page.evaluate(() => {
    const t = data.transactions.find(x => x.bossRec && x.bossRec.id === 'r_jpy');
    return t && { acc: t.accountId, amt: t.amount };
  });
  ok('★对照组：开了日元账户，下一次收件就自己收进去', jp && jp.acc === 'acc_jp' && jp.amt === 3000, jp);
  ok('开了账户之后那句警告就消失', Object.keys(await page.evaluate(() => inboxState.noAcc)).length === 0,
     await page.evaluate(() => inboxState.noAcc));

  // ---- 账本事后改了币种：已经收进来的那笔要跟着搬到对的币种账户（2026-09-27）----
  // Seryi 回金边才补记，五笔新币记成了 USD、已经同步进 Boss；账本照收据改成 SGD 之后，
  // 「账户只在第一次收的时候决定」会让它一直挂在美金账户——S$ 当 US$ 算，而且看不出来。
  const rUsd = api.records.find(r => r.id === 'r_usd');
  rUsd.currency = 'SGD';
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const moved = await page.evaluate(() => {
    const f = rid => data.transactions.find(t => t.bossRec && t.bossRec.id === rid);
    const a = f('r_usd'), b = f('r_sgd');
    return { fixed: a && { acc: a.accountId, amt: a.amount }, other: b && b.accountId,
             n: data.transactions.filter(t => t.bossRec && t.bossRec.id === 'r_usd').length };
  });
  ok('★账本把币种改成 SGD 后，那笔从美金账户搬进新加坡那本', moved.fixed && moved.fixed.acc === 'acc_sg', moved);
  ok('搬的时候数字不动（还是 20，不换算）', moved.fixed && moved.fixed.amt === 20, moved);
  ok('搬完不会变两笔', moved.n === 1, moved);
  // 对照组：币种没变的那笔，投递箱切回 Boss 之后照样不搬（「只在第一次收的时候决定」仍然成立）
  await page.evaluate(id => { setInboxAccount(id); saveData(); }, bossId);
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  ok('★对照组：币种没变的新币那笔，投递箱切回 Boss 也不会被搬走',
     await page.evaluate(() => { const t = data.transactions.find(x => x.bossRec && x.bossRec.id === 'r_sgd');
                                 return t && t.accountId; }) === 'acc_sg');

  // ---- 行程结束、把新币户口删了：收过的那几笔不许又跑回来（2026-09-28）----
  // 用户：「sg trip 那个行程结束了，我也删掉账户里，但是一直出现还有 6 笔账说我没有 sgd 户口，
  // 昨天已经录入了，为什么还要这些东西跑出来」。删户口时每笔都落了墓碑，但收件只看
  // 「本机有没有这笔」、不看「是不是我删的」，于是每次都当新账、又找不到新币户口。
  await page.evaluate(() => { window.confirm = () => true; deleteAccount('acc_sg'); });
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const afterDel = await page.evaluate(() => ({
    back: data.transactions.filter(t => t.bossRec && ['r_sgd', 'r_usd'].includes(t.bossRec.id)).length,
    noAcc: inboxState.noAcc,
  }));
  ok('★★删了新币户口之后，收过的新币账不会再跑回来', afterDel.back === 0, afterDel);
  ok('★★也不会一直挂着「没有 SGD 户口」', !(afterDel.noAcc && afterDel.noAcc.SGD), afterDel.noAcc);
  // 对照组一：删户口之后才进来、从没收过的新币账 → 没有新币户口时照样讲清楚（只算这一笔）
  api.records.push({ id:'r_sgd_new', month, reporter:'Kuang', type:'expense', amount:15, currency:'SGD',
    date:day, description:'新加坡晚到的一笔', createdAt:new Date().toISOString() });
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const na2 = await page.evaluate(() => inboxState.noAcc);
  ok('★对照组：从没收过的新币账，没有新币户口时照样提醒，而且只算这一笔', na2 && na2.SGD === 1, na2);
  // 对照组二：再开一个新币户口 → 新的那笔收进去；删过的那两笔仍然不回来
  await page.evaluate(() => { data.accounts.push({ id:'acc_sg2', name:'Singapore again', currency:'SGD',
    createdAt: Date.now() }); saveData(); });
  await page.evaluate(() => fetchInbox());
  await page.waitForTimeout(800);
  const sg2 = await page.evaluate(() => ({
    fresh: (data.transactions.find(t => t.bossRec && t.bossRec.id === 'r_sgd_new') || {}).accountId,
    back: data.transactions.filter(t => t.bossRec && ['r_sgd', 'r_usd'].includes(t.bossRec.id)).length,
  }));
  ok('★对照组：开了新币户口，晚到的那笔照样收进去', sg2.fresh === 'acc_sg2', sg2);
  ok('★★开了新户口，删过的那两笔也不会借机跑回来', sg2.back === 0, sg2);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【38】切投递箱时把币种写上去，同事版跟着换 ----------
{
  console.log('\n【38】切投递箱＝告诉同事版现在用哪种币');
  // 2026-09-23 用户：「就不能直接跟着信箱的币种就好，我放新币全部自动跳新币」。
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  const calls = [];
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (!/boss-expense/.test(u)) return r.abort('failed');
    const req = JSON.parse(r.request().postData() || '{}');
    calls.push(req);
    return r.fulfill({ status:200, contentType:'application/json',
      headers:{'Access-Control-Allow-Origin':'*'}, body: JSON.stringify({ status:'ok', records:[] }) });
  });
  // 开机前就放好钥匙：验「开 App 就写一次」
  await ctx.addInitScript(() => localStorage.setItem('expenseTracker_companyToken', 'boss-token'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.waitForTimeout(800);
  const boot = calls.find(c => c.action === 'settingsPut');
  ok('★开 App 就把现在的币种写一次（同事版才有东西读）', !!boot, calls.map(c => c.action));
  ok('写的是投递箱账户的币种', boot && boot.currency === await page.evaluate(() => bossCur()), boot);

  // 切到新币账户 → 马上写 SGD
  calls.length = 0;
  await page.evaluate(() => {
    data.accounts.push({ id:'acc_sg', name:'Singapore trip', currency:'SGD', createdAt: Date.now() });
    saveData();
    setInboxAccount('acc_sg');
  });
  await page.waitForTimeout(500);
  const put = calls.find(c => c.action === 'settingsPut');
  ok('★投递箱切到新币账户，马上写 SGD', put && put.currency === 'SGD', put);

  // 对照组：切回美金账户写 USD——不然把币种写死成 SGD 上面也会绿
  calls.length = 0;
  await page.evaluate(() => {
    const b = data.accounts.find(a => a.currency === 'USD' && a.id !== 'acc_sg');
    setInboxAccount(b.id);
  });
  await page.waitForTimeout(500);
  const back = calls.find(c => c.action === 'settingsPut');
  ok('★对照组：切回美金账户写 USD', back && back.currency === 'USD', back);

  // 没填钥匙：不写（写了也会被服务端拒，白打一个请求）
  calls.length = 0;
  await page.evaluate(() => { localStorage.removeItem('expenseTracker_companyToken'); setInboxAccount('acc_sg'); });
  await page.waitForTimeout(400);
  ok('没填钥匙时不写', !calls.some(c => c.action === 'settingsPut'), calls.map(c => c.action));
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【39】不丢账、不乱显示（2026-10-29 体检修的五个 bug） ----------
{
  console.log('\n【39】账本读坏/存储满/云端超大/外来备注/同一天排序/月份/库存日期');
  const mk = async (opts = {}) => {
    const ctx = await browser.newContext(opts);
    const page = await ctx.newPage();
    const errs = [], dialogs = [];
    page.on('pageerror', e => errs.push(String(e)));
    page.on('dialog', d => { dialogs.push(d.message()); d.accept(); });
    await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
      ? r.continue() : r.abort('failed'));
    return { ctx, page, errs, dialogs };
  };
  const booted = (page) => until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  // ① 本机那份读不出来：原文先另存，不被下一次 saveData 盖掉
  {
    const { ctx, page, dialogs } = await mk();
    await page.addInitScript(() => {
      if (!sessionStorage.getItem('seeded')) {
        sessionStorage.setItem('seeded', '1');
        localStorage.setItem('expenseTracker_v2', '{"accounts":[{"id":"a1"');   // 半截写入
      }
    });
    await page.goto(URL, { waitUntil:'domcontentloaded' });
    await booted(page);
    await page.waitForTimeout(600);   // alert 是 setTimeout 300 之后弹的
    const rescued = await page.evaluate(() => {
      const k = Object.keys(localStorage).find(k => k.startsWith('expenseTracker_v2_corrupt_'));
      return k ? localStorage.getItem(k) : null;
    });
    ok('★读不出来的原文另存了一份（一字不差）', rescued === '{"accounts":[{"id":"a1"', rescued);
    ok('★当场弹窗说明', dialogs.some(m => m.includes('读不出来')), dialogs);
    await page.evaluate(() => saveData());
    ok('saveData 之后另存的那份还在', await page.evaluate(() =>
      Object.keys(localStorage).some(k => k.startsWith('expenseTracker_v2_corrupt_'))));
    await ctx.close();
  }
  // ①对照组：正常的账本照常读，不另存、不弹窗——不然「每次都另存」上面也会绿
  {
    const { ctx, page, dialogs } = await mk();
    await page.addInitScript(() => {
      if (!sessionStorage.getItem('seeded')) {
        sessionStorage.setItem('seeded', '1');
        localStorage.setItem('expenseTracker_v2', JSON.stringify({ accounts:[{ id:'a1', name:'我的', currency:'USD' }],
          transactions:[{ id:'t1', accountId:'a1', type:'expense', amount:5, date:'2026-10-01', categoryId:'x' }] }));
      }
    });
    await page.goto(URL, { waitUntil:'domcontentloaded' });
    await booted(page);
    await page.waitForTimeout(600);
    const st = await page.evaluate(() => ({ n: data.transactions.length, cats: (data.categories||[]).length,
      corrupt: Object.keys(localStorage).some(k => k.startsWith('expenseTracker_v2_corrupt_')) }));
    ok('★对照组：好的账本照常读进来，缺的类别补上默认', st.n === 1 && st.cats > 0 && !st.corrupt, st);
    ok('对照组：不弹「读不出来」', !dialogs.some(m => m.includes('读不出来')), dialogs);
    await ctx.close();
  }

  const { ctx, page, errs, dialogs } = await mk();
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await booted(page);

  // ② 存储满了：不抛错、回 false、讲出来；对照组正常写回 true
  const quota = await page.evaluate(() => {
    const orig = Storage.prototype.setItem;
    Storage.prototype.setItem = function(k, v){
      if (k === 'expenseTracker_v2') { const e = new Error('quota'); e.name = 'QuotaExceededError'; throw e; }
      return orig.call(this, k, v);
    };
    let threw = false, r;
    try { r = saveData(); } catch (e) { threw = true; }
    Storage.prototype.setItem = orig;
    return { threw, r, again: saveData() };
  });
  await page.waitForTimeout(500);
  ok('★存储满了 saveData 不抛错、回 false', !quota.threw && quota.r === false, quota);
  ok('★存储满了当场弹窗说「别重记」', dialogs.some(m => m.includes('存储空间满了') && m.includes('不要重记')), dialogs);
  ok('对照组：存储正常 saveData 回 true', quota.again === true, quota);

  // ③ 云端：小账本存明文（旧版 App 看得懂），大账本存压缩，读回来一字不差
  const cloud = await page.evaluate(async () => {
    if (typeof packCloudPayload !== 'function') return { missing: 'packCloudPayload' };
    const small = { transactions:[{ id:'s1', description:'小' }] };
    const big = { transactions: Array.from({ length: 7000 }, (_, i) => ({ id:'t'+i, accountId:'a1',
      type:'expense', amount: i % 97 + 0.5, date:'2026-10-'+String(i%28+1).padStart(2,'0'),
      description:'午餐 lunch with client 第'+i+'笔', categoryId:'cat_food', updatedAt: 1760000000000 + i })) };
    const ps = await packCloudPayload(small), pb = await packCloudPayload(big);
    const rawBig = new TextEncoder().encode(JSON.stringify(big)).length;
    const back = await unpackCloudPayload(pb), backS = await unpackCloudPayload(ps);
    return { smallPlain: typeof ps.payload === 'string' && !ps.payloadGz,
      bigGz: typeof pb.payloadGz === 'string' && !pb.payload, rawBig, gzLen: (pb.payloadGz||'').length,
      same: JSON.stringify(back) === JSON.stringify(big), sameS: JSON.stringify(backS) === JSON.stringify(small) };
  });
  ok('对照组：小账本照旧存明文 payload', cloud.smallPlain && cloud.sameS, cloud);
  ok('★超过 1MB 的账本改存压缩，压完放得进一份文件', cloud.bigGz && cloud.rawBig > 1024*1024 && cloud.gzLen < 1000*1024, cloud);
  ok('★压缩的那份读回来一字不差', cloud.same, cloud);

  // ④ 外来备注不当代码跑；id 带引号也截不断 onclick
  await page.evaluate(() => {
    window.__pwned = 0;
    const acc = curAcc();
    data.transactions = [
      { id:"x'+(window.__pwned=2)+'", accountId:acc.id, type:'expense', amount:1, date:today(),
        description:'<img src=x onerror="window.__pwned=1">同事记的', categoryId:'cat_food',
        fromStaff:{ by:'<b>K</b>' } },
      { id:'ok1', accountId:acc.id, type:'expense', amount:2, date:today(), description:'普通午餐', categoryId:'cat_food' }];
    saveData(); renderOverview(); switchTab && switchTab('transactions');
  });
  await page.waitForTimeout(300);
  await page.locator('#tx-list .tx-item', { hasText: '同事记的' }).first().click({ timeout: 1500 }).catch(() => {});
  await page.waitForTimeout(200);
  const x = await page.evaluate(() => ({ pwned: window.__pwned,
    txt: document.getElementById('ov-recent').textContent,
    imgs: document.querySelectorAll('#ov-recent img, #tx-list img').length,
    editing: state.editingTxId }));
  ok('★备注里的 <img onerror> 没有执行、原样显示成字', x.pwned === 0 && x.imgs === 0 && x.txt.includes('<img src=x'), x);
  ok('★id 带引号也截不断 onclick（点开编辑拿到的是原 id）', x.pwned === 0 && x.editing === "x'+(window.__pwned=2)+'", x);
  ok('对照组：普通备注照常显示', x.txt.includes('普通午餐'), x.txt);
  await page.evaluate(() => { try{ closeModal('modal-add-tx'); }catch(e){} });

  // ⑤ 同一天记 6 笔：首页「最近」第一条是最后记的那笔
  const recent = await page.evaluate(() => {
    const acc = curAcc();
    data.transactions = Array.from({ length: 6 }, (_, i) => ({ id:'d'+i, accountId:acc.id, type:'expense',
      amount:i+1, date:today(), description:'第'+(i+1)+'笔', categoryId:'cat_food' }));
    data.transactions.unshift({ id:'old', accountId:acc.id, type:'expense', amount:9, date:'2020-01-01',
      description:'很久以前', categoryId:'cat_food' });
    saveData(); renderOverview();
    return [...document.querySelectorAll('#ov-recent .tx-name')].map(e => e.textContent.trim());
  });
  ok('★同一天第 6 笔排在「最近」第一条', recent[0] && recent[0].startsWith('第6笔'), recent);
  ok('对照组：旧日期那笔不挤进最近 5 笔', recent.length === 5 && !recent.some(t => t.includes('很久以前')), recent);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();

  // ⑥ 月份按字串比：手机设在美洲时区，10/1 那笔仍算十月
  {
    const { ctx, page } = await mk({ timezoneId: 'America/Los_Angeles' });
    await page.goto(URL, { waitUntil:'domcontentloaded' });
    await booted(page);
    const m = await page.evaluate(() => {
      const acc = curAcc();
      data.transactions = [{ id:'m1', accountId:acc.id, type:'expense', amount:1, date:'2026-10-01', categoryId:'cat_food' },
                           { id:'m2', accountId:acc.id, type:'expense', amount:1, date:'2026-09-30', categoryId:'cat_food' }];
      return { oct: monthTxs(acc.id, 2026, 9).map(t => t.id), sep: monthTxs(acc.id, 2026, 8).map(t => t.id) };
    });
    ok('★美洲时区：10/1 算十月', m.oct.join() === 'm1', m);
    ok('对照组：9/30 算九月', m.sep.join() === 'm2', m);
    await ctx.close();
  }
  // ⑦ 库存分享的日期：金边凌晨 2:30 写今天，不写昨天
  {
    const { ctx, page } = await mk({ timezoneId: 'Asia/Phnom_Penh' });
    await page.clock.install({ time: new Date('2026-10-29T19:30:00Z') });   // 金边 10/30 02:30
    await page.goto(URL, { waitUntil:'domcontentloaded' });
    await booted(page);
    const txt = await page.evaluate(() => invBuildShareText('wine'));
    ok('★金边凌晨 2:30 的库存分享写 10-30', txt.includes('2026-10-30') && !txt.includes('2026-10-29'), txt.split('\n')[0]);
    await ctx.close();
  }
}

// ---------- 【40】一键备份与恢复（2026-10-29） ----------
{
  console.log('\n【40】一键备份：存出整本账；恢复是合并——找回丢的、不删现有的、删过的不复活');
  const fsMod = await import('node:fs');
  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  const errs = [], dialogs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('dialog', d => { dialogs.push(d.message()); d.accept(); });
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });

  const seed = (n) => page.evaluate((n) => {
    const acc = curAcc();
    data.transactions = Array.from({ length: n }, (_, i) => ({ id:'bk'+i, accountId:acc.id, type:'expense',
      amount: i+1, date: today(), description:'备份测试'+i, categoryId:'cat_food', updatedAt: 1 }));
    data.deletedTxIds = [];
    try{ localStorage.removeItem('expenseTracker_lastBackup'); localStorage.removeItem('expenseTracker_backupSnooze'); }catch(e){}
    saveData(); switchTab('overview'); renderOverview();
  }, n);
  const nudgeShown = () => page.evaluate(() => {
    const el = document.getElementById('ov-backup-nudge'); return !!el && el.style.display !== 'none' && el.offsetHeight > 0; });

  // 提醒条：记录够多又没备份过才出现
  await seed(3);
  ok('对照组：只有 3 笔记录时不提醒备份', !(await nudgeShown()));
  await seed(12);
  ok('★12 笔记录、从没备份过：首页出现备份提醒', await nudgeShown());
  await page.evaluate(() => { localStorage.setItem('expenseTracker_lastBackup', String(Date.now() - 40*86400000)); renderOverview(); });
  ok('★40 天前备份过：照样提醒', await nudgeShown());
  ok('提醒写出了天数', (await page.textContent('#ov-backup-nudge')).includes('40 天'), await page.textContent('#ov-backup-nudge'));
  await page.evaluate(() => { localStorage.setItem('expenseTracker_lastBackup', String(Date.now() - 5*86400000)); renderOverview(); });
  ok('对照组：5 天前备份过：不提醒', !(await nudgeShown()));
  await page.evaluate(() => { localStorage.removeItem('expenseTracker_lastBackup'); renderOverview(); snoozeBackupNudge(); });
  ok('按「稍后」之后提醒收起', !(await nudgeShown()));
  await page.evaluate(() => localStorage.removeItem('expenseTracker_backupSnooze'));

  // 设置页：不用展开「更多设置」就看得到
  await page.evaluate(() => switchTab('settings'));
  ok('★备份按钮在设置页一打开就看得见（不在折叠里）', await page.locator('#backup-btn').isVisible());
  ok('还没备份过时写明', (await page.textContent('#backup-status')).includes('还没备份过'));

  // 一键备份 → 拿到文件
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 5000 }), page.click('#backup-btn')]);
  const path = await dl.path();
  const file = JSON.parse(fsMod.readFileSync(path, 'utf8'));
  ok('★备份文件名带日期', /^expense-backup-\d{4}-\d{2}-\d{2}\.json$/.test(dl.suggestedFilename()), dl.suggestedFilename());
  ok('★文件里是整本账（12 笔、账户、类别都在）', file.app === 'expense-tracker' && file.data.transactions.length === 12
     && file.data.accounts.length > 0 && file.data.categories.length > 0, { app:file.app, n: file.data && file.data.transactions.length });
  ok('备份完写上「上次备份：今天」', (await page.textContent('#backup-status')).includes('今天'), await page.textContent('#backup-status'));
  ok('备份完首页提醒消失', !(await page.evaluate(() => backupNudgeDue())));

  // 之后：正常删一笔（有墓碑）、另外 3 笔「丢了」（没有墓碑，模拟手机这边丢数据）、又新记一笔
  await page.evaluate(() => {
    data.transactions = data.transactions.filter(t => t.id !== 'bk0'); tombstoneTx('bk0');
    data.transactions = data.transactions.filter(t => !['bk1','bk2','bk3'].includes(t.id));
    data.transactions.push({ id:'after1', accountId: curAcc().id, type:'expense', amount: 99, date: today(),
      description:'备份之后记的', categoryId:'cat_food', updatedAt: 2 });
    saveData();
  });
  dialogs.length = 0;
  await page.setInputFiles('#restore-file', path);
  await until(() => page.evaluate(() => data.transactions.some(t => t.id === 'bk1')), { what: '恢复完成' }).catch(() => {});
  const after = await page.evaluate(() => ({ ids: data.transactions.map(t => t.id) }));
  const cnt = (id) => after.ids.filter(x => x === id).length;
  ok('★恢复前先问，并说清楚会加回几笔', dialogs.some(m => m.includes('合并') && m.includes('3 笔')), dialogs);
  ok('★丢掉的 3 笔找回来了', cnt('bk1') === 1 && cnt('bk2') === 1 && cnt('bk3') === 1, after.ids);
  ok('★备份之后记的那笔还在（恢复不是整本覆盖）', cnt('after1') === 1, after.ids);
  ok('★删掉的那笔没有因为恢复复活', cnt('bk0') === 0, after.ids);
  ok('没有重复记录', new Set(after.ids).size === after.ids.length && after.ids.length === 12, after.ids.length);

  // 新手机：本机全空 → 恢复整本
  await page.evaluate(() => { localStorage.removeItem('expenseTracker_v2'); });
  await page.reload({ waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(() => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: '重开完成' });
  const emptyN = await page.evaluate(() => data.transactions.length);
  await page.evaluate(() => switchTab('settings'));
  await page.setInputFiles('#restore-file', path);
  await until(() => page.evaluate(() => data.transactions.length >= 12), { what: '新手机恢复完成' }).catch(() => {});
  const fresh = await page.evaluate(() => ({ n: data.transactions.length,
    stored: (JSON.parse(localStorage.getItem('expenseTracker_v2')||'{}').transactions||[]).length }));
  ok('★新手机（本机是空的）一键恢复整本 12 笔，也写进了手机', emptyN === 0 && fresh.n === 12 && fresh.stored === 12, { emptyN, ...fresh });

  // 选错文件：讲清楚，账本不动
  dialogs.length = 0;
  await page.setInputFiles('#restore-file', { name:'照片.json', mimeType:'application/json', buffer: Buffer.from('{"hello":1}') });
  await page.waitForTimeout(400);   // 断言「没发生」只能真的等
  ok('★选错文件：弹窗说明，账本一笔不少', dialogs.some(m => m.includes('没有记账数据'))
     && await page.evaluate(() => data.transactions.length) === 12, dialogs);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【41】记账更快：常用类别排前面、常记一点就填好、首页提醒没录的固定开销 ----------
{
  console.log('\n【41】记账更快');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [], dialogs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('dialog', d => { dialogs.push(d.message()); d.accept(); });
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  const setup = (txs) => page.evaluate((txs) => {
    if (!data.accounts.some(a => a.id === 'acc_p'))
      data.accounts.push({ id:'acc_p', name:'私人', currency:'USD', color:'#3b82f6', createdAt: Date.now() });
    data.currentAccountId = 'acc_p';
    data.transactions = txs.map((t, i) => ({ id:'q'+i, accountId:'acc_p', type:'expense', date: today(), updatedAt: i, ...t }));
    data.recurring = [];
    saveData(); closeModal('modal-add-tx');
  }, txs);
  const cats = await page.evaluate(() => data.categories.filter(c => c.type === 'expense').map(c => c.id));
  const last = cats[cats.length - 1], first = cats[0];
  const firstBtn = () => page.evaluate(() => {
    const b = document.querySelector('#cat-grid .cat-btn'); return b && b.getAttribute('onclick'); });

  // 类别排序
  await setup(Array.from({ length: 4 }, () => ({ amount: 1, categoryId: last })));
  await page.evaluate(() => showAddTx());
  ok('对照组：记录不到 5 笔时类别保持原顺序', (await firstBtn()).includes(`'${first}'`), await firstBtn());
  await setup(Array.from({ length: 6 }, () => ({ amount: 1, categoryId: last })));
  await page.evaluate(() => showAddTx());
  ok('★最常用的类别排到第一格', (await firstBtn()).includes(`'${last}'`), { want: last, got: await firstBtn() });
  ok('排序不会少掉类别', await page.evaluate(() => document.querySelectorAll('#cat-grid .cat-btn').length) === cats.length);

  // 常记
  await setup([
    { amount: 3.5, categoryId: last, description: '咖啡' },
    { amount: 3.5, categoryId: last, description: '咖啡' },
    { amount: 3.5, categoryId: last, description: '咖啡' },
    { amount: 12, categoryId: first, description: '只记过一次的' },
    { amount: 8, categoryId: first, description: '很久以前', date: '2020-01-01' },
    { amount: 8, categoryId: first, description: '很久以前', date: '2020-01-02' },
  ]);
  await page.evaluate(() => showAddTx());
  const chips = await page.$$eval('#tx-quick .quick-chip', bs => bs.map(b => b.textContent.trim()));
  ok('★记过 3 次的「咖啡 3.50」出现在常记', chips.length === 1 && chips[0].includes('咖啡') && chips[0].includes('3.50'), chips);
  ok('对照组：只记过一次的、60 天以前的不出现', !chips.some(c => c.includes('一次') || c.includes('很久')), chips);
  await page.click('#tx-quick .quick-chip');
  const filled = await page.evaluate(() => ({ amt: document.getElementById('tx-amount').value,
    desc: document.getElementById('tx-desc').value, cat: state.selectedCatId }));
  ok('★点一下：金额、描述、类别都填好', filled.amt === '3.5' && filled.desc === '咖啡' && filled.cat === last, filled);
  const before = await page.evaluate(() => data.transactions.length);
  await page.evaluate(() => saveTx());
  await page.waitForTimeout(300);
  const saved = await page.evaluate(() => data.transactions[data.transactions.length - 1]);
  ok('★再按保存只多一笔，内容正确', await page.evaluate(() => data.transactions.length) === before + 1
     && saved.amount === 3.5 && saved.description === '咖啡' && saved.categoryId === last, saved);
  await page.evaluate(() => editTx('q0'));
  ok('对照组：编辑旧记录时不出现常记', !(await page.locator('#tx-quick-wrap').isVisible()));
  await page.evaluate(() => { closeModal('modal-add-tx'); curAcc().isCompany = true; showAddTx(); });
  ok('对照组：公司账户不出现常记', !(await page.locator('#tx-quick-wrap').isVisible()));
  await page.evaluate(() => { curAcc().isCompany = false; closeModal('modal-add-tx'); });

  // 固定开销提醒
  await setup([]);
  await page.evaluate(() => {
    data.accounts.push({ id:'acc_co', name:'公司', currency:'USD', isCompany:true, createdAt: Date.now() });
    data.recurring = [
      { id:'r1', name:'房租', amount:500, accountId:'acc_p', categoryId:'cat_other_exp' },
      { id:'r2', name:'Netflix', amount:9.99, accountId:'acc_p', categoryId:'cat_other_exp' },
      { id:'r3', name:'公司那项', amount:20, accountId:'acc_co', categoryId:'cat_other_exp' },
    ];
    saveData(); switchTab('overview'); renderOverview();
  });
  const nudge = () => page.evaluate(() => { const el = document.getElementById('ov-recurring-nudge');
    return el && el.style.display !== 'none' ? el.textContent.replace(/\s+/g,' ') : ''; });
  const n1 = await nudge();
  ok('★首页提醒「本月还有 2 项固定开销没录」', n1.includes('2 项') && n1.includes('房租') && n1.includes('Netflix'), n1);
  ok('对照组：公司账户那项不在提醒里（录了也送不进公司账本）', !n1.includes('公司那项'), n1);
  await page.click('#ov-recurring-nudge button:has-text("全部录入")');
  const rec = await page.evaluate(() => data.transactions.filter(t => t.recurId).map(t => t.recurId).sort());
  ok('★按「全部录入」两项都录了', rec.join() === 'r1,r2', rec);
  ok('录完提醒消失', (await nudge()) === '');
  await page.evaluate(() => recordRecurringFromOverview());
  ok('再按一次不会重复录', (await page.evaluate(() => data.transactions.filter(t => t.recurId).length)) === 2);
  // 单项录入
  await page.evaluate(() => { data.transactions = []; saveData(); renderOverview(); });
  await page.click('#ov-recurring-nudge button:has-text("录入") >> nth=1');
  const one = await page.evaluate(() => data.transactions.map(t => t.recurId));
  ok('单独点一项只录那一项', one.length === 1, one);
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【42】搜索所有月份＋近 6 个月趋势（2026-10-29） ----------
{
  console.log('\n【42】搜索（跨月、多词、金额、清除）＋近 6 个月支出趋势（手算对得上、点柱子换月、点分类看走势）');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('dialog', d => d.accept());
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`)
    ? r.continue() : r.abort('failed'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(
    () => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(() => {
    data.accounts.push({ id:'acc_s', name:'搜索测试', currency:'USD', color:'#3b82f6', createdAt: Date.now() });
    data.accounts.push({ id:'acc_o', name:'别的账户', currency:'USD', color:'#999', createdAt: Date.now() });
    data.currentAccountId = 'acc_s';
    const T = (id, date, amount, categoryId, description, type='expense', accountId='acc_s') =>
      ({ id, accountId, type, amount, categoryId, description, date, updatedAt: 1 });
    data.transactions = [
      T('a1','2026-05-03', 120, 'cat_food', '老板午餐 BBQ'),
      T('a2','2026-06-10', 80, 'cat_food', '晚餐'),
      T('a3','2026-07-15', 45.5, 'cat_transport', 'Grab 去机场'),
      T('a4','2026-08-01', 200, 'cat_food', '老板晚餐'),
      T('a5','2026-08-20', 30, 'cat_transport', 'Grab'),
      T('a6','2026-10-02', 60, 'cat_food', '午餐'),
      T('a7','2026-10-05', 1000, 'cat_salary', '工资', 'income'),
      T('a8','2026-03-01', 999, 'cat_food', '6 个月以前的老板饭'),
      T('o1','2026-10-03', 77, 'cat_food', '老板 别的账户', 'expense', 'acc_o'),
    ];
    saveData(); switchTab('transactions');
  });
  const search = async (q) => { await page.fill('#tx-search', q); await page.waitForTimeout(80); };
  const names = () => page.$$eval('#tx-list .tx-name', els => els.map(e => e.textContent.trim()));
  const sumTxt = () => page.textContent('#tx-search-sum');

  await search('老板');
  let n = await names();
  ok('★搜「老板」跨月找到 3 笔（5 月、8 月、3 月），新的在前', n.length === 3 && n[0].includes('老板晚餐') && n[2].includes('6 个月以前'), n);
  ok('对照组：别的账户里的「老板」不算', !n.some(x => x.includes('别的账户')), n);
  ok('★合计写对（120+200+999=1319）', (await sumTxt()).includes('3 笔') && (await sumTxt()).includes('1319.00'), await sumTxt());
  ok('搜索时月份选择器藏起来', !(await page.locator('#tx-month-picker').isVisible()));
  await search('grab 机场');
  n = await names();
  ok('★多个词要同时对上（不分大小写）', n.length === 1 && n[0].includes('机场'), n);
  await search('45.50');
  n = await names();
  ok('★按金额搜（45.50 找到 45.5 那笔）', n.length === 1 && n[0].includes('机场'), n);
  await search('交通');
  const tCat = await page.evaluate(() => (getCat('cat_transport')||{}).name);
  await search(tCat);
  ok('★按类别名搜', (await names()).length === 2, { tCat, n: await names() });
  await page.evaluate(() => setTxFilter('income', document.querySelectorAll('.filter-btn')[2]));
  await search('工资');
  ok('「收入」筛选在搜索时照样生效', (await names()).length === 1);
  await search('午餐');
  ok('对照组：收入筛选下搜「午餐」找不到支出', (await names()).length === 0 && (await page.textContent('#tx-list')).includes('没有对得上'));
  await page.evaluate(() => setTxFilter('all', document.querySelectorAll('.filter-btn')[0]));
  await page.click('#tx-search-clear');
  await page.waitForTimeout(80);
  ok('★按 ✕ 清除：回到按月清单、月份选择器回来', await page.inputValue('#tx-search') === ''
     && await page.locator('#tx-month-picker').isVisible() && !(await page.locator('#tx-search-sum').isVisible()));

  // 趋势
  await page.evaluate(() => { state.anYear = 2026; state.anMonth = 9; state.anTrendCat = null; switchTab('analytics'); renderAnalytics(); });
  const bars = () => page.$$eval('#an-trend .trend-col', els => els.map(e => ({ lbl: e.querySelector('.trend-lbl').textContent,
    val: e.querySelector('.trend-val').textContent, h: parseInt(e.querySelector('.trend-bar').style.height), cur: e.classList.contains('cur') })));
  let b = await bars();
  ok('★6 根柱子：5 月到 10 月，10 月是当前', b.length === 6 && b[0].lbl === '5月' && b[5].lbl === '10月' && b[5].cur && !b[0].cur, b.map(x=>x.lbl));
  // 手算：5月120 6月80 7月45.5 8月230 9月0 10月60（收入不算；3 月那笔在窗口外）
  ok('★每月金额手算对得上', b.map(x=>x.val).join() === 'US$120,US$80,US$46,US$230,—,US$60', b.map(x=>x.val));
  ok('最高那个月柱子最高（8 月）', b[3].h === Math.max(...b.map(x=>x.h)) && b[4].h <= 2, b.map(x=>x.h));
  ok('上个月没支出时写明', (await page.textContent('#an-trend-sub')).includes('上个月没有支出'), await page.textContent('#an-trend-sub'));
  await page.click('#an-trend .trend-col >> nth=3');
  ok('★点 8 月那根柱子，统计切到 8 月', await page.evaluate(() => state.anMonth) === 7
     && (await page.textContent('#an-month-text')).includes('8'));
  b = await bars();
  ok('切到 8 月后窗口是 3 月到 8 月，3 月那笔进来了', b[0].lbl === '3月' && b[0].val === 'US$999' && b[5].cur, b.map(x=>x.lbl+x.val));
  const sub8 = await page.textContent('#an-trend-sub');
  ok('★比上个月：8 月 230 vs 7 月 45.5 → 多 405%', sub8.includes('多 405%'), sub8);
  // 点分类只看那一类
  const foodRow = page.locator('#cat-bars .cat-bar-row').filter({ hasText: await page.evaluate(() => getCat('cat_food').name) });
  await foodRow.first().click();
  b = await bars();
  ok('★点「餐饮」：趋势只算这一类（3~8 月：999,0,120,80,0,200）', b.map(x=>x.val).join() === 'US$999,—,US$120,US$80,—,US$200', b.map(x=>x.val));
  ok('标题写出看的是哪一类，有「看全部」', (await page.textContent('#an-trend-title')).includes(await page.evaluate(() => getCat('cat_food').name))
     && await page.locator('#an-trend-reset').isVisible());
  await page.click('#an-trend-reset');
  b = await bars();
  ok('对照组：按「看全部」回到全部支出', b[5].val === 'US$230' && !(await page.locator('#an-trend-reset').isVisible()), b.map(x=>x.val));
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【43】币种清单有印尼盾（2026-11-10 用户：「币种没有印尼盾」） ----------
{
  console.log('\n【43】新建账户能选印尼盾，金额写成 Rp');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`) ? r.continue() : r.abort('failed'));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await page.waitForTimeout(800);
  const opts = await page.$$eval('#new-acc-currency option', os => os.map(o => o.value));
  ok('★新建账户的币种清单有 IDR', opts.includes('IDR'), opts);
  ok('★印尼盾金额写成 Rp（不是「IDR 」那种认不得的样子）',
     await page.evaluate(() => fmt(150000, 'IDR')) === 'Rp 150,000', await page.evaluate(() => fmt(150000, 'IDR')));
  // 2026-11-11 用户选：大数字、平常不用小数的币不显示小数、加千分位
  const big = await page.evaluate(() => [fmt(1234567.6, 'IDR'), fmt(85000, 'VND'), fmt(-40000, 'KHR'),
                                         fmt(12000, 'KRW'), fmt(1500, 'JPY')]);
  ok('★印尼盾／越南盾／柬币／韩元／日元：不显示小数、加千分位、四舍五入',
     big.join('|') === 'Rp 1,234,568|₫85,000|៛-40,000|₩12,000|¥1,500', big);
  const usd = await page.evaluate(() => [fmt(1234.5, 'USD'), fmt(992, 'SGD')]);
  ok('★对照组：美金／新币照旧两位小数、不加千分位', usd.join('|') === 'US$1234.50|S$ 992.00', usd);
  ok('对照组：没收录的币还是退回「代码 金额」', await page.evaluate(() => fmt(1, 'XYZ')) === 'XYZ 1.00');
  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

// ---------- 【44a】以前在「进阶」选过别家又填了钥匙的手机，开 App 自动换回 bot 的 AI（2027-01-02 用户要的） ----------
{
  console.log('\n【44a】自动换成 bot 的 AI，只换一次');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await ctx.route('**/*', r => r.request().url().startsWith(`http://localhost:${PORT}`) ? r.continue() : r.abort('failed'));
  await ctx.addInitScript(() => { if (!sessionStorage.getItem('s44a')) { sessionStorage.setItem('s44a', '1');
    localStorage.setItem('expenseTracker_aiProvider', 'qwen'); localStorage.setItem('expenseTracker_aiKey_qwen', 'k1'); } });
  const ready = () => until(() => page.evaluate(() => typeof data !== 'undefined' && data.accounts.length > 0 && !!localStorage.getItem('expenseTracker_aiToBot')), { what: 'App 启动完成' });
  await page.goto(URL, { waitUntil:'domcontentloaded' }); await ready();
  ok('★选过 Qwen 的手机换回 bot 的 AI', await page.evaluate(() => getAiProvider()) === '');
  ok('填过的钥匙没删', await page.evaluate(() => getAiKey('qwen')) === 'k1');
  await page.evaluate(() => localStorage.setItem('expenseTracker_aiProvider', 'qwen'));
  await page.reload({ waitUntil:'domcontentloaded' }); await ready();
  ok('★之后自己再选回去，不会又被改掉', await page.evaluate(() => getAiProvider()) === 'qwen');
  await ctx.close();
}

// ---------- 【44】拍收据默认走 bot 的 AI，不写死 Mistral（2026-11-27 用户拍板「方案 A」） ----------
// 背景：页面以前把共用模式写死 provider 'mistral'，设置里也还能选 Mistral；Mistral 免费方案
// 2026-11 起回 402。现在：没填自己的钥匙 → provider 'bot'＋公司密钥、不送任何 AI key；
// 本机存的若是 mistral → 自动改回默认并提示一次；进阶自带钥匙的旧模式照样能用。
{
  console.log('\n【44】拍收据：默认用 bot 的 AI（不要钥匙、不写死 Mistral），自带钥匙仍可用');
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  const calls = [];
  const proxy = { status: 200, body: { text: '{"amount":12.34,"date":null,"merchant":"Test Shop"}', provider: 'Agnes', mode: 'bot' } };
  await ctx.route('**/*', async r => {
    const u = r.request().url();
    if (u.startsWith(`http://localhost:${PORT}`)) return r.continue();
    if (u.startsWith('https://butler-bot.jarixhew.workers.dev/ai-proxy')) {
      calls.push(JSON.parse(r.request().postData() || '{}'));
      return r.fulfill({ status: proxy.status, contentType:'application/json',
        headers:{ 'Access-Control-Allow-Origin':'*' }, body: JSON.stringify(proxy.body) });
    }
    return r.abort('failed');
  });
  // 模拟「这台手机以前选过 Mistral」：开 App 之前就写进去
  await ctx.addInitScript(() => {
    if (!sessionStorage.getItem('seeded44')) {
      localStorage.setItem('expenseTracker_companyToken', 'company-key-abc');
      localStorage.setItem('expenseTracker_aiProvider', 'mistral');
      sessionStorage.setItem('seeded44', '1');
    }
  });
  const toasts = [];
  await page.exposeFunction('__toast44', m => toasts.push(m));
  await page.goto(URL, { waitUntil:'domcontentloaded' });
  await until(() => page.evaluate(() => typeof data !== 'undefined' && Array.isArray(data.accounts) && data.accounts.length > 0),
    { what: 'App 启动完成' });
  await page.evaluate(() => { const o = window.toast; window.toast = m => { window.__toast44(String(m)); return o(m); }; });
  await page.waitForTimeout(1200);

  // 静态：原始码里不许再写死 / 提供 Mistral
  const html = fs.readFileSync(new globalThis.URL('../expense-tracker.html', import.meta.url), 'utf8');
  ok("★共用模式不再写死 'mistral'", !/AI_SHARED_PROVIDER\s*=\s*['"]mistral['"]/.test(html));
  ok("★共用模式是 'bot'", /AI_SHARED_PROVIDER\s*=\s*['"]bot['"]/.test(html));
  const opts = await page.$$eval('#ai-provider-select option', os => os.map(o => o.value));
  ok('★设置下拉里没有 Mistral', !opts.includes('mistral'), opts);
  ok('设置下拉的默认项是 bot 的 AI（空值）', opts[0] === '', opts);
  ok('自带钥匙那栏收在「进阶」里（默认收合）',
     await page.evaluate(() => { const d = document.getElementById('ai-advanced'); return !!d && d.tagName === 'DETAILS' && !d.open
       && d.contains(document.getElementById('ai-provider-select')) && d.contains(document.getElementById('ai-key-input')); }));

  // 本机存的 mistral → 改回默认＋提示一次
  ok('★本机存的 mistral 开 App 后被清掉', await page.evaluate(() => !localStorage.getItem('expenseTracker_aiProvider')));
  ok('★提示了一次「改用 bot 的 AI」', toasts.filter(m => /bot 的 AI/.test(m)).length === 1, toasts);

  const shoot = () => page.evaluate(async () => {
    const c = document.createElement('canvas'); c.width = 400; c.height = 300;
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0,0,400,300);
    g.fillStyle = '#000'; g.font = '28px sans-serif'; g.fillText('TOTAL 12.34', 20, 150);
    if (typeof showAddTx === 'function') showAddTx();
    const a = document.getElementById('tx-amount'); if (a) a.value = '';
    await runReceiptSmartOCR(c);
  });

  // 没自带钥匙 → bot
  await shoot(); await page.waitForTimeout(400);
  ok('★没填钥匙也真的去打了 AI（不是退回本地 OCR）', calls.length === 1, calls.length);
  ok("★provider 送的是 'bot'", calls[0]?.provider === 'bot', calls[0]?.provider);
  ok('★带的是公司报账密钥', calls[0]?.token === 'company-key-abc', calls[0]?.token);
  ok('★没有送任何 AI key', !('apiKey' in (calls[0] || {})), Object.keys(calls[0] || {}));
  ok('识别出的金额填进去了，但要人核对（不是直接入账）',
     await page.evaluate(() => document.getElementById('tx-amount').value === '12.34'), await page.evaluate(() => document.getElementById('tx-amount').value));
  ok('识别出来只是预填：本机账本没多出任何一笔',
     await page.evaluate(() => (data.transactions || []).filter(t => t.amount === 12.34).length === 0));

  // 美元＋瑞尔（2027-01-02）：两种都印读美元；只有瑞尔的换成美元再填，不许把 18,400 当美元
  const curOfAcc = await page.evaluate(() => curAcc().currency);
  ok('★指示里写明这本账是什么币（换账户就跟着换）', (calls[0]?.userText || '').includes(`记进 ${curOfAcc} 的账`) && !/\$\{/.test(calls[0]?.userText || ''), calls[0]?.userText);
  const keep = proxy.body, amt = () => page.evaluate(() => document.getElementById('tx-amount').value);
  proxy.body = { ...keep, text: '{"amount":18400,"currency":"KHR","date":null,"merchant":"X"}' };
  await page.evaluate(() => { const c = curAcc(); window.__cur = c.currency; c.currency = 'USD'; });
  toasts.length = 0; await shoot(); await page.waitForTimeout(400);
  ok('★只有瑞尔：18400 填成 4.6，不是 18400', await amt() === '4.6', await amt());
  ok('★讲清楚是换算过的，而且仍要人核对', toasts.some(m => /18,400/.test(m) && /4000/.test(m)) && await page.evaluate(() => state.amountFromOcr === true), toasts);
  proxy.body = { ...keep, text: '{"amount":18.4,"currency":"USD","date":null,"merchant":"X"}' };
  await shoot(); await page.waitForTimeout(400);
  ok('对照组：美元照填，不换算', await amt() === '18.4', await amt());
  proxy.body = { ...keep, text: '{"amount":-3.7,"currency":"USD","date":null,"merchant":"X"}' };
  await shoot(); await page.waitForTimeout(400);
  ok('★付款截图的 -3.70 填成 3.7', await amt() === '3.7', await amt());
  await page.evaluate(() => { curAcc().currency = 'SGD'; });
  proxy.body = { ...keep, text: '{"amount":18400,"currency":"KHR","date":null,"merchant":"X"}' };
  await shoot(); await page.waitForTimeout(400);
  ok('账户不是美元：不乱换算', await amt() === '18400', await amt());
  ok('★指示跟着换成 SGD', /记进 SGD 的账/.test(calls.at(-1)?.userText || ''));
  // 谁认的、图上另外那个数，要一直写在画面上
  const src = () => page.evaluate(() => { const e = document.getElementById('tx-amount-src'); return e.style.display === 'none' ? '' : e.textContent; });
  await page.evaluate(() => { curAcc().currency = 'USD'; });
  proxy.body = { ...keep, text: '{"amount":68.74,"currency":"USD","others":[{"amount":525.8,"currency":"HKD"}],"date":null,"merchant":"X"}' };
  await shoot(); await page.waitForTimeout(400);
  ok('★画面写着谁认的、另有 525.8 HKD、这本是 USD 账', /Agnes/.test(await src()) && /525\.8 HKD/.test(await src()) && /USD 账/.test(await src()), await src());
  await page.click('#tx-amount-ok');
  ok('按「对的」之后那行收起来', await src() === '', await src());
  const slip = '68.74 USD\n2410208_X\nTrx. id: ZZ1\nOriginal amount: 525.80 HKD\nRrn#: 001705864955';
  const local = (t, c) => page.evaluate(([t, c]) => { const m = ocrPickByCurrency(t, c); return m ? m.amount : ocrExtractAmount(t); }, [t, c]);
  ok('★本机识别：美元账取 68.74（原本取到 Original amount 那行）', await local(slip, 'USD') === 68.74, await local(slip, 'USD'));
  ok('★本机识别：港币账取 525.8', await local(slip, 'HKD') === 525.8, await local(slip, 'HKD'));
  ok('本机识别：只有一种币就照旧（取合计那行）', await local('Coffee 2.00 USD\nTotal 5.50 USD', 'USD') === 5.5, await local('Coffee 2.00 USD\nTotal 5.50 USD', 'USD'));
  ok('本机识别：千分位的瑞尔不干扰', await local('Total: 4.49 USD\n18,400 KHR', 'USD') === 4.49);
  toasts.length = 0; await page.evaluate(() => { curAcc().currency = 'USD'; });
  proxy.body = { ...keep, text: '{"amount":525.8,"currency":"HKD","date":null,"merchant":"X"}' };
  await shoot(); await page.waitForTimeout(400);
  ok('★美元账、图上只有港币：明讲币种不对', toasts.some(m => /HKD 525\.8/.test(m) && /USD/.test(m)), toasts);
  await page.evaluate(() => { curAcc().currency = window.__cur; });
  proxy.body = keep;

  // 选了某家但没填钥匙 → 仍走 bot
  calls.length = 0;
  await page.evaluate(() => localStorage.setItem('expenseTracker_aiProvider', 'qwen'));
  await shoot(); await page.waitForTimeout(400);
  ok('选了 Qwen 但没填钥匙 → 仍走 bot', calls[0]?.provider === 'bot' && !calls[0]?.apiKey, calls[0]);

  // 进阶：自带钥匙的旧模式照样能用
  calls.length = 0;
  await page.evaluate(() => localStorage.setItem('expenseTracker_aiKey_qwen', 'my-qwen-key'));
  await shoot(); await page.waitForTimeout(400);
  ok('★进阶自带 Qwen 钥匙 → provider qwen＋自己的 key', calls[0]?.provider === 'qwen' && calls[0]?.apiKey === 'my-qwen-key', calls[0]);
  ok('自带钥匙时不送公司密钥', !calls[0]?.token, calls[0]);
  await page.evaluate(() => { localStorage.removeItem('expenseTracker_aiKey_qwen'); localStorage.removeItem('expenseTracker_aiProvider'); });

  // bot 的 AI 全挂 → 提示稍后再试或手动输入
  calls.length = 0; toasts.length = 0;
  proxy.status = 502; proxy.body = { error: 'all down', mode: 'bot', allFailed: true };
  await shoot(); await page.waitForTimeout(600);
  ok('★bot 的 AI 全挂 → 提示「稍后再试或手动输入」', toasts.some(m => /稍后再试/.test(m) && /手动输入/.test(m)), toasts);

  // 密钥不对（401）→ 提示查密钥，不要叫人「稍后再试」
  toasts.length = 0;
  proxy.status = 401; proxy.body = { error: '缺少 apiKey，也没有有效的公司报账密钥' };
  await shoot(); await page.waitForTimeout(600);
  ok('密钥不对（401）→ 提示检查密钥，不说 bot 连不上', toasts.some(m => /密钥不对/.test(m)) && !toasts.some(m => /暂时连不上/.test(m)), toasts);

  // 没公司密钥 → 不打 bot（没钥匙用不了 bot 额度）
  calls.length = 0;
  await page.evaluate(() => localStorage.removeItem('expenseTracker_companyToken'));
  await shoot(); await page.waitForTimeout(400);
  ok('没有公司密钥 → 不去打 bot 的 AI', calls.length === 0, calls.length);

  ok('无 JS 报错', errs.length === 0, errs.slice(0,3));
  await ctx.close();
}

await browser.close();
console.log(`\n${fails.length ? '不通过' : '通过'}：${pass} 项通过 / ${fails.length} 项失败`);
if (fails.length) { fails.forEach(f=>console.log('  - '+f)); process.exit(1); }
