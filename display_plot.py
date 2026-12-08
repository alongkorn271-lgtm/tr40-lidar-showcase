"""main_v2's Step 6 Display figure for one day, drawn with matplotlib alone (no Tk, no web framework).

The day's data sits in a small display.npz (save_display / load_display); the web app draws the figure from it on
demand with render_png. The look is main_v2's Display page: jet RTI with black gaps, white ALT line with a black
halo and one kind of ALT point, main_v2's paper fonts (STIX bold). ∥ and ⊥ are shown together (user 2026-12-03):
one RTI each, one "RTI as lines" each, and both profiles on one panel in main_v2's both-channel colours (∥ navy,
⊥ orange); δ_v is its own RTI. A phone gets the "phone" layout: the same drawing on a narrower figure, so its text
reads at 375 px, with short titles. The height axis is standard at 15 km. "RTI as lines" is main_v2's
_render_rti_lines_panel for the TR40 alone.
Only TR40 data: no Mini-MPL line or panel is drawn here.

This file is copied as it is next to the deploy app, so it imports nothing from this repo.
"""
from __future__ import annotations

import io
import math
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import matplotlib
import numpy as np
from matplotlib import patheffects
from matplotlib import ticker as mticker
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import Normalize
from matplotlib.figure import Figure

DEFAULT_TOP_M = 15000                  # user 2026-12-03: the figure is standard at 15 km (no top choice)
NRB_RANGE = (0.0, 1.0)
DELTA_RANGE = (0.0, 0.2)
R_MAX_M = 15000.0                      # rows kept in display.npz
# every PNG is this wide: Streamlit 1.55 shrinks (bilinear) and re-encodes a wider image on every st.image call
PNG_W_PX = 1460
PROTO_LEGEND = "TR40 aerosol layer top (ALT)"

TITLE = {"par": "NRB ∥ (parallel)", "perp": "NRB ⊥ (perpendicular)", "delta": "δ_v (calibrated)"}
NRB_LABEL = "Normalized Relative Backscatter (a.u.)"
VALUE_LABEL = {"par": NRB_LABEL, "perp": NRB_LABEL, "delta": "δ_v (calibrated)"}
SHORT_TITLE = {"par": "NRB ∥", "perp": "NRB ⊥", "delta": "δ_v (cal)"}           # phone: the page's own labels
SHORT_VALUE_LABEL = {"par": "NRB (a.u.)", "perp": "NRB (a.u.)", "delta": "δ_v (cal)"}
PROFILE_COLOR = "#FF5632"              # main_v2 _line_style("proto"): the ALT Compare line
PAR_COLOR = "#35375B"                  # main_v2 _profile_curve_style, both channels: ∥ navy
PERP_COLOR = "#FF5632"                 #   ⊥ orange
SYMBOL = {"par": "∥", "perp": "⊥"}
LINES_COLOR = "#2b8ca6"                # main_v2 _render_rti_lines_panel: the prototype's teal
LINES_ANCHOR = "#c9ced6"               # the grey line at each profile's time
LINES_SCALE = 0.8                      # a full-amplitude profile deflects 0.8 of the slot spacing: no overlap
Y_FLOOR_M = 120.0                      # main_v2 RTI y min, always a labelled tick
YTICK_M = {2000: 500, 4000: 500, 8000: 1000, 15000: 2000}


@dataclass(frozen=True)
class Layout:
    """Figure geometry in inches and text sizes in points (title, label, tick, legend)."""
    fig_w_in: float
    left_in: float
    right_in: float
    above_in: float
    below_in: float
    panel_h_in: dict
    cbar_pad_in: float
    cbar_w_in: float
    font_pt: tuple
    max_xlabels: int
    short_text: bool                   # short titles and value labels


