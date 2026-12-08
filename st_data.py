"""Read the data the site build already wrote (site/data/*.js) so the Streamlit page shows the same numbers.

The .js files are `window.X = {json};` lines; the JSON after the last " = " on the last line is the payload.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from pathlib import Path

THAI_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.",
               "ธ.ค."]


def _read_js(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found — build the site first (build_site)")
    last = path.read_text(encoding="utf-8").strip().splitlines()[-1]
    return json.loads(last.split(" = ", 1)[1].rstrip(";"))


def load_site_week(site_dir: Path) -> dict:
    return _read_js(Path(site_dir) / "data" / "week.js")


def load_site_day(site_dir: Path, day: str) -> dict:
    return _read_js(Path(site_dir) / "data" / f"{day}.js")


README_REL = "downloads/README.md"


def day_files(site_dir: Path, payload: dict) -> list:
    """The day's downloads that exist, in this order: summary CSV, profiles NetCDF, the README."""
    rels = (payload["downloads"]["csv"], payload["downloads"]["nc"], README_REL)
    return [Path(site_dir) / r for r in rels if (Path(site_dir) / r).is_file()]


def zip_files(files) -> bytes:
    """One .zip of the files (flat, by name): the day's single download."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, arcname=Path(f).name)
    return buf.getvalue()


# ---- main_v2 pictures (written by render_pictures.py) ----------------------------------------------
MANIFEST_NAME = "manifest.json"


def load_manifest(pictures_dir: Path, day: str) -> dict:
    path = Path(pictures_dir) / day / MANIFEST_NAME
    if not path.is_file():
        raise FileNotFoundError(f"no pictures for {day} in {Path(pictures_dir).name}/ — "
                                "draw them first (render_pictures)")
    return json.loads(path.read_text(encoding="utf-8"))


def picture_days(pictures_dir: Path) -> list:
    """Days (YYYY-MM-DD) that have a manifest, oldest first."""
    folder = Path(pictures_dir)
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir()          # not "<day>.tmp" or a hand copy: not a date
                  if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name) and (p / MANIFEST_NAME).is_file())


def day_stamp(pictures_dir: Path, day: str) -> tuple:
    """(name, mtime_ns, size) of each file in the day's folder: changes whenever the day is drawn again."""
    folder = Path(pictures_dir) / day
    if not folder.is_dir():
        return ()
    out = []
    for p in folder.iterdir():
        if p.is_file():
            st_ = p.stat()
            out.append((p.name, st_.st_mtime_ns, st_.st_size))
    return tuple(sorted(out))
