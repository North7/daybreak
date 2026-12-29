/* Daybreak 運營台（2026-11-08 重做；12/15 前叫「破曉運營台」）：發文與回覆合成一個工具、兩個分頁，所有卡片同一套結構。
   今天發文：日報（data/x_post.json）、推薦圖表（data/picks.json＋data/picks/index.json）、快訊（data/flash.json）、長貼文（data/longposts.json），照建議時間排。
   回覆：data/replies.json；原文點開時才即時讀 api.fxtwitter.com。
   卡片：標頭（時間／類型／標題／狀態）→ 點開：說明 → 中文／English 或 回覆／引用 切換 → 文字＋字數 → 配圖 → 動作（主要「發到 X」，其次複製文字、存圖）→ 標記已發。
   已發／已回：手動標記記在這台裝置（localStorage daybreak.done.v2：{鍵: 台北日期}；讀得到舊的 daybreak.longdone、daybreak-replied-<日期>）；
   2026-11-09 起另外直接讀 X 上 @aronlabX（2026-12-05 前是 @songpu717）最近 36 小時的貼文（fxtwitter），對得上的卡片自動算已發／已回，電腦和手機都一樣、不用重標；
   讀到的存在這台裝置（daybreak.onx.v1），打開先用存的，背景只補讀上次之後的。
   標記完成後自動收起、打開下一則。資料格式沒變，排程任務不用改。 */
