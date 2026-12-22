/* رواية الـ٧ فصول — كل التفاعل: نجوم الخلفية، ميل الأغلفة، المفضلة، القراءة، الأدوات */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fine = window.matchMedia && window.matchMedia('(pointer:fine)').matches;
  var root = document.documentElement;

  /* ---------------- تخزين محلي آمن ---------------- */
  var store = {
    get: function (k, d) {
      try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; }
    },
    set: function (k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
    }
  };

  var slugFromPath = function () {
    var m = location.pathname.match(/\/n\/([a-z0-9-]+)\.html/);
    return m ? m[1] : '';
  };

  /* ---------------- رسالة صغيرة ---------------- */
  var toastEl = null, toastT = 0;
  function toast(msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastT);
    toastT = setTimeout(function () { toastEl.classList.remove('show'); }, 2600);
  }

  /* ---------------- نجوم ذهبية + ضوء المؤشر ---------------- */
  if (!reduce) {
    var lx = 0.5, ly = 0.3, rafL = 0;
    window.addEventListener('pointermove', function (e) {
      lx = e.clientX / window.innerWidth;
      ly = e.clientY / window.innerHeight;
      if (!rafL) rafL = requestAnimationFrame(function () {
        root.style.setProperty('--mx', (lx * 100).toFixed(1) + '%');
        root.style.setProperty('--my', (ly * 100).toFixed(1) + '%');
        rafL = 0;
      });
    }, { passive: true });

    var cv = document.getElementById('stars');
    if (cv && cv.getContext) {
      var ctx = cv.getContext('2d'), dpr = Math.min(window.devicePixelRatio || 1, 2);
      var stars = [], W = 0, H = 0, raf = 0, t0 = performance.now();
      var resize = function () {
        W = window.innerWidth; H = window.innerHeight;
        cv.width = W * dpr; cv.height = H * dpr;
        cv.style.width = W + 'px'; cv.style.height = H + 'px';
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        var n = Math.round(Math.min(70, Math.max(22, (W * H) / 26000)));
        stars = [];
        for (var i = 0; i < n; i++) {
          stars.push({ x: Math.random() * W, y: Math.random() * H, r: 0.6 + Math.random() * 1.5,
            vy: -(0.04 + Math.random() * 0.14), vx: (Math.random() - 0.5) * 0.06,
            ph: Math.random() * Math.PI * 2, sp: 0.4 + Math.random() * 0.9 });
        }
      };
      var draw = function (t) {
        var time = (t - t0) / 1000;
        ctx.clearRect(0, 0, W, H);
        for (var i = 0; i < stars.length; i++) {
          var s = stars[i];
          s.x += s.vx; s.y += s.vy;
          if (s.y < -6) { s.y = H + 6; s.x = Math.random() * W; }
          if (s.x < -6) s.x = W + 6; else if (s.x > W + 6) s.x = -6;
          var tw = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(time * s.sp + s.ph));
          ctx.beginPath();
          ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
          ctx.fillStyle = 'rgba(226,198,128,' + (0.10 + tw * 0.30).toFixed(3) + ')';
          ctx.fill();
        }
        raf = requestAnimationFrame(draw);
      };
      resize();
      window.addEventListener('resize', resize);
      raf = requestAnimationFrame(draw);
      document.addEventListener('visibilitychange', function () {
        if (document.hidden) { cancelAnimationFrame(raf); raf = 0; }
        else if (!raf) { raf = requestAnimationFrame(draw); }
      });
    }

    /* ميل الأغلفة */
    var shelf = document.querySelector('.shelf');
    if (shelf && fine) {
      [].slice.call(shelf.querySelectorAll('.card-wrap')).forEach(function (card) {
        var cover = card.querySelector('.cover');
        if (!cover) return;
        card.addEventListener('pointermove', function (e) {
          var r = card.getBoundingClientRect();
          var px = (e.clientX - r.left) / r.width - 0.5;
          var py = (e.clientY - r.top) / r.height - 0.5;
          card.classList.add('tilting');
          cover.style.setProperty('--ry', (px * 14).toFixed(2) + 'deg');
          cover.style.setProperty('--rx', (-py * 10).toFixed(2) + 'deg');
        }, { passive: true });
        card.addEventListener('pointerleave', function () {
          card.classList.remove('tilting');
          cover.style.setProperty('--ry', '0deg');
          cover.style.setProperty('--rx', '0deg');
        });
      });
    }
  }

  /* ---------------- الوضع الليلي/النهاري ---------------- */
  var themeBtn = document.querySelector('.theme-btn');
  var setTheme = function (t) {
    if (t) root.setAttribute('data-theme', t); else root.removeAttribute('data-theme');
    if (themeBtn) themeBtn.textContent = t === 'light' ? '☀' : '☾';
    store.set('sc-theme', t || '');
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', t === 'light' ? '#faf5e8' : '#0a0908');
  };
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      setTheme(root.getAttribute('data-theme') === 'light' ? '' : 'light');
    });
    themeBtn.textContent = root.getAttribute('data-theme') === 'light' ? '☀' : '☾';
  }

  /* ---------------- تباعد الأسطر وعرض الصفحة ---------------- */
  var SPACES = [1, 1.18, 1.36];
  var curSpace = parseFloat(localStorage.getItem('sc-space') || '1') || 1;
  var setSpace = function (v) {
    curSpace = v;
    root.style.setProperty('--reader-space', String(v));
    store.set('sc-space', v);
    toast('تباعد الأسطر: ' + arNum(Math.round(v * 100)) + '٪');
  };
  var spaceBtn = document.querySelector('[data-space]');
  if (spaceBtn) {
    spaceBtn.addEventListener('click', function () {
      var i = SPACES.indexOf(curSpace);
      if (i < 0) i = 0;
      setSpace(SPACES[(i + 1) % SPACES.length]);
    });
  }
  var isWide = store.get('sc-wide', 0) === 1 || store.get('sc-wide', 0) === '1';
  var setWide = function (on) {
    isWide = on;
    if (on) root.setAttribute('data-readwide', '');
    else root.removeAttribute('data-readwide');
    store.set('sc-wide', on ? 1 : 0);
    toast(on ? 'عرض أوسع للقراءة' : 'عرض الصفحة العادي');
  };
  var wideBtn = document.querySelector('[data-wide]');
  if (wideBtn) {
    wideBtn.setAttribute('aria-pressed', isWide ? 'true' : 'false');
    wideBtn.addEventListener('click', function () {
      setWide(!isWide);
      wideBtn.setAttribute('aria-pressed', isWide ? 'true' : 'false');
    });
  }

  /* ---------------- حجم الخط ---------------- */
  var SCALES = [0.92, 1, 1.12, 1.25];
  var curScale = parseFloat(localStorage.getItem('sc-font') || '1') || 1;
  var setScale = function (v) {
    curScale = v;
    root.style.setProperty('--reader-scale', String(v));
    store.set('sc-font', v);
    toast('حجم الخط: ' + arNum(Math.round(v * 100)) + '٪');
  };
  [].slice.call(document.querySelectorAll('[data-font]')).forEach(function (b) {
    b.addEventListener('click', function () {
      var mode = b.getAttribute('data-font');
      var i = SCALES.indexOf(curScale);
      if (i < 0) i = 1;
      if (mode === '+') setScale(SCALES[Math.min(SCALES.length - 1, i + 1)]);
      else if (mode === '-') setScale(SCALES[Math.max(0, i - 1)]);
      else setScale(1);
    });
  });

  /* ---------------- المفضلة ---------------- */
  var favs = store.get('sc-favs', []) || [];
  function isFav(s) { return favs.indexOf(s) > -1; }
  function paintFavs() {
    [].slice.call(document.querySelectorAll('[data-fav]')).forEach(function (b) {
      var s = b.getAttribute('data-fav');
      var on = isFav(s);
      b.classList.toggle('on', on);
      if (b.classList.contains('fav-btn') && b.tagName === 'BUTTON' && !b.textContent.trim().length) {
        b.textContent = on ? '★' : '☆';
      } else if (b.classList.contains('fav-btn') && b.textContent.indexOf('المفضلة') > -1) {
        b.textContent = (on ? '★' : '☆') + ' المفضلة';
      } else {
        b.textContent = on ? '★' : '☆';
      }
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-fav]') : null;
    if (!b) return;
    e.preventDefault();
    e.stopPropagation();
    var s = b.getAttribute('data-fav');
    var i = favs.indexOf(s);
    if (i > -1) { favs.splice(i, 1); toast('اتشالت من المفضلة'); }
    else { favs.push(s); toast('اتضافت للمفضلة ★'); }
    store.set('sc-favs', favs);
    paintFavs();
    applyFilter();
  });

  /* ---------------- عدّاد القراءة ---------------- */
  var stats = store.get('sc-stats', {}) || {};
  function bump(s, kind) {
    if (!stats[s]) stats[s] = { views: 0, reads: 0 };
    stats[s][kind] = (stats[s][kind] || 0) + 1;
    stats[s].at = Date.now();
    store.set('sc-stats', stats);
  }
  function arNum(v) {
    return String(v).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
  }

  var here = slugFromPath();
  if (here) {
    try {
      var k = 'sc-seen-' + here;
      if (!sessionStorage.getItem(k)) { sessionStorage.setItem(k, '1'); bump(here, 'views'); }
    } catch (e) { bump(here, 'views'); }
  }
  var doneBtn = document.querySelector('[data-done]');
  if (doneBtn && here) {
    if (stats[here] && stats[here].reads) { doneBtn.classList.add('on'); doneBtn.textContent = '✓ قريتها'; }
    doneBtn.addEventListener('click', function () {
      bump(here, 'reads');
      doneBtn.classList.add('on');
      doneBtn.textContent = '✓ قريتها';
      toast('سجّلنا إنك قريت الرواية. شكرًا!');
    });
  }

  /* ---------------- الأكثر قراءة (من العدّاد المحلي) ---------------- */
  var mrList = document.getElementById('mr-list');
  var mrBox = document.getElementById('most-read');
  if (mrList && mrBox) {
    var scored = Object.keys(stats).map(function (s) {
      return { slug: s, score: (stats[s].views || 0) + 2 * (stats[s].reads || 0) };
    }).sort(function (a, b) { return b.score - a.score; }).slice(0, 5);
    var cards = [].slice.call(document.querySelectorAll('.shelf .card-wrap'));
    var rows = [];
    scored.forEach(function (o) {
      var c = cards.filter(function (x) { return x.getAttribute('data-slug') === o.slug; })[0];
      if (!c) return;
      var t = c.getAttribute('data-title');
      rows.push('<li><a href="n/' + o.slug + '.html"><b>' + t + '</b><i>' + arNum(o.score) + ' قراءة</i></a></li>');
    });
    if (rows.length > 1) {
      mrList.innerHTML = rows.join('');
      mrBox.hidden = false;
    }
  }

  /* ---------------- مكان القراءة ---------------- */
  if (here) {
    var posKey = 'sc-pos-' + here;
    var saved = store.get(posKey, null);
    var resume = document.getElementById('resume');
    if (saved && saved.y > 500 && resume) {
      resume.hidden = false;
      var go = document.getElementById('resume-go');
      if (go) go.addEventListener('click', function () {
        window.scrollTo({ top: saved.y, behavior: reduce ? 'auto' : 'smooth' });
        resume.hidden = true;
      });
    }
    var saveT = 0;
    window.addEventListener('scroll', function () {
      if (saveT) return;
      saveT = setTimeout(function () {
        saveT = 0;
        var y = window.pageYOffset || document.documentElement.scrollTop || 0;
        if (y > 300) store.set(posKey, { y: y, at: Date.now(),
          h: document.documentElement.scrollHeight || 0,
          t: (document.querySelector('h1') || {}).textContent || '' });
      }, 700);
    }, { passive: true });
  }

  /* ---------------- آخر فصل وقف عنده (محفوظ في المتصفح) ---------------- */
  if (here) {
    var chs = [].slice.call(document.querySelectorAll('.chap'));
    var lastChId = '';
    var chT = 0;
    var noteCh = function (force) {
      if (!chs.length) return;
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      if (y < 250 && !force) return;
      var tb = document.querySelector('.topbar');
      var line = (tb ? tb.getBoundingClientRect().bottom : 0) + 30;
      var cur = null, i, r;
      for (i = 0; i < chs.length; i++) {
        r = chs[i].getBoundingClientRect();
        if (r.top <= line) cur = chs[i];
      }
      if (!cur) cur = chs[0];
      if (cur.id === lastChId) return;
      lastChId = cur.id;
      var hh = cur.querySelector('h2');
      var kk = cur.querySelector('.h > span');
      store.set('sc-last', {
        slug: here,
        ch: cur.id,
        ct: hh ? hh.textContent.trim() : '',
        ck: kk ? kk.textContent.trim() : '',
        nt: ((document.querySelector('h1') || {}).textContent || '').trim(),
        at: Date.now()
      });
    };
    noteCh(!!location.hash);
    window.addEventListener('scroll', function () {
      if (chT) return;
      chT = setTimeout(function () { chT = 0; noteCh(false); }, 500);
    }, { passive: true });
    window.addEventListener('hashchange', function () {
      setTimeout(function () { noteCh(true); }, 150);
    });
    window.addEventListener('pagehide', function () { noteCh(false); });
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'hidden') noteCh(false);
    });
    setTimeout(function () { noteCh(false); }, 1600);
  }

  /* ---------------- لينك الفصل: انسخ أو شارك من عند الفصل نفسه ---------------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-chlink]') : null;
    if (!b) return;
    e.preventDefault();
    var id = b.getAttribute('data-chlink');
    var url = location.origin + location.pathname + '#' + id;
    var sec = document.getElementById(id);
    var h = sec ? sec.querySelector('h2') : null;
    var title = h ? h.textContent.trim() : '';
    var docTitle = (document.querySelector('h1') || {}).textContent || document.title;
    if (navigator.share) {
      navigator.share({ title: docTitle + (title ? ' — ' + title : ''), url: url }).catch(function () {});
      return;
    }
    if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(function () { toast('اتنسخ لينك الفصل'); },
        function () { toast('مش قادر أنسخ، جرّب تاني'); });
    } else {
      toast('مش قادر أنسخ، جرّب تاني');
    }
  });

  /* ---------------- الفصل الحالي متعلّم في الفهرس ---------------- */
  var tocList = document.querySelector('.toc-list');
  if (tocList && here) {
    var tocLinks = [].slice.call(tocList.querySelectorAll('a[href^="#"]'));
    var tocCur = '';
    var markToc = function () {
      var y = window.pageYOffset || 0;
      var cur = '';
      tocLinks.forEach(function (a) {
        var id = a.getAttribute('href').slice(1);
        var el = document.getElementById(id);
        if (!el) return;
        var top = el.getBoundingClientRect().top + y;
        if (top <= y + 160) cur = id;
      });
      if (cur === tocCur) return;
      tocCur = cur;
      var curIdx = -1;
      tocLinks.forEach(function (a, i) { if (a.getAttribute('href') === '#' + cur) curIdx = i; });
      tocLinks.forEach(function (a, i) {
        a.classList.toggle('cur', i === curIdx);
        a.classList.toggle('done', curIdx > 0 && i < curIdx);
      });
    };
    markToc();
    var tocT = 0;
    window.addEventListener('scroll', function () {
      if (tocT) return;
      tocT = setTimeout(function () { tocT = 0; markToc(); }, 180);
    }, { passive: true });
  }

  /* ---------------- زرار «الفهرس» العايم ---------------- */
  var tocFab = document.getElementById('toc-fab');
  if (tocFab) {
    var fabToggle = function () {
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      tocFab.classList.toggle('on', y > 700);
    };
    fabToggle();
    window.addEventListener('scroll', fabToggle, { passive: true });
    tocFab.addEventListener('click', function (e) {
      var t = document.getElementById('toc');
      if (!t) return;
      e.preventDefault();
      try { t.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); }
      catch (err) { t.scrollIntoView(); }
      var q = document.getElementById('nfq');
      if (q) setTimeout(function () { try { q.focus({ preventScroll: true }); } catch (err) {} }, 420);
    });
  }

  /* ---------------- الشريط العلوي بيختفي وإنت بتنزل في القراءة ---------------- */
  if (here) {
    var hbLast = window.pageYOffset || 0;
    var hbT = 0;
    var hbShow = function () { document.body.classList.remove('hide-topbar'); };
    window.addEventListener('scroll', function () {
      if (hbT) return;
      hbT = setTimeout(function () {
        hbT = 0;
        var y = window.pageYOffset || 0;
        var dy = y - hbLast;
        if (Math.abs(dy) < 14) return;
        if (dy > 0 && y > 420) document.body.classList.add('hide-topbar');
        else if (dy < 0) hbShow();
        hbLast = y;
      }, 110);
    }, { passive: true });
    document.addEventListener('focusin', function (e) {
      if (e.target.closest && e.target.closest('.topbar')) hbShow();
    });
    var tocPanel = document.getElementById('toc');
    if (tocPanel) {
      var tocObserver = new MutationObserver(hbShow);
      tocObserver.observe(tocPanel, { attributes: true, attributeFilter: ['hidden', 'class'] });
    }
  }

  /* ---------------- ضبط الهبوط على فصل من لينك ---------------- */
  if (here && location.hash && location.hash.length > 1) {
    var fixHash = function () {
      var t = null;
      try { t = document.querySelector(location.hash); } catch (e) { t = null; }
      if (!t) return;
      var tb = document.querySelector('.topbar');
      var off = (tb ? tb.getBoundingClientRect().height : 70) + 12;
      var y = t.getBoundingClientRect().top + (window.pageYOffset || document.documentElement.scrollTop || 0) - off;
      if (y > 1) window.scrollTo(0, Math.round(y));
    };
    setTimeout(fixHash, 260);
    setTimeout(fixHash, 1000);
  }

  /* ---------------- زر «كمّل القراءة» فوق ---------------- */
  var rt = document.getElementById('resume-top');
  if (rt && !here) {
    var lastRead = store.get('sc-last', null);
    if (lastRead && lastRead.slug && lastRead.ch) {
      var rtV = document.getElementById('resume-top-v');
      var bits = [];
      if (lastRead.nt) bits.push(lastRead.nt);
      if (lastRead.ck || lastRead.ct) bits.push(lastRead.ck || lastRead.ct);
      if (rtV) rtV.textContent = bits.join(' — ');
      rt.href = 'n/' + lastRead.slug + '.html#' + lastRead.ch;
      rt.hidden = false;
    }
  }

  /* ---------------- كمّل القراءة (الرئيسية) ---------------- */
  var rh = document.getElementById('resume-home');
  if (rh && !here) {
    try {
      var items = [], i, k, v;
      for (i = 0; i < localStorage.length; i++) {
        k = localStorage.key(i);
        if (!k || k.indexOf('sc-pos-') !== 0) continue;
        v = store.get(k, null);
        if (!v || !v.y || v.y < 500) continue;
        var pct = v.h > 0 ? Math.min(99, Math.round((v.y / v.h) * 100)) : 0;
        if (pct >= 98) continue;
        items.push({ slug: k.slice(7), at: v.at || 0, pct: pct, t: (v.t || '').trim() });
      }
      items.sort(function (a, b) { return b.at - a.at; });
      items = items.slice(0, 3);
      if (items.length) {
        document.getElementById('resume-row').innerHTML = items.map(function (o) {
          var d = o.pct ? String(o.pct).replace(/[0-9]/g, function (x) {
            return '٠١٢٣٤٥٦٧٨٩'[+x];
          }) + '٪' : 'متابعة';
          var lr = store.get('sc-last', null);
          var jump = (lr && lr.slug === o.slug && lr.ch) ? '#' + lr.ch : '';
          return '<a class="mini rmini" href="n/' + o.slug + '.html' + jump + '">' +
            '<img class="cover" src="covers/thumbs/' + o.slug + '-320.webp" alt="" ' +
            'loading="lazy" decoding="async" width="320" height="480">' +
            '<span>' + (o.t || o.slug) + '</span>' +
            '<i class="rbar"><b style="width:' + Math.max(4, o.pct) + '%"></b></i>' +
            '<em>' + d + '</em></a>';
        }).join('');
        rh.hidden = false;
      }
    } catch (e) {}
  }

  /* ---------------- إضافة للشاشة الرئيسية ---------------- */
  var instBtn = document.querySelector('[data-install]');
  var deferred = null;
  var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) ||
    window.navigator.standalone === true;
  var isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferred = e;
    if (instBtn && !standalone) instBtn.hidden = false;
  });
  if (instBtn && !standalone && isIOS) instBtn.hidden = false;
  if (instBtn) {
    instBtn.addEventListener('click', function () {
      if (deferred) {
        deferred.prompt();
        deferred.userChoice.then(function () { deferred = null; instBtn.hidden = true; });
      } else if (isIOS) {
        toast('من زرار المشاركة في سفاري: «إضافة إلى الشاشة الرئيسية»');
      } else {
        toast('من قائمة المتصفح اختار «تثبيت» أو «إضافة للشاشة الرئيسية»');
      }
    });
  }
  window.addEventListener('appinstalled', function () { if (instBtn) instBtn.hidden = true; });

  /* ---------------- قراءة من غير نت ---------------- */
  var offNote = document.getElementById('offline-note');
  var setOff = function () { if (offNote) offNote.hidden = navigator.onLine; };
  setOff();
  window.addEventListener('online', setOff);
  window.addEventListener('offline', setOff);

  /* ---------------- مشاركة / PDF ---------------- */
  var shareBtn = document.querySelector('[data-share]');
  if (shareBtn) shareBtn.addEventListener('click', function () {
    var st = shareBtn.getAttribute('data-sharetext');
    var data = { title: document.title,
      text: st || document.querySelector('meta[name="description"]').content,
      url: location.href };
    if (navigator.share) {
      navigator.share(data).catch(function () {});
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(location.href).then(function () { toast('اتنسخ لينك الرواية'); },
        function () { toast('انسخ اللينك من شريط العنوان'); });
    } else { toast('انسخ اللينك من شريط العنوان'); }
  });
  var printBtn = document.querySelector('[data-print]');
  if (printBtn) printBtn.addEventListener('click', function () {
    toast('اختار «حفظ كـ PDF» من نافذة الطباعة');
    setTimeout(function () { window.print(); }, 400);
  });

  /* ---------------- دخول ناعم للفصل ---------------- */
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href^="#ch"],a[href^="#lesson"],a[href="#toc"]') : null;
    if (!a) return;
    var el = document.getElementById(a.getAttribute('href').slice(1));
    if (!el || reduce) return;
    el.classList.remove('page-in');
    void el.offsetWidth;
    el.classList.add('page-in');
    setTimeout(function () { el.classList.remove('page-in'); }, 900);
  });

  /* ---------------- شريط التقدّم ---------------- */
  var bar = document.querySelector('.progress');
  if (bar) {
    var upd = function () {
      var el = document.documentElement;
      var max = el.scrollHeight - el.clientHeight;
      var y = window.pageYOffset || el.scrollTop || 0;
      bar.style.width = (max > 0 ? Math.min(100, (y / max) * 100) : 0) + '%';
    };
    upd();
    window.addEventListener('scroll', upd, { passive: true });
    window.addEventListener('resize', upd);
  }

  /* ---------------- اسمع الفصل ---------------- */
  var sayBtns = [].slice.call(document.querySelectorAll('[data-say]'));
  if (sayBtns.length) {
    var synth = window.speechSynthesis || null;
    var activeSay = null, sayVoice = null, sayAuto = false;
    var saySlug = slugFromPath() || location.pathname;
    var LAST_KEY = 'sc-listen-' + saySlug, VOICE_KEY = 'sc-voice', RATE_KEY = 'sc-rate';
    var RATES = [0.95, 1.15, 1.35];
    var RATE_TXT = { '0.95': '١×', '1.15': '١٫٢×', '1.35': '١٫٤×' };
    var RATE_SAY = { '0.95': 'عادي', '1.15': 'أسرع شوية', '1.35': 'أسرع' };
    var curRate = parseFloat(saved(RATE_KEY) || '0.95') || 0.95;
    if (RATES.indexOf(curRate) < 0) curRate = 0.95;
    var rateBtn = document.querySelector('[data-rate]');
    var paintRate = function () {
      if (!rateBtn) return;
      var k = String(curRate);
      rateBtn.textContent = RATE_TXT[k] || RATE_TXT['0.95'];
      rateBtn.setAttribute('aria-label', 'سرعة القراءة الصوتية: ' + (RATE_SAY[k] || 'عادي'));
      rateBtn.classList.toggle('on', curRate !== 0.95);
    };
    paintRate();
    if (rateBtn) {
      rateBtn.addEventListener('click', function () {
        var i = RATES.indexOf(curRate);
        curRate = RATES[(i + 1) % RATES.length];
        keep(RATE_KEY, String(curRate));
        paintRate();
        toast('سرعة الصوت: ' + (RATE_SAY[String(curRate)] || 'عادي'));
        if (activeSay) { var again = activeSay; stopSay(); startSay(again, true); }
      });
    }

    function saved(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
    function keep(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

    function pickVoice() {
      if (!synth || !synth.getVoices) return null;
      var vs = synth.getVoices() || [];
      var want = saved(VOICE_KEY);
      if (want) {
        for (var i = 0; i < vs.length; i++) if (vs[i].name === want) return vs[i];
      }
      for (var j = 0; j < vs.length; j++) {
        if (/^ar/i.test(vs[j].lang) || /arab/i.test(vs[j].name)) return vs[j];
      }
      return null;
    }
    sayVoice = pickVoice();
    if (synth && synth.addEventListener) {
      synth.addEventListener('voiceschanged', function () {
        if (!sayVoice) { sayVoice = pickVoice(); sayBtns.forEach(clearNote); }
      });
    }

    function note(btn, msg) {
      var n = btn.parentNode.querySelector('.say-note');
      if (!n) {
        n = document.createElement('span');
        n.className = 'say-note';
        btn.parentNode.appendChild(n);
      }
      n.textContent = msg;
      return n;
    }
    function clearNote(btn) {
      var n = btn.parentNode.querySelector('.say-note');
      if (n) n.remove();
    }
    function chapterText(btn) {
      var sec = document.getElementById(btn.getAttribute('data-say'));
      if (!sec) return '';
      return [].slice.call(sec.querySelectorAll('p'))
        .map(function (p) { return p.textContent; }).join(' ').replace(/\s+/g, ' ').trim();
    }
    function copyText(txt) {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(txt).then(function () { toast('اتنسخ نص الفصل'); },
          function () { toast('مش قادر أنسخ، اختار النص بيدك'); });
      } else { toast('مش قادر أنسخ، اختار النص بيدك'); }
    }
    var sayAllBtn = document.querySelector('[data-sayall]');
    function stopSay() {
      sayAuto = false;
      if (sayAllBtn) sayAllBtn.textContent = 'اسمع الرواية';
      try { if (synth) synth.cancel(); } catch (e) {}
      if (activeSay) {
        activeSay.classList.remove('on');
        activeSay.textContent = 'اسمع الفصل';
        activeSay = null;
      }
    }

    // الفصل اللي وقفت عنده
    var lastCh = saved(LAST_KEY);
    if (lastCh) {
      var back = sayBtns.filter(function (b) { return b.getAttribute('data-say') === lastCh; })[0];
      if (back) { back.textContent = 'كمّل من هنا'; back.classList.add('resume'); }
    }

    function nextSay(btn) {
      var idx = sayBtns.indexOf(btn);
      return (idx >= 0 && idx + 1 < sayBtns.length) ? sayBtns[idx + 1] : null;
    }
    function chapName(btn) {
      var sec = document.getElementById(btn.getAttribute('data-say'));
      var h = sec ? sec.querySelector('h2') : null;
      return h ? h.textContent.trim() : '';
    }
    function startSay(btn, auto) {
      var txt = chapterText(btn);
      if (!txt) return false;
      if (!synth || typeof SpeechSynthesisUtterance === 'undefined') {
        note(btn, 'القراءة الصوتية مش متاحة على المتصفح ده — ');
        copyText(txt);
        return false;
      }
      if (!sayVoice) sayVoice = pickVoice();
      if (!sayVoice) {
        var n = note(btn, 'الصوت العربي مش متاح على الجهاز — ');
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'say-copy';
        b.textContent = 'انسخ نص الفصل';
        b.addEventListener('click', function () { copyText(txt); });
        if (!n.querySelector('.say-copy')) n.appendChild(b);
        toast('الصوت العربي مش متاح على الجهاز');
        return false;
      }
      stopSay();
      sayAuto = (auto !== false);
      clearNote(btn);
      var u = new SpeechSynthesisUtterance(txt);
      u.lang = sayVoice.lang || 'ar-EG';
      try { u.voice = sayVoice; } catch (e) {}
      u.rate = curRate;
      u.onend = function () {
        if (!sayAuto) { stopSay(); return; }
        var nx = nextSay(btn);
        if (!nx) { stopSay(); toast('خلصت الرواية صوت ✦'); return; }
        stopSay();
        if (startSay(nx, true)) {
          var nm = chapName(nx);
          toast(nm ? 'كمّل: ' + nm : 'كمّل الفصل اللي بعده');
          try { nx.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) { nx.scrollIntoView(); }
        }
      };
      u.onerror = function () {
        stopSay();
        note(btn, 'الصوت العربي مش متاح على الجهاز — ');
      };
      activeSay = btn;
      btn.classList.add('on');
      btn.textContent = '■ إيقاف';
      if (sayAllBtn) sayAllBtn.textContent = '■ إيقاف';
      keep(VOICE_KEY, sayVoice.name);
      keep(LAST_KEY, btn.getAttribute('data-say'));
      try { synth.speak(u); return true; } catch (e) { stopSay(); return false; }
    }

    sayBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (activeSay === btn) { stopSay(); return; }
        sayAuto = true;
        startSay(btn);
      });
    });
    if (sayAllBtn) {
      sayAllBtn.addEventListener('click', function () {
        if (activeSay) { stopSay(); return; }
        var first = sayBtns[0];
        if (!first) return;
        if (startSay(first, true)) {
          toast('بيقرا من أول فصل ويكمّل لوحده');
          try { first.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); }
          catch (e) { first.scrollIntoView(); }
        }
      });
    }
    window.addEventListener('pagehide', stopSay);
  }

  /* ---------------- نزّل كل الروايات للقراءة بدون نت ---------------- */
  var offAll = document.querySelector('[data-offline-all]');
  if (offAll) {
    var offNote = document.getElementById('off-note');
    var offBar = document.getElementById('off-bar');
    var offSlugs = [];
    try { offSlugs = JSON.parse((document.getElementById('sc-novels') || {}).textContent || '[]') || []; } catch (e) { offSlugs = []; }
    var offState = store.get('sc-off-all', null);
    var arN = function (v) {
      return String(v).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
    };
    var paintOff = function (n, total, done) {
      if (done) {
        offAll.textContent = '✓ كل الروايات محفوظة (' + arN(total) + ')';
        offAll.classList.add('on');
        offAll.disabled = false;
        if (offNote) offNote.textContent = 'الروايات كلها بتتقرا من غير نت دلوقتي، حتى لو قفلت الموقع.';
        if (offBar) offBar.style.width = '100%';
        return;
      }
      offAll.textContent = '⏳ بحفظ… ' + arN(n) + ' / ' + arN(total);
      if (offNote) offNote.textContent = 'سيب الصفحة مفتوحة لحد ما يخلص.';
      if (offBar) offBar.style.width = (total ? (n / total) * 100 : 0) + '%';
    };
    if (offState && offState.total === offSlugs.length) {
      paintOff(offSlugs.length, offSlugs.length, true);
    }
    offAll.addEventListener('click', function () {
      if (offState && offState.total === offSlugs.length) {
        toast('الروايات كلها محفوظة أصلًا');
        return;
      }
      if (!('caches' in window) || !offSlugs.length) {
        toast('المتصفح ده مش بيدعم الحفظ بدون نت');
        return;
      }
      offAll.disabled = true;
      var cache = null, done = 0, total = offSlugs.length;
      paintOff(0, total, false);
      caches.open('sc-offline').then(function (c) {
        cache = c;
        var step = function () {
          if (done >= total) {
            store.set('sc-off-all', { total: total, at: Date.now() });
            offState = { total: total };
            paintOff(total, total, true);
            toast('خلصت — كل الروايات بتتقرا بدون نت');
            return;
          }
          var batch = offSlugs.slice(done, done + 3);
          var jobs = [];
          batch.forEach(function (sl) {
            jobs.push(new Request('n/' + sl + '.html', { cache: 'reload' }));
            jobs.push(new Request('covers/thumbs/' + sl + '-480.webp', { cache: 'reload' }));
          });
          Promise.all(jobs.map(function (r) {
            return fetch(r).then(function (res) {
              if (res && res.ok) return cache.put(r, res);
            }).catch(function () {});
          })).then(function () {
            done += batch.length;
            paintOff(done, total, false);
            setTimeout(step, 40);
          });
        };
        step();
      }).catch(function () {
        offAll.disabled = false;
        toast('مش قادر أحفظ دلوقتي — جرّب تاني');
      });
    });
  }

  /* ---------------- تحدي الفصول ---------------- */
  var chBox = document.getElementById('challenge');
  if (chBox) {
    chBox.hidden = false;   /* الظهور بيتحكم فيه كلاس .on (شفافية)، مش الخاصية hidden */
    var chSecs = [].slice.call(document.querySelectorAll('.chap[data-chapter]'));
    var chTotal = chSecs.length || parseInt(chBox.getAttribute('data-total'), 10) || 0;
    var chNow = document.getElementById('ch-now');
    var chTotalEl = document.getElementById('ch-total');
    var chFill = document.getElementById('ch-fill');
    var chCtx = document.getElementById('ch-ctx');
    var chDone = document.getElementById('ch-done');
    var chKey = 'sc-fin-' + (slugFromPath() || location.pathname);
    var chFinished = !!store.get(chKey, false);
    var chLast = -1;

    function arD(n) {
      return String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
    }
    if (chTotalEl) chTotalEl.textContent = arD(chTotal);

    function chDoneState(quiet) {
      chBox.classList.add('done');
      if (chCtx) chCtx.hidden = true;
      if (chDone) chDone.hidden = false;
      if (quiet) return;
      toast('خلّصت الرواية — إنجاز 🏅');
    }
    if (chFinished) chDoneState(true);

    function chPaint() {
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      if (y > 420) chBox.classList.add('on'); else chBox.classList.remove('on');
      if (chFinished || !chSecs.length) return;
      var mid = y + window.innerHeight * 0.42;
      var idx = 0;
      for (var i = 0; i < chSecs.length; i++) {
        if (chSecs[i].getBoundingClientRect().top + y <= mid) idx = i;
      }
      if (idx !== chLast) {
        chLast = idx;
        if (chNow) chNow.textContent = arD(idx + 1);
        if (chFill) chFill.style.width = (((idx + 1) / chTotal) * 100) + '%';
      }
      var endEl = document.querySelector('.word') || chSecs[chSecs.length - 1];
      if (endEl && endEl.getBoundingClientRect().top < window.innerHeight - 24) {
        chFinished = true;
        store.set(chKey, true);
        chDoneState(false);
        bump(here || chKey, 'reads');
      }
    }
    var chT = 0;
    window.addEventListener('scroll', function () {
      if (chT) return;
      chT = requestAnimationFrame(function () { chT = 0; chPaint(); });
    }, { passive: true });
    window.addEventListener('resize', chPaint);
    chPaint();
  }

  /* ---------------- الظهور عند التمرير ---------------- */
  var items = [].slice.call(document.querySelectorAll('.reveal'));
  if (items.length) {
    if (reduce || !('IntersectionObserver' in window)) {
      items.forEach(function (el) { el.classList.add('in'); });
    } else {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
        });
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.05 });
      items.forEach(function (el) { io.observe(el); });
      setTimeout(function () { items.forEach(function (el) { el.classList.add('in'); }); }, 2500);
    }
  }

  /* ---------------- زر الأعلى ---------------- */
  var top = document.querySelector('.totop');
  if (top) {
    var toggle = function () {
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      top.classList.toggle('on', y > 700);
    };
    toggle();
    window.addEventListener('scroll', toggle, { passive: true });
    top.addEventListener('click', function (e) {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
    });
  }

  /* ---------------- ترتيب + بحث + تصفية ---------------- */
  var q = document.getElementById('q');
  var sortbar = document.querySelector('.sortbar');
  var genresBox = document.querySelector('.genres');
  var cardsAll = [].slice.call(document.querySelectorAll('.shelf .card-wrap'));
  var empty = document.getElementById('nores');
  var state = { genre: 'all', text: '', sort: 'newest' };
  var norm = function (s) {
    return (s || '').replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/\s+/g, ' ').trim();
  };
  function applyFilter() {
    if (!cardsAll.length) return;
    var shown = 0;
    cardsAll.forEach(function (c) {
      var g = c.getAttribute('data-genre') || '';
      var s = c.getAttribute('data-slug') || '';
      var okGenre = state.genre === 'all' ? true :
        state.genre === '__fav' ? isFav(s) :
        state.genre === '__read' ? (c.getAttribute('data-read') || '') !== '' : g === state.genre;
      var hay = norm((c.getAttribute('data-title') || '') + ' ' + g + ' ' +
        (c.getAttribute('data-topics') || '') + ' ' + c.textContent);
      var okText = !state.text || hay.indexOf(state.text) > -1;
      var show = okGenre && okText;
      c.style.display = show ? '' : 'none';
      if (show) shown++;
    });
    if (empty) empty.hidden = shown > 0;
  }
  function applySort(mode) {
    if (!cardsAll.length) return;
    var arr = cardsAll.slice();
    if (mode === 'short' || mode === 'long') {
      arr.sort(function (a, b) {
        var ma = +a.getAttribute('data-min') || 0, mb = +b.getAttribute('data-min') || 0;
        if (ma !== mb) return mode === 'short' ? ma - mb : mb - ma;
        return (a.getAttribute('data-title') || '').localeCompare(b.getAttribute('data-title') || '', 'ar');
      });
    } else if (mode === 'alpha') {
      arr.sort(function (a, b) {
        return (a.getAttribute('data-title') || '').localeCompare(b.getAttribute('data-title') || '', 'ar');
      });
    } else {
      arr.sort(function (a, b) {
        var da = a.getAttribute('data-added') || '', db = b.getAttribute('data-added') || '';
        if (da !== db) return da < db ? -1 : 1;
        return (+a.getAttribute('data-order') || 0) - (+b.getAttribute('data-order') || 0);
      });
      if (mode === 'newest') arr.reverse();
    }
    arr.forEach(function (c, i) { c.style.order = i; });
  }
  if (sortbar) {
    sortbar.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('button[data-sort]') : null;
      if (!btn) return;
      [].forEach.call(sortbar.querySelectorAll('button'), function (b) { b.classList.toggle('on', b === btn); });
      state.sort = btn.getAttribute('data-sort');
      applySort(state.sort);
    });
  }
  if (genresBox) {
    genresBox.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('button[data-genre]') : null;
      if (!btn) return;
      [].forEach.call(genresBox.querySelectorAll('button'), function (b) { b.classList.toggle('on', b === btn); });
      state.genre = btn.getAttribute('data-genre');
      applyFilter();
    });
  }
  if (q) {
    q.addEventListener('input', function () { state.text = norm(q.value); applyFilter(); });
  }

  /* فلتر النوع من لينك: index.html?genre=... (جاي من صفحة الرواية) */
  (function () {
    var want = '';
    try { want = (new URLSearchParams(location.search)).get('genre') || ''; } catch (e) { want = ''; }
    if (!want || !cardsAll.length) return;
    state.genre = want;
    if (genresBox) {
      [].forEach.call(genresBox.querySelectorAll('button[data-genre]'), function (b) {
        b.classList.toggle('on', b.getAttribute('data-genre') === want);
      });
    }
    applyFilter();
    var shelf = document.getElementById('shelf');
    if (shelf) setTimeout(function () { try { shelf.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) {} }, 250);
  })();

  /* ---------------- على مزاجك: اقتراح من نفس نوع اللي في مفضلتك ---------------- */
  (function () {
    if (here) return;
    var shelf = document.getElementById('shelf');
    var anchorEl = document.getElementById('resume-home');
    if (!shelf || !anchorEl || !anchorEl.parentNode) return;
    var cards = [].slice.call(shelf.querySelectorAll('.card-wrap'));
    if (!cards.length) return;
    var favs = [];
    try { favs = JSON.parse(localStorage.getItem('sc-favs') || '[]') || []; } catch (e) { favs = []; }
    if (!favs.length) return;
    var count = {}, order = [];
    cards.forEach(function (c) {
      var s = c.getAttribute('data-slug'), g = c.getAttribute('data-genre');
      if (!g || favs.indexOf(s) < 0) return;
      if (!count[g]) { count[g] = 0; order.push(g); }
      count[g]++;
    });
    var best = null;
    order.forEach(function (g) { if (!best || count[g] > count[best]) best = g; });
    if (!best) return;
    var done = {};
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sc-fin-') === 0) done[k.slice(7)] = 1;
      }
    } catch (e2) {}
    var pick = null;
    cards.forEach(function (c) {
      if (pick) return;
      var s = c.getAttribute('data-slug');
      if (c.getAttribute('data-genre') !== best) return;
      if (favs.indexOf(s) > -1 || done[s]) return;
      pick = c;
    });
    if (!pick) return;
    var slug = pick.getAttribute('data-slug');
    var title = pick.getAttribute('data-title') || slug;
    var mins = pick.getAttribute('data-min');
    var arn = function (v) {
      return String(v).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
    };
    var sec = document.createElement('section');
    sec.className = 'latest resume-home';
    sec.id = 'taste-pick';
    var h = document.createElement('h2');
    h.textContent = 'على مزاجك';
    var row = document.createElement('div');
    row.className = 'latest-row';
    var a = document.createElement('a');
    a.className = 'mini rmini';
    a.href = 'n/' + slug + '.html';
    var img = document.createElement('img');
    img.className = 'cover';
    img.src = 'covers/thumbs/' + slug + '-320.webp';
    img.alt = '';
    img.setAttribute('loading', 'lazy');
    img.setAttribute('decoding', 'async');
    img.width = 320; img.height = 480;
    var sp = document.createElement('span');
    sp.textContent = title;
    var em = document.createElement('em');
    em.textContent = mins ? arn(mins) + ' د' : 'اقتراح';
    a.appendChild(img); a.appendChild(sp); a.appendChild(em);
    row.appendChild(a);
    sec.appendChild(h); sec.appendChild(row);
    anchorEl.parentNode.insertBefore(sec, anchorEl.nextSibling);
  })();

  /* ---------------- علامة القراءة على أغلفة الرف + فلتر «بدأتها» ---------------- */
  (function () {
    if (!cardsAll.length) return;
    var ar = function (v) {
      return String(v).replace(/[0-9]/g, function (x) { return '٠١٢٣٤٥٦٧٨٩'[+x]; });
    };
    var started = 0;
    var lastRead = store.get('sc-last', null);
    cardsAll.forEach(function (w) {
      var slug = w.getAttribute('data-slug');
      var cv = w.querySelector('.cover');
      if (!slug || !cv) return;
      // لو وقفت في نص الرواية، الكارت يوديك على الفصل اللي وقفت عنده مش على أولها
      var cardA = w.querySelector('.card');
      if (cardA && lastRead && lastRead.slug === slug && lastRead.ch) {
        cardA.setAttribute('href', 'n/' + slug + '.html#' + lastRead.ch);
      }
      var read = stats[slug] && stats[slug].reads;
      var pct = 0;
      var p = store.get('sc-pos-' + slug, null);
      if (p && p.h > 0 && p.y > 500) pct = Math.min(99, Math.round((p.y / p.h) * 100));
      if (read) {
        var m = document.createElement('em');
        m.className = 'cmark';
        m.setAttribute('aria-label', 'قريتها');
        cv.appendChild(m);
        w.setAttribute('data-read', 'done');
        started++;
      } else if (pct >= 4 && pct < 98) {
        var bar = document.createElement('span');
        bar.className = 'cprog';
        bar.setAttribute('role', 'img');
        bar.setAttribute('aria-label', 'قريت ' + ar(pct) + '٪');
        var fill = document.createElement('b');
        fill.style.width = pct + '%';
        bar.appendChild(fill);
        cv.appendChild(bar);
        w.setAttribute('data-read', 'started');
        started++;
      }
    });
    var readTab = document.querySelector('.genres [data-genre="__read"]');
    if (readTab && started) {
      readTab.hidden = false;
      readTab.innerHTML = 'بدأتها <i>' + ar(started) + '</i>';
    }
  })();

  /* ---------------- تصفية «على قد وقتك» بالنوع ---------------- */
  var tchips = document.querySelector('.tgenres');
  if (tchips) {
    var tcards = [].slice.call(document.querySelectorAll('.tshelf .card-wrap'));
    var tsecs = [].slice.call(document.querySelectorAll('.tsec'));
    var tnone = document.getElementById('tnone');
    tchips.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('button[data-tgenre]') : null;
      if (!b) return;
      var g = b.getAttribute('data-tgenre');
      [].forEach.call(tchips.querySelectorAll('button'), function (x) { x.classList.toggle('on', x === b); });
      var shown = 0;
      tcards.forEach(function (c) {
        var ok = g === 'all' || (c.getAttribute('data-genre') || '') === g;
        c.style.display = ok ? '' : 'none';
        if (ok) shown++;
      });
      tsecs.forEach(function (s) {
        var any = [].some.call(s.querySelectorAll('.card-wrap'), function (c) { return c.style.display !== 'none'; });
        s.hidden = !any;
      });
      if (tnone) tnone.hidden = shown > 0;
    });
  }

  /* ---------------- انسخ الاقتباس بجملته ونسبته ولينكه ---------------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-qcopy]') : null;
    if (!b) return;
    e.preventDefault();
    var fig = b.closest('.qcard');
    var q = fig ? fig.querySelector('.qtext') : null;
    var a = fig ? fig.querySelector('.qnovel') : null;
    var slug = b.getAttribute('data-qcopy');
    var here = location.origin + location.pathname;
    var inNovel = here.match(/^(.*\/n\/)[^\/]+\.html$/);
    var qurl = inNovel ? inNovel[1] + slug + '.html'
      : here.replace(/[^\/]*$/, '') + 'n/' + slug + '.html';
    var txt = (q ? q.textContent.trim() : '') +
      (a ? '\n— من رواية «' + a.textContent.trim() + '» لحمدي خالد' : '') +
      '\n' + qurl;
    if (navigator.clipboard) {
      navigator.clipboard.writeText(txt).then(function () { toast('اتنسخ الاقتباس مع اسم الرواية واللينك'); },
        function () { toast('مش قادر أنسخ، جرّب تاني'); });
    } else {
      toast('مش قادر أنسخ، جرّب تاني');
    }
  });

  /* ---------------- صوّر الاقتباس (صورة جاهزة للمشاركة) ---------------- */
  function quoteImage(txt, title, done) {
    var W = 1080, H = 1350;
    var c = document.createElement('canvas');
    c.width = W; c.height = H;
    var x = c.getContext('2d');
    x.fillStyle = '#0b0a09'; x.fillRect(0, 0, W, H);
    var g = x.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, 'rgba(201,164,76,.10)'); g.addColorStop(1, 'rgba(201,164,76,0)');
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.strokeStyle = 'rgba(201,164,76,.5)'; x.lineWidth = 3;
    x.strokeRect(56, 56, W - 112, H - 112);
    x.textAlign = 'center';
    try { x.direction = 'rtl'; } catch (e) {}
    var maxW = W - 240;
    var words = txt.split(/\s+/), lines = [], line = '';
    x.font = '400 56px "Amiri", serif';
    words.forEach(function (w) {
      var t = line ? line + ' ' + w : w;
      if (x.measureText(t).width > maxW && line) { lines.push(line); line = w; }
      else { line = t; }
    });
    if (line) lines.push(line);
    if (lines.length > 9) { lines = lines.slice(0, 9); lines[8] = lines[8] + '…'; }
    var lh = 96;
    var startY = H / 2 - ((lines.length - 1) * lh) / 2 - 40;
    x.fillStyle = '#f1e7d2';
    lines.forEach(function (l, i) { x.fillText(l, W / 2, startY + i * lh); });
    var afterY = startY + lines.length * lh + 40;
    x.font = '700 44px "Aref Ruqaa", serif';
    x.fillStyle = '#d8b25c';
    x.fillText('«' + title + '»', W / 2, afterY);
    x.font = '400 28px "Cairo", sans-serif';
    x.fillStyle = 'rgba(241,231,210,.55)';
    x.fillText('تأليف حمدي خالد · رواية الـ٧ فصول', W / 2, H - 150);
    x.font = '400 23px "Cairo", sans-serif';
    x.fillStyle = 'rgba(241,231,210,.30)';
    try { x.direction = 'ltr'; } catch (e) {}
    x.fillText('seemoova-source.github.io/seven-chapters', W / 2, H - 100);
    try { x.direction = 'rtl'; } catch (e) {}
    done(c);
  }
  function qimgSave(c, title) {
    c.toBlob(function (blob) {
      if (!blob) { toast('مش قادر أعمل الصورة، جرّب تاني'); return; }
      var name = 'quote-' + (title || 'novel').replace(/[\\/:*?"<>|\s]+/g, '-').slice(0, 40) + '.png';
      var file = null;
      try { file = new File([blob], name, { type: 'image/png' }); } catch (e) { file = null; }
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file], title: title }).catch(function () {});
        return;
      }
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
      toast('اتنزلت الصورة — ابعتها زي ما تحب');
    }, 'image/png');
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-qimg]') : null;
    if (!b) return;
    e.preventDefault();
    var fig = b.closest('.qcard');
    if (!fig) return;
    var q = fig.querySelector('.qtext');
    var a = fig.querySelector('.qnovel');
    var txt = q ? q.textContent.trim() : '';
    if (!txt) return;
    var title = a ? a.textContent.trim() : '';
    var run = function () { quoteImage(txt, title, function (c) { qimgSave(c, title); }); };
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(run); } else { run(); }
  });

  /* ---------------- احفظ الاقتباس في «اقتباساتي» ---------------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-qsave]') : null;
    if (!b) return;
    e.preventDefault();
    var fig = b.closest('.qcard');
    if (!fig) return;
    var q = fig.querySelector('.qtext');
    var a = fig.querySelector('.qnovel');
    var cp = fig.querySelector('[data-qcopy]');
    var slug = cp ? (cp.getAttribute('data-qcopy') || '') : '';
    var txt = q ? q.textContent.trim() : '';
    if (!txt) return;
    var list = [];
    try { list = JSON.parse(localStorage.getItem('sc-quotes') || '[]') || []; } catch (err) { list = []; }
    var key = (slug || 'x') + '|' + txt.slice(0, 60);
    if (list.some(function (x) { return x && x.k === key; })) {
      toast('الاقتباس ده محفوظ عندك بالفعل');
      return;
    }
    list.push({ s: slug, t: a ? a.textContent.trim() : '', c: '', ct: '', q: txt, k: key, at: Date.now() });
    try {
      localStorage.setItem('sc-quotes', JSON.stringify(list.slice(-200)));
      toast('اتحفظ في مكتبتي — هتلاقيه في «اقتباساتي»');
    } catch (err) { toast('مش قادر أحفظ — يمكن مساحة المتصفح مليانة'); }
  });

  /* ---------------- البحث في الاقتباسات ---------------- */
  var qq = document.getElementById('qq');
  var qgrid = document.getElementById('qgrid');
  if (qq && qgrid) {
    var qcards = [].slice.call(qgrid.querySelectorAll('.qcard'));
    var qstat = document.getElementById('qstat');
    var qnone = document.getElementById('qnone');
    var qnorm = function (t) {
      return (t || '').replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا')
        .replace(/[ىئ]/g, 'ي').replace(/ؤ/g, 'و').replace(/ة/g, 'ه')
        .replace(/\s+/g, ' ').trim().toLowerCase();
    };
    qq.addEventListener('input', function () {
      var t = qnorm(qq.value.trim()), n = 0;
      qcards.forEach(function (c) {
        var ok = !t || qnorm(c.textContent).indexOf(t) > -1;
        c.hidden = !ok;
        if (ok) n++;
      });
      if (qstat) qstat.textContent = arNum(n) + ' اقتباس';
      if (qnone) qnone.hidden = n > 0;
    });
  }

  /* ---------------- اقتراحات البحث الفوري ---------------- */
  var suggBox = document.getElementById('sugg');
  if (q && suggBox && cardsAll.length) {
    var sq = function (s) {
      return norm(s).replace(/(^|\s)ال(?=\S)/g, '$1');
    };
    var index = cardsAll.map(function (c) {
      var slug = c.getAttribute('data-slug') || '';
      var gEl = c.querySelector('.genre');
      return {
        slug: slug,
        title: (c.getAttribute('data-title') || '').trim(),
        genre: gEl ? gEl.textContent.trim() : '',
        nTitle: sq(c.getAttribute('data-title') || ''),
        nGenre: sq(gEl ? gEl.textContent : ''),
        topics: (c.getAttribute('data-topics') || '').split(' ').filter(Boolean)
      };
    });
    var active = -1;

    function closeSugg() {
      suggBox.hidden = true;
      suggBox.innerHTML = '';
      active = -1;
      q.setAttribute('aria-expanded', 'false');
    }

    function paintActive() {
      var links = [].slice.call(suggBox.querySelectorAll('a'));
      links.forEach(function (a, i) { a.classList.toggle('on', i === active); });
    }

    function openSugg() {
      var term = sq(q.value);
      if (term.length < 2) { closeSugg(); return; }
      var words = term.split(' ').filter(Boolean);
      var hits = [];
      index.forEach(function (o) {
        var hay = o.nTitle + ' ' + o.nGenre;
        var hayAll = hay + ' ' + o.topics.map(sq).join(' ');
        var all = words.every(function (w) { return hayAll.indexOf(w) > -1; });
        if (!all) return;
        var score = o.nTitle.indexOf(term) === 0 ? 0 : (o.nTitle.indexOf(term) > -1 ? 1 :
          (hay.indexOf(term) > -1 ? 2 : 3));
        var why = [];
        if (score > 2) {
          o.topics.forEach(function (t) {
            var nt = sq(t);
            if (words.some(function (w) { return nt.indexOf(w) > -1; })) why.push(t);
          });
        }
        hits.push({ o: o, score: score, why: why.slice(0, 3) });
      });
      hits.sort(function (a, b) { return a.score - b.score || a.o.nTitle.length - b.o.nTitle.length; });
      hits = hits.slice(0, 6);
      if (!hits.length) { closeSugg(); return; }
      suggBox.innerHTML = hits.map(function (h) {
        return '<li role="option"><a href="n/' + h.o.slug + '.html">' +
          '<img src="covers/thumbs/' + h.o.slug + '-320.webp" alt="" loading="lazy" decoding="async" width="320" height="480">' +
          '<span class="s-t">' + h.o.title + '</span>' +
          '<span class="s-g">' + h.o.genre +
          (h.why && h.why.length ? ' · فيه: ' + h.why.join('، ') : '') + '</span></a></li>';
      }).join('');
      suggBox.hidden = false;
      active = -1;
      q.setAttribute('aria-expanded', 'true');
    }

    q.addEventListener('input', openSugg);
    q.addEventListener('focus', function () { if (q.value.trim().length >= 2) openSugg(); });
    q.addEventListener('keydown', function (e) {
      var links = [].slice.call(suggBox.querySelectorAll('a'));
      if (e.key === 'Escape') { closeSugg(); q.blur(); return; }
      if (suggBox.hidden || !links.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        active = e.key === 'ArrowDown' ? (active + 1) % links.length : (active <= 0 ? links.length - 1 : active - 1);
        paintActive();
      } else if (e.key === 'Enter' && active > -1) {
        e.preventDefault();
        location.href = links[active].getAttribute('href');
      }
    });
    suggBox.addEventListener('click', function () { closeSugg(); });
    document.addEventListener('click', function (e) {
      if (suggBox.hidden) return;
      if (e.target === q || suggBox.contains(e.target)) return;
      closeSugg();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !suggBox.hidden) closeSugg();
    });
  }
  /* ?genre= من صفحة الأنواع */
  var gp = new URLSearchParams(location.search).get('genre');
  if (gp && genresBox) {
    var target = [].slice.call(genresBox.querySelectorAll('button')).filter(function (b) {
      return b.getAttribute('data-genre') === gp;
    })[0];
    if (target) target.click();
  }

  /* ---------------- فورم الاقتراح: واتساب + إيميل ---------------- */
  var form = document.getElementById('suggest-form');
  if (form) {
    /* ?report=1 — الصفحة دي كمان بتستقبل بلاغات الغلطات من جوه الفصل */
    var rp = new URLSearchParams(location.search);
    if (rp.get('report') === '1') {
      var kick = document.querySelector('.kicker');
      var h1 = document.querySelector('.page-title');
      var sub = document.querySelector('.page-sub');
      if (kick) kick.textContent = 'تصحيح';
      if (h1) h1.textContent = 'بلّغ عن غلطة';
      if (sub) sub.textContent = 'لو لقيت غلطة مطبعية أو جملة مش مظبوطة، ابعت مكانها وهنصلّحها. الرسالة بتروح للكاتب على واتساب.';
      var ta = document.getElementById('sg-idea');
      if (ta) {
        ta.value = 'غلطة في رواية ' + (rp.get('novel') || '') +
          '\nالفصل: ' + (rp.get('ch') || '') +
          '\nالنص: «' + (rp.get('q') || '') + '»' +
          '\nالغلطة: ';
        setTimeout(function () { ta.focus(); }, 300);
      }
      var lab = ta && ta.closest ? ta.closest('label') : null;
      if (lab && lab.firstChild && lab.firstChild.nodeType === 3) lab.firstChild.nodeValue = 'الغلطة';
      var sb = form.querySelector('button[type="submit"]');
      if (sb) sb.textContent = 'ابعت البلاغ على واتساب';
    }
    var WA_PHONE = '201003469020';
    var note = document.getElementById('form-note');
    var mailLink = document.getElementById('sg-mail');
    function buildText() {
      var name = (document.getElementById('sg-name').value || '').trim();
      var idea = (document.getElementById('sg-idea').value || '').trim();
      if (!idea) return null;
      var head = 'اقترح فكرة رواية' + (name ? ' — ' + name : '') + ':';
      return head + '\n' + idea;
    }
    function waUrl(text) {
      return 'https://wa.me/' + WA_PHONE + '?text=' + encodeURIComponent(text).replace(/%20/g, '+');
    }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var text = buildText();
      if (!text) {
        note.className = 'form-note err';
        note.textContent = 'اكتب فكرتك الأول.';
        document.getElementById('sg-idea').focus();
        return;
      }
      var url = waUrl(text);
      var a = document.createElement('a');
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      note.className = 'form-note ok';
      note.textContent = 'اتفتح واتساب والرسالة جاهزة — اضغط إرسال في المحادثة.';
    });
    var ideaEl = document.getElementById('sg-idea');
    var nameEl = document.getElementById('sg-name');
    var syncMail = function () {
      var text = buildText();
      if (mailLink && text) {
        mailLink.href = 'mailto:tonto45610@gmail.com?subject=' +
          encodeURIComponent('اقتراح فكرة رواية') + '&body=' + encodeURIComponent(text);
      }
    };
    if (ideaEl) ideaEl.addEventListener('input', syncMail);
    if (nameEl) nameEl.addEventListener('input', syncMail);
  }



  /* ---------------- كارت المشاركة ---------------- */
  var cardBtn = document.querySelector('[data-card]');
  var cardModal = document.getElementById('cardmodal');
  if (cardBtn && cardModal) {
    var cardImg = cardModal.querySelector('img');
    var openCard = function () {
      cardModal.hidden = false;
      document.body.style.overflow = 'hidden';
      var x = cardModal.querySelector('[data-card-close]');
      if (x) x.focus();
    };
    var closeCard = function () {
      cardModal.hidden = true;
      document.body.style.overflow = '';
      cardBtn.focus();
    };
    cardBtn.addEventListener('click', openCard);
    cardModal.addEventListener('click', function (e) {
      if (e.target === cardModal || e.target.hasAttribute('data-card-close')) closeCard();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !cardModal.hidden) closeCard();
    });
    var shareCard = cardModal.querySelector('[data-card-share]');
    if (shareCard) shareCard.addEventListener('click', function () {
      var url = cardImg ? cardImg.src : location.href;
      var title = document.title;
      var go = function () {
        if (navigator.share) {
          navigator.share({ title: title, url: location.href }).catch(function () {});
        } else if (navigator.clipboard) {
          navigator.clipboard.writeText(location.href).then(function () { toast('اتنسخ لينك الرواية'); },
            function () { toast('انسخ اللينك من شريط العنوان'); });
        } else { toast('انسخ اللينك من شريط العنوان'); }
      };
      if (navigator.canShare && window.fetch && window.File) {
        fetch(url).then(function (r) { return r.blob(); }).then(function (b) {
          var f = new File([b], 'card.jpg', { type: b.type || 'image/jpeg' });
          if (navigator.canShare({ files: [f] })) {
            return navigator.share({ files: [f], title: title, text: title }).catch(function () {});
          }
          go();
        }).catch(go);
      } else { go(); }
    });
  }

  /* ---------------- كروت الاقتباسات ---------------- */
  var qBtns = document.querySelectorAll('[data-qcard]');
  if (qBtns.length && cardModal) {
    var mImg = cardModal.querySelector('img');
    var mDl = cardModal.querySelector('[data-card-dl]');
    var mWa = cardModal.querySelector('[data-card-wa]');
    Array.prototype.forEach.call(qBtns, function (b) {
      b.addEventListener('click', function () {
        var slug = b.getAttribute('data-qcard');
        var title = b.getAttribute('data-qtitle') || document.title;
        var url = 'assets/share/' + slug + '.jpg';
        if (mImg) { mImg.src = url; mImg.alt = 'كارت مشاركة رواية ' + title; }
        if (mDl) { mDl.href = url; mDl.setAttribute('download', slug + '-card.jpg'); }
        if (mWa) {
          mWa.href = 'https://wa.me/?text=' + encodeURIComponent(title + ' — رواية قصيرة لـحمدي خالد\n' + location.origin + location.pathname.replace(/quotes\.html$/, '') + 'n/' + slug + '.html');
        }
        cardModal.hidden = false;
        document.body.style.overflow = 'hidden';
        var x = cardModal.querySelector('[data-card-close]');
        if (x) x.focus();
      });
    });
  }


  /* ---------------- اللي فاتك من آخر زيارة ---------------- */
  (function () {
    var box = document.getElementById('nt-seen');
    if (!box) return;
    var KEY = 'sc-visit';
    var prev = 0;
    try { prev = parseInt(localStorage.getItem(KEY) || '0', 10) || 0; } catch (e) { prev = 0; }
    try { localStorage.setItem(KEY, String(Date.now())); } catch (e2) {}
    if (!prev) return;
    var fresh = [].slice.call(document.querySelectorAll('.card-wrap')).filter(function (c) {
      var a = c.getAttribute('data-added');
      if (!a) return false;
      var t = Date.parse(a);
      return t && t > prev;
    });
    if (!fresh.length) return;
    var arn = function (v) {
      return String(v).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
    };
    var cnt = document.getElementById('nt-count');
    var lst = document.getElementById('nt-list');
    if (cnt) {
      var nf = fresh.length;
      var word = nf === 1 ? 'رواية واحدة' : nf === 2 ? 'روايتين' : (nf >= 3 && nf <= 10) ? 'روايات' : 'رواية';
      cnt.textContent = nf === 1 || nf === 2 ? word : arn(nf) + ' ' + word;
    }
    if (lst) {
      lst.innerHTML = '';
      fresh.slice(0, 3).forEach(function (c, i) {
        var s = c.getAttribute('data-slug') || '';
        var t = c.getAttribute('data-title') || s;
        if (i) lst.appendChild(document.createTextNode(' · '));
        var a = document.createElement('a');
        a.href = 'n/' + s + '.html';
        a.textContent = t;
        lst.appendChild(a);
      });
    }
    box.hidden = false;
  })();

  /* ---------------- اقتباس النهارده ---------------- */
  (function () {
    var dqCard = document.getElementById('dq-card');
    if (!dqCard) return;
    var pick = function (pool) {
      var favs = [];
      try { favs = JSON.parse(localStorage.getItem('sc-favs') || '[]') || []; } catch (e) { favs = []; }
      var rest = pool.filter(function (x) { return favs.indexOf(x.s) < 0; });
      if (!rest.length) rest = pool;
      if (!rest.length) return;
      var dd = new Date();
      var seed = dd.getFullYear() * 372 + (dd.getMonth() + 1) * 31 + dd.getDate();
      var p = rest[seed % rest.length];
      document.getElementById('dq-text').textContent = p.q;
      document.getElementById('dq-title').textContent = p.t;
      document.getElementById('dq-link').setAttribute('href', 'n/' + p.s + '.html');
      document.getElementById('dq-copy').setAttribute('data-qcopy', p.s);
      dqCard.hidden = false;
    };
    if (window.fetch) {
      fetch('assets/dq.json', { credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (pool) { if (pool && pool.length) pick(pool); })
        .catch(function () {});
    }
  })();

  /* ---------------- صوّر الاقتباس (صورة جاهزة للمشاركة) ---------------- */
  function quoteImage(txt, title, done) {
    var W = 1080, H = 1350;
    var c = document.createElement('canvas');
    c.width = W; c.height = H;
    var x = c.getContext('2d');
    x.fillStyle = '#0b0a09'; x.fillRect(0, 0, W, H);
    var g = x.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, 'rgba(201,164,76,.10)'); g.addColorStop(1, 'rgba(201,164,76,0)');
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.strokeStyle = 'rgba(201,164,76,.5)'; x.lineWidth = 3;
    x.strokeRect(56, 56, W - 112, H - 112);
    x.textAlign = 'center';
    try { x.direction = 'rtl'; } catch (e) {}
    var maxW = W - 240;
    var words = txt.split(/\s+/), lines = [], line = '';
    x.font = '400 56px "Amiri", serif';
    words.forEach(function (w) {
      var t = line ? line + ' ' + w : w;
      if (x.measureText(t).width > maxW && line) { lines.push(line); line = w; }
      else { line = t; }
    });
    if (line) lines.push(line);
    if (lines.length > 9) { lines = lines.slice(0, 9); lines[8] = lines[8] + '…'; }
    var lh = 96;
    var startY = H / 2 - ((lines.length - 1) * lh) / 2 - 40;
    x.fillStyle = '#f1e7d2';
    lines.forEach(function (l, i) { x.fillText(l, W / 2, startY + i * lh); });
    var afterY = startY + lines.length * lh + 40;
    x.font = '700 44px "Aref Ruqaa", serif';
    x.fillStyle = '#d8b25c';
    x.fillText('«' + title + '»', W / 2, afterY);
    x.font = '400 28px "Cairo", sans-serif';
    x.fillStyle = 'rgba(241,231,210,.55)';
    x.fillText('تأليف حمدي خالد · رواية الـ٧ فصول', W / 2, H - 150);
    x.font = '400 23px "Cairo", sans-serif';
    x.fillStyle = 'rgba(241,231,210,.30)';
    try { x.direction = 'ltr'; } catch (e) {}
    x.fillText('seemoova-source.github.io/seven-chapters', W / 2, H - 100);
    try { x.direction = 'rtl'; } catch (e) {}
    done(c);
  }
  function qimgSave(c, title) {
    c.toBlob(function (blob) {
      if (!blob) { toast('مش قادر أعمل الصورة، جرّب تاني'); return; }
      var name = 'quote-' + (title || 'novel').replace(/[\\/:*?"<>|\s]+/g, '-').slice(0, 40) + '.png';
      var file = null;
      try { file = new File([blob], name, { type: 'image/png' }); } catch (e) { file = null; }
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file], title: title }).catch(function () {});
        return;
      }
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
      toast('اتنزلت الصورة — ابعتها زي ما تحب');
    }, 'image/png');
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-qimg]') : null;
    if (!b) return;
    e.preventDefault();
    var fig = b.closest('.qcard');
    if (!fig) return;
    var q = fig.querySelector('.qtext');
    var a = fig.querySelector('.qnovel');
    var txt = q ? q.textContent.trim() : '';
    if (!txt) return;
    var title = a ? a.textContent.trim() : '';
    var run = function () { quoteImage(txt, title, function (c) { qimgSave(c, title); }); };
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(run); } else { run(); }
  });

  /* ---------------- احفظ الاقتباس في «اقتباساتي» ---------------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-qsave]') : null;
    if (!b) return;
    e.preventDefault();
    var fig = b.closest('.qcard');
    if (!fig) return;
    var q = fig.querySelector('.qtext');
    var a = fig.querySelector('.qnovel');
    var cp = fig.querySelector('[data-qcopy]');
    var slug = cp ? (cp.getAttribute('data-qcopy') || '') : '';
    var txt = q ? q.textContent.trim() : '';
    if (!txt) return;
    var list = [];
    try { list = JSON.parse(localStorage.getItem('sc-quotes') || '[]') || []; } catch (err) { list = []; }
    var key = (slug || 'x') + '|' + txt.slice(0, 60);
    if (list.some(function (x) { return x && x.k === key; })) {
      toast('الاقتباس ده محفوظ عندك بالفعل');
      return;
    }
    list.push({ s: slug, t: a ? a.textContent.trim() : '', c: '', ct: '', q: txt, k: key, at: Date.now() });
    try {
      localStorage.setItem('sc-quotes', JSON.stringify(list.slice(-200)));
      toast('اتحفظ في مكتبتي — هتلاقيه في «اقتباساتي»');
    } catch (err) { toast('مش قادر أحفظ — يمكن مساحة المتصفح مليانة'); }
  });

  /* ---------------- البحث في الاقتباسات ---------------- */
  var qq = document.getElementById('qq');
  var qgrid = document.getElementById('qgrid');
  if (qq && qgrid) {
    var qcards = [].slice.call(qgrid.querySelectorAll('.qcard'));
    var qstat = document.getElementById('qstat');
    var qnone = document.getElementById('qnone');
    var qnorm = function (t) {
      return (t || '').replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا')
        .replace(/[ىئ]/g, 'ي').replace(/ؤ/g, 'و').replace(/ة/g, 'ه')
        .replace(/\s+/g, ' ').trim().toLowerCase();
    };
    qq.addEventListener('input', function () {
      var t = qnorm(qq.value.trim()), n = 0;
      qcards.forEach(function (c) {
        var ok = !t || qnorm(c.textContent).indexOf(t) > -1;
        c.hidden = !ok;
        if (ok) n++;
      });
      if (qstat) qstat.textContent = arNum(n) + ' اقتباس';
      if (qnone) qnone.hidden = n > 0;
    });
  }

  /* ---------------- اقتراحات البحث الفوري ---------------- */
  var suggBox = document.getElementById('sugg');
  if (q && suggBox && cardsAll.length) {
    var sq = function (s) {
      return norm(s).replace(/(^|\s)ال(?=\S)/g, '$1');
    };
    var index = cardsAll.map(function (c) {
      var slug = c.getAttribute('data-slug') || '';
      var gEl = c.querySelector('.genre');
      return {
        slug: slug,
        title: (c.getAttribute('data-title') || '').trim(),
        genre: gEl ? gEl.textContent.trim() : '',
        nTitle: sq(c.getAttribute('data-title') || ''),
        nGenre: sq(gEl ? gEl.textContent : ''),
        topics: (c.getAttribute('data-topics') || '').split(' ').filter(Boolean)
      };
    });
    var active = -1;

    function closeSugg() {
      suggBox.hidden = true;
      suggBox.innerHTML = '';
      active = -1;
      q.setAttribute('aria-expanded', 'false');
    }

    function paintActive() {
      var links = [].slice.call(suggBox.querySelectorAll('a'));
      links.forEach(function (a, i) { a.classList.toggle('on', i === active); });
    }

    function openSugg() {
      var term = sq(q.value);
      if (term.length < 2) { closeSugg(); return; }
      var words = term.split(' ').filter(Boolean);
      var hits = [];
      index.forEach(function (o) {
        var hay = o.nTitle + ' ' + o.nGenre;
        var hayAll = hay + ' ' + o.topics.map(sq).join(' ');
        var all = words.every(function (w) { return hayAll.indexOf(w) > -1; });
        if (!all) return;
        var score = o.nTitle.indexOf(term) === 0 ? 0 : (o.nTitle.indexOf(term) > -1 ? 1 :
          (hay.indexOf(term) > -1 ? 2 : 3));
        var why = [];
        if (score > 2) {
          o.topics.forEach(function (t) {
            var nt = sq(t);
            if (words.some(function (w) { return nt.indexOf(w) > -1; })) why.push(t);
          });
        }
        hits.push({ o: o, score: score, why: why.slice(0, 3) });
      });
      hits.sort(function (a, b) { return a.score - b.score || a.o.nTitle.length - b.o.nTitle.length; });
      hits = hits.slice(0, 6);
      if (!hits.length) { closeSugg(); return; }
      suggBox.innerHTML = hits.map(function (h) {
        return '<li role="option"><a href="n/' + h.o.slug + '.html">' +
          '<img src="covers/thumbs/' + h.o.slug + '-320.webp" alt="" loading="lazy" decoding="async" width="320" height="480">' +
          '<span class="s-t">' + h.o.title + '</span>' +
          '<span class="s-g">' + h.o.genre +
          (h.why && h.why.length ? ' · فيه: ' + h.why.join('، ') : '') + '</span></a></li>';
      }).join('');
      suggBox.hidden = false;
      active = -1;
      q.setAttribute('aria-expanded', 'true');
    }

    q.addEventListener('input', openSugg);
    q.addEventListener('focus', function () { if (q.value.trim().length >= 2) openSugg(); });
    q.addEventListener('keydown', function (e) {
      var links = [].slice.call(suggBox.querySelectorAll('a'));
      if (e.key === 'Escape') { closeSugg(); q.blur(); return; }
      if (suggBox.hidden || !links.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        active = e.key === 'ArrowDown' ? (active + 1) % links.length : (active <= 0 ? links.length - 1 : active - 1);
        paintActive();
      } else if (e.key === 'Enter' && active > -1) {
        e.preventDefault();
        location.href = links[active].getAttribute('href');
      }
    });
    suggBox.addEventListener('click', function () { closeSugg(); });
    document.addEventListener('click', function (e) {
      if (suggBox.hidden) return;
      if (e.target === q || suggBox.contains(e.target)) return;
      closeSugg();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !suggBox.hidden) closeSugg();
    });
  }
  /* ?genre= من صفحة الأنواع */
  var gp = new URLSearchParams(location.search).get('genre');
  if (gp && genresBox) {
    var target = [].slice.call(genresBox.querySelectorAll('button')).filter(function (b) {
      return b.getAttribute('data-genre') === gp;
    })[0];
    if (target) target.click();
  }

  /* ---------------- فورم الاقتراح: واتساب + إيميل ---------------- */
  var form = document.getElementById('suggest-form');
  if (form) {
    /* ?report=1 — الصفحة دي كمان بتستقبل بلاغات الغلطات من جوه الفصل */
    var rp = new URLSearchParams(location.search);
    if (rp.get('report') === '1') {
      var kick = document.querySelector('.kicker');
      var h1 = document.querySelector('.page-title');
      var sub = document.querySelector('.page-sub');
      if (kick) kick.textContent = 'تصحيح';
      if (h1) h1.textContent = 'بلّغ عن غلطة';
      if (sub) sub.textContent = 'لو لقيت غلطة مطبعية أو جملة مش مظبوطة، ابعت مكانها وهنصلّحها. الرسالة بتروح للكاتب على واتساب.';
      var ta = document.getElementById('sg-idea');
      if (ta) {
        ta.value = 'غلطة في رواية ' + (rp.get('novel') || '') +
          '\nالفصل: ' + (rp.get('ch') || '') +
          '\nالنص: «' + (rp.get('q') || '') + '»' +
          '\nالغلطة: ';
        setTimeout(function () { ta.focus(); }, 300);
      }
      var lab = ta && ta.closest ? ta.closest('label') : null;
      if (lab && lab.firstChild && lab.firstChild.nodeType === 3) lab.firstChild.nodeValue = 'الغلطة';
      var sb = form.querySelector('button[type="submit"]');
      if (sb) sb.textContent = 'ابعت البلاغ على واتساب';
    }
    var WA_PHONE = '201003469020';
    var note = document.getElementById('form-note');
    var mailLink = document.getElementById('sg-mail');
    function buildText() {
      var name = (document.getElementById('sg-name').value || '').trim();
      var idea = (document.getElementById('sg-idea').value || '').trim();
      if (!idea) return null;
      var head = 'اقترح فكرة رواية' + (name ? ' — ' + name : '') + ':';
      return head + '\n' + idea;
    }
    function waUrl(text) {
      return 'https://wa.me/' + WA_PHONE + '?text=' + encodeURIComponent(text).replace(/%20/g, '+');
    }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var text = buildText();
      if (!text) {
        note.className = 'form-note err';
        note.textContent = 'اكتب فكرتك الأول.';
        document.getElementById('sg-idea').focus();
        return;
      }
      var url = waUrl(text);
      var a = document.createElement('a');
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      note.className = 'form-note ok';
      note.textContent = 'اتفتح واتساب والرسالة جاهزة — اضغط إرسال في المحادثة.';
    });
    var ideaEl = document.getElementById('sg-idea');
    var nameEl = document.getElementById('sg-name');
    var syncMail = function () {
      var text = buildText();
      if (mailLink && text) {
        mailLink.href = 'mailto:tonto45610@gmail.com?subject=' +
          encodeURIComponent('اقتراح فكرة رواية') + '&body=' + encodeURIComponent(text);
      }
    };
    if (ideaEl) ideaEl.addEventListener('input', syncMail);
    if (nameEl) nameEl.addEventListener('input', syncMail);
  }



  /* ---------------- كارت المشاركة ---------------- */
  var cardBtn = document.querySelector('[data-card]');
  var cardModal = document.getElementById('cardmodal');
  if (cardBtn && cardModal) {
    var cardImg = cardModal.querySelector('img');
    var openCard = function () {
      cardModal.hidden = false;
      document.body.style.overflow = 'hidden';
      var x = cardModal.querySelector('[data-card-close]');
      if (x) x.focus();
    };
    var closeCard = function () {
      cardModal.hidden = true;
      document.body.style.overflow = '';
      cardBtn.focus();
    };
    cardBtn.addEventListener('click', openCard);
    cardModal.addEventListener('click', function (e) {
      if (e.target === cardModal || e.target.hasAttribute('data-card-close')) closeCard();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !cardModal.hidden) closeCard();
    });
    var shareCard = cardModal.querySelector('[data-card-share]');
    if (shareCard) shareCard.addEventListener('click', function () {
      var url = cardImg ? cardImg.src : location.href;
      var title = document.title;
      var go = function () {
        if (navigator.share) {
          navigator.share({ title: title, url: location.href }).catch(function () {});
        } else if (navigator.clipboard) {
          navigator.clipboard.writeText(location.href).then(function () { toast('اتنسخ لينك الرواية'); },
            function () { toast('انسخ اللينك من شريط العنوان'); });
        } else { toast('انسخ اللينك من شريط العنوان'); }
      };
      if (navigator.canShare && window.fetch && window.File) {
        fetch(url).then(function (r) { return r.blob(); }).then(function (b) {
          var f = new File([b], 'card.jpg', { type: b.type || 'image/jpeg' });
          if (navigator.canShare({ files: [f] })) {
            return navigator.share({ files: [f], title: title, text: title }).catch(function () {});
          }
          go();
        }).catch(go);
      } else { go(); }
    });
  }

  /* ---------------- كروت الاقتباسات ---------------- */
  var qBtns = document.querySelectorAll('[data-qcard]');
  if (qBtns.length && cardModal) {
    var mImg = cardModal.querySelector('img');
    var mDl = cardModal.querySelector('[data-card-dl]');
    var mWa = cardModal.querySelector('[data-card-wa]');
    Array.prototype.forEach.call(qBtns, function (b) {
      b.addEventListener('click', function () {
        var slug = b.getAttribute('data-qcard');
        var title = b.getAttribute('data-qtitle') || document.title;
        var url = 'assets/share/' + slug + '.jpg';
        if (mImg) { mImg.src = url; mImg.alt = 'كارت مشاركة رواية ' + title; }
        if (mDl) { mDl.href = url; mDl.setAttribute('download', slug + '-card.jpg'); }
        if (mWa) {
          mWa.href = 'https://wa.me/?text=' + encodeURIComponent(title + ' — رواية قصيرة لـحمدي خالد\n' + location.origin + location.pathname.replace(/quotes\.html$/, '') + 'n/' + slug + '.html');
        }
        cardModal.hidden = false;
        document.body.style.overflow = 'hidden';
        var x = cardModal.querySelector('[data-card-close]');
        if (x) x.focus();
      });
    });
  }


  /* ---------------- اقتباس النهارده ---------------- */
  var dqData = document.getElementById('dq-data'), dqCard = document.getElementById('dq-card');
  if (dqData && dqCard) {
    var dqPool = [];
    try { dqPool = JSON.parse(dqData.textContent) || []; } catch (e) { dqPool = []; }
    var dqFavs = [];
    try { dqFavs = JSON.parse(localStorage.getItem('sc-favs') || '[]') || []; } catch (e) { dqFavs = []; }
    var dqRest = dqPool.filter(function (x) { return dqFavs.indexOf(x.s) < 0; });
    if (!dqRest.length) dqRest = dqPool;
    if (dqRest.length) {
      var dd = new Date();
      var dqSeed = dd.getFullYear() * 372 + (dd.getMonth() + 1) * 31 + dd.getDate();
      var dqPick = dqRest[dqSeed % dqRest.length];
      document.getElementById('dq-text').textContent = dqPick.q;
      document.getElementById('dq-title').textContent = dqPick.t;
      document.getElementById('dq-link').setAttribute('href', 'n/' + dqPick.s + '.html');
      document.getElementById('dq-copy').setAttribute('data-qcopy', dqPick.s);
      dqCard.hidden = false;
    }
  }

  /* ---------------- شارك إنك خلّصت الرواية ---------------- */
  [].forEach.call(document.querySelectorAll('[data-nshare]'), function (btn) {
    btn.addEventListener('click', function () {
      var t = (document.querySelector('.n-title') || {}).textContent || document.title.split('—')[0].trim();
      var url = location.origin + location.pathname;
      var txt = 'خلصت رواية «' + t.replace(/[«»]/g, '').trim() + '» لحمدي خالد. ' + url;
      if (navigator.share) {
        navigator.share({ title: t.trim(), text: txt, url: url }).catch(function () {});
        return;
      }
      if (navigator.clipboard) {
        navigator.clipboard.writeText(txt).then(function () {
          toast('اتنسخ — ابعته لأي حد');
        }, function () { toast('مش قادر أنسخ، جرّب تاني'); });
      } else { toast('مش قادر أنسخ، جرّب تاني'); }
    });
  });

  /* ---------------- تنقّل بالكيبورد بين الفصول (كمبيوتر) ---------------- */
  (function () {
    var chaps = [].slice.call(document.querySelectorAll('section.chap'));
    if (chaps.length < 2) return;
    var hinted = false;
    try { hinted = localStorage.getItem('sc-kbhint') === '1'; } catch (e) {}
    document.addEventListener('keydown', function (e) {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      var t = e.target;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
      if (document.querySelector('.cardmodal:not([hidden])')) return;
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      var y = window.pageYOffset || document.documentElement.scrollTop || 0;
      var cur = 0;
      for (var i = 0; i < chaps.length; i++) {
        if (chaps[i].getBoundingClientRect().top + y - 140 <= y) cur = i;
      }
      var next = e.key === 'ArrowLeft' ? cur + 1 : cur - 1;
      if (next < 0 || next >= chaps.length) return;
      e.preventDefault();
      try { chaps[next].scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      catch (err) { chaps[next].scrollIntoView(); }
      if (!hinted) {
        hinted = true;
        try { localStorage.setItem('sc-kbhint', '1'); } catch (e2) {}
        toast('← الفصل اللي بعده · → الفصل اللي قبله');
      }
    });
  })();

  /* ---------------- رواية عشوائية ---------------- */
  var rndBtn = document.getElementById('random-btn');
  if (rndBtn) rndBtn.addEventListener('click', function () {
    var cards = [].slice.call(document.querySelectorAll('.shelf a.card[href^="n/"]'));
    if (!cards.length) return;
    var fresh = cards.filter(function (a) {
      var slug = a.getAttribute('href').replace(/^n\//, '').replace(/\.html$/, '');
      return !(stats[slug] && stats[slug].reads);
    });
    var pool = fresh.length ? fresh : cards;
    var pick = pool[Math.floor(Math.random() * pool.length)];
    rndBtn.classList.add('spin');
    setTimeout(function () { location.href = pick.getAttribute('href'); }, 220);
  });

  /* ---------------- رواية عشوائية من الهيدر (كل الصفحات) ---------------- */
  var rndBtns = [].slice.call(document.querySelectorAll('[data-random]'));
  if (rndBtns.length) {
    var slugList = [];
    try { slugList = JSON.parse(document.getElementById('sc-novels').textContent); } catch (e) {}
    if (slugList.length) {
      rndBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
          var prefix = btn.getAttribute('data-prefix') || '';
          var slug = slugList[Math.floor(Math.random() * slugList.length)];
          btn.classList.add('spin');
          setTimeout(function () { location.href = prefix + 'n/' + slug + '.html'; }, 200);
        });
      });
    }
  }

  /* ---------------- الافتتاحية السينمائية ---------------- */
  var intro = document.getElementById('intro');
  if (intro) {
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var seen = false;
    try { seen = !!sessionStorage.getItem('sc-intro'); } catch (e) {}
    if (!reduce && !seen) {
      try { sessionStorage.setItem('sc-intro', '1'); } catch (e) {}
      intro.hidden = false;
      document.documentElement.classList.add('intro-lock');
      var closeIntro = function () {
        intro.classList.add('out');
        document.documentElement.classList.remove('intro-lock');
        setTimeout(function () { intro.hidden = true; }, 620);
      };
      var t1 = setTimeout(closeIntro, 2300);
      var skip = function () { clearTimeout(t1); closeIntro(); };
      intro.addEventListener('click', skip);
      document.addEventListener('keydown', skip, { once: true });
    }
  }

  /* ---------------- PWA ---------------- */
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register((location.pathname.indexOf('/n/') > -1 ? '../' : '') + 'sw.js')
        .catch(function () {});
    });
  }
})();

