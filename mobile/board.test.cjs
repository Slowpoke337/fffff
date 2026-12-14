const test = require('node:test');
const assert = require('node:assert/strict');
const { demo, status, complete, unmetDependencies } = require('./board.cjs');

test('demo covers ready, blocked, and completed states', () => {
  assert.deepEqual(demo.map(task => status(demo, task)), ['ready', 'blocked', 'blocked', 'done', 'ready']);
});
test('completion unlocks the next task but not the entire chain', () => {
  const next = complete(demo, 1);
  assert.equal(status(next, next[0]), 'done');
  assert.equal(status(next, next[1]), 'ready');
  assert.equal(status(next, next[2]), 'blocked');
  assert.equal(demo[0].done, false);
});
test('blocked, unknown, and completed task actions are no-ops', () => {
  for (const id of [2, 4, 99]) assert.equal(complete(demo, id), demo);
});
test('missing prerequisites never unlock a task', () => {
  const task = { id: 8, dependsOn: [7], done: false };
  assert.deepEqual(unmetDependencies([task], task), [7]);
  assert.equal(complete([task], 8)[0].done, false);
});
test('every demo title is available in both languages', () => {
  for (const task of demo) {
    assert.ok(task.title.en.trim());
    assert.match(task.title.zh, /\p{Script=Han}/u);
  }
});
