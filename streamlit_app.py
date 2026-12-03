"""TR40 LiDAR — main_v2 on the web: main_v2's own pictures of one week in a frame that looks like main_v2.

Reads pictures/<day>/ (manifest.json + images, drawn by render_pictures.py) and site/ (file counts and the
downloads, from build_site) next to this file, or the folders named by TR40_SHOWCASE_PICTURES /
TR40_SHOWCASE_SITE. Needs only st_data.py beside it — no main_v2, Tk or matplotlib — so the packed deploy
folder runs on Streamlit Community Cloud as it is. View only.
"""
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

import streamlit as st
from st_data import THAI_MONTHS, load_manifest, load_site_day, load_site_week, picture_days

HERE = Path(__file__).resolve().parent
SITE_DIR = Path(os.environ.get("TR40_SHOWCASE_SITE", HERE / "site"))
PICS_DIR = Path(os.environ.get("TR40_SHOWCASE_PICTURES", HERE / "pictures"))

# (key, name, icon, main_v2 step number) — same as web_showcase/pictures.py STEPS
STEPS = (("files", "ได้ไฟล์มา", "🌅", None),
         ("depol", "Depolarization", "🧭", 3),
         ("alt", "ALT", "📊", 4),
         ("display", "Display / Visualize", "🌈", 6),
         ("ptype", "Particle type", "🧩", 8))
KEYS = [s[0] for s in STEPS]
SUBTITLES = {
    "files": "ไฟล์สัญญาณดิบที่ TR40 บันทึกได้ในวันนี้ — จุดเริ่มของทุกขั้นตอน",
    "depol": "NRB ช่อง ∥ / ⊥ จาก PMT สองตัว และอัตราส่วน depolarization δ",
    "alt": "ยอดชั้นละออง (Aerosol Layer Top) ที่ TR40 หาเองทุกโปรไฟล์ เทียบ PBL ของ Mini-MPL",
    "display": "Range-Time Intensity · Prototype vs Mini MPL · NRB ต่อเวลา",
    "ptype": "ชนิดอนุภาคจากสองแกน δ × R_att · TR40 เทียบ Mini-MPL",
}
PER_TIME = {"files": ("raw_analog", "raw_photon"), "display": ("nrb_compare",)}
MPL_KINDS = {"display": ("rti_mpl", "rti_lines", "nrb_compare"), "ptype": ("ptype_mpl", "ptype_compare")}
CHANNEL_LABEL = {"parallel": "∥ parallel", "perpendicular": "⊥ perpendicular"}

CSS = """<style>
.stApp { background: #F5F4F2; color: #35375B; }
[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E7E2DC; }
.logo { margin: 0 0 10px 2px; line-height: 1.15; }
.logo b { display: block; font-size: 22px; color: #35375B; }
.logo span { font-size: 11px; color: #6B6E84; }
.nav-label { font-size: 10px; font-weight: 700; letter-spacing: .08em; color: #9CA0B4; margin: 14px 0 2px 2px; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [role="radiogroup"] label { width: 100%; padding: 8px 10px; border-radius: 8px;
  color: #35375B; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #FAF6F2; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #FFE4DC; color: #FF5632;
  font-weight: 600; }
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
.hint { font-size: 13px; color: #6B6E84; margin-bottom: 4px; }
.page-header { margin: 2px 0 14px; }
.page-header .ph-title { font-size: 26px; font-weight: 700; color: #35375B; }
.page-header .ph-sub { font-size: 14px; color: #6B6E84; }
[class*="st-key-pic-"] { background: #FFFFFF; border-color: #E7E2DC !important; border-radius: 12px; }
.card-title { font-weight: 700; color: #35375B; }
</style>"""

# On a step change: back to the page top (Streamlit keeps the scroll, so "next" opened the next step at its
# bottom), and on a phone fold the menu, which otherwise stays open over the page. The step name makes each
# change a new element, so the script runs again.
STEP_CHANGED_JS = """<script>/* step: {step} */
(() => {{
  const main = document.querySelector('[data-testid="stMain"]');
  if (main) main.scrollTo({{top: 0}});
  if (window.innerWidth < 768) {{
    const b = document.querySelector('[data-testid="stSidebar"][aria-expanded="true"] '
                                     + '[data-testid="stSidebarCollapseButton"] button');
    if (b) b.click();
  }}
}})();
</script>"""

# "auto": open on a computer, folded behind » on a phone
st.set_page_config(page_title="TR40 LiDAR", page_icon="🛰️", layout="wide", initial_sidebar_state="auto")
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data
def manifest(pics: str, day: str) -> dict:         # the folder is part of the cache key
    return load_manifest(Path(pics), day)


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


def thai_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {THAI_MONTHS[d.month - 1]} {d.year + 543}"


def nav_label(key: str) -> str:
    _, name, icon, n = STEPS[KEYS.index(key)]
    return f"{icon}  {name}" if n is None else f"{icon}  {n} · {name}"


def header(key: str) -> str:
    _, name, _, n = STEPS[KEYS.index(key)]
    return name if n is None else f"Step {n} · {name}"


def go(delta: int) -> None:
    i = KEYS.index(st.session_state.get("step", KEYS[0]))
    st.session_state["step"] = KEYS[min(max(i + delta, 0), len(KEYS) - 1)]


