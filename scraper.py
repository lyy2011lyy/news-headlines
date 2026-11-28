# -*- coding: utf-8 -*-
"""新闻抓取核心逻辑：内置四站 + 任意网址启发式抓取。桌面 / 安卓通用。"""

import os
import random
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# 安卓上保证 SSL 证书可用（certifi 打包进 App 后生效）
try:
    import certifi
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

TIMEOUT = 15
MAX_RETRIES = 2
DELAY = (1, 3)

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

# 内置四站：href_pattern 为文章链接特征，用于精确提取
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
    """抓取页面 HTML，带重试与异常处理；失败抛 RuntimeError。"""
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, headers=_headers(), timeout=TIMEOUT)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding or resp.encoding
            return resp.text
        except Exception as e:
            last_err = e
    raise RuntimeError(f"抓取失败：{last_err}")


def _extract_by_pattern(soup, base_url, pattern):
    """按 URL 特征精确提取标题链接。"""
    pat = re.compile(pattern)
    seen, items = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not pat.search(href):
            continue
        title = a.get_text(strip=True)
        if len(title) < 6:
            continue
        url = urljoin(base_url, href.split("?", 1)[0])
        if url in seen:
            continue
        seen.add(url)
        items.append((title, url))
    return items


def _extract_heuristic(soup, base_url):
    """任意网址的启发式提取：按「像文章链接」打分，取前 40 条。"""
    art_pat = re.compile(
        r"(article|news|story|/p/|\.s?html?|/\d{4}/|/n/|_forward_|\d{4}-\d{2}|\d+\.html)",
        re.IGNORECASE,
    )
    base_host = urlparse(base_url).netloc
    scored = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "javascript", "mailto")):
            continue
        title = a.get_text(strip=True)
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
    soup = BeautifulSoup(html, "html.parser")
    if pattern:
        return _extract_by_pattern(soup, base_url, pattern)
    return _extract_heuristic(soup, base_url)