# desktop = main_v2's geometry (_apply_layout: every panel shares the left/right edges, RTI : line = 1.10 : 0.72)
# with smaller text than _paper_rc (17/15/12 pt read ~22/19/15 px next to the page's 14-15 px text where the
# figure is shown ~736 px wide, user 2026-12-03 "ให้สมดุล"): titles ~19 px, labels ~16 px, ticks ~14 px there
# (~14/12/11 px at 553 px, a 1280 px screen). phone = half as wide with near-paper point sizes, so a 375 px
# screen shows the text ~11-14 px tall.
LAYOUTS = {
    "desktop": Layout(8.0, 0.95, 1.25, 0.45, 1.05, {"rti": 3.0, "lines": 3.0, "profile": 2.0, "altcmp": 2.0},
                      0.12, 0.14, (15, 12.5, 11, 11), 12, False),
    "phone": Layout(4.0, 0.72, 0.85, 0.40, 0.80, {"rti": 2.6, "lines": 2.6, "profile": 1.9, "altcmp": 1.9},
                    0.08, 0.12, (13, 12, 10, 10), 6, True),
}

FIG_COLORS = {"light": {"face": "#FFFFFF", "text": "#000000"},
              "dark": {"face": "#25273D", "text": "#F5F4F2"}}

# main_v2 _paper_rc() with its defaults; STIXGeneral ships with matplotlib (Times New Roman is not on the server)
WEB_RC = {
    "font.family": "STIXGeneral",
    "mathtext.fontset": "stix",
    "font.weight": "bold",
    "text.color": "black",
    "axes.edgecolor": "black", "axes.labelcolor": "black",
    "xtick.color": "black", "ytick.color": "black",
    "axes.titlesize": 17, "axes.titleweight": "bold", "axes.titlecolor": "black",
    "axes.labelsize": 15, "axes.labelweight": "bold",
    "xtick.labelsize": 12, "ytick.labelsize": 12,
    "legend.fontsize": 12,
}

def rc_for(layout: str) -> dict:
    """WEB_RC (main_v2's paper look) with the layout's text sizes."""
    title, label, tick, legend = LAYOUTS.get(layout, LAYOUTS["desktop"]).font_pt
    return {**WEB_RC, "axes.titlesize": title, "axes.labelsize": label, "xtick.labelsize": tick,
            "ytick.labelsize": tick, "legend.fontsize": legend}


def layout_for(user_agent: Optional[str]) -> str:
    """"phone" for a phone browser (its User-Agent says "Mobi", as Android and iPhone browsers do), else "desktop"."""
    return "phone" if user_agent and "Mobi" in user_agent else "desktop"


_DRAW_LOCK = threading.Lock()          # rcParams are global: one figure at a time
_HHMM = re.compile(r"(\d{1,2}):(\d{2})")


@dataclass(frozen=True)
class DisplayData:
    """One day: matrices are (len(r), len(times)) float32; conf items are "good", "uncertain" or "".
    par_den / perp_den = main_v2's denoised NRB (ALT's FFT low-pass) that its RTI-as-lines draws; None in a file
    written before they were kept (the lines then use the raw NRB, as main_v2 does without a denoised matrix)."""
    date: str
    r: np.ndarray
    times: tuple
    par: np.ndarray
    perp: np.ndarray
    delta: np.ndarray
    alt: np.ndarray
    conf: tuple
    par_den: Optional[np.ndarray] = None
    perp_den: Optional[np.ndarray] = None


@dataclass(frozen=True)
class Options:
    rti: bool = True                   # Prototype RTI, ∥ and ⊥ together (user 2026-12-03)
    lines: bool = False                # main_v2's "RTI as lines", ∥ and ⊥ (NRB only, as main_v2)
    delta: bool = False                # the δ_v RTI
    alt: bool = True                   # the ALT overlay on every RTI
    profile: bool = True               # ∥ and ⊥ profiles on one panel
    altcmp: bool = False
    dmin: float = DELTA_RANGE[0]       # the δ_v colour range (NRB is standard 0-1)
    dmax: float = DELTA_RANGE[1]
    top_m: int = DEFAULT_TOP_M
    time_idx: int = 0
    theme: str = "light"
    layout: str = "desktop"

    def panels(self) -> tuple:
        """Panels to draw, top to bottom in main_v2's order (the ALT overlay is not a panel)."""
        return tuple(p for p, on in (("rti_par", self.rti), ("rti_perp", self.rti), ("rti_delta", self.delta),
                                     ("lines_par", self.lines), ("lines_perp", self.lines),
                                     ("profile", self.profile), ("altcmp", self.altcmp)) if on)


