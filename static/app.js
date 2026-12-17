// The "Rug or nah?" game. The site works without this file.
(function () {
  var g = document.querySelector('.game'); if (!g) return;
  var cards = [].slice.call(g.querySelectorAll('.deck li')), end = cards.pop();
  var count = g.querySelector('.count'), rug = g.querySelector('.b-rug'), nah = g.querySelector('.b-nah'), next = g.querySelector('.b-next');
  var live = g.querySelector('[aria-live]'), i = 0, score = 0, label = next.textContent;
  g.classList.add('js');
  function buttons(asking) { rug.hidden = nah.hidden = !asking; next.hidden = asking; }
  function show() {
    var last = i === cards.length, c = last ? end : cards[i];
    c.classList.add('on');
    count.textContent = last ? '' : (i + 1) + ' / ' + cards.length;
    if (last) {
      end.querySelector('.say').textContent = end.dataset.score.replace('{n}', score).replace('{t}', cards.length);
      next.textContent = next.dataset.again;
    }
    buttons(!last);
  }
  function answer(v) {
    var c = cards[i], right = c.dataset.a === v, s = document.createElement('span');
    if (right) score++;
    s.className = 'stamp ' + c.dataset.a; s.textContent = c.dataset.a === 'rug' ? rug.textContent : nah.textContent;
    c.appendChild(s); c.classList.add('done');
    count.textContent = right ? g.dataset.right : g.dataset.wrong;
    live.textContent = count.textContent + ' ' + c.querySelector('.why').textContent;
    buttons(false); next.focus({ preventScroll: true });
  }
  function reset(c) { c.classList.remove('on', 'done', 'out-rug', 'out-nah'); var s = c.querySelector('.stamp'); if (s) s.remove(); }
  rug.onclick = function () { answer('rug'); };
  nah.onclick = function () { answer('nah'); };
  next.onclick = function () {
    if (i === cards.length) { reset(end); i = score = 0; next.textContent = label; show(); rug.focus({ preventScroll: true }); return; }
    var c = cards[i]; c.classList.remove('on'); c.classList.add('out-' + c.dataset.a);
    setTimeout(function () { reset(c); }, 520);
    i++; show(); if (i < cards.length) rug.focus({ preventScroll: true });
  };
  show();
})();
