"""TR40 LiDAR — opens on a full-screen intro (the narrated video, tap to play, skippable), then the LiDAR game, then
main_v2's Display page on the web, drawn live from the TR40's numbers, + its Particle type pictures.

Reads pictures/<day>/ (manifest.json, display.npz and the particle pictures, exported by render_pictures.py) and
site/ (the downloads, from build_site) next to this file, or the folders named by TR40_SHOWCASE_PICTURES /
TR40_SHOWCASE_SITE; the intro videos from media/ (the deploy) or video/out/ (this repo), or TR40_SHOWCASE_MEDIA;
the game from game/lidar_game.html, or TR40_SHOWCASE_GAME. Needs only st_data.py, display_plot.py and ui.py beside
it — no main_v2 or Tk — so the packed deploy folder runs on Streamlit Community Cloud as it is. View only: the
options change the drawing, never the data. Thai or English (switch in the page header): every text the app
writes comes from TEXT; the figure's own text is English in both, so a switch never redraws it.
"""
from __future__ import annotations

import base64
import json
import os
from datetime import date
from pathlib import Path

import display_plot
import streamlit as st
import streamlit.components.v1 as components
import ui
from display_plot import DEFAULT_TOP_M, DELTA_RANGE, Options, nearest_index
from st_data import (README_REL, THAI_MONTHS, day_files, day_stamp, load_manifest, load_site_day, load_site_week,
                     picture_days, zip_files)

HERE = Path(__file__).resolve().parent
SITE_DIR = Path(os.environ.get("TR40_SHOWCASE_SITE", HERE / "site"))
PICS_DIR = Path(os.environ.get("TR40_SHOWCASE_PICTURES", HERE / "pictures"))
# the intro videos: media/ in the deploy folder (pack_streamlit), else the render output in this repo
_media = os.environ.get("TR40_SHOWCASE_MEDIA")
MEDIA_DIR = Path(_media) if _media else (HERE / "media" if (HERE / "media").is_dir() else HERE / "video" / "out")
GAME_FILE = Path(os.environ.get("TR40_SHOWCASE_GAME", HERE / "game" / "lidar_game.html"))
VIDEO_NAME = "tr40_intro_{lang}_web_720p.mp4"
POSTER_NAME = "tr40_intro_{lang}_web_poster.jpg"     # the video's first frame, under the big play button
GAME_HEIGHT = {"phone": 640, "desktop": 760}        # px given to Streamlit; ui.css sizes the frame to the screen

# (key, name, icon): named by what the page shows, without main_v2's step numbers (user 2026-12-03). The data
# pages have the same names in both languages (the user chose them); the intro and the game follow the language
# (2026-12-08). The site opens on the first.
STEPS = (("intro", {"th": "แนะนำ", "en": "Intro"}, "🎬"),
         ("game", {"th": "เล่นเกม", "en": "Play the game"}, "🎮"),
         ("display", "Normalized Relative Backscatter", "🌈"),
         ("ptype", "Particle type", "🧩"))
