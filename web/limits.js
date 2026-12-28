'use strict';
// Deliberately keep selections off the network and out of persistent storage.
function createLimits(schema, onPause, onReady, rules) {
  const used = new Set(Object.values(rules).flatMap(group=>Object.values(group).flat(2)));
  const panel = document.getElementById('limits');
  const answers = [new Set(), new Set()];
  let ready = false;
  function element(tag, label, cls) {
    const el = document.createElement(tag);
    if (label) el.textContent = label;
    if (cls) el.className = cls;
    return el;
  }
  function button(label, fn, cls='primary') {
    const el = element('button', label, cls);
    el.type = 'button';
    el.addEventListener('click', fn);
    return el;
  }
  function top() {
    const account=document.getElementById('account');
    (account.classList.contains('hidden') ? panel : account).scrollIntoView({block:'start'});
  }
  function handoff(i) {
    document.getElementById('account').classList.toggle('hidden', i!==0);
    panel.replaceChildren(
      element('p', 'АНКЕТА ' + (i+1) + ' ИЗ 2', 'eyebrow'),
      element('h2', i ? 'Передайте телефон ей' : 'Передайте телефон ему'),
      element('p', 'Отвечайте по очереди, каждый за себя. Отметьте только то, что подходит сегодня. Без двух согласий карточка не выпадет.'),
      element('p', 'Ответы хранятся только до перезагрузки игры. По заданиям можно догадаться о совпадениях.'),
      button(i ? 'Я готова ответить' : 'Я готов ответить', () => ask(i)));
    top();
  }
  function ask(i) {
    document.getElementById('account').classList.add('hidden');
    panel.replaceChildren(element('p',i ? 'ДЛЯ НЕЁ · 2 / 2' : 'ДЛЯ НЕГО · 1 / 2','eyebrow'),
      element('h2','Что мне подходит сегодня?'),
      element('p','Пустое поле означает «нет». Можно оставить всё пустым. В парных вопросах выберите каждую роль отдельно.'));
    const form = element('div');
    function option(id, label) {
      if (!used.has(id)) return;
      const row = element('label');
      const box = element('input');
      box.type = 'checkbox';
      box.autocomplete = 'off';
      box.value = id;
      row.append(box, element('span',label));
      form.append(row);
    }
    form.append(element('h3','Общие темы'));
    for (const [k,v] of Object.entries(schema.shared)) option(k,v);
    form.append(element('h3','Конкретные практики'));
    for (const [k,v] of Object.entries(schema.fixed)) option(k,v[i]);
    form.append(element('h3','Моя роль'));
    for (const [k,v] of Object.entries(schema.directed)) {
      option(k+(i?'F':'M'),v[0]);
      option(k+(i?'M':'F'),v[1]);
    }
    const boxes = Array.from(form.querySelectorAll('input'));
    const controls = element('div', '', 'bulk');
    const counter = element('span', '', 'count');
    counter.setAttribute('aria-live', 'polite');
    function updateCount() {
      counter.textContent = 'Выбрано ' + boxes.filter(box=>box.checked).length + ' из ' + boxes.length;
    }
    function mark(value) {
      boxes.forEach(box=>{box.checked=value;});
      updateCount();
    }
    form.addEventListener('change', updateCount);
    controls.append(button('Отметить всё',()=>mark(true),'primary'),
                    button('Снять всё',()=>mark(false),'secondary'), counter);
    updateCount();
    panel.append(controls, form,element('p','Любую карточку можно пропустить. Если кто-то передумал, остановите игру и заполните анкеты заново.'),
      button(i ? 'Скрыть ответы и начать' : 'Скрыть ответы и передать телефон', () => {
        answers[i] = new Set([...form.querySelectorAll('input:checked')].map(box=>box.value));
        panel.replaceChildren();
        if (!i) return handoff(1);
        ready = true;
        panel.classList.add('hidden');
        onReady();
      }));
    top();
  }
  function reset() {
    ready = false;
    answers.forEach(a=>a.clear());
    onPause();
    panel.classList.remove('hidden');
    handoff(0);
  }
  function allows(card) {
    return ready && Array.isArray(card?.tags) && card.tags.length>0 &&
      card.tags.every(tag=>answers.every(a=>a.has(tag)));
  }
  return {reset, allows, active:()=>ready};
}
