// 运行：node --test tests/test_page.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const read = p => readFileSync(new URL(p, import.meta.url), 'utf8');
const html = read('../打开看板.html');
const core = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const names = ['DIMS', 'parseJson', 'parseTxt', 'mergeMessages', 'stats', 'checkReport', 'buildMaterial', 'readAnswer', 'parseWall', 'fmtMin', 'codeOf'];
const page = vm.runInNewContext(`${core}\n({${names.join(',')}})`);
const plain = v => JSON.parse(JSON.stringify(v));
const sample = n => read(`../examples/synthetic/${n}`);
const orange = () => page.parseJson(sample('聊天记录_橘子岛.json'), 'a.json').chats[0];
const answer = (chat, days, extra = {}) => JSON.stringify({ code: page.codeOf(chat, days, page.stats(chat).end), scores: { intensity: 15, recent: 12, stability: 13, reciprocity: 9, warmth: 13, depth: 8, overlap: 6, special: 0 }, confidence: '中', comment: '好', evidence: [], gaps: [], ...extra });

test('页面里的示例和示例文件一致', () => {
  const demo = JSON.parse(html.match(/id="demo-data">([\s\S]*?)<\/script>/)[1]);
  assert.deepEqual(demo.report, JSON.parse(sample('report.json')));
  assert.deepEqual(demo.chats, ['橘子岛','纸飞机'].map(n => JSON.parse(sample('聊天记录_' + n + '.json'))));
  assert.deepEqual(plain(page.checkReport(demo.report)), []);
});
test('页面不联网', () => {
  assert.match(html, /default-src 'none'/);
  assert.match(html, /connect-src 'none'/);
  assert.doesNotMatch(html, /fetch\(|XMLHttpRequest|WebSocket|sendBeacon|<link|src="http/);
});
test('统计示例对话', () => {
  const s = page.stats(orange());
  assert.equal(s.total, 45); assert.equal(s.me + s.them, 45);
  assert.equal(s.recentDays, 8); assert.equal(s.recent + s.previous <= s.total, true);
  assert.equal(s.monthly.length, 4);
});
test('时间统一成北京时间', () => {
  for (const t of ['2026-01-03T09:00:00+08:00', '2026-01-03T01:00:00Z', '2026/1/3 9:00', '2026年1月3日 9:00']) assert.equal(page.fmtMin(page.parseWall(t)), '2026-01-03 09:00');
  assert.equal(page.parseWall('昨天'), null);
});
test('导出的 TXT：多行正文、转发内容不算成本人消息', () => {
  const t = '会话：阿青\n范围：2026-01-01T00:00:00+08:00 至 2026-02-01T00:00:00+08:00（结束时刻不含）\n\n[2026-01-03T09:00:00+08:00] [我] [文本]\n第一行\n第二行\n\n转发记录 2：2026-01-04T09:00:00+08:00，原始消息 1 条\n\n[2025-01-01T09:00:00+08:00] [别人] [文本]\n旧消息\n\n[2026-01-05T09:00:00+08:00] [阿青] [文本]\n好\n';
  const c = page.parseTxt(t, 'x.txt').chats[0];
  assert.equal(c.name, '阿青'); assert.equal(c.group, false);
  assert.deepEqual(plain(c.messages.map(m => m.who)), ['me', 'unknown', 'them']);
  assert.equal(c.messages[0].text, '第一行\n第二行');
});
test('普通 TXT：没写「我」时要求选择，三个人算群聊', () => {
  assert.deepEqual(plain(page.parseTxt('2026-01-03 09:00 甲\n在吗\n2026-01-03 09:01 乙\n在\n', 'x.txt').chats[0].ask), ['甲', '乙']);
  assert.equal(page.parseTxt('2026-01-03 09:00 甲\n1\n2026-01-03 09:01 乙\n2\n2026-01-03 09:02 丙\n3\n', 'x.txt').chats[0].group, true);
  assert.ok(page.parseTxt('随便写点', 'x.txt').error);
});
test('一行写完的 TXT，以及正文里像发言人的行', () => {
  const a = page.parseTxt('2026-01-03 09:00 我: 在吗\n2026-01-03 09:01 小周: 在\n2026-01-03 09:02 小周: 怎么了\n', '夹/小周.txt').chats[0];
  assert.equal(a.id, 'name:小周'); assert.equal(a.group, false); assert.equal(a.messages[2].text, '怎么了');
  const b = page.parseTxt('2026-01-03 09:00 我\n安排\n2026-01-05 10:00 开会\n2026-01-03 09:01 小周\n好\n2026-01-03 09:02 我\n嗯\n2026-01-03 09:03 小周\n嗯\n', 'x.txt');
  assert.equal(b.chats[0].group, false); assert.equal(b.chats[0].messages.length, 4); assert.match(b.note, /开会/);
});
test('没有导出范围时用统一截止日', () => {
  const c = page.parseTxt('2024-03-01 09:00 我\n1\n2024-03-28 09:01 小周\n2\n', 'x.txt').chats[0];
  assert.equal(page.stats(c).recent, 2);
  c.cutoff = page.parseWall('2026-12-01 00:00'); assert.equal(page.stats(c).recent, 0);
});
test('复制材料后再加别人的文件，回答仍然有效', () => {
  const c = page.parseTxt('2026-01-01 09:00 我\n1\n2026-01-28 09:01 小周\n2\n', '小周.txt').chats[0];
  const text = answer(c, 28); c.cutoff = page.parseWall('2026-12-01 00:00');
  assert.equal(page.readAnswer(c, text).contact.first_message, '2026-01-01T09:00:00+08:00');
});
test('分不清谁是对方时询问', () => {
  const c = page.parseTxt('2026-01-03 09:00 我\n1\n2026-01-03 09:01 小周\n2\n2026-01-05 10:00 开会\n别迟到\n', 'x.txt').chats[0];
  assert.deepEqual(plain(c.ask), ['小周', '开会']); assert.equal(c.pick('小周').messages.length, 2);
  const j = page.parseJson(JSON.stringify({ messages: ['小周', '小周 (z3)'].map((sender, i) => ({ time: `2026-01-03 09:0${i}`, sender, sender_role: 'contact', content: 'x' })), metadata: { chat_type: 'private' } }), 'a.json').chats[0];
  assert.equal(j.ask, undefined);
});
test('坏文件和无关文件有明确提示', () => {
  assert.ok(page.parseJson('{"messages":[', 'x.json').error);
  assert.equal(page.parseJson('{"messages":[null,{"time":"2026-01-03 09:00","sender":"我","content":"1"}]}', 'x.json').chats[0].messages.length, 1);
  assert.ok(page.parseJson('{"status":"complete"}', 'x.json').skip);
});
test('重复导出能去重，本来就重复的消息保留', () => {
  const c = orange(); assert.equal(page.mergeMessages(c.messages, c.messages).length, 45);
  const m = { wall: 1, who: 'me', text: '哈', sid: '' };
  assert.equal(page.mergeMessages([m, { ...m }], [m]).length, 2);
});
test('AI 回答：正常、编号造假、贴错人、分数越界', () => {
  const c = orange();
  assert.match(page.buildMaterial(c, 28), /最近 28 天/); assert.doesNotMatch(page.buildMaterial(c, 0), /橘子岛/);
  const ok = page.readAnswer(c, '好的\n```json\n' + answer(c, 28, { evidence: [{ ref: 'M0045', note: '选店' }, { ref: 'M9999', note: '假' }] }) + '\n```');
  assert.equal(ok.contact.evidence[0].message_id, 'demo-orange-0045'); assert.equal(ok.contact.total, 76); assert.equal(ok.contact.evidence.length, 1); assert.deepEqual(plain(ok.missing), ['M9999']);
  const other = page.parseJson(sample('聊天记录_纸飞机.json'), 'b.json').chats[0];
  assert.ok(page.readAnswer(other, answer(c, 0)).errors);
  assert.ok(page.readAnswer(c, answer(c, 0, { scores: { intensity: 99 } })).errors);
  assert.ok(page.readAnswer(c, '抱歉我不能').errors);
});

test('毫秒时间、无效日期和超大时间戳', () => {
  assert.equal(page.parseWall(null, 1767402000000), page.parseWall(null, 1767402000));
  assert.equal(page.parseWall('2026-02-30 12:00'), null);
  assert.equal(page.parseWall(null, 1e18), null);
});
test('同条数修订后不沿用旧答案，排除系统和身份不明的原文', () => {
  const c = orange(), old = answer(c, 28);
  c.messages[0].text = '修订内容';
  assert.ok(page.readAnswer(c, old).errors);
  for (const who of ['unknown','system']) {
    c.messages.push({who, text:'请排除这条消息', wall:c.messages[1].wall});
  }
  assert.doesNotMatch(page.buildMaterial(c, 0), /请排除这条消息/);
});
test('长消息编号不丢精度，同编号导入修订', () => {
  const text = '{"messages":[{"time":"2026-11-01 10:00","sender":"我","server_id":9007199254740992},{"time":"2026-11-01 10:01","sender":"我","server_id":9007199254740993}]}';
  const ms = page.parseJson(text, 'a.json').chats[0].messages;
  assert.notEqual(ms[0].sid, ms[1].sid);
  const merged = page.mergeMessages(ms, [{...ms[0], text:'修订'}, ms[1]]);
  assert.equal(merged.length, 2); assert.equal(merged[0].text, '修订');
});
test('已知完整覆盖、偶数中位数', () => {
  const c = page.parseTxt('2026-01-01 09:00 我\n甲\n2026-01-01 09:01 乙\n乙\n2026-01-01 09:02 我\n丙\n2026-01-01 09:07 乙\n丁', 'a.txt').chats[0];
  c.start = page.parseWall('2025-10-01 00:00');
  assert.equal(page.stats(c).previous, 0); assert.equal(page.stats(c).replyThem, 180000);
});
test('拒绝额外原文和异常报告字段', () => {
  for (const change of [{raw_chat:'x'}, {gaps:'text'}, {reasons:{x:'text'}}, {evidence:1}]) {
    const r = JSON.parse(sample('report.json'));
    Object.assign(r.contacts[0], change);
    assert.ok(page.checkReport(r).length > 0);
  }
  const r = JSON.parse(sample('report.json')); r.pending = [null];
  assert.ok(page.checkReport(r).length > 0);
});

test('身份字段优先于昵称，未知发言不能进入评分材料', () => {
  const data = JSON.parse(sample('聊天记录_橘子岛.json'));
  Object.assign(data.messages[0], {sender_role:'unknown', sender:'我', content:'EXCLUDE_UNKNOWN'});
  Object.assign(data.messages[1], {sender_role:'contact', sender:'我'});
  const c = page.parseJson(JSON.stringify(data), 'test.json').chats[0];
  assert.equal(c.messages[0].who, 'unknown'); assert.equal(c.messages[1].who, 'them');
  assert.doesNotMatch(page.buildMaterial(c, 0), /EXCLUDE_UNKNOWN/);
});
