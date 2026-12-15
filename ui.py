"""The web app's look: one set of colour tokens per theme (main_v2's orange set from bao_theme.py for light, a
matching dark set), the CSS written only with those tokens, and the small HTML part (page header). Copied as it is
next to the deploy app, so it imports only the standard library's html.

Type scale (user 2026-12-03 "อันไหนสำคัญตัวใหญ่ อย่าง tab ซ้ายมือ ที่เป็น menu ต้องเด่น"): page title 30 px (24 on a
phone) > logo 26 > menu 16 (500, the open page 600 orange) > options 15 = page subtitle > captions 14; section
labels 11 px caps, quiet.

Dark mode is this CSS: the app passes css("dark") when the viewer turns it on (the server's theme config is
never changed while the app runs).
"""
from __future__ import annotations

import html

# bao_theme.py: APP_BG, CARD_BG, SIDEBAR_BG, NAVY, TEXT_SECONDARY, TEXT_MUTED, BORDER, ORANGE, ORANGE_SOFT,
# GREEN, WARNING, RED
LIGHT = {"bg": "#F5F4F2", "surface": "#FFFFFF", "sidebar": "#FFFFFF", "text": "#35375B", "text2": "#6B6E84",
         "muted": "#9CA0B4", "border": "#E7E2DC", "accent": "#FF5632", "accent_soft": "#FFE4DC",
         "success": "#00BE7C", "warning": "#E0900E", "danger": "#FF3257"}
DARK = {"bg": "#1B1C2E", "surface": "#25273D", "sidebar": "#25273D", "text": "#F5F4F2", "text2": "#A9ACC0",
        "muted": "#7E8199", "border": "#3A3D58", "accent": "#FF5632", "accent_soft": "#4A2E33",
        "success": LIGHT["success"], "warning": LIGHT["warning"], "danger": LIGHT["danger"]}
THEMES = {"light": LIGHT, "dark": DARK}

FONTS = ("@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
         "&family=IBM+Plex+Sans+Thai:wght@400;500;600&display=swap');")

# rules for both themes — colours only through var(--...)
BASE_RULES = """
.stApp { background: var(--bg); color: var(--text); }
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp button, .stApp h1, .stApp h2, .stApp h3,
[data-baseweb="popover"] li { font-family: var(--font); }
[data-testid="stHeader"] { background: var(--bg); }
[data-testid="stSidebar"] { background: var(--sidebar); border-right: 1px solid var(--border); }
.logo { margin: 2px 0 16px 2px; line-height: 1.15; }
.logo b { display: block; font-size: 26px; font-weight: 700; color: var(--text); letter-spacing: -0.01em; }
.logo span { font-size: 12px; color: var(--text2); }
.nav-label, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: 11px; font-weight: 600;
  letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.nav-label { margin: 18px 0 4px 2px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label { width: 100%; padding: 10px 12px; border-radius: 10px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label p { color: var(--text); font-size: 16px; font-weight: 500;
  line-height: 1.35; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label:hover { background: color-mix(in srgb, var(--accent-soft) 55%, transparent); }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background: var(--accent-soft); }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p { color: var(--accent); font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label > div:first-child { display: none; }
.hint { font-size: 13px; color: var(--text2); margin-bottom: 4px; }
.page-header { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin: 2px 0 12px; }
.page-header .ph-title { font-size: 30px; font-weight: 700; color: var(--text); line-height: 1.2; letter-spacing: -0.01em; }
.page-header .ph-sub { font-size: 15px; color: var(--text2); margin-top: 4px; }
.page-header .ph-date { font-size: 14px; color: var(--text2); border: 1px solid var(--border); border-radius: 999px;
  padding: 4px 12px; background: var(--surface); white-space: nowrap; }
[class*="st-key-opts"], [class*="st-key-pic-"] { background: var(--surface); border: 1px solid var(--border) !important;
  border-radius: var(--radius); box-shadow: none; }
.card-title { font-size: 18px; font-weight: 600; color: var(--text); }
.fig-caption { font-size: 14px; color: var(--text2); line-height: 1.7; margin-top: 6px; }
[data-testid="stCheckbox"] label p { font-size: 15px; }
[class*="st-key-opts"] [data-testid="stWidgetLabel"] p { font-size: 14px; font-weight: 600; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { font-size: 14px; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { font-size: 12px; }
.st-key-go-data button { min-height: 52px; }
.st-key-go-data button p { font-size: 18px; font-weight: 600; }
[data-testid="stVideo"] { aspect-ratio: 16 / 9; }
.st-key-game-frame iframe[data-testid="stIFrame"] { height: calc(100vh - 140px) !important; height: calc(100dvh - 140px) !important;
  min-height: 460px; }
.st-key-game-frame [data-testid="stElementContainer"] { height: auto !important; }
@media (max-width: 640px) {
  .page-header .ph-title { font-size: 24px; }
  .page-header .ph-sub { font-size: 14px; }
}
/* a phone (review 2026-12-08): with its bars up a phone browser leaves ~550 px, too little for the button row and
   the game, so the button goes into Streamlit's 60 px top bar right of »: z-index of the bar (999990) and later in
   the page, so it is drawn over the bar, while the open menu (999991) still covers it */
@media (max-width: 767px) {
  .st-key-game-top { position: fixed; top: 8px; left: 52px; right: auto; width: auto !important; z-index: 999990; }
  .st-key-go-data button { min-height: 44px; padding: 0 14px; }
  .st-key-go-data button p { font-size: 15px; }
  /* the frame ends above the bottom 46 px, where Streamlit Cloud draws its badge and the creator's avatar outside the
     app (phone check 2026-12-15: it covered the game's right button) */
  .st-key-game-frame iframe[data-testid="stIFrame"] { height: calc(100vh - 124px) !important; height: calc(100dvh - 124px) !important; }
}
"""