KEYS = [s[0] for s in STEPS]
DATA_STEPS = ("display", "ptype")                   # the pages that show one day: the day box is drawn for these
LANGS = ("th", "en")
LANG_LABEL = {"th": "ไทย", "en": "EN"}
EN_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT = {
    "th": {
        "skip": "ข้าม ›",
        "play": "ดูวิดีโอ",
        "sub_game": "ยิงเลเซอร์หาฝุ่น: อ่านแสงที่สะท้อนกลับมา แล้วแตะยอดชั้นฝุ่น",
        "btn_data": "📊 ไปดูข้อมูลจริง ›",
        "no_video": "ยังไม่มีวิดีโอ — เรนเดอร์ก่อนด้วย `python -m web_showcase.video.render`",
        "no_game": "ไม่พบไฟล์เกม game/lidar_game.html",
        "sub_display": "ภาพ NRB ทั้งวันของ NARIT Atmos LiDAR ช่อง ∥ และ ⊥ ถึง 15 km · เลือกแผงได้ที่การ์ดตัวเลือก",
        "sub_ptype": "ชนิดอนุภาคจากสองแกน δ × R_att · NARIT Atmos LiDAR และ Mini-MPL",
        "date": "วันที่",
        "data": "ข้อมูลวันนี้ · NARIT Atmos LiDAR (TR40)",
        "zip": "ดาวน์โหลดข้อมูลวันนี้ (.zip)",
        "readme": "คำอธิบายข้อมูล (README)",
        "footer": "ข้อมูล: NARIT Atmos LiDAR (TR40, 532 nm) เชียงใหม่ · สัญญาอนุญาต: {license} · เวลาท้องถิ่น (UTC+7)",
        "hint": "แตะ » มุมซ้ายบน เพื่อเลือกวันและหน้า",
        "hint_page": "แตะ » มุมซ้ายบน เพื่อเลือกหน้า",
        "dark": "โหมดมืด",
        "lang": "ภาษา",
        "drange": "ช่วงสี δ_v",
        "time": "เวลาของ Profile (ท้องถิ่น)",
        "no_panel": "เลือกอย่างน้อยหนึ่งแผง",
        "no_mpl": "ไม่มีภาพ Mini-MPL วันนี้",
        "no_data": "ยังไม่มีข้อมูลในโฟลเดอร์ pictures/ — เตรียมก่อนด้วย `python -m web_showcase.render_pictures`",
        "cap_axes": "แนวนอน = เวลาท้องถิ่น · แนวตั้ง = ความสูง",
        "cap_rti": "แผงบน = ช่อง ∥ (ขนาน) · แผงถัดไป = ช่อง ⊥ (ตั้งฉาก) · สีแดง = สัญญาณกลับมาแรง (ละอองหนาแน่น)",
        "cap_delta": "แผง δ_v: ค่าสูง = อนุภาคไม่กลม เช่น ฝุ่น หรือผลึกน้ำแข็ง",
        "cap_alt": "เส้นขาวและจุด = ยอดชั้นละออง (ALT) ที่ NARIT Atmos LiDAR หาเอง",
        "cap_lines": "RTI as Line = โปรไฟล์ NRB แต่ละเวลาเป็นเส้นแนวตั้ง (กรองสัญญาณรบกวนแล้ว) ยิ่งเบนไปทางขวา "
                     "สัญญาณยิ่งแรง",
        "cap_altcmp": "แผงล่าง = ALT ของ NARIT Atmos LiDAR ตลอดวัน (เส้นส้ม)",
        "cap_profile": "กราฟ Profile = ค่า ∥ และ ⊥ ตามความสูง ณ เวลาที่เลือก",
        "cap_marker": "เส้นขาวแนวตั้ง = เวลาของกราฟ Profile",
    },
    "en": {
        "skip": "Skip ›",
        "play": "Watch the video",
        "sub_game": "Fire the laser, read the light that comes back, and tap the top of the dust",
        "btn_data": "📊 See the real data ›",
        "no_video": "No video yet — render it first with `python -m web_showcase.video.render`",
        "no_game": "The game file game/lidar_game.html is missing",
        "sub_display": "The NARIT Atmos LiDAR's whole-day NRB, ∥ and ⊥, up to 15 km · choose the panels in the "
                       "options card",
        "sub_ptype": "Particle type on two axes, δ × R_att · NARIT Atmos LiDAR and Mini-MPL",
        "date": "Date",
        "data": "Today's data · NARIT Atmos LiDAR (TR40)",
        "zip": "Download today's data (.zip)",
        "readme": "About the data (README)",
        "footer": "Data: NARIT Atmos LiDAR (TR40, 532 nm), Chiang Mai · Licence: {license} · local time (UTC+7)",
        "hint": "Tap » at the top left to choose the day and the page",
        "hint_page": "Tap » at the top left to choose a page",
        "dark": "Dark mode",
        "lang": "Language",
        "drange": "δ_v colour range",
        "time": "Profile time (local)",
        "no_panel": "Choose at least one panel",
        "no_mpl": "No Mini-MPL picture for this day",
        "no_data": "No data in the pictures/ folder yet — prepare it with `python -m web_showcase.render_pictures`",
        "cap_axes": "Across = local time · up = height",
        "cap_rti": "Top panel = the ∥ (parallel) channel · next = the ⊥ (perpendicular) channel · "
                   "red = strong return (dense aerosol)",
        "cap_delta": "δ_v panel: high = non-spherical particles such as dust or ice crystals",
        "cap_alt": "White line and dots = the aerosol layer top (ALT) the NARIT Atmos LiDAR finds by itself",
        "cap_lines": "RTI as Line = each time's NRB profile as a vertical line (noise filtered); the further right, "
                     "the stronger the signal",
        "cap_altcmp": "Bottom panel = the NARIT Atmos LiDAR's ALT through the day (orange line)",
        "cap_profile": "Profile plot = ∥ and ⊥ against height at the chosen time",
        "cap_marker": "White vertical line = the time of the Profile plot",
    },
}
# the option names: main_v2's own, the same in both languages (the user writes them so); the figure caption says
# what each shows in the chosen language. Short, so the options card does not wrap them at 1280 px
OPTION_NAMES = {"rti": "Prototype RTI", "delta": "δ_v RTI", "alt": "ALT overlay", "lines": "RTI as Line",
                "profile": "Profile view", "altcmp": "ALT Compare"}
