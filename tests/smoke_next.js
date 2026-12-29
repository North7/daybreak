/* 首頁冒煙測試（2026-11-11 首頁 index.html 換成新版；舊版 classic.html 和它的 tests/smoke.js 2026-11-17 已刪除）。
   中文／英文 × 桌面／手機：首頁要載得出來、七頁都切得過去而且每頁有卡片、不能有 JS 錯誤、不能橫向捲動；
   另外檢查舊網址（#onchain/sthsig 這種）會轉到新版對應的圖（2026-11-16 起，規則 ㉝），以及分享模式（?share&k=oih）。
   2026-11-25 加簡體（hans）：每一頁畫完後畫面上不能留常見的繁體字（assets/hans.js 沒轉到的），切回繁體要換得回來；介紹頁（根目錄）也開一次簡體。
   用法：先在倉庫根目錄起靜態伺服器（python3 -m http.server 8765），再執行 node tests/smoke_next.js。 */
const { chromium } = require(process.env.PW || 'playwright');
const ROOT = process.env.ROOT || 'http://localhost:8765/app/';   // 2026-11-20 數據頁搬到 /app/
(async () => {
  const b = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {}); let fail = 0;
  const bad = m => { console.log('✗ ' + m); fail++; };
  /* 畫面上（不含語言鈕、給爬蟲的文字版）有幾段字含常見的繁體字／簡體字 */
  const TR = '們這說來為與個對時會後過還麼點買賣價圖頁週鏈線資數據從開關體單幣讀維訊號', SM = '们这说来为与个对时会后过还么点买卖价图页周链线资数据从开关体单币读维讯号';
  const count = (p, chars) => p.evaluate(cs => { const re = new RegExp('[' + cs + ']'), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), out = []; let n; while ((n = w.nextNode())) { const pe = n.parentElement; if (!pe || pe.closest('script,style,[data-nohans],#oc-static,#seo-static,#lgs,#oc-lg')) continue; if (re.test(n.nodeValue)) out.push(n.nodeValue.slice(0, 40)); } return out; }, chars);
  for (const lang of ['zh', 'en', 'hans']) for (const w of [1280, 390]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, reducedMotion: 'reduce' });
    await ctx.addInitScript(l => { localStorage.setItem('daybreak.lang', l); }, lang);
    await ctx.route(/fonts\.(googleapis|gstatic)\.com|country\.is|geojs\.io/, r => r.abort());   // 測試不依賴外部字型與 IP 查詢
    const p = await ctx.newPage(); const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(ROOT);
    await p.waitForFunction(() => document.querySelector('#oc-st .os.front') && document.querySelectorAll('#oc-secs .fc').length > 0, null, { timeout: 30000 });
    const got = await p.evaluate(() => (document.querySelector('#oc-lg [aria-pressed="true"]') || {}).dataset.l);
    if (got !== lang) bad(`${lang} ${w}px：語言按鈕停在 ${got}`);
    const nav = w >= 701 ? '#oc-crumb' : '#oc-tab', n = await p.$$eval(nav + ' [data-ch]', s => s.length); let cards = 0;
    for (let i = 0; i < n; i++) {
      await p.evaluate(([s, k]) => document.querySelector(s + ' [data-ch="' + k + '"]').click(), [nav, i]); await p.waitForTimeout(900);
      const st = await p.evaluate(() => ({ front: (document.querySelector('#oc-st .os.front') || {}).dataset?.k, fc: document.querySelectorAll('#oc-secs .fc, #oc-secs .fr').length,   /* ㉞ 手機上收成清單列的圖也算 */ sw: document.documentElement.scrollWidth }));
      if (String(st.front) !== String(i)) bad(`${lang} ${w}px 第 ${i} 頁：前面那張是 ${st.front}`);
      if (!st.fc) bad(`${lang} ${w}px 第 ${i} 頁：沒有卡片`);
      if (st.sw > w + 1) bad(`${lang} ${w}px 第 ${i} 頁：橫向溢出 ${st.sw}px`);
      if (lang === 'hans') { const left = await count(p, TR); if (left.length) bad(`hans ${w}px 第 ${i} 頁：還有 ${left.length} 段繁體字，例如「${left[0]}」`); }
      cards += st.fc;
    }
    // 2026-12-26 「每張圖怎麼說」點一列要跳到那張圖（12/08–12/25 選擇器寫錯，點了沒反應）
    { await p.evaluate(s => document.querySelector(s + ' [data-ch="5"]').click(), nav); await p.waitForTimeout(900);
      const j = await p.evaluate(async () => { const b = document.querySelector('#oc-secs .fs-r[data-jump]'); if (!b) return '沒有'; const y = scrollY; b.click(); await new Promise(f => setTimeout(f, 900)); return scrollY !== y ? '' : '沒動'; });
      if (j) bad(`${lang} ${w}px「每張圖怎麼說」點了${j}`); }
    // 2026-12-12 Codex 檢視：價格列的數字不能被截（英文 375px 曾被截成「+0.」），每一段都要整段放得進價格列
    { await p.evaluate(() => document.querySelector('#oc-crumb [data-ch="0"], #oc-tab [data-ch="0"]').click()); await p.waitForTimeout(900);
      const clip = await p.evaluate(() => { const bar = document.querySelector('.bp-bar'); if (!bar) return null; const br = bar.getBoundingClientRect();
        return [...bar.children].filter(sp => { const r = sp.getBoundingClientRect(); return r.right > br.right + 1 || r.left < br.left - 1 || sp.scrollWidth > sp.clientWidth + 1; }).map(sp => sp.textContent.trim()); });
      if (clip && clip.length) bad(`${lang} ${w}px 價格列被截：${clip.join('｜')}`); }
    errs.forEach(e => bad(`${lang} ${w}px JS 錯誤：${e}`));
    console.log(`${lang} ${w}px：${n} 頁、${cards} 張卡，錯誤 ${errs.length}`);
    if (lang === 'hans' && w === 1280) {   // 簡體 → 繁體：被轉過的字要換回來
      await p.evaluate(() => document.querySelector('#oc-lg [data-l="zh"]').click()); await p.waitForTimeout(1500);
      const left = await count(p, SM.replace(/[讯号]/g, ''));
      if (left.length) bad(`簡體切回繁體後還有 ${left.length} 段簡體字，例如「${left[0]}」`);
      if (await p.evaluate(() => document.documentElement.lang) !== 'zh-Hant') bad('簡體切回繁體後 <html lang> 不是 zh-Hant');
      const e0 = errs.length; await p.goto(ROOT.replace(/app\/$/, '') + '?intro&lang=hans');   // 介紹頁
      await p.waitForFunction(() => document.getElementById('lgs') && document.getElementById('lgs').dataset.i === '1', null, { timeout: 30000 }).catch(() => bad('介紹頁 ?lang=hans 沒有切到简'));
      const il = await count(p, TR); if (il.length) bad(`介紹頁簡體還有 ${il.length} 段繁體字，例如「${il[0]}」`);
      errs.slice(e0).forEach(e => bad(`介紹頁簡體 JS 錯誤：${e}`));
      console.log('簡體切回繁體、介紹頁簡體：' + (left.length + il.length ? '有問題' : '通過'));
    }
    if (lang === 'zh' && w === 1280) {
      // 2026-12-12 Codex 檢視：回看價格時日漲跌要跟著換（原本停在今天），第一天沒有前一天收盤顯示「—」
      { const r = await p.evaluate(async () => { const bx = document.getElementById('oc-bp'), c = document.getElementById('oc-bpc'); if (!bx || !c) return null; const t0 = c.textContent; bx.focus();
          bx.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true })); await new Promise(f => setTimeout(f, 50)); const t1 = c.textContent;
          bx.dispatchEvent(new KeyboardEvent('keydown', { key: 'Home', bubbles: true })); for (let i = 0; i < 400; i++) bx.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
          await new Promise(f => setTimeout(f, 50)); const t2 = c.textContent; bx.dispatchEvent(new KeyboardEvent('keydown', { key: 'End', bubbles: true })); await new Promise(f => setTimeout(f, 50));
          return { t0, t1, t2, t3: c.textContent }; });
        if (!r) bad('回看價格：找不到價格圖或日漲跌');
        else { if (r.t1 === r.t0) bad(`回看價格：往前一天日漲跌沒變（${r.t0}）`); if (r.t2 !== '—') bad(`回看價格：第一天應顯示「—」，得到 ${r.t2}`); if (r.t3 !== r.t0) bad(`回看價格：按 End 沒回到今天（${r.t3}，應為 ${r.t0}）`);
          console.log('回看價格：' + JSON.stringify(r)); } }
      // 2026-12-12 Codex 檢視附錄 A 的 42 組查詢：每一組都要找得到；「OI」不能再撈出一堆含 oi 字母的圖
      { const Q = ['現貨 CVD', '現貨CVD', 'STH-SOPR', 'STH SOPR', 'MVRV Z-Score', 'BTC ETF', '恐貪', '牛熊', '200MA', '200 日均線', '200日均線', 'MA200', '200WMA', '籌碼分佈', '持幣成本', 'LTH 成本', '長期持有者成本', '月線RSI', '礦工投降', '資金費率', 'funding rate', '恐懼貪婪', '爆倉', '籌碼分布', '比特幣', '交易所餘額', '成交量', 'RSI', '買賣差', 'SOPR', 'MVRV Z', '清算', 'URPD', '未平倉量', 'NUPL', 'CVD', 'MVRV', 'ETF', '已實現價格', 'LTH', '底部', 'OI'];
        await p.goto(ROOT + '?find=x');
        const ok = await p.waitForFunction(() => !document.getElementById('oc-map').hidden && document.querySelectorAll('#oc-mapg .mp-t').length > 50, null, { timeout: 45000 }).then(() => 1, () => 0);
        if (!ok) bad('找圖：?find= 沒有打開找圖');
        else { const res = await p.evaluate(Q => Q.map(q => { const i = document.getElementById('oc-mapq'); i.value = q; i.dispatchEvent(new Event('input', { bubbles: true })); return [q, document.querySelectorAll('#oc-mapg .mp-t:not([hidden])').length]; }), Q);
          const zero = res.filter(r => !r[1]).map(r => r[0]); if (zero.length) bad(`找圖：${zero.length} 組查詢沒有結果：${zero.join('、')}`);
          const oi = (res.find(r => r[0] === 'OI') || [])[1]; if (oi > 8) bad(`找圖：「OI」找到 ${oi} 張，短縮寫應該從字首比對`);
          console.log(`找圖 42 組：零結果 ${zero.length}，OI ${oi} 張`); } }
      // 2026-12-22 圖表對照：換圖、換時間範圍後線和刻度要重畫（12/15 上線後一直抓到標題旁的圖示，圖沒換）；合併後清單排第一的卡也要能選
      { const r = await p.evaluate(async () => { const w = t => new Promise(f => setTimeout(f, t)), T = i => document.querySelectorAll('#oc-cmp .cm-g svg')[i].textContent;
          document.getElementById('oc-mapcm').click(); for (let i = 0; i < 40 && !document.querySelector('#oc-cmp.on .cm-sel'); i++) await w(250);
          // 2026-12-29 下拉改成自己的選單（㊿-10）：點開、打字篩選、點選
          const s0 = document.querySelector('#oc-cmp .cm-sel'); if (!s0) return null; const a = T(1), n = () => document.querySelectorAll('#oc-cmp .cm-o:not([hidden])').length; s0.click(); const all = n(), q = document.querySelector('#oc-cmp .cm-mn input'); q.value = '溢價'; q.dispatchEvent(new Event('input', { bubbles: true })); const find = n() > 0 && n() < all; q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true }));
          const o = document.querySelector('#oc-cmp .cm-o[data-k="p6"]'), has = !!o; if (o) o.click(); const shut = !document.querySelector('#oc-cmp .cm-mn:not([hidden])'); await w(200); const b = T(1);
          document.querySelector('#oc-cmp [data-rg="365"]').click(); await w(200); return { has, find, shut, pick: a !== b, range: b !== T(1) }; });
        if (!r) bad('圖表對照：打不開'); else { if (!r.has) bad('圖表對照：選單裡沒有頂部三指標'); if (!r.find) bad('圖表對照：選單打字篩選沒有作用'); if (!r.shut) bad('圖表對照：選完選單沒有收起來'); if (!r.pick) bad('圖表對照：換圖後線沒有重畫'); if (!r.range) bad('圖表對照：換時間範圍後線沒有重畫'); console.log('圖表對照：' + JSON.stringify(r)); } }
      // 2026-12-22 併掉的卡、搬走的檢視：舊網址要打開現在那張卡的對應檢視
      for (const [q, k, m] of [['k=p6v&m=1', 'p6', 2], ['k=whstrip', 'whale', 4], ['k=cvdd&m=4', 'mbars', 0], ['k=floors&m=3', 'awloss', 1]]) {
        await p.goto(ROOT + '?' + q);
        await p.waitForFunction(([k, m]) => document.querySelector(`#oc-fx.on #oc-olF[data-ck="${k}"] button[data-m="${m}"][aria-pressed="true"]`), [k, m], { timeout: 30000 }).then(() => console.log(`舊網址 ?${q} → ${k} 檢視 ${m}`), () => bad(`舊網址 ?${q} 沒有打開 ${k} 的檢視 ${m}`)); }
      await p.goto(ROOT + '?from=post#onchain/sthsig');   // 從貼文點進來是整頁載入（只換 # 的話是同一頁裡跳，另由 hashchange 處理）
      // 2026-11-16 舊版對外下線（規則 ㉝）：舊網址轉到新版對應的那張圖（?k=sthsig），原本的參數（from）保留、# 拿掉，那張圖的放大檢視要打開
      await p.waitForFunction(() => /[?&]k=sthsig\b/.test(location.search) && /[?&]from=post\b/.test(location.search) && !location.hash && document.querySelector('#oc-fx.on #oc-olF[data-ck="sthsig"]'), null, { timeout: 30000 }).catch(() => bad('舊網址 #onchain/sthsig 沒有轉到新版的 sthsig'));
      console.log('舊網址轉到：' + await p.evaluate(() => location.pathname + location.search + location.hash));
      // 分享模式（2026-11-11）：?share&k=圖代號 直接打開那張圖，頁尾要看得到，座標函式要能用
      const e0 = errs.length;
      await p.goto(ROOT + '?share&k=oih');
      await p.waitForFunction(() => !document.getElementById('oc-fx').hidden && document.querySelector('#oc-olF .ol-c svg'), null, { timeout: 30000 }).catch(() => bad('分享模式沒有打開 oih'));
      const sh = await p.evaluate(() => { const b = document.querySelector('#oc-olF .ol-brand'), r = b && b.getBoundingClientRect(), xy = window.daybreakXY && window.daybreakXY('oih'); return { brand: !!(r && r.height > 0 && r.bottom <= innerHeight + 1), xy: !!(xy && xy.x > 0 && xy.ticks && xy.ticks.length >= 3), view: !!document.querySelector('#oc-olF .sy-view:not([hidden])') && getComputedStyle(document.querySelector('#oc-olF .sy-view') || document.body).display !== 'none' }; });
      if (!sh.brand) bad('分享模式：頁尾（網站名、資料來源、日期）不在畫面內');
      if (!sh.xy) bad('分享模式：daybreakXY 沒有回傳座標或刻度');
      if (sh.view) bad('分享模式：「我們的看法」沒有藏起來');
      if (await p.$$eval('.fc[data-k]', a => a.length) === 0 && await p.$$eval('#oc-olF[data-ck="oih"]', a => a.length) === 0) bad('卡片上沒有圖代號');
      errs.slice(e0).forEach(e => bad(`分享模式 JS 錯誤：${e}`));
      console.log('分享模式：' + JSON.stringify(sh));
    }
    await ctx.close();
  }
  await b.close(); if (fail) { console.log(`共 ${fail} 個問題`); process.exit(1); } console.log('全部通過');
})().catch(e => { console.error(e); process.exit(1); });