/* ---------------- زر التثبيت على الشاشة (PWA) ---------------- */
(function () {
  'use strict';
  if (window.__scInstallLoaded) return;
  window.__scInstallLoaded = true;

  var standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  var mobile = (window.matchMedia && window.matchMedia('(pointer:coarse)').matches && Math.min(screen.width, screen.height) < 900) || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  var iOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var onChapter = /\/n\//.test(location.pathname);
  var deferred = null;
  window.__scPwa = { standalone: standalone, mobile: mobile, iOS: iOS, shown: false, deferred: false };

  var HIDE_KEY = 'sc-install-hide';
  function hiddenRecently() {
    try {
      var t = JSON.parse(localStorage.getItem(HIDE_KEY) || '0');
      return t && (Date.now() - t) < 1000 * 60 * 60 * 24 * 30;
    } catch (e) { return false; }
  }

  var wrap = null, btn = null, hint = null, xb = null;

  function build() {
    if (wrap || !document.body) return;
    var css = document.createElement('style');
    css.id = 'sc-install-style';
    css.textContent =
      '.sc-install{position:fixed;left:50%;transform:translateX(-50%);bottom:14px;z-index:9998;display:flex;align-items:center;gap:7px;direction:rtl}' +
      '.sc-install[hidden]{display:none}' +
      '#scInstallBtn{padding:11px 20px;white-space:nowrap;border:1px solid #c9a44c;border-radius:999px;background:linear-gradient(180deg,#221c10,#100d08);color:#f3e2b4;font:600 13.5px/1.2 "Segoe UI","Noto Naskh Arabic",Tahoma,sans-serif;box-shadow:0 8px 22px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,232,161,.14);cursor:pointer}' +
      '#scInstallBtn:hover,#scInstallBtn:focus-visible{background:linear-gradient(180deg,#2e2515,#171208);outline:2px solid #e6c976;outline-offset:3px}' +
      '#scInstallX{width:26px;height:26px;border-radius:50%;border:1px solid rgba(201,164,76,.5);background:#100d08;color:#e8d6a8;font:15px/1 system-ui;padding:0;cursor:pointer}' +
      '.sc-install-hint{position:absolute;bottom:calc(100% + 8px);right:0;width:max-content;max-width:78vw;padding:9px 13px;border:1px solid rgba(201,164,76,.4);border-radius:12px;background:#100d08;color:#e8d6a8;font:12.5px/1.8 "Segoe UI",Tahoma,sans-serif;text-align:center}' +
      '.sc-install-hint[hidden]{display:none}';
    (document.head || document.documentElement).appendChild(css);

    wrap = document.createElement('div');
    wrap.className = 'sc-install';
    wrap.id = 'scInstall';
    wrap.hidden = true;
    wrap.innerHTML = '<button type="button" id="scInstallBtn">⤓ ثبّت الرواية على شاشتك</button>' +
      '<button type="button" id="scInstallX" aria-label="إخفاء">×</button>' +
      '<div class="sc-install-hint" id="scInstallHint" hidden></div>';
    document.body.appendChild(wrap);
    btn = document.getElementById('scInstallBtn');
    xb = document.getElementById('scInstallX');
    hint = document.getElementById('scInstallHint');

    btn.addEventListener('click', function () {
      if (deferred) {
        var d = deferred; deferred = null; window.__scPwa.deferred = false;
        d.prompt();
        Promise.resolve(d.userChoice).then(function (r) { if (r && r.outcome === 'accepted') hide(); }).catch(function () {});
        return;
      }
      hint.textContent = iOS
        ? 'من زر المشاركة ↑ في سفاري اختار «إضافة إلى الشاشة الرئيسية»'
        : 'من قائمة المتصفح ⋮ اختار «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية»';
      hint.hidden = !hint.hidden;
    });

    xb.addEventListener('click', function () {
      hide();
      try { localStorage.setItem(HIDE_KEY, JSON.stringify(Date.now())); } catch (e) {}
    });
  }

  function show() {
    if (onChapter) return;
    build();
    if (!wrap || !mobile || standalone) return;
    wrap.hidden = false;
    window.__scPwa.shown = true;
  }
  function hide() {
    if (wrap) wrap.hidden = true;
    window.__scPwa.shown = false;
  }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferred = e;
    window.__scPwa.deferred = true;
    show();
  });
  window.addEventListener('appinstalled', function () {
    window.__scPwa.installed = true;
    hide();
  });

  if (mobile && !standalone && !onChapter && !hiddenRecently()) {
    if (document.body) show();
    else document.addEventListener('DOMContentLoaded', show);
  }
})();

