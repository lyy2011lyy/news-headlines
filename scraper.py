# -*- coding: utf-8 -*-
"""新闻抓取核心：只用 Python 标准库（urllib + html.parser），
不依赖 requests/bs4 等第三方包，确保能被打进 APK。"""

import random
import re
import ssl
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# 安卓上没有系统 CA 证书，HTTPS 校验会失败；用不验证证书的上下文（个人读新闻够用）
_SSL_CTX = ssl._create_unverified_context()

TIMEOUT = 15
MAX_RETRIES = 2

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
]

BUILTIN_SITES = [
    {
        "name": "澎湃新闻",
        "url": "https://www.thepaper.cn/",
        "href_pattern": r"newsDetail_forward_\d+",
    },
    {
        "name": "联合早报",
        "url": "https://www.zaobao.com.sg/",
        "href_pattern": r"story\d{8}-\d+",
    },
    {
        "name": "中国新闻网",
        "url": "https://www.chinanews.com.cn/",
        "href_pattern": r"\d{4}/\d{2}-\d{2}/\d+\.shtml",
    },
    {
        "name": "界面新闻",
        "url": "https://www.jiemian.com/",
        "href_pattern": r"article/\d+\.html",
    },
]


def _headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }


def fetch_html(url):
    """抓取页面 HTML 字符串，带重试与异常处理；失败抛 RuntimeError。"""
    last_err = None
    for _ in range(MAX_RETRIES):
        try:
            req = Request(url, headers=_headers())
            resp = urlopen(req, timeout=TIMEOUT, context=_SSL_CTX)
            data = resp.read()
            # 编码：优先响应头 charset，其次 utf-8，再 gb18030 兜底
            enc = "utf-8"
            ct = resp.headers.get("Content-Type", "")
            m = re.search(r"charset=([\w-]+)", ct, re.I)
            if m:
                enc = m.group(1)
            for e in (enc, "utf-8", "gb18030"):
                try:
                    return data.decode(e)
                except (UnicodeDecodeError, LookupError):
                    continue
            return data.decode("utf-8", errors="replace")
        except (HTTPError, URLError, OSError) as e:
            last_err = e
    raise RuntimeError(f"抓取失败：{last_err}")


class _LinkExtractor(HTMLParser):
    """提取所有 <a href=...>标题</a>，返回 [(标题, href), ...]。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self._cur = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._cur = {"href": dict(attrs).get("href", ""), "text": []}

    def handle_data(self, data):
        if self._cur is not None:
            self._cur["text"].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._cur is not None:
            title = "".join(self._cur["text"]).strip()
            self.links.append((title, self._cur["href"]))
            self._cur = None


def _all_links(html):
    p = _LinkExtractor()
    p.feed(html)
    return p.links


def _extract_by_pattern(html, base_url, pattern):
    pat = re.compile(pattern)
    seen, items = set(), []
    for title, href in _all_links(html):
        if not pat.search(href):
            continue
        if len(title) < 6:
            continue
        url = urljoin(base_url, href.split("?", 1)[0])
        if url in seen:
            continue
        seen.add(url)
        items.append((title, url))
    return items


def _extract_heuristic(html, base_url):
    art_pat = re.compile(
        r"(article|news|story|/p/|\.s?html?|/\d{4}/|/n/|_forward_|\d{4}-\d{2}|\d+\.html)",
        re.I,
    )
    base_host = urlparse(base_url).netloc
    scored = {}
    for title, href in _all_links(html):
        if href.startswith(("#", "javascript", "mailto")):
            continue
        if len(title) < 8:
            continue
        url = urljoin(base_url, href.split("?", 1)[0])
        if not url.startswith(("http://", "https://")):
            continue
        score = 1
        if art_pat.search(href):
            score += 3
        if urlparse(url).netloc == base_host:
            score += 1
        score += min(len(title) // 20, 2)
        if url not in scored or score > scored[url][0]:
            scored[url] = (score, title)
    ranked = sorted(((s, t, u) for u, (s, t) in scored.items()), reverse=True)
    return [(t, u) for s, t, u in ranked[:40]]


def extract_items(html, base_url, pattern=None):
    """统一入口：有 href_pattern 走精确提取，否则走启发式。"""
    if pattern:
        return _extract_by_pattern(html, base_url, pattern)
    return _extract_heuristic(html, base_url)
