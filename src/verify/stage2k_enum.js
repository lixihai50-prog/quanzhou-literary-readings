// Dump every syllable the real tshet-uinh engine knows (母,呼,等,類,韻,聲,攝,清濁)
// to data/processed/tshet_enum.json — used by Python to validate rule-table pruning and
// by the JS/Python parity test.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const T = require(path.join(ROOT, 'data', 'vendor', 'tshet-uinh-0.15.4.umd.js'));
const { 資料 } = T;

const out = [];
for (const p of 資料.iter音韻地位()) {
  out.push({ 母: p.母, 呼: p.呼 ?? null, 等: p.等 ?? null, 類: p.類 ?? null,
             韻: p.韻, 聲: p.聲, 攝: p.攝, 清濁: p.清濁 });
}
const outputDir = path.join(ROOT, 'data', 'processed');
fs.mkdirSync(outputDir, { recursive: true });
fs.writeFileSync(path.join(outputDir, 'tshet_enum.json'),
                 JSON.stringify(out), 'utf8');
console.log('wrote', out.length, 'syllables');
const c = {}; for (const r of out) c[r.呼] = (c[r.呼] || 0) + 1;
console.log('呼 distribution:', c);