/* ---------------- البحث داخل نص الرواية ---------------- */
(function () {
  'use strict';
  var input = document.getElementById('nfq');
  var box = document.getElementById('nfres');
  if (!input || !box) return;

  var DIAC = /[\u064B-\u0652\u0670\u0640]/;
  var strip = function (ch) {
    return ch.replace(/[أإآٱ]/g, 'ا').replace(/[ىي]/g, 'ي').replace(/[ؤو]/g, 'و')
      .replace(/[ئي]/g, 'ي').replace(/ة/g, 'ه').toLowerCase();
  };
  var norm = function (t) {
    var out = '';
    for (var i = 0; i < t.length; i++) {
      var ch = t.charAt(i);
      if (DIAC.test(ch)) continue;
      out += strip(ch);
    }
    return out;
  };
  var normMap = function (t) {
    var out = '', map = [];
    for (var i = 0; i < t.length; i++) {
      var ch = t.charAt(i);
      if (DIAC.test(ch)) continue;
      var s = strip(ch);
      out += s;
      for (var k = 0; k < s.length; k++) map.push(i);
    }
    return { n: out, map: map };
  };

  var paras = [];
  [].slice.call(document.querySelectorAll('section.chap')).forEach(function (sec) {
    var head = sec.querySelector('.h h2');
    var label = sec.id === 'lesson' ? 'الدرس المستفاد'
      : (sec.id === 'closing' ? 'الخاتمة' : (head ? head.textContent : sec.id));
    [].slice.call(sec.querySelectorAll('p')).forEach(function (p) {
      if (!p.textContent.trim()) return;
      paras.push({ el: p, t: p.textContent, n: norm(p.textContent), label: label });
    });
  });
  if (!paras.length) return;

  var esc = function (s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  };
  var MAX = 25, hits = [];

  function render() {
    var raw = input.value.trim();
    var q = norm(raw);
    hits = [];
    if (q.length < 2) { box.hidden = true; box.innerHTML = ''; return; }
    for (var i = 0; i < paras.length && hits.length < MAX; i++) {
      if (paras[i].n.indexOf(q) === -1) continue;
      hits.push(i);
    }
    if (!hits.length) {
      box.hidden = false;
      box.innerHTML = '<p class="nf-empty">مفيش «' + esc(raw) + '» في الرواية دي.</p>';
      return;
    }
    var html = '<p class="nf-n">' + (hits.length === MAX ? '+' + MAX : hits.length) + ' نتيجة</p>';
    hits.forEach(function (idx) {
      var it = paras[idx];
      var m = normMap(it.t);
      var at = m.n.indexOf(q);
      var s0 = at >= 0 ? m.map[at] : 0;
      var s1 = at >= 0 ? m.map[at + q.length - 1] + 1 : 0;
      var from = Math.max(0, s0 - 45), to = Math.min(it.t.length, s1 + 75);
      var snip = (from > 0 ? '… ' : '') + esc(it.t.slice(from, s0)) +
        '<mark>' + esc(it.t.slice(s0, s1)) + '</mark>' + esc(it.t.slice(s1, to)) +
        (to < it.t.length ? ' …' : '');
      html += '<button class="nf-item" type="button" data-i="' + idx + '"><b>' + esc(it.label) + '</b>' + snip + '</button>';
    });
    box.hidden = false;
    box.innerHTML = html;
  }

  function jump(idx) {
    var it = paras[idx];
    if (!it) return;
    [].slice.call(document.querySelectorAll('.nf-hit')).forEach(function (el) { el.classList.remove('nf-hit'); });
    it.el.classList.add('nf-hit');
    it.el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    setTimeout(function () { it.el.classList.remove('nf-hit'); }, 2800);
  }

  var t = 0;
  input.addEventListener('input', function () {
    clearTimeout(t);
    t = setTimeout(render, 170);
  });
  input.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    if (!hits.length) render();
    if (hits.length) jump(hits[0]);
  });
  box.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('.nf-item') : null;
    if (b) jump(parseInt(b.getAttribute('data-i'), 10));
  });

  var findBtn = document.querySelector('[data-find]');
  if (findBtn) findBtn.addEventListener('click', function () {
    var toc = document.getElementById('toc');
    if (toc) toc.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(function () { try { input.focus(); } catch (err) {} }, 320);
  });
})();

