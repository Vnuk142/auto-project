'use strict';

const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  tg.setHeaderColor('#1a1a1a');
  tg.setBackgroundColor('#1a1a1a');
  // В новых версиях Telegram MainButton может называться BottomButton.
  const mainButton = tg.MainButton ?? tg.BottomButton;
  if (mainButton) {
    mainButton.setText('Закрыть');
    mainButton.onClick(() => tg.close());
    mainButton.show();
  }
}

// Задания намеренно загружаются с сервера ПОСЛЕ проверки оплаты.
// В исходном сообщении HTML отсутствовал, поэтому исходный tasks невозможно скопировать.
const product = level => level === 'passion' ? 'hard' : level;
const tasks = {passion: null, easy: null, medium: null, hard: null};
const PRICES = {medium: 50, hard: 100}; // При изменении .env обновить и здесь.
const LEVEL_NAMES = {easy: 'Разогрев', medium: 'Искушение', passion: 'Страсть', hard: 'Без комплексов'};
const unlockedLevels = {easy: false, medium: false, hard: false};
let freeAccess = false; // Персональный бесплатный доступ владельца от сервера.

let limits;
let selectedLevel = 'easy';
let selectedGender = null;
let currentTask = null;
let timerInterval = null;
let secondsLeft = 60;
let currentRequest = 0;
let lockedPromptLevel = null;

const $ = (id) => document.getElementById(id);
const game = $('game');
const taskDisplay = $('taskDisplay');
const confirmButton = $('confirmButton');
const nextButton = $('nextButton');
const timerSection = $('timerSection');