# the particle pictures' titles and captions in both languages, naming the instrument as visitors know it; the
# manifest.json that comes with the pictures is the fallback for a picture kind not listed here
PTYPE_TEXT = {
    "th": {
        "ptype_tr40": ("Particle type — NARIT Atmos LiDAR",
                       "ชนิดอนุภาคจาก NARIT Atmos LiDAR (δ × R_att) · เส้นดำ = ALT ของเรา (กลวง = ไม่แน่ใจ, "
                       "ประ = ยอดล่าง)"),
        "ptype_mpl": ("Particle type — Mini-MPL",
                      "ชนิดอนุภาคจาก Mini-MPL ด้วยกฎเดียวกับ NARIT Atmos LiDAR ไว้เทียบ · เส้นดำบนภาพนี้ = PBL "
                      "ที่โปรแกรม SigmaMPL ของเครื่อง MPL คำนวณเอง (คนละวิธี ไม่ใช่ ALT)"),
    },
    "en": {
        "ptype_tr40": ("Particle type — NARIT Atmos LiDAR",
                       "Particle type from the NARIT Atmos LiDAR (δ × R_att) · black line = our ALT (hollow = "
                       "uncertain, dashed = lower top)"),
        "ptype_mpl": ("Particle type — Mini-MPL",
                      "Particle type from the Mini-MPL with the NARIT Atmos LiDAR's rules, for comparison · the "
                      "black line on this picture is the PBL that the MPL's own SigmaMPL software computes (a "
                      "different method, not ALT)"),
    },
}
# the option widgets' starting values; set through session state (no default= / value= on the widgets), so a
# value the viewer chose survives a visit to the other page, where these widgets are not drawn
OPTION_DEFAULTS = {"show-rti": True, "show-delta": False, "show-alt": True, "show-lines": False,
                   "show-profile": True, "show-altcmp": False, "range-delta": DELTA_RANGE, "dark": False, "lang": "th"}

