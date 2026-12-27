// 用切韻音系推導器的函式簽名檢查新版泉州方案。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..', '..');
const { 資料, 音韻地位 } = require(path.join(root, 'data', 'vendor', 'tshet-uinh-0.15.4.umd.js'));
const code = fs.readFileSync(path.join(root, 'web', 'quanzhou_dictionary_scheme.js'), 'utf8');
const scheme = new Function('選項', '音韻地位', '字頭', 'require', code);

assert.deepEqual(scheme({}, null, '', require), []);
for (const [字頭, 描述, expected] of [
  ['學', '匣二江入', 'hak⁸'],
  ['卓', '知二江入', 'tɔk⁷'],
  ['哥', '見開一歌平', 'kɔ¹'],
]) {
  const result = scheme({}, 音韻地位.from描述(描述), 字頭, require);
  assert.equal(result, expected, 字頭);
  console.log(字頭, 描述, result);
}

let count = 0;
for (const position of 資料.iter音韻地位()) {
  const result = scheme({}, position, '', require);
  assert.match(result, /[¹²³⁴⁵⁶⁷⁸]$/u, position.描述);
  count++;
}
assert.equal(count, 3804);
console.log(count + ' 個音韻地位可完成推導。');