# dark mode: the Streamlit widgets the page uses still carry the light server theme, so paint them here
DARK_RULES = """
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, [data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"] p { color: var(--text); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--text2); }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: var(--text); }
[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"],
[data-testid="stHeader"] button, [data-testid="stIconMaterial"] { color: var(--text2); }
.stApp button[data-testid="stBaseButton-secondary"] { background: var(--surface); color: var(--text);
  border-color: var(--border); }
.stApp button [data-testid="stMarkdownContainer"], .stApp button p { color: inherit; }
.stApp button[data-testid="stBaseButton-secondary"]:hover { border-color: var(--accent); color: var(--accent); }
.stApp button[data-testid="stBaseButton-secondary"]:disabled { background: transparent; color: var(--muted); }
[data-baseweb="select"] > div { background: var(--surface); border-color: var(--border); color: var(--text); }
[data-baseweb="select"] svg { fill: var(--text2); }
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="popover"] [role="listbox"] {
  background: var(--surface); color: var(--text); }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: var(--accent-soft); }
[data-testid="stButtonGroup"] button { background: var(--surface); color: var(--text); border-color: var(--border); }
[data-testid="stButtonGroup"] button[data-testid$="Active"] { background: var(--accent-soft); color: var(--accent);
  border-color: var(--accent); }
[data-testid="stCheckbox"] label p { color: var(--text); }
[data-testid="stCheckbox"] label > span:first-child { border-color: var(--text2); }
[data-testid="stSlider"] [data-testid="stSliderTickBarMin"], [data-testid="stSlider"] [data-testid="stSliderTickBarMax"] {
  color: var(--text2); }
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] { color: var(--accent); }
[data-testid="stToggle"] label p, [class*="st-key-dark"] label p { color: var(--text); }
[data-testid="stDownloadButton"] button { background: var(--surface); color: var(--text); border-color: var(--border); }
[data-testid="stAlert"] > div { background: color-mix(in srgb, var(--accent-soft) 60%, var(--surface)); color: var(--text); }
"""