# On a step or day change: back to the page top (Streamlit keeps the scroll, so a page opened at the old one's
# scroll position), and on a phone fold the menu, which otherwise stays open over the page. The step name makes
# each change a new element, so the script runs again. The game page scrolls instead to the row above the game
# (its "see the real data" button; button + game fill the screen), just below Streamlit's top bar (browser check
# 2026-12-08: on a 375x812 phone the frame starts 316 px down and the game's start button was off the screen); the
# frame may appear a moment after this script, so it is waited for. On a phone the button sits fixed in the top bar
# (ui.py), so the game itself goes just below the bar.
STEP_CHANGED_JS = """<script>/* step: {step} */
(() => {{
  const main = document.querySelector('[data-testid="stMain"]');
  const toGame = {to_game};
  const place = (n) => {{
    if (!main) return;
    const t = toGame ? main.querySelector('.st-key-go-data') : null;
    const f = toGame ? main.querySelector('.st-key-game-frame iframe') : null;
    if (toGame && !(t && f) && n < 30) {{ setTimeout(() => place(n + 1), 100); return; }}
    if (!t) {{ main.scrollTo({{top: 0}}); return; }}
    const row = t.closest('.st-key-game-top');
    const a = row && getComputedStyle(row).position === 'fixed' ? f : t;
    const head = document.querySelector('[data-testid="stHeader"]');
    main.scrollBy({{top: a.getBoundingClientRect().top - (head ? head.getBoundingClientRect().height : 0) - 4}});
  }};
  place(0);
  if (window.innerWidth < 768) {{
    const b = document.querySelector('[data-testid="stSidebar"][aria-expanded="true"] '
                                     + '[data-testid="stSidebarCollapseButton"] button');
    if (b) b.click();
  }}
}})();
</script>"""

# Streamlit 1.55's dropdown list starts at an offset from the chosen row even when every row fits; with nothing
# to scroll, the rows above it are never drawn (with the last of 7 days chosen, 18 Nov was missing). A scroll
# event on the opened list makes it read its real position (the top) and draw every row.
DROPDOWN_FIX_JS = """<script>
(() => {
  if (window.__tr40DropdownFix) return;
  window.__tr40DropdownFix = true;
  const SEL = '[data-testid="stSelectboxVirtualDropdown"] > div';
  new MutationObserver((records) => {
    for (const rec of records) {
      for (const n of rec.addedNodes) {
        const list = n.nodeType === 1 ? n.querySelector(SEL) : null;
        if (list) requestAnimationFrame(() => list.dispatchEvent(new Event('scroll')));
      }
    }
  }).observe(document.body, {childList: true, subtree: true});
})();
</script>"""

# "auto": open on a computer, folded behind » on a phone
st.set_page_config(page_title="NARIT Atmos LiDAR", page_icon="🛰️", layout="wide", initial_sidebar_state="auto")
for _k, _v in OPTION_DEFAULTS.items():
    _cur = st.session_state.get(_k)
    if _cur is None:                                        # first run, or the chosen segment tapped again
        _cur = st.session_state.get(f"_last-{_k}", _v)
    st.session_state[_k] = _cur                             # re-set each run: keeps it while its page is hidden
# re-set the page each run too: the menu's browser side sends back the label it shows, and Streamlit 1.55 does not
# push a new label when only the language changed, so after ไทย -> EN on the game page the next tap sent the old
# "เล่นเกม", matched no option and fell back to the intro. A value set here is sent with its new label.
st.session_state["step"] = st.session_state.get("step", KEYS[0])
theme ="dark" if st.session_state["dark"] else "light"
lang = st.session_state["lang"] if st.session_state["lang"] in LANGS else "th"
T = TEXT[lang]
st.markdown(ui.css(theme), unsafe_allow_html=True)
# a phone gets a narrower figure with larger text (main_v2's 8 in paper figure reads ~6 px tall at 375 px)
layout = display_plot.layout_for(st.context.headers.get("User-Agent", ""))


# Every cache below is keyed on the day's file stamp too: data pushed again for the same days is drawn anew
# without a server restart (the folder is part of the key as well)
@st.cache_data
def manifest(pics: str, day: str, stamp: tuple) -> dict:
    return load_manifest(Path(pics), day)


