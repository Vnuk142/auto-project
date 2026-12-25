// node tests/stars_ui.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('web/app.js','utf8');
async function run(status, granted) {
  let opened = 0, checks = 0, invoices = 0;
  const button = {};
  const ctx = {
    tg: {isVersionAtLeast: () => true, openInvoice: (url, cb) => cb(status)},
    taskDisplay: {querySelector: () => button, append: () => {}},
    document: {createElement: () => ({})},
    lockedPromptLevel: 'medium', unlockedLevels: {}, PRICES: {},
    setTimeout: cb => cb(), drawLevelAccess: () => {},
    setLevel: async () => { opened++; },
    apiPost: async url => {
      if (url === '/api/buy') {
        invoices++;
        return {invoice_url:'https://t.me/$test'};
      }
      checks++;
      return {levels:{medium:granted && checks === 2}};
    }
  };
  vm.runInNewContext(source.slice(source.indexOf('let buying'), source.indexOf('async function init()')),ctx);
  await Promise.all([ctx.buyLevel('medium'),ctx.buyLevel('medium')]);
  assert.equal(invoices,1);
  assert.equal(opened,granted && status !== 'cancelled' ? 1 : 0);
  assert.equal(button.disabled,false);
}
Promise.all([run('paid',true),run('paid',false),run('pending',true),run('cancelled',false)])
  .then(() => console.log('4 UI checks passed'));