def save_display(path: Path, d: DisplayData) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    den = {k: np.asarray(v, dtype=np.float32) for k, v in (("par_den", d.par_den), ("perp_den", d.perp_den))
           if v is not None}
    np.savez_compressed(path, date=np.array(d.date), r=np.asarray(d.r, dtype=np.float32),
                        times=np.array(list(d.times), dtype=str),
                        par=np.asarray(d.par, dtype=np.float32), perp=np.asarray(d.perp, dtype=np.float32),
                        delta=np.asarray(d.delta, dtype=np.float32), alt=np.asarray(d.alt, dtype=np.float32),
                        conf=np.array(list(d.conf), dtype=str), **den)
    return path


def load_display(path: Path) -> DisplayData:
    with np.load(Path(path), allow_pickle=False) as z:
        return DisplayData(date=str(z["date"]), r=z["r"], times=tuple(str(t) for t in z["times"]),
                           par=z["par"], perp=z["perp"], delta=z["delta"], alt=z["alt"],
                           conf=tuple(str(c) for c in z["conf"]),
                           par_den=z["par_den"] if "par_den" in z.files else None,
                           perp_den=z["perp_den"] if "perp_den" in z.files else None)


def _minutes(hhmm: str) -> Optional[int]:
    m = list(_HHMM.finditer(str(hhmm)))
    return int(m[-1].group(1)) * 60 + int(m[-1].group(2)) if m else None


def nearest_index(times: Sequence[str], hhmm: Optional[str]) -> int:
    """Index of the profile closest in clock time to hhmm (0 when there is nothing to match)."""
    want = None if hhmm is None else _minutes(hhmm)
    if not times or want is None:
        return 0
    dist = [abs(m - want) if m is not None else math.inf for m in (_minutes(t) for t in times)]
    return int(np.argmin(dist))


def draw_alt_points(ax, x, y, ink: str = "#0b0b0b") -> bool:
    """ALT points, one kind for every top (user 2026-12-03: no confident / uncertain split): filled, ink colour."""
    y = np.asarray(y, dtype=float)
    n = min(len(x), len(y))
    x, y = np.asarray(x)[:n], y[:n]
    ok = np.isfinite(y)
    if not ok.any():
        return False
    ax.plot(x[ok], y[ok], "o", color=ink, ms=5, ls="none", zorder=5)
    return True


def _kind(p: str) -> str:
    """"rti_par" -> "rti", "lines_perp" -> "lines", "profile" -> "profile"."""
    return p.split("_")[0]


def _channel(p: str) -> str:
    return p.split("_", 1)[1] if "_" in p else ""


def _layout(o: Options) -> Layout:
    return LAYOUTS.get(o.layout, LAYOUTS["desktop"])


def new_figure(o: Options) -> Figure:
    lay = _layout(o)
    h = sum(lay.above_in + lay.panel_h_in[_kind(p)] + lay.below_in for p in o.panels())
    fig = Figure(figsize=(lay.fig_w_in, max(h, 1.0)))
    FigureCanvasAgg(fig)
    return fig


def _yticks_with_floor(ymin: float, ymax: float, ytick: float) -> list:
    """main_v2: the ymin floor (120 m) + every ytick multiple above it, so the axis bottom is labelled."""
    ticks = [ymin]
    t = (math.floor(ymin / ytick) + 1) * ytick
    while t <= ymax + 1e-6:
        if t > ymin:
            ticks.append(t)
        t += ytick
    return ticks


def _time_axis(ax, times: Sequence[str], max_labels: int) -> None:
    n = len(times)
    step = max(1, math.ceil(n / max_labels))
    xt = np.arange(0, n, step)
    ax.set_xticks(xt)
    ax.set_xticklabels([times[k] for k in xt], rotation=30, ha="right")
    ax.tick_params(axis="x", pad=1)
    ax.set_xlim(0, max(n - 1, 1))