@st.cache_resource(max_entries=16)
def day_data(pics: str, day: str, stamp: tuple) -> display_plot.DisplayData:
    return display_plot.load_display(Path(pics) / day / manifest(pics, day, stamp)["display"])


def day_now(day: str) -> display_plot.DisplayData:
    return day_data(str(PICS_DIR), day, day_stamp(PICS_DIR, day))


@st.cache_data(max_entries=150, show_spinner=False)
def figure_png(day: str, stamp: tuple, rti: bool, lines: bool, delta: bool, alt: bool, profile: bool, altcmp: bool,
               dmin: float, dmax: float, top_m: int, time_idx: int, theme: str, layout: str):
    """The Display figure for these options (PNG bytes), or None when no panel is ticked."""
    o = Options(rti=rti, lines=lines, delta=delta, alt=alt, profile=profile, altcmp=altcmp, dmin=dmin, dmax=dmax,
                top_m=top_m, time_idx=time_idx, theme=theme, layout=layout)
    return display_plot.render_png(day_data(str(PICS_DIR), day, stamp), o)


@st.cache_data
def site_day(site: str, day: str):
    try:
        return load_site_day(Path(site), day)
    except FileNotFoundError:
        return None


@st.cache_data
def site_week(site: str):
    try:
        return load_site_week(Path(site))
    except FileNotFoundError:
        return None


@st.cache_data(max_entries=16, show_spinner=False)
def day_zip(paths: tuple, stamp: tuple) -> bytes:          # stamp: a file written again makes a new zip
    return zip_files([Path(f) for f in paths])


def _readme(text: str) -> None:
    st.markdown(text)


README_DIALOG = {k: st.dialog(TEXT[k]["readme"], width="large")(_readme) for k in LANGS}


def day_label(iso: str, lang: str) -> str:
    d = date.fromisoformat(iso)
    if lang == "en":
        return f"{d.day} {EN_MONTHS[d.month - 1]} {d.year}"
    return f"{d.day} {THAI_MONTHS[d.month - 1]} {d.year + 543}"


def step_name(key: str) -> str:
    name = STEPS[KEYS.index(key)][1]
    return name[lang] if isinstance(name, dict) else name


def nav_label(key: str) -> str:
    return f"{STEPS[KEYS.index(key)][2]}  {step_name(key)}"


def go(key: str) -> None:
    """A button's callback: runs before the next run, so the page radio can still be set."""
    st.session_state["step"] = key


def caption_html(o: Options) -> str:
    """How to read the figure, sentence by sentence for the panels that are on."""
    rti_on = o.rti or o.delta
    parts = []
    if rti_on or o.lines:
        parts.append(T["cap_axes"])
    if o.rti:
        parts.append(T["cap_rti"])
    if o.delta:
        parts.append(T["cap_delta"])
    if rti_on and o.alt:
        parts.append(T["cap_alt"])
    if o.lines:
        parts.append(T["cap_lines"])
    if o.altcmp:
        parts.append(T["cap_altcmp"])
    if o.profile:
        parts.append(T["cap_profile"])
        if rti_on:
            parts.append(T["cap_marker"])
    return f"<div class='fig-caption'>{' · '.join(parts)}</div>"


@st.cache_data(max_entries=4, show_spinner=False)
def poster_uri(path: str, stamp: tuple) -> str:
    """The poster JPG as a data: URI for the page script (stamp = (mtime, size): a new render is read again)."""
    return "data:image/jpeg;base64," + base64.b64encode(Path(path).read_bytes()).decode("ascii")


