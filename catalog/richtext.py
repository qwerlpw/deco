import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
from django.utils.html import linebreaks

ALLOWED = {"p", "br", "h2", "h3", "h4", "strong", "em", "b", "i", "u", "ul", "ol", "li", "blockquote", "a", "img", "table", "thead", "tbody", "tr", "th", "td"}
BLOCKED = {"script", "style", "iframe", "object", "svg", "math"}

def safe_url(value, image=False):
    value = re.sub(r"[\x00-\x20]", "", value or "")
    if value.startswith("//"):
        return ""
    if value.startswith("/") or (value.startswith("#") and not image):
        return value
    try:
        if urlsplit(value).scheme.lower() in ({"http", "https"} if image else {"http", "https", "mailto", "tel"}):
            return value
    except ValueError:
        pass
    return ""

class CleanHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output, self.toc, self.blocked, self.heading = [], [], [], None

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKED:
            self.blocked.append(tag)
            return
        if self.blocked or tag not in ALLOWED:
            return
        attrs = dict(attrs)
        clean = {}
        if tag in {"h2", "h3", "h4"}:
            heading_id = f"section-{len(self.toc) + 1}"
            clean["id"] = heading_id
            self.heading = {"id": heading_id, "title": ""}
            self.toc.append(self.heading)
        if tag == "a":
            href = safe_url(attrs.get("href"))
            if href:
                clean.update(href=href, rel="noopener noreferrer")
        if tag == "img":
            src = safe_url(attrs.get("src"), image=True)
            if not src:
                return
            clean.update(src=src, alt=attrs.get("alt", ""), loading="lazy")
            for key in ("width", "height"):
                if attrs.get(key, "").isdigit() and 0 < int(attrs[key]) <= 3000:
                    clean[key] = attrs[key]
        suffix = "".join(f' {key}="{escape(value, quote=True)}"' for key, value in clean.items())
        self.output.append(f"<{tag}{suffix}>")

    def handle_endtag(self, tag):
        if self.blocked:
            if tag == self.blocked[-1]:
                self.blocked.pop()
            return
        if tag in ALLOWED and tag not in {"br", "img"}:
            self.output.append(f"</{tag}>")
        if tag in {"h2", "h3", "h4"}:
            self.heading = None

    def handle_data(self, data):
        if self.blocked:
            return
        self.output.append(escape(data))
        if self.heading is not None:
            self.heading["title"] += data

def render_richtext(value):
    if not re.search(r"<[A-Za-z]", value):
        return linebreaks(value, autoescape=True), []
    parser = CleanHTML()
    parser.feed(value)
    parser.close()
    return "".join(parser.output), parser.toc
