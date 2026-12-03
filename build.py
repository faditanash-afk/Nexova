"""Build both language editions using Python's standard library."""

import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import sys
from string import Template
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit


ROOT = Path(__file__).resolve().parent
PAGES = ("index", "services", "about", "contact", "privacy")
FIELDS = re.compile(r"{{\s*([\w.]+)\s*}}")


def identity(values):
    short = values["short"].strip()
    if not short:
        raise ValueError("Each language needs a short name.")
    descriptor = values["descriptor"].strip()
    company = " ".join(filter(None, (short, descriptor)))
    legal = " ".join(filter(None, (company, values["suffix"].strip())))
    return dict(values, short=short, company=company, legal=legal,
                wordmarkDescriptor=descriptor.upper())


def publish_assets(config, source, output):
    """Render only selected assets. New artwork gets a fresh cache key."""
    output.mkdir()
    urls = {}
    for role in ("mark", "logo", "logoDark", "favicon", "touchIcon", "socialImage"):
        filename = config[role]
        if not re.fullmatch(r"[\w-][\w.-]*\.(?:png|jpe?g|webp|svg|ico|gif|avif)", filename, re.I):
            raise ValueError(f"Use an image filename inside branding/assets for {role}: {filename!r}")
        data = (source / filename).read_bytes()
        if not data:
            raise ValueError(f"Empty image for {role}: {filename}")
        (output / filename).write_bytes(data)
        version = hashlib.sha256(data).hexdigest()[:12]
        urls[role] = f"assets/{filename}?v={version}"
    return urls


def render_page(template, metadata, language, languages, assets, theme_color, base_url, contact):
    page = {key: Template(value).substitute(languages[language])
            for key, value in metadata.items()}
    page.setdefault("socialTitle", page["title"])
    page.setdefault("socialDescription", page["description"])
    prefix = "../" if language == "ar" else ""
    groups = dict(languages, contact=contact, brand=languages[language], page=page,
                  asset={role: prefix + url for role, url in assets.items()})
    fields = {f"{group}.{key}": value
              for group, values in groups.items() for key, value in values.items()}
    fields["themeColor"] = theme_color
    fields["socialImageUrl"] = urljoin(base_url, assets["socialImage"])
    return FIELDS.sub(lambda match: html.escape(fields[match[1]], quote=True), template)


def build(root=ROOT, base_url=None):
    config = json.loads((root / "branding/brand.json").read_text(encoding="utf-8"))
    base_url = (base_url or config["publicBaseUrl"]).rstrip("/") + "/"
    url = urlsplit(base_url)
    if url.scheme not in ("http", "https") or not url.netloc or url.query or url.fragment:
        raise ValueError("publicBaseUrl must be an absolute HTTP(S) site URL without a query or fragment.")
    languages = {lang: identity(config["languages"][lang]) for lang in ("en", "ar")}
    destination = root / "site"
    with TemporaryDirectory(prefix=".site-build-", dir=root) as temp:
        stage = Path(temp) / "site"
        shutil.copytree(root / "static", stage)
        assets = publish_assets(config["assets"], root / "branding/assets", stage / "assets")
        (stage / "ar").mkdir()
        for language in languages:
            folder = Path("ar") if language == "ar" else Path()
            for name in PAGES:
                path = folder / (name + ".html")
                template = (root / "templates" / path).read_text(encoding="utf-8")
                rendered = render_page(template, config["pages"][language][name], language,
                                       languages, assets, config["themeColor"], base_url, config["contact"])
                (stage / path).write_text(rendered, encoding="utf-8")
        # Replace a previous generated site only after all pages and assets render.
        previous = Path(temp) / "previous"
        if destination.exists():
            destination.rename(previous)
        try:
            stage.rename(destination)
        except OSError:
            if previous.exists():
                previous.rename(destination)
            raise
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", help="Override the configured public URL for this build.")
    args = parser.parse_args()
    try:
        print(f"Built all 10 pages in {build(base_url=args.base_url)}")
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Build failed: {error}")