# The start screen's script (runs in the page, like STEP_CHANGED_JS): the poster and a big play button over the
# video; the video's own controls stay hidden until it plays, so the big button is the one thing to press. The
# play() call runs inside the tap, so a phone plays it WITH sound (a video started by itself must be
# muted). playsinline keeps an iPhone from opening Apple's full-screen player over "skip" (Streamlit's video has no
# such option). When the video ends it presses "skip", which opens the game. Set up again when the language changes.
# No tag-like text ("<b>", "</", "n<50") anywhere in it: st.html runs DOMPurify, which drops such a script whole
# (browser check 2026-12-08), so the button is built with createElement and the label goes in as a JSON string.
SPLASH_JS = """<script>/* splash-video: {lang} */
(() => {{
  const poster = '{poster}';
  const setUp = (n) => {{
    const v = document.querySelector('.st-key-splash-video video');
    if (!v) {{ if (n < 50) setTimeout(() => setUp(n + 1), 100); return; }}
    if (v.dataset.splash === '{lang}') return;
    v.dataset.splash = '{lang}';
    if (poster) v.poster = poster;
    v.playsInline = true;
    v.setAttribute('playsinline', '');
    const box = v.parentElement;
    box.querySelectorAll('.splash-play').forEach((b) => b.remove());
    if (!v.dataset.splashEnd) {{
      v.dataset.splashEnd = '1';
      v.addEventListener('ended', () => {{
        const s = document.querySelector('.st-key-intro-skip button');
        if (s) s.click();
      }});
    }}
    if (!v.paused) return;
    v.controls = false;
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'splash-play';
    const icon = document.createElement('b');
    icon.textContent = '▶';
    const text = document.createElement('span');
    text.textContent = {label};
    b.append(icon, text);
    box.appendChild(b);
    b.addEventListener('click', () => {{ b.remove(); v.muted = false; v.play(); }});
    v.addEventListener('play', () => {{ b.remove(); v.controls = true; }});
  }};
  setUp(0);
}})();
</script>"""


def js_text(text: str) -> str:
    """A JavaScript string literal of the text that stays readable and holds no "<" (see SPLASH_JS)."""
    return json.dumps(text, ensure_ascii=False).replace("<", "\\u003c")


def intro_page() -> None:
    """The full-screen start (user 2026-12-08): ไทย | EN and "skip" on top, the narrated video in the middle with a
    big play button over its first frame; the video's end, or "skip", opens the game."""
    with st.container(key="splash-top", horizontal=True, horizontal_alignment="distribute",
                      vertical_alignment="center"):
        st.segmented_control(T["lang"], LANGS, format_func=LANG_LABEL.get, key="lang", label_visibility="collapsed")
        st.button(T["skip"], key="intro-skip", on_click=go, args=("game",))
    video = MEDIA_DIR / VIDEO_NAME.format(lang=lang)
    if not video.is_file():
        st.info(T["no_video"])
        return
    with st.container(key="splash-video"):
        st.video(str(video))
    poster = MEDIA_DIR / POSTER_NAME.format(lang=lang)
    uri = poster_uri(str(poster), (poster.stat().st_mtime_ns, poster.stat().st_size)) if poster.is_file() else ""
    st.html(SPLASH_JS.format(lang=lang, poster=uri, label=js_text(T["play"])), unsafe_allow_javascript=True)


def game_page() -> None:
    """The way on to the real data above the game (user 2026-12-08: video -> game -> data; the game file is the
    user's, so the button is the page's), then the LiDAR game as it is, in a frame filling the rest of the screen,
    starting in the site's language."""
    with st.container(key="game-top", horizontal=True, horizontal_alignment="right"):
        st.button(T["btn_data"], key="go-data", type="primary", on_click=go, args=("display",))
    if not GAME_FILE.is_file():
        st.info(T["no_game"])
        return
    with st.container(key="game-frame"):            # the key scopes ui.css's full-screen frame and the scroll to it
        components.html(ui.game_html(GAME_FILE.read_text(encoding="utf-8"), lang), height=GAME_HEIGHT[layout],
                        scrolling=False)