/* ===== زي الرواية دي: ٣ روايات قريبة في النوع على صفحة كل رواية ===== */
(function () {
  var m = /\/n\/([^\/]+)\.html$/.exec(location.pathname);
  if (!m) return;
  var slug = m[1];
  function hash(s) { var h = 0; for (var i = 0; i < s.length; i++) { h = (h * 31 + s.charCodeAt(i)) >>> 0; } return h; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function words(g) { return String(g || '').split(/\s+/).filter(Boolean); }
  fetch('../data/novels.json').then(function (r) { return r.json(); }).then(function (d) {
    var all = (d && d.novels) || [];
    var me = null;
    for (var i = 0; i < all.length; i++) { if (all[i].slug === slug) { me = all[i]; break; } }
    if (!me) return;
    var mine = words(me.genre);
    var scored = all.filter(function (n) { return n.slug !== slug; }).map(function (n) {
      var s = 0;
      if (n.genre && n.genre === me.genre) s += 4;
      var w = words(n.genre);
      for (var k = 0; k < mine.length; k++) { if (w.indexOf(mine[k]) >= 0) s += 2; }
      if (me.place && n.place && n.place === me.place) s += 1;
      return { n: n, s: s, k: hash(slug + '|' + n.slug) };
    });
    scored.sort(function (a, b) { return (b.s - a.s) || (a.k - b.k); });
    var pick = scored.slice(0, 3).map(function (x) { return x.n; });
    if (pick.length < 3) return;
    var host = document.querySelector('main') || document.body;
    var foot = host.querySelector('footer');
    var sec = document.createElement('section');
    sec.className = 'more';
    sec.innerHTML = '<h2>زي الرواية دي</h2><p class="more-sub">تلات روايات قريبة من نفس النوع</p><div class="more-grid">' +
      pick.map(function (n) {
        return '<a class="more-card" href="' + encodeURIComponent(n.slug) + '.html">' +
          '<img loading="lazy" src="../' + esc(n.cover) + '" alt="">' +
          '<span class="more-t">' + esc(n.title) + '</span>' +
          '<span class="more-g">' + esc(n.genre || '') + '</span></a>';
      }).join('') + '</div>';
    if (foot) host.insertBefore(sec, foot); else host.appendChild(sec);
  }).catch(function () {});
})();

/* ---------- اقتباس من نص الرواية: شارك أو احفظ في مكتبتي ----------
   بتحدد أي جملة في الفصل، فيطلع زرارين: مشاركة الاقتباس مع لينك الفصل،
   أو حفظه في «اقتباساتي» جوه صفحة مكتبتي. */
(function () {
  'use strict';
  var titleEl = document.querySelector('.n-title');
  if (!document.querySelector('.chap')) return;
  var bar = null;
  var slug = location.pathname.split('/').pop().replace(/\.html$/, '');

  function myToast(msg) {
    var t = document.createElement('div');
    t.className = 'qshare-toast';
    t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 2800);
  }

  function drop() { if (bar) { bar.remove(); bar = null; } }

  function current() {
    var sel = window.getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
    var text = String(sel).replace(/\s+/g, ' ').trim();
    if (text.length < 25 || text.length > 420) return null;
    var node = sel.anchorNode;
    var el = node && (node.nodeType === 1 ? node : node.parentElement);
    var sec = el && el.closest ? el.closest('section.chap') : null;
    if (!sec || !sec.id) return null;
    return { text: text, sec: sec };
  }

  function payloadFor(cur) {
    var novel = titleEl ? titleEl.textContent.trim() : document.title;
    var url = location.origin + location.pathname + '#' + cur.sec.id;
    return {
      novel: novel, url: url,
      text: '«' + cur.text + '»\n— من رواية ' + novel + ' لـحمدي خالد\n' + url
    };
  }

  function doShare(cur) {
    var d = payloadFor(cur);
    if (navigator.share) {
      navigator.share({ title: d.novel, text: d.text, url: d.url }).catch(function () {});
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(d.text).then(function () {
        myToast('اتنسخ الاقتباس مع لينك الفصل — الصقه في واتساب أو أي مكان');
      }, function () { myToast('مش قادر أنسخ — حدد النص وانسخه بإيدك'); });
    } else {
      myToast('مش قادر أنسخ — حدد النص وانسخه بإيدك');
    }
    drop();
  }

  function doSave(cur) {
    var list = [];
    try { list = JSON.parse(localStorage.getItem('sc-quotes') || '[]') || []; } catch (e) { list = []; }
    var d = payloadFor(cur);
    var key = cur.sec.id + '|' + cur.text.slice(0, 60);
    if (list.some(function (q) { return q && q.k === key; })) {
      myToast('الاقتباس ده محفوظ عندك بالفعل');
      drop();
      return;
    }
    var h2 = cur.sec.querySelector('h2');
    list.push({
      s: slug, t: d.novel, c: cur.sec.id,
      ct: h2 ? h2.textContent.trim() : '', q: cur.text, k: key, at: Date.now()
    });
    try {
      localStorage.setItem('sc-quotes', JSON.stringify(list.slice(-200)));
      myToast('اتحفظ في مكتبتي — هتلاقيه في «اقتباساتي»');
    } catch (e) {
      myToast('مش قادر أحفظ — يمكن مساحة المتصفح مليانة');
    }
    drop();
  }

  function update() {
    var cur = current();
    if (!cur) { drop(); return; }
    if (bar) return;
    bar = document.createElement('div');
    bar.className = 'qshare';
    var b1 = document.createElement('button');
    b1.type = 'button';
    b1.innerHTML = '<span aria-hidden="true">❝</span> شارك';
    b1.addEventListener('click', function () { var c = current(); if (c) doShare(c); else drop(); });
    var b2 = document.createElement('button');
    b2.type = 'button';
    b2.innerHTML = '<span aria-hidden="true">＋</span> احفظ';
    b2.addEventListener('click', function () { var c = current(); if (c) doSave(c); else drop(); });
    var b3 = document.createElement('button');
    b3.type = 'button';
    b3.innerHTML = '<span aria-hidden="true">⚠</span> بلّغ عن غلطة';
    b3.addEventListener('click', function () {
      var c = current();
      if (!c) { drop(); return; }
      var novel = titleEl ? titleEl.textContent.trim() : '';
      var h2 = c.sec.querySelector('h2');
      var qs = '?report=1&novel=' + encodeURIComponent(novel) +
        '&ch=' + encodeURIComponent(h2 ? h2.textContent.trim() : c.sec.id) +
        '&q=' + encodeURIComponent(c.text.slice(0, 220));
      location.href = '../suggest.html' + qs;
    });
    bar.appendChild(b1);
    bar.appendChild(b2);
    bar.appendChild(b3);
    document.body.appendChild(bar);
  }

  var timer = null;
  function schedule() { clearTimeout(timer); timer = setTimeout(update, 180); }
  document.addEventListener('selectionchange', schedule);
  document.addEventListener('mouseup', schedule);
  document.addEventListener('touchend', schedule);
  /* لو الصفحة اتحركت بنعيد التحقق بدل ما نشيل الزرار على طول —
     على الموبايل تحديد النص غالبًا بيحرّك الصفحة شوية. */
  window.addEventListener('scroll', function () { if (bar) schedule(); }, { passive: true });
})();

