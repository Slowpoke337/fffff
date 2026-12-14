const demo = [
  { id: 1, title: { en: 'Reproduce the session bug', zh: '复现会话故障' }, dependsOn: [], done: false },
  { id: 2, title: { en: 'Fix session renewal', zh: '修复会话续期' }, dependsOn: [1], done: false },
  { id: 3, title: { en: 'Add a regression test', zh: '添加回归测试' }, dependsOn: [2], done: false },
  { id: 4, title: { en: 'Write acceptance criteria', zh: '编写验收标准' }, dependsOn: [], done: true },
  { id: 5, title: { en: 'Review the migration plan', zh: '审查迁移方案' }, dependsOn: [4], done: false },
];

function unmetDependencies(tasks, task) {
  return task.dependsOn.filter(id => !tasks.some(candidate => candidate.id === id && candidate.done));
}
function status(tasks, task) {
  return task.done ? 'done' : unmetDependencies(tasks, task).length ? 'blocked' : 'ready';
}
function complete(tasks, id) {
  const task = tasks.find(candidate => candidate.id === id);
  if (!task || status(tasks, task) !== 'ready') return tasks;
  return tasks.map(candidate => candidate.id === id ? { ...candidate, done: true } : candidate);
}
module.exports = { demo, unmetDependencies, status, complete };
