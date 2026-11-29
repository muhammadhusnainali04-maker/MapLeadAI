"""Safe website fetching and fact extraction.

Lead websites come from third-party data, so every address is treated as untrusted:
only public http(s) hosts on normal ports are contacted (blocks requests to internal
networks), redirects are re-checked, pages are size-limited, and robots.txt is respected.
"""
import ipaddress
import re
import socket
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

USER_AGENT = "MapLeadBot/0.1 (business website analysis)"
MAX_BYTES = 500_000
MAX_REDIRECTS = 3
TEXT_LIMIT = 6000


class FetchError(Exception):
    """Safe to show to users."""


class RobotsBlocked(FetchError):
    pass


@dataclass(frozen=True)
class FetchedPage:
    final_url: str
    html: str


def _check_url(url: str, resolver) -> None:
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError("Only http and https website addresses can be analyzed.")
    try:
        port = parts.port
    except ValueError:
        raise FetchError("The website address is not valid.") from None
    if port not in (None, 80, 443):
        raise FetchError("This website address is not allowed.")
    try:
        infos = resolver(parts.hostname, port or (443 if parts.scheme == "https" else 80),
                         type=socket.SOCK_STREAM)
    except OSError:
        raise FetchError("The website address could not be found.") from None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:  # private, loopback, link-local, reserved, cloud metadata, ...
            raise FetchError("This website address is not allowed.")


def _request(url, accept, transport, resolver) -> tuple[int, str, str]:
    """GET with manual redirects. Returns (status, final_url, body). Body is "" on errors."""
    current = url
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,text/plain"}
    with httpx.Client(timeout=10, follow_redirects=False, transport=transport, headers=headers) as client:
        for _ in range(MAX_REDIRECTS + 1):
            _check_url(current, resolver)
            try:
                with client.stream("GET", current) as response:
                    if response.is_redirect:
                        location = response.headers.get("location")
                        if not location:
                            raise FetchError("The website sent an invalid redirect.")
                        current = urljoin(current, location)
                        continue
                    if response.status_code >= 400:
                        return response.status_code, current, ""
                    kind = response.headers.get("content-type", "").split(";")[0].strip().lower()
                    if not kind.startswith(accept):
                        raise FetchError("The address did not return a web page.")
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        body.extend(chunk)
                        if len(body) >= MAX_BYTES:
                            break
                    return response.status_code, current, bytes(body[:MAX_BYTES]).decode(
                        response.encoding or "utf-8", errors="replace")
            except httpx.HTTPError:
                raise FetchError("Could not connect to the website.") from None
    raise FetchError("The website redirected too many times.")


def fetch_page(url: str, *, transport=None, resolver=socket.getaddrinfo) -> FetchedPage:
    url = url.strip()
    if "://" not in url:
        url = "https://" + url

    _check_url(url, resolver)
    parts = urlparse(url)
    try:  # robots.txt: if the site asks bots to stay away, we do.
        status, _, body = _request(f"{parts.scheme}://{parts.netloc}/robots.txt", "text/", transport, resolver)
    except FetchError:
        status, body = 0, ""  # robots.txt unreadable: carry on, the page request is checked on its own
    if status == 200:
        robots = RobotFileParser()
        robots.parse(body.splitlines())
        if not robots.can_fetch(USER_AGENT, url):
            raise RobotsBlocked("The website's robots.txt asks automated tools not to visit it.")

    status, final_url, html = _request(url, ("text/html", "application/xhtml"), transport, resolver)
    if status >= 400:
        raise FetchError(f"The website returned an error (HTTP {status}).")
    return FetchedPage(final_url=final_url, html=html)


# ---------------- extraction ----------------
SOCIAL = {"facebook.com": "facebook", "instagram.com": "instagram", "linkedin.com": "linkedin",
          "twitter.com": "x", "x.com": "x", "youtube.com": "youtube", "tiktok.com": "tiktok"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
IMAGE_TLDS = {"png", "jpg", "jpeg", "gif", "svg", "webp"}


class _Parser(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.meta_desc = "", ""
        self.headings, self.text, self.links = [], [], []
        self.has_form = self.viewport = False
        self._in_title, self._skip = False, 0
        self._heading_tag, self._heading_buf = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.meta_desc = (a.get("content") or "").strip()
            elif name == "viewport":
                self.viewport = True
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
        elif tag == "form":
            self.has_form = True
        elif tag in ("h1", "h2"):
            self._heading_tag, self._heading_buf = tag, []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag == "title":
            self._in_title = False
        elif tag == self._heading_tag:
            heading = " ".join("".join(self._heading_buf).split())
            if heading:
                self.headings.append(heading[:150])
            self._heading_tag = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._skip:
            return
        if self._heading_tag:
            self._heading_buf.append(data)
        if data.strip():
            self.text.append(data.strip())


def extract(html: str, final_url: str) -> tuple[dict, str]:
    """Returns (facts read from the page, trimmed visible text for the AI)."""
    parser = _Parser()
    parser.feed(html)
    parser.close()
    text = " ".join(parser.text)

    emails, phones, social = set(), [], {}
    for href in parser.links:
        low = href.lower()
        if low.startswith("mailto:"):
            emails.add(href[7:].split("?")[0].strip())
        elif low.startswith("tel:"):
            phone = href[4:].strip()
            if phone and phone not in phones:
                phones.append(phone)
        else:
            absolute = urljoin(final_url, href)
            host = (urlparse(absolute).hostname or "").lower().removeprefix("www.")
            for domain, key in SOCIAL.items():
                if (host == domain or host.endswith("." + domain)) and absolute.startswith(("http://", "https://")):
                    social.setdefault(key, absolute[:300])
    emails |= {m for m in EMAIL_RE.findall(text) if m.rsplit(".", 1)[-1].lower() not in IMAGE_TLDS}

    signals = {
        "https": final_url.startswith("https://"),
        "title": parser.title.strip()[:200] or None,
        "meta_description": parser.meta_desc[:300] or None,
        "headings": parser.headings[:6],
        "emails": sorted(e for e in emails if e)[:3],
        "phones": phones[:3],
        "social": social,
        "has_contact_form": parser.has_form,
        "mobile_friendly_meta": parser.viewport,
        "text_length": len(text),
    }
    return signals, text[:TEXT_LIMIT]
