# 开发任务面板

[English](README.md)

这是开发任务跟踪器的移动端起步项目，使用 Expo 和 React Native。默认显示英语，点击 **中文** 切换。可按状态筛选示例任务，完成前置任务后解锁后续任务。点击 **重置演示** 可以恢复示例。应用完全重启后不保留修改。

## 本地运行

使用 Node.js 22.13 或更高版本。在仓库根目录执行：

```sh
cd mobile
npm install
npm start
```

在兼容的 Android 版 Expo Go 中扫描二维码，或在模拟器中运行。如果应用商店里的版本使用了不同的 SDK，请参阅 [Expo 兼容性说明](https://docs.expo.dev/troubleshooting/expo-go-version-mismatch/)。无需机器人令牌或 API 凭据。

在此目录运行 `npm test`，无需设备即可测试任务状态变化。

## 项目范围

任务保存在内存中，不读取机器人的数据库。不提供登录、同步、仓库扫描或作业执行功能。界面位于 `App.js`，示例数据和依赖规则位于 `board.cjs`。未来可先定义需要身份验证的任务接口，再替换示例数据源。
