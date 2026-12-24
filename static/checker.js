// Rug pull checker. Asks RugCheck and DEX Screener from the visitor's browser and shows red flags.
// It never says a coin is safe: it only lists warning signs.
(function () {
  var box = document.querySelector('.chk'); if (!box) return;
  var T = JSON.parse(box.dataset.t), form = box.querySelector('form'), input = box.querySelector('input'),
      go = box.querySelector('button'), msg = box.querySelector('.chk-msg'), out = box.querySelector('.chk-out');
  var html = document.documentElement.lang || 'en', LOC = html === 'en' ? 'en-GB' : html;
  var B58 = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;
  box.classList.add('js');

  function f(k, v) { var s = T[k] || k; for (var n in v || {}) s = s.split('{' + n + '}').join(v[n]); return s; }
  function pct(n) { return new Intl.NumberFormat(LOC, { style: 'percent', maximumFractionDigits: n < 10 ? 1 : 0 }).format(n / 100); }
  function usd(n) { return new Intl.NumberFormat(LOC, { style: 'currency', currency: 'USD', currencyDisplay: 'narrowSymbol', notation: 'compact', maximumFractionDigits: 1 }).format(n); }
  var PL = new Intl.PluralRules(LOC);
  function many(n, k) { var w = f(k).split('|'); return int(n) + ' ' + (PL.select(n) === 'one' ? w[0] : w[1] || w[0]); }
  function int(n) { return new Intl.NumberFormat(LOC).format(n); }
  function day(t) { return new Intl.DateTimeFormat(LOC, { dateStyle: 'long' }).format(new Date(t)); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function get(url) {
    var c = new AbortController(), t = setTimeout(function () { c.abort(); }, 12000);
    return fetch(url, { signal: c.signal, headers: { Accept: 'application/json' } })
      .then(function (r) { clearTimeout(t); if (r.status === 404 || r.status === 400) return null; if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  function say(text, bad) { msg.textContent = text; msg.className = 'chk-msg' + (bad ? ' bad' : ''); msg.hidden = !text; }

  function checks(rc, ds) {
    var rows = [];   // [level, title key, text]
    var add = function (l, k, t) { rows.push([l, k, t]); };
    var tok = rc && (rc.token || {});
    // 1. mint and freeze rights
    if (rc) {
      var mint = rc.mintAuthority !== undefined ? rc.mintAuthority : tok.mintAuthority;
      var frz = rc.freezeAuthority !== undefined ? rc.freezeAuthority : tok.freezeAuthority;
      add(mint ? 'red' : 'green', 'ck_t_mint', f(mint ? 'ck_mint_on' : 'ck_mint_off'));
      add(frz ? 'red' : 'green', 'ck_t_freeze', f(frz ? 'ck_freeze_on' : 'ck_freeze_off'));
    } else { add('grey', 'ck_t_mint', f('ck_grey')); add('grey', 'ck_t_freeze', f('ck_grey')); }
    // 2. locked or burned liquidity, weighted by the size of each pool
    var mk = (rc && rc.markets) || [], w = 0, lk = 0;
    mk.forEach(function (m) {
      var lp = m.lp || {}, pc = +lp.lpLockedPct; if (lp.lpLockedPct == null || isNaN(pc)) return;
      var size = (+lp.baseUSD || 0) + (+lp.quoteUSD || 0) || (pc > 0 && +lp.lpLockedUSD ? lp.lpLockedUSD * 100 / pc : 0) || 1;
      w += size; lk += size * Math.min(pc, 100);
    });
    if (w) { var p = lk / w; add(p >= 95 ? 'green' : p >= 50 ? 'yellow' : 'red', 'ck_t_lp', f('ck_lp', { n: pct(p) })); }
    else add('grey', 'ck_t_lp', f('ck_grey'));
    // 3. top 10 wallets, not counting trading pools
    var known = (rc && rc.knownAccounts) || {}, hs = ((rc && rc.topHolders) || []).filter(function (h) {
      var a = known[h.owner] || known[h.address]; return !(a && /amm|pool|lp/i.test(a.type || ''));
    }).slice(0, 10);
    if (hs.length) {
      var top = hs.reduce(function (s, h) { return s + (+h.pct || 0); }, 0);
      add(top > 50 ? 'red' : top > 30 ? 'yellow' : 'green', 'ck_t_top', f('ck_top', { n: pct(Math.min(top, 100)) }));
    } else add('grey', 'ck_t_top', f('ck_grey'));
    // 4. liquidity, age and trading from DEX Screener
    var pairs = (ds || []).filter(function (p) { return p && p.chainId === 'solana'; });
    var liq = pairs.reduce(function (s, p) { return s + ((p.liquidity && +p.liquidity.usd) || 0); }, 0);
    if (!liq && rc && rc.totalMarketLiquidity) liq = +rc.totalMarketLiquidity;
    if (pairs.length || liq) add(liq >= 100000 ? 'green' : liq >= 20000 ? 'yellow' : 'red', 'ck_t_liq', f('ck_liq', { n: usd(liq) }));
    else add('grey', 'ck_t_liq', f('ck_grey'));
    var born = pairs.map(function (p) { return p.pairCreatedAt; }).filter(Boolean).sort()[0];
    if (born) {
      var age = Date.now() - born, D = 864e5;
      add(age < D ? 'red' : age < 7 * D ? 'yellow' : 'green', 'ck_t_age', age < D ? f('ck_age_new') : f(age < 7 * D ? 'ck_age_week' : 'ck_age', { d: day(born) }));
    } else add('grey', 'ck_t_age', f('ck_grey'));
    if (pairs.length) {
      var b = 0, s = 0, v = 0;
      pairs.forEach(function (p) { var t = (p.txns && p.txns.h24) || {}; b += +t.buys || 0; s += +t.sells || 0; v += (p.volume && +p.volume.h24) || 0; });
      if (b >= 20 && s === 0) add('red', 'ck_t_trade', f('ck_trade_nosell', { b: int(b) }));
      else if (b + s < 10) add('yellow', 'ck_t_trade', f('ck_trade_dead'));
      else add('green', 'ck_t_trade', f('ck_trade', { b: int(b), s: int(s), v: usd(v) }));
    } else add('grey', 'ck_t_trade', f('ck_grey'));
    // 5. can the name and logo still change?
    var meta = rc && rc.tokenMeta;
    if (meta && typeof meta.mutable === 'boolean') add(meta.mutable ? 'yellow' : 'green', 'ck_t_meta', f(meta.mutable ? 'ck_meta_mut' : 'ck_meta_fix'));
    else add('grey', 'ck_t_meta', f('ck_grey'));
    return rows;
  }

  function show(mint, rc, ds, failed) {
    out.textContent = '';
    var rows = checks(rc, ds), red = 0, yel = 0;
    rows.forEach(function (r) { if (r[0] === 'red') red++; if (r[0] === 'yellow') yel++; });
    var meta = (rc && rc.tokenMeta) || {}, base = (ds && ds[0] && ds[0].baseToken) || {};
    var name = meta.name || base.name, sym = meta.symbol || base.symbol;
    if (name || sym) out.appendChild(el('h2', 'chk-name', (name || '') + (sym ? ' ($' + String(sym).replace(/^\$/, '') + ')' : '')));
    var sum = el('div', 'chk-sum ' + (red ? 'red' : yel ? 'yellow' : 'green'));
    if (rc && rc.rugged) sum.appendChild(el('p', 'chk-rugged', f('ck_rugged')));
    sum.appendChild(el('p', 'chk-count', red || yel ? f('ck_sum', { r: many(red, 'ck_rf'), y: many(yel, 'ck_wn') }) : f('ck_sum0')));
    sum.appendChild(el('p', 'chk-disc', f('ck_disc')));
    out.appendChild(sum);
    if (failed.length) out.appendChild(el('p', 'chk-msg bad', f('ck_part', { s: failed.join(', ') })));
    var ul = el('ul', 'chk-list');
    rows.forEach(function (r) {
      var li = el('li', r[0]);
      li.appendChild(el('span', 'chk-badge', f('ck_' + r[0])));
      li.appendChild(el('b', null, f(r[1])));
      li.appendChild(el('p', null, r[2]));
      ul.appendChild(li);
    });
    out.appendChild(ul);
    var risks = ((rc && rc.risks) || []).filter(function (r) { return /danger|warn/i.test(r.level || ''); });
    if (risks.length) {
      out.appendChild(el('h3', null, f('ck_more')));
      var rl = el('ul', 'chk-risks');
      risks.forEach(function (r) { var li = el('li', /danger/i.test(r.level) ? 'red' : 'yellow', r.name); li.lang = 'en'; rl.appendChild(li); });
      out.appendChild(rl);
    }
    links(mint);
    out.appendChild(el('p', 'soft', f('ck_src', { t: new Intl.DateTimeFormat(LOC, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date()) })));
    out.hidden = false;
    out.querySelector('h2, .chk-sum').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function links(mint) {
    var p = el('p', 'chk-links'), m = encodeURIComponent(mint);
    p.appendChild(el('b', null, f('ck_links')));
    [['RugCheck', 'https://rugcheck.xyz/tokens/' + m], ['DEX Screener', 'https://dexscreener.com/solana/' + m]].forEach(function (l) {
      var a = el('a', 'btn line', l[0]); a.href = l[1]; a.rel = 'noopener nofollow'; a.target = '_blank'; p.appendChild(a);
    });
    out.appendChild(p);
  }

  function run(mint) {
    out.hidden = true; say(f('ck_wait')); go.disabled = true;
    var failed = [];
    var a = get('https://api.rugcheck.xyz/v1/tokens/' + mint + '/report').catch(function () { failed.push('RugCheck'); return null; });
    var b = get('https://api.dexscreener.com/tokens/v1/solana/' + mint).catch(function () { failed.push('DEX Screener'); return null; });
    Promise.all([a, b]).then(function (r) {
      go.disabled = false;
      var rc = r[0] && (r[0].mint || r[0].token || r[0].markets) ? r[0] : null, ds = Array.isArray(r[1]) ? r[1] : (r[1] && r[1].pairs) || [];
      if (failed.length === 2) { say(f('ck_fail'), true); out.textContent = ''; links(mint); out.hidden = false; return; }
      if (!rc && !ds.length) { say(f('ck_none'), true); out.textContent = ''; links(mint); out.hidden = false; return; }
      say(''); show(mint, rc, ds, failed);
    });
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var mint = input.value.trim().replace(/^.*\/(tokens|solana|token|coins)\//, '').replace(/[?#].*$/, '');
    input.value = mint;
    if (!B58.test(mint)) { say(f('ck_bad'), true); out.hidden = true; input.focus(); return; }
    try { history.replaceState(null, '', '?ca=' + mint); } catch (_) {}
    run(mint);
  });
  var q = new URLSearchParams(location.search).get('ca');
  if (q && B58.test(q)) { input.value = q; run(q); }
})();
