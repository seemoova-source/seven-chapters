/* رواية الـ٧ فصول — تحسينات خفيفة: شريط التقدّم، الظهور عند التمرير، البحث */
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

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

  /* البحث في الصفحة الرئيسية */
  var q = document.getElementById('q');
  if (q) {
    var cards = [].slice.call(document.querySelectorAll('.shelf .card'));
    var empty = document.getElementById('nores');
    var norm = function (s) {
      return (s || '')
        .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
        .replace(/[أإآٱ]/g, 'ا')
        .replace(/ى/g, 'ي')
        .replace(/ة/g, 'ه')
        .replace(/\s+/g, ' ')
        .trim();
    };
    q.addEventListener('input', function () {
      var s = norm(q.value);
      var shown = 0;
      cards.forEach(function (c) {
        var hit = !s || norm(c.textContent).indexOf(s) > -1;
        c.style.display = hit ? '' : 'none';
        if (hit) shown++;
      });
      if (empty) empty.hidden = shown > 0;
    });
  }
})();
