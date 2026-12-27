/* Zaytun nashriyoti — kichik yordamchi skriptlar. Login yo'q: hamma narsa shu qurilmada saqlanadi. */
(function () {
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem('zn:' + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem('zn:' + k, JSON.stringify(v)); } catch (e) {} }
  };
  window.ZN = { store: store };

  // Menyu (telefon)
  var mb = document.querySelector('.menu-btn');
  if (mb) mb.addEventListener('click', function () {
    var n = document.querySelector('.nav'); var o = n.classList.toggle('open');
    mb.setAttribute('aria-expanded', o ? 'true' : 'false');
  });

  // Saqlash tugmasi (kitob sahifasi)
  document.querySelectorAll('[data-save]').forEach(function (b) {
    var id = b.getAttribute('data-save');
    var saved = store.get('saved', []);
    b.setAttribute('aria-pressed', saved.indexOf(id) >= 0 ? 'true' : 'false');
    b.addEventListener('click', function () {
      var s = store.get('saved', []); var i = s.indexOf(id);
      if (i >= 0) s.splice(i, 1); else s.unshift(id);
      store.set('saved', s);
      b.setAttribute('aria-pressed', i >= 0 ? 'false' : 'true');
    });
  });

  // Ulashish
  document.querySelectorAll('[data-share]').forEach(function (b) {
    b.addEventListener('click', function () {
      var url = b.getAttribute('data-share') || location.href, title = document.title;
      if (navigator.share) { navigator.share({ title: title, url: url }).catch(function () {}); }
      else if (navigator.clipboard) { navigator.clipboard.writeText(url).then(function () { var t = b.getAttribute('aria-label'); b.setAttribute('aria-label', b.getAttribute('data-done') || 'OK'); setTimeout(function () { b.setAttribute('aria-label', t); }, 1500); }); }
    });
  });

  // Oxirgi o'qilgan kitobni eslab qolish (yuklab olish yoki o'qish bosilganda)
  document.querySelectorAll('[data-open]').forEach(function (a) {
    a.addEventListener('click', function () {
      var d = JSON.parse(a.getAttribute('data-open'));
      d.t = Date.now(); store.set('last', d);
    });
  });

  // "Davom ettirish" kartasi
  var cont = document.getElementById('continue');
  if (cont) {
    var last = store.get('last', null);
    if (last && last.href) {
      
      cont.querySelector('img').alt = last.title;
      cont.querySelector('.ct').textContent = last.title;
      cont.querySelector('a').href = last.href;
      if (last.page && last.pages) {
        var pct = Math.min(100, Math.round(100 * last.page / last.pages));
        cont.querySelector('.prog i').style.width = pct + '%';
        cont.querySelector('.cp').textContent = last.page + ' / ' + last.pages;
      } else { cont.querySelector('.prog').style.display = 'none'; cont.querySelector('.cp').textContent = ''; }
      cont.hidden = false;
      var alt = document.getElementById('continue-alt'); if (alt) alt.hidden = true;
    }
  }

  // Sekin paydo bo'lish (harakat o'chirilgan bo'lsa ishlamaydi)
  var rvs = document.querySelectorAll('.rv');
  if (rvs.length) {
    if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) { rvs.forEach(function (e) { e.classList.add('in'); }); }
    else {
      var rio = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); rio.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
      rvs.forEach(function (e) { rio.observe(e); });
    }
  }

  // Bugungi hikmat
  var hk = document.getElementById('hikmat');
  if (hk && window.fetch) {
    fetch(hk.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (list) {
      var day = Math.floor(Date.now() / 86400000);
      var h = list[day % list.length];
      hk.querySelector('blockquote').textContent = '\u201C' + h.q + '\u201D';
      hk.querySelector('.hw').textContent = h.who || '';
      var a = hk.querySelector('.hb'); a.textContent = h.bt + ', ' + h.n + '-hikmat'; a.href = h.href;
    }).catch(function () {});
  }

  // Kitoblar filtri (bo'lim tugmalari)
  var fl = document.querySelector('[data-filter]');
  if (fl) {
    fl.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-cat]'); if (!a) return;
      e.preventDefault();
      fl.querySelectorAll('a').forEach(function (x) { x.removeAttribute('aria-current'); });
      a.setAttribute('aria-current', 'true');
      var c = a.getAttribute('data-cat');
      document.querySelectorAll('.grid [data-c]').forEach(function (el) {
        el.hidden = !(c === '*' || el.getAttribute('data-c') === c);
      });
    });
  }

  // Qidiruv
  var sf = document.getElementById('sform');
  if (sf) {
    var inp = sf.querySelector('input'), out = document.getElementById('sres'), idx = null;
    var q0 = new URLSearchParams(location.search).get('q'); if (q0) inp.value = q0;
    var norm = function (s) { return (s || '').toLowerCase().replace(/[ʻʼ‘’`']/g, "'").replace(/\s+/g, ' '); };
    var run = function () {
      var q = norm(inp.value).trim();
      if (!q) { out.innerHTML = ''; return; }
      var words = q.split(' ');
      var res = idx.filter(function (b) { var h = norm(b.s); return words.every(function (w) { return h.indexOf(w) >= 0; }); });
      out.textContent = '';
      var head = document.createElement('p'); head.className = 'muted';
      head.textContent = res.length ? (sf.getAttribute('data-found') + ': ' + res.length) : sf.getAttribute('data-none');
      out.appendChild(head);
      var g = document.createElement('div'); g.className = 'grid';
      res.forEach(function (b) {
        var a = document.createElement('a'); a.className = 'bk'; a.href = b.u;
        var im = document.createElement('span'); im.className = 'book'; var ii = document.createElement('img'); ii.src = b.c; ii.alt = b.t; ii.loading = 'lazy'; im.appendChild(ii);
        var t = document.createElement('div'); t.className = 't'; t.textContent = b.t;
        var m = document.createElement('div'); m.className = 'm'; m.textContent = b.k;
        a.appendChild(im); a.appendChild(t); a.appendChild(m); g.appendChild(a);
      });
      out.appendChild(g);
    };
    fetch(sf.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (j) { idx = j; run(); });
    sf.addEventListener('submit', function (e) { e.preventDefault(); if (idx) run(); history.replaceState(null, '', '?q=' + encodeURIComponent(inp.value)); });
    inp.addEventListener('input', function () { if (idx) run(); });
  }

  // Saqlanganlar sahifasi
  var sv = document.getElementById('saved');
  if (sv) {
    fetch(sv.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (all) {
      var ids = store.get('saved', []);
      var by = {}; all.forEach(function (b) { by[b.id] = b; });
      var list = ids.map(function (i) { return by[i]; }).filter(Boolean);
      if (!list.length) return;
      document.getElementById('saved-empty').hidden = true;
      list.forEach(function (b) {
        var a = document.createElement('a'); a.className = 'bk'; a.href = b.u;
        var im = document.createElement('span'); im.className = 'book'; var ii = document.createElement('img'); ii.src = b.c; ii.alt = b.t; ii.loading = 'lazy'; im.appendChild(ii);
        var t = document.createElement('div'); t.className = 't'; t.textContent = b.t;
        a.appendChild(im); a.appendChild(t); sv.appendChild(a);
      });
    });
  }

  // "Qaysi kitobdan boshlay?" savolnomasi
  var qz = document.getElementById('quiz');
  if (qz) {
    qz.addEventListener('submit', function (e) {
      e.preventDefault();
      var f = new FormData(qz), who = f.get('who'), topic = f.get('topic'), len = f.get('len');
      var data = JSON.parse(document.getElementById('quiz-data').textContent);
      var pick = data.filter(function (b) {
        var ok = true;
        if (topic && topic !== 'any') ok = b.topic === topic;
        if (who === 'ayol' && topic === 'any') ok = b.topic === 'ayol' || b.topic === 'odob';
        if (len === 'short') ok = ok && b.pages && b.pages <= 250;
        return ok;
      });
      if (!pick.length) pick = data.filter(function (b) { return topic === 'any' || b.topic === topic; });
      pick = pick.slice(0, 6);
      var out = document.getElementById('quiz-res'); out.textContent = '';
      var g = document.createElement('div'); g.className = 'grid';
      pick.forEach(function (b) {
        var a = document.createElement('a'); a.className = 'bk'; a.href = b.u;
        var im = document.createElement('span'); im.className = 'book'; var ii = document.createElement('img'); ii.src = b.c; ii.alt = b.t; ii.loading = 'lazy'; im.appendChild(ii);
        var t = document.createElement('div'); t.className = 't'; t.textContent = b.t;
        var m = document.createElement('div'); m.className = 'm'; m.textContent = b.pages ? b.pages + ' bet' : '';
        a.appendChild(im); a.appendChild(t); a.appendChild(m); g.appendChild(a);
      });
      out.appendChild(g); out.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    });
  }
})();
