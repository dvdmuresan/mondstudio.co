// Writes the Work grid into work/index.html by running the real v2-pages.js render against a minimal DOM,
// so the static links and the JavaScript interface come from one template and one data source.
const fs = require('fs');
const vm = require('vm');
const root = process.argv[2];
const read = (p) => fs.readFileSync(`${root}/${p}`, 'utf8');
const element = () => ({ innerHTML: '', textContent: '', hidden: false, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] });
const nodes = {};
for (const id of ['#work-grid', '#work-list', '#work-list tbody', '#work-filters', '#work-status', '#work-empty', '#work-peek']) nodes[id] = element();
const window = { addEventListener() {} };
const sandbox = {
  window, addEventListener() {},
  matchMedia: () => ({ matches: false }),
  document: { body: { dataset: { root: '/' } }, documentElement: { classList: { contains: () => false } }, querySelector: (s) => nodes[s] || null, querySelectorAll: () => [] },
};
vm.createContext(sandbox);
vm.runInContext(read('assets/js/work-taxonomy.js'), sandbox);
vm.runInContext(read('assets/site/v2-pages.js'), sandbox);
const grid = nodes['#work-grid'].innerHTML;
if (!grid.includes('href="/megamontaj/"')) throw new Error('prerender produced no project links');
const file = `${root}/work/index.html`;
const html = read('work/index.html');
const empty = '<div class="work-grid" id="work-grid"></div>';
if (!html.includes(empty)) throw new Error('work grid placeholder missing');
fs.writeFileSync(file, html.replace(empty, () => `<div class="work-grid" id="work-grid">${grid}</div>`));
