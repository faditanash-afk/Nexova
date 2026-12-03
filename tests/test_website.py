import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

from build import build, ROOT


class Document(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.tags = []
        self.feed(file.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        self.tags.append((tag, dict(attributes)))

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class WebsiteTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for folder in ("branding", "static", "templates"):
            shutil.copytree(ROOT / folder, self.root / folder)
        self.config_path = self.root / "branding/brand.json"
        self.config = json.loads(self.config_path.read_text(encoding="utf-8"))

    def save_config(self):
        self.config_path.write_text(json.dumps(self.config, ensure_ascii=False), encoding="utf-8")

    def test_routes_assets_and_fragments(self):
        site = build(self.root)
        pages = {p: Document(p) for p in site.rglob("*.html")}
        names = ["index", "about", "services", "contact", "privacy"]
        expected = {site / folder / (name + ".html") for folder in ("", "ar") for name in names}
        self.assertEqual(set(pages), expected)
        ids = {p: {attrs["id"] for _, attrs in doc.tags if "id" in attrs}
               for p, doc in pages.items()}
        for page, doc in pages.items():
            arabic = page.parent.name == "ar"
            self.assertEqual(doc.elements("html"), [dict(lang="ar" if arabic else "en",
                                                         dir="rtl" if arabic else "ltr")])
            switches = [a for a in doc.elements("a") if "lang-switch" in a.get("class", "").split()]
            expected_twin = (site if arabic else site / "ar") / page.name
            self.assertTrue(switches)
            for link in switches:
                self.assertEqual((page.parent / link["href"]).resolve(), expected_twin)
            alternates = {a["hreflang"]: (page.parent / a["href"]).resolve()
                          for a in doc.elements("link") if a.get("rel") == "alternate"}
            self.assertEqual(alternates, {"en": site / page.name, "ar": site / "ar" / page.name,
                                          "x-default": site / page.name})
            for _, attrs in doc.tags:
                for key in ("src", "href"):
                    if key not in attrs:
                        continue
                    url = urlsplit(attrs[key])
                    if url.scheme or url.netloc:
                        continue
                    target = (page.parent / unquote(url.path)).resolve() if url.path else page
                    self.assertTrue(target.is_file() and site in target.parents, (page, attrs[key]))
                    if url.fragment and target in pages:
                        self.assertIn(unquote(url.fragment), ids[target], (page, attrs[key]))

    def test_one_config_rebrands_both_editions(self):
        self.config["languages"]["en"].update(short='Atlas & "Vale"', descriptor="Digital", suffix="Ltd.")
        self.config["languages"]["ar"].update(short="أطلس", descriptor="الرقمية", suffix="التجريبية")
        self.config["themeColor"] = "#112233"
        self.config["pages"]["ar"]["about"].update(title="عن $company", description="تعريف بشركة $short",
                                                   socialTitle="مشاركة $short", socialDescription="عن $legal")
        # Use a distinct piece of sample artwork in place of every original image.
        sample = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/></svg>'
        for role in self.config["assets"]:
            filename = f"sample-{role}.svg"
            (self.root / "branding/assets" / filename).write_bytes(sample)
            self.config["assets"][role] = filename
        self.save_config()
        site = build(self.root, base_url="https://example.test/branch-preview")
        version = hashlib.sha256(sample).hexdigest()[:12]
        self.assertEqual({p.name for p in (site / "assets").iterdir()}, set(self.config["assets"].values()))
        for page in site.rglob("*.html"):
            raw = page.read_text(encoding="utf-8")
            doc = Document(page)
            self.assertIn(escape('Atlas & "Vale" Digital Ltd.'), raw)
            self.assertIn("أطلس الرقمية التجريبية", raw)
            self.assertNotIn("{{", raw)
            meta = {a.get("property", a.get("name")): a.get("content") for a in doc.elements("meta")}
            arabic = page.parent.name == "ar"
            self.assertEqual(meta["og:site_name"], "أطلس الرقمية" if arabic else 'Atlas & "Vale" Digital')
            self.assertEqual(meta["theme-color"], "#112233")
            self.assertEqual(meta["og:image"], f"https://example.test/branch-preview/assets/sample-socialImage.svg?v={version}")
            for a in doc.elements("img"):
                role = "logoDark" if "sample-logoDark.svg" in a["src"] else ("logo" if a.get("alt") else "mark")
                self.assertTrue(a["src"].endswith(f"assets/sample-{role}.svg?v={version}"))
            icons = {link["rel"]: link["href"] for link in doc.elements("link") if link.get("rel") in ("icon", "apple-touch-icon")}
            self.assertTrue(icons["icon"].endswith(f"assets/sample-favicon.svg?v={version}"))
            self.assertTrue(icons["apple-touch-icon"].endswith(f"assets/sample-touchIcon.svg?v={version}"))
            if arabic and page.stem == "about":
                self.assertIn("<title>عن أطلس الرقمية</title>", raw)
                self.assertEqual(meta["description"], "تعريف بشركة أطلس")
                self.assertEqual(meta["og:title"], "مشاركة أطلس")
                self.assertEqual(meta["og:description"], "عن أطلس الرقمية التجريبية")

    def test_missing_logo_preserves_previous_build(self):
        site = build(self.root)
        original = (site / "index.html").read_bytes()
        self.config["assets"]["mark"] = "missing.svg"
        self.save_config()
        with self.assertRaises(FileNotFoundError):
            build(self.root)
        self.assertEqual((site / "index.html").read_bytes(), original)
