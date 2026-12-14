"""English (default) and Simplified Chinese user-facing text."""

TEXT = {
    "intro": [
        "Break development work into tasks and see what is ready to start.",
        "将开发工作拆分成任务，查看哪些任务可以开始。"
    ],
    "help": [
        "Development tasks:\n/dev bug <title> — plan a bug fix\n/dev feature <title> — plan a feature\n/task <title> — add one task\n/depends 2 1 — make #2 wait for #1\n/unlink 2 1 — remove that dependency\n/tasks [page] — list open tasks\n/ready [page] — list unblocked tasks\n/done 1 — complete #1\n/lang en or /lang zh — change language\n/ping — check the bot",
        "开发任务：\n/dev bug <标题> — 制定缺陷修复计划\n/dev feature <标题> — 制定功能开发计划\n/task <标题> — 添加单个任务\n/depends 2 1 — 任务 #2 等待任务 #1\n/unlink 2 1 — 移除该依赖\n/tasks [页码] — 查看未完成任务\n/ready [页码] — 查看可开始的任务\n/done 1 — 完成任务 #1\n/lang en 或 /lang zh — 切换语言\n/ping — 检查机器人状态"
    ],
    "ping": [
        "Bot is online.",
        "机器人在线。"
    ],
    "private": [
        "Open a private chat with the bot to manage your tasks.",
        "请在与机器人的私聊中管理任务。"
    ],
    "language": [
        "Language: English.",
        "语言：简体中文。"
    ],
    "lang_usage": [
        "Choose a language: /lang en or /lang zh.",
        "请选择语言：/lang en 或 /lang zh。"
    ],
    "example": [
        "Example: {command}",
        "示例：{command}"
    ],
    "dev_example": [
        "Examples: /dev bug Login fails or /dev feature CSV export",
        "示例：/dev bug 登录失败 或 /dev feature 导出 CSV"
    ],
    "created": [
        "Created {count} linked development tasks:\n{steps}",
        "已创建 {count} 个有依赖关系的开发任务：\n{steps}"
    ],
    "bug_steps": [
        [
            "Reproduce the bug",
            "Fix the cause",
            "Run a regression test",
            "Deploy and verify the fix"
        ],
        [
            "复现缺陷",
            "修复根因",
            "运行回归测试",
            "部署并验证修复"
        ]
    ],
    "feature_steps": [
        [
            "Define acceptance criteria",
            "Implement the feature",
            "Test and review the change",
            "Release and verify the feature"
        ],
        [
            "确定验收标准",
            "实现功能",
            "测试并审查变更",
            "发布并验证功能"
        ]
    ],
    "added": [
        "Task #{task} added.",
        "已添加任务 #{task}。"
    ],
    "empty_page": [
        "No tasks on this page.",
        "此页没有任务。"
    ],
    "empty_ready": [
        "No unblocked tasks yet.",
        "暂无可开始的任务。"
    ],
    "empty_tasks": [
        "No open tasks.",
        "没有未完成的任务。"
    ],
    "waiting": [
        " (waiting for #{blocker})",
        "（等待任务 #{blocker}）"
    ],
    "next_page": [
        "Next page: {command}",
        "下一页：{command}"
    ],
    "done": [
        "Task #{task} completed.",
        "任务 #{task} 已完成。"
    ],
    "unlinked": [
        "Removed the dependency from #{task} to #{pre}.",
        "已移除任务 #{task} 对任务 #{pre} 的依赖。"
    ],
    "linked": [
        "Task #{task} depends on #{pre}.",
        "任务 #{task} 依赖任务 #{pre}。"
    ],
    "store_error": [
        "Task storage is unavailable. Try again later.",
        "任务存储暂不可用，请稍后重试。"
    ],
    "missing": [
        "Task #{task} was not found.",
        "未找到任务 #{task}。"
    ],
    "title_length": [
        "Enter a task title with 1–160 characters.",
        "请输入 1 至 160 个字符的任务标题。"
    ],
    "dev_title_length": [
        "Enter a development task title with 1–120 characters.",
        "请输入 1 至 120 个字符的开发任务标题。"
    ],
    "task_limit": [
        "This version stores up to 500 tasks per user.",
        "此版本每位用户最多可保存 500 个任务。"
    ],
    "closed": [
        "You cannot edit dependencies for a completed task.",
        "无法修改已完成任务的依赖。"
    ],
    "cycle": [
        "That would create a dependency cycle.",
        "该操作会造成循环依赖。"
    ],
    "no_dependency": [
        "That dependency does not exist.",
        "该依赖不存在。"
    ],
    "blockers": [
        "Complete these first: {tasks}{extra}.",
        "请先完成：{tasks}{extra}。"
    ],
    "extra": [
        " and {count} more",
        "，另有 {count} 个"
    ]
}


def translate(lang, key, **values):
    return TEXT[key][lang == "zh"].format(**values)