def card(e: dict, day: str) -> None:
    key = "pic-" + re.sub(r"\W", "_", f"{e['kind']}-{e['channel'] or ''}-{e['time'] or ''}")
    with st.container(border=True, key=key):
        st.markdown(f"<div class='card-title'>{e['title']}</div>", unsafe_allow_html=True)
        st.image(str(PICS_DIR / day / e["file"]), width="stretch")
        st.caption(e["caption"])


days = picture_days(PICS_DIR)
if not days:
    st.error("ยังไม่มีภาพในโฟลเดอร์ pictures/ — วาดภาพก่อนด้วย `python -m web_showcase.render_pictures`")
    st.stop()
W = site_week(str(SITE_DIR))

# ---- sidebar (main_v2's: logo, then the workflow)
with st.sidebar:
    st.markdown("<div class='logo'><b>LiDAR</b><span>Analysis Suite · TR40 532 nm</span></div>",
                unsafe_allow_html=True)
    day = st.selectbox("วันที่", days, index=len(days) - 1, format_func=thai_date, key="day")
    st.markdown("<div class='nav-label'>WORKFLOW</div>", unsafe_allow_html=True)
    step = st.radio("WORKFLOW", KEYS, format_func=nav_label, key="step", label_visibility="collapsed")
    P = site_day(str(SITE_DIR), day)
    if P is not None:
        st.markdown("<div class='nav-label'>ดาวน์โหลดข้อมูลวันนี้ (TR40)</div>", unsafe_allow_html=True)
        for rel, text, mime in ((P["downloads"]["csv"], "สรุปรายโปรไฟล์ (.csv)", "text/csv"),
                                (P["downloads"]["nc"], "โปรไฟล์ความสูง × เวลา (.nc)", "application/x-netcdf"),
                                ("downloads/README.md", "คำอธิบายข้อมูล (README)", "text/markdown")):
            path = SITE_DIR / rel
            if path.is_file():
                st.download_button(text, path.read_bytes(), file_name=path.name, mime=mime, key=f"dl-{rel}")
    if W is not None:
        st.caption(f"ข้อมูล: NARIT · LiDAR TR40 532 nm เชียงใหม่ · สัญญาอนุญาต: {W['license']} · "
                   f"เวลาท้องถิ่น (UTC+7)")

# ---- page
st.markdown("<div class='hint'>แตะ » มุมซ้ายบน เพื่อเลือกขั้นตอนและวันที่</div>", unsafe_allow_html=True)
st.markdown(f"<div class='page-header'><div class='ph-title'>{header(step)}</div>"
            f"<div class='ph-sub'>{SUBTITLES[step]} · {thai_date(day)}</div></div>", unsafe_allow_html=True)

M = manifest(str(PICS_DIR), day)
entries = [e for e in M["pictures"] if e["step"] == step]

if step == "files" and P is not None:
    f = P["files"]
    cols = st.columns(3)
    cols[0].metric("ไฟล์ดิบ TR40", f["n_raw"] if f["n_raw"] is not None else "–")
    cols[1].metric("ไฟล์ Mini-MPL", f["n_mpl"] if f["n_mpl"] is not None else "–")
    cols[2].metric("โปรไฟล์", f["n_profiles"])
    cols = st.columns(3)
    cols[0].metric("ช่วงเวลา", f"{f['first']}–{f['last']}" if f["first"] else "–")
    shots = f.get("shots_median")
    cols[1].metric("shot ต่อโปรไฟล์", f"{shots:,}" if shots is not None else "–")

whole_day = [e for e in entries if e["kind"] not in PER_TIME.get(step, ())]
per_time = [e for e in entries if e["kind"] in PER_TIME.get(step, ())]
for e in whole_day:
    card(e, day)
if per_time:
    st.markdown("<div class='nav-label'>ต่อเวลา</div>", unsafe_allow_html=True)
    ch = st.segmented_control("ช่อง", list(CHANNEL_LABEL), format_func=CHANNEL_LABEL.get, default="parallel",
                              key=f"channel-{step}") or "parallel"
    times = sorted({e["time"] for e in per_time if e["channel"] == ch})
    if len(times) > 1:
        t = st.select_slider("เวลา (ท้องถิ่น)", times, key=f"time-{step}-{ch}")
    elif times:
        t = times[0]
        st.caption(f"เวลา {t} (มีภาพเวลาเดียว)")
    else:
        t = None
    for e in per_time:
        if e["channel"] == ch and e["time"] == t:
            card(e, day)
if step in MPL_KINDS and not any(e["kind"] in MPL_KINDS[step] for e in entries):
    st.info("ไม่มีภาพ Mini-MPL วันนี้")

# ---- walk the workflow like main_v2's sidebar order
i = KEYS.index(step)
c1, c2 = st.columns(2)
c1.button(f"← {header(KEYS[i - 1])}" if i > 0 else "← step ก่อน", on_click=go, args=(-1,), disabled=i == 0,
          key="prev", width="stretch")
c2.button(f"step ถัดไป: {header(KEYS[i + 1])} →" if i < len(KEYS) - 1 else "step ถัดไป →", on_click=go,
          args=(1,), disabled=i == len(KEYS) - 1, key="next", width="stretch")

shown = st.session_state.get("_shown_step")
st.session_state["_shown_step"] = step
if shown is not None and shown != step:
    st.html(STEP_CHANGED_JS.format(step=step), unsafe_allow_javascript=True)
