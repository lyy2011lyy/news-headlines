[app]
title = 新闻头条
package.name = newsheadlines
package.domain = org.example
source.dir = .
source.include_exts = py,kv
version = 0.1
requirements = python3==3.12,kivy,requests,beautifulsoup4,certifi
orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 0

[android]
archs = arm64-v8a
android.api = 35
android.minapi = 21
android.accept_sdk_license = True
android.allow_backup = True
android.permissions = INTERNET
p4a.bootstrap = sdl2