# the full-screen start (user 2026-12-08 "เริ่มต้นเข้าเวปจะขึ้น วีดีโอเแนะนำแต่ skip ได้"): only on the intro page,
# after css(): black page, no menu or Streamlit top bar, ไทย | EN top-left and "skip" top-right, the video in the
# middle at most the screen's height, and the big play button the page script puts over it
SPLASH_RULES = """
.stApp { background: #000 !important; }
[data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"] { display: none !important; }
[data-testid="stMainBlockContainer"] { padding: 0 12px 12px !important; max-width: none !important; }
.st-key-splash-top { position: fixed; top: 12px; left: 12px; right: 12px; width: auto !important; z-index: 1000; }
.st-key-splash-top [data-testid="stButtonGroup"] button { background: rgba(255,255,255,.12); color: #fff;
  border-color: rgba(255,255,255,.35); }
.st-key-splash-top [data-testid="stButtonGroup"] button[data-testid$="Active"] { background: var(--accent);
  border-color: var(--accent); color: #fff; }
.st-key-intro-skip button { min-height: 48px; padding: 0 22px; border-radius: 999px;
  background: rgba(255,255,255,.14) !important; border: 1px solid rgba(255,255,255,.45) !important; }
.st-key-intro-skip button p { font-size: 17px; font-weight: 600; color: #fff !important; }
.st-key-splash-video { max-width: min(100%, calc((100dvh - 150px) * 16 / 9));
  margin: max(72px, calc(50dvh - 28.125vw)) auto 0; }
.st-key-splash-video [data-testid="stElementContainer"] { position: relative; }
.splash-play { position: absolute; inset: 0; border: 0; background: rgba(0,0,0,.28); display: flex;
  flex-direction: column; align-items: center; justify-content: center; gap: 12px; cursor: pointer; color: #fff;
  font: 600 18px var(--font); }
.splash-play b { width: 96px; height: 96px; border-radius: 50%; background: var(--accent); display: flex;
  align-items: center; justify-content: center; font-size: 42px; padding-left: 6px;
  box-shadow: 0 6px 24px rgba(0,0,0,.45); }
[data-testid="stAlert"] { margin-top: 80px; }
/* a phone (check 2026-12-15): a smaller button lifted by 9 % of the width keeps "ดูวิดีโอ" above the first frame's
   caption (its top is at 76 % of the height) */
@media (max-width: 640px) {
  .splash-play { gap: 4px; padding-bottom: 9%; font-size: 15px; }
  .splash-play b { width: 60px; height: 60px; font-size: 26px; padding-left: 4px; }
}
"""


def splash_css() -> str:
    """The full-screen start page's <style> block (added after css() on the intro page only)."""
    return f"<style>{SPLASH_RULES}</style>"


def css(theme: str) -> str:
    """One <style> block: fonts, the theme's tokens as CSS variables, the app's rules (+ the widget rules in dark)."""
    tok = THEMES.get(theme, LIGHT)
    root = "".join(f"  --{k.replace('_', '-')}: {v};\n" for k, v in tok.items())
    root += "  --radius: 12px;\n  --font: 'Inter', 'IBM Plex Sans Thai', 'Source Sans Pro', sans-serif;\n"
    rules = BASE_RULES + (DARK_RULES if theme == "dark" else "")
    return f"<style>\n{FONTS}\n:root {{\n{root}}}\n{rules}</style>"


def escape(text) -> str:
    return html.escape(str(text))


_e = escape


def header_html(title: str, sub: str, date_text: str = "") -> str:
    """The page title block; the date pill only on a page that shows one day (not the intro or the game)."""
    pill = f"<div class='ph-date'>{_e(date_text)}</div>" if date_text else ""
    return (f"<div class='page-header'><div class='ph-text'><div class='ph-title'>{_e(title)}</div>"
            f"<div class='ph-sub'>{_e(sub)}</div></div>{pill}</div>")


GAME_LANGS = ("th", "en")


def _after_tag(raw: str, name: str) -> int:
    """Index just after the first <name> or <name ...> opening tag (any case; <head> does not match <header>),
    or -1 when there is none."""
    low, i = raw.lower(), 0
    while (i := low.find("<" + name, i)) >= 0:
        nxt = low[i + 1 + len(name):i + 2 + len(name)]
        if nxt in (">", "/") or nxt.isspace():
            end = raw.find(">", i)
            return end + 1 if end >= 0 else -1
        i += 1
    return -1


def game_html(raw: str, lang: str) -> str:
    """The game page with one script added at the top of <head> that sets its starting language: the game reads
    'lidarGame.lang' from localStorage when it starts. The game file itself is not changed. A page without <head>
    gets it after <html> or <!DOCTYPE>, never ahead of the doctype (that would switch the browser to quirks mode)."""
    if lang not in GAME_LANGS:
        raise ValueError(f"unknown language {lang!r}")
    script = f"<script>try{{localStorage.setItem('lidarGame.lang','{lang}')}}catch(e){{}}</script>"
    at = next((a for a in (_after_tag(raw, t) for t in ("head", "html", "!doctype")) if a >= 0), 0)
    return raw[:at] + script + raw[at:]