def display_page(day: str) -> None:
    d = day_now(day)
    left, right = st.columns([1, 3])
    with left:
        with st.container(border=True, key="opts"):
            # user 2026-12-03: ∥ and ⊥ together (no channel choice); NRB standard 0-1 and 15 km (nothing to set)
            rti = st.checkbox(OPTION_NAMES["rti"], key="show-rti")
            delta = st.checkbox(OPTION_NAMES["delta"], key="show-delta")
            alt = st.checkbox(OPTION_NAMES["alt"], key="show-alt", disabled=not (rti or delta))   # on the RTIs
            lines = st.checkbox(OPTION_NAMES["lines"], key="show-lines")
            profile = st.checkbox(OPTION_NAMES["profile"], key="show-profile")
            altcmp = st.checkbox(OPTION_NAMES["altcmp"], key="show-altcmp")
            if delta:                              # δ has no standard range like NRB's 0-1
                dmin, dmax = st.slider(T["drange"], 0.0, 0.5, step=0.01, format="%.2f", key="range-delta")
            else:                                  # not drawn: a steady cache key
                dmin, dmax = DELTA_RANGE
            times = d.times
            tkey = f"time-{day}"
            if st.session_state.get("_time_day") != day or tkey not in st.session_state:
                st.session_state[tkey] = nearest_index(times, st.session_state.get("time_hhmm"))
                st.session_state["_time_day"] = day
            idx = st.select_slider(T["time"], list(range(len(times))), format_func=lambda i: times[i], key=tkey,
                                   disabled=not profile)
            if times:
                st.session_state["time_hhmm"] = times[idx]
    o = Options(rti=rti, lines=lines, delta=delta, alt=alt, profile=profile, altcmp=altcmp, dmin=float(dmin),
                dmax=float(dmax), top_m=DEFAULT_TOP_M, time_idx=int(idx), theme=theme, layout=layout)
    with right:
        png = figure_png(day, day_stamp(PICS_DIR, day), o.rti, o.lines, o.delta, o.alt, o.profile, o.altcmp,
                         o.dmin, o.dmax, o.top_m, o.time_idx, o.theme, o.layout)
        if png is None:
            st.info(T["no_panel"])
        else:
            with st.container(border=True, key="pic-display"):
                st.image(png, width="stretch")
                st.markdown(caption_html(o), unsafe_allow_html=True)


def ptype_page(day: str) -> None:
    entries = manifest(str(PICS_DIR), day, day_stamp(PICS_DIR, day))["pictures"]
    for e in entries:
        title, caption = e["title"], e["caption"]
        title, caption = PTYPE_TEXT[lang].get(e["kind"], (title, caption))
        with st.container(border=True, key=f"pic-{e['kind']}"):
            st.markdown(f"<div class='card-title'>{ui.escape(title)}</div>", unsafe_allow_html=True)
            st.image(str(PICS_DIR / day / e["file"]), width="stretch")
            st.caption(caption)
    if not any(e["kind"] == "ptype_mpl" for e in entries):
        st.info(T["no_mpl"])


days = picture_days(PICS_DIR)
if not days:
    st.error(T["no_data"])
    st.stop()
W = site_week(str(SITE_DIR))

