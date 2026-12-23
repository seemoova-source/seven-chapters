/* البحث جوه نصوص كل الروايات — العناوين فورًا، والنصوص بتتحمّل رواية رواية
   والنتايج بتظهر أول بأول بدل ما تستنى كل حاجة. */
(function () {
  'use strict';
  var q = document.getElementById('fq');
  var res = document.getElementById('fres');
  var stat = document.getElementById('fstat');
  if (!q || !res) return;

  var DIAC = /[\u064B-\u0652\u0670\u0640]/g;
  function norm(s) {
    return (s || '').replace(DIAC, '').replace(/[أإآٱ]/g, 'ا')
      .replace(/[ىئ]/g, 'ي').replace(/ؤ/g, 'و').replace(/ة/g, 'ه')
      .replace(/[^\u0621-\u064Aa-zA-Z0-9 ]+/g, ' ')
      .replace(/\s+/g, ' ').trim().toLowerCase();
  }
  function ar(n) {
    return String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
  }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  function mark(text, needle) {
    var hay = norm(text);
    var i = hay.indexOf(needle);
    if (i < 0) return esc(text);
    return esc(text.slice(0, i)) + '<mark>' + esc(text.slice(i, i + needle.length)) + '</mark>' +
      esc(text.slice(i + needle.length));
  }

  /* لينك نتيجة البحث بيفتح الفصل عند الجملة نفسها: بنبعت مقطع من النص
     كـ text fragment، والمتصفح بيعمل سكرول ويعلّم عليه. لو المتصفح ما دعمهوش،
     بيرجع للينك العادي (#chN) ويفتح أول الفصل. */
  function frag(orig, term) {
    var words = String(orig || '').split(/\s+/);
    var first = term.split(' ')[0];
    var at = -1;
    for (var i = 0; i < words.length; i++) {
      if (norm(words[i]).indexOf(first) > -1) { at = i; break; }
    }
    var pick = at < 0 ? words.slice(0, 8) : words.slice(Math.max(0, at - 2), at + 6);
    var snip = pick.join(' ').replace(/[\-\u2010-\u2015]/g, ' ').replace(/\s+/g, ' ').trim();
    if (!snip) return '';
    if (snip.length > 80) snip = snip.slice(0, 80);
    return ':~:text=' + encodeURIComponent(snip);
  }

  var titles = null;        // [[slug,title,[[chId,chTitle]]]]
  var cache = {};           // slug -> [[chId, chTitle, [normPara]]]
  var raw = {};             // slug -> [[chId, chTitle, [para]]]
  var queue = [];
  var running = 0;
  var MAX = 4;
  var token = 0;            // كل بحث جديد بياخد رقم، والنتايج القديمة بتتلغى
  var body = [];            // نتايج النصوص الحالية
  var total = 0;
  var headHtml = '';
  var headCount = 0;
  var searching = false;

  /* ?q=... — لينك بحث جاهز يتشارك أو ينحفظ */
  try {
    var pq = new URLSearchParams(location.search).get('q');
    if (pq) q.value = pq;
  } catch (e) {}

  fetch('data/find.json').then(function (r) { return r.json(); }).then(function (d) {
    titles = d.novels || [];
    if (q.value.trim().length > 1) run();
  }).catch(function () { titles = []; });

  function pump() {
    while (running < MAX && queue.length) {
      const job = queue.shift();
      running++;
      fetch('data/fulltext/' + job.slug + '.json').then(function (r) { return r.json(); }).then(function (d) {
        raw[job.slug] = d.chapters || [];
        cache[job.slug] = (d.chapters || []).map(function (c) {
          return [c[0], c[1], (c[2] || []).map(norm)];
        });
        job.done();
      }).catch(function () { job.done(); }).then(function () {
        running--; pump();
      });
    }
    if (!queue.length && !running && searching) finish();
  }

  function paint() {
    var out = '';
    if (headCount) out += '<section class="fr-sec"><h2>في العناوين</h2>' + headHtml + '</section>';
    out += '<section class="fr-sec"><h2>جوه النصوص <em>' + ar(total) + ' نتيجة' +
      (total > body.length ? ' · بنعرض أول ' + ar(body.length) : '') + '</em></h2>' +
      (body.length ? body.join('') : '<p class="fr-none">لسه بندوّر…</p>') + '</section>';
    res.innerHTML = out;
  }

  function finish() {
    searching = false;
    remember(q.value);
    if (!stat) return;
    stat.textContent = body.length >= 40 ?
      ('لاقينا ' + ar(headCount + total) + ' نتيجة — بنعرض أول ' + ar(headCount + body.length) +
        '. ضيّق البحث لو عايز.') :
      (total || headCount ? ('خلص البحث: ' + ar(headCount + total) + ' نتيجة.') :
        'مفيش نتيجة — جرّب كلمة واحدة بس.');
    if (!body.length) paint();
  }

  function run() {
    var text = q.value.trim();
    var term = norm(text);
    token++;
    body = []; total = 0; headHtml = ''; headCount = 0; queue = [];
    if (term.length < 2) {
      res.innerHTML = '';
      if (stat) stat.textContent = '';
      searching = false;
      return;
    }
    searching = true;
    if (stat) stat.textContent = 'بندوّر…';
    var words = term.split(' ').filter(Boolean);
    var my = token;

    (titles || []).forEach(function (n) {
      var nt = norm(n[1]);
      if (nt.indexOf(term) > -1) {
        headCount++;
        headHtml += '<a class="fr fr-t" href="n/' + n[0] + '.html"><b>' + mark(n[1], term) + '</b>' +
          '<span>الرواية نفسها</span></a>';
      }
      (n[2] || []).forEach(function (c) {
        if (headCount > 40) return;
        if (norm(c[1]).indexOf(term) > -1) {
          headCount++;
          headHtml += '<a class="fr" href="n/' + n[0] + '.html#' + c[0] + '"><b>' + mark(c[1], term) + '</b>' +
            '<span>' + esc(n[1]) + ' · فصل</span></a>';
        }
      });
    });
    paint();

    (titles || []).forEach(function (n) {
      var slug = n[0];
      var go = function () {
        if (my !== token) return;
        var chs = cache[slug] || [];
        var rawChs = raw[slug] || [];
        var shownHere = 0;   /* ٣ نتايج لكل رواية عشان النتايج تتنوّع مش تبقى من رواية واحدة */
        chs.forEach(function (c, ci) {
          if (shownHere >= 3) return;
          var paras = c[2] || [];
          var orig = (rawChs[ci] || [])[2] || [];
          for (var i = 0; i < paras.length; i++) {
            if (shownHere >= 3) break;
            var ok = words.every(function (w) { return paras[i].indexOf(w) > -1; });
            if (!ok) continue;
            total++;
            if (shownHere < 3 && body.length < 60) {
              shownHere++;
              body.push('<a class="fr" href="n/' + slug + '.html#' + c[0] + frag(orig[i], term) + '">' +
                '<b>' + mark(orig[i] || '', term) + '</b>' +
                '<span>' + esc(n[1]) + ' · ' + esc(c[1]) + '</span></a>');
            }
          }
        });
        paint();
        if (body.length >= 40) queue.length = 0; /* كفاية — مش محتاجين نحمّل باقي الروايات */
      };
      if (cache[slug]) go();
      else queue.push({ slug: slug, done: go });
    });
    pump();
    if (!queue.length && !running) finish();
  }

  /* آخر عمليات البحث — تفضل على الجهاز عشان القارئ يرجع لكلمة دوّر عليها قبل كده */
  var recEl = document.getElementById('frec');
  function getRecent() {
    try { return JSON.parse(localStorage.getItem('sc-lastq') || '[]') || []; } catch (e) { return []; }
  }
  function drawRecent() {
    if (!recEl) return;
    var list = getRecent();
    if (!list.length) { recEl.hidden = true; recEl.innerHTML = ''; return; }
    recEl.innerHTML = '<span class="rec-k">آخر بحث:</span>' + list.map(function (t) {
      return '<button type="button" class="rec-q" data-q="' + esc(t) + '">' + esc(t) + '</button>';
    }).join('') + '<button type="button" class="rec-x" aria-label="امسح آخر عمليات البحث">✕</button>';
    recEl.hidden = false;
  }
  function remember(t) {
    t = String(t || '').trim();
    if (t.length < 3) return;
    var list = getRecent().filter(function (x) { return x !== t; });
    list.unshift(t);
    try { localStorage.setItem('sc-lastq', JSON.stringify(list.slice(0, 4))); } catch (e) {}
    drawRecent();
  }
  if (recEl) {
    recEl.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.rec-q') : null;
      if (b) {
        q.value = b.getAttribute('data-q');
        run();
        q.focus();
        return;
      }
      if (e.target.closest && e.target.closest('.rec-x')) {
        try { localStorage.removeItem('sc-lastq'); } catch (err) {}
        drawRecent();
      }
    });
    drawRecent();
  }

  var timer = null;
  q.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(run, 240);
  });
  q.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { clearTimeout(timer); run(); }
  });
})();
