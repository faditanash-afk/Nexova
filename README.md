# Bilingual company website

The public CloudCore website is served from `docs/`. Its English and Arabic pages link to the ReportCore video, poster and captions in `docs/media/`. A push to `main` triggers GitHub Pages deployment. The generator described below produces the earlier multi-page version.

Open `site/index.html` for the English preview or `site/ar/index.html` for Arabic after extracting the downloadable website package. The source in GitHub can generate the same preview with Python 3.9 or later. No third-party Python packages are required.

## Change the company name and logo

1. Open `branding/brand.json`. Under `languages.en` and `languages.ar`, enter the approved short name, business descriptor and legal suffix. The build combines them for page copy, footers, privacy text, accessible labels and the bilingual logo description. Both language editions use the approved bilingual master artwork.
2. Replace the artwork in `branding/assets/`. The light-background logo appears in navigation and on About. The dark-background logo appears in the footer. The favicon and Apple touch icon have their own files. The social-sharing image uses the logo by default. To use a different file for any role, change its filename under `assets`. Only selected artwork is copied to the generated site. New image contents get a fresh cache key.
3. Under `pages.en` and `pages.ar`, edit any page title or description that needs new wording. Use `$short`, `$company` or `$legal` wherever the approved name should appear. Use `$$` for a literal dollar sign. Optional `socialTitle` and `socialDescription` override the corresponding page values for link previews. The `themeColor` field controls the browser theme metadata.
4. Run the two commands below in the extracted project directory, then reopen the preview. A name and logo change uses the same build commands, workflow and public page URLs.

```sh
python3 -m unittest discover -s tests -v
python3 build.py
```

On Windows, use `py -3` in place of `python3`. The build replaces the generated `site/` folder. Make lasting edits in `branding/`, `templates/` and `static/`.

## Files

| Path | Purpose |
| --- | --- |
| `branding/brand.json` | Company identity, image filenames, browser theme and localized page metadata |
| `branding/assets/` | Original artwork under neutral filenames |
| `templates/` and `templates/ar/` | English and Arabic page markup |
| `static/` | Styles, interactions and robots.txt |
| `build.py` and `tests/` | Static HTML generator and regression tests |
| `site/` | Ready-to-open website, included in the download and generated during publishing |
| `.github/workflows/publish.yml` | Build, test and manual GitHub Pages release |

## GitHub Pages

The Website workflow checks the project and publishes `docs/` when `main` is updated. It also supports manual deployment from `main`. The downloadable ZIP and its enclosing folder can have any name.

The public base URL in the JSON controls absolute social-image links for standalone builds. When previewing a different address, an override is available with `python3 build.py --base-url https://example.com/project/`. Visitor navigation, scripts, styles and logo references use relative paths, including on Arabic pages.

The older generated contact form opens the visitor’s mail app with a draft. The visitor must send it there. The public inbox, CR and addresses are configurable under `contact` in `branding/brand.json`. Inter and Noto Sans Arabic are bundled with their licenses. The field-service photograph is from the supplied company brochure.
