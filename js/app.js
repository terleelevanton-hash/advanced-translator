/*
 * Интерфейс калькулятора: клавиши, предпросмотр, история, вкладки.
 * Вся математика живёт в expressions.js, units.js, geometry.js и finance.js,
 * здесь только разметка и реакция на нажатия.
 */
(function () {
  'use strict';

  var $ = function (sel, root) {
    return (root || document).querySelector(sel);
  };

  var STORAGE = {
    history: 'calc.history.v1',
    memory: 'calc.memory.v1',
    angle: 'calc.angle.v1',
    theme: 'calc.theme.v1',
    tab: 'calc.tab.v1'
  };

  var MAX_HISTORY = 60;

  var state = {
    history: [],
    memory: 0,
    memoryOn: false,
    angle: 'deg',
    inverse: false,
    lastAnswer: 0,
    recalled: null
  };

  // ---------- localStorage с защитой от приватного режима ----------

  function load(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      return raw === null ? fallback : JSON.parse(raw);
    } catch (e) {
      return fallback;
    }
  }

  function save(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {
      /* места нет или хранилище запрещено — просто живём без сохранения */
    }
  }

  // ---------- элементы ----------

  var el = {
    expr: $('#expression'),
    preview: $('#preview'),
    angleToggle: $('#angleToggle'),
    invToggle: $('#invToggle'),
    memoryChip: $('#memoryChip'),
    hintFlash: $('#hintFlash'),
    historyList: $('#historyList'),
    historyEmpty: $('#historyEmpty'),
    themeToggle: $('#themeToggle'),
    copyBtn: $('#copyBtn')
  };

  function flash(text) {
    if (!el.hintFlash) return;
    el.hintFlash.textContent = text;
    el.hintFlash.classList.add('show');
    clearTimeout(flash.timer);
    flash.timer = setTimeout(function () {
      el.hintFlash.classList.remove('show');
    }, 1800);
  }

  // ---------- предпросмотр ----------

  var previewTimer = null;

  function updatePreview() {
    var text = el.expr.value.trim();
    el.preview.classList.remove('err');

    if (!text) {
      el.preview.textContent = '0';
      return;
    }

    // одиночное число без операций показываем как есть, не «пересчитывая»
    if (/^[-+]?\d+(?:[.,]\d+)?$/.test(text)) {
      el.preview.textContent = Expressions.formatNumber(parseFloat(text.replace(',', '.')));
      return;
    }

    try {
      var value = Expressions.evaluate(text, {
        ans: state.lastAnswer,
        angle: state.angle
      });
      el.preview.textContent = '= ' + Expressions.formatNumber(value);
    } catch (e) {
      el.preview.textContent = e instanceof Expressions.CalcError ? e.message : 'Не получается посчитать';
      el.preview.classList.add('err');
    }
  }

  function schedulePreview() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(updatePreview, 90);
  }

  // ---------- вставка с клавиатуры и кнопок ----------

  function insert(text) {
    var input = el.expr;
    var start = input.selectionStart != null ? input.selectionStart : input.value.length;
    var end = input.selectionEnd != null ? input.selectionEnd : start;
    var value = input.value;

    // после «=» результат остаётся в строке. Новая цифра или функция начинают
    // с чистого листа, а знак операции продолжает прошлое выражение.
    if (state.recalled === 'result' && (/^[0-9.]/.test(text) || /^[a-z]/i.test(text))) {
      value = '';
      start = 0;
      end = 0;
    }
    state.recalled = null;

    input.value = value.slice(0, start) + text + value.slice(end);
    var caret = start + text.length;
    input.focus();
    input.setSelectionRange(caret, caret);
    schedulePreview();
  }

  function replaceWithResult(value) {
    var input = el.expr;
    var formatted = Expressions.toInputString(value);
    input.value = formatted;
    input.focus();
    input.setSelectionRange(formatted.length, formatted.length);
    el.preview.classList.remove('err');
    el.preview.textContent = '= ' + Expressions.formatNumber(value);
    el.preview.classList.remove('pop');
    void el.preview.offsetWidth; // перезапуск анимации
    el.preview.classList.add('pop');
  }

  function calculate() {
    var text = el.expr.value.trim();
    if (!text) return;

    var value;
    try {
      value = Expressions.evaluate(text, { ans: state.lastAnswer, angle: state.angle });
    } catch (e) {
      el.preview.textContent = e instanceof Expressions.CalcError ? e.message : 'Не получается посчитать';
      el.preview.classList.add('err');
      el.expr.focus();
      return;
    }

    // одинаковые подряд идущие записи не дублируем
    var last = state.history[0];
    if (!last || last.expression !== text || Math.abs(last.value - value) > 1e-12) {
      state.history.unshift({
        expression: text,
        value: value,
        time: Date.now()
      });
      if (state.history.length > MAX_HISTORY) state.history.length = MAX_HISTORY;
      save(STORAGE.history, state.history);
      renderHistory();
    }

    state.lastAnswer = value;
    state.recalled = 'result';
    replaceWithResult(value);
  }

  // ---------- история ----------

  function timeAgo(timestamp) {
    var diff = Math.floor((Date.now() - timestamp) / 1000);
    if (diff < 60) return 'только что';
    if (diff < 3600) return Math.floor(diff / 60) + ' мин назад';
    if (diff < 86400) return Math.floor(diff / 3600) + ' ч назад';

    var date = new Date(timestamp);
    var today = new Date();
    var sameYear = date.getFullYear() === today.getFullYear();
    var d = String(date.getDate()).padStart(2, '0');
    var m = String(date.getMonth() + 1).padStart(2, '0');
    return sameYear ? d + '.' + m : d + '.' + m + '.' + date.getFullYear();
  }

  function renderHistory() {
    el.historyList.innerHTML = '';
    el.historyEmpty.hidden = state.history.length > 0;

    state.history.forEach(function (item) {
      var row = document.createElement('button');
      row.type = 'button';
      row.className = 'hist-item';
      row.title = 'Вставить это выражение в строку';

      var expr = document.createElement('span');
      expr.className = 'hist-expr';
      expr.textContent = item.expression;

      var value = document.createElement('span');
      value.className = 'hist-value';
      value.textContent = Expressions.formatNumber(item.value);

      var time = document.createElement('span');
      time.className = 'hist-time';
      time.textContent = timeAgo(item.time);

      row.appendChild(expr);
      row.appendChild(value);
      row.appendChild(time);

      row.addEventListener('click', function () {
        el.expr.value = item.expression;
        el.expr.focus();
        state.recalled = 'history';
        updatePreview();
      });

      el.historyList.appendChild(row);
    });
  }

  // ---------- память ----------

  function renderMemory() {
    if (state.memoryOn) {
      el.memoryChip.hidden = false;
      el.memoryChip.textContent = 'M ' + Expressions.formatCompact(state.memory);
      el.memoryChip.title = 'В памяти: ' + Expressions.formatNumber(state.memory);
    } else {
      el.memoryChip.hidden = true;
    }
  }

  function setMemory(value) {
    state.memory = value;
    state.memoryOn = true;
    save(STORAGE.memory, { value: value, on: true });
    renderMemory();
  }

  function currentValue() {
    var text = el.expr.value.trim();
    if (!text) return 0;
    try {
      return Expressions.evaluate(text, { ans: state.lastAnswer, angle: state.angle });
    } catch (e) {
      return null;
    }
  }

  function handleMemory(action) {
    switch (action) {
      case 'mc':
        state.memory = 0;
        state.memoryOn = false;
        save(STORAGE.memory, { value: 0, on: false });
        renderMemory();
        flash('Память очищена');
        break;

      case 'mr':
        if (!state.memoryOn) {
          flash('Память пуста');
          return;
        }
        insert(String(state.memory));
        break;

      case 'mplus':
      case 'mminus': {
        var v = currentValue();
        if (v === null) {
          flash('Сначала исправьте выражение');
          return;
        }
        setMemory(state.memory + (action === 'mplus' ? v : -v));
        flash(action === 'mplus' ? 'Добавлено в память' : 'Вычтено из памяти');
        break;
      }
    }
  }

  // ---------- тема ----------

  function applyTheme(theme) {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    save(STORAGE.theme, theme);
  }

  function initTheme() {
    var saved = load(STORAGE.theme, null);
    if (saved === 'dark' || saved === 'light') {
      applyTheme(saved);
      return;
    }
    var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    applyTheme(prefersDark ? 'dark' : 'light');
  }

  // ---------- вкладки ----------

  function activateTab(name) {
    var tabs = document.querySelectorAll('.tab');
    var panes = document.querySelectorAll('.tab-pane');

    tabs.forEach(function (tab) {
      var active = tab.dataset.tab === name;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
    });

    panes.forEach(function (pane) {
      pane.classList.toggle('active', pane.id === 'tab-' + name);
    });

    save(STORAGE.tab, name);
  }

  // ---------- формулы ----------

  function buildFormulas() {
    var list = $('#formulasList');
    var groups = {};
    var order = [];

    Geometry.FORMULAS.forEach(function (formula) {
      if (!groups[formula.group]) {
        groups[formula.group] = [];
        order.push(formula.group);
      }
      groups[formula.group].push(formula);
    });

    order.forEach(function (groupName) {
      var section = document.createElement('div');
      section.className = 'formula-group';

      var title = document.createElement('h3');
      title.textContent = groupName;
      section.appendChild(title);

      groups[groupName].forEach(function (formula) {
        section.appendChild(buildFormulaRow(formula));
      });

      list.appendChild(section);
    });
  }

  function buildFormulaRow(formula) {
    var row = document.createElement('div');
    row.className = 'formula-row';

    var name = document.createElement('div');
    name.className = 'formula-name';
    name.textContent = formula.name;

    var expr = document.createElement('div');
    expr.className = 'formula-expr';
    expr.textContent = formula.formula;

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'formula-btn';
    btn.textContent = 'посчитать';

    var fields = document.createElement('div');
    fields.className = 'formula-fields';

    formula.fields.forEach(function (field) {
      var label = document.createElement('label');
      label.textContent = field.label + (field.unit ? ', ' + field.unit : '');
      var input = document.createElement('input');
      input.type = 'text';
      input.inputMode = 'decimal';
      input.value = String(field.default);
      input.dataset.key = field.key;
      label.appendChild(input);
      fields.appendChild(label);
    });

    var resultEl = document.createElement('div');
    resultEl.className = 'formula-result';

    btn.addEventListener('click', function () {
      var isOpen = row.classList.contains('open');
      if (!isOpen) {
        row.classList.add('open');
        btn.textContent = 'готово';
        var firstInput = fields.querySelector('input');
        if (firstInput) firstInput.focus();
        return;
      }

      var values = {};
      var ok = true;
      fields.querySelectorAll('input').forEach(function (input) {
        var num = parseFloat(String(input.value).replace(',', '.'));
        if (!isFinite(num)) {
          input.style.borderColor = 'var(--danger)';
          ok = false;
        } else {
          input.style.borderColor = '';
          values[input.dataset.key] = num;
        }
      });

      if (!ok) {
        resultEl.classList.add('show');
        resultEl.textContent = 'Проверьте числа в полях';
        return;
      }

      try {
        var out = formula.compute(values);
        resultEl.innerHTML = '';
        out.lines.forEach(function (item, index) {
          if (index > 0) resultEl.appendChild(document.createElement('br'));
          var strong = document.createElement('span');
          strong.textContent = item.label + ': ' + Expressions.formatNumber(item.value, { digits: 8 }) + ' ' + item.unit;
          resultEl.appendChild(strong);
        });
        resultEl.classList.add('show');
        btn.textContent = 'ещё раз';
      } catch (e) {
        resultEl.classList.add('show');
        resultEl.textContent = e.message;
      }
    });

    row.appendChild(name);
    row.appendChild(expr);
    row.appendChild(btn);
    row.appendChild(fields);
    row.appendChild(resultEl);

    return row;
  }

  // ---------- деньги ----------

  function parseField(input) {
    var text = String(input.value).replace(/\s/g, '').replace(',', '.');
    if (!text) return 0;
    return parseFloat(text);
  }

  function rub(value) {
    return Expressions.formatNumber(value) + ' ₽';
  }

  function updateVat() {
    var modeBtn = document.querySelector('[data-vat-mode].active');
    var mode = modeBtn ? modeBtn.dataset.vatMode : 'add';
    var amount = parseField($('#vatAmount'));
    var rate = parseField($('#vatRate'));
    var taxEl = $('#vatValue');
    var totalEl = $('#vatTotal');

    var netEl = $('#vatNet');

    try {
      var res = Finance.vat(amount, rate, mode);
      netEl.textContent = rub(res.net);
      taxEl.textContent = rub(res.tax);
      totalEl.textContent = rub(res.total);
    } catch (e) {
      netEl.textContent = '—';
      taxEl.textContent = '—';
      totalEl.textContent = e.message;
    }
  }

  function updateDiscount() {
    var price = parseField($('#discountPrice'));
    var percent = parseField($('#discountPercent'));

    try {
      var res = Finance.discount(price, percent);
      $('#discountValue').textContent = rub(res.saved);
      $('#discountFinal').textContent = rub(res.final);
    } catch (e) {
      $('#discountValue').textContent = '—';
      $('#discountFinal').textContent = e.message;
    }
  }

  function updateDeposit() {
    var amount = parseField($('#depositAmount'));
    var rate = parseField($('#depositRate'));
    var years = parseField($('#depositYears'));
    var period = parseInt($('#depositPeriod').value, 10);

    try {
      var res = Finance.deposit(amount, rate, years, period);
      $('#depositIncome').textContent = rub(res.income);
      $('#depositEffective').textContent =
        Expressions.formatNumber(res.effectivePercent, { digits: 6 }) + ' %';
      $('#depositTotal').textContent = rub(res.total);
    } catch (e) {
      $('#depositIncome').textContent = '—';
      $('#depositEffective').textContent = '—';
      $('#depositTotal').textContent = e.message;
    }
  }

  function updateLoan() {
    var amount = parseField($('#loanAmount'));
    var rate = parseField($('#loanRate'));
    var months = parseField($('#loanMonths'));

    try {
      var res = Finance.loan(amount, rate, months);
      $('#loanPayment').textContent = rub(res.payment);
      $('#loanOverpay').textContent = rub(res.overpay);
      $('#loanTotal').textContent = rub(res.total);
    } catch (e) {
      $('#loanPayment').textContent = '—';
      $('#loanOverpay').textContent = '—';
      $('#loanTotal').textContent = e.message;
    }
  }

  function bindFinance() {
    ['#vatAmount', '#vatRate'].forEach(function (sel) {
      $(sel).addEventListener('input', updateVat);
    });

    document.querySelectorAll('[data-vat-mode]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('[data-vat-mode]').forEach(function (b) {
          b.classList.toggle('active', b === btn);
        });
        updateVat();
      });
    });

    ['#discountPrice', '#discountPercent'].forEach(function (sel) {
      $(sel).addEventListener('input', updateDiscount);
    });

    ['#depositAmount', '#depositRate', '#depositYears'].forEach(function (sel) {
      $(sel).addEventListener('input', updateDeposit);
    });
    $('#depositPeriod').addEventListener('change', updateDeposit);

    ['#loanAmount', '#loanRate', '#loanMonths'].forEach(function (sel) {
      $(sel).addEventListener('input', updateLoan);
    });

    updateVat();
    updateDiscount();
    updateDeposit();
    updateLoan();
  }

  // ---------- конвертер ----------

  var unitsState = { category: 'length', from: null, to: null };

  function fillSelect(select, items, selected) {
    select.innerHTML = '';
    items.forEach(function (item) {
      var option = document.createElement('option');
      option.value = item.id;
      option.textContent = item.label;
      if (item.id === selected) option.selected = true;
      select.appendChild(option);
    });
  }

  function updateUnits() {
    var value = parseFloat(String($('#unitValue').value).replace(/\s/g, '').replace(',', '.'));
    var out = $('#unitResult');

    if (!isFinite(value)) {
      out.textContent = '—';
      return;
    }

    try {
      var converted = Units.convert(unitsState.category, unitsState.from, unitsState.to, value);
      out.textContent = Expressions.formatNumber(converted, { digits: 12 });
      out.title = Expressions.formatNumber(converted, { digits: 12, group: false });
    } catch (e) {
      out.textContent = '—';
    }
  }

  function loadCategory(categoryId, resetPair) {
    var select = $('#unitCategory');
    var cat = Units.CATEGORIES[categoryId];
    if (!cat) return;

    unitsState.category = categoryId;

    var items = Units.unitsOf(categoryId);
    var pair = resetPair || Units.defaultPair(categoryId);

    fillSelect($('#unitFrom'), items, pair.from);
    fillSelect($('#unitTo'), items, pair.to);

    unitsState.from = $('#unitFrom').value;
    unitsState.to = $('#unitTo').value;

    updateUnits();
  }

  function bindUnits() {
    var categorySelect = $('#unitCategory');
    categorySelect.innerHTML = '';

    Object.keys(Units.CATEGORIES).forEach(function (id) {
      var option = document.createElement('option');
      option.value = id;
      option.textContent = Units.CATEGORIES[id].title;
      categorySelect.appendChild(option);
    });

    categorySelect.addEventListener('change', function () {
      loadCategory(categorySelect.value, null);
    });

    $('#unitFrom').addEventListener('change', function () {
      unitsState.from = this.value;
      updateUnits();
    });

    $('#unitTo').addEventListener('change', function () {
      unitsState.to = this.value;
      updateUnits();
    });

    $('#unitValue').addEventListener('input', updateUnits);

    $('#unitSwap').addEventListener('click', function () {
      var a = $('#unitFrom').value;
      var b = $('#unitTo').value;
      $('#unitFrom').value = b;
      $('#unitTo').value = a;
      unitsState.from = $('#unitFrom').value;
      unitsState.to = $('#unitTo').value;
      updateUnits();
    });

    loadCategory('length', { from: 'm', to: 'km' });
  }

  // ---------- клавиатура ----------

  function onKeyDown(event) {
    if (event.key === 'Enter') {
      event.preventDefault();
      calculate();
      return;
    }

    if (event.key === 'Escape') {
      event.preventDefault();
      el.expr.value = '';
      state.recalled = null;
      updatePreview();
      return;
    }

    if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (state.history.length) {
        el.expr.value = state.history[0].expression;
        state.recalled = 'history';
        el.expr.setSelectionRange(el.expr.value.length, el.expr.value.length);
        updatePreview();
      }
      return;
    }

    if (event.key === 'ArrowDown') {
      event.preventDefault();
      el.expr.value = '';
      state.recalled = null;
      updatePreview();
    }
  }

  function bindInput() {
    el.expr.addEventListener('input', function () {
      state.recalled = null;
      schedulePreview();
    });

    el.expr.addEventListener('keydown', onKeyDown);
  }

  // ---------- кнопки ----------

  function bindKeypad() {
    $('#keypad').addEventListener('click', function (event) {
      var btn = event.target.closest('button.key');
      if (!btn) return;

      if (btn.dataset.insert !== undefined) {
        insert(btn.dataset.insert);
        return;
      }

      var action = btn.dataset.action;

      if (action === 'equals') {
        calculate();
        return;
      }

      if (action === 'clear') {
        el.expr.value = '';
        state.recalled = null;
        updatePreview();
        el.expr.focus();
        return;
      }

      if (action === 'backspace') {
        var input = el.expr;
        var start = input.selectionStart;
        var end = input.selectionEnd;
        if (start === end && start > 0) start--;
        input.value = input.value.slice(0, start) + input.value.slice(end);
        input.focus();
        input.setSelectionRange(start, start);
        updatePreview();
        return;
      }

      if (action === 'sign') {
        toggleSign();
        return;
      }

      if (action === 'reciprocal' || action === 'absolute') {
        wrapCurrent(action);
      }
    });

    document.querySelectorAll('.mem').forEach(function (btn) {
      var mem = btn.dataset.mem;
      if (mem) btn.addEventListener('click', function () { handleMemory(mem); });
    });

    el.copyBtn.addEventListener('click', function () {
      var text = el.expr.value.trim();
      if (!text) {
        flash('Нечего копировать');
        return;
      }

      var toCopy = text;
      try {
        toCopy = Expressions.toInputString(
          Expressions.evaluate(text, { ans: state.lastAnswer, angle: state.angle })
        );
      } catch (e) {
        /* копируем как есть, если это ещё не выражение */
      }

      copyText(toCopy).then(function () {
        flash('Скопировано');
      }, function () {
        flash('Браузер не дал скопировать');
      });
    });
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }

    return new Promise(function (resolve, reject) {
      var area = document.createElement('textarea');
      area.value = text;
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      try {
        document.execCommand('copy') ? resolve() : reject(new Error('copy failed'));
      } catch (e) {
        reject(e);
      } finally {
        document.body.removeChild(area);
      }
    });
  }

  function toggleSign() {
    var input = el.expr;
    var text = input.value;

    if (!text) {
      insert('-');
      return;
    }

    // если выделен весь текст или он один — просто меняем знак числа
    if (/^-?\d+(?:[.,]\d+)?$/.test(text)) {
      input.value = text.charAt(0) === '-' ? text.slice(1) : '-' + text;
      input.setSelectionRange(input.value.length, input.value.length);
      updatePreview();
      return;
    }

    input.value = '-(' + text + ')';
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
    updatePreview();
  }

  // Обратное число и модуль: оборачиваем текущее выражение, а не гадаем со скобками
  function wrapCurrent(action) {
    var text = el.expr.value.trim();
    if (!text) {
      flash('Сначала введите выражение');
      return;
    }

    if (action === 'reciprocal') {
      el.expr.value = '1/(' + text + ')';
    } else {
      el.expr.value = 'abs(' + text + ')';
    }

    state.recalled = null;
    el.expr.focus();
    el.expr.setSelectionRange(el.expr.value.length, el.expr.value.length);
    updatePreview();
  }

  // ---------- переключатели ----------

  function bindToggles() {
    el.angleToggle.addEventListener('click', function () {
      state.angle = state.angle === 'deg' ? 'rad' : 'deg';
      el.angleToggle.textContent = state.angle === 'deg' ? 'DEG' : 'RAD';
      save(STORAGE.angle, state.angle);
      updatePreview();
      flash(state.angle === 'deg' ? 'Градусы' : 'Радианы');
    });

    el.invToggle.addEventListener('click', function () {
      state.inverse = !state.inverse;
      el.invToggle.classList.toggle('on', state.inverse);
      document.querySelectorAll('#keypad [data-alt-insert]').forEach(function (btn) {
        if (state.inverse) {
          btn.dataset.originalLabel = btn.dataset.originalLabel || btn.textContent;
          btn.dataset.originalInsert = btn.dataset.insert;
          btn.textContent = btn.dataset.altLabel;
          btn.dataset.insert = btn.dataset.altInsert;
        } else {
          btn.textContent = btn.dataset.originalLabel || btn.textContent;
          btn.dataset.insert = btn.dataset.originalInsert;
        }
      });
    });
  }

  // ---------- запуск ----------

  function init() {
    initTheme();

    state.angle = load(STORAGE.angle, 'deg') === 'rad' ? 'rad' : 'deg';
    el.angleToggle.textContent = state.angle === 'deg' ? 'DEG' : 'RAD';

    var mem = load(STORAGE.memory, null);
    if (mem && mem.on) {
      state.memory = Number(mem.value) || 0;
      state.memoryOn = true;
    }

    var history = load(STORAGE.history, []);
    state.history = Array.isArray(history) ? history.slice(0, MAX_HISTORY) : [];

    renderHistory();
    renderMemory();
    bindInput();
    bindKeypad();
    bindToggles();
    bindFinance();
    bindUnits();
    buildFormulas();

    el.themeToggle.addEventListener('click', function () {
      applyTheme(document.documentElement.classList.contains('dark') ? 'light' : 'dark');
    });

    $('#clearHistory').addEventListener('click', function () {
      state.history = [];
      save(STORAGE.history, state.history);
      renderHistory();
    });

    document.querySelectorAll('.tab').forEach(function (tab) {
      tab.addEventListener('click', function () {
        activateTab(tab.dataset.tab);
      });
    });

    var savedTab = load(STORAGE.tab, 'history');
    if (savedTab !== 'history') activateTab(savedTab);

    el.expr.focus();
    updatePreview();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
