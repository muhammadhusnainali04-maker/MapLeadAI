import ipaddress
import socket

import httpx
import pytest

from app.services.ai import web
from app.services.ai.web import FetchError, RobotsBlocked, extract, fetch_page

HOSTS = {"shop.example": "93.184.216.34", "internal.example": "10.0.0.5",
         "local.example": "127.0.0.1", "mapped.example": "::ffff:127.0.0.1"}


def resolver(host, port, type=None):
    ip = HOSTS.get(host, host)  # literal IPs resolve to themselves
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise socket.gaierror("unknown host") from None
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]


def run(url, handler):
    calls = []

    def wrapped(request):
        calls.append(str(request.url))
        return handler(request)

    page = lambda: fetch_page(url, transport=httpx.MockTransport(wrapped), resolver=resolver)  # noqa: E731
    return page, calls


def html_ok(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text="<html><title>Hi</title></html>")


@pytest.mark.parametrize("url", [
    "http://local.example/", "http://internal.example/", "http://mapped.example/",
    "http://169.254.169.254/latest/meta-data/", "http://[::1]/", "http://127.0.0.1/", "http://10.1.2.3/",
    "http://192.168.0.10/", "http://100.64.0.1/",
])
def test_internal_addresses_are_blocked_without_any_request(url):
    page, calls = run(url, html_ok)
    with pytest.raises(FetchError, match="not allowed"):
        page()
    assert calls == []


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://shop.example/", "gopher://shop.example/"])
def test_only_http_schemes(url):
    page, calls = run(url, html_ok)
    with pytest.raises(FetchError):
        page()
    assert calls == []


def test_unusual_ports_blocked():
    page, calls = run("http://shop.example:22/", html_ok)
    with pytest.raises(FetchError, match="not allowed"):
        page()
    assert calls == []


def test_unknown_host():
    page, _ = run("https://nope.invalid/", html_ok)
    with pytest.raises(FetchError, match="could not be found"):
        page()


def test_redirect_to_internal_address_is_blocked():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"location": "http://internal.example/admin"})

    page, calls = run("https://shop.example/", handler)
    with pytest.raises(FetchError, match="not allowed"):
        page()
    assert not any("internal.example" in c for c in calls)


def test_redirect_loop_stops():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"location": "https://shop.example/again"})

    page, _ = run("https://shop.example/", handler)
    with pytest.raises(FetchError, match="too many times"):
        page()


def test_good_redirect_is_followed():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.path == "/":
            return httpx.Response(301, headers={"location": "/home"})
        return httpx.Response(200, headers={"content-type": "text/html"}, text="<title>Home</title>")

    page, _ = run("shop.example", handler)  # no scheme given
    result = page()
    assert result.final_url == "https://shop.example/home" and "Home" in result.html


def test_huge_pages_are_truncated():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers={"content-type": "text/html"}, content=b"a" * 2_000_000)

    page, _ = run("https://shop.example/", handler)
    assert len(page().html) <= web.MAX_BYTES


def test_non_html_rejected():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF")

    page, _ = run("https://shop.example/", handler)
    with pytest.raises(FetchError, match="web page"):
        page()


def test_http_errors_reported():
    page, _ = run("https://shop.example/", lambda r: httpx.Response(404))
    with pytest.raises(FetchError, match="HTTP 404"):
        page()


def test_robots_txt_is_respected():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, headers={"content-type": "text/plain"}, text="User-agent: *\nDisallow: /")
        return httpx.Response(200, headers={"content-type": "text/html"}, text="<title>x</title>")

    page, calls = run("https://shop.example/", handler)
    with pytest.raises(RobotsBlocked):
        page()
    assert not any(c.endswith("shop.example/") for c in calls)


def test_robots_txt_allows_other_paths():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, headers={"content-type": "text/plain"}, text="User-agent: *\nDisallow: /private")
        return httpx.Response(200, headers={"content-type": "text/html"}, text="<title>Public</title>")

    page, _ = run("https://shop.example/", handler)
    assert "Public" in page().html


def test_extract_facts_and_ignore_scripts():
    html = """<html><head><title> Best Shop </title><meta name="description" content="We sell things">
    <meta name="viewport" content="width=device-width"><style>.x{}</style></head>
    <body><h1>Welcome</h1><h2>Our work</h2>
    <a href="mailto:hi@shop.example?subject=x">mail</a><a href="tel:+92300123">call</a>
    <a href="https://www.facebook.com/shop">fb</a><a href="/about">about</a><a href="javascript:alert(1)">x</a>
    <form action="/c"></form><img alt="logo@2x.png"><p>Contact sales@shop.example or logo@2x.png</p>
    <script>var hidden='secret-script-text'</script></body></html>"""
    signals, text = extract(html, "https://shop.example/")
    assert signals["title"] == "Best Shop" and signals["https"] is True
    assert signals["meta_description"] == "We sell things" and signals["headings"] == ["Welcome", "Our work"]
    assert signals["emails"] == ["hi@shop.example", "sales@shop.example"]
    assert signals["phones"] == ["+92300123"]
    assert signals["social"] == {"facebook": "https://www.facebook.com/shop"}
    assert signals["has_contact_form"] and signals["mobile_friendly_meta"]
    assert "secret-script-text" not in text and "Welcome" in text


def test_extract_handles_broken_html():
    signals, text = extract("<html><body><h1>Unclosed <b>tag<p>", "http://x.example/")
    assert signals["https"] is False and signals["emails"] == [] and isinstance(text, str)