/* ---------- وقت القراءة: بيسجّل الدقايق اللي القارئ قعدها فعلاً بيقرأ ----------
   بيعد بس وهو شايف الصفحة وبيتحرك (سكرول/لمس/كيبورد)، وبيتوقف بعد دقيقة سكون.
   الأرقام بتتحفظ على الجهاز وبتظهر في صفحة مكتبتي. */
(function () {
  'use strict';
  if (!document.querySelector('.chap')) return;
  var KEY = 'sc-read-time';
  var IDLE_MS = 60000;
  var lastActive = Date.now();
  var seconds = 0;

  function today() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function flush() {
    if (seconds < 5) return;
    var data = load();
    var k = today();
    data[k] = Math.round(((data[k] || 0) + seconds / 60) * 10) / 10;
    /* بنحتفظ بآخر ٦٠ يوم بس */
    var keys = Object.keys(data).sort();
    while (keys.length > 60) delete data[keys.shift()];
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) {}
    seconds = 0;
  }
  function active() { lastActive = Date.now(); }
  ['scroll', 'keydown', 'mousedown', 'touchstart'].forEach(function (ev) {
    window.addEventListener(ev, active, { passive: true });
  });
  setInterval(function () {
    if (document.hidden) return;
    if (Date.now() - lastActive > IDLE_MS) return;
    seconds += 5;
    if (seconds >= 60) flush();
  }, 5000);
  document.addEventListener('visibilitychange', function () { if (document.hidden) flush(); });
  window.addEventListener('pagehide', flush);
})();
