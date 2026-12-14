import React, { useState } from 'react';
import { Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { complete, demo, status, unmetDependencies } from './board.cjs';

const copy = {
  en: { demo: 'OFFLINE DEMO', title: 'Dev Task Board', detail: 'See what is ready to start, and what needs to happen first.', all: 'All', ready: 'Ready', blocked: 'Blocked', done: 'Done', needs: 'Waiting for', finish: 'Mark done', reset: 'Reset demo', empty: 'No tasks in this view.', language: 'Switch to Simplified Chinese' },
  zh: { demo: '离线演示', title: '开发任务面板', detail: '查看哪些任务可以开始，以及哪些任务需要先完成。', all: '全部', ready: '可开始', blocked: '待解锁', done: '已完成', needs: '等待完成', finish: '标记为完成', reset: '重置演示', empty: '此视图没有任务。', language: '切换到英语' },
};
const filters = ['all', 'ready', 'blocked', 'done'];
const colors = { ready: '#166449', blocked: '#80511b', done: '#4e5974' };

function Board() {
  const [tasks, setTasks] = useState(demo);
  const [language, setLanguage] = useState('en');
  const [filter, setFilter] = useState('all');
  const t = copy[language];
  const visible = tasks.filter(task => filter === 'all' || status(tasks, task) === filter);

  return (
    <SafeAreaView style={s.page}>
      <StatusBar barStyle="dark-content" />
      <ScrollView contentContainerStyle={s.content}>
        <View style={s.row}>
          <Text style={s.eyebrow}>{t.demo}</Text>
          <Pressable style={s.chip} accessibilityRole="button" accessibilityLabel={t.language}
            onPress={() => setLanguage(value => value === 'en' ? 'zh' : 'en')}>
            <Text style={s.chipText}>{language === 'en' ? '中文' : 'English'}</Text>
          </Pressable>
        </View>
        <Text accessibilityRole="header" style={s.title}>{t.title}</Text>
        <Text style={s.detail}>{t.detail}</Text>
        <View style={s.row}>
          {filters.map(key => (
            <Pressable key={key} accessibilityRole="button" accessibilityState={{ selected: filter === key }}
              style={[s.chip, filter === key && s.selected]} onPress={() => setFilter(key)}>
              <Text style={[s.chipText, filter === key && s.selectedText]}>{t[key]}</Text>
            </Pressable>
          ))}
        </View>
        {visible.length === 0 && <Text style={s.detail}>{t.empty}</Text>}
        {visible.map(task => {
          const state = status(tasks, task);
          const waiting = unmetDependencies(tasks, task).map(id =>
            tasks.find(item => item.id === id)?.title[language] ?? '#' + id
          );
          return (
            <View style={s.card} key={task.id}>
              <Text style={[s.badge, { color: colors[state] }]}>{t[state]}</Text>
              <Text style={s.task}>{task.title[language]}</Text>
              {waiting.length > 0 && <Text style={s.detail}>{t.needs}: {waiting.join(language === 'zh' ? '、' : ', ')}</Text>}
              {state === 'ready' && (
                <Pressable style={[s.chip, s.selected, s.action]} accessibilityRole="button"
                  accessibilityLabel={t.finish + ': ' + task.title[language]}
                  onPress={() => setTasks(current => complete(current, task.id))}>
                  <Text style={[s.chipText, s.selectedText]}>{t.finish}</Text>
                </Pressable>
              )}
            </View>
          );
        })}
        <Pressable style={[s.chip, s.action]} accessibilityRole="button"
          onPress={() => { setTasks(demo); setFilter('all'); }}>
          <Text style={s.chipText}>{t.reset}</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

export default function App() {
  return <SafeAreaProvider><Board /></SafeAreaProvider>;
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#f0f3f8' },
  content: { padding: 20, gap: 14, width: '100%', maxWidth: 620, alignSelf: 'center' },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center', justifyContent: 'space-between' },
  eyebrow: { color: '#315286', fontSize: 13, fontWeight: '700', letterSpacing: 1 },
  title: { color: '#142340', fontSize: 34, fontWeight: '800' },
  detail: { color: '#40516a', fontSize: 15 },
  chip: { backgroundColor: '#e1e9f5', paddingHorizontal: 13, paddingVertical: 9, minHeight: 44, justifyContent: 'center', borderRadius: 12 },
  chipText: { color: '#203d64', fontWeight: '700' },
  selected: { backgroundColor: '#214d87' },
  selectedText: { color: '#fff' },
  card: { backgroundColor: '#fff', borderRadius: 15, padding: 16, gap: 7, borderWidth: 1, borderColor: '#dce4ef' },
  task: { color: '#142340', fontWeight: '700', fontSize: 19 },
  badge: { fontWeight: '700', fontSize: 14 },
  action: { alignSelf: 'flex-start' },
});
