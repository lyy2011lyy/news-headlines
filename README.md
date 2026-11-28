# 新闻头条 App（News Headlines）

一个用 Kivy 编写的安卓新闻抓取应用，内嵌 Python 3.12 运行环境。

## 功能

- **内置四站**：点「刷新四站」自动抓取澎湃新闻、联合早报、中国新闻网、界面新闻的首页头条。
- **任意网址抓取**：输入任意网址，App 会自动启发式识别该页面的头条标题和链接。
- **点击跳转**：点任意头条，用手机浏览器打开原文。

## 文件

| 文件 | 作用 |
| ---- | ---- |
| `main.py` | Kivy 界面（列表、刷新、输入框、点击跳转） |
| `scraper.py` | 抓取逻辑（四站精确提取 + 任意网址启发式） |
| `newsapp.kv` | 界面布局 |
| `buildozer.spec` | 打包配置（Python 3.12 + Kivy + requests + bs4） |
| `.github/workflows/build-apk.yml` | GitHub Actions 自动构建 APK |

## 构建 APK

本仓库推送后，GitHub Actions 会在 x86_64 服务器上自动编译，产物在
**Actions → 构建完成的 run → Artifacts** 里下载。

本地构建（需要 x86_64 机器）：

```bash
pip install buildozer cython
buildozer android debug
```

> 注意：安卓 SDK 的 aapt2/aidl 等打包工具只提供 x86-64 版本，
> 因此**无法在 aarch64（如树莓派、手机 proot）上原生构建**，请在电脑或 CI 上构建。
