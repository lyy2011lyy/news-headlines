[app]
title = 新闻头条
package.name = newsheadlines
package.domain = org.example
source.dir = .
source.include_exts = py,kv
version = 0.1
requirements = python3,kivy,requests,beautifulsoup4,certifi
orientation = portrait
fullscreen = 0

# 固定 p4a 到稳定版（master 默认编译 Python 3.14，会在 hostpython 的
# autoreconf 处因 libtool 缺 LT_SYS_SYMBOL_USCORE 宏而失败；v2024.01.21 用 Python 3.11.5 稳定可用）
p4a.branch = v2024.01.21

android.archs = arm64-v8a
android.api = 34
android.minapi = 21
android.accept_sdk_license = True
android.allow_backup = True
android.permissions = INTERNET

[buildozer]
log_level = 2
warn_on_root = 0
