# Dev Task Board

[简体中文](README.zh-CN.md)

An Expo / React Native starter for a mobile companion to the development task tracker. English is the default; tap **中文** to switch. Filter the sample tasks by status and mark a ready task done to unlock its dependents. **Reset demo** restores the samples. Nothing is retained after a full restart.

## Run locally

Use Node.js 22.13 or later. From the repository root:

```sh
cd mobile
npm install
npm start
```

Open the QR code in a compatible Android Expo Go build, or run the project in an emulator. See [Expo's compatibility guide](https://docs.expo.dev/troubleshooting/expo-go-version-mismatch/) if the store version uses a different SDK. No bot token or API credentials are required.

Run `npm test` in this directory to test task transitions without a device.

## Scope

The board uses in-memory samples, not the bot's database. It does not sign in, sync, scan repositories, or run jobs. The screen is in `App.js`; the demo data and dependency rules are in `board.cjs`. A later integration should define an authenticated task API before replacing the sample source.
