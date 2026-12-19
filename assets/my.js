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
    })
    .catch(function () {
      var box = document.getElementById('lib-error');
      if (box) box.hidden = false;
    });
})();