def _height_axis(ax, top_m: int) -> None:
    ax.set_yticks(_yticks_with_floor(Y_FLOOR_M, float(top_m), YTICK_M.get(top_m, 1000)))
    ax.set_ylim(Y_FLOOR_M, float(top_m))
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:.0f}"))


def _paint(fig: Figure, axes: dict, colors: dict) -> None:
    """Theme colours for the frame and text; the data colours (jet, white ALT line, black halo) stay."""
    face, text = colors["face"], colors["text"]
    fig.set_facecolor(face)
    for name, ax in axes.items():
        if not name.startswith("cbar"):
            ax.set_facecolor(face)
        ax.title.set_color(text)
        ax.xaxis.label.set_color(text)
        ax.yaxis.label.set_color(text)
        ax.tick_params(which="both", colors=text)
        for s in ax.spines.values():
            s.set_edgecolor(text)
        leg = ax.get_legend()
        if leg is not None:
            leg.get_frame().set_facecolor(face)
            leg.get_frame().set_edgecolor(text)
            for t in leg.get_texts():
                t.set_color(text)


def draw(fig: Figure, d: DisplayData, o: Options) -> dict:
    """Draw o.panels() for day d on fig (call inside matplotlib.rc_context(rc_for(o.layout)))."""
    panels = o.panels()
    lay = _layout(o)
    W, H = fig.get_size_inches()
    ax_w = W - lay.left_in - lay.right_in
    titles = SHORT_TITLE if lay.short_text else TITLE
    values = SHORT_VALUE_LABEL if lay.short_text else VALUE_LABEL
    data = {"par": d.par, "perp": d.perp, "delta": d.delta}
    den = {"par": d.par_den, "perp": d.perp_den}
    r = np.asarray(d.r, dtype=float)
    times = tuple(d.times)
    nT = len(times)
    i = int(np.clip(o.time_idx, 0, max(nT - 1, 0)))
    x = np.arange(nT)
    span = f"({times[0]}-{times[-1]})" if times else ""
    colors = FIG_COLORS.get(o.theme, FIG_COLORS["light"])
    ink = colors["text"] if o.theme == "dark" else "#0b0b0b"     # ALT points off the RTI: black vanishes on dark
    axes = {}
    top = H
    for p in panels:
        kind, ch = _kind(p), _channel(p)
        top -= lay.above_in
        h = lay.panel_h_in[kind]
        bottom = top - h
        ax = fig.add_axes([lay.left_in / W, bottom / H, ax_w / W, h / H])
        axes[p] = ax
        if kind == "rti":
            lo, hi = NRB_RANGE
            if ch == "delta":
                lo = float(o.dmin)
                hi = max(float(o.dmax), lo + 1e-6)
            cmap = matplotlib.colormaps["jet"].with_extremes(bad="black")
            im = ax.imshow(np.ma.masked_invalid(np.clip(data[ch], lo, hi)), aspect="auto", origin="lower",
                           extent=[0, max(nT - 1, 1), r.min(), r.max()], interpolation="nearest",
                           resample=False, norm=Normalize(lo, hi), cmap=cmap)
            ax.set_title(f"TR40 · {titles[ch]} · {d.date}" if lay.short_text
                         else f"TR40 · {titles[ch]} {d.date} {span}", pad=8)
            ax.set_xlabel("Time (Local time)", labelpad=8)
            ax.set_ylabel("Height (m)")
            if o.alt:
                ax.plot(x, d.alt, color="white", lw=1.6,
                        path_effects=[patheffects.withStroke(linewidth=3.4, foreground="black")])
                draw_alt_points(ax, x, d.alt)
            if "profile" in panels:
                ax.axvline(i, color="white", lw=1.0, alpha=0.85)
            _time_axis(ax, times, lay.max_xlabels)
            _height_axis(ax, o.top_m)
            cax = fig.add_axes([(lay.left_in + ax_w + lay.cbar_pad_in) / W, bottom / H, lay.cbar_w_in / W, h / H])
            fig.colorbar(im, cax=cax).set_label(values[ch])
            axes[f"cbar_{ch}"] = cax
        elif kind == "lines":                            # main_v2 _render_rti_lines_panel, the TR40 alone
            Zl = den[ch] if den[ch] is not None else data[ch]
            y0, y1 = Y_FLOOR_M, float(o.top_m)
            for k in range(nT):
                y = np.asarray(Zl[:, k], dtype=float)
                m = np.isfinite(y) & (r >= y0) & (r <= y1)
                if not m.any():
                    continue
                ax.axvline(k, color=LINES_ANCHOR, lw=0.5, zorder=1)
                # capped at the colour-bar top: cirrus / far noise above 6 km reads 3-10x the normalised NRB
                xk = k + LINES_SCALE * np.clip(y[m] / NRB_RANGE[1], 0.0, 1.0)
                ax.fill_betweenx(r[m], k, xk, color=LINES_COLOR, alpha=0.10, lw=0, zorder=3)
                ax.plot(xk, r[m], color=LINES_COLOR, lw=0.8, zorder=5)
            ax.set_title(f"TR40 lines · {titles[ch]} · {d.date}" if lay.short_text
                         else f"TR40 RTI as lines · {titles[ch]} {d.date}", pad=8)
            ax.set_xlabel("Time (Local time)", labelpad=8)
            ax.set_ylabel("Height (m)")
            _time_axis(ax, times, lay.max_xlabels)
            ax.set_xlim(-0.5, max(nT - 1, 0) + LINES_SCALE + 0.5)
            _height_axis(ax, o.top_m)
            ax.grid(True, axis="y", alpha=0.20)
        elif kind == "profile":                          # main_v2's both-channel profile: colour = channel
            when = times[i] if nT else ""
            for c, color in (("par", colors["text"] if o.theme == "dark" else PAR_COLOR), ("perp", PERP_COLOR)):
                y = np.asarray(data[c][:, i], dtype=float) if nT else np.array([])
                m = np.isfinite(y)
                ax.plot(r[m], y[m], color=color, lw=1.5, label=f"TR40 {SYMBOL[c]} {when}")
            ax.set_title(f"{'Profile' if lay.short_text else 'TR40 profile'} · NRB ∥ + ⊥ · {when}", pad=10)
            ax.set_xlabel("Height (m)")
            ax.set_ylabel(values["par"])
            ax.set_xlim(0.0, float(o.top_m))
            ax.set_ylim(*NRB_RANGE)
            ax.grid(True, alpha=0.25)
            ax.legend()
        else:                                            # altcmp: TR40 only, one legend entry
            ax.plot(x, d.alt, color=PROFILE_COLOR, lw=2.0, marker="o", ms=5, mfc=ink, mec=ink,
                    label="TR40 ALT" if lay.short_text else PROTO_LEGEND)
            ax.set_title(f"TR40 ALT · {d.date}" if lay.short_text else f"TR40 aerosol layer top (ALT) {d.date} {span}",
                         pad=8)
            ax.set_xlabel("Time (Local time)")
            ax.set_ylabel("Height (m)")
            _time_axis(ax, times, lay.max_xlabels)
            _height_axis(ax, o.top_m)
            ax.grid(True, alpha=0.25)
            ax.legend()
        top = bottom - lay.below_in
    _paint(fig, axes, colors)
    return axes


def render_png(d: DisplayData, o: Options) -> Optional[bytes]:
    """The Display figure as PNG bytes (PNG_W_PX wide), or None when no panel is chosen."""
    if not o.panels():
        return None
    buf = io.BytesIO()
    with _DRAW_LOCK, matplotlib.rc_context(rc_for(o.layout)):
        fig = new_figure(o)
        draw(fig, d, o)
        fig.savefig(buf, format="png", dpi=PNG_W_PX / _layout(o).fig_w_in, facecolor=fig.get_facecolor())
    return buf.getvalue()
