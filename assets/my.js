/* مكتبتي — المفضلة واللي خلّصته واللي وقفت فيه، كلها من المتصفح نفسه */
(function () {
  'use strict';

  function get(k, d) {
    try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; }
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function word(n) {
    if (n === 1) return 'رواية واحدة';
    if (n === 2) return 'روايتين';
    if (n >= 3 && n <= 10) return ar(n) + ' روايات';
    return ar(n) + ' رواية';
  }
  function ar(n) {
    return String(n == null ? '' : n).replace(/[0-9]/g, function (x) { return '٠١٢٣٤٥٦٧٨٩'[+x]; });
  }

  var MAP = {};

  /* اللي وقفت فيه */
  var resume = [], i, k, v;
  try {
    for (i = 0; i < localStorage.length; i++) {
      k = localStorage.key(i);
      if (!k || k.indexOf('sc-pos-') !== 0) continue;
      v = get(k, null);
      if (!v || !v.y || v.y < 500) continue;
      var pct = v.h > 0 ? Math.min(99, Math.round((v.y / v.h) * 100)) : 0;
      if (pct >= 98) continue;
      resume.push({ slug: k.slice(7), at: v.at || 0, pct: pct });
    }
  } catch (e) {}
  resume.sort(function (a, b) { return b.at - a.at; });

  /* المفضلة */
  var favs = (get('sc-favs', []) || []).slice().reverse();

  /* اللي خلّصته */
  var stats = get('sc-stats', {}) || {};
  var done = Object.keys(stats).filter(function (s) { return stats[s] && stats[s].reads; })
    .map(function (s) { return { slug: s, at: stats[s].at || 0 }; })
    .sort(function (a, b) { return b.at - a.at; });

  var last = get('sc-last', null);

  function card(o) {
    var m = MAP[o.slug];
    if (!m) return '';
    var jump = (last && last.slug === o.slug && last.ch) ? '#' + last.ch : '';
    var cover = 'covers/thumbs/' + o.slug + '-320.webp';
    var meta = o.pct ? '<span class="meta">' + ar(o.pct) + '٪</span>' : '<span class="meta">' + ar(m.chapters) + ' فصول</span>';
    var bar = o.pct ? '<span class="lib-pct"><b style="width:' + Math.max(4, o.pct) + '%"></b></span>' : '';
    return '<div class="card-wrap">' +
      '<a class="card" href="n/' + o.slug + '.html' + jump + '">' +
      '<div class="cover"><img src="' + esc(cover) + '" alt="غلاف رواية ' + esc(m.title) + '" loading="lazy" decoding="async" width="320" height="480"></div>' +
      '<h3>' + esc(m.title) + '</h3>' +
      '<p class="genre">' + (m.genre ? 'رواية ' + esc(m.genre) : '') + '</p>' +
      meta + bar +
      '</a></div>';
  }



  /* ---------- نسخة احتياطية: تنزيل/استيراد مكتبة القارئ ---------- */
  function status(msg) {
    var el = document.getElementById('lib-io-status');
    if (el) el.textContent = msg || '';
  }

  function exportLibrary() {
    var data = { v: 1, at: new Date().toISOString(), app: 'seven-chapters', keys: {} };
    for (var i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i);
      if (k && k.indexOf('sc-') === 0) {
        try { data.keys[k] = JSON.parse(localStorage.getItem(k)); }
        catch (e) { data.keys[k] = localStorage.getItem(k); }
      }
    }
    var blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = 'مكتبتي-' + new Date().toISOString().slice(0, 10) + '.json';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 3000);
    status('نزّلت نسخة من مكتبتك — احتفظ بالملف في مكان آمن.');
  }

  function importLibrary(file) {
    var reader = new FileReader();
    reader.onload = function () {
      var data;
      try { data = JSON.parse(String(reader.result)); } catch (e) { status('الملف ده مش نسخة صالحة.'); return; }
      if (!data || data.app !== 'seven-chapters' || !data.keys) { status('الملف ده مش نسخة من مكتبة الموقع.'); return; }
      var merged = 0;
      Object.keys(data.keys).forEach(function (k) {
        if (k.indexOf('sc-') !== 0) return;
        var incoming = data.keys[k];
        var current;
        try { current = JSON.parse(localStorage.getItem(k)); } catch (e) { current = null; }
        var out = incoming;
        if (Array.isArray(current) && Array.isArray(incoming)) {
          out = current.slice();
          incoming.forEach(function (x) {
            var dup = out.some(function (y) { return JSON.stringify(y) === JSON.stringify(x); });
            if (!dup) out.push(x);
          });
        } else if (current && typeof current === 'object' && incoming && typeof incoming === 'object' && !Array.isArray(current)) {
          out = current;
          Object.keys(incoming).forEach(function (kk) { if (!(kk in out)) out[kk] = incoming[kk]; });
        } else if (current != null) {
          return;
        }
        try { localStorage.setItem(k, JSON.stringify(out)); merged++; } catch (e) {}
      });
      status(merged ? 'اتضمّنت ' + ar(merged) + ' حاجة من النسخة. الصفحة هتتحدّث دلوقتي…' : 'مفيش حاجة جديدة في النسخة.');
      if (merged) setTimeout(function () { location.reload(); }, 1200);
    };
    reader.onerror = function () { status('مش قادر أقرا الملف.'); };
    reader.readAsText(file);
  }


  /* ---------- وقت القراءة: آخر ٧ أيام ---------- */
  function renderReadTime() {
    var sec = document.getElementById('lib-time-sec');
    var box = document.getElementById('lib-time-bars');
    if (!sec || !box) return;
    var data = get('sc-read-time', {}) || {};
    var DAYS = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
    var rows = [];
    var total = 0;
    for (var i = 6; i >= 0; i--) {
      var d = new Date();
      d.setDate(d.getDate() - i);
      var k = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      var mins = Math.round((data[k] || 0) * 10) / 10;
      total += mins;
      rows.push({ label: DAYS[d.getDay()], mins: mins });
    }
    if (!total) { sec.hidden = true; return; }
    var max = Math.max.apply(null, rows.map(function (r) { return r.mins; })) || 1;
    box.innerHTML = rows.map(function (r) {
      var h = Math.max(4, Math.round((r.mins / max) * 100));
      return '<div class="rt-col" title="' + ar(r.mins) + ' دقيقة">' +
        '<span class="rt-v">' + (r.mins ? ar(r.mins) : '·') + '</span>' +
        '<span class="rt-bar" style="height:' + h + '%"></span>' +
        '<span class="rt-d">' + r.label + '</span></div>';
    }).join('');
    var n = document.getElementById('lib-time-n');
    if (n) {
      var hours = Math.floor(total / 60);
      var rest = Math.round(total % 60);
      n.textContent = hours ? (ar(hours) + ' ساعة' + (rest ? ' و' + ar(rest) + ' دقيقة' : '')) : (ar(rest) + ' دقيقة');
    }
    sec.hidden = false;
  }

  function renderQuotes() {
    var sec = document.getElementById('lib-quotes-sec');
    var box = document.getElementById('lib-quotes');
    if (!sec || !box) return;
    var list = get('sc-quotes', []) || [];
    if (!list.length) { box.innerHTML = ''; sec.hidden = true; return; }
    list.sort(function (a, b) { return (b.at || 0) - (a.at || 0); });
    box.innerHTML = list.map(function (q, i) {
      var m = MAP[q.s] || {};
      var title = m.title || q.t || q.s;
      return '<figure class="qitem">' +
        '<blockquote>' + esc(q.q) + '</blockquote>' +
        '<figcaption><a href="n/' + esc(q.s) + '.html#' + esc(q.c || 'ch1') + '">' + esc(title) +
        (q.ct ? ' · ' + esc(q.ct) : '') + '</a>' +
        '<span class="qbtns">' +
        '<button type="button" class="qcopy" data-i="' + i + '" aria-label="انسخ الاقتباس مع اسم الرواية واللينك">انسخ</button>' +
        '<button type="button" class="qdel" data-i="' + i + '" aria-label="احذف الاقتباس">حذف</button>' +
        '</span>' +
        '</figcaption></figure>';
    }).join('');
    var n = document.getElementById('lib-quotes-n');
    if (n) n.textContent = word(list.length);
    sec.hidden = false;
    if (list.length > 6 && !document.getElementById('lib-quotes-q')) {
      var qi = document.createElement('input');
      qi.type = 'search';
      qi.id = 'lib-quotes-q';
      qi.className = 'lib-qsearch';
      qi.setAttribute('placeholder', 'دوّر في اقتباساتك…');
      qi.setAttribute('aria-label', 'ابحث في اقتباساتك');
      box.parentNode.insertBefore(qi, box);
      qi.addEventListener('input', function () {
        var t = qi.value.trim();
        [].forEach.call(box.querySelectorAll('.qitem'), function (it) {
          it.style.display = (!t || it.textContent.indexOf(t) > -1) ? '' : 'none';
        });
      });
    }
    var qf = document.getElementById('lib-quotes-q');
    if (qf && qf.value) qf.dispatchEvent(new Event('input'));
    if (box._qh) box.removeEventListener('click', box._qh);
    box._qh = function (e) {
      var cp = e.target.closest ? e.target.closest('.qcopy') : null;
      if (cp) {
        var it = list[+cp.getAttribute('data-i')];
        if (!it) return;
        var mm = MAP[it.s] || {};
        var ttl = mm.title || it.t || it.s;
        var link = location.origin + location.pathname.replace(/[^\/]*$/, '') +
          'n/' + it.s + '.html#' + (it.c || 'ch1');
        var txt = it.q + '\n— من رواية «' + ttl + '» لحمدي خالد\n' + link;
        var done = function (ok) {
          var was = cp.textContent;
          cp.textContent = ok ? 'اتنسخ ✓' : 'مش قادر';
          cp.classList.toggle('ok', !!ok);
          setTimeout(function () { cp.textContent = was; cp.classList.remove('ok'); }, 1700);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(function () { done(true); }, function () { done(false); });
        } else { done(false); }
        return;
      }
      var b = e.target.closest ? e.target.closest('.qdel') : null;
      if (!b) return;
      var i = +b.getAttribute('data-i');
      var cur = get('sc-quotes', []) || [];
      var item = list[i];
      var out = cur.filter(function (x) { return !(x && item && x.k === item.k); });
      try { localStorage.setItem('sc-quotes', JSON.stringify(out)); } catch (err) { return; }
      renderQuotes();
    };
    box.addEventListener('click', box._qh);
  }

  function fill(id, list, empty) {
    var box = document.getElementById(id);
    if (!box) return;
    var html = list.map(card).join('');
    if (html) {
      box.innerHTML = html;
      box.hidden = false;
    } else {
      box.hidden = true;
      var p = document.getElementById(id + '-empty');
      if (p) { p.hidden = false; p.innerHTML = empty; }
    }
    var n = document.getElementById(id + '-n');
    if (n) n.textContent = html ? word(list.length) : '';
  }

  fetch('data/novels.json', { cache: 'no-cache' })
    .then(function (r) { return r.json(); })
    .then(function (data) {
      (data.novels || []).forEach(function (n) {
        MAP[n.slug] = { title: n.title, genre: n.genre, cover: n.cover, chapters: (n.chapters || []).length };
      });
      var total = (data.novels || []).length;
      var readN = done.length;
      var totalEl = document.getElementById('lib-total');
      if (totalEl && total > 0) {
        var pc = Math.round((readN / total) * 100);
        totalEl.innerHTML = 'قريت <b>' + ar(readN) + '</b> من ' + ar(total) + ' رواية — <b>' + ar(pc) + '٪</b> من المكتبة';
        totalEl.hidden = false;
      }
      fill('lib-resume', resume, 'مفيش رواية بدأتها ولسه مخلّصتهاش. <a href="index.html#shelf">اختار رواية من المكتبة</a> وابدأ.');
      fill('lib-fav', favs.map(function (s) { return { slug: s }; }), 'لسه مضفتش حاجة للمفضلة. دوس ☆ تحت أي رواية وهيظهر هنا.');
      fill('lib-done', done, 'لسه مسجلتش رواية إنك خلّصتها. جوه أي رواية دوس «تمت القراءة».');
      renderQuotes();
      renderReadTime();
      var exBtn = document.getElementById('lib-export');
      if (exBtn) exBtn.addEventListener('click', exportLibrary);
      var imInput = document.getElementById('lib-import-file');
      if (imInput) imInput.addEventListener('change', function () {
        if (imInput.files && imInput.files[0]) importLibrary(imInput.files[0]);
      });
    })
    .catch(function () {
      var box = document.getElementById('lib-error');
      if (box) box.hidden = false;
    });

  /* مسح كل بيانات المكتبة من الجهاز */
  var wipe = document.getElementById('lib-wipe');
  if (!wipe) {
    var exp = document.getElementById('lib-export');
    if (exp && exp.parentNode) {
      wipe = document.createElement('button');
      wipe.type = 'button';
      wipe.className = 'act';
      wipe.id = 'lib-wipe';
      wipe.textContent = 'امسح بياناتي من الجهاز ده';
      exp.parentNode.appendChild(wipe);
    }
  }
  if (wipe) {
    wipe.addEventListener('click', function () {
      var ok = window.confirm('هيتشال من الجهاز ده: المفضلة، اللي خلّصته، مكانك في الروايات، واقتباساتك. متأكد؟');
      if (!ok) return;
      var keys = [];
      try {
        for (var i = 0; i < localStorage.length; i++) {
          var k = localStorage.key(i);
          if (k && k.indexOf('sc-') === 0) keys.push(k);
        }
        keys.forEach(function (k) { localStorage.removeItem(k); });
      } catch (e) {}
      var st = document.getElementById('lib-io-status');
      if (st) { st.textContent = 'اتمسحت بيانات المكتبة من الجهاز ده.'; st.className = 'lib-note ok'; }
      setTimeout(function () { location.reload(); }, 900);
    });
  }
})();
