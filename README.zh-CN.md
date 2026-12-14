# Telegram 开发任务机器人

[English](README.md)

把缺陷或新功能拆成按顺序完成的开发任务。机器人记录依赖，告诉你哪些任务可以开始。它不会自行修改代码或部署。

## 示例

```text
/lang zh
/dev bug 登录页面卡住
/ready
/done 1
/ready
```

缺陷流程依次包含复现、修复、回归测试和部署验证。功能流程从确定验收标准开始。请使用机器人实际返回的任务编号。

| 命令 | 用途 |
| --- | --- |
| `/dev bug <标题>` / `/dev feature <标题>` | 创建四个有关联的开发任务 |
| `/task <标题>` | 添加单个任务 |
| `/depends 2 1` / `/unlink 2 1` | 添加或移除任务 #2 对任务 #1 的依赖 |
| `/tasks [页码]` / `/ready [页码]` | 查看未完成或可开始的任务 |
| `/done 1` | 完成任务 #1 |
| `/lang zh` / `/lang en` | 切换简体中文或英语（默认） |
| `/start`、`/help`、`/ping` | 开始、查看帮助、检查状态 |

## 在本地运行

需要 **Python 3.10+**，无需安装第三方库。向 [@BotFather](https://t.me/BotFather) 发送 `/newbot` 获取令牌，在项目目录打开终端。不要提交令牌。

**Linux / macOS（Bash）：**

```bash
read -rsp 'Bot token: ' TELEGRAM_BOT_TOKEN; echo
export TELEGRAM_BOT_TOKEN
python3 bot.py
```

**Windows（PowerShell 7）：**

```powershell
$env:TELEGRAM_BOT_TOKEN = Read-Host "Bot token" -MaskInput
python bot.py
```

在与机器人的私聊中发送 `/start`。一个令牌只运行一个实例；本项目使用[长轮询](https://core.telegram.org/bots/api#getupdates)，不使用 webhook。按 Ctrl+C 停止。

任务和语言设置保存在本地 SQLite 数据库中，默认文件为 `tasks.sqlite3`，可通过 `TASK_BOT_DB` 修改。每位用户最多可保存 500 个任务，任务列表互相隔离。切换语言不会修改已保存的标题。请勿在任务中发送敏感信息，也不要将数据库提交到 Git。

运行测试：`python -m unittest -v`。测试不使用真实令牌。

## 原型：变更影响分析台

[下载原型文件](prototypes/change-impact.html)，在浏览器中打开。可切换三个虚构变更，查看预设的受影响组件、风险和建议检查。此原型可离线运行，不扫描真实仓库，不访问网络，也不连接 Telegram。

## 移动端原型

[查看移动端项目](mobile/README.zh-CN.md)。原型提供双语任务面板和示例依赖，独立于 Telegram 机器人运行。
