# -*- coding: utf-8 -*-
"""新闻头条 App：内置四站 + 输入任意网址抓取。"""

import threading
from urllib.parse import urlparse

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.recycleview import RecycleView
from kivy.uix.behaviors import ButtonBehavior
from kivy.properties import StringProperty
from kivy.clock import Clock

import scraper


def open_url(url):
    """在手机浏览器 / 桌面浏览器打开链接。"""
    try:
        import webbrowser
        webbrowser.open(url)
        return
    except Exception:
        pass
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        activity = autoclass("org.kivy.android.PythonActivity")
        i = Intent(Intent.ACTION_VIEW, Uri.parse(url))
        activity.mActivity.startActivity(i)
    except Exception:
        pass


class HeadlineItem(ButtonBehavior, BoxLayout):
    source = StringProperty("")
    title = StringProperty("")
    url = StringProperty("")

    def on_release(self):
        if self.url:
            open_url(self.url)


class HeadlineList(RecycleView):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.data = []


class Root(BoxLayout):
    status = StringProperty("就绪")

    def refresh(self):
        self.status = "正在抓取四个站点…"
        self.ids.list.data = []
        threading.Thread(target=self._worker_builtin, daemon=True).start()

    def grab_custom(self):
        url = self.ids.url_input.text.strip()
        if not url:
            self.status = "请输入网址"
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        self.status = "正在抓取 " + urlparse(url).netloc + " …"
        threading.Thread(target=self._worker_custom, args=(url,), daemon=True).start()

    def _worker_builtin(self):
        rows = []
        for site in scraper.BUILTIN_SITES:
            try:
                html = scraper.fetch_html(site["url"])
                items = scraper.extract_items(html, site["url"], site.get("href_pattern"))
                rows += [(site["name"], t, u) for t, u in items]
            except Exception as e:
                rows.append((site["name"], "[抓取失败] " + str(e), ""))
        Clock.schedule_once(lambda dt: self._apply(rows), 0)

    def _worker_custom(self, url):
        rows = []
        src = urlparse(url).netloc or url
        try:
            html = scraper.fetch_html(url)
            items = scraper.extract_items(html, url, None)
            rows += [(src, t, u) for t, u in items]
        except Exception as e:
            rows.append((src, "[抓取失败] " + str(e), ""))
        Clock.schedule_once(lambda dt: self._apply(rows), 0)

    def _apply(self, rows):
        self.ids.list.data = [{"source": s, "title": t, "url": u} for s, t, u in rows]
        n = sum(1 for _, _, u in rows if u)
        self.status = "共抓到 %d 条" % n


class NewsApp(App):
    def build(self):
        return Root()


if __name__ == "__main__":
    NewsApp().run()