async function apiPost(url, data = {}) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({initData: tg?.initData ?? '', ...data}),
    cache: 'no-store',
    credentials: 'same-origin',
  });
  if (!response.ok) {
    const error = new Error(`HTTP ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

function fail(text) {
  $('status').classList.add('hidden');
  game.classList.add('hidden');
  $('fatalText').textContent = text;
  $('fatal').classList.remove('hidden');
}

function drawLevelAccess() {
  Object.keys(LEVEL_NAMES).forEach((level) => {
    const node = document.querySelector(`[data-access="${level}"]`);
    if (level === 'easy') node.textContent = '✅ Бесплатно';
    else node.textContent = unlockedLevels[product(level)]
      ? (freeAccess ? '✅ Бесплатно' : '✅ Куплен')
      : `🔒 ${PRICES[product(level)]} ⭐`;
  });
}

function selectLevelMarkup(level) {
  document.querySelectorAll('[data-level]').forEach((button) => {
    button.classList.toggle('selected', button.dataset.level === level);
  });
}

function resetTimer() {
  if (timerInterval !== null) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
  secondsLeft = 60;
  $('timer').textContent = '01:00';
  $('timerCaption').textContent = 'У вас одна минута';
  timerSection.classList.add('hidden');
  nextButton.classList.add('hidden');
  $('swapButton').classList.add('hidden');
}

function hideTaskActions() {
  resetTimer();
  confirmButton.classList.add('hidden');
  currentTask = null;
}

function showLockedLevel(level) {
  selectLevelMarkup(level);
  lockedPromptLevel = level;
  hideTaskActions();
  $('taskKicker').textContent = 'ЗАКРЫТЫЙ УРОВЕНЬ';
  taskDisplay.replaceChildren();
  const heading = document.createElement('p');
  heading.textContent = (level === 'medium' ? 'Искушение · 8 заданий' : 'Страсть + Без комплексов · 24 задания за одну оплату') + '. После фильтрации доступно ' + available(level) + ' в выбранной колоде.';
  if (!available(level)) {
    $('taskKicker').textContent = 'НЕТ СОВПАДЕНИЙ';
    taskDisplay.append('В этой колоде нет общих вариантов. Оплата этого не изменит.');
    return;
  }
  const button = document.createElement('button');
  button.className = 'purchase-cta';
  button.textContent = `Купить за ${PRICES[product(level)]} ⭐`;
  button.addEventListener('click', () => buyLevel(level));
  taskDisplay.append(heading, button);
  tg?.HapticFeedback?.notificationOccurred('warning');
}

async function loadTasks(level) {
  if (tasks[level]) return;
  const result = await apiPost('/api/tasks', {level, format:'limits1'});
  for (const gender of ['male', 'female']) {
    if (!Array.isArray(result.tasks?.[gender]) || result.tasks[gender].length < 1) {
      throw new Error('Неверный набор заданий');
    }
  }
  tasks[level] = result.tasks;
}

async function setLevel(level) {
  if (!limits?.active() || !Object.hasOwn(LEVEL_NAMES, level)) return;
  const requestId = ++currentRequest;
  updateChoices(null);
  if (!unlockedLevels[product(level)]) {
    showLockedLevel(level);
    return;
  }
  selectedLevel = level;
  lockedPromptLevel = null;
  selectLevelMarkup(level);
  hideTaskActions();
  $('taskKicker').textContent = `УРОВЕНЬ «${LEVEL_NAMES[level].toUpperCase()}»`;
  taskDisplay.textContent = 'Загружаем задания…';
  try {
    await loadTasks(level);
    if (requestId !== currentRequest) return;
    updateChoices(level);
    if (!available(level)) {
      taskDisplay.textContent = 'Для этой колоды нет совпадений. Выберите другую или закончите игру.';
      return;
    }
    taskDisplay.textContent = selectedGender
      ? 'Нажмите «Для него» или «Для неё» — получите новый фант.'
      : 'Выберите, для кого задание, — и начнём!';
  } catch (error) {
    if (requestId !== currentRequest) return;
    taskDisplay.textContent = 'Не удалось загрузить задания. Попробуйте выбрать уровень ещё раз.';
    if (error.status === 401 || error.status === 403) {
      fail('Сессия истекла или доступ закрыт. Откройте игру через бота.');
    }
  }
}

const remaining = new Map();
let rules = {};
function eligible(level,gender) {
  return (rules[level]?.[gender] ?? []).filter(tags=>limits.allows({tags})).length;
}
function available(level) {
  return eligible(level,'male')+eligible(level,'female');
}
function updateChoices(level) {
  document.querySelectorAll('[data-gender]').forEach(btn=>{
    const gender=btn.dataset.gender;
    const count=level ? eligible(level,gender) : 0;
    btn.disabled=!count;
    btn.textContent=(gender==='male'?'Для него':'Для неё')+(level?' · '+count:'');
    btn.classList.remove('active');
  });
}
function pauseForLimits() {
  $('preview').classList.add('hidden');
  $('previewCards').replaceChildren();
  $('account').classList.remove('hidden');
  ++currentRequest;
  hideTaskActions();
  remaining.clear();
  selectedGender=null;
  taskDisplay.replaceChildren();
  game.classList.add('hidden');
}
function playWithLimits() {
  $('account').classList.add('hidden');
  game.classList.remove('hidden');
  let first=null;
  document.querySelectorAll('[data-level]').forEach(btn=>{
    const level=btn.dataset.level;
    const count=available(level);
    btn.querySelector('.level-caption').textContent='Подходит ' + count + ' из ' + (rules[level].male.length + rules[level].female.length) + (product(level)==='hard'?' · пакет':'');
    if (!first && count && unlockedLevels[product(level)]) first=level;
  });
  setLevel(first || 'easy');
  game.scrollIntoView({block:'start'});
}
function showTask(gender) {
  if (!['male', 'female'].includes(gender) || lockedPromptLevel || !unlockedLevels[product(selectedLevel)]) return;
  const pool = tasks[selectedLevel]?.[gender]?.filter(limits.allows).map(card=>card.text);
  if (!pool?.length) return;
  resetTimer();
  selectedGender = gender;
  document.querySelectorAll('[data-gender]').forEach((button) => {
    button.classList.toggle('active', button.dataset.gender === gender);
  });
  const key = selectedLevel + ':' + gender;
  let deck = remaining.get(key);
  if (!deck?.length) {
    deck = [...pool];
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }
    const last = deck.length - 1;
    if (deck[last] === currentTask) [deck[last], deck[0]] = [deck[0], deck[last]];
    remaining.set(key, deck);
  }
  currentTask = deck.pop();
  $('swapButton').classList.toggle('hidden', !eligible(selectedLevel,gender==='male'?'female':'male'));
  $('swapButton').textContent = gender === 'male' ? 'Ход для неё' : 'Ход для него';
  nextButton.classList.remove('hidden');
  $('taskKicker').textContent = gender === 'male' ? 'ФАНТ ДЛЯ НЕГО' : 'ФАНТ ДЛЯ НЕЁ';
  $('taskKicker').textContent += ' · ' + (pool.length - deck.length) + ' / ' + pool.length;
  taskDisplay.textContent = currentTask;
  $('taskCard').scrollIntoView({block:'nearest'});
  confirmButton.classList.remove('hidden');
  tg?.HapticFeedback?.impactOccurred('light');
}

function renderTimer() {
  const minutes = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const seconds = String(secondsLeft % 60).padStart(2, '0');
  $('timer').textContent = `${minutes}:${seconds}`;
}

function startTimer() {
  if (!currentTask || timerInterval !== null) return;
  secondsLeft = 60;
  renderTimer();
  timerSection.classList.remove('hidden');
  confirmButton.classList.add('hidden');
  nextButton.classList.remove('hidden');
  const finishAt = Date.now() + 60000;
  timerInterval = window.setInterval(() => {
    secondsLeft = Math.max(0, Math.ceil((finishAt - Date.now()) / 1000));
    renderTimer();
    if (secondsLeft === 0) {
      clearInterval(timerInterval);
      timerInterval = null;
      $('timerCaption').textContent = 'Время вышло! Передайте ход или выберите другой фант.';
      tg?.HapticFeedback?.notificationOccurred('success');
    }
  }, 200);
}

function stopAndNext() {
  if (selectedGender && eligible(selectedLevel,selectedGender) === 1) {
    hideTaskActions();
    $('taskKicker').textContent = 'КАРТОЧКА ПРОПУЩЕНА';
    taskDisplay.textContent = 'Других совпадений для этого игрока здесь нет. Смените игрока или колоду.';
    return;
  }
  resetTimer();
  if (selectedGender) showTask(selectedGender);
}

async function buyLevel(chosen) {
  const level = product(chosen);
  if (!['medium', 'hard'].includes(level)) return;
  const button = taskDisplay.querySelector('.purchase-cta');
  if (button) button.disabled = true;
  try {
    // Работает при запуске из Menu Button, профиля и reply-клавиатуры.
    await apiPost('/api/buy', {level});
    tg?.close();
    // В браузере без Telegram кнопки заблокированы на старте.
  } catch (error) {
    if (button) button.disabled = false;
    if (error.status === 409) {
      try {
        const data = await apiPost('/api/me');
        Object.assign(unlockedLevels, data.levels);
        Object.assign(PRICES, data.prices ?? {});
        freeAccess = Boolean(data.free_access);
        drawLevelAccess();
        if (unlockedLevels[level]) {
          await setLevel(chosen);
          return;
        }
      } catch (_) { /* Ниже покажем инструкцию. */ }
    }
    // sendData существует только при открытии из ReplyKeyboard WebApp.
    // Если HTTP-соединение пропало и нет query_id, пытаемся использовать его.
    if (!error.status && tg?.sendData && !tg.initDataUnsafe?.query_id) {
      try {
        tg.sendData(JSON.stringify({action: 'buy', level}));
        return;
      } catch (_) { /* Зависит от режима запуска клиента Telegram. */ }
    }
    taskDisplay.textContent = `Не удалось выставить счёт. Откройте чат с ботом и отправьте /buy_${level}.`;
  }
}

async function previewLevel(level) {
  if (!freeAccess || !unlockedLevels[product(level)] || $('preview').classList.contains('hidden')) return;
  const id=++currentRequest;
  const list=$('previewCards');
  list.textContent='Загружаем…';
  for (const b of $('previewLevels').children) b.setAttribute('aria-pressed',String(b.value===level));
  try {
    await loadTasks(level);
    if (id!==currentRequest) return;
    list.replaceChildren();
    for (const key of ['male','female']) {
      const title=document.createElement('h3');
      title.textContent=(key==='male'?'Для него':'Для неё')+' · '+tasks[level][key].length;
      const ol=document.createElement('ol');
      for (const card of tasks[level][key]) {
        const li=document.createElement('li');
        li.textContent=card.text;
        ol.append(li);
      }
      list.append(title,ol);
    }
  } catch(error) {
    if (id===currentRequest) list.textContent='Не удалось загрузить колоду. Откройте игру заново через /start.';
  }
}
function setupReview(data) {
  $('accessInfo').textContent='Telegram · '+data.user_id+' · '+(freeAccess?'Все 4 уровня бесплатны':'Открыто уровней: '+Object.keys(LEVEL_NAMES).filter(k=>unlockedLevels[product(k)]).length+' из 4');
  if (!freeAccess) return;
  $('review').classList.remove('hidden');
  for(const [key,name] of Object.entries(LEVEL_NAMES)) {
    const b=document.createElement('button');
    b.type='button';
    b.value=key;
    b.className='secondary';
    b.textContent=name;
    b.addEventListener('click',()=>previewLevel(key));
    $('previewLevels').append(b);
  }
  $('review').addEventListener('click',()=>{
    limits.reset();
    $('account').classList.add('hidden');
    $('limits').classList.add('hidden');
    $('preview').classList.remove('hidden');
    previewLevel('easy');
    $('preview').scrollIntoView({block:'start'});
  });
  $('exitReview').addEventListener('click',limits.reset);
}
async function init() {
  $('closeButton').addEventListener('click', () => tg?.close());
  document.querySelectorAll('[data-level]').forEach((button) => {
    button.addEventListener('click', () => setLevel(button.dataset.level));
  });
  document.querySelectorAll('[data-gender]').forEach((button) => {
    button.addEventListener('click', () => showTask(button.dataset.gender));
  });
  confirmButton.addEventListener('click', startTimer);
  $('swapButton').addEventListener('click', () => showTask(selectedGender === 'male' ? 'female' : 'male'));
  nextButton.addEventListener('click', stopAndNext);
  if (!tg?.initData) {
    fail('Откройте игру из личного чата Telegram-бота. В обычном браузере она недоступна.');
    return;
  }
  try {
    const result = await apiPost('/api/me');
    Object.assign(unlockedLevels, result.levels);
    Object.assign(PRICES, result.prices ?? {});
    freeAccess = Boolean(result.free_access);
    drawLevelAccess();
    $('status').classList.add('hidden');
    rules=result.rules;
    limits=createLimits(result.topics,pauseForLimits,playWithLimits,rules);
    setupReview(result);
    $('restart').addEventListener('click',limits.reset);
    window.addEventListener('pagehide',limits.reset);
    limits.reset();
  } catch (error) {
    if (error.status === 401) fail('Сессия Telegram недействительна или устарела. Откройте игру через бота.');
    else if (error.status === 403) fail('Сначала подтвердите возраст 18+ командой /start в личном чате бота.');
    else fail('Не удалось связаться с сервером. Проверьте соединение и откройте игру заново.');
  }
}

init();