(function () {
  'use strict';
  var ROOT = '../../', T = Date.now(), MOBILE = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);
  // 2026-12-29：手機 Chrome 開「電腦版網站」時 MOBILE 是 false，但 x.com/intent/post 還是會跳到 X App，App 會把 text 再編碼一次，
  // 內文變成一堆 %20（使用者截圖）。TOUCH 認得出這種手機：文字一律用複製＋貼上，不放進網址
  var TOUCH = MOBILE || navigator.maxTouchPoints > 1;
  var URL_RE = /https?:\/\/\S+/g;
  var FILES = {}, TEXT = {}, CARDS = {};   // FILES／TEXT 的鍵是「卡片鍵|語言或模式」

  // ---------- 小工具 ----------
  function weight(t) {   // 與 pipeline/x_len.py 相同：中日韓全形與 emoji 2、其他 1、網址 23
    var n = (t.match(URL_RE) || []).length * 23; t = t.replace(URL_RE, '');
    for (var ch of t) n += /[ᄀ-ᅟ⺀-꓏가-힣豈-﫿︰-﹏＀-｠￠-￦　-〿\u{1F300}-\u{1FAFF}\u{20000}-\u{3FFFD}]/u.test(ch) ? 2 : 1;
    return n;
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function tpe(d) { return new Date(d).toLocaleDateString('sv-SE', { timeZone: 'Asia/Taipei' }); }
  function hm(d) { return new Date(d).toLocaleTimeString('en-GB', { timeZone: 'Asia/Taipei', hour: '2-digit', minute: '2-digit' }); }
  function md(s) { return s ? s.slice(5).replace('-', '/') : ''; }
  function at(date, hhmm) { return new Date(date + 'T' + hhmm + ':00+08:00'); }
  var TODAY = tpe(Date.now());
  function mime(u) { var e = (String(u).split('?')[0].match(/\.(\w+)$/) || [])[1]; return { mp4: 'video/mp4', gif: 'image/gif', jpg: 'image/jpeg', jpeg: 'image/jpeg' }[e] || 'image/png'; }   // 2026-11-11：長文配圖可以是 GIF／MP4
  function ext(u) { return { 'video/mp4': '.mp4', 'image/gif': '.gif', 'image/jpeg': '.jpg' }[mime(u)] || '.png'; }
  function media(u) { return mime(u) === 'video/mp4' ? '<video src="' + u + '" muted loop playsinline autoplay controls preload="metadata"></video>' : '<img src="' + u + '" alt="" loading="lazy">'; }
  // 2026-11-25 回覆、長文、快訊的資料和配圖改從 /ops-live/ 即時讀 GitHub 上的最新版（functions/ops-live/[[path]].js）：
  // 這些推送不再整站部署（省 Actions 分鐘數）。只在線上網站這樣讀；本機預覽、讀失敗都退回部署的那份
  var LIVE = /(^|\.)aronlab\.dev$/.test(location.hostname), LIVE_RE = /^data\/(replies|longposts|flash|daily_video)(\.json$|\/[\w.\-]+\.(png|jpe?g|gif|webp|mp4)$)/;
  function live(u) { return LIVE && LIVE_RE.test(u) ? 'ops-live/' + u : u; }
  // 2026-12-17 日報配當天的短片：影片在 GitHub Release daily-video，線上從 /ops-live/video/ 讀（同網域才能放進分享選單）
  function vid(name) { return (LIVE ? ROOT + 'ops-live/video/' : 'https://github.com/North7/daybreak/releases/download/daily-video/') + name + '?t=' + T; }
  function img(path) { return ROOT + live(String(path).replace(/^https:\/\/(north7\.github\.io\/daybreak|daybreak\.aronlab\.dev)\//, ''))   /* 2026-11-12：網站搬到 daybreak.aronlab.dev，新舊網址都轉成站內路徑 */ + '?t=' + T; }
  function getJSON(u) {
    function get(x) { return fetch(ROOT + x + '?t=' + T).then(function (r) { if (!r.ok) throw r.status; return r.json(); }); }
    return live(u) === u ? get(u) : get(live(u)).catch(function () { return get(u); });
  }
  function getText(u) { return fetch(ROOT + u + '?t=' + T).then(function (r) { if (!r.ok) throw r.status; return r.text(); }); }
  function copy(t) { try { return navigator.clipboard.writeText(t); } catch (e) { return Promise.reject(e); } }
  function copySync(t) {   // 馬上要切到新分頁時用：當下就複製完，不等 clipboard API（分頁一失焦它可能會被擋）
    var ta = document.createElement('textarea'), ok = false; ta.value = t; ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
    document.body.appendChild(ta); ta.select(); try { ok = document.execCommand('copy'); } catch (e) {} ta.remove(); return ok;
  }
  var toastT;
  function toast(msg) { var el = document.getElementById('toast'); el.textContent = msg; el.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(function () { el.classList.remove('show'); }, 2200); }
  function fans(n) { return n >= 10000 ? (n / 10000).toFixed(1).replace(/\.0$/, '') + ' 萬粉' : Number(n || 0).toLocaleString() + ' 粉'; }
  function ago(iso) { var m = (Date.now() - new Date(iso).getTime()) / 60000; return m < 60 ? Math.max(1, Math.round(m)) + ' 分鐘前' : m < 2880 ? Math.round(m / 60) + ' 小時前' : Math.round(m / 1440) + ' 天前'; }
  function num(n) { return n >= 10000 ? (n / 1000).toFixed(1).replace(/\.0$/, '') + 'K' : Number(n || 0).toLocaleString(); }
  function splitLink(t) {   // 2026-11-06：正文帶連結曝光少約四成，連結那一行拆出來，發完貼在自己的第一則回覆
    var keep = [], link = [];
    String(t || '').split('\n').forEach(function (l) { (/https?:\/\/\S+/.test(l) ? link : keep).push(l); });
    return [keep.join('\n').replace(/\n{3,}/g, '\n\n').trim(), link.join('\n').trim()];
  }
  // 分享選單要在同一次點擊內叫出，圖要先抓好。2026-11-30：一打開就同時抓 60 多張（每張 0.3–1 MB），手機上有一張失敗或超時，
  // 那張卡就永遠停在「圖還在載入」（使用者回報長文和回覆的圖都存不了）。改成：先登記、排隊最多 3 張一起抓、失敗可以重抓；
  // 回覆的圖等卡片打開才抓，按「存圖」時還沒抓好就馬上開抓。
  var WANT = {}, PEND = {}, QUEUE = [], ACTIVE = 0;
  function want(k, urls, names) { if (urls.length) WANT[k] = [urls, names]; }
  function pump() {
    while (ACTIVE < 3 && QUEUE.length) {
      var k = QUEUE.shift(), w = WANT[k]; if (!w || FILES[k]) { delete PEND[k]; continue; }
      ACTIVE++;
      Promise.all(w[0].map(function (u, i) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.blob(); }).then(function (b) { return new File([b], w[1][i], { type: mime(u) }); }); }))
        .then(function (fs) { FILES[k] = fs; }, function () {})
        .then(function () { ACTIVE--; delete PEND[k]; pump(); });
    }
  }
  function prefetch(k, urls, names) {
    if (urls) want(k, urls, names);
    if (!WANT[k] || FILES[k] || PEND[k]) return;
    PEND[k] = 1; QUEUE.push(k); pump();
  }

  // ---------- 已發／已回（這台裝置） ----------
  var DK = 'daybreak.done.v2', DONE = {};
  try { DONE = JSON.parse(localStorage.getItem(DK) || '{}'); } catch (e) {}
  try {   // 舊版的紀錄併進來
    var old = JSON.parse(localStorage.getItem('daybreak.longdone') || '{}');
    Object.keys(old).forEach(function (id) { if (!DONE['long:' + id]) DONE['long:' + id] = old[id]; });
    Object.keys(localStorage).forEach(function (k) {
      var m = /^daybreak-replied-(\d{4}-\d\d-\d\d)$/.exec(k); if (!m) return;
      JSON.parse(localStorage.getItem(k) || '[]').forEach(function (id) { if (!DONE['reply:' + id]) DONE['reply:' + id] = m[1]; });
    });
  } catch (e) {}
  function saveDone() { try { localStorage.setItem(DK, JSON.stringify(DONE)); } catch (e) {} }
  var POSTED = {};   // 資料裡的 posted（台北日期）：Claude 記錄已發出的，每台裝置都算已發
  // 2026-11-09 使用者：電腦標過的，手機出門看又要全部重標。改成直接讀 X 上我們實際發了什麼（見下面「X 上已發」），ONX：{鍵: 發出時間毫秒}
  var ONX = {};
  function isDone(k) { return !!DONE[k] || !!POSTED[k] || !!ONX[k]; }
  // 2026-11-08：「不發／不回」標記（這台裝置，daybreak.skip.v2：{鍵: 台北日期}）；和已發互斥
  var SK = 'daybreak.skip.v2', SKIP = {};
  try { SKIP = JSON.parse(localStorage.getItem(SK) || '{}'); } catch (e) {}
  function saveSkip() { try { localStorage.setItem(SK, JSON.stringify(SKIP)); } catch (e) {} }
  function isSkip(k) { return !!SKIP[k] && !isDone(k); }
  // 2026-11-08 成效：一次連發 18 則的那批，每則瀏覽中位數只有 14（分開發的 20–47）。
  // 記下每則「已回」的時間（只記在這台裝置，daybreak.donetimes：{鍵: 毫秒}）（11/29 起不再提醒連發，節奏由使用者自己把控）。
  var TK = 'daybreak.donetimes', DT = {};
  try { DT = JSON.parse(localStorage.getItem(TK) || '{}'); } catch (e) {}
  function paceNote() { return ''; }   // 2026-11-29 使用者：「節奏我自己把控」，連發提醒拿掉（一場 20 則、一分鐘 2 則那版只上線了一下）；已回時間照樣記在 DT

  function footHtml(k, reply) {
    var L = reply ? ['已回', '標記已回', '不回'] : ['已發', '標記已發', '不發'];
    if (POSTED[k]) return '<div class="foot"><span class="note">已記錄發出（' + md(POSTED[k]) + '）</span></div>';
    if (ONX[k] && !DONE[k]) return '<div class="foot"><span class="note">X 上已' + (reply ? '回' : '發') + '（' + hm(ONX[k]) + '，自動對到的）</span></div>';
    if (isDone(k)) return '<div class="foot"><button class="done-btn on" data-act="done">✓ ' + L[0] + ' · 復原</button></div>';
    if (isSkip(k)) return '<div class="foot"><button class="skip-btn on" data-act="skip">已設為' + L[2] + ' · 復原</button></div>';
    return '<div class="foot"><button class="skip-btn" data-act="skip">' + L[2] + '</button><button class="done-btn" data-act="done">' + L[1] + '</button></div>';
  }

  // ---------- 分頁 ----------
  var TAB = (location.hash || '').replace('#', '') || document.body.dataset.tab || 'today';
  function setTab(t) {
    TAB = t === 'replies' ? 'replies' : 'today';
    document.querySelectorAll('.tab').forEach(function (b) { b.classList.toggle('on', b.dataset.tab === TAB); });
    document.querySelectorAll('.view').forEach(function (v) { v.hidden = v.id !== 'v-' + TAB; });
    history.replaceState(null, '', '#' + TAB);
    document.title = TAB === 'replies' ? '回覆 · Daybreak 運營台' : '今天發文 · Daybreak 運營台';
  }

  // ---------- 共用的卡片內容 ----------
  function countLine(t, lim, longMode) {
    var w = weight(t);
    if (longMode) return '<div class="count"><span>長文 · X 先顯示前 280 字左右，重點放前兩段</span><span class="' + (w > lim ? 'over' : '') + '">' + [...t].length + ' 字</span></div>';
    return '<div class="count"><span></span><span class="' + (w > lim ? 'over' : '') + '">' + w + ' / ' + lim + '</span></div>';
  }
  function imgActs(k, imgs, names) {
    if (!imgs.length) return '';
    if (MOBILE) return '<button class="btn" data-act="save" data-k="' + k + '">存圖</button>';
    return imgs.map(function (u, i) {
      var n = imgs.length > 1 ? ' ' + (i + 1) : '';
      return (window.ClipboardItem && mime(u) === 'image/png' ? '<button class="btn" data-act="copyimg" data-k="' + k + '" data-i="' + i + '">複製圖片' + n + '</button>' : '') +
        '<a class="btn ghost" href="' + u + '" download="' + esc(names[i]) + '">下載' + n + '</a>';
    }).join('');
  }
  function imgWait(imgs) {   // 圖還沒更新時，存圖類的按鈕先停用
    if (MOBILE) return '<button class="btn" disabled>存圖</button>';
    return imgs.map(function (u, i) { var n = imgs.length > 1 ? ' ' + (i + 1) : ''; return (window.ClipboardItem && mime(u) === 'image/png' ? '<button class="btn" disabled>複製圖片' + n + '</button>' : '') + '<button class="btn ghost" disabled>下載' + n + '</button>'; }).join('');
  }
  function textBlock(t, foldable) {
    var long = t.length > 420 || (foldable && t.split('\n').length > 9);
    return '<pre class="txt' + (long ? ' fold' : '') + '">' + esc(t) + '</pre>' + (long ? '<button class="linkish" data-act="unfold">展開全文</button>' : '');
  }
  function noteBlock(note) {
    if (!note) return '';
    var long = note.length > 90;
    return '<p class="note' + (long ? ' clamp2' : '') + '">' + esc(note) + '</p>' + (long ? '<button class="linkish" data-act="unclamp">看完整說明</button>' : '');
  }

  // ---------- 今天發文 ----------
  var POSTS = [];
  var TYPE = { daily: ['日報', 't-daily'], pick: ['推薦圖表', 't-pick'], long: ['長貼文', 't-long'], flash: ['快訊', 't-flash'] };

  // ---------- 圖還沒更新（2026-11-24） ----------
  // 網站每天 08:26 左右先推解讀（x_post.json、picks.json 換成新的一期），share.yml 08:35 左右才把分享圖、推薦圖表畫好推上來。
  // 中間這幾分鐘小幫手會拿舊圖配新文字（11/24 No.049 的文字配 No.048 的圖，差點發出去）。
  // 分享圖本身沒有日期：同一個 share 提交一定會一起寫 data/picks/index.json（picks.py）和 data/intro.js（首頁重建），
  // 兩個的日期有一個追上 x_post.json 就算圖到了（兩步都設 continue-on-error，所以看兩個）。推薦圖表看 index.json 有沒有追上 picks.json。
  // 圖沒到：圖上蓋提示、發文和存圖的按鈕先停用，每 45 秒重抓一次，到了自動換上。真的卡住可以按「我看過圖是新的」放行這一張。
  var WAIT = { daily: false, pick: false, video: false, have: '', poll: 0, at: 0 }, FORCE = {};
  function introOf(js) {
    if (!js) return null;
    var d = /"date":"(\d{4}-\d\d-\d\d)"/.exec(js), n = /"issue":(\d+)/.exec(js);
    return d ? { date: d[1], issue: n ? +n[1] : 0 } : null;
  }
  function judge(xp, pj, ix, intro, dv) {
    var got = [ix && ix.date, intro && intro.date].filter(Boolean).sort().pop() || '';   // 現在線上的圖是哪一天的
    WAIT.have = got;
    WAIT.video = !!(xp && !(dv && dv.date === xp.date && dv.video));   // 日報的短片還沒好（2026-12-17）
    WAIT.daily = !!(xp && got && got < xp.date) && WAIT.video;   // 兩個都讀不到就不知道，不擋；影片好了就用影片，不等分享圖
    WAIT.pick = !!(pj && pj.picks && pj.picks.length && ix && ix.date < pj.date);
  }
  function waitOn(k) { return !FORCE[k.split('|')[0]] && (k.indexOf('daily:') === 0 ? WAIT.daily : k.indexOf('pick:') === 0 ? WAIT.pick : false); }
  function late() { return Date.now() > at(TODAY, '08:55').getTime(); }
  var SUN = '<svg class="sunrise" viewBox="0 0 40 21" aria-hidden="true"><g class="sun"><circle cx="20" cy="19.5" r="6"/><path d="M20 8.5v-3M12.2 11.7l-2.1-2.1M27.8 11.7l2.1-2.1M9 19.5H6M34 19.5h-3"/></g><path class="hz" d="M3 19.5h34"/></svg>';   // 地平線以下由 svg 邊界裁掉
  function waitOverlay(k) {
    return '<div class="wait-ov" role="alert">' + SUN +
      '<b>圖還在產生（約 08:35 完成），先別發</b>' +
      '<span>' + (WAIT.have ? '網站上的圖還是 ' + md(WAIT.have) + ' 的，' : '') + '每 45 秒自動重抓，好了會自己換上<span class="at">' + (WAIT.at ? ' · 上次 ' + hm(WAIT.at) : '') + '</span></span>' +
      (late() ? '<span class="late">比平常晚很多，可能卡住了：<a href="https://github.com/North7/daybreak/actions/workflows/share.yml" target="_blank" rel="noopener">看 share.yml ↗</a></span>' : '') +
      '<button class="linkish" data-act="force" data-k="' + esc(k.split('|')[0]) + '">我看過圖是新的，照樣用</button></div>';
  }
  function waitBanner() {
    var w = POSTS.filter(function (p) { return !isDone(p.key) && !isSkip(p.key) && waitOn(p.key); });
    if (!w.length) return '';
    var names = []; if (w.some(function (p) { return p.type === 'daily'; })) names.push('日報'); if (w.some(function (p) { return p.type === 'pick'; })) names.push('推薦圖表');
    return '<div class="wait-banner" role="alert">' + SUN + '<div><b>' + names.join('、') + '的圖還沒更新，先別發</b>' +
      '<span>文字已經是新的一期，網站約 08:35 才把圖畫好；每 45 秒自動重抓，換上新圖後這條會消失。' + (late() ? '已經比平常晚很多，可能卡住了。' : '') + '</span></div></div>';
  }

  function buildPosts(xp, fl, lp, pj, ix, intro, dv) {
    var out = [];
    judge(xp, pj, ix, intro, dv);
    if (xp) {   // 日報：每天早上日報出來就發
      // 2026-12-17 使用者：「以後每天的日報文，要配影片，而不是圖」。影片 session 做好當天短片會寫 data/daily_video.json；
      // 日期對上就中文配影片，還沒好先放分享圖（備用），每 45 秒重抓，影片到了自動換上。英文版照舊配英文分享圖。
      var hasV = !WAIT.video;
      var d = { key: 'daily:' + xp.date, type: 'daily', when: at(TODAY, hasV ? '08:30' : '09:15'), title: 'No.' + String(xp.edition || 0).padStart(3, '0') + ' 日報', sub: md(xp.date) + ' 收盤' + (hasV ? ' · 配影片' : ''),
        note: hasV ? '' : '今天的影片還在做（日報出來後約 40 分鐘），好了會自動換上；下面的分享圖只是備用。', langs: {} };
      [['zh', xp.image_zh], ['en', xp.image_en]].forEach(function (L) {
        if (!xp[L[0]]) return; var sp = splitLink(xp[L[0]]);
        var v = hasV && L[0] === 'zh';
        d.langs[L[0]] = { text: sp[0], link: sp[1], imgs: v ? [vid(dv.video)] : L[1] ? [img(L[1])] : [], names: [v ? dv.video : 'daybreak-' + xp.date + '-' + L[0] + '.png'], lim: 25000, long: true };
      });
      out.push(d);
    }
    if (pj || ix) {   // 推薦圖表：解說和圖同一天才放解說；解說比圖新（圖還在畫）就先放新解說、圖等著（2026-11-24，之前會改放前一天的舊圖）
      var withText = pj && pj.picks && pj.picks.length && (!ix || ix.date === pj.date || WAIT.pick);
      var list = withText ? pj.picks : (ix && ix.picks) || [], date = withText ? pj.date : ix && ix.date;
      var names = {}; ((ix && ix.picks) || []).forEach(function (x) { names[x.id] = x; });
      list.forEach(function (q) {
        var nm = (names[q.id] || {}).name || {}, p = { key: 'pick:' + date + ':' + q.id, type: 'pick', when: at(TODAY, (q.post_at || '12:00').slice(0, 5)),
          title: q.q_zh || nm.zh || q.id, sub: nm.zh || '', note: q.why, link: (names[q.id] || {}).link, langs: {} };
        ['zh', 'en'].forEach(function (lang) {
          if (withText && !q[lang]) return;   // 2026-11-20 #243 起推薦圖表只寫中文：沒有英文解說就不建英文分頁
          var ch = lang === 'zh' ? (q.chart || 'data/picks/' + q.id + '.png') : (q.chart_en || 'data/picks/' + q.id + '-en.png');
          // 2026-11-25 使用者：「推薦圖表的標題不在正文內，小助手發文會丟失標題」：複製的貼文第一行放標題，空一行接解說（解說開頭已經是標題就不重複；280 由網站 picks.py check 算整則）
          var body = (withText && q[lang]) || '', tt = ((lang === 'zh' ? q.q_zh : q.q_en) || '').trim();
          if (body && tt && body.replace(/\s+/g, '').indexOf(tt.replace(/\s+/g, '').replace(/[。.]$/, '')) !== 0) body = tt + '\n\n' + body;
          p.langs[lang] = { text: body, imgs: [img(ch)], names: ['daybreak-' + date + '-' + q.id + (lang === 'en' ? '-en' : '') + '.png'], lim: 280 };
        });
        out.push(p);
      });
    }
    ((fl && fl.items) || []).filter(function (x) { return tpe(x.time) === TODAY; }).forEach(function (x) {   // 快訊：只留今天的
      var f = { key: 'flash:' + x.id, type: 'flash', when: new Date(x.time), title: x.title || '快訊', note: x.note, langs: {} };
      ['zh', 'en'].forEach(function (lang) {
        if (!x[lang]) return; var sp = splitLink(x[lang]);
        f.langs[lang] = { text: sp[0], link: sp[1], imgs: x.image ? [img('data/flash/' + x.id + '-' + lang + '.png')] : [], names: ['daybreak-flash-' + x.id + '-' + lang + '.png'], lim: 280 };
      });
      out.push(f);
    });
    ((lp && lp.items) || []).forEach(function (x) {   // 長貼文：沒發的一直留著；之前就標記已發的不再顯示
      var k = 'long:' + x.id; if (x.posted) POSTED[k] = x.posted;
      if ((DONE[k] || x.posted || SKIP[k] || '9') < TODAY) return;
      var ims = (x.images || []).map(img), L = { key: k, type: 'long', when: new Date(x.time), title: x.title || '', note: x.note, langs: {} };
      // 2026-12-15：12/07 起長文沒寫 posted，X 同步又只看 36 小時，一週前的長文天天排在最上面「該發了」。超過 36 小時的另收一組
      L.old = Date.now() - L.when.getTime() > 36 * 3600e3;
      ['zh', 'en'].forEach(function (lang) {
        if (!x[lang]) return;
        // 2026-11-09 使用者：長文是直接貼成一則貼文，複製要帶標題。標題語言跟這一版相同、內文開頭又沒有標題時，加在最前面（英文長文的標題前綴「(EN) 」拿掉）
        var tt = (x.title || '').replace(/^[(（]EN[)）]\s*/, '').trim(), body = x[lang];
        if (tt && /[一-鿿]/.test(tt) === (lang === 'zh') && body.replace(/\s+/g, '').indexOf(tt.replace(/\s+/g, '').replace(/[。.]$/, '')) !== 0) body = tt + '\n\n' + body;
        L.langs[lang] = { text: body, imgs: ims, names: ims.map(function (_, i) { return 'daybreak-' + x.id + (ims.length > 1 ? '-' + (i + 1) : '') + (lang === 'en' ? '-en' : '') + ext(ims[i]); }), lim: 25000, long: true };
      });
      out.push(L);
    });
    out.forEach(function (p) { Object.keys(p.langs).forEach(function (l) { var o = p.langs[l]; TEXT[p.key + '|' + l] = o.text; prefetch(p.key + '|' + l, o.imgs, o.names); }); CARDS[p.key] = p; });
    return out;
  }

  function postCard(p) {
    var dn = isDone(p.key), sk = isSkip(p.key), langs = Object.keys(p.langs), first = langs[0], now = Date.now();
    var day = tpe(p.when), st = dn ? '<span class="state ok">已發</span>' : sk ? '<span class="state">不發</span>' : p.old ? '<span class="state">沒標記</span>' : waitOn(p.key) ? '<span class="state wait">等新圖</span>' : p.when.getTime() <= now ? '<span class="state due">該發了</span>' : '<span class="state">稍後</span>';
    var tl = day === TODAY ? hm(p.when) : (day < TODAY ? '之前 ' : '') + md(day) + ' ' + hm(p.when);
    var h = '<button class="card-h stack" data-act="toggle"><span class="row1"><span class="time">' + tl + '</span><span class="chip ' + TYPE[p.type][1] + '">' + TYPE[p.type][0] + '</span>' +
      '<span class="sp"></span>' + st + '<span class="chev">›</span></span><span class="title">' + esc(p.title) + (p.sub ? '<small>' + esc(p.sub) + '</small>' : '') + '</span></button>';
    var b = noteBlock(p.note) + (p.link ? '<p class="note"><a href="' + esc(p.link) + '" target="_blank" rel="noopener">網站上的這張圖 ↗</a></p>' : '');
    if (langs.length > 1) b += '<div class="seg">' + langs.map(function (l) { return '<button data-act="lang" data-v="' + l + '" class="' + (l === first ? 'on' : '') + '">' + (l === 'zh' ? '中文' : 'English') + '</button>'; }).join('') + '</div>';
    b += langs.map(function (l) {
      var o = p.langs[l], k = p.key + '|' + l;
      var body = o.text ? countLine(o.text, o.lim, o.long) + textBlock(o.text, o.long) : '<p class="note">解說還沒寫好，先只有圖。</p>';
      var wt = o.imgs.length && waitOn(k);   // 圖還沒更新：圖上蓋提示，發文、打開 App、複製圖片、下載、存圖都先停用（複製文字照常）
      return '<div class="lp" data-lang="' + l + '"' + (l === first ? '' : ' hidden') + '>' + body +
        (o.imgs.length ? '<div class="imgs' + (wt ? ' wait' : '') + '">' + o.imgs.map(media).join('') + (wt ? waitOverlay(k) : '') + '</div>' : '') +
        '<div class="acts' + (wt ? ' waiting' : '') + '"><button class="btn primary" data-act="post" data-k="' + k + '"' + (o.text && !wt ? '' : ' disabled') + '>' + (wt ? '等新圖中…' : MOBILE ? '分享到 X' : '發到 X') + '</button>' +
        (o.text && MOBILE && !wt ? '<a class="btn" data-act="app" data-k="' + k + '" href="twitter://post?message=' + encodeURIComponent(o.text.length <= 1500 ? o.text : '') + '">打開 X App</a>' : '') +
        (o.text ? '<button class="btn" data-act="copy" data-k="' + k + '">複製文字</button>' : '') + (wt ? imgWait(o.imgs) : imgActs(k, o.imgs, o.names)) + '</div>' +
        (o.link ? (TEXT[k + ':link'] = o.link, '<div class="sub-box"><p>發完後，在自己這則底下回覆這行連結（正文帶連結曝光少約四成）</p><pre>' + esc(o.link) + '</pre><button class="btn ghost" data-act="copy" data-k="' + k + ':link">複製連結</button></div>') : '') +
        '</div>';
    }).join('');
    b += footHtml(p.key, false);
    return '<article class="card' + (dn || sk ? ' done' : '') + '" data-key="' + esc(p.key) + '">' + h + '<div class="card-b">' + b + '</div></article>';
  }

  function renderPosts() {
    var el = document.getElementById('v-today');
    var byT = function (a, b) { return a.when - b.when; };
    var old = POSTS.filter(function (p) { return p.old && !isDone(p.key) && !isSkip(p.key); }).sort(byT);
    var todo = POSTS.filter(function (p) { return !p.old && !isDone(p.key) && !isSkip(p.key); }).sort(byT);
    var done = POSTS.filter(function (p) { return isDone(p.key); }).sort(byT), skipped = POSTS.filter(function (p) { return isSkip(p.key); }).sort(byT);
    var due = todo.filter(function (p) { return p.when.getTime() <= Date.now() && !waitOn(p.key); }).length;   // 等新圖的不算「該發了」
    document.getElementById('b-today').textContent = todo.length; document.getElementById('b-today').classList.toggle('zero', !todo.length);
    el.innerHTML = '<div class="summary"><span>待發 <b>' + todo.length + '</b></span>' + (due ? '<span class="warn">該發了 ' + due + '</span>' : '') + '<span>已發 <b>' + done.length + '</b></span>' + (skipped.length ? '<span>不發 <b>' + skipped.length + '</b></span>' : '') + '<span>' + md(TODAY) + ' 台北</span>' + syncNote() + '</div>' + waitBanner() +
      (todo.length ? todo.map(postCard).join('') : '<p class="empty">今天的都處理完了</p>') +
      (done.length ? '<div class="group-h">已完成</div>' + done.map(postCard).join('') : '') +
      (skipped.length ? '<details class="group"><summary>不發 ' + skipped.length + ' 則</summary>' + skipped.map(postCard).join('') + '</details>' : '') +
      (old.length ? '<details class="group"><summary>更早的長文 ' + old.length + ' 篇（超過 36 小時，X 對不到；發過的點開按「標記已發」）</summary>' + old.map(postCard).join('') + '</details>' : '');
  }

  // ---------- 回覆 ----------
  var R = null, RFILTER = 'all', RFETCHED = {};
  // 同一則貼文可能先回覆、再引用（2026-11-25 LegoLiew #129／#136）：只引用的那張卡另外算，不跟回覆共用「已回」
  function replyKey(x) { return 'reply:' + x.id + (x.mode === 'quote' && !x.reply ? ':q' : ''); }
  function rfilter(x) {
    return RFILTER === 'all' || (RFILTER === 'follow' && x.kind === 'followup') || (RFILTER === 'new' && x.kind !== 'followup') || (RFILTER === 'quote' && (x.mode === 'quote' || (x.quote && !x.reply)));
  }
  // 2026-12-27：手機按鈕試過 twitter://status?id=，X App 照樣落在「為你推薦」，瀏覽器還會跳「不斷嘗試開啟另一個應用程式」，已撤回，別再試
  // posted 空白時（12/27 整份都空，卡片顯示 NaN 天前）從貼文 ID 算時間
  function postedAt(x) { return x.posted || (/^\d{15,}$/.test(String(x.id)) ? Math.floor(Number(x.id) / 4194304) + 1288834974657 : ''); }
  function replyCard(x, i) {
    var k = replyKey(x), dn = isDone(k), sk = isSkip(k), skip = x.status === 'skip', t = x.reply || '', q = x.quote || '';
    var modes = []; if (t) modes.push('reply'); if (q) modes.push('quote');
    var first = x.mode === 'quote' && q ? 'quote' : modes[0];
    var im = x.image ? img('data/replies/' + x.n + '.png') : '', nm = 'daybreak-reply-' + R.date + '-' + x.n + '.png';
    TEXT[k + '|reply'] = t; TEXT[k + '|quote'] = q; CARDS[k] = x;
    if (im) want(k + '|reply', [im], [nm]);   // 打開卡片或按存圖時才抓
    var tags = (x.kind === 'followup' ? (x.thread === 'ours' ? '<span class="tag follow">我的文章</span>' : '<span class="tag follow">接話</span>') : (x.followers || 0) >= 30000 ? '<span class="tag hot">大帳號</span>' : '') + (x.mode === 'quote' ? '<span class="tag hot">建議引用</span>' : '') +
      (x.status === 'optional' ? '<span class="tag">可選</span>' : '') +
      (x.kind !== 'followup' && (x.followers || 0) >= 30000 ? '<span class="tag">不用關注</span>' : '') +   // 2026-12-16 使用者（RULES 第 2 節）：3 萬粉以上按人算只回關 6%，留言時不順便關注；先寫 1 萬，同日使用者要衝追蹤數改 3 萬（1–3 萬粉回關 17%）
      '<span class="tag blue" data-v="' + x.id + '" hidden>藍勾</span>';   // 2026-12-15：角度越寫越長，塞在標籤膠囊裡會斷成兩行，改放進卡片裡回覆上方
    var h = '<button class="card-h" data-act="toggle"><span class="who"><span class="ord">' + x.n + '</span><span class="name">@' + esc(x.author) + '</span>' +
      '<span class="fans">' + fans(x.followers) + ' · ' + ago(postedAt(x)) + '</span>' + tags + '<span class="line2">' + esc(x.summary || '') + '</span></span>' +
      (dn ? '<span class="state ok">已回</span>' : sk ? '<span class="state">不回</span>' : '') + '<span class="chev">›</span></button>';
    var b = '<div class="orig fold" id="o' + x.id + '">' + esc(x.summary) + '<span class="m">摘要（點開後讀原文）</span></div>' +
      '<button class="linkish" data-act="unfold-orig" hidden>展開原文</button> <a class="orig-link" href="' + esc(x.url) + '" target="_blank" rel="noopener">在 X 看原文 ↗</a>';
    if (skip) { b += noteBlock(x.note); return '<article class="card" data-key="' + k + '">' + h + '<div class="card-b">' + b + '</div></article>'; }
    if (modes.length > 1) b += '<div class="seg">' + modes.map(function (m) { return '<button data-act="lang" data-v="' + m + '" class="' + (m === first ? 'on' : '') + '">' + (m === 'reply' ? '回覆' : '引用') + '</button>'; }).join('') + '</div>';
    b += modes.map(function (m) {
      var tx = m === 'reply' ? t : q, kk = k + '|' + m, lim = m === 'quote' && x.long ? 25000 : (m === 'reply' && (x.followers || 0) >= 30000 ? 420 : 280),   // 2026-11-30 使用者：大帳號回覆字數提高（3 萬粉以上 420）
           w = weight(tx) + (m === 'quote' ? 23 : 0);
      var cnt = '<div class="count"><span>' + (m === 'quote' ? '引用發文 · 算原創、計入首頁曝光' + (x.long ? ' · 長文，X 先顯示前 280 字左右' : '') : '回覆') + '</span><span class="' + (w > lim ? 'over' : '') + '">' + w + ' / ' + (lim === 25000 ? '25,000' : lim) + '</span></div>';
      var prim = TOUCH && m === 'quote' ? '<a class="btn primary" data-act="open" data-k="' + kk + '" href="' + esc('https://x.com/intent/post?url=' + encodeURIComponent(x.url)) + '" target="_blank" rel="noopener">複製並打開引用框</a>'
        : MOBILE ? '<a class="btn primary" data-act="open" data-k="' + kk + '" href="' + esc(x.url) + '">複製並打開 X</a>'
        : m === 'reply' ? '<a class="btn primary" data-act="openfull" data-k="' + kk + '" href="' + esc(x.url) + '" target="_blank" rel="noopener">複製並打開全文</a>'   // 2026-12-27 使用者「開全文」：電腦版也先進貼文頁看完再貼，不直接開回覆框
        : '<a class="btn primary" data-act="intent" data-k="' + kk + '" href="' + esc('https://x.com/intent/post?text=' + encodeURIComponent(tx) + '&url=' + encodeURIComponent(x.url)) + '" target="_blank" rel="noopener">引用發文</a>';
      return '<div class="lp" data-lang="' + m + '"' + (m === first ? '' : ' hidden') + '>' + (x.angle ? '<p class="angle">' + esc(x.angle) + '</p>' : '') + cnt + textBlock(tx, x.long) +
        (im ? '<div class="imgs small"><img src="' + im + '" alt="" loading="lazy"></div>' : '') +
        '<div class="acts">' + prim + '<button class="btn" data-act="copy" data-k="' + kk + '">複製文字</button>' + imgActs(k + '|reply', im ? [im] : [], [nm]) + '</div></div>';
    }).join('');
    if (x.sources || x.note) b += '<details class="more"><summary>數字來源與備註</summary>' + (x.sources ? '<p>數字：' + esc(x.sources) + '</p>' : '') + (x.note ? '<p>' + esc(x.note) + '</p>' : '') + '</details>';
    b += footHtml(k, true);
    return '<article class="card' + (dn || sk ? ' done' : '') + '" data-key="' + k + '">' + h + '<div class="card-b">' + b + '</div></article>';
  }
  function renderReplies() {
    var el = document.getElementById('v-replies'); if (!R) return;
    // 2026-11-30 使用者：先回我的文章底下的留言，再來大帳號，再來新帳號第一次留言，最後是其他帳號的追問；同一段裡照寫完的先後倒序（n 大的在上）
    function prio(x) { if (x.kind === 'followup') return x.thread === 'ours' ? 1 : 4; if ((x.followers || 0) >= 30000) return 2; return x.known ? 4 : 3; }
    var items = R.items.slice().sort(function (a, b) { return prio(a) - prio(b) || b.n - a.n; });
    var act = items.filter(function (x) { return x.status !== 'skip'; }), skip = items.filter(function (x) { return x.status === 'skip'; });
    var todo = act.filter(function (x) { return !isDone(replyKey(x)) && !isSkip(replyKey(x)); }), done = act.filter(function (x) { return isDone(replyKey(x)); }), mine = act.filter(function (x) { return isSkip(replyKey(x)); });
    document.getElementById('b-replies').textContent = todo.length; document.getElementById('b-replies').classList.toggle('zero', !todo.length);
    var cnt = { all: todo.length, follow: todo.filter(function (x) { return x.kind === 'followup'; }).length, new: todo.filter(function (x) { return x.kind !== 'followup'; }).length,
      quote: todo.filter(function (x) { return x.mode === 'quote' || (x.quote && !x.reply); }).length };
    var F = [['all', '全部'], ['follow', '接話'], ['new', '新貼文'], ['quote', '建議引用']].filter(function (f) { return f[0] === 'all' || cnt[f[0]]; });
    var idx = {}; act.forEach(function (x, i) { idx[x.id] = i; });
    var show = todo.filter(rfilter);
    el.innerHTML = '<div class="summary"><span>' + md(R.date) + ' 清單' + (R.date !== TODAY ? ' <span class="warn">（不是今天的）</span>' : '') + '</span><span>數據 No.' + String(R.edition || 0).padStart(3, '0') + '（' + md(R.data_date) + ' 收盤）</span>' +
      '<span>待回 <b>' + todo.length + '</b></span><span>已回 <b>' + done.length + '</b></span>' + (mine.length ? '<span>不回 <b>' + mine.length + '</b></span>' : '') + syncNote() + paceNote() + '</div>' +
      '<div class="filters">' + F.map(function (f) { return '<button class="fchip' + (RFILTER === f[0] ? ' on' : '') + '" data-act="filter" data-v="' + f[0] + '">' + f[1] + ' ' + cnt[f[0]] + '</button>'; }).join('') + '</div>' +
      (show.length ? show.map(function (x) { return replyCard(x, idx[x.id]); }).join('') : '<p class="empty">' + (todo.length ? '這一類沒有待回的' : '今天的都回完了') + '</p>') +
      (done.length ? '<details class="group"><summary>已回 ' + done.length + ' 則</summary>' + done.map(function (x) { return replyCard(x, idx[x.id]); }).join('') + '</details>' : '') +
      (mine.length ? '<details class="group"><summary>不回 ' + mine.length + ' 則</summary>' + mine.map(function (x) { return replyCard(x, idx[x.id]); }).join('') + '</details>' : '') +
      (skip.length ? '<details class="group"><summary>Claude 建議跳過 ' + skip.length + ' 則（點開看原因）</summary>' + skip.map(function (x) { return replyCard(x, 0); }).join('') + '</details>' : '');
  }
  function loadOrig(x) {   // 原文：點開時才讀 fxtwitter，讀不到就留摘要
    if (RFETCHED[x.id]) return; RFETCHED[x.id] = 1;
    fetch('https://api.fxtwitter.com/status/' + x.id).then(function (r) { return r.json(); }).then(function (j) {
      var tw = j && j.tweet; if (!tw) throw 0;
      document.querySelectorAll('[data-v="' + x.id + '"]').forEach(function (v) { v.hidden = !(tw.author && tw.author.verification && tw.author.verification.verified); });
      document.querySelectorAll('#o' + x.id).forEach(function (el) {
        el.innerHTML = esc(tw.text) + '<span class="m">原文 · ♥ ' + num(tw.likes) + ' · 回覆 ' + num(tw.replies) + ' · 轉推 ' + num(tw.retweets) + (tw.views ? ' · 瀏覽 ' + num(tw.views) : '') + (tw.media && tw.media.all && tw.media.all.length ? ' · 附圖 ' + tw.media.all.length : '') + '</span>';
        var more = el.nextElementSibling; if (more && el.scrollHeight > el.clientHeight + 4) more.hidden = false;
      });
    }).catch(function () { document.querySelectorAll('#o' + x.id + ' .m').forEach(function (m) { m.textContent = '摘要（原文讀取失敗，請在 X 看原文）'; }); });
  }

  // ---------- 開合 ----------
  function openCard(card, on) {
    if (!card) return;
    card.classList.toggle('open', on);
    if (on && card.dataset.key.indexOf('reply:') === 0) { loadOrig(CARDS[card.dataset.key]); prefetch(card.dataset.key + '|reply'); }
  }
  function openFirst(viewId) {
    var c = document.querySelector('#' + viewId + ' > .card:not(.done)');
    if (c) openCard(c, true);
  }

  // ---------- 動作 ----------
  function postX(k, btn) {
    var t = TEXT[k] || '', f = FILES[k], canF = f && navigator.canShare && navigator.canShare({ files: f });
    copy(t).catch(function () {});
    if (MOBILE && navigator.share) {
      if (!f) prefetch(k);
      if (!canF && WANT[k]) toast('圖還在下載，先只帶文字；要帶圖等一兩秒再按');
      toast('在選單裡選 X；文字已複製，沒帶進去就貼上');   // 2026-11-08：網頁沒辦法直接把圖送進 X App，只能透過分享選單
      navigator.share(canF ? { files: f, text: t } : { text: t }).catch(function () {});
      return;
    }
    var u = 'https://x.com/intent/post?text=' + encodeURIComponent(t), fit = !TOUCH && u.length <= 4900;   // X 的 intent 網址上限約 5,000 字元；手機帶文字會變亂碼（見 TOUCH）
    window.open(fit ? u : 'https://x.com/compose/post', '_blank', 'noopener');
    toast(fit ? (f ? '文字已帶入；圖片按「複製圖片」再貼到發文框' : '已打開發文框') : '文字已複製，打開後直接貼上');
  }
  function mark(card, which) {   // which：done（已發／已回）或 skip（不發／不回），兩者互斥
    var k = card.dataset.key, S = which === 'skip' ? SKIP : DONE, other = which === 'skip' ? DONE : SKIP, on = !S[k];
    if (on) { S[k] = TODAY; delete other[k]; } else delete S[k];
    saveDone(); saveSkip();
    if (which === 'done') { if (on) DT[k] = Date.now(); else delete DT[k]; Object.keys(DT).forEach(function (q) { if (Date.now() - DT[q] > 2 * 86400e3) delete DT[q]; }); try { localStorage.setItem(TK, JSON.stringify(DT)); } catch (e) {} }
    var reply = k.indexOf('reply:') === 0;
    if (reply) renderReplies(); else renderPosts();
    if (on) { toast((which === 'skip' ? (reply ? '已設為不回' : '已設為不發') : (reply ? '已回' : '已發')) + '，打開下一則'); openFirst(reply ? 'v-replies' : 'v-today'); }
    else openCard(document.querySelector('.card[data-key="' + CSS.escape(k) + '"]'), true);
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-act]'); if (!b) return;
    var act = b.dataset.act, card = b.closest('.card');
    if (act === 'tab') { setTab(b.dataset.tab); return; }
    if (act === 'help') { document.getElementById('help').showModal(); return; }
    if (act === 'sync') { syncX(true); return; }
    if (act === 'filter') { RFILTER = b.dataset.v; renderReplies(); openFirst('v-replies'); return; }
    if (act === 'toggle') { openCard(card, !card.classList.contains('open')); return; }
    if (act === 'lang') {
      card.querySelectorAll('.seg button').forEach(function (x) { x.classList.toggle('on', x === b); });
      card.querySelectorAll('.lp').forEach(function (p) { p.hidden = p.dataset.lang !== b.dataset.v; });
      return;
    }
    if (act === 'unfold') { var p = b.previousElementSibling; p.classList.remove('fold'); b.remove(); return; }
    if (act === 'unfold-orig') { var o = b.previousElementSibling; o.classList.remove('fold'); b.hidden = true; return; }
    if (act === 'unclamp') { b.previousElementSibling.classList.remove('clamp2'); b.remove(); return; }
    if (act === 'copy') { copy(TEXT[b.dataset.k] || '').then(function () { toast('已複製'); }, function () { toast('複製失敗'); }); return; }
    if (act === 'post') { postX(b.dataset.k, b); nudge(card); return; }
    if (act === 'open') { copy(TEXT[b.dataset.k] || '').then(function () { toast('文字已複製，打開後長按貼上'); }, function () { toast('沒複製到，回來按「複製文字」'); }); nudge(card); return; }   // 不擋預設：連結照常打開（手機會跳到 X App）
    if (act === 'openfull') {   // 不擋預設：新分頁打開貼文全文頁
      if (copySync(TEXT[b.dataset.k] || '')) toast('文字已複製，到貼文底下貼上');
      else copy(TEXT[b.dataset.k] || '').catch(function () { toast('沒複製到，回來按「複製文字」'); });
      nudge(card); return;
    }
    if (act === 'intent') { nudge(card); return; }
    if (act === 'app') { copy(TEXT[b.dataset.k] || '').catch(function () {}); toast('文字已複製；配圖先按「存圖」，再從相簿加'); nudge(card); return; }   // 不擋預設：twitter:// 打開 X App 發文框
    if (act === 'save') {
      var f = FILES[b.dataset.k];
      if (!f) { prefetch(b.dataset.k); toast('圖正在下載，一兩秒後再按一次'); return; }
      if (!navigator.canShare || !navigator.canShare({ files: f })) { toast('這個瀏覽器不能直接存圖，長按圖片儲存'); return; }
      navigator.share({ files: f }).catch(function () {}); return;
    }
    if (act === 'copyimg') {
      var fs = FILES[b.dataset.k]; if (!fs) { prefetch(b.dataset.k); toast('圖正在下載，一兩秒後再按一次'); return; }
      navigator.clipboard.write([new ClipboardItem({ 'image/png': fs[+(b.dataset.i || 0)] })]).then(function () { toast('圖片已複製，貼到 X 發文框'); }, function () { toast('複製失敗，改用下載'); });
      return;
    }
    if (act === 'force') { FORCE[b.dataset.k] = 1; rerenderToday(); toast('這張先放行；發之前再看一眼圖上的日期'); return; }
    if (act === 'done' || act === 'skip') { mark(card, act); return; }
  });
  function nudge(card) { var d = card && card.querySelector('.done-btn'); if (d && !d.classList.contains('on')) { d.classList.remove('nudge'); void d.offsetWidth; d.classList.add('nudge'); } }

  // ---------- X 上已發（每台裝置都一樣） ----------
  // 讀 @aronlabX 最近 36 小時的貼文和回覆：回覆對「回的是哪一則」（引用對「引用了哪一則」），發文對開頭 30 字。
  // fxtwitter 每頁不照時間排（見 ops/replies/mentions.py），連續兩頁都比 36 小時舊才停，最多 30 頁。
  // 2026-11-09 使用者：每次打開都要等它讀完才收起已發的。讀到的結果存在這台裝置（daybreak.onx.v1：{at, rep, quo, txt}，48 小時內的），
  // 打開頁面先用存的對一次、馬上收起來；背景只往回讀到上次同步前 2 小時，有新的再併進去、重畫。
  var XK = 'daybreak.onx.v1', XC = { at: 0, rep: {}, quo: {}, txt: [] };
  try { var xc = JSON.parse(localStorage.getItem(XK) || 'null'); if (xc && xc.rep) XC = xc; } catch (e) {}
  var SYNC = { st: XC.at ? 'ok' : '', at: XC.at || 0, busy: false };
  function syncNote() { return '<span class="syncnote">' + syncText() + '</span>'; }
  // 2026-12-15 使用者：「可以增加手動觸發同步嗎」：同步狀態旁邊一顆「同步」，按了把最近 36 小時整段重讀一次（自動的只補讀上次之後的）
  var SYNC_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 4v4.5h-4.5"/></svg>';
  function syncText() {
    return syncState() + '<button class="sync-btn' + (SYNC.busy ? ' busy' : '') + '" data-act="sync"' + (SYNC.busy ? ' disabled' : '') + ' aria-label="立刻同步 X">' + SYNC_ICON + (SYNC.busy ? '同步中' : '同步') + '</button>';
  }
  function syncState() {
    if (SYNC.busy && SYNC.manual) return SYNC.pg ? '<span class="dim">讀到第 ' + SYNC.pg + ' 頁</span>' : '';
    if (SYNC.st === 'busy' && !SYNC.at) return '<span class="dim">X 同步中…</span>';
    if (SYNC.st === 'fail') return '<span class="warn">X 同步失敗，先用手動標記</span>';
    if (SYNC.st === 'part') return '<span class="warn">X 只同步到一部分（' + hm(SYNC.at) + '），沒打勾的發過就手動標</span>';
    return SYNC.at ? '<span class="dim">X 已同步 ' + hm(SYNC.at) + '</span>' : '';
  }
  function renderSyncNote() { Array.prototype.forEach.call(document.querySelectorAll('.syncnote'), function (e) { e.innerHTML = syncText(); }); }
  function norm(t) { return String(t || '').replace(URL_RE, '').replace(/^(\s*@\w+)+\s*/, '').replace(/[\s#＃]+/g, '').slice(0, 30); }
  function applyX() {   // 用 XC 對卡片：回覆對「回的是哪一則」（引用對「引用了哪一則」），發文對開頭 30 字
    var hit = 0;
    function byText(t) {
      var s = norm(t); if (s.length < 8) return 0;
      for (var i = 0; i < XC.txt.length; i++) { var a = XC.txt[i][0], m = Math.min(a.length, s.length); if (m >= 8 && a.slice(0, m) === s.slice(0, m)) return XC.txt[i][1]; }
      return 0;
    }
    function set(k, ts) { if (ts && !ONX[k]) { ONX[k] = ts; hit++; } }
    ((R && R.items) || []).forEach(function (x) {
      if (x.status === 'skip') return;
      set(replyKey(x), x.mode === 'quote' && !x.reply ? (XC.quo[x.id] || byText(x.quote)) : (XC.rep[x.id] || (x.quote ? XC.quo[x.id] : 0) || byText(x.reply) || byText(x.quote)));
    });
    (POSTS || []).forEach(function (p) { Object.keys(p.langs).forEach(function (l) { set(p.key, byText(p.langs[l].text)); }); });
    return hit;
  }
  function syncX(manual) {
    if (SYNC.busy) { if (manual) toast('正在同步，等一下'); return; }
    SYNC.busy = true; SYNC.manual = !!manual; SYNC.pg = 0; SYNC.st = SYNC.at ? 'ok' : 'busy'; renderSyncNote();
    var now = Date.now(), t0 = now - 36 * 3600e3, tStop = manual || !XC.at ? t0 : Math.max(t0, XC.at - 2 * 3600e3);   // 手動：整段 36 小時重讀
    var rep = {}, quo = {}, txt = [], seen = {}, old = 0, n = 0;
    function page(cur) {
      var u = 'https://api.fxtwitter.com/2/profile/aronlabX/statuses?with_replies=true' + (cur ? '&cursor=' + encodeURIComponent(cur) : '');
      function get(tries) {   // fxtwitter 偶爾回 404，隔一下再試，最多 3 次
        return fetch(u).then(function (r) { if (!r.ok) throw r.status; return r.json(); }).catch(function (e) { if (tries <= 1) throw e; return new Promise(function (ok) { setTimeout(ok, 2500); }).then(function () { return get(tries - 1); }); });
      }
      return get(3).then(function (d) {
        var res = (d.results || []).filter(function (t) { return t.author && String(t.author.screen_name).toLowerCase() === 'aronlabx'; }), newest = 0;
        res.forEach(function (t) {
          var ts = (t.created_timestamp || 0) * 1000; newest = Math.max(newest, ts);
          if (ts < t0 || seen[t.id]) return; seen[t.id] = 1;
          var to = t.replying_to && (t.replying_to.status || t.replying_to_status) || t.replying_to_status;
          if (to) rep[to] = ts;
          if (t.quote && t.quote.id) quo[t.quote.id] = ts;
          var s = norm(t.text); if (s.length >= 8) txt.push([s, ts]);
        });
        // fxtwitter 每頁不照時間排（見 ops/replies/mentions.py），連續兩頁都比 tStop 舊才停。
        // 2026-12-16 使用者：12/15 下午的回覆都發了卻沒打勾。那天發了 800 多則，每頁約 40 則，舊的上限 10 頁只讀到當天下午 4 點；
        // 36 小時要讀到 20 頁上下，上限改 30 頁（自動同步只補讀上次之後的，通常 1、2 頁就停）
        old = res.length && newest < tStop ? old + 1 : 0; n++;
        if (SYNC.manual) { SYNC.pg = n; renderSyncNote(); }
        var next = d.cursor && d.cursor.bottom;
        if (res.length && next && old < 2 && n < 30) return page(next);
      });
    }
    // 2026-12-15：fxtwitter 第二頁常回 500，以前整次作廢、第一頁讀到的也丟掉（畫面變成「已回 0、待回 293」）。
    // 改成：至少讀到一頁就照樣併進去，狀態標「只同步到一部分」；一頁都沒讀到才算失敗。
    var part = false;
    page(null).catch(function (e) { if (!n) throw e; part = true; }).then(function () {
      var keep = now - 48 * 3600e3;
      Object.keys(rep).forEach(function (k) { XC.rep[k] = rep[k]; });
      Object.keys(quo).forEach(function (k) { XC.quo[k] = quo[k]; });
      var have = {}; XC.txt.forEach(function (a) { have[a[0]] = 1; });
      txt.forEach(function (a) { if (!have[a[0]]) XC.txt.push(a); });
      ['rep', 'quo'].forEach(function (m) { Object.keys(XC[m]).forEach(function (k) { if (XC[m][k] < keep) delete XC[m][k]; }); });
      XC.txt = XC.txt.filter(function (a) { return a[1] >= keep; });
      XC.at = now;
      try { localStorage.setItem(XK, JSON.stringify(XC)); } catch (e) {}
      var hit = applyX();
      SYNC.st = part ? 'part' : 'ok'; SYNC.at = now; SYNC.busy = false;
      if (hit) rerender(); else renderSyncNote();
      if (manual) toast((part ? '只讀到一部分，' : '同步好了，') + (hit ? '新打勾 ' + hit + ' 則' : '沒有新的已發'));
    }).catch(function () { SYNC.st = 'fail'; SYNC.busy = false; rerender(); if (manual) toast('X 讀不到，等一下再按一次'); }).then(function () { SYNC.busy = false; SYNC.manual = false; renderSyncNote(); });
  }
  function rerender() {   // 重畫但保留正在看的那張卡；它剛好變成已發／已回，就打開下一則
    var open = Array.prototype.map.call(document.querySelectorAll('.card.open'), function (c) { return c.dataset.key; });
    renderPosts(); renderReplies();
    var still = 0;
    open.forEach(function (k) { var c = document.querySelector('.card[data-key="' + CSS.escape(k) + '"]'); if (c && !c.classList.contains('done')) { openCard(c, true); still++; } });
    if (open.length && !still) openFirst(TAB === 'replies' ? 'v-replies' : 'v-today');
  }
  document.addEventListener('visibilitychange', function () { if (!document.hidden && Date.now() - SYNC.at > 60e3) syncX(); });   // 從 X App 切回來就再對一次
  setInterval(function () { if (!document.hidden) syncX(); }, 5 * 60e3);

  // ---------- 啟動 ----------
  setTab(TAB);
  window.addEventListener('hashchange', function () { var h = location.hash.replace('#', ''); if (h && h !== TAB) setTab(h); });
  var soft = function (p) { return p.catch(function () { return null; }); };
  function loadToday() {
    return Promise.all([soft(getJSON('data/x_post.json')), soft(getJSON('data/flash.json')), soft(getJSON('data/longposts.json')), soft(getJSON('data/picks.json')), soft(getJSON('data/picks/index.json')), soft(getText('data/intro.js')), soft(getJSON('data/daily_video.json'))]).then(function (r) {
      if (r[0]) document.getElementById('meta').textContent = 'No.' + String(r[0].edition || 0).padStart(3, '0') + ' · ' + md(r[0].date) + ' 收盤';
      POSTS = buildPosts(r[0], r[1], r[2], r[3], r[4], introOf(r[5]), r[6]); applyX();   // 先用存在這台裝置的 X 紀錄收起已發的
      WAIT.at = Date.now(); waitPoll();
    });
  }
  function rerenderToday() {   // 只重畫今天發文，保留正在看的卡片
    var open = Array.prototype.map.call(document.querySelectorAll('#v-today .card.open'), function (c) { return c.dataset.key; });
    renderPosts();
    var still = 0;
    open.forEach(function (k) { var c = document.querySelector('#v-today .card[data-key="' + CSS.escape(k) + '"]'); if (c && !c.classList.contains('done')) { openCard(c, true); still++; } });
    if (open.length && !still) openFirst('v-today');
  }
  function waiting() { return WAIT.daily || WAIT.pick || (WAIT.video && POSTS.some(function (p) { return p.type === 'daily' && !isDone(p.key) && !isSkip(p.key); })); }
  function waitPoll() {   // 圖還沒更新就每 45 秒重抓一次（網址換新的時間參數，避開快取）；到了就停
    clearTimeout(WAIT.poll); if (!waiting()) return;
    WAIT.poll = setTimeout(function () { if (document.hidden) { waitPoll(); return; } recheck(); }, 45e3);
  }
  function recheck() {
    var was = waiting(), wasV = WAIT.video, sig = function () { return [WAIT.daily, WAIT.pick, WAIT.video, WAIT.have, late(), POSTS.map(function (p) { return p.key; }).join()].join('|'); }, s0 = sig();
    T = Date.now();
    return loadToday().then(function () {
      if (sig() !== s0) rerenderToday();   // 沒變就只更新「上次重抓」的時間，不重畫（不然展開的全文會被收回去）
      else Array.prototype.forEach.call(document.querySelectorAll('.wait-ov .at'), function (e) { e.textContent = ' · 上次 ' + hm(WAIT.at); });
      if (wasV && !WAIT.video) toast('今天的影片好了，已經換上，可以發了');
      else if (was && !waiting()) toast('新圖到了，已經換上，可以發了');
    });
  }
  document.addEventListener('visibilitychange', function () { if (!document.hidden && waiting() && Date.now() - WAIT.at > 15e3) recheck(); });   // 切回來馬上再看一次
  // ---------- 看圖放大（2026-12-02 使用者：「小助手需要可以把圖放大看」）----------
  // 點卡片裡的圖 → 全螢幕看圖：先照螢幕寬顯示，點圖或右下角按鈕切到放大（手機約 2.6 倍、電腦原圖大小），放大後拖著看；
  // 點的那個位置會留在手指底下。右上角 ×、Esc、手機返回手勢都能關。雙指縮放照瀏覽器原生的。
  var ZM = null;
  function zoomSet(big, cx, cy) {   // cx／cy：點的位置（視窗座標），放大後讓它留在原地
    var o = ZM.el, im = ZM.img, r = im.getBoundingClientRect();
    var fx = cx == null ? .5 : (cx - r.left) / r.width, fy = cy == null ? .5 : (cy - r.top) / r.height;
    var vw = o.clientWidth, fit = Math.min(vw, im.naturalWidth || vw);
    var w = big ? Math.max(fit * 1.6, Math.min(im.naturalWidth * 1.25, vw * (MOBILE ? 2.6 : 1.8))) : fit;
    im.style.width = Math.round(w) + 'px'; o.classList.toggle('big', big); ZM.big = big;
    var nr = im.getBoundingClientRect();
    o.scrollLeft += nr.left + fx * nr.width - (cx == null ? vw / 2 : cx);
    o.scrollTop += nr.top + fy * nr.height - (cy == null ? o.clientHeight / 2 : cy);
  }
  function zoomOpen(src) {
    if (!ZM) {
      var el = document.createElement('div'); el.className = 'zoom'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', '看圖');
      el.innerHTML = '<div class="zoom-pad"><img alt=""></div>' +
        '<button class="zoom-btn zoom-x" aria-label="關閉"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' +
        '<button class="zoom-btn zoom-t" aria-label="放大／縮小"><svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L20 20M7.5 10.5h6"/><path class="plus" d="M10.5 7.5v6"/></svg></button>';
      document.body.appendChild(el);
      ZM = { el: el, img: el.querySelector('img'), big: false, pushed: false };
      ZM.img.addEventListener('click', function (e) { e.stopPropagation(); zoomSet(!ZM.big, e.clientX, e.clientY); });
      el.querySelector('.zoom-t').addEventListener('click', function () { zoomSet(!ZM.big); });
      el.querySelector('.zoom-x').addEventListener('click', function () { zoomClose(); });
      el.addEventListener('click', function (e) { if (e.target === el || e.target.classList.contains('zoom-pad')) zoomClose(); });   // 點圖外面的黑底也能關
    }
    ZM.img.style.width = ''; ZM.el.classList.remove('big'); ZM.big = false;
    ZM.img.onload = function () { zoomSet(false); ZM.el.scrollTop = 0; };
    ZM.img.src = src;
    ZM.el.classList.add('on'); document.documentElement.classList.add('zooming');
    if (ZM.img.complete && ZM.img.naturalWidth) zoomSet(false);
    ZM.el.scrollTop = 0; ZM.el.scrollLeft = 0;
    try { history.pushState({ zoom: 1 }, ''); ZM.pushed = true; } catch (e) { ZM.pushed = false; }
  }
  function zoomClose(fromPop) {
    if (!ZM || !ZM.el.classList.contains('on')) return;
    ZM.el.classList.remove('on'); document.documentElement.classList.remove('zooming');
    if (ZM.pushed && !fromPop) { ZM.pushed = false; history.back(); } else ZM.pushed = false;
  }
  window.addEventListener('popstate', function () { if (ZM && ZM.el.classList.contains('on')) zoomClose(true); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') zoomClose(); });
  document.addEventListener('click', function (e) {
    var im = e.target.closest && e.target.closest('.imgs img'); if (!im || !im.src) return;
    e.preventDefault(); e.stopPropagation(); zoomOpen(im.currentSrc || im.src);
  }, true);
  var loadP = loadToday().then(function () { renderPosts(); openFirst('v-today'); });
  var loadR = getJSON('data/replies.json').then(function (j) { R = j; applyX(); renderReplies(); openFirst('v-replies'); })
    .catch(function () { document.getElementById('v-replies').innerHTML = '<p class="empty">讀取失敗：data/replies.json</p>'; });
  Promise.all([loadP, loadR]).then(syncX);
})();
