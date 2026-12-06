(function () {
  'use strict';

  // Cookie consent
  if (!localStorage.getItem('gh_cookie_consent')) {
    var cb = document.getElementById('ghCookieBanner');
    if (cb) cb.hidden = false;
  }
  window.setGhCookie = function (val) {
    localStorage.setItem('gh_cookie_consent', val);
    var cb = document.getElementById('ghCookieBanner');
    if (cb) cb.hidden = true;
    var st = document.getElementById('cookie-consent-status');
    if (st) st.textContent = val === 'accepted' ? 'Cookies publicitarias y analíticas aceptadas.' : 'Solo cookies técnicas esenciales.';
  };
  window.openGhCookieBanner = function () {
    var cb = document.getElementById('ghCookieBanner');
    if (cb) cb.hidden = false;
  };
  var consentStatusEl = document.getElementById('cookie-consent-status');
  if (consentStatusEl) {
    var curConsent = localStorage.getItem('gh_cookie_consent');
    consentStatusEl.textContent = curConsent === 'accepted'
      ? 'Estado actual: cookies publicitarias y analíticas aceptadas.'
      : (curConsent === 'rejected' ? 'Estado actual: solo cookies técnicas esenciales.' : 'Pendiente de elección en el banner inferior.');
  }

  // Apple Maps on iOS
  var isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent || '') || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  if (isIOS) {
    document.querySelectorAll('a.btn-maps[data-apple-href]').forEach(function (a) {
      a.href = a.getAttribute('data-apple-href');
    });
  }

  // Fuel tabs & savings calculator
  var currentFuel = 'regular';
  var mediaEl = document.getElementById('media-ref');
  var medios = {
    regular: mediaEl ? parseFloat(mediaEl.getAttribute('data-regular') || '0') : 0,
    premium: mediaEl ? parseFloat(mediaEl.getAttribute('data-premium') || '0') : 0,
    diesel: mediaEl ? parseFloat(mediaEl.getAttribute('data-diesel') || '0') : 0
  };
  var fuelLabels = {
    regular: 'Gasolina Regular (Magna)',
    premium: 'Gasolina Premium',
    diesel: 'Diésel'
  };

  function getLitros() {
    var inp = document.getElementById('calc-litros');
    var v = inp ? parseFloat(inp.value) : 45;
    return (isFinite(v) && v >= 5 && v <= 200) ? v : 45;
  }

  var currentMunicipio = '';

  function updateCards() {
    var litros = getLitros();
    var ref = medios[currentFuel] || 0;
    var kpiMedia = document.getElementById('kpi-media-val');
    if (kpiMedia && ref > 0) {
      kpiMedia.textContent = '$' + ref.toFixed(2) + ' MXN/L';
    }
    document.querySelectorAll('.station-card').forEach(function (card) {
      var p = parseFloat(card.getAttribute('data-' + currentFuel) || '0');
      var cardMun = card.getAttribute('data-municipio') || '';
      var munMatch = !currentMunicipio || cardMun === currentMunicipio;
      var priceBox = card.querySelector('.price-val');
      var diffBadge = card.querySelector('.diff-badge');
      if (!priceBox || !diffBadge) return;
      if (p > 0 && munMatch) {
        card.style.display = '';
        priceBox.textContent = '$' + p.toFixed(2) + ' MXN/L';
        if (ref > 0) {
          var diff = p - ref;
          var save = (ref - p) * litros;
          if (diff <= -0.05) {
            diffBadge.className = 'badge badge-cheap diff-badge';
            diffBadge.textContent = diff.toFixed(2) + ' MXN/L · Ahorras $' + save.toFixed(2) + ' MXN';
          } else if (diff >= 0.25) {
            diffBadge.className = 'badge badge-high diff-badge';
            diffBadge.textContent = '+' + diff.toFixed(2) + ' MXN/L vs media';
          } else {
            diffBadge.className = 'badge badge-mid diff-badge';
            diffBadge.textContent = (diff >= 0 ? '+' : '') + diff.toFixed(2) + ' MXN/L vs media';
          }
        }
      } else {
        card.style.display = 'none';
      }
    });
  }

  var munSelect = document.getElementById('filter-municipio');
  if (munSelect) {
    munSelect.addEventListener('change', function () {
      currentMunicipio = munSelect.value || '';
      updateCards();
    });
  }

  document.querySelectorAll('.fuel-btn[data-fuel]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.fuel-btn[data-fuel]').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      currentFuel = btn.getAttribute('data-fuel') || 'regular';
      updateCards();
    });
  });

  var litrosInp = document.getElementById('calc-litros');
  if (litrosInp) {
    litrosInp.addEventListener('input', updateCards);
  }

  // Quick search across states/cities & stations
  var searchInp = document.getElementById('search-muni');
  var resultsBox = document.getElementById('search-results-box');
  if (searchInp && resultsBox && Array.isArray(window.GH_INDEX)) {
    searchInp.addEventListener('input', function () {
      var q = (searchInp.value || '').trim().toLowerCase();
      if (q.length < 2) {
        resultsBox.innerHTML = '';
        return;
      }
      var matches = window.GH_INDEX.filter(function (it) {
        return it.n.toLowerCase().indexOf(q) !== -1;
      }).slice(0, 8);
      if (!matches.length) {
        resultsBox.innerHTML = '<div style="padding:10px 14px;background:#fff;border-radius:12px;margin-top:10px;color:#6B6F77;">Sin coincidencias. Prueba con CDMX, Guadalajara, Monterrey, Puebla o Tijuana.</div>';
        return;
      }
      resultsBox.innerHTML = '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;">' +
        matches.map(function (m) {
          return '<a class="fuel-btn" href="' + m.u + '">' + m.n + ' (' + m.c + ' est.) →</a>';
        }).join('') + '</div>';
    });
  }

  // Interactive hero chips
  document.querySelectorAll('.gr-lens-chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
      document.querySelectorAll('.gr-lens-chip').forEach(function (c) { c.classList.remove('active'); });
      chip.classList.add('active');
      var pin = document.getElementById('grLensPin');
      if (pin) pin.textContent = chip.getAttribute('data-brand') + ' · $' + chip.getAttribute('data-price') + ' MXN/L';
    });
  });

  updateCards();
})();
