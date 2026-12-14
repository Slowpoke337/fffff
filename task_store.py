"""Хранилище задач и зависимостей без внешних сервисов."""

from contextlib import contextmanager, closing
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    owner INTEGER NOT NULL,
    id INTEGER NOT NULL,
    title TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    source INTEGER,
    PRIMARY KEY (owner, id),
    UNIQUE (owner, source)
);
CREATE TABLE IF NOT EXISTS dependencies (
    owner INTEGER NOT NULL,
    task INTEGER NOT NULL,
    prerequisite INTEGER NOT NULL,
    PRIMARY KEY (owner, task, prerequisite),
    FOREIGN KEY (owner, task) REFERENCES tasks(owner, id),
    FOREIGN KEY (owner, prerequisite) REFERENCES tasks(owner, id)
);
"""
BLOCKERS = """
SELECT d.prerequisite
FROM dependencies AS d
JOIN tasks AS p ON p.owner = d.owner AND p.id = d.prerequisite
WHERE d.owner = ? AND d.task = ? AND p.done = 0
ORDER BY d.prerequisite
"""


class TaskError(ValueError):
    """Сообщение об ошибке, которое можно показать пользователю."""


class TaskStore:
    def __init__(self, path):
        self.path = path
        with self.session() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def session(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db

    @staticmethod
    def _get(db, owner, task):
        row = db.execute(
            "SELECT done FROM tasks WHERE owner = ? AND id = ?", (owner, task)
        ).fetchone()
        if row is None:
            raise TaskError(f"Задача #{task} не найдена.")
        return bool(row[0])

    def add(self, owner, title, source=None):
        title = " ".join(title.split())
        if not title or len(title) > 160:
            raise TaskError("Напиши задачу длиной от 1 до 160 символов.")
        with self.session(write=True) as db:
            if source is not None:
                saved = db.execute(
                    "SELECT id FROM tasks WHERE owner = ? AND source = ?", (owner, source)
                ).fetchone()
                if saved:
                    return saved[0]
            task = db.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM tasks WHERE owner = ?", (owner,)
            ).fetchone()[0]
            if task > 500:
                raise TaskError("В этой версии можно сохранить не больше 500 задач.")
            db.execute(
                "INSERT INTO tasks(owner,id,title,source) VALUES (?,?,?,?)", (owner, task, title, source)
            )
            return task

    def depend(self, owner, task, prerequisite):
        with self.session(write=True) as db:
            if self._get(db, owner, task):
                raise TaskError("Нельзя менять зависимости выполненной задачи.")
            self._get(db, owner, prerequisite)
            cycle = db.execute(
                """WITH RECURSIVE needed(id) AS (
                    SELECT ?
                    UNION
                    SELECT d.prerequisite FROM dependencies AS d
                    JOIN needed AS n ON n.id = d.task
                    WHERE d.owner = ?
                ) SELECT 1 FROM needed WHERE id = ?""",
                (prerequisite, owner, task),
            ).fetchone()
            if cycle:
                raise TaskError("Эта связь создаст замкнутый круг зависимостей.")
            db.execute(
                "INSERT OR IGNORE INTO dependencies VALUES (?, ?, ?)", (owner, task, prerequisite)
            )

    def unbind(self, owner, task, prerequisite):
        with self.session(write=True) as db:
            if self._get(db, owner, task):
                raise TaskError("Нельзя менять зависимости выполненной задачи.")
            row = db.execute(
                "DELETE FROM dependencies WHERE owner = ? AND task = ? AND prerequisite = ?",
                (owner, task, prerequisite),
            )
            if row.rowcount == 0:
                raise TaskError("У этой задачи нет такой зависимости.")

    def done(self, owner, task):
        with self.session(write=True) as db:
            if self._get(db, owner, task):
                return
            blockers = [row[0] for row in db.execute(BLOCKERS, (owner, task))]
            if blockers:
                first = ", ".join(f"#{n}" for n in blockers[:8])
                extra = f" и ещё {len(blockers) - 8}" if len(blockers) > 8 else ""
                raise TaskError(f"Сначала завершить: {first}{extra}.")
            db.execute("UPDATE tasks SET done = 1 WHERE owner = ? AND id = ?", (owner, task))

    def current(self, owner, *, ready=False, page=1):
        """До 10 активных задач, их первое препятствие и признак продолжения."""
        with self.session() as db:
            rows = db.execute(
                """WITH active AS (
                    SELECT t.id, t.title, (
                        SELECT MIN(d.prerequisite) FROM dependencies AS d
                        JOIN tasks AS p ON p.owner = d.owner AND p.id = d.prerequisite
                        WHERE d.owner = t.owner AND d.task = t.id AND p.done = 0
                    ) AS blocker FROM tasks AS t WHERE t.owner = ? AND t.done = 0
                )
                SELECT id, title, blocker FROM active
                WHERE ? = 0 OR blocker IS NULL ORDER BY id LIMIT 11 OFFSET ?""",
                (owner, ready, (page - 1) * 10),
            ).fetchall()
        return rows[:10], len(rows) > 10
