"""Shared chart style for the Pilsen QoL 2026 update (print, light surface)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
for f in (ROOT / "report/fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))

# Fixed entity colours (reference categorical palette, light mode)
PILSEN, CHICAGO, PEER = "#257de0", "#f47230", "#00b894"
YELLOW, MAGENTA, GREEN, VIOLET, RED = "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"
BASE = "#b5b5b5"            # baseline period / neutral
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
FIG = ROOT / "outputs/figures"; FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "IBM Plex Sans", "font.size": 8.5, "axes.titlesize": 10,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
    "svg.fonttype": "none",
})

GEO_ORDER = ["Lower West Side (Pilsen)", "South Lawndale (Little Village)", "Near West Side", "Bridgeport",
             "McKinley Park", "Brighton Park", "City of Chicago"]
SHORT = {"Lower West Side (Pilsen)": "Pilsen", "South Lawndale (Little Village)": "Little Village",
         "City of Chicago": "Chicago"}


def short(g):
    return SHORT.get(g, g)


def color_for(g):
    return PILSEN if "Pilsen" in g else CHICAGO if "Chicago" in g else PEER


def title(ax, t, sub=None):
    ax.set_title(t, loc="left", fontsize=10, fontweight="semibold", color=INK, pad=16 if sub else 6)
    if sub:
        ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=7.5, color=INK2, va="bottom")


def save(fig, name, src):
    fig.text(0.0, -0.01, src, fontsize=6.3, color=INK2, ha="left", va="top", transform=fig.transFigure)
    for ext in ("svg", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=220, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)

# ---- print legibility: every figure is placed at ~5-7 in wide in the report, often scaled down.
# Scale all text by TEXT_SCALE once, right before saving (applies to every script that imports this module).
import matplotlib.figure as _mf
from matplotlib.text import Text as _Text
TEXT_SCALE = 1.3
_orig_savefig = _mf.Figure.savefig


def _savefig_scaled(self, *a, **k):
    if not getattr(self, "_qof_scaled", False):
        for t in self.findobj(_Text):
            t.set_fontsize(t.get_fontsize() * TEXT_SCALE)
        self._qof_scaled = True
    return _orig_savefig(self, *a, **k)


_mf.Figure.savefig = _savefig_scaled
