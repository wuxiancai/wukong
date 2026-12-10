"""The standalone HUD renderer must not depend on network resources."""
from html.parser import HTMLParser
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "macos/DaShengApp/Resources/HUDOrbWebView.html"


class PageTags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_renderer_resource_policy_precedes_active_content():
    page = PageTags()
    page.feed(PAGE.read_text(encoding="utf-8"))
    [(index, meta)] = [
        (i, attrs) for i, (tag, attrs) in enumerate(page.tags)
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy"
    ]
    assert all(tag in {"html", "head", "meta"} for tag, _ in page.tags[:index])
    directives = dict(rule.strip().split(None, 1) for rule in meta["content"].split(";") if rule.strip())
    assert directives == {
        "default-src": "'none'", "connect-src": "'none'", "script-src": "'unsafe-inline'",
        "style-src": "'unsafe-inline'", "media-src": "blob:", "base-uri": "'none'",
        "form-action": "'none'",
    }