# ---- sidebar (main_v2's: logo, then the workflow)
with st.sidebar:
    st.markdown("<div class='logo'><b>NARIT Atmos LiDAR</b><span>TR40 · 532 nm</span></div>",
                unsafe_allow_html=True)
    # a dropdown (user 2026-12-03); DROPDOWN_FIX_JS makes Streamlit 1.55 draw all of its rows. One box per
    # language sharing one chosen day: Streamlit 1.55 keeps a box's shown text when only its option labels change
    # (after ไทย -> EN it still read "20 พ.ย. 2569"), so a language switch draws a new box seeded with the day
    chosen = st.session_state.get("day_iso")
    if chosen not in days:
        chosen = days[-1]
    # the page the radio below will return (a page button's callback has set it already); read now so the day
    # box keeps its place above the menu on the data pages and is left out on the intro and the game
    on_data = st.session_state.get("step", KEYS[0]) in DATA_STEPS
    day = chosen
    if on_data:
        dkey = f"day-{lang}"
        if st.session_state.get("_day_lang") != lang or st.session_state.get(dkey) not in days:
            st.session_state[dkey] = chosen
        day = st.selectbox(T["date"], days, format_func=lambda iso: day_label(iso, lang), key=dkey)
        st.session_state["day_iso"] = day
        st.session_state["_day_lang"] = lang
    st.markdown("<div class='nav-label'>WORKFLOW</div>", unsafe_allow_html=True)
    step = st.radio("WORKFLOW", KEYS, format_func=nav_label, key="step", label_visibility="collapsed")
    P = site_day(str(SITE_DIR), day) if step in DATA_STEPS else None
    open_readme = False
    if P is not None:
        st.markdown(f"<div class='nav-label'>{ui.escape(T['data'])}</div>", unsafe_allow_html=True)
        files = day_files(SITE_DIR, P)
        if files:                     # one download (user 2026-12-03): summary CSV + profiles NetCDF + README
            stamp = tuple((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files)
            st.download_button(T["zip"], day_zip(tuple(str(f) for f in files), stamp),
                               file_name=f"TR40-{day}.zip", mime="application/zip", key="dl-zip")
        if (SITE_DIR / README_REL).is_file():          # read on the page, not downloaded (user 2026-12-03)
            open_readme = st.button(T["readme"], key="readme")
    if W is not None:
        st.caption(T["footer"].format(license=W["license"]))

if open_readme:                                   # a dialog opens from the page, not from inside the sidebar
    README_DIALOG[lang]((SITE_DIR / README_REL).read_text(encoding="utf-8"))

# ---- page
if step == "intro":                               # full screen: no hint, header or dark-mode switch
    st.markdown(ui.splash_css(), unsafe_allow_html=True)
else:
    hint = T["hint"] if step in DATA_STEPS else T["hint_page"]   # the game has no day box
    st.markdown(f"<div class='hint'>{ui.escape(hint)}</div>", unsafe_allow_html=True)
    hl, hr = st.columns([4, 1.3], vertical_alignment="center")  # room for ไทย | EN on one line at 1280 px
    hl.markdown(ui.header_html(step_name(step), T[f"sub_{step}"], day_label(day, lang) if step in DATA_STEPS else ""),
                unsafe_allow_html=True)
    with hr:                                      # on the page, not in the menu: a phone sees it without » first
        st.segmented_control(T["lang"], LANGS, format_func=LANG_LABEL.get, key="lang", label_visibility="collapsed")
        st.toggle(T["dark"], key="dark")

if step == "intro":
    intro_page()
elif step == "game":
    game_page()
elif step == "display":
    display_page(day)
else:
    ptype_page(day)

for _k in OPTION_DEFAULTS:                            # what a segment tapped again goes back to
    st.session_state[f"_last-{_k}"] = st.session_state[_k]

shown = st.session_state.get("_shown_step")              # a day picked in the menu counts as a change too
st.session_state["_shown_step"] = (step, day)
if shown is not None and shown != (step, day):
    st.html(STEP_CHANGED_JS.format(step=f"{step} {day}", to_game="true" if step == "game" else "false"),
            unsafe_allow_javascript=True)
st.html(DROPDOWN_FIX_JS, unsafe_allow_javascript=True)

# warm the cache: every day's default view (in this viewer's layout) is drawn once per server, so picking a day
# shows it at once
for _d in days:
    try:
        figure_png(_d, day_stamp(PICS_DIR, _d), True, False, False, True, True, False, *DELTA_RANGE, DEFAULT_TOP_M,
                   0, "light", layout)
    except (OSError, KeyError, ValueError):
        pass                                      # a broken day shows its own error when it is opened
