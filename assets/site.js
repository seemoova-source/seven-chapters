/* رواية الـ٧ فصول — تحسينات خفيفة: شريط التقدّم، الظهور عند التمرير، البحث */
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ضوء يتبع المؤشر + نجوم ذهبية بطيئة */
  var fine = window.matchMedia && window.matchMedia('(pointer:fine)').matches;
  if (!reduce) {
    var root = document.documentElement;
    var lx = 0.5, ly = 0.3, rafL = 0;
    var moveLight = function (e) {
      lx = e.clientX / window.innerWidth;
      ly = e.clientY / window.innerHeight;
      if (!rafL) rafL = requestAnimationFrame(function () {
        root.style.setProperty('--mx', (lx * 100).toFixed(1) + '%');
        root.style.setProperty('--my', (ly * 100).toFixed(1) + '%');
        rafL = 0;
      });
    };
    window.addEventListener('pointermove', moveLight, { passive: true });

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
          stars.push({
            x: Math.random() * W, y: Math.random() * H,
            r: 0.6 + Math.random() * 1.5,
            vy: -(0.04 + Math.random() * 0.14),
            vx: (Math.random() - 0.5) * 0.06,
            ph: Math.random() * Math.PI * 2,
            sp: 0.4 + Math.random() * 0.9
          });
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

    /* ميل الأغلفة مع الماوس */
    var shelf = document.querySelector('.shelf');
    if (shelf && fine) {
      var cards = [].slice.call(shelf.querySelectorAll('.card'));
      cards.forEach(function (card) {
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

  /* دخول ناعم للفصل عند التنقل داخليًا */
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href^="#ch"],a[href^="#lesson"],a[href="#toc"]') : null;
    if (!a) return;
    var id = a.getAttribute('href').slice(1);
    var el = document.getElementById(id);
    if (!el || reduce) return;
    el.classList.remove('page-in');
    void el.offsetWidth;
    el.classList.add('page-in');
    setTimeout(function () { el.classList.remove('page-in'); }, 900);
  });

  /* شريط تقدّم القراءة */
  var bar = document.querySelector('.progress');
  if (bar) {
    var update = function () {
      var el = document.documentElement;
      var max = el.scrollHeight - el.clientHeight;
      var y = window.pageYOffset || el.scrollTop || 0;
      bar.style.width = (max > 0 ? Math.min(100, (y / max) * 100) : 0) + '%';
    };
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
  }

  /* الظهور عند التمرير */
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
      /* شبكة أمان: لا يبقى نص مخفيًا لو ما اشتغلش المراقب */
      setTimeout(function () {
        items.forEach(function (el) { el.classList.add('in'); });
      }, 2500);
    }
  }

  /* زر الرجوع للأعلى */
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

  /* ترتيب الرف: الأحدث / الأقدم / أبجدي */
  var sortbar = document.querySelector('.sortbar');
  if (sortbar) {
    var shelf = [].slice.call(document.querySelectorAll('.shelf .card'));
    var applySort = function (mode) {
      var arr = shelf.slice();
      if (mode === 'alpha') {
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
    };
    sortbar.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('button[data-sort]') : null;
      if (!btn) return;
      [].forEach.call(sortbar.querySelectorAll('button'), function (b) {
        b.classList.toggle('on', b === btn);
      });
      applySort(btn.getAttribute('data-sort'));
    });
  }

  /* البحث بالاسم أو النوع + تصفية بالتبويبات */
  var q = document.getElementById('q');
  var genresBox = document.querySelector('.genres');
  if (q || genresBox) {
    var cards = [].slice.call(document.querySelectorAll('.shelf .card'));
    var empty = document.getElementById('nores');
    var state = { genre: 'all', text: '' };
    var norm = function (s) {
      return (s || '')
        .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
        .replace(/[أإآٱ]/g, 'ا')
        .replace(/ى/g, 'ي')
        .replace(/ة/g, 'ه')
        .replace(/\s+/g, ' ')
        .trim();
    };
    var apply = function () {
      var shown = 0;
      cards.forEach(function (c) {
        var okGenre = state.genre === 'all' || (c.getAttribute('data-genre') || '') === state.genre;
        var hay = norm((c.getAttribute('data-title') || '') + ' ' +
                       (c.getAttribute('data-genre') || '') + ' ' + c.textContent);
        var okText = !state.text || hay.indexOf(state.text) > -1;
        var show = okGenre && okText;
        c.style.display = show ? '' : 'none';
        if (show) shown++;
      });
      if (empty) empty.hidden = shown > 0;
    };
    if (q) {
      q.addEventListener('input', function () { state.text = norm(q.value); apply(); });
    }
    if (genresBox) {
      genresBox.addEventListener('click', function (e) {
        var btn = e.target.closest ? e.target.closest('button[data-genre]') : null;
        if (!btn) return;
        [].forEach.call(genresBox.querySelectorAll('button'), function (b) {
          b.classList.toggle('on', b === btn);
        });
        state.genre = btn.getAttribute('data-genre');
        apply();
      });
    }
  }
})();
