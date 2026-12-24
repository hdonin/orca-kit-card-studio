# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "shapely", "contourpy"]
# [tool.orcaslicer.plugin]
# name = "Orca Kit Card Studio"
# description = "100% offline 3D Snap-Together Kit Card Studio for OrcaSlicer 2.5+: 48 original built-in models across 8 categories (Vehicles, Space, Ships, Landmarks, Dinos & Animals, Desk Gadgets, Gifts & Stands, Blank), 5-step guided wizard, custom Word/Shape/Image snap-in parts, live 2D Sprue Blueprint + 3D Assembled/Exploded/Flat viewport, 1-click Fit Test gauge, and 2-color printer-preserving 3MF/STL/SVG export."
# author = "sevenlabs3d"
# version = "1.0.0"
# ///
# -*- coding: utf-8 -*-
"""
Orca Kit Card Studio v1.0.0
100% Offline 3D Snap-Together Kit Card Studio for OrcaSlicer 2.5+
Author: SevenLabs 3D (@sevenlabs3d)
License: MIT
"""

from __future__ import annotations

import copy  # noqa: F401 (preload for audit-hook-free runtime)
import encodings.cp437  # noqa: F401 (preload for audit-hook-free ZIP/3MF)
import xml.etree.ElementTree  # noqa: F401 (preload for audit-hook-free XML)
import numpy.ma  # noqa: F401 (preload for audit-hook-free NumPy)

try:
    import orca  # type: ignore
except Exception:
    orca = None


import base64
import copy  # noqa: F401
import encodings.cp437  # noqa: F401
import io
import json
import math
import re
import struct
import time
import unicodedata
import xml.etree.ElementTree  # noqa: F401
import zipfile
import zlib
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import numpy.ma  # noqa: F401 (preload for 0 runtime open hooks)
import contourpy as _contourpy  # preload for 0 runtime open hooks
from shapely import constrained_delaunay_triangles as _shp_cdt
from shapely.affinity import rotate as _shp_rotate, scale as _shp_scale, translate as _shp_translate
from shapely.geometry import LineString as _ShpLineString, Point as _ShpPoint, Polygon as _ShpPolygon, box as _shp_box
from shapely.ops import unary_union as _shp_unary_union

try:
    import orca  # type: ignore
except Exception:
    orca = None

PLUGIN_ID = "orca_kit_card_studio"
PLUGIN_NAME = "Orca Kit Card Studio"
PLUGIN_VERSION = "1.0.0"
PLUGIN_AUTHOR = "SevenLabs 3D (@sevenlabs3d)"

# ---------------------------------------------------------------------------
# Vector Stroke Font (100% offline, zero external font files)
# ---------------------------------------------------------------------------
_STROKE_GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
    "A": [[(0.05, 0.0), (0.5, 1.0), (0.95, 0.0)], [(0.22, 0.36), (0.78, 0.36)]],
    "B": [[(0.1, 0.0), (0.1, 1.0), (0.68, 1.0), (0.86, 0.88), (0.86, 0.62), (0.65, 0.52), (0.1, 0.52)],
          [(0.65, 0.52), (0.9, 0.40), (0.9, 0.14), (0.7, 0.0), (0.1, 0.0)]],
    "C": [[(0.9, 0.82), (0.72, 1.0), (0.32, 1.0), (0.1, 0.78), (0.1, 0.22), (0.32, 0.0), (0.72, 0.0), (0.9, 0.18)]],
    "D": [[(0.1, 0.0), (0.1, 1.0), (0.62, 1.0), (0.9, 0.75), (0.9, 0.25), (0.62, 0.0), (0.1, 0.0)]],
    "E": [[(0.88, 1.0), (0.12, 1.0), (0.12, 0.0), (0.88, 0.0)], [(0.12, 0.52), (0.72, 0.52)]],
    "F": [[(0.88, 1.0), (0.12, 1.0), (0.12, 0.0)], [(0.12, 0.52), (0.72, 0.52)]],
    "G": [[(0.9, 0.82), (0.72, 1.0), (0.32, 1.0), (0.1, 0.78), (0.1, 0.22), (0.32, 0.0), (0.75, 0.0), (0.9, 0.18), (0.9, 0.48), (0.55, 0.48)]],
    "H": [[(0.12, 0.0), (0.12, 1.0)], [(0.88, 0.0), (0.88, 1.0)], [(0.12, 0.52), (0.88, 0.52)]],
    "I": [[(0.25, 1.0), (0.75, 1.0)], [(0.5, 1.0), (0.5, 0.0)], [(0.25, 0.0), (0.75, 0.0)]],
    "J": [[(0.25, 1.0), (0.82, 1.0)], [(0.68, 1.0), (0.68, 0.22), (0.5, 0.0), (0.26, 0.0), (0.12, 0.18)]],
    "K": [[(0.12, 0.0), (0.12, 1.0)], [(0.88, 1.0), (0.14, 0.48), (0.88, 0.0)]],
    "L": [[(0.14, 1.0), (0.14, 0.0), (0.88, 0.0)]],
    "M": [[(0.06, 0.0), (0.06, 1.0), (0.5, 0.38), (0.94, 1.0), (0.94, 0.0)]],
    "N": [[(0.12, 0.0), (0.12, 1.0), (0.88, 0.0), (0.88, 1.0)]],
    "O": [[(0.32, 1.0), (0.68, 1.0), (0.9, 0.78), (0.9, 0.22), (0.68, 0.0), (0.32, 0.0), (0.1, 0.22), (0.1, 0.78), (0.32, 1.0)]],
    "P": [[(0.12, 0.0), (0.12, 1.0), (0.7, 1.0), (0.88, 0.84), (0.88, 0.62), (0.7, 0.48), (0.12, 0.48)]],
    "Q": [[(0.32, 1.0), (0.68, 1.0), (0.9, 0.78), (0.9, 0.22), (0.68, 0.0), (0.32, 0.0), (0.1, 0.22), (0.1, 0.78), (0.32, 1.0)], [(0.6, 0.24), (0.94, -0.04)]],
    "R": [[(0.12, 0.0), (0.12, 1.0), (0.7, 1.0), (0.88, 0.84), (0.88, 0.62), (0.7, 0.48), (0.12, 0.48)], [(0.55, 0.48), (0.88, 0.0)]],
    "S": [[(0.86, 0.84), (0.68, 1.0), (0.3, 1.0), (0.12, 0.84), (0.12, 0.66), (0.32, 0.54), (0.68, 0.46), (0.88, 0.34), (0.88, 0.16), (0.68, 0.0), (0.3, 0.0), (0.12, 0.16)]],
    "T": [[(0.08, 1.0), (0.92, 1.0)], [(0.5, 1.0), (0.5, 0.0)]],
    "U": [[(0.12, 1.0), (0.12, 0.24), (0.32, 0.0), (0.68, 0.0), (0.88, 0.24), (0.88, 1.0)]],
    "V": [[(0.08, 1.0), (0.5, 0.0), (0.92, 1.0)]],
    "W": [[(0.04, 1.0), (0.26, 0.0), (0.5, 0.62), (0.74, 0.0), (0.96, 1.0)]],
    "X": [[(0.1, 1.0), (0.9, 0.0)], [(0.9, 1.0), (0.1, 0.0)]],
    "Y": [[(0.08, 1.0), (0.5, 0.48), (0.92, 1.0)], [(0.5, 0.48), (0.5, 0.0)]],
    "Z": [[(0.1, 1.0), (0.9, 1.0), (0.1, 0.0), (0.9, 0.0)]],
    "0": [[(0.32, 1.0), (0.68, 1.0), (0.88, 0.78), (0.88, 0.22), (0.68, 0.0), (0.32, 0.0), (0.12, 0.22), (0.12, 0.78), (0.32, 1.0)], [(0.2, 0.2), (0.8, 0.8)]],
    "1": [[(0.28, 0.78), (0.52, 1.0), (0.52, 0.0)], [(0.24, 0.0), (0.8, 0.0)]],
    "2": [[(0.14, 0.78), (0.32, 1.0), (0.7, 1.0), (0.88, 0.82), (0.88, 0.62), (0.12, 0.0), (0.88, 0.0)]],
    "3": [[(0.14, 0.84), (0.32, 1.0), (0.7, 1.0), (0.88, 0.82), (0.88, 0.64), (0.68, 0.52), (0.42, 0.52)], [(0.68, 0.52), (0.88, 0.38), (0.88, 0.16), (0.7, 0.0), (0.32, 0.0), (0.14, 0.16)]],
    "4": [[(0.72, 0.0), (0.72, 1.0), (0.1, 0.34), (0.92, 0.34)]],
    "5": [[(0.84, 1.0), (0.18, 1.0), (0.14, 0.54), (0.66, 0.54), (0.88, 0.38), (0.88, 0.16), (0.68, 0.0), (0.28, 0.0), (0.12, 0.14)]],
    "6": [[(0.84, 0.86), (0.66, 1.0), (0.34, 1.0), (0.14, 0.76), (0.14, 0.2), (0.34, 0.0), (0.68, 0.0), (0.88, 0.18), (0.88, 0.42), (0.68, 0.56), (0.32, 0.56), (0.14, 0.42)]],
    "7": [[(0.12, 1.0), (0.88, 1.0), (0.38, 0.0)]],
    "8": [[(0.32, 0.52), (0.14, 0.68), (0.14, 0.84), (0.32, 1.0), (0.68, 1.0), (0.86, 0.84), (0.86, 0.68), (0.68, 0.52), (0.32, 0.52), (0.12, 0.36), (0.12, 0.16), (0.32, 0.0), (0.68, 0.0), (0.88, 0.16), (0.88, 0.36), (0.68, 0.52)]],
    "9": [[(0.16, 0.14), (0.34, 0.0), (0.66, 0.0), (0.86, 0.24), (0.86, 0.8), (0.66, 1.0), (0.32, 1.0), (0.12, 0.82), (0.12, 0.58), (0.32, 0.44), (0.68, 0.44), (0.86, 0.58)]],
    "!": [[(0.5, 1.0), (0.5, 0.28)], [(0.5, 0.08), (0.5, 0.0)]],
    ".": [[(0.5, 0.08), (0.5, 0.0)]],
    "-": [[(0.2, 0.5), (0.8, 0.5)]],
    "&": [[(0.86, 0.0), (0.24, 0.62), (0.24, 0.86), (0.42, 1.0), (0.62, 1.0), (0.74, 0.86), (0.74, 0.72), (0.14, 0.32), (0.14, 0.12), (0.32, 0.0), (0.62, 0.0), (0.88, 0.32)]],
    "♥": [[(0.5, 0.08), (0.12, 0.48), (0.12, 0.78), (0.32, 0.94), (0.5, 0.74), (0.68, 0.94), (0.88, 0.78), (0.88, 0.48), (0.5, 0.08)]],
    "'": [[(0.5, 1.0), (0.44, 0.72)]],
    "+": [[(0.18, 0.5), (0.82, 0.5)], [(0.5, 0.18), (0.5, 0.82)]],
    "/": [[(0.18, 0.0), (0.82, 1.0)]],
    ":": [[(0.5, 0.72), (0.5, 0.66)], [(0.5, 0.16), (0.5, 0.10)]],
    "(": [[(0.68, 1.0), (0.38, 0.74), (0.38, 0.26), (0.68, 0.0)]],
    ")": [[(0.32, 1.0), (0.62, 0.74), (0.62, 0.26), (0.32, 0.0)]],
    "?": [[(0.16, 0.78), (0.34, 1.0), (0.72, 1.0), (0.86, 0.82), (0.86, 0.64), (0.5, 0.46), (0.5, 0.28)], [(0.5, 0.08), (0.5, 0.0)]],
}
_DIACRITIC_STROKES: Dict[str, List[List[Tuple[float, float]]]] = {
    "acute": [[(0.42, 1.24), (0.66, 1.42)]],
    "grave": [[(0.58, 1.24), (0.34, 1.42)]],
    "circumflex": [[(0.24, 1.24), (0.50, 1.42), (0.76, 1.24)]],
    "tilde": [[(0.20, 1.28), (0.37, 1.39), (0.63, 1.27), (0.80, 1.38)]],
    "umlaut": [[(0.32, 1.32)], [(0.68, 1.32)]],
    "ring": [[(0.50, 1.24), (0.61, 1.31), (0.58, 1.41), (0.42, 1.41), (0.39, 1.31), (0.50, 1.24)]],
    "cedilla": [[(0.52, 0.0), (0.60, -0.11), (0.44, -0.20), (0.32, -0.15)]],
}
_ACCENT_DECOMP: Dict[str, Tuple[str, str]] = {
    "Á": ("A", "acute"), "À": ("A", "grave"), "Â": ("A", "circumflex"), "Ã": ("A", "tilde"), "Ä": ("A", "umlaut"), "Å": ("A", "ring"),
    "É": ("E", "acute"), "È": ("E", "grave"), "Ê": ("E", "circumflex"), "Ë": ("E", "umlaut"),
    "Í": ("I", "acute"), "Ì": ("I", "grave"), "Î": ("I", "circumflex"), "Ï": ("I", "umlaut"),
    "Ó": ("O", "acute"), "Ò": ("O", "grave"), "Ô": ("O", "circumflex"), "Õ": ("O", "tilde"), "Ö": ("O", "umlaut"),
    "Ú": ("U", "acute"), "Ù": ("U", "grave"), "Û": ("U", "circumflex"), "Ü": ("U", "umlaut"),
    "Ý": ("Y", "acute"), "Ÿ": ("Y", "umlaut"),
    "Ñ": ("N", "tilde"), "Ç": ("C", "cedilla"),
}


def _normalize_hex(h: str, fallback: str = "#e9dcc3") -> str:
    s = (h or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", s):
        return s.lower()
    return fallback


def _hex_to_rgb(h: str) -> Tuple[int, int, int]:
    s = _normalize_hex(h)
    return int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16)


def _iter_polys(geom: Any) -> List[_ShpPolygon]:
    if geom is None or geom.is_empty:
        return []
    gt = geom.geom_type
    if gt == "Polygon":
        return [geom]
    if gt in ("MultiPolygon", "GeometryCollection"):
        out: List[_ShpPolygon] = []
        for g in geom.geoms:
            out.extend(_iter_polys(g))
        return out
    return []


def _text_poly(text: str, max_w: float, max_h: float, style: str = "bold", cx: float = 0.0, cy: float = 0.0) -> Optional[Any]:
    clean = unicodedata.normalize("NFC", (text or "").strip()).upper()
    if not clean:
        return None
    n = len(clean)
    adv = 1.24
    total_u = max(1.0, n * adv - 0.24)
    has_top_acc = any(ch in _ACCENT_DECOMP and _ACCENT_DECOMP[ch][1] != "cedilla" for ch in clean)
    has_cedilla = any(ch in _ACCENT_DECOMP and _ACCENT_DECOMP[ch][1] == "cedilla" for ch in clean)
    v_top = 1.42 if has_top_acc else 1.0
    v_bot = -0.18 if has_cedilla else 0.0
    v_span = v_top - v_bot
    h = max(3.0, min(max_h / v_span, max_w / (total_u * 0.78)))
    w_unit = h * 0.74
    total_w = total_u * w_unit
    if total_w > max_w:
        sc = max_w / total_w
        h *= sc
        w_unit *= sc
        total_w = max_w
    stroke_r = max(0.36, h * (0.102 if style == "bold" else 0.078))
    acc_r = max(0.32, stroke_r * 0.80)
    x0 = cx - total_w * 0.5
    y0 = cy - (v_bot + v_top) * 0.5 * h
    parts: List[Any] = []
    for i, ch in enumerate(clean):
        if ch == " ":
            continue
        base_ch, diac = _ACCENT_DECOMP.get(ch, (ch, ""))
        glyph = _STROKE_GLYPHS.get(base_ch)
        if not glyph:
            continue
        gx = x0 + i * adv * w_unit
        for seg in glyph:
            pts = [(gx + px * w_unit, y0 + py * h) for px, py in seg]
            if len(pts) == 1:
                parts.append(_ShpPoint(pts[0]).buffer(stroke_r, quad_segs=5))
            else:
                parts.append(_ShpLineString(pts).buffer(stroke_r, cap_style="round", join_style="round", quad_segs=5))
        if diac and diac in _DIACRITIC_STROKES:
            for seg in _DIACRITIC_STROKES[diac]:
                pts = [(gx + px * w_unit, y0 + py * h) for px, py in seg]
                if len(pts) == 1:
                    parts.append(_ShpPoint(pts[0]).buffer(acc_r * 1.15, quad_segs=5))
                else:
                    parts.append(_ShpLineString(pts).buffer(acc_r, cap_style="round", join_style="round", quad_segs=5))
    if not parts:
        return None
    u = _shp_unary_union(parts).buffer(0)
    return None if u.is_empty else u


def _rounded_rect(x0: float, y0: float, x1: float, y1: float, r: float = 2.0) -> _ShpPolygon:
    r = max(0.0, min(r, (x1 - x0) * 0.45, (y1 - y0) * 0.45))
    if r < 0.05:
        return _shp_box(x0, y0, x1, y1)
    return _shp_box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8)


def _arch_poly(w: float, h: float, arch_ratio: float = 0.42) -> _ShpPolygon:
    hw = w * 0.5
    r = min(hw, h * arch_ratio)
    top_y = h - r
    pts = [(-hw, 0.0), (hw, 0.0)]
    for th in np.linspace(0.0, math.pi, 24):
        pts.append((hw * math.cos(th), top_y + r * math.sin(th)))
    return _ShpPolygon(pts).buffer(0)


def _onion_dome_poly(w: float, h: float) -> _ShpPolygon:
    hw = w * 0.5
    # Iconic ogee / onion dome with finial spire
    right = [
        (hw * 0.85, 0.0),
        (hw * 1.00, h * 0.22),
        (hw * 0.94, h * 0.44),
        (hw * 0.62, h * 0.66),
        (hw * 0.20, h * 0.82),
        (hw * 0.09, h * 0.86),
        (hw * 0.09, h * 0.96),
        (0.0, h),
    ]
    left = [(-x, y) for x, y in reversed(right[:-1])]
    return _ShpPolygon(right + left).buffer(0)


def _star_poly(r_outer: float, r_inner: float, n: int = 5, cy: float = 0.0) -> _ShpPolygon:
    pts = []
    for i in range(n * 2):
        ang = math.pi * 0.5 + i * math.pi / n
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((r * math.cos(ang), cy + r * math.sin(ang)))
    return _ShpPolygon(pts).buffer(0)


def _heart_poly(w: float, h: float) -> _ShpPolygon:
    t = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    hx = 16.0 * (np.sin(t) ** 3)
    hy = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    hx = (hx - 0.5 * (hx.min() + hx.max())) / max(1e-6, hx.max() - hx.min()) * w
    hy = (hy - hy.min()) / max(1e-6, hy.max() - hy.min()) * h
    return _ShpPolygon(np.column_stack([hx, hy])).buffer(0)


def _crescent_poly(r: float) -> _ShpPolygon:
    c1 = _ShpPoint(0.0, r).buffer(r, quad_segs=18)
    c2 = _ShpPoint(r * 0.42, r * 1.15).buffer(r * 0.84, quad_segs=18)
    return c1.difference(c2).buffer(0)


def _tree_poly(w: float, h: float) -> _ShpPolygon:
    hw = w * 0.5
    trunk = _shp_box(-w * 0.12, 0.0, w * 0.12, h * 0.24)
    t1 = _ShpPolygon([(-hw, h * 0.20), (hw, h * 0.20), (0.0, h * 0.58)])
    t2 = _ShpPolygon([(-hw * 0.80, h * 0.46), (hw * 0.80, h * 0.46), (0.0, h * 0.80)])
    t3 = _ShpPolygon([(-hw * 0.55, h * 0.70), (hw * 0.55, h * 0.70), (0.0, h)])
    return _shp_unary_union([trunk, t1, t2, t3]).buffer(0)


def _crown_poly(w: float, h: float) -> _ShpPolygon:
    hw = w * 0.5
    pts = [
        (-hw * 0.88, 0.0), (hw * 0.88, 0.0), (hw, h * 0.88),
        (hw * 0.48, h * 0.46), (0.0, h), (-hw * 0.48, h * 0.46), (-hw, h * 0.88),
    ]
    return _ShpPolygon(pts).buffer(0)


# ---------------------------------------------------------------------------
# Pure-NumPy Watertight 2D -> 3D Extruder & Mesh Helpers (0 Open Edges)
# ---------------------------------------------------------------------------


def _extra_shape_poly(sh: str, s: float) -> _ShpPolygon:
    """28 original watertight 2D vector shapes resting on y=0 for snap-in kit card add-ons."""
    if sh == "heart":
        return _heart_poly(18.0 * s, 17.0 * s)
    if sh == "tree":
        return _tree_poly(18.0 * s, 24.0 * s)
    if sh == "crown":
        return _crown_poly(20.0 * s, 15.0 * s)
    if sh == "crescent":
        return _crescent_poly(10.0 * s)
    if sh == "arch":
        return _arch_poly(16.0 * s, 20.0 * s)
    if sh == "diamond":
        return _ShpPolygon([(0, 0), (11*s, 12*s), (7*s, 20*s), (-7*s, 20*s), (-11*s, 12*s)]).buffer(0)
    if sh == "gift":
        box = _rounded_rect(-9*s, 0, 9*s, 16*s, 1.4)
        bow = _shp_unary_union([
            _ShpPoint(-3.5*s, 18.5*s).buffer(3.2*s, quad_segs=14),
            _ShpPoint(3.5*s, 18.5*s).buffer(3.2*s, quad_segs=14),
        ]).buffer(0)
        return _shp_unary_union([box, bow]).buffer(0)
    if sh == "trophy":
        cup = _ShpPolygon([(-6*s, 0), (6*s, 0), (4*s, 4*s), (2*s, 8*s), (8*s, 13*s), (9*s, 22*s), (-9*s, 22*s), (-8*s, 13*s), (-2*s, 8*s), (-4*s, 4*s)])
        hl = _ShpPoint(-9*s, 17*s).buffer(3.6*s, quad_segs=14).difference(_ShpPoint(-9*s, 17*s).buffer(1.8*s, quad_segs=12))
        hr = _ShpPoint(9*s, 17*s).buffer(3.6*s, quad_segs=14).difference(_ShpPoint(9*s, 17*s).buffer(1.8*s, quad_segs=12))
        return _shp_unary_union([cup, hl, hr]).buffer(0)
    if sh == "balloon":
        return _shp_unary_union([_shp_box(-1.6*s, 0, 1.6*s, 10*s), _ShpPoint(0, 16*s).buffer(8.5*s, quad_segs=20)]).buffer(0)
    if sh == "cake":
        return _shp_unary_union([
            _rounded_rect(-10*s, 0, 10*s, 9*s, 1.2),
            _rounded_rect(-7*s, 8*s, 7*s, 15*s, 1.2),
            _shp_box(-4*s, 15*s, -2*s, 21*s), _shp_box(-1*s, 15*s, 1*s, 22*s), _shp_box(2*s, 15*s, 4*s, 21*s),
        ]).buffer(0)
    if sh == "bow":
        return _shp_unary_union([
            _ShpPolygon([(0, 9*s), (-12*s, 16*s), (-12*s, 2*s)]),
            _ShpPolygon([(0, 9*s), (12*s, 16*s), (12*s, 2*s)]),
            _ShpPoint(0, 9*s).buffer(3.5*s, quad_segs=14),
            _shp_box(-3.5*s, 0, 3.5*s, 9*s),
        ]).buffer(0)
    if sh == "palm":
        trunk = _ShpPolygon([(-2.8*s, 0), (2.8*s, 0), (1.8*s, 17*s), (-1.8*s, 17*s)])
        fronds = [
            _shp_rotate(_ShpPolygon([(0, 16*s), (11*s, 19*s), (13*s, 14*s), (0, 14*s)]), a, origin=(0, 16*s))
            for a in (-35, 10, 50, 130, 170, 215)
        ]
        return _shp_unary_union([trunk] + fronds).buffer(0)
    if sh == "sun":
        rays = [_shp_rotate(_ShpPolygon([(-1.8*s, 11*s), (1.8*s, 11*s), (0, 22*s)]), a, origin=(0, 11*s)) for a in range(0, 360, 45)]
        return _shp_unary_union([_ShpPoint(0, 11*s).buffer(6.8*s, quad_segs=20), _shp_box(-3.5*s, 0, 3.5*s, 6*s)] + rays).buffer(0)
    if sh == "cloud":
        return _shp_unary_union([
            _rounded_rect(-11*s, 2*s, 11*s, 11*s, 4.0),
            _ShpPoint(-5*s, 11*s).buffer(6*s, quad_segs=18),
            _ShpPoint(4*s, 12*s).buffer(7*s, quad_segs=18),
            _shp_box(-5*s, 0, 5*s, 4*s),
        ]).buffer(0)
    if sh == "bolt":
        return _ShpPolygon([(-2*s, 0), (7*s, 12*s), (1*s, 12*s), (6*s, 24*s), (-6*s, 11*s), (0, 11*s), (-4*s, 0)]).buffer(0)
    if sh == "snowflake":
        arms = [_shp_rotate(_rounded_rect(-1.6*s, 1*s, 1.6*s, 21*s, 0.8), a, origin=(0, 11*s)) for a in (0, 60, 120)]
        return _shp_unary_union(arms + [_ShpPoint(0, 11*s).buffer(4.2*s, quad_segs=14), _shp_box(-3.2*s, 0, 3.2*s, 5*s)]).buffer(0)
    if sh == "flower":
        petals = [_shp_rotate(_ShpPoint(0, 17*s).buffer(4.2*s, quad_segs=14), a, origin=(0, 12*s)) for a in range(0, 360, 60)]
        return _shp_unary_union(petals + [_ShpPoint(0, 12*s).buffer(4.5*s, quad_segs=14), _shp_box(-2.2*s, 0, 2.2*s, 10*s)]).buffer(0)
    if sh == "butterfly":
        return _shp_unary_union([
            _ShpPoint(-6.5*s, 14*s).buffer(6.2*s, quad_segs=18),
            _ShpPoint(6.5*s, 14*s).buffer(6.2*s, quad_segs=18),
            _ShpPoint(-5*s, 6.5*s).buffer(4.6*s, quad_segs=16),
            _ShpPoint(5*s, 6.5*s).buffer(4.6*s, quad_segs=16),
            _rounded_rect(-2*s, 0, 2*s, 20*s, 1.0),
        ]).buffer(0)
    if sh == "paw":
        return _shp_unary_union([
            _ShpPoint(0, 7*s).buffer(6.5*s, quad_segs=18),
            _ShpPoint(-7*s, 14*s).buffer(2.8*s, quad_segs=14),
            _ShpPoint(-2.6*s, 17.5*s).buffer(2.8*s, quad_segs=14),
            _ShpPoint(2.6*s, 17.5*s).buffer(2.8*s, quad_segs=14),
            _ShpPoint(7*s, 14*s).buffer(2.8*s, quad_segs=14),
            _shp_box(-4*s, 0, 4*s, 5*s),
            _shp_box(-7*s, 9*s, 7*s, 13*s),
        ]).buffer(0)
    if sh == "gear":
        teeth = [_shp_rotate(_shp_box(-2.2*s, 11*s, 2.2*s, 21*s), a, origin=(0, 11*s)) for a in range(0, 360, 45)]
        g = _shp_unary_union([_ShpPoint(0, 11*s).buffer(8.2*s, quad_segs=20)] + teeth).difference(_ShpPoint(0, 11*s).buffer(3.4*s, quad_segs=14)).buffer(0)
        return _shp_unary_union([g, _shp_box(-4*s, 0, 4*s, 5*s)]).buffer(0)
    if sh == "wrench":
        head = _ShpPoint(0, 18*s).buffer(6.5*s, quad_segs=18).difference(_shp_box(-2.8*s, 18*s, 2.8*s, 26*s))
        return _shp_unary_union([_rounded_rect(-3*s, 0, 3*s, 16*s, 1.2), head]).buffer(0)
    if sh == "mini_rocket":
        return _shp_unary_union([
            _ShpPolygon([(-5*s, 3*s), (5*s, 3*s), (5*s, 15*s), (0, 24*s), (-5*s, 15*s)]),
            _ShpPolygon([(-5*s, 9*s), (-10*s, 1*s), (-5*s, 2*s)]),
            _ShpPolygon([(5*s, 9*s), (10*s, 1*s), (5*s, 2*s)]),
            _shp_box(-4*s, 0, 4*s, 4*s),
        ]).difference(_ShpPoint(0, 13*s).buffer(2.3*s, quad_segs=14)).buffer(0)
    if sh == "gamepad":
        return _shp_unary_union([
            _rounded_rect(-11*s, 4*s, 11*s, 16*s, 4.5),
            _ShpPoint(-8*s, 6*s).buffer(5.5*s, quad_segs=16),
            _ShpPoint(8*s, 6*s).buffer(5.5*s, quad_segs=16),
            _shp_box(-5*s, 0, 5*s, 6*s),
        ]).buffer(0)
    if sh == "music_note":
        return _shp_unary_union([
            _ShpPoint(-6*s, 6*s).buffer(3.8*s, quad_segs=16),
            _ShpPoint(6*s, 4.5*s).buffer(3.8*s, quad_segs=16),
            _shp_box(-3.6*s, 6*s, -1.0*s, 22*s),
            _shp_box(8.4*s, 4.5*s, 11.0*s, 20*s),
            _ShpPolygon([(-3.6*s, 22*s), (11.0*s, 20*s), (11.0*s, 16.5*s), (-3.6*s, 18.5*s)]),
            _shp_box(-6*s, 0, 6*s, 3.5*s),
        ]).buffer(0)
    if sh == "coffee":
        mug = _rounded_rect(-8*s, 0, 6*s, 16*s, 2.0)
        hdl = _ShpPoint(6*s, 9*s).buffer(4.8*s, quad_segs=16).difference(_ShpPoint(6*s, 9*s).buffer(2.4*s, quad_segs=14))
        return _shp_unary_union([mug, hdl]).buffer(0)
    if sh == "turret":
        return _shp_unary_union([
            _shp_box(-9*s, 0, 9*s, 18*s),
            _shp_box(-9*s, 18*s, -5*s, 22*s), _shp_box(-2*s, 18*s, 2*s, 22*s), _shp_box(5*s, 18*s, 9*s, 22*s),
        ]).difference(_arch_poly(6*s, 9*s)).buffer(0)
    if sh == "anchor":
        return _shp_unary_union([
            _shp_box(-2*s, 2*s, 2*s, 20*s),
            _shp_box(-7*s, 14*s, 7*s, 17*s),
            _ShpPoint(0, 21*s).buffer(3.2*s, quad_segs=14).difference(_ShpPoint(0, 21*s).buffer(1.4*s, quad_segs=12)),
            _ShpPoint(0, 9*s).buffer(9*s, quad_segs=18).difference(_ShpPoint(0, 11.5*s).buffer(8.2*s, quad_segs=18)).intersection(_shp_box(-10*s, 0, 10*s, 10*s)),
            _shp_box(-4*s, 0, 4*s, 3*s),
        ]).buffer(0)
    return _star_poly(10.0 * s, 4.4 * s, 5, cy=10.0 * s)


def _image_silhouette_poly(gray_b64: str, img_w: int, img_h: int, target_h: float = 24.0, threshold: int = 165, invert: bool = False) -> Optional[_ShpPolygon]:
    """Extracts a clean, smooth, watertight 2D silhouette polygon from a browser-decoded grayscale image buffer."""
    try:
        raw = base64.b64decode(gray_b64)
        w = max(8, min(160, int(img_w)))
        h = max(8, min(160, int(img_h)))
        if len(raw) < w * h:
            return None
        arr = np.frombuffer(raw[: w * h], dtype=np.uint8).reshape((h, w))
        # Dark-on-light default; invert for light-on-dark icons
        mask = (arr >= threshold) if invert else (arr <= threshold)
        # Pad 2px border so outer contours always close cleanly
        pad = np.zeros((h + 4, w + 4), dtype=np.float32)
        pad[2 : h + 2, 2 : w + 2] = mask.astype(np.float32)
        cg = _contourpy.contour_generator(z=pad)
        lines = cg.lines(0.5)
        polys: List[_ShpPolygon] = []
        for pts in lines:
            if len(pts) < 4:
                continue
            # Flip Y so image top is +Y in kit-card space
            coords = [(float(p[0]), float(h + 3 - p[1])) for p in pts]
            p = _ShpPolygon(coords).buffer(0)
            if not p.is_empty and p.area > 6.0:
                polys.append(p)
        if not polys:
            return None
        # Keep main outer shapes (subtract inner holes cleanly if nested)
        polys.sort(key=lambda p: p.area, reverse=True)
        merged = polys[0]
        for p in polys[1:]:
            if merged.contains(p):
                if p.area > 12.0:
                    merged = merged.difference(p).buffer(0)
            elif p.area > merged.area * 0.08:
                merged = merged.union(p).buffer(0)
        # Normalize to target_h resting on y=0
        x0, y0, x1, y1 = merged.bounds
        bw = max(1.0, x1 - x0)
        bh = max(1.0, y1 - y0)
        sc = target_h / bh
        if bw * sc > target_h * 1.8:
            sc = (target_h * 1.8) / bw
        cx = 0.5 * (x0 + x1)
        merged = _shp_translate(_shp_scale(merged, xfact=sc, yfact=sc, origin=(cx, y0)), xoff=-cx, yoff=-y0)
        # Smooth & guarantee minimum printable thickness
        merged = merged.simplify(0.25, preserve_topology=True).buffer(0.45, quad_segs=4).buffer(-0.25, quad_segs=4).buffer(0)
        # Ensure single connected component if slightly split
        parts_p = _iter_polys(merged)
        if not parts_p:
            return None
        if len(parts_p) > 1:
            # Connect all islands to a small bottom plinth bar so nothing floats!
            bx0, _, bx1, _ = merged.bounds
            plinth = _rounded_rect(bx0, 0.0, bx1, 2.2, 0.6)
            merged = _shp_unary_union([merged, plinth]).buffer(0)
        return merged
    except Exception:
        return None


def _extrude_watertight(geom: Any, z0: float, z1: float, simplify_tol: float = 0.02) -> Tuple[np.ndarray, np.ndarray]:
    if geom is None or geom.is_empty or z1 <= z0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    if simplify_tol > 0.0:
        geom = geom.simplify(simplify_tol, preserve_topology=True)
    geom = geom.buffer(0)
    polys = _iter_polys(geom)
    if not polys:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)

    vert_map: Dict[Tuple[int, int, int], int] = {}
    verts: List[Tuple[float, float, float]] = []
    faces: List[Tuple[int, int, int]] = []

    def get_v(x: float, y: float, z: float) -> int:
        k = (int(round(x * 10000.0)), int(round(y * 10000.0)), int(round(z * 10000.0)))
        idx = vert_map.get(k)
        if idx is None:
            idx = len(verts)
            vert_map[k] = idx
            verts.append((k[0] * 1e-4, k[1] * 1e-4, k[2] * 1e-4))
        return idx

    def clean_ring(coords: Any) -> List[Tuple[float, float]]:
        pts: List[Tuple[float, float]] = []
        for c in coords:
            k = (round(float(c[0]), 4), round(float(c[1]), 4))
            if not pts or pts[-1] != k:
                pts.append(k)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return pts

    def sarea(pts: List[Tuple[float, float]]) -> float:
        a = 0.0
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            a += x1 * y2 - x2 * y1
        return 0.5 * a

    for poly in polys:
        if poly.area < 1e-4:
            continue
        ext_pts = clean_ring(poly.exterior.coords)
        if len(ext_pts) < 3:
            continue
        if sarea(ext_pts) < 0:
            ext_pts.reverse()
        holes_c: List[List[Tuple[float, float]]] = []
        for hole in poly.interiors:
            hp = clean_ring(hole.coords)
            if len(hp) >= 3:
                if sarea(hp) > 0:
                    hp.reverse()
                holes_c.append(hp)
        snapped = _ShpPolygon(ext_pts, holes_c).buffer(0)
        for sp in _iter_polys(snapped):
            if sp.area < 1e-4:
                continue
            try:
                tri_coll = _shp_cdt(sp)
            except Exception:
                continue
            for tri in _iter_polys(tri_coll):
                tc = clean_ring(tri.exterior.coords)
                if len(tc) != 3:
                    continue
                (x0, y0), (x1, y1), (x2, y2) = tc
                area2 = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
                if abs(area2) < 1e-8:
                    continue
                if area2 < 0:
                    tc = [tc[0], tc[2], tc[1]]
                t0, t1, t2 = get_v(tc[0][0], tc[0][1], z1), get_v(tc[1][0], tc[1][1], z1), get_v(tc[2][0], tc[2][1], z1)
                if t0 != t1 and t1 != t2 and t2 != t0:
                    faces.append((t0, t1, t2))
                b0, b1, b2 = get_v(tc[0][0], tc[0][1], z0), get_v(tc[1][0], tc[1][1], z0), get_v(tc[2][0], tc[2][1], z0)
                if b0 != b1 and b1 != b2 and b2 != b0:
                    faces.append((b0, b2, b1))

            rings = [clean_ring(sp.exterior.coords)] + [clean_ring(hr.coords) for hr in sp.interiors]
            for ri, ring in enumerate(rings):
                if len(ring) < 3:
                    continue
                if ri == 0 and sarea(ring) < 0:
                    ring.reverse()
                elif ri > 0 and sarea(ring) > 0:
                    ring.reverse()
                nr = len(ring)
                for i in range(nr):
                    ax, ay = ring[i]
                    bx, by = ring[(i + 1) % nr]
                    vb0, vb1 = get_v(ax, ay, z0), get_v(bx, by, z0)
                    vt0, vt1 = get_v(ax, ay, z1), get_v(bx, by, z1)
                    if vb0 != vb1 and vt0 != vt1:
                        faces.append((vb0, vb1, vt1))
                        faces.append((vb0, vt1, vt0))

    if not verts or not faces:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    return np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32)


def _merge_vf(parts: List[Tuple[np.ndarray, np.ndarray]]) -> Tuple[np.ndarray, np.ndarray]:
    vs, fs = [], []
    off = 0
    for v, f in parts:
        if len(v) == 0 or len(f) == 0:
            continue
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    if not vs:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    return np.vstack(vs), np.vstack(fs)


def count_open_edges_fast(faces: np.ndarray) -> int:
    if len(faces) == 0:
        return 0
    e0 = np.stack([faces[:, 0], faces[:, 1]], axis=1)
    e1 = np.stack([faces[:, 1], faces[:, 2]], axis=1)
    e2 = np.stack([faces[:, 2], faces[:, 0]], axis=1)
    edges = np.vstack([e0, e1, e2])
    lo = np.minimum(edges[:, 0], edges[:, 1]).astype(np.int64)
    hi = np.maximum(edges[:, 0], edges[:, 1]).astype(np.int64)
    keys = (lo << 32) | hi
    _, counts = np.unique(keys, return_counts=True)
    return int(np.count_nonzero(counts != 2))


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Encoder & 2D Blueprint Rasterizer
# ---------------------------------------------------------------------------
def _encode_png_data_url(rgba: np.ndarray) -> str:
    h, w, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, level=5))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _rasterize_blueprint(
    layers: List[Tuple[Any, Tuple[int, int, int]]],
    bounds: Tuple[float, float, float, float],
    out_w: int = 520,
    bg_rgb: Tuple[int, int, int] = (248, 250, 252),
) -> np.ndarray:
    x0, y0, x1, y1 = bounds
    bw = max(1.0, x1 - x0)
    bh = max(1.0, y1 - y0)
    out_h = max(120, min(680, int(round(out_w * bh / bw))))
    img = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    img[:, :, :3] = bg_rgb
    img[:, :, 3] = 255
    sx = (out_w - 1) / bw
    sy = (out_h - 1) / bh

    def fill_ring(pts_xy: np.ndarray, mask: np.ndarray, val: bool) -> None:
        if len(pts_xy) < 3:
            return
        px = (pts_xy[:, 0] - x0) * sx
        py = (y1 - pts_xy[:, 1]) * sy
        y_min = max(0, int(math.floor(py.min())))
        y_max = min(out_h - 1, int(math.ceil(py.max())))
        if y_min > y_max:
            return
        x1s, y1s = px, py
        x2s, y2s = np.roll(px, -1), np.roll(py, -1)
        for y in range(y_min, y_max + 1):
            yc = y + 0.5
            cond = (y1s <= yc) != (y2s <= yc)
            if not np.any(cond):
                continue
            xa, ya, xb, yb = x1s[cond], y1s[cond], x2s[cond], y2s[cond]
            xs = xa + (yc - ya) * (xb - xa) / (yb - ya)
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                c0 = max(0, int(math.floor(xs[k])))
                c1 = min(out_w, int(math.ceil(xs[k + 1])))
                if c1 > c0:
                    mask[y, c0:c1] = val

    for geom, rgb in layers:
        if geom is None or geom.is_empty:
            continue
        m = np.zeros((out_h, out_w), dtype=bool)
        for p in _iter_polys(geom):
            fill_ring(np.asarray(p.exterior.coords, dtype=np.float32), m, True)
            for hr in p.interiors:
                fill_ring(np.asarray(hr.coords, dtype=np.float32), m, False)
        img[m, 0] = rgb[0]
        img[m, 1] = rgb[1]
        img[m, 2] = rgb[2]
    return img


# ---------------------------------------------------------------------------
# Part Data Model & Assembly Transform Engine
# ---------------------------------------------------------------------------
class KitPart:
    """One snap-together flat part with optional raised 2nd-color detail and 3D assembled pose."""
    def __init__(
        self,
        pid: str,
        name: str,
        poly: Any,
        detail: Optional[Any] = None,
        pose: Tuple[str, float, float, float, float] = ("flat", 0.0, 0.0, 0.0, 0.0),
        explode_vec: Tuple[float, float, float] = (0.0, 0.0, 20.0),
        step_text: str = "",
        sprues: int = 3,
    ):
        self.pid = pid
        self.name = name
        self.poly = poly.buffer(0)
        self.detail = detail.buffer(0) if (detail is not None and not detail.is_empty) else None
        # pose = (orient, tx, ty, tz, rot_z_deg)
        # orient: "flat" (in XY at z=tz), "stand_x" (local X->world X, local Y->world Z, thickness along Y),
        #         "stand_y" (local X->world Y, local Y->world Z, thickness along X)
        self.pose = pose
        self.explode_vec = explode_vec
        self.step_text = step_text
        self.sprues = sprues
        # Populated during 2D card packing:
        self.card_xy: Tuple[float, float] = (0.0, 0.0)
        self.card_poly: Any = None
        self.card_detail: Any = None


def _add_bottom_tabs(poly: Any, xs: List[float], tab_w: float, tab_d: float) -> Any:
    tabs = [_shp_box(x - tab_w * 0.5, -tab_d, x + tab_w * 0.5, 0.6) for x in xs]
    return _shp_unary_union([poly] + tabs).buffer(0)


def _cut_rect_slots(poly: Any, slots: List[Tuple[float, float, float, float]]) -> Any:
    # slots: list of (cx, cy, sx, sy)
    cuts = [_shp_box(cx - sx * 0.5, cy - sy * 0.5, cx + sx * 0.5, cy + sy * 0.5) for cx, cy, sx, sy in slots]
    return poly.difference(_shp_unary_union(cuts)).buffer(0) if cuts else poly


def _cut_cross_slot(poly: Any, cx: float, y0: float, y1: float, slot_w: float) -> Any:
    cut = _shp_box(cx - slot_w * 0.5, y0, cx + slot_w * 0.5, y1)
    return poly.difference(cut).buffer(0)


# ---------------------------------------------------------------------------
# 12 Parametric Snap-Together Kit Presets + Blank Mode
# ---------------------------------------------------------------------------
KIT_CATALOG: List[Dict[str, str]] = [
    {"id": "mosque", "name": "Mosque Pavilion", "cat": "Architecture", "desc": "Four arched walls, roof, cross-slotted onion dome & minaret", "card_hex": "#e9dcc3", "det_hex": "#1f6f5c"},
    {"id": "f1_car", "name": "Formula 1 Car", "cat": "Vehicles", "desc": "Aero chassis, sidepods, front & rear wings, 4 wheels & stand", "card_hex": "#dc2626", "det_hex": "#18181b"},
    {"id": "biplane", "name": "Classic Biplane", "cat": "Vehicles", "desc": "Fuselage, dual wings, tail stabilizer, propeller & display stand", "card_hex": "#b91c1c", "det_hex": "#f8fafc"},
    {"id": "truck", "name": "Pickup Truck", "cat": "Vehicles", "desc": "Cab with windows, cargo bed, tailgate & 4 snap-on wheels", "card_hex": "#2563eb", "det_hex": "#e2e8f0"},
    {"id": "sailboat", "name": "Sailboat", "cat": "Vehicles", "desc": "Slotted hull, cabin, tall mast, mainsail, jib & wave base", "card_hex": "#f1f5f9", "det_hex": "#0284c7"},
    {"id": "rocket", "name": "Space Rocket", "cat": "Vehicles", "desc": "Cross-slotted retro rocket body, 4 fins & circular launch pad", "card_hex": "#e2e8f0", "det_hex": "#ef4444"},
    {"id": "birthday_stand", "name": "Birthday Name Stand", "cat": "Gifts", "desc": "Custom 3D name plaque with cake, balloons & gift boxes on base", "card_hex": "#fbcfe8", "det_hex": "#be185d"},
    {"id": "congrats_stand", "name": "Congrats Name Stand", "cat": "Gifts", "desc": "Custom 3D name with trophy, graduation cap & stars on base", "card_hex": "#1e3a5f", "det_hex": "#f59e0b"},
    {"id": "desk_stand", "name": "Desk Nameplate Stand", "cat": "Gifts", "desc": "Personalized desk name plaque with snap-in heart & star icons", "card_hex": "#facc15", "det_hex": "#1e293b"},
    {"id": "castle", "name": "Medieval Castle", "cat": "Architecture", "desc": "Courtyard base, arched gatehouse, battlements & 2 watchtowers", "card_hex": "#d6d3d1", "det_hex": "#78350f"},
    {"id": "lighthouse", "name": "Coastal Lighthouse", "cat": "Architecture", "desc": "Cross-slotted striped tower, gallery deck, lantern & rocky base", "card_hex": "#f8fafc", "det_hex": "#dc2626"},
    {"id": "dino_trex", "name": "T-Rex Dinosaur", "cat": "Fun", "desc": "Snap-together T-Rex body, legs, arms, tail & prehistoric base", "card_hex": "#16a34a", "det_hex": "#fef08a"},
    {"id": "blank", "name": "Blank Custom Card", "cat": "Custom", "desc": "Start clean and add custom names, shapes or image silhouettes", "card_hex": "#e2e8f0", "det_hex": "#2563eb"},
]


def _build_kit_parts(kit_id: str, t: float, fit: float, scale_f: float, custom_name: str, base_extra_w: float, base_extra_d: float) -> Tuple[List[KitPart], str]:
    """Builds exact mathematically interlocking parts for the selected kit."""
    sw = t + fit  # exact slot width for perpendicular mating part
    S = scale_f
    tab_d = t  # tab depth matches card thickness so it sits flush in the base/roof slot
    parts: List[KitPart] = []

    # Check extended 35-kit parametric library (48 kits total!)
    _ext_fn = globals().get("build_extra_35_kits")
    if callable(_ext_fn):
        _ext_res = _ext_fn(
            kit_id, t, fit, scale_f, custom_name, base_extra_w, base_extra_d, KitPart,
            {
                "rounded_rect": _rounded_rect,
                "add_bottom_tabs": _add_bottom_tabs,
                "cut_rect_slots": _cut_rect_slots,
                "cut_cross_slot": _cut_cross_slot,
                "text_poly": _text_poly,
                "star_poly": _star_poly,
                "heart_poly": _heart_poly,
                "crescent_poly": _crescent_poly,
                "tree_poly": _tree_poly,
                "arch_poly": _arch_poly,
                "crown_poly": _crown_poly,
            },
        )
        if _ext_res is not None:
            return _ext_res

    if kit_id == "mosque":
        bw = 78.0 * S + base_extra_w
        bd = 60.0 * S + base_extra_d
        ww, wh, wd = 48.0 * S, 24.0 * S, 36.0 * S
        tab_w = 7.0 * S
        # Base with slots for 4 walls + minaret
        base_p = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0 * S)
        mx = bw * 0.36
        my = bd * 0.22
        base_slots = [
            (-ww * 0.28, -wd * 0.5, tab_w + fit, sw), (ww * 0.28, -wd * 0.5, tab_w + fit, sw),
            (-ww * 0.28, wd * 0.5, tab_w + fit, sw), (ww * 0.28, wd * 0.5, tab_w + fit, sw),
            (-ww * 0.5, 0.0, sw, tab_w + fit), (ww * 0.5, 0.0, sw, tab_w + fit),
            (mx, my, tab_w + fit, sw), (mx, my, sw, tab_w + fit),
        ]
        base_p = _cut_rect_slots(base_p, base_slots)
        base_det = _rounded_rect(-bw * 0.5 + 3.0 * S, -bd * 0.5 + 3.0 * S, bw * 0.5 - 3.0 * S, bd * 0.5 - 3.0 * S, 3.0 * S).difference(
            _rounded_rect(-bw * 0.5 + 4.8 * S, -bd * 0.5 + 4.8 * S, bw * 0.5 - 4.8 * S, bd * 0.5 - 4.8 * S, 2.2 * S)
        )
        parts.append(KitPart("base", "Base", base_p, base_det, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Place Base flat on table"))

        # Front wall (3 arches)
        fw = _shp_box(-ww * 0.5, 0.0, ww * 0.5, wh)
        fw = _add_bottom_tabs(fw, [-ww * 0.28, ww * 0.28], tab_w, tab_d)
        # Top tabs for roof
        fw = _shp_unary_union([fw, _shp_box(-ww * 0.28 - tab_w * 0.5, wh - 0.5, -ww * 0.28 + tab_w * 0.5, wh + tab_d),
                               _shp_box(ww * 0.28 - tab_w * 0.5, wh - 0.5, ww * 0.28 + tab_w * 0.5, wh + tab_d)]).buffer(0)
        door = _shp_translate(_arch_poly(10.0 * S, 15.0 * S), xoff=0.0, yoff=0.0)
        w1 = _shp_translate(_arch_poly(6.5 * S, 10.5 * S), xoff=-ww * 0.30, yoff=4.5 * S)
        w2 = _shp_translate(_arch_poly(6.5 * S, 10.5 * S), xoff=ww * 0.30, yoff=4.5 * S)
        fw = fw.difference(_shp_unary_union([door, w1, w2])).buffer(0)
        fw_det = _shp_box(-ww * 0.46, wh - 3.2 * S, ww * 0.46, wh - 1.4 * S)
        parts.append(KitPart("front_wall", "Front Wall", fw, fw_det, ("stand_x", 0.0, -wd * 0.5, t, 0.0), (0, -24, 10), "Stand Front Wall in front slots of Base"))

        # Back wall (3 windows)
        bw_p = _shp_box(-ww * 0.5, 0.0, ww * 0.5, wh)
        bw_p = _add_bottom_tabs(bw_p, [-ww * 0.28, ww * 0.28], tab_w, tab_d)
        bw_p = _shp_unary_union([bw_p, _shp_box(-ww * 0.28 - tab_w * 0.5, wh - 0.5, -ww * 0.28 + tab_w * 0.5, wh + tab_d),
                                 _shp_box(ww * 0.28 - tab_w * 0.5, wh - 0.5, ww * 0.28 + tab_w * 0.5, wh + tab_d)]).buffer(0)
        wins = [_shp_translate(_arch_poly(6.5 * S, 10.5 * S), xoff=ox, yoff=5.0 * S) for ox in (-ww * 0.28, 0.0, ww * 0.28)]
        bw_p = bw_p.difference(_shp_unary_union(wins)).buffer(0)
        parts.append(KitPart("back_wall", "Back Wall", bw_p, fw_det, ("stand_x", 0.0, wd * 0.5, t, 0.0), (0, 24, 10), "Stand Back Wall in back slots of Base"))

        # Side walls (2)
        for idx, sx_pos in enumerate((-ww * 0.5, ww * 0.5), 1):
            sw_p = _shp_box(-wd * 0.5, 0.0, wd * 0.5, wh)
            sw_p = _add_bottom_tabs(sw_p, [0.0], tab_w, tab_d)
            sw_p = _shp_unary_union([sw_p, _shp_box(-tab_w * 0.5, wh - 0.5, tab_w * 0.5, wh + tab_d)]).buffer(0)
            sw_win = _shp_translate(_arch_poly(7.5 * S, 11.5 * S), xoff=0.0, yoff=5.0 * S)
            sw_p = sw_p.difference(sw_win).buffer(0)
            sw_det = _shp_box(-wd * 0.44, wh - 3.2 * S, wd * 0.44, wh - 1.4 * S)
            parts.append(KitPart(f"side_{idx}", f"Side Wall {idx}", sw_p, sw_det, ("stand_y", sx_pos, 0.0, t, 0.0), (-26 if idx == 1 else 26, 0, 10), f"Stand Side Wall {idx} on Base"))

        # Roof with slots for walls + cross-slotted onion dome
        rw, rd = ww + 6.0 * S, wd + 6.0 * S
        roof = _rounded_rect(-rw * 0.5, -rd * 0.5, rw * 0.5, rd * 0.5, 2.0 * S)
        roof_slots = [
            (-ww * 0.28, -wd * 0.5, tab_w + fit, sw), (ww * 0.28, -wd * 0.5, tab_w + fit, sw),
            (-ww * 0.28, wd * 0.5, tab_w + fit, sw), (ww * 0.28, wd * 0.5, tab_w + fit, sw),
            (-ww * 0.5, 0.0, sw, tab_w + fit), (ww * 0.5, 0.0, sw, tab_w + fit),
            (0.0, 0.0, tab_w + fit, sw), (0.0, 0.0, sw, tab_w + fit),
        ]
        roof = _cut_rect_slots(roof, roof_slots)
        roof_det = _rounded_rect(-rw * 0.5 + 2.2 * S, -rd * 0.5 + 2.2 * S, rw * 0.5 - 2.2 * S, rd * 0.5 - 2.2 * S, 1.5 * S).difference(
            _rounded_rect(-rw * 0.5 + 3.6 * S, -rd * 0.5 + 3.6 * S, rw * 0.5 - 3.6 * S, rd * 0.5 - 3.6 * S, 1.0 * S)
        )
        parts.append(KitPart("roof", "Roof", roof, roof_det, ("flat", 0.0, 0.0, t + wh, 0.0), (0, 0, 28), "Place Roof onto the 4 walls"))

        # Onion Dome (2 cross-slotted halves)
        dw, dh = 26.0 * S, 24.0 * S
        d1 = _add_bottom_tabs(_onion_dome_poly(dw, dh), [0.0], tab_w, tab_d)
        d1 = _cut_cross_slot(d1, 0.0, dh * 0.45, dh + 1.0, sw)
        d2 = _add_bottom_tabs(_onion_dome_poly(dw, dh), [0.0], tab_w, tab_d)
        d2 = _cut_cross_slot(d2, 0.0, -tab_d - 1.0, dh * 0.45, sw)
        dome_det = _shp_box(-dw * 0.44, 3.0 * S, dw * 0.44, 4.8 * S)
        parts.append(KitPart("dome_1", "Dome 1", d1, dome_det, ("stand_x", 0.0, 0.0, t + wh + t, 0.0), (0, -10, 44), "Stand Dome 1 in Roof center slot"))
        parts.append(KitPart("dome_2", "Dome 2", d2, dome_det, ("stand_y", 0.0, 0.0, t + wh + t, 0.0), (10, 0, 52), "Slide Dome 2 across Dome 1"))

        # Minaret (2 cross-slotted halves)
        mw, mh = 11.0 * S, 48.0 * S
        m_base = _shp_unary_union([
            _shp_box(-mw * 0.5, 0.0, mw * 0.5, mh * 0.68),
            _shp_box(-mw * 0.68, mh * 0.66, mw * 0.68, mh * 0.72),
            _shp_box(-mw * 0.36, mh * 0.72, mw * 0.36, mh * 0.86),
            _ShpPolygon([(-mw * 0.42, mh * 0.86), (mw * 0.42, mh * 0.86), (0.0, mh)]),
        ]).buffer(0)
        m1 = _cut_cross_slot(_add_bottom_tabs(m_base, [0.0], tab_w, tab_d), 0.0, mh * 0.48, mh + 1.0, sw)
        m2 = _cut_cross_slot(_add_bottom_tabs(m_base, [0.0], tab_w, tab_d), 0.0, -tab_d - 1.0, mh * 0.48, sw)
        m_det = _shp_box(-mw * 0.64, mh * 0.67, mw * 0.64, mh * 0.71)
        parts.append(KitPart("min_1", "Minaret 1", m1, m_det, ("stand_x", mx, my, t, 0.0), (24, 16, 22), "Stand Minaret 1 on Base corner"))
        parts.append(KitPart("min_2", "Minaret 2", m2, m_det, ("stand_y", mx, my, t, 0.0), (32, 22, 30), "Slide Minaret 2 across Minaret 1"))
        return parts, "MOSQUE"

    if kit_id in ("gp_racer", "f1_car"):
        L, W = 92.0 * S, 38.0 * S
        tab_w = 8.0 * S
        # Floor chassis
        chassis = _ShpPolygon([
            (-L * 0.48, -W * 0.16), (-L * 0.25, -W * 0.44), (L * 0.25, -W * 0.44), (L * 0.48, -W * 0.14),
            (L * 0.48, W * 0.14), (L * 0.25, W * 0.44), (-L * 0.25, W * 0.44), (-L * 0.48, W * 0.16),
        ]).buffer(1.2 * S, quad_segs=6)
        chassis = _cut_rect_slots(chassis, [
            (0.0, 0.0, 22.0 * S, sw),
            (-L * 0.36, 0.0, sw, 14.0 * S),
            (L * 0.38, 0.0, sw, 14.0 * S),
        ])
        ch_det = _shp_box(-L * 0.22, -W * 0.36, L * 0.22, W * 0.36).difference(_shp_box(-L * 0.18, -W * 0.28, L * 0.18, W * 0.28))
        parts.append(KitPart("chassis", "Chassis Floor", chassis, ch_det, ("flat", 0.0, 0.0, 6.0 * S, 0.0), (0, 0, -10), "Start with Chassis Floor"))

        # Center spine / cockpit silhouette
        body = _ShpPolygon([
            (-L * 0.48, 0.0), (-L * 0.44, 5.5 * S), (-L * 0.15, 10.5 * S), (L * 0.02, 18.0 * S),
            (L * 0.18, 17.5 * S), (L * 0.32, 11.5 * S), (L * 0.45, 9.0 * S), (L * 0.46, 0.0),
        ]).buffer(0)
        body = _add_bottom_tabs(body, [0.0], 21.6 * S, tab_d)
        body = _cut_cross_slot(body, -L * 0.36, -tab_d - 1.0, 5.0 * S, sw)
        body = _cut_cross_slot(body, L * 0.38, -tab_d - 1.0, 5.0 * S, sw)
        b_det = _shp_box(-L * 0.26, 4.0 * S, L * 0.28, 6.2 * S)
        parts.append(KitPart("body", "F1 Body Spine", body, b_det, ("stand_x", 0.0, 0.0, 6.0 * S + t, 0.0), (0, 0, 24), "Slot F1 Body Spine into Chassis center"))

        # Front Wing + Rear Wing (cross-slotted onto spine)
        fw = _rounded_rect(-W * 0.56, 0.0, W * 0.56, 7.5 * S, 1.5 * S)
        fw = _cut_cross_slot(fw, 0.0, 3.5 * S, 8.5 * S, sw)
        parts.append(KitPart("fwing", "Front Wing", fw, _shp_box(-W * 0.48, 2.0 * S, W * 0.48, 3.6 * S), ("stand_y", -L * 0.36, 0.0, 6.0 * S + t, 0.0), (-24, 0, 14), "Slide Front Wing onto nose"))

        rw = _rounded_rect(-W * 0.46, 0.0, W * 0.46, 17.5 * S, 1.5 * S)
        rw = _cut_cross_slot(rw, 0.0, 6.0 * S, 18.5 * S, sw)
        parts.append(KitPart("rwing", "Rear Wing", rw, _shp_box(-W * 0.40, 12.0 * S, W * 0.40, 15.0 * S), ("stand_y", L * 0.38, 0.0, 6.0 * S + t, 0.0), (24, 0, 18), "Slide Rear Wing onto tail"))

        # 2 Axles + 4 Wheels
        for idx, ax_x in enumerate((-L * 0.28, L * 0.28), 1):
            ax = _shp_box(-W * 0.58, 0.0, W * 0.58, 5.5 * S)
            ax = _cut_cross_slot(ax, -W * 0.48, 2.5 * S, 6.5 * S, sw)
            ax = _cut_cross_slot(ax, W * 0.48, 2.5 * S, 6.5 * S, sw)
            parts.append(KitPart(f"axle_{idx}", f"Axle {idx}", ax, None, ("stand_y", ax_x, 0.0, 4.0 * S, 0.0), (0, 0, -18), f"Attach Axle {idx} under Chassis"))

        for wi, (wx, wy) in enumerate([(-L * 0.28, -W * 0.48), (-L * 0.28, W * 0.48), (L * 0.28, -W * 0.48), (L * 0.28, W * 0.48)], 1):
            r = (9.0 if wi > 2 else 8.0) * S
            wh = _ShpPoint(0.0, r).buffer(r, quad_segs=18)
            wh = _cut_cross_slot(wh, 0.0, r - 2.2 * S, r + 2.2 * S, sw)
            w_det = _ShpPoint(0.0, r).buffer(r * 0.48, quad_segs=14).difference(_ShpPoint(0.0, r).buffer(r * 0.24, quad_segs=12))
            parts.append(KitPart(f"wheel_{wi}", f"Wheel {wi}", wh, w_det, ("stand_x", wx, wy, 0.0, 0.0), (0, -20 if wy < 0 else 20, 0), f"Press Wheel {wi} onto axle"))
        return parts, "GRAND PRIX"

    if kit_id == "biplane":
        L, W = 78.0 * S, 86.0 * S
        tab_w = 8.0 * S
        # Fuselage
        fus = _ShpPolygon([
            (-L * 0.48, 6.0 * S), (-L * 0.46, 16.0 * S), (-L * 0.12, 18.0 * S), (L * 0.05, 13.0 * S),
            (L * 0.36, 12.0 * S), (L * 0.46, 22.0 * S), (L * 0.50, 22.0 * S), (L * 0.48, 7.0 * S),
            (L * 0.10, 4.5 * S), (-L * 0.30, 4.0 * S),
        ]).buffer(0.8 * S, quad_segs=6)
        fus = _cut_cross_slot(fus, -L * 0.16, 10.0 * S, 20.0 * S, sw)  # upper wing slot
        fus = _cut_cross_slot(fus, -L * 0.14, 0.0, 9.0 * S, sw)        # lower wing slot
        fus = _cut_cross_slot(fus, L * 0.40, 8.0 * S, 18.0 * S, sw)    # tailplane slot
        fus = _cut_cross_slot(fus, -L * 0.46, 8.5 * S, 13.5 * S, sw)   # prop slot
        f_det = _shp_box(-L * 0.40, 9.5 * S, L * 0.35, 11.5 * S)
        parts.append(KitPart("fuselage", "Fuselage", fus, f_det, ("stand_x", 0.0, 0.0, 14.0 * S, 0.0), (0, 0, 18), "Start with Biplane Fuselage"))

        # Upper & Lower Wings
        for wid, (wname, wz, wy_off) in enumerate([("Upper Wing", 14.0 * S + 16.0 * S, -L * 0.16), ("Lower Wing", 14.0 * S + 5.0 * S, -L * 0.14)], 1):
            wg = _rounded_rect(-W * 0.5, -9.0 * S, W * 0.5, 9.0 * S, 4.5 * S)
            wg = _cut_rect_slots(wg, [(0.0, 0.0, sw, 10.0 * S)])
            w_det = _shp_unary_union([_ShpPoint(-W * 0.34, 0.0).buffer(4.2 * S, quad_segs=14), _ShpPoint(W * 0.34, 0.0).buffer(4.2 * S, quad_segs=14)])
            parts.append(KitPart(f"wing_{wid}", wname, wg, w_det, ("flat", wy_off, 0.0, wz, 90.0), (0, 0, 32 if wid == 1 else -12), f"Slide {wname} through Fuselage"))

        # Tailplane
        tail = _rounded_rect(-18.0 * S, -5.5 * S, 18.0 * S, 5.5 * S, 2.5 * S)
        tail = _cut_rect_slots(tail, [(0.0, 0.0, sw, 6.0 * S)])
        parts.append(KitPart("tail", "Tail Stabilizer", tail, None, ("flat", L * 0.40, 0.0, 14.0 * S + 11.0 * S, 90.0), (22, 0, 14), "Slide Tail Stabilizer into tail"))

        # Propeller
        prop = _shp_unary_union([
            _rounded_rect(-14.0 * S, -2.6 * S, 14.0 * S, 2.6 * S, 2.0 * S),
            _ShpPoint(0.0, 0.0).buffer(4.2 * S, quad_segs=12),
        ]).buffer(0)
        prop = _cut_rect_slots(prop, [(0.0, 0.0, sw, 4.0 * S)])
        parts.append(KitPart("prop", "Propeller", prop, _ShpPoint(0.0, 0.0).buffer(2.2 * S, quad_segs=10), ("stand_y", -L * 0.47, 0.0, 14.0 * S + 11.0 * S, 0.0), (-26, 0, 12), "Press Propeller onto nose"))

        # Display Stand + Base
        sb = _rounded_rect(-22.0 * S - base_extra_w * 0.5, -18.0 * S - base_extra_d * 0.5, 22.0 * S + base_extra_w * 0.5, 18.0 * S + base_extra_d * 0.5, 4.0 * S)
        sb = _cut_rect_slots(sb, [(0.0, 0.0, tab_w + fit, sw)])
        parts.append(KitPart("stand_base", "Display Base", sb, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -24), "Set Display Base flat"))
        st = _add_bottom_tabs(_ShpPolygon([(-10.0 * S, 0.0), (10.0 * S, 0.0), (6.0 * S, 16.0 * S), (-6.0 * S, 16.0 * S)]), [0.0], tab_w, tab_d)
        st = _cut_cross_slot(st, 0.0, 11.0 * S, 17.0 * S, sw)
        parts.append(KitPart("stand_post", "Stand Post", st, None, ("stand_x", 0.0, 0.0, t, 0.0), (0, 0, -14), "Stand Post in Base and rest Biplane on top"))
        return parts, "BIPLANE"

    if kit_id == "rocket":
        H, R = 82.0 * S, 22.0 * S
        tab_w = 8.0 * S
        # Circular launch pad base
        pad_r = 30.0 * S + max(base_extra_w, base_extra_d) * 0.5
        pad = _ShpPoint(0.0, 0.0).buffer(pad_r, quad_segs=24)
        pad = _cut_rect_slots(pad, [(0.0, 0.0, tab_w + fit, sw), (0.0, 0.0, sw, tab_w + fit)])
        pad_det = _ShpPoint(0.0, 0.0).buffer(pad_r - 2.5 * S, quad_segs=24).difference(_ShpPoint(0.0, 0.0).buffer(pad_r - 4.5 * S, quad_segs=24))
        parts.append(KitPart("pad", "Launch Pad Base", pad, pad_det, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -18), "Place Launch Pad Base flat"))

        # Rocket profile (with swept tail fins)
        r_right = [
            (R * 0.46, 0.0), (R * 1.05, 0.0), (R * 1.05, H * 0.14), (R * 0.56, H * 0.30),
            (R * 0.56, H * 0.58), (R * 0.42, H * 0.78), (R * 0.18, H * 0.92), (0.0, H),
        ]
        r_left = [(-x, y) for x, y in reversed(r_right[:-1])]
        r_poly = _ShpPolygon(r_right + r_left).buffer(0)
        r1 = _cut_cross_slot(_add_bottom_tabs(r_poly, [0.0], tab_w, tab_d), 0.0, H * 0.48, H + 1.0, sw)
        r2 = _cut_cross_slot(_add_bottom_tabs(r_poly, [0.0], tab_w, tab_d), 0.0, -tab_d - 1.0, H * 0.48, sw)
        r_det = _shp_unary_union([
            _ShpPoint(0.0, H * 0.56).buffer(5.0 * S, quad_segs=14).difference(_ShpPoint(0.0, H * 0.56).buffer(2.6 * S, quad_segs=12)),
            _shp_box(-R * 0.46, H * 0.72, R * 0.46, H * 0.76),
        ])
        parts.append(KitPart("rocket_1", "Rocket Half 1", r1, r_det, ("stand_x", 0.0, 0.0, t, 0.0), (0, -16, 18), "Stand Rocket Half 1 in Launch Pad"))
        parts.append(KitPart("rocket_2", "Rocket Half 2", r2, r_det, ("stand_y", 0.0, 0.0, t, 0.0), (16, 0, 28), "Slide Rocket Half 2 across Rocket Half 1"))
        # Decorative Star on Launch Pad
        st = _add_bottom_tabs(_star_poly(10.0 * S, 4.4 * S, 5, cy=10.0 * S), [0.0], 5.0 * S, tab_d)
        parts.append(KitPart("star", "Space Star", st, _star_poly(6.0 * S, 2.6 * S, 5, cy=10.0 * S), ("stand_x", pad_r * 0.55, -pad_r * 0.35, t, 0.0), (20, -16, 14), "Optional: display Space Star beside Rocket"))
        return parts, "SPACE ROCKET"

    if kit_id in ("birthday_stand", "congrats_stand", "desk_stand"):
        label = (custom_name or ("BIRTHDAY" if kit_id == "birthday_stand" else ("CONGRATS" if kit_id == "congrats_stand" else "SEVENLABS"))).strip()
        bw = max(92.0 * S, len(label) * 11.5 * S + 24.0 * S) + base_extra_w
        bd = 34.0 * S + base_extra_d
        tab_w = 8.0 * S
        # Name plaque
        name_w = bw - 14.0 * S
        name_h = 22.0 * S
        bar = _rounded_rect(-name_w * 0.5, 0.0, name_w * 0.5, 4.5 * S, 1.2 * S)
        tp = _text_poly(label, max_w=name_w - 6.0 * S, max_h=name_h - 4.0 * S, style="bold", cx=0.0, cy=3.5 * S + (name_h - 4.0 * S) * 0.5)
        name_poly = _shp_unary_union([bar, tp.buffer(1.4 * S, quad_segs=5)] if tp is not None else [bar]).buffer(0)
        name_poly = _add_bottom_tabs(name_poly, [-name_w * 0.28, name_w * 0.28], tab_w, tab_d)
        name_det = tp if tp is not None else _shp_box(-name_w * 0.4, 1.5 * S, name_w * 0.4, 3.2 * S)

        # Icon props depending on gift kit
        icon_specs: List[Tuple[str, str, Any, Any, float]] = []
        if kit_id == "birthday_stand":
            # Cake + 2 Balloons
            cake = _shp_unary_union([
                _rounded_rect(-14.0 * S, 0.0, 14.0 * S, 11.0 * S, 1.5 * S),
                _rounded_rect(-10.0 * S, 10.0 * S, 10.0 * S, 19.0 * S, 1.5 * S),
                _shp_box(-1.4 * S, 18.5 * S, 1.4 * S, 25.0 * S),
                _ShpPoint(0.0, 27.0 * S).buffer(2.2 * S, quad_segs=10),
            ]).buffer(0)
            cake_det = _shp_unary_union([_shp_box(-12.5 * S, 8.5 * S, 12.5 * S, 10.5 * S), _shp_box(-8.5 * S, 16.8 * S, 8.5 * S, 18.5 * S)])
            bal = _shp_unary_union([_shp_box(-1.3 * S, 0.0, 1.3 * S, 15.0 * S), _ShpPoint(0.0, 22.0 * S).buffer(8.0 * S, quad_segs=16)]).buffer(0)
            bal_det = _ShpPoint(0.0, 22.0 * S).buffer(5.2 * S, quad_segs=14).difference(_ShpPoint(0.0, 22.0 * S).buffer(3.2 * S, quad_segs=12))
            icon_specs = [("cake", "Birthday Cake", cake, cake_det, 0.0), ("bal_1", "Balloon Left", bal, bal_det, -bw * 0.30), ("bal_2", "Balloon Right", bal, bal_det, bw * 0.30)]
        elif kit_id == "congrats_stand":
            trophy = _shp_unary_union([
                _shp_box(-9.0 * S, 0.0, 9.0 * S, 4.0 * S),
                _shp_box(-3.0 * S, 3.5 * S, 3.0 * S, 12.0 * S),
                _ShpPolygon([(-10.0 * S, 26.0 * S), (10.0 * S, 26.0 * S), (6.5 * S, 11.0 * S), (-6.5 * S, 11.0 * S)]),
            ]).buffer(0)
            st = _star_poly(10.0 * S, 4.4 * S, 5, cy=12.0 * S)
            icon_specs = [("trophy", "Trophy", trophy, _star_poly(4.5 * S, 2.0 * S, 5, cy=19.0 * S), 0.0),
                          ("star_1", "Star Left", st, _star_poly(6.0 * S, 2.6 * S, 5, cy=12.0 * S), -bw * 0.30),
                          ("star_2", "Star Right", st, _star_poly(6.0 * S, 2.6 * S, 5, cy=12.0 * S), bw * 0.30)]
        else:
            ht = _heart_poly(20.0 * S, 19.0 * S)
            cr = _crown_poly(22.0 * S, 16.0 * S)
            icon_specs = [("heart", "Heart Icon", ht, _shp_scale(ht, 0.65, 0.65), -bw * 0.25),
                          ("crown", "Crown Icon", cr, _shp_scale(cr, 0.65, 0.65), bw * 0.25)]

        # Base with front slots for Name + back slots for Icons
        base_p = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0 * S)
        b_slots = [(-name_w * 0.28, -bd * 0.22, tab_w + fit, sw), (name_w * 0.28, -bd * 0.22, tab_w + fit, sw)]
        for _, _, _, _, ix in icon_specs:
            b_slots.append((ix, bd * 0.22, 6.0 * S + fit, sw))
        base_p = _cut_rect_slots(base_p, b_slots)
        base_det = _rounded_rect(-bw * 0.5 + 2.5 * S, -bd * 0.5 + 2.5 * S, bw * 0.5 - 2.5 * S, bd * 0.5 - 2.5 * S, 3.0 * S).difference(
            _rounded_rect(-bw * 0.5 + 4.2 * S, -bd * 0.5 + 4.2 * S, bw * 0.5 - 4.2 * S, bd * 0.5 - 4.2 * S, 2.2 * S)
        )
        parts.append(KitPart("base", "Display Base", base_p, base_det, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Place Display Base flat"))
        parts.append(KitPart("name", f"Name ({label})", name_poly, name_det, ("stand_x", 0.0, -bd * 0.22, t, 0.0), (0, -20, 14), f"Slot Name '{label}' into front of Base"))
        for iid, iname, ipoly, idet, ix in icon_specs:
            ip = _add_bottom_tabs(ipoly, [0.0], 6.0 * S, tab_d)
            parts.append(KitPart(iid, iname, ip, idet, ("stand_x", ix, bd * 0.22, t, 0.0), (ix * 0.3, 18, 18), f"Slot {iname} into back of Base"))
        return parts, label

    if kit_id == "castle":
        bw = 78.0 * S + base_extra_w
        bd = 62.0 * S + base_extra_d
        ww, wh, wd = 52.0 * S, 28.0 * S, 40.0 * S
        tab_w = 7.5 * S
        base_p = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0 * S)
        base_p = _cut_rect_slots(base_p, [
            (-ww * 0.28, -wd * 0.5, tab_w + fit, sw), (ww * 0.28, -wd * 0.5, tab_w + fit, sw),
            (-ww * 0.28, wd * 0.5, tab_w + fit, sw), (ww * 0.28, wd * 0.5, tab_w + fit, sw),
            (-ww * 0.5, 0.0, sw, tab_w + fit), (ww * 0.5, 0.0, sw, tab_w + fit),
        ])
        parts.append(KitPart("base", "Castle Courtyard", base_p, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Set Courtyard Base flat"))

        def crenel_wall(w_len: float, h_len: float, notches: int = 5) -> Any:
            p = _shp_box(-w_len * 0.5, 0.0, w_len * 0.5, h_len)
            step = w_len / (notches * 2 + 1)
            cuts = [_shp_box(-w_len * 0.5 + (2 * k + 1) * step, h_len - 4.0 * S, -w_len * 0.5 + (2 * k + 2) * step, h_len + 1.0) for k in range(notches)]
            return p.difference(_shp_unary_union(cuts)).buffer(0)

        gate = _add_bottom_tabs(crenel_wall(ww, wh, 5), [-ww * 0.28, ww * 0.28], tab_w, tab_d)
        gate = gate.difference(_arch_poly(14.0 * S, 18.0 * S)).buffer(0)
        parts.append(KitPart("gate", "Gatehouse Wall", gate, _shp_box(-ww * 0.44, wh - 7.0 * S, ww * 0.44, wh - 5.2 * S), ("stand_x", 0.0, -wd * 0.5, t, 0.0), (0, -24, 12), "Stand Gatehouse Wall in front slots"))

        back = _add_bottom_tabs(crenel_wall(ww, wh, 5), [-ww * 0.28, ww * 0.28], tab_w, tab_d)
        parts.append(KitPart("back", "Back Wall", back, _shp_box(-ww * 0.44, wh - 7.0 * S, ww * 0.44, wh - 5.2 * S), ("stand_x", 0.0, wd * 0.5, t, 0.0), (0, 24, 12), "Stand Back Wall in back slots"))

        for idx, sx in enumerate((-ww * 0.5, ww * 0.5), 1):
            sd = _add_bottom_tabs(crenel_wall(wd, wh, 4), [0.0], tab_w, tab_d)
            parts.append(KitPart(f"side_{idx}", f"Side Wall {idx}", sd, None, ("stand_y", sx, 0.0, t, 0.0), (-24 if idx == 1 else 24, 0, 12), f"Stand Side Wall {idx} on Courtyard"))
        return parts, "CASTLE"

    if kit_id == "lighthouse":
        H, W = 74.0 * S, 24.0 * S
        tab_w = 8.0 * S
        br = 28.0 * S + max(base_extra_w, base_extra_d) * 0.5
        base_p = _ShpPoint(0.0, 0.0).buffer(br, quad_segs=16)
        base_p = _cut_rect_slots(base_p, [(0.0, 0.0, tab_w + fit, sw), (0.0, 0.0, sw, tab_w + fit)])
        parts.append(KitPart("base", "Island Base", base_p, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -16), "Place Island Base flat"))

        lh_body = _shp_unary_union([
            _ShpPolygon([(-W * 0.5, 0.0), (W * 0.5, 0.0), (W * 0.34, H * 0.72), (-W * 0.34, H * 0.72)]),
            _shp_box(-W * 0.48, H * 0.70, W * 0.48, H * 0.76),
            _shp_box(-W * 0.28, H * 0.76, W * 0.28, H * 0.88),
            _ShpPolygon([(-W * 0.36, H * 0.88), (W * 0.36, H * 0.88), (0.0, H)]),
        ]).buffer(0)
        lh_det = _shp_unary_union([
            _shp_box(-W * 0.42, H * 0.18, W * 0.42, H * 0.30),
            _shp_box(-W * 0.36, H * 0.46, W * 0.36, H * 0.58),
            _ShpPolygon([(-W * 0.34, H * 0.88), (W * 0.34, H * 0.88), (0.0, H)]),
        ]).intersection(lh_body)
        l1 = _cut_cross_slot(_add_bottom_tabs(lh_body, [0.0], tab_w, tab_d), 0.0, H * 0.46, H + 1.0, sw)
        l2 = _cut_cross_slot(_add_bottom_tabs(lh_body, [0.0], tab_w, tab_d), 0.0, -tab_d - 1.0, H * 0.46, sw)
        parts.append(KitPart("lh_1", "Tower Half 1", l1, lh_det, ("stand_x", 0.0, 0.0, t, 0.0), (0, -14, 18), "Stand Tower Half 1 in Base"))
        parts.append(KitPart("lh_2", "Tower Half 2", l2, lh_det, ("stand_y", 0.0, 0.0, t, 0.0), (14, 0, 26), "Slide Tower Half 2 across Tower Half 1"))
        return parts, "LIGHTHOUSE"

    if kit_id in ("truck", "sailboat", "dino_trex"):
        # Iconic cross-slotted / standing silhouette kits with real mating bases & cross-ribs
        tab_w = 8.0 * S
        if kit_id == "truck":
            L, W = 82.0 * S, 36.0 * S
            base = _rounded_rect(-L * 0.48, -W * 0.45, L * 0.48, W * 0.45, 3.0 * S)
            base = _cut_rect_slots(base, [(0.0, -W * 0.36, 16.0 * S, sw), (0.0, W * 0.36, 16.0 * S, sw), (-L * 0.30, 0.0, sw, 14.0 * S), (L * 0.30, 0.0, sw, 14.0 * S)])
            parts.append(KitPart("chassis", "Truck Chassis", base, None, ("flat", 0.0, 0.0, 6.0 * S, 0.0), (0, 0, -10), "Start with Truck Chassis"))
            side = _ShpPolygon([
                (-L * 0.48, 0.0), (-L * 0.48, 12.0 * S), (-L * 0.24, 13.0 * S), (-L * 0.12, 26.0 * S),
                (L * 0.14, 26.0 * S), (L * 0.16, 13.0 * S), (L * 0.48, 13.0 * S), (L * 0.48, 0.0),
            ]).buffer(0)
            side = side.difference(_rounded_rect(-L * 0.09, 14.5 * S, L * 0.10, 23.0 * S, 1.5 * S)).buffer(0)
            side = _add_bottom_tabs(side, [0.0], 15.6 * S, tab_d)
            s_det = _shp_box(-L * 0.44, 5.5 * S, L * 0.44, 7.5 * S)
            for idx, sy in enumerate((-W * 0.36, W * 0.36), 1):
                parts.append(KitPart(f"side_{idx}", f"Truck Side {idx}", side, s_det, ("stand_x", 0.0, sy, 6.0 * S + t, 0.0), (0, -20 if idx == 1 else 20, 14), f"Slot Truck Side {idx} into Chassis"))
            for wi, (wx, wy) in enumerate([(-L * 0.28, -W * 0.48), (-L * 0.28, W * 0.48), (L * 0.28, -W * 0.48), (L * 0.28, W * 0.48)], 1):
                r = 8.5 * S
                wh = _ShpPoint(0.0, r).buffer(r, quad_segs=16)
                parts.append(KitPart(f"wheel_{wi}", f"Wheel {wi}", wh, _ShpPoint(0.0, r).buffer(4.2 * S, quad_segs=12), ("stand_x", wx, wy, 0.0, 0.0), (0, -24 if wy < 0 else 24, 0), f"Attach Wheel {wi}"))
            return parts, "PICKUP TRUCK"

        if kit_id == "sailboat":
            bw = 86.0 * S + base_extra_w
            bd = 32.0 * S + base_extra_d
            base = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 5.0 * S)
            base = _cut_rect_slots(base, [(-16.0 * S, 0.0, tab_w + fit, sw), (16.0 * S, 0.0, tab_w + fit, sw)])
            parts.append(KitPart("base", "Wave Base", base, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Place Wave Base flat"))
            hull = _ShpPolygon([(-38.0 * S, 13.0 * S), (38.0 * S, 13.0 * S), (28.0 * S, 0.0), (-30.0 * S, 0.0)]).buffer(0)
            sail1 = _ShpPolygon([(-2.0 * S, 14.0 * S), (-2.0 * S, 64.0 * S), (-30.0 * S, 18.0 * S)])
            sail2 = _ShpPolygon([(2.0 * S, 14.0 * S), (2.0 * S, 56.0 * S), (26.0 * S, 18.0 * S)])
            mast = _shp_box(-2.2 * S, 12.0 * S, 2.2 * S, 66.0 * S)
            boat = _add_bottom_tabs(_shp_unary_union([hull, sail1, sail2, mast]).buffer(0), [-16.0 * S, 16.0 * S], tab_w, tab_d)
            b_det = _shp_box(-33.0 * S, 7.0 * S, 33.0 * S, 9.5 * S)
            parts.append(KitPart("boat", "Sailboat & Sails", boat, b_det, ("stand_x", 0.0, 0.0, t, 0.0), (0, 0, 20), "Stand Sailboat into Wave Base"))
            return parts, "SAILBOAT"

        # dino_trex
        bw = 66.0 * S + base_extra_w
        bd = 34.0 * S + base_extra_d
        base = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 5.0 * S)
        base = _cut_rect_slots(base, [(-6.0 * S, -9.0 * S, tab_w + fit, sw), (-6.0 * S, 9.0 * S, tab_w + fit, sw)])
        parts.append(KitPart("base", "Prehistoric Base", base, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Place Prehistoric Base flat"))
        body = _ShpPolygon([
            (-42.0 * S, 20.0 * S), (-18.0 * S, 26.0 * S), (4.0 * S, 32.0 * S), (18.0 * S, 48.0 * S),
            (36.0 * S, 48.0 * S), (38.0 * S, 38.0 * S), (24.0 * S, 36.0 * S), (20.0 * S, 26.0 * S),
            (6.0 * S, 16.0 * S), (-14.0 * S, 14.0 * S), (-38.0 * S, 15.0 * S),
        ]).buffer(1.2 * S, quad_segs=6)
        body = _cut_cross_slot(body, -6.0 * S, 10.0 * S, 22.0 * S, sw)
        body = _cut_cross_slot(body, 6.0 * S, 14.0 * S, 26.0 * S, sw)
        parts.append(KitPart("body", "T-Rex Body", body, _ShpPoint(26.0 * S, 43.0 * S).buffer(2.2 * S, quad_segs=10), ("stand_x", 0.0, 0.0, t + 14.0 * S, 0.0), (0, 0, 24), "Assemble T-Rex Body"))
        legs = _ShpPolygon([(-14.0 * S, 0.0), (-4.0 * S, 0.0), (-6.0 * S, 22.0 * S), (6.0 * S, 22.0 * S), (4.0 * S, 0.0), (14.0 * S, 0.0), (12.0 * S, 28.0 * S), (-12.0 * S, 28.0 * S)]).buffer(0)
        legs = _cut_cross_slot(_add_bottom_tabs(legs, [-9.0 * S, 9.0 * S], tab_w, tab_d), 0.0, 20.0 * S, 29.0 * S, sw)
        parts.append(KitPart("legs", "T-Rex Legs", legs, None, ("stand_y", -6.0 * S, 0.0, t, 0.0), (-14, 0, 8), "Stand Legs in Base and slot T-Rex Body on top"))
        ribs = _rounded_rect(-11.0 * S, 0.0, 11.0 * S, 18.0 * S, 4.0 * S)
        ribs = _cut_cross_slot(ribs, 0.0, 10.0 * S, 19.0 * S, sw)
        parts.append(KitPart("ribs", "T-Rex Chest", ribs, None, ("stand_y", 6.0 * S, 0.0, t + 14.0 * S, 0.0), (18, 0, 18), "Slide T-Rex Chest across Body"))
        return parts, "T-REX"

    # Blank Custom Card -> clean starter base ready for user's custom words/shapes
    bw = 86.0 * S + base_extra_w
    bd = 32.0 * S + base_extra_d
    base = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0 * S)
    parts.append(KitPart("base", "Starter Base", base, None, ("flat", 0.0, 0.0, 0.0, 0.0), (0, 0, -14), "Place Base flat and add custom parts"))
    return parts, (custom_name or "MY KIT CARD").strip().upper()


# ---------------------------------------------------------------------------
# 2D Shelf Bin-Packer + Automatic Break-Away Sprue Frame Generator
# ---------------------------------------------------------------------------
def _pack_kit_card(
    parts: List[KitPart],
    title: str,
    show_title: bool,
    title_h_mm: float,
    max_bed_w: float,
    sprue_w: float,
    frame_w: float = 4.2,
    gap: float = 5.5,
) -> Tuple[Any, Any, Any, float, float]:
    """
    Packs all KitParts neatly inside a rounded outer sprue frame with internal divider ribs
    and snap-out sprue gates connecting every part to the frame.
    Returns (card_base_poly, sprue_gates_poly, detail_poly, card_w, card_h).
    """
    # Normalize each part to (0, 0) bottom-left and sort by height descending for tight shelf packing
    items = []
    for p in parts:
        x0, y0, x1, y1 = p.poly.bounds
        w, h = x1 - x0, y1 - y0
        items.append((p, x0, y0, w, h))
    items.sort(key=lambda it: (-it[4], -it[3]))

    inner_max_w = max(80.0, min(max_bed_w - 2.0 * frame_w - 8.0, 210.0))
    # First pass: compute target width balanced for clean card aspect ratio
    total_area = sum((w + gap) * (h + gap) for _, _, _, w, h in items)
    max_part_w = max((w for _, _, _, w, _ in items), default=60.0)
    target_w = max(max_part_w + 2.0 * gap, min(inner_max_w, math.sqrt(total_area * 0.78) + gap))

    rows: List[List[Tuple[KitPart, float, float, float, float]]] = []
    cur_row: List[Tuple[KitPart, float, float, float, float]] = []
    cur_x = 0.0
    for it in items:
        _, _, _, w, h = it
        if cur_row and cur_x + w + gap > target_w:
            rows.append(cur_row)
            cur_row = [it]
            cur_x = w + gap
        else:
            cur_row.append(it)
            cur_x += w + gap
    if cur_row:
        rows.append(cur_row)

    # Compute exact inner width & height
    row_widths = [sum(w for _, _, _, w, _ in r) + gap * (len(r) + 1) for r in rows]
    inner_w = max(max(row_widths, default=60.0), 72.0)
    row_heights = [max(h for _, _, _, _, h in r) for r in rows]
    title_band = (title_h_mm + 6.0) if (show_title and title.strip()) else 0.0
    inner_h = sum(row_heights) + gap * (len(rows) + 1)
    card_w = inner_w + 2.0 * frame_w
    card_h = inner_h + 2.0 * frame_w + title_band

    # Outer frame + title header bar
    outer = _rounded_rect(-card_w * 0.5, -card_h * 0.5, card_w * 0.5, card_h * 0.5, 3.5)
    inner_hole = _rounded_rect(
        -card_w * 0.5 + frame_w,
        -card_h * 0.5 + frame_w,
        card_w * 0.5 - frame_w,
        card_h * 0.5 - frame_w - title_band,
        1.5,
    )
    frame_ring = outer.difference(inner_hole).buffer(0)

    # Place parts row by row (top to bottom) + horizontal rib dividers + snap-out sprue gates
    part_polys: List[Any] = [frame_ring]
    gate_polys: List[Any] = []
    det_polys: List[Any] = []

    y_cursor = card_h * 0.5 - frame_w - title_band - gap
    rib_h = 2.4
    for r_idx, row in enumerate(rows):
        rh = row_heights[r_idx]
        rw = sum(w for _, _, _, w, _ in row) + gap * (len(row) - 1)
        x_cursor = -rw * 0.5
        y_top_rail = y_cursor + gap
        y_bot_rail = y_cursor - rh - gap
        # Add horizontal divider rib below each row (except last, which connects to bottom frame)
        if r_idx < len(rows) - 1:
            rib_y = y_cursor - rh - gap * 0.5
            part_polys.append(_shp_box(-card_w * 0.5 + frame_w * 0.5, rib_y - rib_h * 0.5, card_w * 0.5 - frame_w * 0.5, rib_y + rib_h * 0.5))
            y_bot_rail = rib_y

        for p, bx0, by0, pw, ph in row:
            dx = x_cursor - bx0
            dy = (y_cursor - ph - (rh - ph) * 0.5) - by0
            cp = _shp_translate(p.poly, xoff=dx, yoff=dy)
            p.card_xy = (dx, dy)
            p.card_poly = cp
            part_polys.append(cp)
            if p.detail is not None:
                cd = _shp_translate(p.detail, xoff=dx, yoff=dy).intersection(cp).buffer(0)
                p.card_detail = cd
                if not cd.is_empty:
                    det_polys.append(cd)

            # Snap-out sprue gates: top & bottom vertical connectors intersecting the part & rails cleanly
            px0, py0, px1, py1 = cp.bounds
            cx = 0.5 * (px0 + px1)
            gate_xs = [cx] if pw < 28.0 else [px0 + pw * 0.28, px1 - pw * 0.28]
            for gx in gate_xs:
                # Top gate: ray from top rail downward into part
                vline = _ShpLineString([(gx, py0 + 0.5), (gx, py1 + gap + 4.0)])
                inter = cp.intersection(vline)
                if not inter.is_empty:
                    iy_top = inter.bounds[3]
                    gate_polys.append(_shp_box(gx - sprue_w * 0.5, iy_top - 0.8, gx + sprue_w * 0.5, y_top_rail + 0.8))
                # Bottom gate: ray from bottom rail upward into part
                vline_b = _ShpLineString([(gx, py0 - gap - 4.0), (gx, py1 - 0.5)])
                inter_b = cp.intersection(vline_b)
                if not inter_b.is_empty:
                    iy_bot = inter_b.bounds[1]
                    gate_polys.append(_shp_box(gx - sprue_w * 0.5, y_bot_rail - 0.8, gx + sprue_w * 0.5, iy_bot + 0.8))

            x_cursor += pw + gap
        y_cursor -= (rh + gap)

    # Raised title text on title plate header
    if show_title and title.strip():
        ty = card_h * 0.5 - frame_w - title_band * 0.5 + 1.0
        tp = _text_poly(title.strip(), max_w=card_w - 14.0, max_h=title_h_mm, style="bold", cx=0.0, cy=ty)
        if tp is not None:
            det_polys.append(tp)

    card_base = _shp_unary_union(part_polys).buffer(0)
    gates_u = _shp_unary_union(gate_polys).difference(card_base).buffer(0) if gate_polys else _ShpPolygon()
    det_u = _shp_unary_union(det_polys).buffer(0) if det_polys else _ShpPolygon()
    return card_base, gates_u, det_u, card_w, card_h


# ---------------------------------------------------------------------------
# 3D Preview Builder (Assembled, Exploded & Flat Card)
# ---------------------------------------------------------------------------
def _transform_part_verts(v: np.ndarray, pose: Tuple[str, float, float, float, float], t: float, explode_vec: Tuple[float, float, float], explode_f: float) -> np.ndarray:
    if len(v) == 0:
        return v
    orient, tx, ty, tz, rz_deg = pose
    out = np.empty_like(v)
    if orient == "flat":
        rad = math.radians(rz_deg)
        c, s = math.cos(rad), math.sin(rad)
        out[:, 0] = v[:, 0] * c - v[:, 1] * s + tx
        out[:, 1] = v[:, 0] * s + v[:, 1] * c + ty
        out[:, 2] = v[:, 2] + tz
    elif orient == "stand_x":
        # local X -> world X, local Y -> world Z, local Z (thickness) -> world Y centered
        out[:, 0] = v[:, 0] + tx
        out[:, 1] = (v[:, 2] - t * 0.5) + ty
        out[:, 2] = v[:, 1] + tz
    else:  # stand_y
        # local X -> world Y, local Y -> world Z, local Z (thickness) -> world X centered
        out[:, 0] = (v[:, 2] - t * 0.5) + tx
        out[:, 1] = v[:, 0] + ty
        out[:, 2] = v[:, 1] + tz
    if explode_f > 1e-4:
        out[:, 0] += explode_vec[0] * explode_f
        out[:, 1] += explode_vec[1] * explode_f
        out[:, 2] += explode_vec[2] * explode_f
    return out


def _pack_preview_3d(part_meshes: List[Tuple[np.ndarray, np.ndarray, str, str]], max_tris: int = 6000) -> Dict[str, Any]:
    v_chunks: List[np.ndarray] = []
    f_chunks: List[np.ndarray] = []
    cols: List[str] = []
    pids: List[str] = []
    total_f = sum(len(f) for _, f, _, _ in part_meshes)
    step = max(1, total_f // max_tris) if total_f > max_tris else 1
    v_off = 0
    for verts, faces, col, pid in part_meshes:
        if len(verts) == 0 or len(faces) == 0:
            continue
        sub = faces[::step]
        v_chunks.append(verts.astype(np.float32))
        f_chunks.append(sub.astype(np.int32) + v_off)
        n_s = len(sub)
        cols.extend([col] * n_s)
        pids.extend([pid] * n_s)
        v_off += len(verts)
    if not v_chunks:
        return {"verts": [], "tris": [], "colors": [], "pids": [], "radius": 80.0}
    va = np.vstack(v_chunks)
    fa = np.vstack(f_chunks)
    ctr = 0.5 * (va.min(axis=0) + va.max(axis=0))
    va = va - ctr
    rad = float(np.max(np.linalg.norm(va, axis=1))) if len(va) else 80.0
    return {
        "verts": np.round(va, 2).ravel().tolist(),
        "tris": fa.ravel().tolist(),
        "colors": cols,
        "pids": pids,
        "radius": round(max(15.0, rad), 2),
    }


# ---------------------------------------------------------------------------
# Printer-Preserving Multi-Part .3MF, Binary STL & Laser/Cricut SVG Exporters
# ---------------------------------------------------------------------------
def pack_3mf_printer_safe(parts: List[Dict[str, Any]], assembly_name: str, notes: str = "") -> bytes:
    """
    Clean OrcaSlicer .3MF: geometry + Metadata/model_settings.config (per-part extruder 1..2)
    WITHOUT Metadata/project_settings.config so the user's active printer & filaments stay 100% intact!
    """
    mat_lines, obj_blocks, comp_lines, ms_parts = [], [], [], []
    for idx, p in enumerate(parts):
        oid = idx + 2
        ext = int(p.get("extruder", idx + 1))
        pname = re.sub(r'[<>"&]', "", str(p.get("name", f"Part_{oid}")))
        phex = _normalize_hex(str(p.get("hex", "#e9dcc3"))).upper()
        mat_lines.append(f'      <base name="{pname}" displaycolor="{phex}FF"/>')
        v_lines = [f'<vertex x="{x:.3f}" y="{y:.3f}" z="{z:.3f}"/>' for x, y, z in p["verts"]]
        t_lines = [f'<triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>' for a, b, c in p["faces"]]
        obj_blocks.append(
            f'    <object id="{oid}" type="model" name="{pname}" pid="1" pindex="{idx}">\n'
            '      <mesh>\n        <vertices>\n' + "\n".join(v_lines) + '\n        </vertices>\n'
            '        <triangles>\n' + "\n".join(t_lines) + '\n        </triangles>\n      </mesh>\n    </object>'
        )
        comp_lines.append(f'        <component objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
        ms_parts.append(
            f'    <part id="{oid}" subtype="normal_part">\n'
            f'      <metadata key="name" value="{pname}"/>\n'
            f'      <metadata key="extruder" value="{ext}"/>\n'
            '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            '    </part>'
        )

    asm_id = len(parts) + 2
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Application">{PLUGIN_NAME} v{PLUGIN_VERSION}</metadata>\n'
        f'  <metadata name="Designer">{PLUGIN_AUTHOR}</metadata>\n'
        '  <resources>\n    <basematerials id="1">\n' + "\n".join(mat_lines) + '\n    </basematerials>\n'
        + "\n".join(obj_blocks)
        + f'\n    <object id="{asm_id}" type="model" name="{assembly_name}">\n      <components>\n'
        + "\n".join(comp_lines)
        + '\n      </components>\n    </object>\n  </resources>\n  <build>\n'
        f'    <item objectid="{asm_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n  </build>\n</model>\n'
    )
    ms_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        f'  <object id="{asm_id}">\n'
        f'    <metadata key="name" value="{assembly_name}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        + "\n".join(ms_parts)
        + '\n  </object>\n  <plate>\n    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{assembly_name}"/>\n'
        f'    <model_instance>\n      <metadata key="object_id" value="{asm_id}"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n'
        '  </plate>\n</config>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '  <Default Extension="config" ContentType="text/xml"/>\n'
        '  <Default Extension="txt" ContentType="text/plain"/>\n</Types>\n'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config", ms_xml)
        if notes:
            zf.writestr("Metadata/assembly_guide.txt", notes)
    return buf.getvalue()


def pack_stl_bytes(verts: np.ndarray, faces: np.ndarray) -> bytes:
    n_tris = int(len(faces))
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.where(lens > 1e-9, normals / np.maximum(lens, 1e-9), 0.0).astype(np.float32)
    dtype = np.dtype([("n", "<f4", (3,)), ("v0", "<f4", (3,)), ("v1", "<f4", (3,)), ("v2", "<f4", (3,)), ("attr", "<u2")])
    arr = np.zeros(n_tris, dtype=dtype)
    arr["n"], arr["v0"], arr["v1"], arr["v2"] = normals, v0, v1, v2
    header = f"{PLUGIN_NAME} v{PLUGIN_VERSION}".encode("ascii")[:80].ljust(80, b"\x00")
    return header + struct.pack("<I", n_tris) + arr.tobytes()


def pack_svg_str(card_poly: Any, det_poly: Any, w_mm: float, h_mm: float, card_hex: str, det_hex: str) -> str:
    def ring_d(coords: Any) -> str:
        pts = [f"{float(c[0]) + w_mm * 0.5:.2f},{h_mm * 0.5 - float(c[1]):.2f}" for c in coords]
        return "M" + "L".join(pts) + "Z" if len(pts) >= 3 else ""

    def geom_paths(g: Any, fill: str) -> str:
        ds = []
        for p in _iter_polys(g):
            d = ring_d(p.exterior.coords)
            for hr in p.interiors:
                d += " " + ring_d(hr.coords)
            if d:
                ds.append(d)
        return f'  <path d="{" ".join(ds)}" fill="{fill}" fill-rule="evenodd" stroke="#0f172a" stroke-width="0.2"/>\n' if ds else ""

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.1f}mm" height="{h_mm:.1f}mm" viewBox="0 0 {w_mm:.1f} {h_mm:.1f}">\n'
        + geom_paths(card_poly, card_hex)
        + geom_paths(det_poly, det_hex)
        + "</svg>\n"
    )


# ---------------------------------------------------------------------------
# Main Studio Engine
# ---------------------------------------------------------------------------
class KitCardEngine:
    def generate_fit_test(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generates a fast 5-slot snap-fit calibration card (0.10 to 0.30 mm) + matching test tab."""
        t0 = time.perf_counter()
        t = float(np.clip(params.get("card_thickness", 2.4), 1.4, 4.0))
        det_h = float(np.clip(params.get("detail_height", 0.8), 0.2, 2.0))
        card_hex = _normalize_hex(str(params.get("card_hex", "#e9dcc3")))
        det_hex = _normalize_hex(str(params.get("det_hex", "#1f6f5c")))

        gaps = [0.10, 0.15, 0.20, 0.25, 0.30]
        w, h = 68.0, 26.0
        gauge = _rounded_rect(-w * 0.5, 2.0, w * 0.5, 2.0 + h, 3.0)
        det_parts = []
        for i, g in enumerate(gaps):
            sx = -24.0 + i * 12.0
            slot_w = t + g
            gauge = gauge.difference(_shp_box(sx - slot_w * 0.5, 1.5, sx + slot_w * 0.5, 14.0)).buffer(0)
            lbl = _text_poly(f"{int(round(g * 100))}", max_w=9.5, max_h=5.2, style="bold", cx=sx, cy=21.5)
            if lbl is not None:
                det_parts.append(lbl)
        # Matching snap-in test tab below gauge
        tab = _rounded_rect(-14.0, -14.0, 14.0, -3.0, 2.0)
        tl = _text_poly(f"T {t:.1f}MM", max_w=24.0, max_h=5.0, style="bold", cx=0.0, cy=-8.5)
        if tl is not None:
            det_parts.append(tl)

        body = _shp_unary_union([gauge, tab]).buffer(0)
        det = _shp_unary_union(det_parts).intersection(body).buffer(0) if det_parts else _ShpPolygon()
        v_body, f_body = _extrude_watertight(body, 0.0, t, simplify_tol=0.02)
        v_det, f_det = _extrude_watertight(det, t - 0.02, t + det_h, simplify_tol=0.02)
        oe = count_open_edges_fast(f_body) + count_open_edges_fast(f_det)
        export_parts = [{"name": "Fit_Test_Card", "verts": v_body, "faces": f_body, "extruder": 1, "hex": card_hex}]
        if len(v_det) > 0:
            export_parts.append({"name": "Fit_Test_Labels", "verts": v_det, "faces": f_det, "extruder": 2, "hex": det_hex})
        threemf = pack_3mf_printer_safe(export_parts, "KitCard_Fit_Test", f"5-Slot Fit Test for {t:.1f}mm thickness (slots: 0.10, 0.15, 0.20, 0.25, 0.30 mm).")
        return {
            "ok": True,
            "download_format": "3mf",
            "filename": f"kit_card_fit_test_{t:.1f}mm.3mf",
            "b64_3mf": base64.b64encode(threemf).decode("ascii"),
            "triangles": int(len(f_body) + len(f_det)),
            "open_edges": int(oe),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    def generate(self, params: Dict[str, Any], for_export: bool = False) -> Dict[str, Any]:
        t0 = time.perf_counter()
        kit_id = str(params.get("kit_id") or "eiffel_tower")
        t = float(np.clip(params.get("card_thickness", 2.4), 1.4, 4.0))
        fit = float(np.clip(params.get("fit_clearance", 0.20), 0.08, 0.40))
        sprue_w = float(np.clip(params.get("sprue_width", 1.2), 0.6, 2.2))
        det_h = float(np.clip(params.get("detail_height", 0.8), 0.2, 2.0))
        scale_f = float(np.clip(params.get("model_scale", 100.0), 65.0, 145.0)) / 100.0
        bed_mm = float(np.clip(params.get("bed_mm", 250.0), 160.0, 350.0))
        card_hex = _normalize_hex(str(params.get("card_hex", "#e9dcc3")))
        det_hex = _normalize_hex(str(params.get("det_hex", "#1f6f5c")))
        show_title = bool(params.get("show_title", True))
        title_h = float(np.clip(params.get("title_height", 7.5), 4.5, 14.0))
        custom_name = str(params.get("custom_name", "")).strip()
        base_ew = float(np.clip(params.get("base_extra_w", 0.0), 0.0, 40.0))
        base_ed = float(np.clip(params.get("base_extra_d", 0.0), 0.0, 30.0))
        view_mode = str(params.get("view_3d_mode", "assembled"))  # assembled | exploded | flat
        explode_f = 1.0 if view_mode == "exploded" else float(np.clip(params.get("explode_amount", 0.0), 0.0, 1.0))

        parts, default_title = _build_kit_parts(kit_id, t, fit, scale_f, custom_name, base_ew, base_ed)
        title_text = str(params.get("title_text") or default_title).strip()

        # Add user-added custom parts (words, 28 shapes, or uploaded images) with
        # model-aware proportionality, non-colliding front/back terrace auto-extension, and safe slot insets!
        sw = t + fit
        tab_w = 6.5 * scale_f
        base_part = parts[0] if (parts and parts[0].pose[0] == "flat") else None
        extra_list = list(params.get("extra_parts") or [])

        if extra_list:
            # Measure existing base & model footprint so extras scale proportionally and never collide with the main kit!
            is_blank = (kit_id == "blank")
            if base_part is not None:
                orig_bx0, orig_by0, orig_bx1, orig_by1 = base_part.poly.bounds
                orig_bw = orig_bx1 - orig_bx0
                orig_bd = orig_by1 - orig_by0
            else:
                orig_bx0, orig_by0, orig_bx1, orig_by1 = -40.0 * scale_f, -20.0 * scale_f, 40.0 * scale_f, 20.0 * scale_f
                orig_bw, orig_bd = 80.0 * scale_f, 40.0 * scale_f

            # Proportional sizing: on existing models, scale words & shapes harmoniously to the base width
            prop_word_max_w = (orig_bw * 0.96) if not is_blank else (110.0 * scale_f)
            prop_word_max_w = max(42.0 * scale_f, min(115.0 * scale_f, prop_word_max_w))
            prop_shape_scale = scale_f * (0.76 if (not is_blank and orig_bw < 65.0 * scale_f) else 0.92 if not is_blank else 1.0)

            front_items: List[Dict[str, Any]] = []
            back_items: List[Dict[str, Any]] = []
            for idx, extra in enumerate(extra_list):
                kind = str(extra.get("kind") or "shape")
                label = str(extra.get("label") or f"Custom {idx + 1}").strip()
                rot90 = bool(extra.get("rotate_90", False))
                make_pair = bool(extra.get("pair", False))
                # On existing models, default ALL extras to the clean front terrace so they never collide with the model!
                default_row = "front" if (kind == "word" or not is_blank) else "back"
                row_pref = str(extra.get("row") or default_row)
                dx_user = float(extra.get("dx", 0.0)) * scale_f
                item_sc = float(np.clip(extra.get("scale", 1.0), 0.55, 1.50))

                item_poly = None
                item_det = None
                item_name = label
                item_tw = tab_w
                double_tab = False
                tab_offset = 0.0

                if kind == "word" and label:
                    raw_pw = max(30.0 * scale_f, len(label) * 7.8 * scale_f + 10.0)
                    pw = min(prop_word_max_w, raw_pw) * item_sc
                    lh = (10.5 if not is_blank else 13.5) * scale_f * item_sc
                    bar_h = (3.2 if not is_blank else 3.8) * scale_f * item_sc
                    tp = _text_poly(label, max_w=pw - 5.0, max_h=lh, style="bold", cx=0.0, cy=bar_h + lh * 0.44)
                    bar = _rounded_rect(-pw * 0.5, 0.0, pw * 0.5, bar_h, 0.9)
                    raw_p = _shp_unary_union([bar, tp.buffer(1.15, quad_segs=4)] if tp else [bar]).buffer(0)
                    if pw >= 44.0 * scale_f:
                        double_tab = True
                        tab_offset = min(pw * 0.28, (pw * 0.5) - 7.0)
                        item_poly = _add_bottom_tabs(raw_p, [-tab_offset, tab_offset], tab_w, t)
                    else:
                        item_poly = _add_bottom_tabs(raw_p, [0.0], tab_w, t)
                    item_det = tp
                    item_name = f"Word: {label}"
                elif kind == "image" and extra.get("img_gray_b64"):
                    th_mm = float(extra.get("height_mm", 20.0 if not is_blank else 24.0)) * prop_shape_scale * item_sc
                    sp = _image_silhouette_poly(
                        str(extra.get("img_gray_b64")),
                        int(extra.get("img_w", 64)),
                        int(extra.get("img_h", 64)),
                        target_h=th_mm,
                        threshold=int(extra.get("threshold", 165)),
                        invert=bool(extra.get("invert", False)),
                    )
                    if sp is not None:
                        item_tw = 6.0 * scale_f
                        item_poly = _add_bottom_tabs(sp, [0.0], item_tw, t)
                        item_name = f"Image: {label or 'Picture'}"
                else:
                    sh = str(extra.get("shape") or "star")
                    sp = _extra_shape_poly(sh, prop_shape_scale * item_sc)
                    item_tw = 5.8 * scale_f
                    item_poly = _add_bottom_tabs(sp, [0.0], item_tw, t)
                    item_name = f"Shape: {sh.replace('_', ' ').title()}"

                if item_poly is None:
                    continue
                ib = item_poly.bounds
                iw = max(12.0 * scale_f, ib[2] - ib[0])
                copies = [("", 0.0)] if not make_pair else [(" L", -iw * 0.58), (" R", iw * 0.58)]
                for sfx, off in copies:
                    rec = {
                        "pid": f"extra_{idx}{sfx.strip()}",
                        "name": f"{item_name}{sfx}",
                        "poly": item_poly,
                        "det": item_det,
                        "w": iw,
                        "tw": item_tw,
                        "double_tab": double_tab,
                        "tab_offset": tab_offset,
                        "rot90": rot90,
                        "dx": dx_user + off,
                    }
                    if row_pref == "front":
                        front_items.append(rec)
                    else:
                        back_items.append(rec)

            # Smart Base Extension:
            # - On Blank Card: symmetrically resize base to wrap both rows cleanly.
            # - On Existing Kits (e.g. Eiffel Tower, Castle, Mosque, etc.): union a clean front/back terrace
            #   onto base_part.poly so existing central slots stay untouched AND extras stand cleanly in front/back!
            if base_part is not None and (front_items or back_items):
                gap_x = 4.5 * scale_f
                req_w_front = sum(r["w"] for r in front_items) + max(0, len(front_items) - 1) * gap_x + 14.0 * scale_f
                req_w_back = sum(r["w"] for r in back_items) + max(0, len(back_items) - 1) * gap_x + 14.0 * scale_f
                req_w = max(req_w_front, req_w_back)

                if is_blank:
                    new_bw = max(orig_bw, min(bed_mm - 26.0, req_w))
                    new_bd = max(orig_bd, 44.0 * scale_f if (front_items and back_items) else orig_bd)
                    base_part.poly = _rounded_rect(-new_bw * 0.5, -new_bd * 0.5, new_bw * 0.5, new_bd * 0.5, 4.5 * scale_f)
                    bx0, by0, bx1, by1 = base_part.poly.bounds
                    front_y = by0 + (by1 - by0) * (0.25 if back_items else 0.50)
                    back_y = by0 + (by1 - by0) * (0.72 if front_items else 0.50)
                else:
                    # Extend front and/or back terrace cleanly outside the existing model's footprint!
                    terrace_d = 12.5 * scale_f
                    terrace_w = max(orig_bw, min(bed_mm - 26.0, req_w))
                    add_polys = [base_part.poly]
                    front_y = orig_by0 - terrace_d * 0.45
                    back_y = orig_by1 + terrace_d * 0.45
                    if front_items:
                        add_polys.append(_rounded_rect(-terrace_w * 0.5, orig_by0 - terrace_d, terrace_w * 0.5, orig_by0 + 6.0, 4.0 * scale_f))
                    if back_items:
                        add_polys.append(_rounded_rect(-terrace_w * 0.5, orig_by1 - 6.0, terrace_w * 0.5, orig_by1 + terrace_d, 4.0 * scale_f))
                    base_part.poly = _shp_unary_union(add_polys).buffer(0)
                    bx0, by0, bx1, by1 = base_part.poly.bounds

                extra_slots: List[Tuple[float, float, float, float]] = []
                for row_name, row_items in (("front", front_items), ("back", back_items)):
                    if not row_items:
                        continue
                    ry = front_y if row_name == "front" else back_y
                    total_w = sum(r["w"] for r in row_items) + max(0, len(row_items) - 1) * gap_x
                    cur_x = -total_w * 0.5
                    for r in row_items:
                        cx_pos = cur_x + r["w"] * 0.5 + r["dx"]
                        safe_margin = (r["tab_offset"] + r["tw"] * 0.5 + 4.0) if (r["double_tab"] and not r["rot90"]) else (r["tw"] * 0.5 + 5.0)
                        cx_pos = max(bx0 + safe_margin, min(bx1 - safe_margin, cx_pos))
                        pose_kind = "stand_y" if r["rot90"] else "stand_x"
                        parts.append(KitPart(
                            r["pid"], r["name"], r["poly"], r["det"],
                            (pose_kind, cx_pos, ry, t, 0.0),
                            (cx_pos * 0.25, ry * 1.15, 16),
                            f"Snap {r['name']} into Base"
                        ))
                        if r["double_tab"] and not r["rot90"]:
                            to = r["tab_offset"]
                            extra_slots.append((cx_pos - to, ry, r["tw"] + fit, sw))
                            extra_slots.append((cx_pos + to, ry, r["tw"] + fit, sw))
                        else:
                            extra_slots.append((cx_pos, ry, sw if r["rot90"] else r["tw"] + fit, r["tw"] + fit if r["rot90"] else sw))
                        cur_x += r["w"] + gap_x
                if extra_slots:
                    base_part.poly = _cut_rect_slots(base_part.poly, extra_slots)

        # Pack all parts into flat 2D sprue card
        card_base, gates_poly, det_poly, card_w, card_h = _pack_kit_card(
            parts, title_text, show_title, title_h, bed_mm, sprue_w
        )
        full_card_2d = _shp_unary_union([card_base, gates_poly]).buffer(0)

        # Extrude flat 2D sprue card (main body at full thickness, break-away sprue gates at thin snap height!)
        gate_h = min(1.0, max(0.6, t * 0.5))
        v_card, f_card = _extrude_watertight(card_base, 0.0, t, simplify_tol=0.03 if for_export else 0.06)
        v_gate, f_gate = _extrude_watertight(gates_poly, 0.0, gate_h, simplify_tol=0.04) if not gates_poly.is_empty else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32))
        v_body, f_body = _merge_vf([(v_card, f_card), (v_gate, f_gate)])
        v_det, f_det = _extrude_watertight(det_poly, t - 0.02, t + det_h, simplify_tol=0.03 if for_export else 0.06) if not det_poly.is_empty else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32))

        # Build 3D preview (Flat Card OR Assembled / Exploded 3D Model!)
        p3d_meshes: List[Tuple[np.ndarray, np.ndarray, str, str]] = []
        if view_mode == "flat":
            p3d_meshes.append((v_body, f_body, card_hex, "card"))
            if len(v_det) > 0:
                p3d_meshes.append((v_det, f_det, det_hex, "details"))
        else:
            for p in parts:
                vp, fp = _extrude_watertight(p.poly, 0.0, t, simplify_tol=0.08)
                vp_t = _transform_part_verts(vp, p.pose, t, p.explode_vec, explode_f)
                p3d_meshes.append((vp_t, fp, card_hex, p.pid))
                if p.detail is not None:
                    vd, fd = _extrude_watertight(p.detail, t - 0.02, t + det_h, simplify_tol=0.08)
                    vd_t = _transform_part_verts(vd, p.pose, t, p.explode_vec, explode_f)
                    p3d_meshes.append((vd_t, fd, det_hex, p.pid))
        p3d = _pack_preview_3d(p3d_meshes, max_tris=6000)

        # 2D Blueprint PNG of the flat sprue card
        card_rgb = _hex_to_rgb(card_hex)
        det_rgb = _hex_to_rgb(det_hex)
        gate_rgb = (min(255, int(card_rgb[0] * 0.78)), min(255, int(card_rgb[1] * 0.78)), min(255, int(card_rgb[2] * 0.78)))
        pad = 6.0
        bp_rgba = _rasterize_blueprint(
            [(gates_poly, gate_rgb), (card_base, card_rgb), (det_poly, det_rgb)],
            (-card_w * 0.5 - pad, -card_h * 0.5 - pad, card_w * 0.5 + pad, card_h * 0.5 + pad),
            out_w=500,
        )

        # Metrics & Assembly Guide
        vol_mm3 = float(card_base.area) * t + float(gates_poly.area) * gate_h + float(det_poly.area) * det_h
        grams_pla = round((vol_mm3 / 1000.0) * 1.24, 1)
        fits_bed = bool(card_w <= bed_mm - 4.0 and card_h <= bed_mm - 4.0)
        steps_list = [{"idx": i + 1, "pid": p.pid, "name": p.name, "text": p.step_text} for i, p in enumerate(parts)]
        guide_txt = (
            f"{PLUGIN_NAME} v{PLUGIN_VERSION} — {title_text}\n"
            f"Card Size: {card_w:.1f} x {card_h:.1f} x {t + det_h:.2f} mm | Thickness: {t:.1f} mm | Fit: {fit:.2f} mm\n"
            f"Print flat with 0 supports. 2-Color swap at Z = {t:.2f} mm (or assign Extruder 1 & 2 in AMS).\n\n"
            "Assembly Steps:\n" + "\n".join(f"  {s['idx']}. {s['text']}" for s in steps_list)
        )

        oe = (count_open_edges_fast(f_body) + count_open_edges_fast(f_det)) if for_export else 0
        res: Dict[str, Any] = {
            "ok": True,
            "blueprint_png": _encode_png_data_url(bp_rgba),
            "preview_3d": p3d,
            "parts": [{"pid": p.pid, "name": p.name, "step": p.step_text} for p in parts],
            "steps": steps_list,
            "meta": {
                "kit_id": kit_id,
                "title": title_text,
                "card_w_mm": round(card_w, 1),
                "card_h_mm": round(card_h, 1),
                "total_z_mm": round(t + det_h, 2),
                "part_count": len(parts),
                "grams_pla": grams_pla,
                "fits_bed": fits_bed,
                "bed_mm": round(bed_mm, 0),
                "swap_z_mm": round(t, 2),
            },
            "guide_text": guide_txt,
            "triangles": int(len(f_body) + len(f_det)),
            "open_edges": int(oe),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "filename": f"kit_card_{kit_id}_{int(round(card_w))}x{int(round(card_h))}mm.3mf",
        }
        if for_export:
            export_parts = [{"name": "Kit_Card_Body", "verts": v_body, "faces": f_body, "extruder": 1, "hex": card_hex}]
            if len(v_det) > 0:
                export_parts.append({"name": "Raised_Details_Title", "verts": v_det, "faces": f_det, "extruder": 2, "hex": det_hex})
            threemf = pack_3mf_printer_safe(export_parts, f"KitCard_{kit_id}", guide_txt)
            v_all, f_all = _merge_vf([(v_body, f_body), (v_det, f_det)])
            stl = pack_stl_bytes(v_all, f_all)
            svg = pack_svg_str(full_card_2d, det_poly, card_w, card_h, card_hex, det_hex).encode("utf-8")
            res["b64_3mf"] = base64.b64encode(threemf).decode("ascii")
            res["b64_stl"] = base64.b64encode(stl).decode("ascii")
            res["b64_svg"] = base64.b64encode(svg).decode("ascii")
        return res


# ---------------------------------------------------------------------------
# Extended 48-Kit Parametric Catalog (8 Categories)
# ---------------------------------------------------------------------------
KIT_CATALOG_48: List[Dict[str, str]] = [
    # 1. Vehicles & Aviation (8)
    {"id": "gp_racer", "name": "Grand Prix Racer", "category": "Vehicles", "desc": "Open-wheel racer, aero wings & 4 rims", "card_hex": "#f97316", "det_hex": "#1e293b"},
    {"id": "biplane", "name": "Vintage Biplane", "category": "Vehicles", "desc": "Twin wings, roundels & display stand", "card_hex": "#1d4ed8", "det_hex": "#fef3c7"},
    {"id": "truck", "name": "Cargo Truck", "category": "Vehicles", "desc": "Cab, cargo box, stripe & 4 wheels", "card_hex": "#ca8a04", "det_hex": "#1e293b"},
    {"id": "pickup", "name": "Classic Pickup", "category": "Vehicles", "desc": "Retro pickup with open bed & big wheels", "card_hex": "#0f766e", "det_hex": "#fde68a"},
    {"id": "train", "name": "Steam Locomotive", "category": "Vehicles", "desc": "Smokestack, boiler, cab & 6 drive wheels", "card_hex": "#1e293b", "det_hex": "#eab308"},
    {"id": "helicopter", "name": "Rescue Helicopter", "category": "Vehicles", "desc": "4-blade rotor, skids & cockpit windows", "card_hex": "#0284c7", "det_hex": "#fde047"},
    {"id": "buggy", "name": "Off-Road Buggy", "category": "Vehicles", "desc": "Roll-cage chassis & oversized tread wheels", "card_hex": "#ea580c", "det_hex": "#1e293b"},
    {"id": "city_bus", "name": "City Tour Bus", "category": "Vehicles", "desc": "Double-deck bus with panoramic windows", "card_hex": "#e11d48", "det_hex": "#f8fafc"},

    # 2. Space & Sci-Fi (6)
    {"id": "rocket", "name": "Space Rocket", "category": "Space", "desc": "Cross-fin rocket & circular launchpad", "card_hex": "#e2e8f0", "det_hex": "#ef4444"},
    {"id": "shuttle", "name": "Space Shuttle", "category": "Space", "desc": "Delta-wing orbiter on angled flight stand", "card_hex": "#f1f5f9", "det_hex": "#0f172a"},
    {"id": "lunar_rover", "name": "Lunar Rover", "category": "Space", "desc": "Moon buggy with solar array & dish antenna", "card_hex": "#cbd5e1", "det_hex": "#f59e0b"},
    {"id": "starfighter", "name": "Starfighter Jet", "category": "Space", "desc": "Twin-wing sci-fi fighter on display stand", "card_hex": "#334155", "det_hex": "#38bdf8"},
    {"id": "ufo", "name": "Classic UFO", "category": "Space", "desc": "Flying saucer dome hovering on tractor beam", "card_hex": "#64748b", "det_hex": "#22c55e"},
    {"id": "mech_bot", "name": "Retro Mech Bot", "category": "Space", "desc": "Standing robot with chest core & visor", "card_hex": "#475569", "det_hex": "#f97316"},

    # 3. Ships & Sea (5)
    {"id": "sailboat", "name": "Regatta Sailboat", "category": "Ships", "desc": "Mainsail, jib & slotted hull base", "card_hex": "#0d9488", "det_hex": "#f8fafc"},
    {"id": "viking_ship", "name": "Viking Longship", "category": "Ships", "desc": "Dragon prow, striped sail & round shields", "card_hex": "#92400e", "det_hex": "#fef3c7"},
    {"id": "submarine", "name": "Deep Submarine", "category": "Ships", "desc": "Conning tower, periscope & dive planes", "card_hex": "#eab308", "det_hex": "#1e293b"},
    {"id": "pirate_ship", "name": "Pirate Galleon", "category": "Ships", "desc": "Twin-mast galleon with billowing sails", "card_hex": "#78350f", "det_hex": "#f8fafc"},
    {"id": "tugboat", "name": "Harbor Tugboat", "category": "Ships", "desc": "Chunky hull, wheelhouse & funnel stack", "card_hex": "#b91c1c", "det_hex": "#f8fafc"},

    # 4. World Landmarks (8)
    {"id": "greek_temple", "name": "Parthenon Temple", "category": "Landmarks", "desc": "Doric columns, pediment roof & stepped plaza", "card_hex": "#e2e8f0", "det_hex": "#b45309"},
    {"id": "castle", "name": "Medieval Castle", "category": "Landmarks", "desc": "Battlement walls, gatehouse & keep towers", "card_hex": "#cbd5e1", "det_hex": "#475569"},
    {"id": "lighthouse", "name": "Coastal Lighthouse", "category": "Landmarks", "desc": "Striped beacon tower on rocky base", "card_hex": "#f8fafc", "det_hex": "#dc2626"},
    {"id": "eiffel_tower", "name": "Eiffel Tower", "category": "Landmarks", "desc": "Interlocking lattice arch tower on plaza", "card_hex": "#d6c3a5", "det_hex": "#5c4033"},
    {"id": "pagoda", "name": "Japanese Pagoda", "category": "Landmarks", "desc": "3-tier curved eaves interlocking pagoda", "card_hex": "#991b1b", "det_hex": "#fbbf24"},
    {"id": "torii_gate", "name": "Torii Shrine Gate", "category": "Landmarks", "desc": "Sacred vermilion gate & stone lanterns", "card_hex": "#dc2626", "det_hex": "#1e293b"},
    {"id": "windmill", "name": "Dutch Windmill", "category": "Landmarks", "desc": "Tapered mill tower & spinning cross-sails", "card_hex": "#e7d8c9", "det_hex": "#1d4ed8"},
    {"id": "cabin", "name": "Alpine A-Frame", "category": "Landmarks", "desc": "Cozy mountain cabin with chimney & pine", "card_hex": "#b45309", "det_hex": "#ecfccb"},

    # 5. Dinos & Animals (7)
    {"id": "dino_trex", "name": "T-Rex Dinosaur", "category": "Animals", "desc": "Standing T-Rex with interlocking ribs", "card_hex": "#4d7c0f", "det_hex": "#eab308"},
    {"id": "triceratops", "name": "Triceratops", "category": "Animals", "desc": "Armored frill, 3 horns & sturdy legs", "card_hex": "#047857", "det_hex": "#fde047"},
    {"id": "stegosaurus", "name": "Stegosaurus", "category": "Animals", "desc": "Spiked back plates & twin leg arches", "card_hex": "#15803d", "det_hex": "#fb923c"},
    {"id": "pterodactyl", "name": "Pterodactyl", "category": "Animals", "desc": "Wide soaring wings on display pedestal", "card_hex": "#7c3aed", "det_hex": "#fde047"},
    {"id": "elephant", "name": "Savanna Elephant", "category": "Animals", "desc": "Wide ears, curved trunk & tusk details", "card_hex": "#94a3b8", "det_hex": "#f8fafc"},
    {"id": "deer_stag", "name": "Geometric Stag", "category": "Animals", "desc": "Minimalist standing deer with antlers", "card_hex": "#a16207", "det_hex": "#fef3c7"},
    {"id": "cat_figure", "name": "Sitting Cat", "category": "Animals", "desc": "Cute desk kitty with raised whiskers & tail", "card_hex": "#1e293b", "det_hex": "#f472b6"},

    # 6. Desk Gadgets & Useful Tools (6)
    {"id": "phone_stand", "name": "Phone Stand", "category": "Desk Gadgets", "desc": "Angled smartphone dock with cable pass-through", "card_hex": "#1e293b", "det_hex": "#38bdf8"},
    {"id": "watch_stand", "name": "Watch & Earbud Dock", "category": "Desk Gadgets", "desc": "Minimalist bedside stand for watch or buds", "card_hex": "#334155", "det_hex": "#14b8a6"},
    {"id": "card_holder", "name": "Business Card Holder", "category": "Desk Gadgets", "desc": "Slotted desk display for business cards", "card_hex": "#0f172a", "det_hex": "#f59e0b"},
    {"id": "pen_caddy", "name": "Pen & Desk Caddy", "category": "Desk Gadgets", "desc": "Snap-together 4-wall desk cup for pens", "card_hex": "#0f766e", "det_hex": "#fef3c7"},
    {"id": "tablet_easel", "name": "Tablet / Book Easel", "category": "Desk Gadgets", "desc": "Wide A-frame stand for tablets & recipes", "card_hex": "#475569", "det_hex": "#fb923c"},
    {"id": "spinning_top", "name": "Pocket Spinning Top", "category": "Desk Gadgets", "desc": "Balanced cross-fin desk fidget spinner top", "card_hex": "#7c3aed", "det_hex": "#38bdf8"},

    # 7. Gifts, Holidays & Name Stands (7)
    {"id": "maker_stand", "name": "3D Maker Stand", "category": "Gifts & Stands", "desc": "Custom name with gear wheel & nozzle icon", "card_hex": "#0f766e", "det_hex": "#f97316"},
    {"id": "music_stand", "name": "Music & Vinyl Stand", "category": "Gifts & Stands", "desc": "Custom name with vinyl record & music note", "card_hex": "#4c1d95", "det_hex": "#f59e0b"},
    {"id": "desk_stand", "name": "Desk Nameplate", "category": "Gifts & Stands", "desc": "Standing 3D name with twin stars", "card_hex": "#2b2d42", "det_hex": "#ef233c"},
    {"id": "xmas_tree", "name": "Christmas Tree", "category": "Gifts & Stands", "desc": "Cross-slot pine tree with ornaments & star", "card_hex": "#15803d", "det_hex": "#facc15"},
    {"id": "love_stand", "name": "Love Heart Stand", "category": "Gifts & Stands", "desc": "Double 3D hearts on custom message base", "card_hex": "#e11d48", "det_hex": "#ffe4e6"},
    {"id": "haunted_house", "name": "Haunted House", "category": "Gifts & Stands", "desc": "Spooky gable mansion, crescent moon & bat", "card_hex": "#312e81", "det_hex": "#f97316"},
    {"id": "trophy_cup", "name": "Champion Trophy", "category": "Gifts & Stands", "desc": "Interlocking winner cup on pedestal base", "card_hex": "#eab308", "det_hex": "#1e293b"},

    # 8. Blank Starter (1)
    {"id": "blank", "name": "Blank Starter Card", "category": "Blank", "desc": "Clean slotted base to build your own kit", "card_hex": "#e2e8f0", "det_hex": "#0f766e"},
]


def build_extra_35_kits(
    kit_id: str,
    t: float,
    fit: float,
    scale_f: float,
    custom_name: str,
    base_ew: float,
    base_ed: float,
    KitPart: Any,
    helpers: Dict[str, Callable[..., Any]],
) -> Optional[Tuple[List[Any], str]]:
    """Builds the 35 brand-new parametric kits (beyond the original 13)."""
    s = scale_f
    sw = t + fit
    _rounded_rect = helpers["rounded_rect"]
    _add_bottom_tabs = helpers["add_bottom_tabs"]
    _cut_rect_slots = helpers["cut_rect_slots"]
    _cut_cross_slot = helpers["cut_cross_slot"]
    _text_poly = helpers["text_poly"]
    _star_poly = helpers["star_poly"]
    _heart_poly = helpers["heart_poly"]
    _crescent_poly = helpers["crescent_poly"]
    _tree_poly = helpers["tree_poly"]
    _arch_poly = helpers["arch_poly"]
    _crown_poly = helpers["crown_poly"]

    parts: List[Any] = []

    def _cross_model(
        name_a: str,
        name_b: str,
        poly_a: Any,
        det_a: Any,
        poly_b: Any,
        det_b: Any,
        mid_y: float,
        top_y: float,
        base_r: float = 0.0,
        base_rect: Optional[Tuple[float, float]] = None,
        title: str = "",
        extra_parts: Optional[List[Any]] = None,
    ) -> Tuple[List[Any], str]:
        pa = _cut_cross_slot(poly_a, 0.0, mid_y, top_y + 2.0, sw)
        pb = _cut_cross_slot(poly_b, 0.0, -1.0, mid_y, sw)
        tw = max(6.0 * s, min(14.0 * s, (poly_a.bounds[2] - poly_a.bounds[0]) * 0.28))
        if base_r > 0 or base_rect is not None:
            pa = _add_bottom_tabs(pa, [0.0], tw, t)
            pb = _add_bottom_tabs(pb, [0.0], tw, t)
            if base_rect is not None:
                bw, bd = base_rect[0] + base_ew, base_rect[1] + base_ed
                bp = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0)
            else:
                r = base_r + 0.5 * max(base_ew, base_ed)
                bp = _ShpPoint(0.0, 0.0).buffer(r, quad_segs=28)
            bp = _cut_rect_slots(bp, [(0.0, 0.0, tw + fit, sw), (0.0, 0.0, sw, tw + fit)])
            parts.append(KitPart("base", "Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Base flat"))
            z0 = t
        else:
            z0 = 0.0
        parts.append(KitPart("part_a", name_a, pa, det_a.intersection(pa).buffer(0) if det_a else None, ("stand_x", 0, 0, z0, 0), (0, -18, 12), f"Stand {name_a} upright"))
        parts.append(KitPart("part_b", name_b, pb, det_b.intersection(pb).buffer(0) if det_b else None, ("stand_y", 0, 0, z0, 0), (0, 18, 22), f"Slide {name_b} across {name_a}"))
        if extra_parts:
            parts.extend(extra_parts)
        return parts, title

    def _stand_on_pedestal(
        body_poly: Any,
        body_det: Any,
        body_name: str,
        wings_or_ribs: List[Tuple[str, str, Any, Any, float, float, str]],
        ped_w: float,
        ped_h: float,
        base_w: float,
        base_d: float,
        title: str,
    ) -> Tuple[List[Any], str]:
        """Generic iconic profile-on-pedestal + cross-slotted wings/ribs assembly."""
        bw, bd = base_w + base_ew, base_d + base_ed
        bp = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0)
        bp = _cut_rect_slots(bp, [(0.0, 0.0, ped_w * 0.55 + fit, sw)])
        parts.append(KitPart("base", "Display Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Display Base flat"))
        ped = _ShpPolygon([(-ped_w * 0.5, 0), (ped_w * 0.5, 0), (ped_w * 0.25, ped_h), (-ped_w * 0.25, ped_h)]).buffer(0)
        ped = _add_bottom_tabs(ped, [0.0], ped_w * 0.55, t)
        ped = _cut_cross_slot(ped, 0.0, ped_h * 0.55, ped_h + 1.0, sw)
        parts.append(KitPart("stand", "Flight Stand", ped, None, ("stand_x", 0, 0, t, 0), (0, 0, 6), "Snap Flight Stand into Base"))
        bpoly = _cut_cross_slot(body_poly, 0.0, -1.0, 5.0 * s, sw)
        for pid, nm, wp, wdet, rx, ry, stxt in wings_or_ribs:
            bpoly = _cut_cross_slot(bpoly, rx, ry - sw * 0.6, ry + sw * 0.6, sw * 2.2) if False else bpoly
            parts.append(KitPart(pid, nm, wp, wdet, ("flat", rx, 0, t + ped_h + ry, 0), (rx * 0.4, 18, 22), stxt))
        parts.insert(2, KitPart("body", body_name, bpoly, body_det.intersection(bpoly).buffer(0) if body_det else None, ("stand_x", 0, 0, t + ped_h * 0.6, 0), (0, -14, 18), f"Slot {body_name} onto Stand"))
        return parts, title

    def _quad_animal(
        body_poly: Any,
        body_det: Any,
        leg_xs: List[float],
        leg_w: float,
        leg_h: float,
        title: str,
        leg_name: str = "Leg Arch",
        extra_cross: Optional[List[Tuple[str, str, Any, Any, float, float]]] = None,
    ) -> Tuple[List[Any], str]:
        """4-legged snap-together animal / dinosaur standing on slotted base."""
        b = body_poly
        for lx in leg_xs:
            b = _cut_cross_slot(b, lx, -1.0, leg_h * 0.55, sw)
        if extra_cross:
            for _, _, _, _, cx, cy in extra_cross:
                b = _cut_cross_slot(b, cx, cy, b.bounds[3] + 2.0, sw)
        bw = max(62.0 * s, (b.bounds[2] - b.bounds[0]) * 0.9) + base_ew
        bd = max(32.0 * s, leg_w + 14.0 * s) + base_ed
        bp = _rounded_rect(-bw * 0.5, -bd * 0.5, bw * 0.5, bd * 0.5, 4.0)
        b_slots = []
        for lx in leg_xs:
            b_slots.append((lx, -leg_w * 0.34, sw, 5.5 * s + fit))
            b_slots.append((lx, leg_w * 0.34, sw, 5.5 * s + fit))
        bp = _cut_rect_slots(bp, b_slots)
        parts.append(KitPart("base", "Habitat Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Base flat"))
        parts.append(KitPart("body", "Main Body", b, body_det.intersection(b).buffer(0) if body_det else None, ("stand_x", 0, 0, t + leg_h * 0.38, 0), (0, 0, 22), f"Hold {title} Body upright"))
        for idx, lx in enumerate(leg_xs):
            arch = _rounded_rect(-leg_w * 0.5, 0, leg_w * 0.5, leg_h, 2.2)
            arch = arch.difference(_rounded_rect(-leg_w * 0.22, -1.0, leg_w * 0.22, leg_h * 0.58, 1.5)).buffer(0)
            arch = _add_bottom_tabs(arch, [-leg_w * 0.34, leg_w * 0.34], 5.5 * s, t)
            arch = _cut_cross_slot(arch, 0.0, leg_h * 0.52, leg_h + 1.0, sw)
            parts.append(KitPart(f"leg_{idx+1}", f"{leg_name} {idx+1}", arch, None, ("stand_y", lx, 0, t, 0), (lx * 0.6, 16, 8), f"Snap {leg_name} {idx+1} into Base & Body"))
        if extra_cross:
            for pid, nm, ep, edet, cx, cy in extra_cross:
                ep_c = _cut_cross_slot(ep, 0.0, -1.0, (ep.bounds[3] - ep.bounds[1]) * 0.45, sw)
                parts.append(KitPart(pid, nm, ep_c, edet.intersection(ep_c).buffer(0) if edet else None, ("stand_y", cx, 0, t + leg_h * 0.38 + cy, 0), (cx * 0.5, -18, 26), f"Slide {nm} across Body"))
        return parts, title

    def _vehicle_4w(
        side_poly: Any,
        side_det: Any,
        chassis_w: float,
        chassis_d: float,
        wheel_r: float,
        wheel_xs: List[float],
        title: str,
        roof_poly: Optional[Any] = None,
        roof_z: float = 0.0,
    ) -> Tuple[List[Any], str]:
        """Sturdy 3D 4-or-6-wheel vehicle with flat chassis, twin side profiles, and detailed wheels."""
        cw, cd = chassis_w + base_ew, chassis_d + base_ed
        ch = _rounded_rect(-cw * 0.5, -cd * 0.5, cw * 0.5, cd * 0.5, 3.0)
        ch_slots = [(0.0, -cd * 0.28, 16.0 * s + fit, sw), (0.0, cd * 0.28, 16.0 * s + fit, sw)]
        for wx in wheel_xs:
            ch_slots.append((wx, -cd * 0.45, 7.0 * s + fit, sw))
            ch_slots.append((wx, cd * 0.45, 7.0 * s + fit, sw))
        ch = _cut_rect_slots(ch, ch_slots)
        parts.append(KitPart("chassis", "Chassis", ch, None, ("flat", 0, 0, wheel_r * 0.45, 0), (0, 0, -14), "Start with flat Chassis"))
        side_tab = _add_bottom_tabs(side_poly, [0.0], 16.0 * s, t)
        sdet = side_det.intersection(side_tab).buffer(0) if side_det else None
        parts.append(KitPart("side_l", "Left Side", side_tab, sdet, ("stand_x", 0, -cd * 0.28, wheel_r * 0.45 + t, 0), (0, -20, 10), "Snap Left Side into Chassis"))
        parts.append(KitPart("side_r", "Right Side", side_tab, sdet, ("stand_x", 0, cd * 0.28, wheel_r * 0.45 + t, 0), (0, 20, 10), "Snap Right Side into Chassis"))
        w_body = _ShpPoint(0, wheel_r).buffer(wheel_r, quad_segs=24)
        w_body = _cut_cross_slot(w_body, 0.0, wheel_r * 0.45, wheel_r * 0.45 + sw, 7.0 * s)
        w_det = _ShpPoint(0, wheel_r).buffer(wheel_r * 0.52, quad_segs=18).difference(_ShpPoint(0, wheel_r).buffer(wheel_r * 0.22, quad_segs=12)).buffer(0)
        for i, wx in enumerate(wheel_xs):
            for side_i, wy in enumerate([-cd * 0.48, cd * 0.48]):
                parts.append(KitPart(f"wh_{i}_{side_i}", f"Wheel {i*2+side_i+1}", w_body, w_det, ("stand_x", wx, wy, 0, 0), (wx * 0.4, wy * 1.4, -6), f"Snap Wheel {i*2+side_i+1} onto axle"))
        if roof_poly is not None:
            parts.append(KitPart("roof", "Roof Panel", roof_poly, None, ("flat", 0, 0, wheel_r * 0.45 + t + roof_z, 0), (0, 0, 28), "Place Roof Panel on top"))
        return parts, title

    # ========================= 1. VEHICLES =========================
    if kit_id == "pickup":
        body = _ShpPolygon([
            (-36*s, 0), (36*s, 0), (36*s, 11*s), (18*s, 13*s),
            (10*s, 23*s), (-6*s, 23*s), (-9*s, 12*s), (-36*s, 12*s)
        ]).buffer(0)
        win = _ShpPolygon([(15*s, 13.5*s), (9*s, 21*s), (-4*s, 21*s), (-6*s, 13.5*s)]).buffer(0)
        stripe = _shp_box(-33*s, 5.5*s, 33*s, 8.0*s)
        det = _shp_unary_union([win, stripe]).buffer(0)
        return _vehicle_4w(body, det, 74*s, 30*s, 9.5*s, [-22*s, 22*s], "PICKUP")

    if kit_id == "train":
        body = _shp_unary_union([
            _shp_box(-38*s, 0, 36*s, 14*s),
            _shp_box(-36*s, 14*s, -12*s, 28*s),  # cab
            _shp_box(-12*s, 14*s, 30*s, 23*s),   # boiler
            _ShpPolygon([(18*s, 23*s), (25*s, 23*s), (27*s, 33*s), (16*s, 33*s)]),  # smokestack
            _ShpPolygon([(34*s, 0), (42*s, 0), (36*s, 10*s), (34*s, 10*s)]),  # cowcatcher
        ]).buffer(0)
        det = _shp_unary_union([
            _rounded_rect(-32*s, 17*s, -16*s, 25*s, 1.2),
            _shp_box(-8*s, 16*s, 26*s, 20*s),
            _ShpPoint(4*s, 24*s).buffer(3.5*s, quad_segs=14),
        ]).buffer(0)
        return _vehicle_4w(body, det, 78*s, 28*s, 8.0*s, [-24*s, 0.0, 24*s], "STEAM TRAIN")

    if kit_id == "helicopter":
        fus = _shp_unary_union([
            _ShpPolygon([(-38*s, 14*s), (-8*s, 12*s), (-4*s, 22*s), (16*s, 22*s), (28*s, 12*s), (26*s, 4*s), (-8*s, 4*s), (-38*s, 11*s)]),
            _ShpPolygon([(-38*s, 12*s), (-33*s, 12*s), (-36*s, 24*s), (-41*s, 24*s)]),
            _shp_box(2*s, 21*s, 8*s, 27*s),
        ]).buffer(0)
        fus = _cut_cross_slot(fus, 5*s, 23*s, 28*s, sw)
        fdet = _shp_unary_union([
            _ShpPolygon([(8*s, 19*s), (16*s, 19*s), (24*s, 11*s), (8*s, 11*s)]),
            _shp_box(-4*s, 8*s, 5*s, 17*s),
        ]).buffer(0)
        rotor = _shp_unary_union([
            _rounded_rect(-34*s, -3.5*s, 34*s, 3.5*s, 2.0),
            _rounded_rect(-3.5*s, -34*s, 3.5*s, 34*s, 2.0),
        ]).buffer(0)
        rotor = _cut_rect_slots(rotor, [(0, 0, 5.5*s + fit, sw)])
        skid = _shp_unary_union([
            _rounded_rect(-22*s, 0, 24*s, 3.2*s, 1.0),
            _shp_box(-10*s, 2*s, -6*s, 10*s),
            _shp_box(10*s, 2*s, 14*s, 10*s),
        ]).buffer(0)
        bw, bd = 68*s + base_ew, 36*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        bp = _cut_rect_slots(bp, [(0, -10*s, 18*s+fit, sw), (0, 10*s, 18*s+fit, sw)])
        skid_t = _add_bottom_tabs(skid, [0.0], 18*s, t)
        parts.append(KitPart("base", "Helipad Base", bp, _text_poly("H", 16*s, 16*s, "bold", 0, 0), ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Helipad Base flat"))
        parts.append(KitPart("skid_l", "Left Skid", skid_t, None, ("stand_x", 0, -10*s, t, 0), (0, -18, 6), "Snap Left Skid into Base"))
        parts.append(KitPart("skid_r", "Right Skid", skid_t, None, ("stand_x", 0, 10*s, t, 0), (0, 18, 6), "Snap Right Skid into Base"))
        parts.append(KitPart("fuselage", "Fuselage", fus, fdet.intersection(fus).buffer(0), ("stand_x", 0, 0, t + 8*s, 0), (0, 0, 18), "Mount Fuselage onto Skids"))
        parts.append(KitPart("rotor", "Main Rotor", rotor, _ShpPoint(0, 0).buffer(5*s, quad_segs=16), ("flat", 5*s, 0, t + 34*s, 0), (0, 0, 32), "Snap Main Rotor onto mast"))
        return parts, "HELICOPTER"

    if kit_id == "buggy":
        body = _ShpPolygon([
            (-32*s, 2*s), (34*s, 2*s), (30*s, 11*s), (14*s, 13*s),
            (6*s, 25*s), (-14*s, 25*s), (-24*s, 14*s), (-32*s, 12*s)
        ]).buffer(0)
        cab_hole = _ShpPolygon([(10*s, 14*s), (4*s, 22*s), (-11*s, 22*s), (-18*s, 14*s)]).buffer(0)
        body = body.difference(cab_hole).buffer(0)
        det = _shp_box(-26*s, 5*s, 26*s, 9*s)
        return _vehicle_4w(body, det, 68*s, 32*s, 12.0*s, [-21*s, 21*s], "OFF-ROAD BUGGY")

    if kit_id == "city_bus":
        body = _rounded_rect(-38*s, 0, 38*s, 32*s, 4.0)
        wins = [_rounded_rect((-32 + i*13)*s, 18*s, (-22 + i*13)*s, 28*s, 1.2) for i in range(5)]
        wins += [_rounded_rect((-32 + i*13)*s, 6*s, (-22 + i*13)*s, 14*s, 1.2) for i in range(5)]
        det = _shp_unary_union(wins).buffer(0)
        roof = _rounded_rect(-36*s, -13*s, 36*s, 13*s, 3.0)
        return _vehicle_4w(body, det, 78*s, 28*s, 7.5*s, [-22*s, 22*s], "CITY BUS", roof_poly=roof, roof_z=32*s)

    # ========================= 2. SPACE & SCI-FI =========================
    if kit_id == "shuttle":
        body = _ShpPolygon([
            (-34*s, 4*s), (22*s, 4*s), (36*s, 10*s), (24*s, 17*s),
            (-18*s, 17*s), (-32*s, 32*s), (-38*s, 32*s), (-34*s, 16*s)
        ]).buffer(0)
        bdet = _shp_unary_union([
            _shp_box(-16*s, 7*s, 14*s, 14*s),
            _ShpPolygon([(20*s, 11*s), (28*s, 11*s), (24*s, 15*s), (19*s, 15*s)]),
        ]).buffer(0)
        wing = _ShpPolygon([(-30*s, -30*s), (8*s, -8*s), (26*s, 0), (8*s, 8*s), (-30*s, 30*s), (-30*s, -30*s)]).buffer(0)
        wdet = _shp_unary_union([_shp_box(-26*s, -22*s, -18*s, 22*s)]).buffer(0)
        return _stand_on_pedestal(body, bdet, "Shuttle Orbiter", [("wings", "Delta Wings", wing, wdet, 0, 6*s, "Slide Delta Wings through Orbiter")], 22*s, 18*s, 42*s, 34*s, "SPACE SHUTTLE")

    if kit_id == "lunar_rover":
        body = _shp_unary_union([
            _rounded_rect(-28*s, 0, 28*s, 10*s, 2.0),
            _shp_box(-18*s, 10*s, -4*s, 19*s),  # seat / battery
            _shp_box(12*s, 10*s, 16*s, 24*s),   # antenna mast
            _ShpPoint(14*s, 26*s).buffer(6.5*s, quad_segs=18).difference(_shp_box(14*s, 18*s, 24*s, 34*s)),
        ]).buffer(0)
        det = _shp_unary_union([_shp_box(-16*s, 12*s, -6*s, 17*s), _shp_box(-24*s, 3*s, 24*s, 7*s)]).buffer(0)
        solar = _rounded_rect(-22*s, -14*s, 22*s, 14*s, 2.0)
        return _vehicle_4w(body, det, 60*s, 30*s, 9.0*s, [-18*s, 18*s], "LUNAR ROVER", roof_poly=solar, roof_z=19*s)

    if kit_id == "starfighter":
        fus = _ShpPolygon([
            (-32*s, 5*s), (38*s, 8*s), (38*s, 12*s), (10*s, 17*s),
            (-16*s, 17*s), (-26*s, 24*s), (-32*s, 24*s)
        ]).buffer(0)
        fdet = _ShpPolygon([(4*s, 12*s), (16*s, 12*s), (10*s, 16*s), (-2*s, 16*s)]).buffer(0)
        wing = _ShpPolygon([(-24*s, -34*s), (4*s, -12*s), (10*s, 0), (4*s, 12*s), (-24*s, 34*s), (-28*s, 30*s), (-18*s, 0), (-28*s, -30*s)]).buffer(0)
        wdet = _shp_unary_union([_shp_box(-22*s, -26*s, -14*s, -16*s), _shp_box(-22*s, 16*s, -14*s, 26*s)]).buffer(0)
        return _stand_on_pedestal(fus, fdet, "Starfighter", [("wings", "Sweep Wings", wing, wdet, -4*s, 8*s, "Slide Sweep Wings into Fuselage")], 20*s, 18*s, 40*s, 34*s, "STARFIGHTER")

    if kit_id == "ufo":
        saucer = _shp_unary_union([
            _ShpPolygon([(-34*s, 24*s), (34*s, 24*s), (24*s, 32*s), (-24*s, 32*s)]),
            _ShpPoint(0, 31*s).buffer(14*s, quad_segs=22).intersection(_shp_box(-20*s, 30*s, 20*s, 48*s)),
            _ShpPolygon([(-10*s, 0), (10*s, 0), (16*s, 24*s), (-16*s, 24*s)]),  # tractor beam stand
        ]).buffer(0)
        sdet = _shp_unary_union([
            _ShpPoint(-20*s, 28*s).buffer(2.4*s, quad_segs=12),
            _ShpPoint(0, 28*s).buffer(2.4*s, quad_segs=12),
            _ShpPoint(20*s, 28*s).buffer(2.4*s, quad_segs=12),
            _ShpPoint(0, 37*s).buffer(6.5*s, quad_segs=16),
        ]).buffer(0)
        return _cross_model("Saucer A", "Saucer B", saucer, sdet, saucer, sdet, 24*s, 46*s, base_r=22*s, title="UFO SAUCER")

    if kit_id == "mech_bot":
        torso = _shp_unary_union([
            _rounded_rect(-18*s, 22*s, 18*s, 48*s, 3.0),  # chest
            _rounded_rect(-11*s, 48*s, 11*s, 62*s, 3.0),  # head
            _shp_box(-14*s, 0, -5*s, 24*s),               # left leg
            _shp_box(5*s, 0, 14*s, 24*s),                 # right leg
            _rounded_rect(-27*s, 24*s, -18*s, 46*s, 2.0), # L arm
            _rounded_rect(18*s, 24*s, 27*s, 46*s, 2.0),   # R arm
        ]).buffer(0)
        tdet = _shp_unary_union([
            _rounded_rect(-8*s, 53*s, 8*s, 58*s, 1.2),  # visor
            _ShpPoint(0, 36*s).buffer(5.5*s, quad_segs=16),  # arc core
        ]).buffer(0)
        back = _shp_unary_union([
            _rounded_rect(-12*s, 20*s, 12*s, 50*s, 2.5),
            _shp_box(-6*s, 0, 6*s, 24*s),
        ]).buffer(0)
        return _cross_model("Mech Body", "Jetpack Spine", torso, tdet, back, None, 28*s, 63*s, base_rect=(46*s, 32*s), title="MECH BOT")

    # ========================= 3. SHIPS & SEA =========================
    if kit_id == "viking_ship":
        hull = _ShpPolygon([
            (-40*s, 18*s), (-36*s, 4*s), (-20*s, 0), (20*s, 0), (36*s, 4*s), (42*s, 22*s),
            (37*s, 26*s), (32*s, 18*s), (28*s, 12*s), (-28*s, 12*s), (-35*s, 20*s)
        ]).buffer(0)
        hull = _shp_unary_union([hull, _shp_box(-2.2*s, 10*s, 2.2*s, 44*s)]).buffer(0)
        shields = _shp_unary_union([_ShpPoint((-18 + i*9)*s, 7*s).buffer(3.6*s, quad_segs=14) for i in range(5)]).buffer(0)
        sail = _rounded_rect(-18*s, 18*s, 18*s, 40*s, 2.0)
        stripes = _shp_unary_union([_shp_box((-14 + i*9)*s, 19*s, (-10 + i*9)*s, 39*s) for i in range(4)]).buffer(0)
        return _cross_model("Dragon Hull", "Viking Sail", hull, shields, sail, stripes, 26*s, 45*s, base_rect=(66*s, 28*s), title="VIKING SHIP")

    if kit_id == "submarine":
        hull = _shp_unary_union([
            _rounded_rect(-38*s, 6*s, 34*s, 22*s, 8.0),
            _rounded_rect(-8*s, 20*s, 10*s, 34*s, 2.5),  # tower
            _shp_box(-1*s, 33*s, 3*s, 41*s),              # periscope
            _shp_box(1*s, 38*s, 7*s, 41*s),
            _ShpPolygon([(-38*s, 8*s), (-44*s, 2*s), (-44*s, 26*s), (-38*s, 20*s)]),
        ]).buffer(0)
        hdet = _shp_unary_union([_ShpPoint((-18 + i*12)*s, 14*s).buffer(3.0*s, quad_segs=14) for i in range(4)]).buffer(0)
        fins = _rounded_rect(-16*s, -16*s, 16*s, 16*s, 4.0)
        return _stand_on_pedestal(hull, hdet, "Submarine Hull", [("fins", "Dive Planes", fins, None, 0, 12*s, "Slide Dive Planes across Hull")], 22*s, 12*s, 52*s, 28*s, "SUBMARINE")

    if kit_id == "pirate_ship":
        hull = _shp_unary_union([
            _ShpPolygon([(-38*s, 14*s), (-30*s, 0), (30*s, 0), (42*s, 16*s), (28*s, 14*s), (-26*s, 14*s), (-34*s, 20*s)]),
            _shp_box(-14*s, 12*s, -10*s, 46*s),
            _shp_box(8*s, 12*s, 12*s, 52*s),
        ]).buffer(0)
        hdet = _shp_unary_union([_shp_box((-22 + i*10)*s, 5*s, (-17 + i*10)*s, 9*s) for i in range(5)]).buffer(0)
        sail = _shp_unary_union([_rounded_rect(-16*s, 18*s, 16*s, 34*s, 2.5), _rounded_rect(-12*s, 36*s, 12*s, 48*s, 2.0)]).buffer(0)
        sdet = _text_poly("X", 12*s, 12*s, "bold", 0, 26*s)
        return _cross_model("Galleon Hull", "Main Sails", hull, hdet, sail, sdet, 28*s, 52*s, base_rect=(68*s, 30*s), title="PIRATE SHIP")

    if kit_id == "tugboat":
        hull = _shp_unary_union([
            _ShpPolygon([(-34*s, 14*s), (-30*s, 0), (28*s, 0), (36*s, 14*s)]),
            _rounded_rect(-16*s, 13*s, 12*s, 28*s, 2.0),
            _shp_box(-10*s, 27*s, -2*s, 40*s),
        ]).buffer(0)
        hdet = _shp_unary_union([
            _shp_box(-13*s, 18*s, 9*s, 24*s),
            _shp_box(-10*s, 32*s, -2*s, 36*s),
            _shp_box(-28*s, 5*s, 28*s, 9*s),
        ]).buffer(0)
        deck = _rounded_rect(-22*s, -14*s, 22*s, 14*s, 5.0)
        return _cross_model("Tugboat Hull", "Cross Cabin", hull, hdet, _rounded_rect(-14*s, 0, 14*s, 28*s, 3.0), None, 14*s, 40*s, base_rect=(62*s, 30*s), title="TUGBOAT")

    # ========================= 4. WORLD LANDMARKS =========================
    if kit_id == "eiffel_tower":
        tower = _ShpPolygon([
            (-24*s, 0), (-11*s, 0), (-7*s, 14*s), (7*s, 14*s), (11*s, 0), (24*s, 0),
            (15*s, 26*s), (8*s, 54*s), (3.5*s, 84*s), (-3.5*s, 84*s), (-8*s, 54*s), (-15*s, 26*s)
        ]).buffer(0)
        # Cut viewing deck windows for iconic lattice look
        tower = tower.difference(_ShpPolygon([(-10*s, 24*s), (10*s, 24*s), (6*s, 44*s), (-6*s, 44*s)])).buffer(0)
        tower = tower.difference(_ShpPolygon([(-5*s, 52*s), (5*s, 52*s), (2.5*s, 70*s), (-2.5*s, 70*s)])).buffer(0)
        tdet = _shp_unary_union([_shp_box(-17*s, 18*s, 17*s, 22*s), _shp_box(-10*s, 46*s, 10*s, 50*s)]).buffer(0)
        return _cross_model("Tower Frame A", "Tower Frame B", tower, tdet, tower, tdet, 42*s, 86*s, base_rect=(54*s, 54*s), title="EIFFEL TOWER")

    if kit_id == "pagoda":
        s = s * 0.86
        tiers = [
            _shp_box(-20*s, 0, 20*s, 16*s),
            _ShpPolygon([(-30*s, 15*s), (30*s, 15*s), (22*s, 22*s), (-22*s, 22*s)]),
            _shp_box(-16*s, 21*s, 16*s, 36*s),
            _ShpPolygon([(-26*s, 35*s), (26*s, 35*s), (18*s, 42*s), (-18*s, 42*s)]),
            _shp_box(-12*s, 41*s, 12*s, 54*s),
            _ShpPolygon([(-21*s, 53*s), (21*s, 53*s), (0, 68*s)]),
            _shp_box(-1.8*s, 65*s, 1.8*s, 76*s),
        ]
        pag = _shp_unary_union(tiers).buffer(0)
        pdet = _shp_unary_union([
            _shp_box(-14*s, 4*s, -6*s, 12*s), _shp_box(6*s, 4*s, 14*s, 12*s),
            _shp_box(-10*s, 25*s, -4*s, 32*s), _shp_box(4*s, 25*s, 10*s, 32*s),
            _shp_box(-6*s, 44*s, 6*s, 50*s),
        ]).buffer(0)
        return _cross_model("Pagoda Core A", "Pagoda Core B", pag, pdet, pag, pdet, 38*s, 76*s, base_rect=(54*s, 54*s), title="PAGODA")

    if kit_id == "torii_gate":
        gate = _shp_unary_union([
            _shp_box(-22*s, 0, -16*s, 46*s),
            _shp_box(16*s, 0, 22*s, 46*s),
            _shp_box(-28*s, 34*s, 28*s, 39*s),
            _ShpPolygon([(-34*s, 46*s), (34*s, 46*s), (38*s, 53*s), (0, 50*s), (-38*s, 53*s)]),
            _shp_box(-3.5*s, 38*s, 3.5*s, 48*s),
        ]).buffer(0)
        gdet = _shp_unary_union([_shp_box(-23*s, 0, -15*s, 7*s), _shp_box(15*s, 0, 23*s, 7*s), _shp_box(-3.5*s, 40*s, 3.5*s, 46*s)]).buffer(0)
        gate_t = _add_bottom_tabs(gate, [-19*s, 19*s], 6.5*s, t)
        lan = _shp_unary_union([_shp_box(-4*s, 0, 4*s, 14*s), _ShpPolygon([(-7*s, 14*s), (7*s, 14*s), (0, 20*s)])]).buffer(0)
        lan_t = _add_bottom_tabs(lan, [0.0], 5.5*s, t)
        bw, bd = 66*s + base_ew, 34*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        bp = _cut_rect_slots(bp, [(-19*s, 0, 6.5*s+fit, sw), (19*s, 0, 6.5*s+fit, sw), (-26*s, -10*s, 5.5*s+fit, sw), (26*s, -10*s, 5.5*s+fit, sw)])
        parts.append(KitPart("base", "Shrine Path Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Shrine Path Base flat"))
        parts.append(KitPart("gate", "Torii Gate", gate_t, gdet.intersection(gate_t).buffer(0), ("stand_x", 0, 0, t, 0), (0, 0, 20), "Snap Torii Gate into Base"))
        parts.append(KitPart("lan_l", "Left Lantern", lan_t, None, ("stand_x", -26*s, -10*s, t, 0), (-18, -14, 10), "Snap Left Lantern into Base"))
        parts.append(KitPart("lan_r", "Right Lantern", lan_t, None, ("stand_x", 26*s, -10*s, t, 0), (18, -14, 10), "Snap Right Lantern into Base"))
        return parts, "TORII GATE"

    if kit_id == "windmill":
        tower = _ShpPolygon([(-16*s, 0), (16*s, 0), (10*s, 48*s), (0, 56*s), (-10*s, 48*s)]).buffer(0)
        tdet = _shp_unary_union([_arch_poly(7*s, 12*s), _rounded_rect(-4*s, 24*s, 4*s, 32*s, 1.0)]).buffer(0)
        sails = _shp_unary_union([
            _rounded_rect(-30*s, -4.5*s, 30*s, 4.5*s, 1.5),
            _rounded_rect(-4.5*s, -30*s, 4.5*s, 30*s, 1.5),
        ]).buffer(0)
        sdet = _shp_unary_union([
            _shp_box(-28*s, -2*s, -8*s, 2*s), _shp_box(8*s, -2*s, 28*s, 2*s),
            _shp_box(-2*s, -28*s, 2*s, -8*s), _shp_box(-2*s, 8*s, 2*s, 28*s),
        ]).buffer(0)
        parts_list, ttl = _cross_model("Mill Body A", "Mill Body B", tower, tdet, tower, None, 26*s, 56*s, base_rect=(46*s, 46*s), title="WINDMILL")
        parts_list.append(KitPart("sails", "Windmill Sails", sails, sdet, ("stand_x", 0, -14*s, t + 42*s, 0), (0, -24, 18), "Mount Windmill Sails on front hub"))
        return parts_list, ttl

    if kit_id == "cabin":
        front = _ShpPolygon([(-26*s, 0), (26*s, 0), (0, 44*s)]).buffer(0)
        fdet = _shp_unary_union([_rounded_rect(-6*s, 0, 6*s, 15*s, 1.0), _ShpPolygon([(-8*s, 22*s), (8*s, 22*s), (0, 35*s)])]).buffer(0)
        front_t = _add_bottom_tabs(front, [-12*s, 12*s], 7*s, t)
        back_t = _add_bottom_tabs(front, [-12*s, 12*s], 7*s, t)
        roof = _rounded_rect(-22*s, -18*s, 22*s, 18*s, 2.0)
        pine = _add_bottom_tabs(_tree_poly(18*s, 28*s), [0.0], 6*s, t)
        bw, bd = 68*s + base_ew, 48*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        bp = _cut_rect_slots(bp, [(-12*s, -16*s, 7*s+fit, sw), (12*s, -16*s, 7*s+fit, sw), (-12*s, 16*s, 7*s+fit, sw), (12*s, 16*s, 7*s+fit, sw), (24*s, 0, 6*s+fit, sw)])
        parts.append(KitPart("base", "Forest Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Forest Base flat"))
        parts.append(KitPart("front", "Front Gable", front_t, fdet.intersection(front_t).buffer(0), ("stand_x", 0, -16*s, t, 0), (0, -20, 12), "Snap Front Gable into Base"))
        parts.append(KitPart("back", "Back Gable", back_t, None, ("stand_x", 0, 16*s, t, 0), (0, 20, 12), "Snap Back Gable into Base"))
        parts.append(KitPart("roof", "Roof Cap", roof, None, ("flat", 0, 0, t + 26*s, 0), (0, 0, 28), "Rest Roof Cap across Gables"))
        parts.append(KitPart("pine", "Alpine Pine", pine, None, ("stand_x", 24*s, 0, t, 0), (22, 0, 14), "Snap Alpine Pine beside Cabin"))
        return parts, "ALPINE CABIN"

    # ========================= 5. DINOS & ANIMALS =========================
    if kit_id == "triceratops":
        body = _ShpPolygon([
            (-36*s, 14*s), (-18*s, 10*s), (10*s, 10*s), (22*s, 14*s), (34*s, 18*s),
            (36*s, 22*s), (24*s, 24*s), (28*s, 32*s), (16*s, 36*s), (8*s, 26*s),
            (-16*s, 26*s), (-36*s, 18*s)
        ]).buffer(0)
        bdet = _ShpPoint(22*s, 22*s).buffer(2.2*s, quad_segs=12)
        frill = _ShpPoint(0, 12*s).buffer(14*s, quad_segs=20)
        fdet = _ShpPoint(0, 12*s).buffer(9*s, quad_segs=16).difference(_ShpPoint(0, 12*s).buffer(5*s, quad_segs=12)).buffer(0)
        return _quad_animal(body, bdet, [-14*s, 10*s], 22*s, 18*s, "TRICERATOPS", "Leg Arch", [("frill", "Armored Frill", frill, fdet, 16*s, 16*s)])

    if kit_id == "stegosaurus":
        body = _ShpPolygon([
            (-38*s, 12*s), (-18*s, 10*s), (16*s, 10*s), (34*s, 14*s), (36*s, 19*s),
            (22*s, 21*s), (6*s, 30*s), (-14*s, 28*s), (-38*s, 16*s)
        ]).buffer(0)
        plates = [_ShpPolygon([((-18 + i*9)*s, 24*s), ((-13 + i*9)*s, 37*s), ((-8 + i*9)*s, 24*s)]) for i in range(4)]
        body = _shp_unary_union([body] + plates).buffer(0)
        bdet = _shp_unary_union([_ShpPolygon([((-16 + i*9)*s, 26*s), ((-13 + i*9)*s, 34*s), ((-10 + i*9)*s, 26*s)]) for i in range(4)]).buffer(0)
        return _quad_animal(body, bdet, [-14*s, 12*s], 22*s, 18*s, "STEGOSAURUS")

    if kit_id == "pterodactyl":
        body = _ShpPolygon([
            (-24*s, 10*s), (8*s, 10*s), (34*s, 16*s), (12*s, 22*s),
            (-4*s, 30*s), (-10*s, 22*s), (-24*s, 16*s)
        ]).buffer(0)
        bdet = _ShpPoint(10*s, 18*s).buffer(2.2*s, quad_segs=12)
        wings = _ShpPolygon([(-10*s, -38*s), (10*s, -16*s), (12*s, 0), (10*s, 16*s), (-10*s, 38*s), (-16*s, 14*s), (-12*s, 0), (-16*s, -14*s)]).buffer(0)
        return _stand_on_pedestal(body, bdet, "Pterodactyl", [("wings", "Soaring Wings", wings, None, 0, 12*s, "Slide Soaring Wings through Body")], 18*s, 20*s, 38*s, 32*s, "PTERODACTYL")

    if kit_id == "elephant":
        body = _shp_unary_union([
            _rounded_rect(-22*s, 10*s, 18*s, 34*s, 7.0),
            _ShpPoint(18*s, 26*s).buffer(11*s, quad_segs=20),
            _ShpPolygon([(26*s, 26*s), (34*s, 22*s), (35*s, 8*s), (30*s, 6*s), (28*s, 18*s), (22*s, 20*s)]),
        ]).buffer(0)
        bdet = _shp_unary_union([_ShpPoint(21*s, 28*s).buffer(2.2*s, quad_segs=12), _ShpPolygon([(24*s, 19*s), (34*s, 15*s), (25*s, 15*s)])]).buffer(0)
        ears = _ShpPoint(0, 14*s).buffer(14*s, quad_segs=20)
        return _quad_animal(body, bdet, [-12*s, 10*s], 24*s, 20*s, "ELEPHANT", "Leg Arch", [("ears", "Wide Ears", ears, None, 15*s, 16*s)])

    if kit_id == "deer_stag":
        body = _ShpPolygon([
            (-22*s, 14*s), (16*s, 14*s), (22*s, 36*s), (30*s, 38*s), (28*s, 43*s),
            (18*s, 44*s), (12*s, 26*s), (-20*s, 24*s)
        ]).buffer(0)
        antlers = _shp_unary_union([
            _ShpPolygon([(-18*s, 20*s), (-12*s, 6*s), (-3*s, 4*s), (3*s, 4*s), (12*s, 6*s), (18*s, 20*s), (14*s, 20*s), (8*s, 10*s), (-8*s, 10*s), (-14*s, 20*s)]),
            _shp_box(-12*s, 12*s, -9*s, 22*s), _shp_box(9*s, 12*s, 12*s, 22*s),
        ]).buffer(0)
        return _quad_animal(body, None, [-14*s, 10*s], 20*s, 22*s, "GEOMETRIC STAG", "Leg Frame", [("antlers", "Antler Crown", antlers, None, 20*s, 34*s)])

    if kit_id == "cat_figure":
        cat = _shp_unary_union([
            _rounded_rect(-14*s, 0, 14*s, 26*s, 6.0),
            _ShpPoint(0, 32*s).buffer(11*s, quad_segs=20),
            _ShpPolygon([(-10*s, 38*s), (-11*s, 49*s), (-2*s, 42*s)]),
            _ShpPolygon([(10*s, 38*s), (11*s, 49*s), (2*s, 42*s)]),
            _ShpPolygon([(12*s, 4*s), (24*s, 10*s), (26*s, 24*s), (21*s, 24*s), (19*s, 12*s), (12*s, 8*s)]),
        ]).buffer(0)
        cdet = _shp_unary_union([
            _ShpPoint(-4.5*s, 34*s).buffer(2.0*s, quad_segs=12),
            _ShpPoint(4.5*s, 34*s).buffer(2.0*s, quad_segs=12),
            _ShpPolygon([(-2.5*s, 30*s), (2.5*s, 30*s), (0, 27.5*s)]),
            _shp_box(-12*s, 29*s, -5*s, 30.2*s), _shp_box(5*s, 29*s, 12*s, 30.2*s),
        ]).buffer(0)
        back = _rounded_rect(-10*s, 0, 10*s, 28*s, 4.0)
        return _cross_model("Cat Body", "Support Rib", cat, cdet, back, None, 14*s, 49*s, base_rect=(42*s, 30*s), title="DESK CAT")

    # ========================= 6. DESK GADGETS =========================
    if kit_id == "phone_stand":
        side = _ShpPolygon([
            (-26*s, 0), (26*s, 0), (26*s, 10*s), (18*s, 10*s), (18*s, 6*s),
            (6*s, 6*s), (-14*s, 54*s), (-22*s, 50*s), (-8*s, 12*s), (-26*s, 12*s)
        ]).buffer(0)
        side = _cut_cross_slot(side, -6*s, 6*s, 14*s, sw)
        sdet = _shp_box(-18*s, 3*s, 18*s, 6*s)
        brace = _rounded_rect(-28*s, 0, 28*s, 16*s, 2.5)
        brace = _cut_cross_slot(brace, -18*s, 8*s, 17*s, sw)
        brace = _cut_cross_slot(brace, 18*s, 8*s, 17*s, sw)
        # Cable pass-through cutout
        brace = brace.difference(_rounded_rect(-7*s, -1*s, 7*s, 9*s, 2.0)).buffer(0)
        bdet = _text_poly("PHONE", 38*s, 6*s, "bold", 0, 12*s)
        parts.append(KitPart("side_l", "Left Arm", side, sdet.intersection(side).buffer(0), ("stand_x", 0, -18*s, 0, 0), (0, -22, 10), "Hold Left Arm upright"))
        parts.append(KitPart("side_r", "Right Arm", side, sdet.intersection(side).buffer(0), ("stand_x", 0, 18*s, 0, 0), (0, 22, 10), "Hold Right Arm upright"))
        parts.append(KitPart("brace", "Cable Cross-Brace", brace, bdet.intersection(brace).buffer(0) if bdet else None, ("stand_y", -6*s, 0, 6*s, 0), (-14, 0, 22), "Lock Cross-Brace into both Arms"))
        return parts, "PHONE STAND"

    if kit_id == "watch_stand":
        pillar = _ShpPolygon([(-10*s, 0), (10*s, 0), (10*s, 36*s), (18*s, 46*s), (12*s, 52*s), (-10*s, 44*s)]).buffer(0)
        pdet = _ShpPoint(4*s, 42*s).buffer(6*s, quad_segs=18)
        cradle = _rounded_rect(-18*s, 0, 18*s, 40*s, 4.0).difference(_rounded_rect(-10*s, 10*s, 10*s, 28*s, 2.0)).buffer(0)
        return _cross_model("Watch Pillar", "Cradle Rib", pillar, pdet, cradle, None, 22*s, 52*s, base_rect=(46*s, 46*s), title="WATCH DOCK")

    if kit_id == "card_holder":
        bw, bd = 96*s + base_ew, 36*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        bp = _cut_rect_slots(bp, [(-32*s, -10*s, 10*s+fit, sw), (32*s, -10*s, 10*s+fit, sw), (-32*s, 10*s, 10*s+fit, sw), (32*s, 10*s, 10*s+fit, sw)])
        front = _add_bottom_tabs(_rounded_rect(-46*s, 0, 46*s, 18*s, 2.5), [-32*s, 32*s], 10*s, t)
        fdet = _text_poly(custom_name or "CARDS", 76*s, 10*s, "bold", 0, 9*s)
        back = _add_bottom_tabs(_rounded_rect(-46*s, 0, 46*s, 36*s, 3.0), [-32*s, 32*s], 10*s, t)
        parts.append(KitPart("base", "Tray Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -14), "Place Tray Base flat"))
        parts.append(KitPart("front", "Front Lip", front, fdet.intersection(front).buffer(0) if fdet else None, ("stand_x", 0, -10*s, t, 0), (0, -20, 10), "Snap Front Lip into Base"))
        parts.append(KitPart("back", "Back Support", back, None, ("stand_x", 0, 10*s, t, 0), (0, 20, 14), "Snap Back Support into Base"))
        return parts, "CARD HOLDER"

    if kit_id == "pen_caddy":
        bw, bd = 54*s + base_ew, 54*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        tw = 12*s
        bp = _cut_rect_slots(bp, [(0, -20*s, tw+fit, sw), (0, 20*s, tw+fit, sw), (-20*s, 0, sw, tw+fit), (20*s, 0, sw, tw+fit)])
        wall = _add_bottom_tabs(_rounded_rect(-20*s, 0, 20*s, 48*s, 2.5), [0.0], tw, t)
        wdet = _shp_unary_union([_shp_box(-14*s, 10*s, 14*s, 14*s), _shp_box(-14*s, 34*s, 14*s, 38*s)]).buffer(0)
        parts.append(KitPart("base", "Caddy Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Caddy Base flat"))
        parts.append(KitPart("w1", "Front Wall", wall, wdet, ("stand_x", 0, -20*s, t, 0), (0, -22, 12), "Snap Front Wall into Base"))
        parts.append(KitPart("w2", "Back Wall", wall, wdet, ("stand_x", 0, 20*s, t, 0), (0, 22, 12), "Snap Back Wall into Base"))
        parts.append(KitPart("w3", "Left Wall", wall, wdet, ("stand_y", -20*s, 0, t, 0), (-22, 0, 12), "Snap Left Wall into Base"))
        parts.append(KitPart("w4", "Right Wall", wall, wdet, ("stand_y", 20*s, 0, t, 0), (22, 0, 12), "Snap Right Wall into Base"))
        return parts, "PEN CADDY"

    if kit_id == "tablet_easel":
        leg = _ShpPolygon([(-30*s, 0), (30*s, 0), (30*s, 12*s), (22*s, 12*s), (22*s, 7*s), (10*s, 7*s), (-18*s, 62*s), (-26*s, 58*s), (-6*s, 12*s), (-30*s, 12*s)]).buffer(0)
        leg = _cut_cross_slot(leg, -4*s, 6*s, 15*s, sw)
        bar = _rounded_rect(-42*s, 0, 42*s, 16*s, 2.5)
        bar = _cut_cross_slot(bar, -28*s, 8*s, 17*s, sw)
        bar = _cut_cross_slot(bar, 28*s, 8*s, 17*s, sw)
        parts.append(KitPart("leg_l", "Left Easel Leg", leg, None, ("stand_x", 0, -28*s, 0, 0), (0, -24, 10), "Stand Left Easel Leg"))
        parts.append(KitPart("leg_r", "Right Easel Leg", leg, None, ("stand_x", 0, 28*s, 0, 0), (0, 24, 10), "Stand Right Easel Leg"))
        parts.append(KitPart("bar", "Cross Bar", bar, _text_poly("TABLET", 44*s, 7*s, "bold", 0, 8*s), ("stand_y", -4*s, 0, 6*s, 0), (-14, 0, 20), "Lock Cross Bar into both Legs"))
        return parts, "TABLET EASEL"

    if kit_id == "spinning_top":
        fin = _ShpPolygon([(0, 0), (24*s, 16*s), (22*s, 22*s), (4*s, 22*s), (4*s, 36*s), (-4*s, 36*s), (-4*s, 22*s), (-22*s, 22*s), (-24*s, 16*s)]).buffer(0)
        fdet = _shp_unary_union([_ShpPoint(-14*s, 17*s).buffer(2.8*s, quad_segs=14), _ShpPoint(14*s, 17*s).buffer(2.8*s, quad_segs=14)]).buffer(0)
        ring = _ShpPoint(0, 0).buffer(24*s, quad_segs=28).difference(_ShpPoint(0, 0).buffer(16*s, quad_segs=24)).buffer(0)
        return _cross_model("Spinner Fin A", "Spinner Fin B", fin, fdet, fin, fdet, 18*s, 37*s, title="SPINNING TOP", extra_parts=[KitPart("ring", "Gyro Ring", ring, None, ("flat", 0, 0, 17*s, 0), (0, 0, 26), "Drop Gyro Ring around Fins")])

    # ========================= 7. GIFTS & HOLIDAYS =========================
    if kit_id == "xmas_tree":
        tree = _tree_poly(48*s, 62*s)
        star = _star_poly(9*s, 4*s, 5, cy=66*s)
        full_t = _shp_unary_union([tree, star]).buffer(0)
        orn = _shp_unary_union([
            _ShpPoint(-10*s, 20*s).buffer(2.8*s, quad_segs=12), _ShpPoint(10*s, 20*s).buffer(2.8*s, quad_segs=12),
            _ShpPoint(-7*s, 36*s).buffer(2.6*s, quad_segs=12), _ShpPoint(7*s, 36*s).buffer(2.6*s, quad_segs=12),
            star,
        ]).buffer(0)
        return _cross_model("Pine Half A", "Pine Half B", full_t, orn, tree, orn, 32*s, 72*s, base_r=22*s, title="CHRISTMAS TREE")

    if kit_id == "love_stand":
        lbl = (custom_name or "LOVE").strip()
        bw, bd = 86*s + base_ew, 36*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 5.0)
        tw = 10*s
        bp = _cut_rect_slots(bp, [(0, -8*s, tw+fit, sw), (-18*s, 8*s, 7*s+fit, sw), (18*s, 8*s, 7*s+fit, sw)])
        word_p = _text_poly(lbl, max_w=74*s, max_h=16*s, style="bold", cx=0, cy=11*s)
        bar = _rounded_rect(-38*s, 0, 38*s, 4*s, 1.0)
        wp = _add_bottom_tabs(_shp_unary_union([bar, word_p.buffer(1.4, quad_segs=4)] if word_p else [bar]).buffer(0), [0.0], tw, t)
        h1 = _add_bottom_tabs(_heart_poly(26*s, 24*s), [0.0], 7*s, t)
        h2 = _add_bottom_tabs(_heart_poly(22*s, 20*s), [0.0], 7*s, t)
        parts.append(KitPart("base", "Heart Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -14), "Place Heart Base flat"))
        parts.append(KitPart("word", f"Word: {lbl}", wp, word_p, ("stand_x", 0, -8*s, t, 0), (0, -20, 14), f"Snap '{lbl}' into front slot"))
        parts.append(KitPart("heart_1", "Big Heart", h1, _heart_poly(14*s, 13*s), ("stand_x", -18*s, 8*s, t, 0), (-16, 16, 16), "Snap Big Heart into left slot"))
        parts.append(KitPart("heart_2", "Small Heart", h2, _heart_poly(11*s, 10*s), ("stand_x", 18*s, 8*s, t, 0), (16, 16, 16), "Snap Small Heart into right slot"))
        return parts, "LOVE STAND"

    if kit_id == "haunted_house":
        house = _shp_unary_union([
            _shp_box(-24*s, 0, 24*s, 30*s),
            _ShpPolygon([(-28*s, 28*s), (28*s, 28*s), (0, 50*s)]),
            _shp_box(12*s, 28*s, 22*s, 54*s),
            _ShpPolygon([(10*s, 52*s), (24*s, 52*s), (17*s, 64*s)]),
        ]).buffer(0)
        hdet = _shp_unary_union([
            _arch_poly(9*s, 14*s),
            _rounded_rect(-18*s, 14*s, -10*s, 23*s, 1.0),
            _rounded_rect(10*s, 14*s, 18*s, 23*s, 1.0),
            _rounded_rect(14.5*s, 38*s, 19.5*s, 46*s, 1.0),
        ]).buffer(0)
        house_t = _add_bottom_tabs(house, [-14*s, 14*s], 7*s, t)
        moon = _add_bottom_tabs(_crescent_poly(12*s), [0.0], 6*s, t)
        tree = _add_bottom_tabs(_tree_poly(18*s, 28*s), [0.0], 6*s, t)
        bw, bd = 72*s + base_ew, 40*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.0)
        bp = _cut_rect_slots(bp, [(-14*s, 0, 7*s+fit, sw), (14*s, 0, 7*s+fit, sw), (-26*s, 10*s, 6*s+fit, sw), (26*s, -10*s, 6*s+fit, sw)])
        parts.append(KitPart("base", "Spooky Yard", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Spooky Yard Base flat"))
        parts.append(KitPart("house", "Haunted Mansion", house_t, hdet.intersection(house_t).buffer(0), ("stand_x", 0, 0, t, 0), (0, 0, 20), "Snap Haunted Mansion into Base"))
        parts.append(KitPart("moon", "Crescent Moon", moon, None, ("stand_x", -26*s, 10*s, t, 0), (-20, 14, 16), "Snap Crescent Moon behind Mansion"))
        parts.append(KitPart("tree", "Spooky Tree", tree, None, ("stand_x", 26*s, -10*s, t, 0), (20, -14, 14), "Snap Spooky Tree in front"))
        return parts, "HAUNTED HOUSE"

    if kit_id == "trophy_cup":
        cup = _shp_unary_union([
            _ShpPolygon([(-14*s, 0), (14*s, 0), (10*s, 8*s), (4*s, 14*s), (4*s, 26*s), (18*s, 36*s), (20*s, 54*s), (-20*s, 54*s), (-18*s, 36*s), (-4*s, 26*s), (-4*s, 14*s), (-10*s, 8*s)]),
            # Handles
            _ShpPoint(-20*s, 44*s).buffer(7*s, quad_segs=16).difference(_ShpPoint(-20*s, 44*s).buffer(3.8*s, quad_segs=14)),
            _ShpPoint(20*s, 44*s).buffer(7*s, quad_segs=16).difference(_ShpPoint(20*s, 44*s).buffer(3.8*s, quad_segs=14)),
        ]).buffer(0)
        cdet = _star_poly(7.5*s, 3.2*s, 5, cy=43*s)
        return _cross_model("Trophy Profile A", "Trophy Profile B", cup, cdet, cup, cdet, 27*s, 55*s, base_rect=(46*s, 46*s), title=custom_name or "CHAMPION")

    # ========================= ORIGINAL REPLACEMENTS (IP-CLEAN) =========================
    if kit_id == "greek_temple":
        s = s * 0.86
        # Classical Greek Parthenon Temple: Stepped Base + Front/Back Column Pediments + Side Colonnades + Roof
        bw, bd = 76*s + base_ew, 56*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 3.0)
        bdet = _rounded_rect(-bw*0.44, -bd*0.44, bw*0.44, bd*0.44, 2.0).difference(_rounded_rect(-bw*0.39, -bd*0.39, bw*0.39, bd*0.39, 1.5)).buffer(0)
        tw = 8*s
        bp = _cut_rect_slots(bp, [(-16*s, -18*s, tw+fit, sw), (16*s, -18*s, tw+fit, sw), (-16*s, 18*s, tw+fit, sw), (16*s, 18*s, tw+fit, sw), (-26*s, 0, sw, tw+fit), (26*s, 0, sw, tw+fit)])
        # Front/Back facade with 4 Doric columns + triangular pediment
        cols = [_shp_box((-22 + i*13)*s, 0, (-17 + i*13)*s, 24*s) for i in range(4)]
        entab = _shp_box(-26*s, 23*s, 26*s, 28*s)
        ped = _ShpPolygon([(-28*s, 27*s), (28*s, 27*s), (0, 39*s)])
        facade = _shp_unary_union(cols + [entab, ped, _shp_box(-25*s, 0, 25*s, 3.5*s)]).buffer(0)
        fdet = _ShpPolygon([(-18*s, 29*s), (18*s, 29*s), (0, 36.5*s)]).buffer(0)
        facade_t = _add_bottom_tabs(facade, [-16*s, 16*s], tw, t)
        # Side colonnade wall
        scols = [_shp_box((-14 + i*9.3)*s, 0, (-10 + i*9.3)*s, 24*s) for i in range(4)]
        side_w = _shp_unary_union(scols + [_shp_box(-17*s, 23*s, 17*s, 27*s), _shp_box(-17*s, 0, 17*s, 3.5*s)]).buffer(0)
        side_t = _add_bottom_tabs(side_w, [0.0], tw, t)
        roof = _rounded_rect(-28*s, -19*s, 28*s, 19*s, 2.0)
        parts.append(KitPart("base", "Temple Plaza", bp, bdet.intersection(bp).buffer(0), ("flat", 0, 0, 0, 0), (0, 0, -16), "Place Temple Plaza Base flat"))
        parts.append(KitPart("front", "Front Pediment", facade_t, fdet.intersection(facade_t).buffer(0), ("stand_x", 0, -18*s, t, 0), (0, -22, 12), "Snap Front Pediment into Base"))
        parts.append(KitPart("back", "Back Pediment", facade_t, fdet.intersection(facade_t).buffer(0), ("stand_x", 0, 18*s, t, 0), (0, 22, 12), "Snap Back Pediment into Base"))
        parts.append(KitPart("side_l", "Left Colonnade", side_t, None, ("stand_y", -26*s, 0, t, 0), (-24, 0, 12), "Snap Left Colonnade into Base"))
        parts.append(KitPart("side_r", "Right Colonnade", side_t, None, ("stand_y", 26*s, 0, t, 0), (24, 0, 12), "Snap Right Colonnade into Base"))
        parts.append(KitPart("roof", "Roof Deck", roof, None, ("flat", 0, 0, t + 26*s, 0), (0, 0, 30), "Rest Roof Deck across Colonnades"))
        return parts, "PARTHENON"

    if kit_id == "maker_stand":
        lbl = (custom_name or "MAKER").strip()
        bw, bd = 92*s + base_ew, 38*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.5)
        tw = 10*s
        bp = _cut_rect_slots(bp, [(0, -9*s, tw+fit, sw), (-22*s, 9*s, 7*s+fit, sw), (22*s, 9*s, 7*s+fit, sw)])
        word_p = _text_poly(lbl, max_w=78*s, max_h=16*s, style="bold", cx=0, cy=11*s)
        bar = _rounded_rect(-40*s, 0, 40*s, 4*s, 1.0)
        wp = _add_bottom_tabs(_shp_unary_union([bar, word_p.buffer(1.4, quad_segs=4)] if word_p else [bar]).buffer(0), [0.0], tw, t)
        # Mechanical gear wheel
        teeth = [_shp_rotate(_shp_box(-2.4*s, 14*s, 2.4*s, 25*s), a, origin=(0, 14*s)) for a in range(0, 360, 45)]
        gear = _shp_unary_union([_ShpPoint(0, 14*s).buffer(9.5*s, quad_segs=20)] + teeth).difference(_ShpPoint(0, 14*s).buffer(4.0*s, quad_segs=14)).buffer(0)
        gear = _shp_unary_union([gear, _shp_box(-4*s, 0, 4*s, 6*s)]).buffer(0)
        gear_t = _add_bottom_tabs(gear, [0.0], 7*s, t)
        gdet = _ShpPoint(0, 14*s).buffer(7.0*s, quad_segs=16).difference(_ShpPoint(0, 14*s).buffer(4.5*s, quad_segs=14)).buffer(0)
        # 3D printer hotend / nozzle emblem
        noz = _shp_unary_union([
            _rounded_rect(-8*s, 13*s, 8*s, 28*s, 2.0),
            _ShpPolygon([(-7*s, 13*s), (7*s, 13*s), (2.2*s, 5*s), (-2.2*s, 5*s)]),
            _shp_box(-4*s, 0, 4*s, 6*s),
        ]).buffer(0)
        ndet = _shp_unary_union([_shp_box(-6*s, 23*s, 6*s, 25.5*s), _shp_box(-6*s, 18*s, 6*s, 20.5*s)]).buffer(0)
        noz_t = _add_bottom_tabs(noz, [0.0], 7*s, t)
        parts.append(KitPart("base", "Workshop Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -14), "Place Workshop Base flat"))
        parts.append(KitPart("word", f"Name: {lbl}", wp, word_p, ("stand_x", 0, -9*s, t, 0), (0, -20, 14), f"Snap '{lbl}' into front slot"))
        parts.append(KitPart("gear", "Maker Gear", gear_t, gdet.intersection(gear_t).buffer(0), ("stand_x", -22*s, 9*s, t, 0), (-18, 18, 16), "Snap Maker Gear into left slot"))
        parts.append(KitPart("nozzle", "3D Nozzle", noz_t, ndet.intersection(noz_t).buffer(0), ("stand_x", 22*s, 9*s, t, 0), (18, 18, 16), "Snap 3D Nozzle into right slot"))
        return parts, "3D MAKER"

    if kit_id == "music_stand":
        lbl = (custom_name or "MUSIC").strip()
        bw, bd = 92*s + base_ew, 38*s + base_ed
        bp = _rounded_rect(-bw*0.5, -bd*0.5, bw*0.5, bd*0.5, 4.5)
        tw = 10*s
        bp = _cut_rect_slots(bp, [(0, -9*s, tw+fit, sw), (-22*s, 9*s, 7*s+fit, sw), (22*s, 9*s, 7*s+fit, sw)])
        word_p = _text_poly(lbl, max_w=78*s, max_h=16*s, style="bold", cx=0, cy=11*s)
        bar = _rounded_rect(-40*s, 0, 40*s, 4*s, 1.0)
        wp = _add_bottom_tabs(_shp_unary_union([bar, word_p.buffer(1.4, quad_segs=4)] if word_p else [bar]).buffer(0), [0.0], tw, t)
        # Vinyl record
        vinyl = _shp_unary_union([_ShpPoint(0, 14*s).buffer(12*s, quad_segs=24), _shp_box(-4*s, 0, 4*s, 5*s)]).difference(_ShpPoint(0, 14*s).buffer(2.2*s, quad_segs=12)).buffer(0)
        vdet = _ShpPoint(0, 14*s).buffer(5.2*s, quad_segs=16).difference(_ShpPoint(0, 14*s).buffer(2.4*s, quad_segs=12)).buffer(0)
        vinyl_t = _add_bottom_tabs(vinyl, [0.0], 7*s, t)
        # Beamed eighth music note
        note = _shp_unary_union([
            _ShpPoint(-7*s, 7*s).buffer(4.5*s, quad_segs=16),
            _ShpPoint(7*s, 5*s).buffer(4.5*s, quad_segs=16),
            _shp_box(-4.2*s, 7*s, -1.2*s, 26*s),
            _shp_box(9.8*s, 5*s, 12.8*s, 24*s),
            _ShpPolygon([(-4.2*s, 26*s), (12.8*s, 24*s), (12.8*s, 20*s), (-4.2*s, 22*s)]),
            _shp_box(-8*s, 0, 8*s, 4*s),
        ]).buffer(0)
        note_t = _add_bottom_tabs(note, [0.0], 7*s, t)
        parts.append(KitPart("base", "Stage Base", bp, None, ("flat", 0, 0, 0, 0), (0, 0, -14), "Place Stage Base flat"))
        parts.append(KitPart("word", f"Name: {lbl}", wp, word_p, ("stand_x", 0, -9*s, t, 0), (0, -20, 14), f"Snap '{lbl}' into front slot"))
        parts.append(KitPart("vinyl", "Vinyl Record", vinyl_t, vdet.intersection(vinyl_t).buffer(0), ("stand_x", -22*s, 9*s, t, 0), (-18, 18, 16), "Snap Vinyl Record into left slot"))
        parts.append(KitPart("note", "Music Note", note_t, None, ("stand_x", 22*s, 9*s, t, 0), (18, 18, 16), "Snap Music Note into right slot"))
        return parts, "MUSIC STAND"

    return None

KIT_CATALOG = KIT_CATALOG_48


# ---------------------------------------------------------------------------
# Embedded 5-Step Guided Wizard UI (UX 2.0 — 100% Offline, AutoTheme, PT/EN)
# ---------------------------------------------------------------------------
def build_ui_html() -> str:
    catalog_json = json.dumps(KIT_CATALOG, ensure_ascii=False)
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Orca Kit Card Studio v1.0.0</title>
<style>
:root {
  --bg: #f4f6f9;
  --panel: #ffffff;
  --panel2: #f8fafc;
  --border: #dfe5ee;
  --text: #16202e;
  --muted: #5a677a;
  --accent: #0f766e;
  --accent2: #0284c7;
  --accent-soft: #e6f4f1;
  --warn: #d97706;
  --danger: #dc2626;
  --ok: #15803d;
  --vp-bg: #111827;
  --bp-bg: #f1f5f9;
  --shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
  --radius: 10px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f141c;
    --panel: #171e29;
    --panel2: #1e2736;
    --border: #2a3547;
    --text: #e6edf7;
    --muted: #93a3b8;
    --accent: #14b8a6;
    --accent2: #38bdf8;
    --accent-soft: #132d2b;
    --warn: #f59e0b;
    --danger: #f87171;
    --ok: #4ade80;
    --vp-bg: #0b0f17;
    --bp-bg: #131a24;
    --shadow: 0 2px 12px rgba(0, 0, 0, 0.35);
  }
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 100%; height: 100%; overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  background: var(--bg); color: var(--text); font-size: 13px;
}
.app { display: flex; flex-direction: column; height: 100vh; width: 100vw; }

/* Header */
.topbar {
  height: 48px; min-height: 48px; padding: 0 14px;
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  background: var(--panel); border-bottom: 1px solid var(--border);
}
.brand { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 14px; }
.badge {
  font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 999px;
  background: var(--accent-soft); color: var(--accent);
}
.top-actions { display: flex; align-items: center; gap: 6px; flex-wrap: nowrap; }
.btn {
  border: 1px solid var(--border); background: var(--panel2); color: var(--text);
  padding: 5px 10px; border-radius: 7px; font-size: 12px; font-weight: 600;
  cursor: pointer; transition: all 0.14s ease; white-space: nowrap;
}
.btn:hover { border-color: var(--accent); color: var(--accent); }
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.btn-primary {
  background: var(--accent2); border-color: var(--accent2); color: #ffffff;
}
.btn-primary:hover { filter: brightness(1.08); color: #ffffff; border-color: var(--accent2); }
.btn-teal {
  background: var(--accent); border-color: var(--accent); color: #ffffff;
}
.btn-teal:hover { filter: brightness(1.08); color: #ffffff; border-color: var(--accent); }
.btn-orange {
  background: #ea580c; border-color: #ea580c; color: #ffffff;
}
.btn-orange:hover { filter: brightness(1.08); color: #ffffff; }
.btn-sm { padding: 4px 8px; font-size: 11px; }
select.lang-sel {
  border: 1px solid var(--border); background: var(--panel2); color: var(--text);
  padding: 4px 7px; border-radius: 7px; font-size: 12px; font-weight: 600;
}

/* Main Split */
.workspace { flex: 1; display: flex; min-height: 0; overflow: hidden; }
.sidebar {
  width: 345px; min-width: 320px; max-width: 380px;
  background: var(--panel); border-right: 1px solid var(--border);
  overflow-y: auto; padding: 10px; display: flex; flex-direction: column; gap: 8px;
}

/* 5-Step Guided Wizard Accordion */
.step-card {
  border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--panel); overflow: hidden; box-shadow: var(--shadow);
  transition: border-color 0.15s ease;
}
.step-card.active { border-color: var(--accent); }
.step-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 9px 11px; cursor: pointer; user-select: none;
  background: var(--panel2);
}
.step-card.active .step-head { background: var(--accent-soft); }
.step-head-left { display: flex; align-items: center; gap: 9px; min-width: 0; }
.step-num {
  width: 22px; height: 22px; border-radius: 50%; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 800;
  background: var(--border); color: var(--text);
}
.step-card.active .step-num { background: var(--accent); color: #ffffff; }
.step-title { font-weight: 700; font-size: 12.5px; line-height: 1.2; }
.step-sub { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 195px; }
.step-chev { font-size: 11px; color: var(--muted); font-weight: 700; }
.step-body { display: none; padding: 10px 11px 11px; border-top: 1px solid var(--border); }
.step-card.active .step-body { display: block; }

/* Category & Kit Grid */
.cat-row { display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 8px; }
.pill {
  padding: 4px 8px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--panel2); color: var(--muted); font-size: 11px; font-weight: 600;
  cursor: pointer; transition: all 0.12s;
}
.pill.active, .pill:hover { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
.kit-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; max-height: 290px; overflow-y: auto; padding-right: 2px; }
.kit-item {
  border: 1.5px solid var(--border); border-radius: 8px; padding: 7px 8px;
  cursor: pointer; background: var(--panel2); transition: all 0.13s;
  display: flex; flex-direction: column; gap: 3px;
}
.kit-item:hover { border-color: var(--accent); transform: translateY(-1px); }
.kit-item.selected { border-color: var(--accent); background: var(--accent-soft); }
.kit-top { display: flex; align-items: center; gap: 6px; }
.kit-dot { width: 12px; height: 12px; border-radius: 4px; border: 1px solid rgba(0,0,0,0.2); flex-shrink: 0; }
.kit-name { font-weight: 700; font-size: 11.5px; line-height: 1.2; }
.kit-desc { font-size: 10.5px; color: var(--muted); line-height: 1.25; }

/* Controls */
.field { margin-bottom: 9px; }
.field:last-child { margin-bottom: 0; }
.field-label {
  display: flex; justify-content: space-between; align-items: center;
  font-size: 11.5px; font-weight: 600; color: var(--text); margin-bottom: 4px;
}
.field-val { color: var(--accent); font-weight: 700; font-size: 11.5px; }
input[type="text"], input[type="number"], select.inp {
  width: 100%; padding: 6px 8px; border-radius: 7px;
  border: 1px solid var(--border); background: var(--panel2); color: var(--text);
  font-size: 12px;
}
input[type="range"] { width: 100%; accent-color: var(--accent); cursor: pointer; }
.row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
.row3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5px; }
.seg-group { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; }
.seg-btn {
  padding: 6px 4px; border-radius: 7px; border: 1.5px solid var(--border);
  background: var(--panel2); color: var(--text); font-size: 11px; font-weight: 600;
  cursor: pointer; text-align: center; line-height: 1.2;
}
.seg-btn small { display: block; font-size: 9.5px; color: var(--muted); font-weight: 500; }
.seg-btn.active { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
.seg-btn.active small { color: var(--accent); }

/* Parts & Steps */
.part-chips { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 8px; max-height: 92px; overflow-y: auto; }
.part-chip {
  padding: 3px 7px; border-radius: 6px; border: 1px solid var(--border);
  background: var(--panel2); color: var(--text); font-size: 11px; font-weight: 600; cursor: pointer;
}
.part-chip.hl { border-color: #f59e0b; background: rgba(245, 158, 11, 0.16); color: var(--text); }
.addon-box {
  border: 1px dashed var(--border); border-radius: 8px; padding: 8px;
  background: var(--panel2); margin-top: 6px;
}
.extra-list { display: flex; flex-direction: column; gap: 5px; margin-top: 7px; }
.extra-row {
  display: flex; flex-direction: column; gap: 5px;
  padding: 6px 8px; border-radius: 7px; border: 1px solid var(--border); background: var(--panel);
  font-size: 11.5px;
}
.extra-head {
  display: flex; align-items: center; justify-content: space-between; gap: 6px; min-width: 0;
}
.extra-lbl {
  font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; min-width: 0;
}
.extra-acts { display: flex; gap: 3px; flex-wrap: wrap; }
.extra-acts .btn-sm { padding: 3px 6px; font-size: 11px; flex: 1; text-align: center; min-width: 26px; }
.step-list { display: flex; flex-direction: column; gap: 4px; max-height: 215px; overflow-y: auto; margin-bottom: 9px; }
.asm-step {
  display: flex; align-items: center; gap: 7px; padding: 6px 8px;
  border-radius: 7px; border: 1px solid var(--border); background: var(--panel2);
  cursor: pointer; font-size: 11.5px;
}
.asm-step:hover, .asm-step.hl { border-color: var(--accent); background: var(--accent-soft); }
.asm-badge {
  width: 19px; height: 19px; border-radius: 50%; flex-shrink: 0;
  background: var(--accent); color: #fff; font-size: 10px; font-weight: 800;
  display: flex; align-items: center; justify-content: center;
}

/* Color Swatches */
.palette-row { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
.pal-chip {
  display: flex; border-radius: 7px; overflow: hidden; border: 1.5px solid var(--border);
  cursor: pointer; width: 42px; height: 22px;
}
.pal-chip:hover { border-color: var(--accent); transform: scale(1.05); }
.pal-chip span { flex: 1; display: block; }
.color-pair { display: flex; align-items: center; gap: 7px; }
input[type="color"] { width: 32px; height: 28px; border: 1px solid var(--border); border-radius: 6px; padding: 1px; cursor: pointer; background: transparent; }

/* Viewports */
.stage { flex: 1; display: flex; flex-direction: column; min-width: 0; overflow: hidden; }
.viewports { flex: 1; display: grid; grid-template-columns: 1fr 1.15fr; gap: 10px; padding: 10px; min-height: 0; }
.vp-card {
  background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius);
  display: flex; flex-direction: column; min-height: 0; overflow: hidden; box-shadow: var(--shadow);
}
.vp-head {
  padding: 7px 11px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  background: var(--panel2);
}
.vp-title { font-weight: 700; font-size: 12px; }
.vp-body { flex: 1; position: relative; min-height: 0; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.bp-body { background: var(--bp-bg); padding: 10px; }
.bp-img { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 6px; box-shadow: 0 4px 16px rgba(0,0,0,0.12); }
.vp3d-body { background: var(--vp-bg); }
#cv3d { width: 100%; height: 100%; display: block; cursor: grab; }
#cv3d:active { cursor: grabbing; }
.explode-overlay {
  position: absolute; bottom: 10px; left: 50%; transform: translateX(-50%);
  background: rgba(15, 23, 42, 0.82); color: #f8fafc;
  padding: 5px 12px; border-radius: 999px; display: flex; align-items: center; gap: 8px;
  font-size: 11px; font-weight: 600; border: 1px solid rgba(255,255,255,0.15);
}
.explode-overlay input { width: 110px; }

/* Bottom Status Bar */
.statusbar {
  height: 36px; min-height: 36px; padding: 0 14px;
  background: var(--panel); border-top: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 11.5px; color: var(--muted);
}
.stat-pills { display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; overflow: hidden; }
.stat-ok { color: var(--ok); font-weight: 700; }
.stat-warn { color: var(--warn); font-weight: 700; }
.spinner {
  position: absolute; top: 10px; right: 10px; padding: 4px 9px; border-radius: 999px;
  background: rgba(15, 118, 110, 0.9); color: #fff; font-size: 11px; font-weight: 700;
  display: none;
}
.spinner.show { display: block; }
.toast {
  position: fixed; bottom: 42px; left: 50%; transform: translateX(-50%) translateY(16px);
  z-index: 9999; padding: 10px 18px; border-radius: 10px;
  background: #0f766e; color: #ffffff; border: 1px solid #10b981;
  font-size: 13px; font-weight: 700; letter-spacing: 0.1px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
  opacity: 0; pointer-events: none;
  transition: opacity 0.22s ease, transform 0.22s ease;
  max-width: 90vw; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
.toast.err { background: #b91c1c; border-color: #f87171; }
</style>
</head>
<body>
<div class="app">
  <!-- TOP HEADER -->
  <div class="topbar">
    <div class="brand">
      <span>Orca Kit Card Studio</span>
      <span class="badge">v1.0.0 · 2-Color Snap-Fit</span>
    </div>
    <div class="top-actions">
      <button class="btn" id="btnUndo" title="Undo (Ctrl+Z)" data-i18n="undo">↶ Undo</button>
      <button class="btn" id="btnRedo" title="Redo (Ctrl+Y)" data-i18n="redo">↷ Redo</button>
      <select class="lang-sel" id="langSel">
        <option value="en">English</option>
        <option value="pt">Português</option>
      </select>
      <button class="btn" id="btnCopyGuide" data-i18n="copy_guide">Copy Guide</button>
      <button class="btn" id="btnExportSvg">SVG</button>
      <button class="btn btn-orange" id="btnExportStl" data-i18n="export_stl">Export STL</button>
      <button class="btn btn-primary" id="btnExport3mf" data-i18n="export_3mf">Export / Load 3MF</button>
    </div>
  </div>

  <!-- MAIN WORKSPACE -->
  <div class="workspace">
    <!-- LEFT 5-STEP GUIDED WIZARD -->
    <div class="sidebar">

      <!-- STEP 1: PICK A KIT -->
      <div class="step-card active" data-step="1">
        <div class="step-head" onclick="toggleStep(1)">
          <div class="step-head-left">
            <div class="step-num">1</div>
            <div>
              <div class="step-title" data-i18n="s1_title">Choose Model</div>
              <div class="step-sub" id="subStep1">Eiffel Tower</div>
            </div>
          </div>
          <span class="step-chev">▾</span>
        </div>
        <div class="step-body">
          <input type="text" id="kitSearch" placeholder="🔍 Search 48 kits..." style="margin-bottom:7px;"/>
          <div class="cat-row" id="catRow"></div>
          <div class="kit-grid" id="kitGrid"></div>
          <div style="margin-top:8px;display:flex;justify-content:flex-end;">
            <button class="btn btn-teal btn-sm" onclick="toggleStep(2)" data-i18n="next_parts">Next: Parts →</button>
          </div>
        </div>
      </div>

      <!-- STEP 2: PARTS & CUSTOM ADD-ONS -->
      <div class="step-card" data-step="2">
        <div class="step-head" onclick="toggleStep(2)">
          <div class="step-head-left">
            <div class="step-num">2</div>
            <div>
              <div class="step-title" data-i18n="s2_title">Customize Parts</div>
              <div class="step-sub" id="subStep2">10 parts</div>
            </div>
          </div>
          <span class="step-chev">▸</span>
        </div>
        <div class="step-body">
          <div class="field-label"><span data-i18n="click_highlight">Click any part to highlight in 3D</span></div>
          <div class="part-chips" id="partChips"></div>

          <div class="addon-box">
            <div class="field-label" style="margin-bottom:6px;"><span data-i18n="add_custom">Add Custom Snap-In Parts (auto-slots Base)</span></div>
            <div class="row2" style="margin-bottom:6px;">
              <input type="text" id="addWordInput" placeholder="Name or word..." maxlength="16"/>
              <button class="btn btn-teal btn-sm" id="btnAddWord" data-i18n="add_word">+ Add Word</button>
            </div>
            <div class="row2" style="margin-bottom:6px;">
              <select class="inp" id="addShapeSel"></select>
              <button class="btn btn-sm" id="btnAddShape" data-i18n="add_shape">+ Add Shape</button>
            </div>
            <div style="display:flex;gap:6px;align-items:center;">
              <input type="file" id="addImgFile" accept="image/png,image/jpeg,image/webp,image/svg+xml" style="display:none;"/>
              <button class="btn btn-sm" style="flex:1;" id="btnAddImg" data-i18n="add_image">🖼 + Add Part from Image</button>
              <label style="font-size:11px;display:flex;align-items:center;gap:3px;cursor:pointer;">
                <input type="checkbox" id="chkImgInvert"/> <span data-i18n="invert">Invert</span>
              </label>
            </div>
            <div class="extra-list" id="extraList"></div>
          </div>

          <div style="margin-top:8px;display:flex;justify-content:flex-end;">
            <button class="btn btn-teal btn-sm" onclick="toggleStep(3)" data-i18n="next_asm">Next: Put Together →</button>
          </div>
        </div>
      </div>

      <!-- STEP 3: PUT TOGETHER -->
      <div class="step-card" data-step="3">
        <div class="step-head" onclick="toggleStep(3)">
          <div class="step-head-left">
            <div class="step-num">3</div>
            <div>
              <div class="step-title" data-i18n="s3_title">Assembly & Base</div>
              <div class="step-sub" id="subStep3">Step-by-step assembly</div>
            </div>
          </div>
          <span class="step-chev">▸</span>
        </div>
        <div class="step-body">
          <div class="field-label"><span data-i18n="how_together">How it goes together (click to highlight)</span></div>
          <div class="step-list" id="asmStepList"></div>
          <div class="field">
            <div class="field-label"><span data-i18n="base_wider">Base Wider (+mm)</span><span class="field-val" id="valBaseW">0 mm</span></div>
            <input type="range" id="rngBaseW" min="0" max="40" step="2" value="0"/>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="base_deeper">Base Deeper (+mm)</span><span class="field-val" id="valBaseD">0 mm</span></div>
            <input type="range" id="rngBaseD" min="0" max="30" step="2" value="0"/>
          </div>
          <div style="margin-top:8px;display:flex;justify-content:flex-end;">
            <button class="btn btn-teal btn-sm" onclick="toggleStep(4)" data-i18n="next_look">Next: Look & Colors →</button>
          </div>
        </div>
      </div>

      <!-- STEP 4: LOOK & COLORS -->
      <div class="step-card" data-step="4">
        <div class="step-head" onclick="toggleStep(4)">
          <div class="step-head-left">
            <div class="step-num">4</div>
            <div>
              <div class="step-title" data-i18n="s4_title">Style & Colors</div>
              <div class="step-sub" id="subStep4">100% · 2-Color</div>
            </div>
          </div>
          <span class="step-chev">▸</span>
        </div>
        <div class="step-body">
          <div class="field">
            <div class="field-label"><span data-i18n="model_size">Model Size</span><span class="field-val" id="valScale">100%</span></div>
            <input type="range" id="rngScale" min="65" max="145" step="5" value="100"/>
          </div>

          <div class="field" id="customNameField" style="display:none;">
            <div class="field-label"><span data-i18n="stand_name">Stand Name (3D Standing Letters)</span></div>
            <input type="text" id="inpCustomName" placeholder="ALEX" maxlength="16"/>
          </div>

          <div class="field">
            <div class="field-label"><span data-i18n="quick_palettes">Quick 2-Color Palettes</span></div>
            <div class="palette-row" id="paletteRow"></div>
            <div class="row2">
              <div>
                <div class="field-label"><span data-i18n="card_color">Card Color (E1)</span></div>
                <div class="color-pair">
                  <input type="color" id="colCard" value="#e9dcc3"/>
                  <input type="text" id="hexCard" value="#e9dcc3" maxlength="7"/>
                </div>
              </div>
              <div>
                <div class="field-label"><span data-i18n="det_color">Raised Detail (E2)</span></div>
                <div class="color-pair">
                  <input type="color" id="colDet" value="#1f6f5c"/>
                  <input type="text" id="hexDet" value="#1f6f5c" maxlength="7"/>
                </div>
              </div>
            </div>
          </div>

          <div class="field">
            <label style="display:flex;align-items:center;gap:6px;font-weight:600;cursor:pointer;margin-bottom:5px;">
              <input type="checkbox" id="chkShowTitle" checked/> <span data-i18n="show_title">Show Card Title Plate</span>
            </label>
            <input type="text" id="inpTitle" placeholder="Card Title..." maxlength="24"/>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="title_height">Title Letter Height</span><span class="field-val" id="valTitleH">7.5 mm</span></div>
            <input type="range" id="rngTitleH" min="5.0" max="12.0" step="0.5" value="7.5"/>
          </div>
          <div style="margin-top:8px;display:flex;justify-content:flex-end;">
            <button class="btn btn-teal btn-sm" onclick="toggleStep(5)" data-i18n="next_print">Next: Print & Fit →</button>
          </div>
        </div>
      </div>

      <!-- STEP 5: PRINT & FIT -->
      <div class="step-card" data-step="5">
        <div class="step-head" onclick="toggleStep(5)">
          <div class="step-head-left">
            <div class="step-num">5</div>
            <div>
              <div class="step-title" data-i18n="s5_title">Fit & Print</div>
              <div class="step-sub" id="subStep5">Normal Fit · 2.4mm</div>
            </div>
          </div>
          <span class="step-chev">▸</span>
        </div>
        <div class="step-body">
          <div class="field">
            <div class="field-label"><span data-i18n="fit_tightness">Fit Tightness (Snap Tolerance)</span></div>
            <div class="seg-group" id="grpFit">
              <button class="seg-btn" data-val="0.12"><span data-i18n="p_snug">Snug</span><small>0.12 mm</small></button>
              <button class="seg-btn active" data-val="0.20"><span data-i18n="p_norm">Normal</span><small>0.20 mm</small></button>
              <button class="seg-btn" data-val="0.28"><span data-i18n="p_loose">Loose</span><small>0.28 mm</small></button>
            </div>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="sprue_snap">Snap-Out Sprue Gates</span></div>
            <div class="seg-group" id="grpSprue">
              <button class="seg-btn" data-val="0.8"><span data-i18n="p_easy">Easy</span><small>0.8 mm</small></button>
              <button class="seg-btn active" data-val="1.2"><span data-i18n="p_norm">Normal</span><small>1.2 mm</small></button>
              <button class="seg-btn" data-val="1.6"><span data-i18n="p_strong">Strong</span><small>1.6 mm</small></button>
            </div>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="card_thick">Card Thickness</span></div>
            <div class="seg-group" id="grpThick">
              <button class="seg-btn" data-val="1.8"><span data-i18n="p_thin">Thin</span><small>1.8 mm</small></button>
              <button class="seg-btn active" data-val="2.4"><span data-i18n="p_norm">Normal</span><small>2.4 mm</small></button>
              <button class="seg-btn" data-val="3.0"><span data-i18n="p_sturdy">Sturdy</span><small>3.0 mm</small></button>
            </div>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="det_height">Raised Detail Height</span></div>
            <div class="seg-group" id="grpDetH">
              <button class="seg-btn" data-val="0.4"><span data-i18n="p_low">Low</span><small>0.4 mm</small></button>
              <button class="seg-btn active" data-val="0.8"><span data-i18n="p_norm">Normal</span><small>0.8 mm</small></button>
              <button class="seg-btn" data-val="1.2"><span data-i18n="p_raised">Raised</span><small>1.2 mm</small></button>
            </div>
          </div>
          <div class="field">
            <div class="field-label"><span data-i18n="printer_bed">Printer Bed Size</span></div>
            <select class="inp" id="selBed">
              <option value="auto" selected id="optBedAuto">Auto — Active OrcaSlicer Printer</option>
              <option value="180">180 × 180 mm (A1 Mini / Prusa Mini)</option>
              <option value="220">220 × 220 mm (Ender / Neptune)</option>
              <option value="250">250 × 250 mm (Bambu A1 / P1S / X1C)</option>
              <option value="260">260 × 260 mm (Anycubic Kobra 3 / S1 / 4)</option>
              <option value="300">300 × 300 mm (Kobra Max / Voron 300)</option>
              <option value="350">350 × 350 mm (Voron 350 / Large)</option>
            </select>
            <div id="printerDetectedHint" style="font-size:10.5px;color:var(--muted);margin-top:4px;"></div>
          </div>
          <div class="addon-box" style="margin-top:8px;">
            <div style="font-size:11px;color:var(--muted);margin-bottom:6px;" data-i18n="fit_test_desc">
              Unsure about your printer's snap tolerance? Print a 6-minute 5-slot Fit Test card (0.10–0.30 mm) first!
            </div>
            <button class="btn btn-teal" style="width:100%;" id="btnFitTest" data-i18n="btn_fit_test">📏 Print Fit Test Gauge (3MF)</button>
          </div>
        </div>
      </div>

    </div>

    <!-- RIGHT DUAL VIEWPORT -->
    <div class="stage">
      <div class="viewports">
        <!-- LEFT: 2D SPRUE CARD BLUEPRINT -->
        <div class="vp-card">
          <div class="vp-head">
            <span class="vp-title" data-i18n="vp_2d">2D Flat Sprue Card Blueprint</span>
            <span id="bedBadge" class="stat-ok">✓ Fits Bed</span>
          </div>
          <div class="vp-body bp-body">
            <img id="bpImg" class="bp-img" alt="2D Sprue Card Blueprint"/>
            <div class="spinner" id="spin2d">Updating...</div>
          </div>
        </div>

        <!-- RIGHT: INTERACTIVE 3D VIEWPORT -->
        <div class="vp-card">
          <div class="vp-head">
            <span class="vp-title" data-i18n="vp_3d">Interactive 3D Viewport (Drag to Orbit · Scroll to Zoom)</span>
            <div style="display:flex;gap:4px;align-items:center;">
              <button class="btn btn-sm btn-teal" id="btnModeAsm" data-i18n="mode_asm">Assembled</button>
              <button class="btn btn-sm" id="btnModeExp" data-i18n="mode_exp">Exploded</button>
              <button class="btn btn-sm" id="btnModeFlat" data-i18n="mode_flat">Flat Card</button>
              <button class="btn btn-sm" id="btnResetCam">↺</button>
            </div>
          </div>
          <div class="vp-body vp3d-body">
            <canvas id="cv3d"></canvas>
            <div class="explode-overlay" id="explodeOverlay" style="display:none;">
              <span data-i18n="explode_lbl">Explode</span>
              <input type="range" id="rngExplode" min="0" max="100" value="80"/>
              <span id="valExplode">80%</span>
            </div>
          </div>
        </div>
      </div>

      <!-- STATUS BAR -->
      <div class="statusbar">
        <div class="stat-pills">
          <span id="statMsg">Ready — 0 open edges watertight</span>
          <span>·</span>
          <span id="statSwap">2-Color Swap @ Z = 2.40 mm</span>
        </div>
        <div class="stat-pills">
          <span id="statDims">138.3 × 209.0 × 3.20 mm</span>
          <span>·</span>
          <span id="statParts">10 parts</span>
          <span>·</span>
          <span id="statGrams">~53.5 g PLA</span>
          <span>·</span>
          <span id="statTris">4,616 tris</span>
        </div>
      </div>
    </div>
  </div>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
const KIT_CATALOG = """ + catalog_json + """;

const PALETTES = [
  ["#e9dcc3", "#1f6f5c"],
  ["#d93829", "#f8fafc"],
  ["#f8c6d4", "#d94f8a"],
  ["#1d3557", "#f1b24a"],
  ["#2d6a4f", "#f4a261"],
  ["#cbd5e1", "#0f172a"],
  ["#f59e0b", "#1e293b"],
  ["#e2d4b7", "#8b3a2b"]
];

const SHAPES_28 = [
  { group_en: "Classics & Gifts", group_pt: "Clássicos e Presentes", items: [
    ["star", "★ Star", "★ Estrela"], ["heart", "♥ Heart", "♥ Coração"], ["crown", "♛ Crown", "♛ Coroa"],
    ["diamond", "◆ Diamond", "◆ Diamante"], ["gift", "🎁 Gift Box", "🎁 Presente"], ["trophy", "🏆 Trophy", "🏆 Troféu"],
    ["balloon", "🎈 Balloon", "🎈 Balão"], ["cake", "🎂 Cake", "🎂 Bolo"], ["bow", "🎀 Ribbon Bow", "🎀 Laço"]
  ]},
  { group_en: "Nature & Sky", group_pt: "Natureza e Céu", items: [
    ["tree", "🌲 Pine Tree", "🌲 Pinheiro"], ["palm", "🌴 Palm Tree", "🌴 Palmeira"], ["crescent", "☾ Crescent", "☾ Lua Crescente"],
    ["sun", "☀ Sun", "☀ Sol"], ["cloud", "☁ Cloud", "☁ Nuvem"], ["bolt", "⚡ Lightning", "⚡ Raio"],
    ["snowflake", "❄ Snowflake", "❄ Floco de Neve"], ["flower", "✿ Flower", "✿ Flor"], ["butterfly", "🦋 Butterfly", "🦋 Borboleta"],
    ["paw", "🐾 Paw Print", "🐾 Patinha"]
  ]},
  { group_en: "Maker & Tech", group_pt: "Maker e Tech", items: [
    ["gear", "⚙ Gear Wheel", "⚙ Engrenagem"], ["wrench", "🔧 Wrench", "🔧 Chave Inglesa"], ["mini_rocket", "🚀 Mini Rocket", "🚀 Foguetinho"],
    ["gamepad", "🎮 Gamepad", "🎮 Controle Gamer"], ["music_note", "🎵 Music Note", "🎵 Nota Musical"], ["coffee", "☕ Coffee Mug", "☕ Xícara de Café"]
  ]},
  { group_en: "Architecture & Sea", group_pt: "Arquitetura e Mar", items: [
    ["arch", "⛩ Arch", "⛩ Arco"], ["turret", "🏰 Castle Tower", "🏰 Torre de Castelo"], ["anchor", "⚓ Anchor", "⚓ Âncora"]
  ]}
];

const CAT_PT = {
  "All": "Todos", "Vehicles": "Veículos", "Space": "Espaço", "Ships": "Navios",
  "Landmarks": "Monumentos", "Animals": "Animais", "Desk Gadgets": "Mesa & Úteis",
  "Gifts & Stands": "Presentes", "Blank": "Em Branco"
};

const I18N = {
  en: {
    undo: "↶ Undo", redo: "↷ Redo", export_stl: "Export STL",
    copy_guide: "Copy Guide", export_3mf: "Export / Load 3MF",
    s1_title: "Choose Model", s2_title: "Customize Parts", s3_title: "Assembly & Base",
    s4_title: "Style & Colors", s5_title: "Fit & Print",
    next_parts: "Next: Parts →", next_asm: "Next: Assembly →",
    next_look: "Next: Colors →", next_print: "Next: Print →",
    click_highlight: "Click any part to highlight in 3D",
    add_custom: "Add Custom Snap-In Parts (auto-slots Base)",
    add_word: "+ Add Word", add_shape: "+ Add Shape", add_image: "🖼 + Add Part from Image",
    invert: "Invert", how_together: "How it goes together (click to highlight)",
    base_wider: "Base Wider (+mm)", base_deeper: "Base Deeper (+mm)",
    model_size: "Model Size", stand_name: "Stand Name (3D Standing Letters)",
    quick_palettes: "Quick 2-Color Palettes", card_color: "Card Color (E1)",
    det_color: "Raised Detail (E2)", show_title: "Show Card Title Plate",
    title_height: "Title Letter Height", fit_tightness: "Fit Tightness (Snap Tolerance)",
    sprue_snap: "Snap-Out Sprue Gates", card_thick: "Card Thickness",
    det_height: "Raised Detail Height", printer_bed: "Printer Bed Size",
    fit_test_desc: "Unsure about your printer's snap tolerance? Print a 6-minute 5-slot Fit Test card (0.10–0.30 mm) first!",
    btn_fit_test: "📏 Print Fit Test Gauge (3MF)",
    vp_2d: "2D Flat Sprue Card Blueprint", vp_3d: "Interactive 3D Viewport (Drag to Orbit · Scroll to Zoom)",
    mode_asm: "Assembled", mode_exp: "Exploded", mode_flat: "Flat Card", explode_lbl: "Explode",
    p_snug: "Snug", p_norm: "Normal", p_loose: "Loose",
    p_easy: "Easy", p_strong: "Strong", p_thin: "Thin", p_sturdy: "Sturdy",
    p_low: "Low", p_raised: "Raised",
    ph_search: "🔍 Search 48 models...", ph_word: "Name or word...", ph_title: "Card Title...",
    parts_lbl: "parts", steps_lbl: "steps", colors_lbl: "2-Color", fit_lbl: "Fit",
    fits_bed: "✓ Fits", exceeds_bed: "⚠ Exceeds", reduce_hint: "(reduce Size %)",
    swap_lbl: "2-Color Swap @ Z =", ready_lbl: "Ready", oe_lbl: "0 open edges",
    bed_auto: "Auto — Active OrcaSlicer Printer",
    row_front: "Front", row_back: "Back",
    toast_3mf: "✓ 3MF exported successfully!", toast_stl: "✓ STL exported successfully!",
    toast_svg: "✓ SVG exported successfully!", toast_fit: "✓ 5-Slot Fit Test 3MF exported!",
    toast_copy: "✓ Assembly guide copied to clipboard!"
  },
  pt: {
    undo: "↶ Desfazer", redo: "↷ Refazer", export_stl: "Exportar STL",
    copy_guide: "Copiar Guia", export_3mf: "Exportar / Abrir 3MF",
    s1_title: "Escolher Modelo", s2_title: "Personalizar Peças", s3_title: "Montagem e Base",
    s4_title: "Estilo e Cores", s5_title: "Encaixe e Impressão",
    next_parts: "Próximo: Peças →", next_asm: "Próximo: Montagem →",
    next_look: "Próximo: Cores →", next_print: "Próximo: Impressão →",
    click_highlight: "Clique em qualquer peça para destacar no 3D",
    add_custom: "Adicionar Peças Extras (cria fenda na Base)",
    add_word: "+ Palavra", add_shape: "+ Forma", add_image: "🖼 + Peça de Imagem",
    invert: "Inverter", how_together: "Passo a passo de montagem (clique para destacar)",
    base_wider: "Base Mais Larga (+mm)", base_deeper: "Base Mais Funda (+mm)",
    model_size: "Tamanho do Modelo", stand_name: "Nome no Display (Letras 3D)",
    quick_palettes: "Paletas Rápidas (2 Cores)", card_color: "Cor do Card (E1)",
    det_color: "Relevo / Detalhes (E2)", show_title: "Mostrar Placa de Título",
    title_height: "Altura das Letras do Título", fit_tightness: "Folga de Encaixe",
    sprue_snap: "Hastes de Destaque (Sprue)", card_thick: "Espessura do Card",
    det_height: "Altura do Relevo (2ª Cor)", printer_bed: "Tamanho da Mesa",
    fit_test_desc: "Em dúvida sobre a folga da sua impressora? Imprima o Teste de Encaixe (5 fendas, 6 min) primeiro!",
    btn_fit_test: "📏 Imprimir Teste de Encaixe (3MF)",
    vp_2d: "Planta 2D do Kit Card (Mesa)", vp_3d: "Visualizador 3D Interativo (Arraste · Zoom)",
    mode_asm: "Montado", mode_exp: "Explodido", mode_flat: "Card Plano", explode_lbl: "Explodir",
    p_snug: "Justo", p_norm: "Normal", p_loose: "Folgado",
    p_easy: "Fácil", p_strong: "Forte", p_thin: "Fino", p_sturdy: "Robusto",
    p_low: "Baixo", p_raised: "Alto",
    ph_search: "🔍 Buscar entre 48 modelos...", ph_word: "Nome ou palavra...", ph_title: "Título do Card...",
    parts_lbl: "peças", steps_lbl: "passos", colors_lbl: "2 Cores", fit_lbl: "Folga",
    fits_bed: "✓ Cabe na mesa", exceeds_bed: "⚠ Passa da mesa", reduce_hint: "(reduza o Tamanho %)",
    swap_lbl: "Troca 2ª Cor @ Z =", ready_lbl: "Pronto", oe_lbl: "0 bordas abertas",
    bed_auto: "Auto — Impressora Ativa no OrcaSlicer",
    row_front: "Frente", row_back: "Trás",
    toast_3mf: "✓ 3MF exportado com sucesso!", toast_stl: "✓ STL exportado com sucesso!",
    toast_svg: "✓ SVG exportado com sucesso!", toast_fit: "✓ Teste de Encaixe 3MF exportado!",
    toast_copy: "✓ Guia de montagem copiado!"
  }
};

const STORAGE_KEY = "orca_kit_card_studio_v100";
let state = {
  kit_id: "eiffel_tower",
  card_thickness: 2.4,
  fit_clearance: 0.20,
  sprue_width: 1.2,
  detail_height: 0.8,
  model_scale: 100,
  bed_mm: 260,
  bed_mode: "auto",
  card_hex: "#d6c3a5",
  det_hex: "#5c4033",
  show_title: true,
  title_text: "",
  title_height: 7.5,
  custom_name: "",
  base_extra_w: 0,
  base_extra_d: 0,
  view_3d_mode: "assembled",
  explode_amount: 0.0,
  extra_parts: [],
  lang: "en"
};

let activeCat = "All";
let highlightPid = null;
let lastResult = null;
let previewTimer = null;
let undoStack = [];
let redoStack = [];

// 3D Camera
let camYaw = 0.62, camPitch = 0.48, camZoom = 1.0;
let isDrag = false, lastMx = 0, lastMy = 0;
let cached3D = null;
let activePrinter = null;

function pushUndo() {
  const snap = JSON.stringify(state);
  if (undoStack.length && undoStack[undoStack.length - 1] === snap) return;
  undoStack.push(snap);
  if (undoStack.length > 35) undoStack.shift();
  redoStack = [];
  updateUndoBtns();
}
function updateUndoBtns() {
  document.getElementById("btnUndo").disabled = undoStack.length <= 1;
  document.getElementById("btnRedo").disabled = redoStack.length === 0;
}
function saveLocal() {
  try {
    const slim = Object.assign({}, state, { extra_parts: state.extra_parts.filter(e => e.kind !== "image") });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(slim));
  } catch (e) {}
}
function loadLocal() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) Object.assign(state, JSON.parse(raw));
  } catch (e) {}
}

function sendHost(payload) {
  const msg = JSON.stringify(payload);
  if (window.orca && typeof window.orca.postMessage === "function") {
    window.orca.postMessage(msg);
  } else if (window.chrome && window.chrome.webview && typeof window.chrome.webview.postMessage === "function") {
    window.chrome.webview.postMessage(msg);
  } else if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.orca) {
    window.webkit.messageHandlers.orca.postMessage(msg);
  } else if (typeof window.postMessage === "function" && window.parent !== window) {
    window.parent.postMessage(msg, "*");
  }
}

function toggleStep(n) {
  document.querySelectorAll(".step-card").forEach(el => {
    const s = parseInt(el.getAttribute("data-step"), 10);
    const active = (s === n);
    el.classList.toggle("active", active);
    const ch = el.querySelector(".step-chev");
    if (ch) ch.textContent = active ? "▾" : "▸";
  });
}

function renderShapeDropdown() {
  const sel = document.getElementById("addShapeSel");
  if (!sel) return;
  const cur = sel.value || "star";
  const isPt = state.lang === "pt";
  sel.innerHTML = "";
  SHAPES_28.forEach(g => {
    const og = document.createElement("optgroup");
    og.label = isPt ? g.group_pt : g.group_en;
    g.items.forEach(([val, lblEn, lblPt]) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = isPt ? lblPt : lblEn;
      og.appendChild(opt);
    });
    sel.appendChild(og);
  });
  sel.value = cur;
}

function applyLang() {
  const dict = I18N[state.lang] || I18N.en;
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.getAttribute("data-i18n");
    if (dict[k]) el.textContent = dict[k];
  });
  const ks = document.getElementById("kitSearch");
  if (ks) ks.placeholder = dict.ph_search;
  const aw = document.getElementById("addWordInput");
  if (aw) aw.placeholder = dict.ph_word;
  const it = document.getElementById("inpTitle");
  if (it) it.placeholder = dict.ph_title;
  const oa = document.getElementById("optBedAuto");
  if (oa) {
    oa.textContent = activePrinter && activePrinter.name
      ? `Auto — ${activePrinter.name} (${activePrinter.bed_x}×${activePrinter.bed_y} mm)`
      : dict.bed_auto;
  }
  renderShapeDropdown();
  renderCatalog();
}

function renderCatalog() {
  const q = ((document.getElementById("kitSearch") && document.getElementById("kitSearch").value) || "").trim().toLowerCase();
  const cats = ["All", ...Array.from(new Set(KIT_CATALOG.map(k => k.category)))];
  const catRow = document.getElementById("catRow");
  catRow.innerHTML = "";
  cats.forEach(c => {
    const cnt = c === "All" ? KIT_CATALOG.length : KIT_CATALOG.filter(k => k.category === c).length;
    const b = document.createElement("button");
    b.className = "pill" + (c === activeCat ? " active" : "");
    const cLbl = (state.lang === "pt" && CAT_PT[c]) ? CAT_PT[c] : c;
    b.textContent = `${cLbl} (${cnt})`;
    b.onclick = () => { activeCat = c; renderCatalog(); };
    catRow.appendChild(b);
  });

  const grid = document.getElementById("kitGrid");
  grid.innerHTML = "";
  KIT_CATALOG.filter(k => {
    if (activeCat !== "All" && k.category !== activeCat) return false;
    if (!q) return true;
    return (k.name + " " + k.desc + " " + k.category).toLowerCase().includes(q);
  }).forEach(k => {
    const div = document.createElement("div");
    div.className = "kit-item" + (k.id === state.kit_id ? " selected" : "");
    div.innerHTML = `<div class="kit-top"><span class="kit-dot" style="background:${k.card_hex};box-shadow:inset 6px 0 0 ${k.det_hex};"></span><span class="kit-name">${k.name}</span></div><div class="kit-desc">${k.desc}</div>`;
    div.onclick = () => {
      pushUndo();
      state.kit_id = k.id;
      state.card_hex = k.card_hex;
      state.det_hex = k.det_hex;
      state.title_text = "";
      highlightPid = null;
      syncControlsFromState();
      renderCatalog();
      schedulePreview();
    };
    grid.appendChild(div);
  });
}

function renderPalettes() {
  const row = document.getElementById("paletteRow");
  row.innerHTML = "";
  PALETTES.forEach(([c1, c2]) => {
    const el = document.createElement("div");
    el.className = "pal-chip";
    el.title = c1 + " / " + c2;
    el.innerHTML = `<span style="background:${c1}"></span><span style="background:${c2}"></span>`;
    el.onclick = () => {
      pushUndo();
      state.card_hex = c1;
      state.det_hex = c2;
      syncControlsFromState();
      schedulePreview();
    };
    row.appendChild(el);
  });
}

function renderExtraList() {
  const box = document.getElementById("extraList");
  box.innerHTML = "";
  state.extra_parts.forEach((ex, i) => {
    const row = document.createElement("div");
    row.className = "extra-row";
    const lbl = ex.kind === "word" ? ("Word: " + ex.label) : (ex.kind === "image" ? ("Image: " + ex.label) : ("Shape: " + ex.shape));
    const head = document.createElement("div");
    head.className = "extra-head";
    const spLbl = document.createElement("span");
    spLbl.className = "extra-lbl";
    spLbl.textContent = `${lbl}${ex.pair ? " (×2)" : ""}${ex.rotate_90 ? " ↻" : ""}`;
    head.appendChild(spLbl);
    const acts = document.createElement("div");
    acts.className = "extra-acts";
    const dict = I18N[state.lang] || I18N.en;
    const isFront = (ex.row || (ex.kind === "word" ? "front" : "back")) === "front";
    const bRow = document.createElement("button");
    bRow.className = "btn btn-sm";
    bRow.textContent = isFront ? "▲" : "▼";
    bRow.title = isFront ? dict.row_front : dict.row_back;
    bRow.onclick = () => { pushUndo(); ex.row = isFront ? "back" : "front"; renderExtraList(); schedulePreview(true); };

    const bL = document.createElement("button");
    bL.className = "btn btn-sm";
    bL.textContent = "◀";
    bL.onclick = () => { pushUndo(); ex.dx = (ex.dx || 0) - 5; schedulePreview(true); };

    const bR = document.createElement("button");
    bR.className = "btn btn-sm";
    bR.textContent = "▶";
    bR.onclick = () => { pushUndo(); ex.dx = (ex.dx || 0) + 5; schedulePreview(true); };

    const bPair = document.createElement("button");
    bPair.className = "btn btn-sm" + (ex.pair ? " btn-teal" : "");
    bPair.textContent = "×2";
    bPair.onclick = () => { pushUndo(); ex.pair = !ex.pair; renderExtraList(); schedulePreview(true); };

    const bRot = document.createElement("button");
    bRot.className = "btn btn-sm" + (ex.rotate_90 ? " btn-teal" : "");
    bRot.textContent = "90°";
    bRot.onclick = () => { pushUndo(); ex.rotate_90 = !ex.rotate_90; renderExtraList(); schedulePreview(true); };

    const bDel = document.createElement("button");
    bDel.className = "btn btn-sm";
    bDel.textContent = "✕";
    bDel.onclick = () => { pushUndo(); state.extra_parts.splice(i, 1); renderExtraList(); schedulePreview(true); };

    const bSm = document.createElement("button");
    bSm.className = "btn btn-sm";
    bSm.textContent = "−";
    bSm.title = "Smaller";
    bSm.onclick = () => { pushUndo(); ex.scale = Math.max(0.6, +(Number(ex.scale || 1) - 0.12).toFixed(2)); schedulePreview(true); };

    const bLg = document.createElement("button");
    bLg.className = "btn btn-sm";
    bLg.textContent = "+";
    bLg.title = "Larger";
    bLg.onclick = () => { pushUndo(); ex.scale = Math.min(1.45, +(Number(ex.scale || 1) + 0.12).toFixed(2)); schedulePreview(true); };

    bDel.style.color = "var(--danger)";
    bDel.style.padding = "2px 6px";
    head.appendChild(bDel);
    acts.append(bRow, bL, bR, bSm, bLg, bPair, bRot);
    row.append(head, acts);
    box.appendChild(row);
  });
}

function syncSeg(groupId, val) {
  document.querySelectorAll("#" + groupId + " .seg-btn").forEach(b => {
    b.classList.toggle("active", Math.abs(parseFloat(b.dataset.val) - val) < 0.015);
  });
}

function syncControlsFromState() {
  const kit = KIT_CATALOG.find(k => k.id === state.kit_id) || KIT_CATALOG[0];
  document.getElementById("subStep1").textContent = kit.name;
  const _d4 = I18N[state.lang] || I18N.en;
  document.getElementById("subStep4").textContent = `${state.model_scale}% · ${_d4.colors_lbl}`;
  document.getElementById("subStep5").textContent = `${_d4.fit_lbl} ${state.fit_clearance.toFixed(2)}mm · ${state.card_thickness.toFixed(1)}mm`;

  document.getElementById("rngBaseW").value = state.base_extra_w;
  document.getElementById("valBaseW").textContent = state.base_extra_w + " mm";
  document.getElementById("rngBaseD").value = state.base_extra_d;
  document.getElementById("valBaseD").textContent = state.base_extra_d + " mm";
  document.getElementById("rngScale").value = state.model_scale;
  document.getElementById("valScale").textContent = state.model_scale + "%";
  document.getElementById("colCard").value = state.card_hex;
  document.getElementById("hexCard").value = state.card_hex;
  document.getElementById("colDet").value = state.det_hex;
  document.getElementById("hexDet").value = state.det_hex;
  document.getElementById("chkShowTitle").checked = !!state.show_title;
  document.getElementById("inpTitle").value = state.title_text || "";
  document.getElementById("rngTitleH").value = state.title_height;
  document.getElementById("valTitleH").textContent = Number(state.title_height).toFixed(1) + " mm";
  document.getElementById("selBed").value = state.bed_mode === "auto" ? "auto" : String(state.bed_mm);
  document.getElementById("langSel").value = state.lang;

  const isStand = state.kit_id.endsWith("_stand") || state.kit_id === "card_holder" || state.kit_id === "trophy_cup";
  document.getElementById("customNameField").style.display = isStand ? "block" : "none";
  document.getElementById("inpCustomName").value = state.custom_name || "";

  syncSeg("grpFit", state.fit_clearance);
  syncSeg("grpSprue", state.sprue_width);
  syncSeg("grpThick", state.card_thickness);
  syncSeg("grpDetH", state.detail_height);

  document.getElementById("btnModeAsm").className = "btn btn-sm" + (state.view_3d_mode === "assembled" ? " btn-teal" : "");
  document.getElementById("btnModeExp").className = "btn btn-sm" + (state.view_3d_mode === "exploded" ? " btn-teal" : "");
  document.getElementById("btnModeFlat").className = "btn btn-sm" + (state.view_3d_mode === "flat" ? " btn-teal" : "");
  document.getElementById("explodeOverlay").style.display = (state.view_3d_mode === "exploded") ? "flex" : "none";
  document.getElementById("rngExplode").value = Math.round((state.explode_amount || 0.8) * 100);
  document.getElementById("valExplode").textContent = Math.round((state.explode_amount || 0.8) * 100) + "%";

  renderExtraList();
  applyLang();
}

function schedulePreview(immediate) {
  saveLocal();
  if (previewTimer) clearTimeout(previewTimer);
  document.getElementById("spin2d").classList.add("show");
  previewTimer = setTimeout(() => {
    sendHost({ action: "preview", params: state });
  }, immediate ? 10 : 110);
}

function triggerDownload(b64, filename, mime) {
  try {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const blob = new Blob([bytes], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2500);
  } catch (e) {}
}

let toastTimer = null;
function showToast(text, isErr = false) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = text;
  el.classList.toggle("err", !!isErr);
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 4200);
}

function handleHostMessage(raw) {
  let msg = raw;
  if (typeof raw === "string") {
    try { msg = JSON.parse(raw); } catch (e) { return; }
  }
  if (!msg || typeof msg !== "object") return;
  document.getElementById("spin2d").classList.remove("show");

  const dToast = I18N[state.lang] || I18N.en;
  if (!msg.ok) {
    const errTxt = "Error: " + (msg.error || "Unknown error");
    document.getElementById("statMsg").textContent = errTxt;
    showToast(errTxt, true);
    return;
  }

  if (msg.download_format === "3mf" && msg.b64_3mf) {
    const fname = msg.filename || "kit_card.3mf";
    triggerDownload(msg.b64_3mf, fname, "application/vnd.ms-package.3dmanufacturing-3dmodel+xml");
    const lbl = /fit_test/i.test(fname) ? dToast.toast_fit : dToast.toast_3mf;
    const fullMsg = `${lbl} (${fname})`;
    document.getElementById("statMsg").textContent = fullMsg;
    showToast(fullMsg);
  } else if (msg.download_format === "stl" && msg.b64_stl) {
    const fname = (msg.filename || "kit_card.3mf").replace(/\.3mf$/i, ".stl");
    triggerDownload(msg.b64_stl, fname, "application/sla");
    const fullMsg = `${dToast.toast_stl} (${fname})`;
    document.getElementById("statMsg").textContent = fullMsg;
    showToast(fullMsg);
  } else if (msg.download_format === "svg" && msg.b64_svg) {
    const fname = (msg.filename || "kit_card.3mf").replace(/\.3mf$/i, ".svg");
    triggerDownload(msg.b64_svg, fname, "image/svg+xml");
    const fullMsg = `${dToast.toast_svg} (${fname})`;
    document.getElementById("statMsg").textContent = fullMsg;
    showToast(fullMsg);
  }

  if (msg.blueprint_png) {
    lastResult = msg;
    document.getElementById("bpImg").src = msg.blueprint_png;
    cached3D = msg.preview_3d || null;
    draw3D();

    const d = I18N[state.lang] || I18N.en;
    if (msg.active_printer && msg.active_printer.bed_min) {
      activePrinter = msg.active_printer;
      const oa = document.getElementById("optBedAuto");
      if (oa) oa.textContent = `Auto — ${activePrinter.name} (${activePrinter.bed_x}×${activePrinter.bed_y} mm)`;
      const ph = document.getElementById("printerDetectedHint");
      if (ph) ph.textContent = `🖨 ${activePrinter.name} · ${activePrinter.bed_x} × ${activePrinter.bed_y} mm`;
    }
    const m = msg.meta || {};
    document.getElementById("subStep2").textContent = `${m.part_count || 0} ${d.parts_lbl}`;
    document.getElementById("subStep3").textContent = `${(msg.steps || []).length} ${d.steps_lbl}`;
    document.getElementById("statDims").textContent = `${m.card_w_mm} × ${m.card_h_mm} × ${m.total_z_mm} mm`;
    document.getElementById("statParts").textContent = `${m.part_count} ${d.parts_lbl}`;
    document.getElementById("statGrams").textContent = `~${m.grams_pla} g PLA`;
    document.getElementById("statTris").textContent = `${(msg.triangles || 0).toLocaleString()} tris`;
    document.getElementById("statSwap").textContent = `${d.swap_lbl} ${Number(m.swap_z_mm || 2.4).toFixed(2)} mm`;
    if (!msg.download_format) document.getElementById("statMsg").textContent = msg.status_note || `${d.ready_lbl} · ${msg.elapsed_ms} ms (${d.oe_lbl})`;

    const bb = document.getElementById("bedBadge");
    const bedLbl = (activePrinter && state.bed_mode === "auto") ? `${activePrinter.name} (${m.bed_mm}mm)` : `${m.bed_mm}mm`;
    if (m.fits_bed) {
      bb.className = "stat-ok";
      bb.textContent = `${d.fits_bed} ${bedLbl}`;
    } else {
      bb.className = "stat-warn";
      bb.textContent = `${d.exceeds_bed} ${bedLbl} ${d.reduce_hint}`;
    }

    // Populate Parts Chips
    const pc = document.getElementById("partChips");
    pc.innerHTML = "";
    (msg.parts || []).forEach(p => {
      const ch = document.createElement("button");
      ch.className = "part-chip" + (highlightPid === p.pid ? " hl" : "");
      ch.textContent = p.name;
      ch.onclick = () => {
        highlightPid = (highlightPid === p.pid) ? null : p.pid;
        updateHighlightUI();
        draw3D();
      };
      pc.appendChild(ch);
    });

    // Populate Assembly Steps
    const sl = document.getElementById("asmStepList");
    sl.innerHTML = "";
    (msg.steps || []).forEach(s => {
      const row = document.createElement("div");
      row.className = "asm-step" + (highlightPid === s.pid ? " hl" : "");
      row.innerHTML = `<span class="asm-badge">${s.idx}</span><span>${s.text}</span>`;
      row.onclick = () => {
        highlightPid = (highlightPid === s.pid) ? null : s.pid;
        updateHighlightUI();
        draw3D();
      };
      sl.appendChild(row);
    });
  } else if (msg.status_note) {
    document.getElementById("statMsg").textContent = msg.status_note;
  }
}

function updateHighlightUI() {
  if (!lastResult) return;
  const parts = lastResult.parts || [];
  document.querySelectorAll("#partChips .part-chip").forEach((el, i) => {
    el.classList.toggle("hl", parts[i] && parts[i].pid === highlightPid);
  });
  const steps = lastResult.steps || [];
  document.querySelectorAll("#asmStepList .asm-step").forEach((el, i) => {
    el.classList.toggle("hl", steps[i] && steps[i].pid === highlightPid);
  });
}

// ---------------------------------------------------------------------------
// Interactive 3D Canvas2D Software Renderer (Directional Shading + Highlight)
// ---------------------------------------------------------------------------
function hexToRgbArr(hex) {
  const h = (hex || "#e9dcc3").replace("#", "");
  if (h.length !== 6) return [220, 210, 190];
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

function draw3D() {
  const cv = document.getElementById("cv3d");
  if (!cv) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const w = Math.max(200, cv.clientWidth);
  const h = Math.max(200, cv.clientHeight);
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
    cv.width = Math.round(w * dpr);
    cv.height = Math.round(h * dpr);
  }
  const ctx = cv.getContext("2d");
  ctx.save();
  ctx.scale(dpr, dpr);

  // Clean studio dark gradient backdrop
  const grd = ctx.createRadialGradient(w * 0.5, h * 0.42, 20, w * 0.5, h * 0.5, Math.max(w, h) * 0.72);
  grd.addColorStop(0, "#1e293b");
  grd.addColorStop(1, "#0b1120");
  ctx.fillStyle = grd;
  ctx.fillRect(0, 0, w, h);

  if (!cached3D || !cached3D.verts || !cached3D.tris || !cached3D.verts.length) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "13px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Generating 3D Kit Card...", w * 0.5, h * 0.5);
    ctx.restore();
    return;
  }

  const verts = cached3D.verts;
  const tris = cached3D.tris;
  const cols = cached3D.colors || [];
  const pids = cached3D.pids || [];
  const rad = Math.max(15, cached3D.radius || 80);

  const cy = Math.cos(camYaw), sy = Math.sin(camYaw);
  const cp = Math.cos(camPitch), sp = Math.sin(camPitch);
  const scale = (Math.min(w, h) * 0.42 * camZoom) / rad;
  const cx = w * 0.5, cyScreen = h * 0.54;

  // Draw subtle ground grid on Z = -rad*0.35
  const projPt = (x, y, z) => {
    const x1 = x * cy - y * sy;
    const y1 = x * sy + y * cy;
    const y2 = y1 * cp - z * sp;
    const z2 = y1 * sp + z * cp;
    return [cx + x1 * scale, cyScreen - z2 * scale, y2];
  };

  // Floor grid
  ctx.strokeStyle = "rgba(148, 163, 184, 0.12)";
  ctx.lineWidth = 1;
  const gSpan = rad * 1.15;
  const gStep = gSpan / 4;
  const gz = -rad * 0.25;
  ctx.beginPath();
  for (let i = -4; i <= 4; i++) {
    const p1 = projPt(i * gStep, -gSpan, gz);
    const p2 = projPt(i * gStep, gSpan, gz);
    ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
    const p3 = projPt(-gSpan, i * gStep, gz);
    const p4 = projPt(gSpan, i * gStep, gz);
    ctx.moveTo(p3[0], p3[1]); ctx.lineTo(p4[0], p4[1]);
  }
  ctx.stroke();

  // Transform vertices
  const nV = verts.length / 3;
  const px = new Float32Array(nV);
  const py = new Float32Array(nV);
  const pz = new Float32Array(nV);
  const rx = new Float32Array(nV);
  const ry = new Float32Array(nV);
  const rz = new Float32Array(nV);

  for (let i = 0; i < nV; i++) {
    const x = verts[i * 3], y = verts[i * 3 + 1], z = verts[i * 3 + 2];
    const x1 = x * cy - y * sy;
    const y1 = x * sy + y * cy;
    const y2 = y1 * cp - z * sp;
    const z2 = y1 * sp + z * cp;
    rx[i] = x1; ry[i] = y2; rz[i] = z2;
    px[i] = cx + x1 * scale;
    py[i] = cyScreen - z2 * scale;
    pz[i] = y2;
  }

  // Dual-light studio rig (frontal key + soft fill) so vertical & flat parts both pop cleanly
  const lx1 = 0.35, ly1 = -0.78, lz1 = 0.52;
  const lx2 = -0.55, ly2 = -0.55, lz2 = 0.62;
  const nT = tris.length / 3;
  const drawList = [];
  const rgbCache = {};

  for (let t = 0; t < nT; t++) {
    const i0 = tris[t * 3], i1 = tris[t * 3 + 1], i2 = tris[t * 3 + 2];
    const ax = rx[i1] - rx[i0], ay = ry[i1] - ry[i0], az = rz[i1] - rz[i0];
    const bx = rx[i2] - rx[i0], by = ry[i2] - ry[i0], bz = rz[i2] - rz[i0];
    const nx = ay * bz - az * by;
    const ny = az * bx - ax * bz;
    const nz = ax * by - ay * bx;
    // Backface cull (viewer looks toward +Y in rotated coords)
    if (ny > 0) continue;
    const nlen = Math.hypot(nx, ny, nz) || 1;
    const ndl1 = Math.max(0, (nx * lx1 + ny * ly1 + nz * lz1) / nlen);
    const ndl2 = Math.max(0, (nx * lx2 + ny * ly2 + nz * lz2) / nlen);
    const shade = Math.min(1.08, 0.48 + 0.44 * ndl1 + 0.22 * ndl2);
    const depth = (pz[i0] + pz[i1] + pz[i2]) / 3;
    drawList.push([depth, i0, i1, i2, shade, cols[t] || "#e9dcc3", pids[t] || ""]);
  }

  drawList.sort((a, b) => b[0] - a[0]);

  for (let k = 0; k < drawList.length; k++) {
    const item = drawList[k];
    const i0 = item[1], i1 = item[2], i2 = item[3], sh = item[4], col = item[5], pid = item[6];
    let rgb = rgbCache[col];
    if (!rgb) { rgb = hexToRgbArr(col); rgbCache[col] = rgb; }
    let r = rgb[0], g = rgb[1], b = rgb[2];
    if (highlightPid) {
      if (pid === highlightPid) {
        r = Math.min(255, Math.round(r * 0.45 + 250 * 0.55));
        g = Math.min(255, Math.round(g * 0.45 + 204 * 0.55));
        b = Math.min(255, Math.round(b * 0.45 + 21 * 0.55));
      } else {
        r = Math.round(r * 0.48); g = Math.round(g * 0.48); b = Math.round(b * 0.48);
      }
    }
    const fill = `rgb(${Math.min(255, Math.round(r * sh))},${Math.min(255, Math.round(g * sh))},${Math.min(255, Math.round(b * sh))})`;
    ctx.fillStyle = fill;
    ctx.strokeStyle = fill;
    ctx.lineWidth = 0.55;
    ctx.beginPath();
    ctx.moveTo(px[i0], py[i0]);
    ctx.lineTo(px[i1], py[i1]);
    ctx.lineTo(px[i2], py[i2]);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// Event Wiring
// ---------------------------------------------------------------------------
function bindSeg(groupId, prop) {
  document.querySelectorAll("#" + groupId + " .seg-btn").forEach(b => {
    b.onclick = () => {
      pushUndo();
      state[prop] = parseFloat(b.dataset.val);
      syncControlsFromState();
      schedulePreview();
    };
  });
}

function wireEvents() {
  bindSeg("grpFit", "fit_clearance");
  bindSeg("grpSprue", "sprue_width");
  bindSeg("grpThick", "card_thickness");
  bindSeg("grpDetH", "detail_height");

  document.getElementById("rngBaseW").oninput = e => {
    state.base_extra_w = parseFloat(e.target.value);
    document.getElementById("valBaseW").textContent = state.base_extra_w + " mm";
    schedulePreview();
  };
  document.getElementById("rngBaseD").oninput = e => {
    state.base_extra_d = parseFloat(e.target.value);
    document.getElementById("valBaseD").textContent = state.base_extra_d + " mm";
    schedulePreview();
  };
  document.getElementById("rngScale").oninput = e => {
    state.model_scale = parseFloat(e.target.value);
    document.getElementById("valScale").textContent = state.model_scale + "%";
    const _d4 = I18N[state.lang] || I18N.en;
  document.getElementById("subStep4").textContent = `${state.model_scale}% · ${_d4.colors_lbl}`;
    schedulePreview();
  };
  document.getElementById("rngTitleH").oninput = e => {
    state.title_height = parseFloat(e.target.value);
    document.getElementById("valTitleH").textContent = state.title_height.toFixed(1) + " mm";
    schedulePreview();
  };
  document.getElementById("chkShowTitle").onchange = e => {
    pushUndo(); state.show_title = e.target.checked; schedulePreview();
  };
  document.getElementById("inpTitle").oninput = e => {
    state.title_text = e.target.value; schedulePreview();
  };
  document.getElementById("inpCustomName").oninput = e => {
    state.custom_name = e.target.value; schedulePreview();
  };
  document.getElementById("colCard").oninput = e => {
    state.card_hex = e.target.value; document.getElementById("hexCard").value = state.card_hex; schedulePreview();
  };
  document.getElementById("hexCard").onchange = e => {
    if (/^#[0-9a-fA-F]{6}$/.test(e.target.value)) {
      pushUndo(); state.card_hex = e.target.value; document.getElementById("colCard").value = state.card_hex; schedulePreview();
    }
  };
  document.getElementById("colDet").oninput = e => {
    state.det_hex = e.target.value; document.getElementById("hexDet").value = state.det_hex; schedulePreview();
  };
  document.getElementById("hexDet").onchange = e => {
    if (/^#[0-9a-fA-F]{6}$/.test(e.target.value)) {
      pushUndo(); state.det_hex = e.target.value; document.getElementById("colDet").value = state.det_hex; schedulePreview();
    }
  };
  document.getElementById("selBed").onchange = e => {
    pushUndo();
    if (e.target.value === "auto") { state.bed_mode = "auto"; if (activePrinter) state.bed_mm = activePrinter.bed_min; }
    else { state.bed_mode = "manual"; state.bed_mm = parseFloat(e.target.value); }
    schedulePreview(true);
  };
  document.getElementById("kitSearch").oninput = () => renderCatalog();
  document.getElementById("langSel").onchange = e => {
    state.lang = e.target.value; syncControlsFromState(); if (lastResult) handleHostMessage(lastResult); saveLocal();
  };

  // Add Word / Shape / Image
  document.getElementById("btnAddWord").onclick = () => {
    const txt = (document.getElementById("addWordInput").value || "").trim();
    if (!txt) return;
    pushUndo();
    state.extra_parts.push({ kind: "word", label: txt, pair: false, rotate_90: false });
    document.getElementById("addWordInput").value = "";
    renderExtraList();
    schedulePreview(true);
  };
  document.getElementById("btnAddShape").onclick = () => {
    const sh = document.getElementById("addShapeSel").value;
    pushUndo();
    state.extra_parts.push({ kind: "shape", shape: sh, label: sh, pair: false, rotate_90: false });
    renderExtraList();
    schedulePreview(true);
  };
  document.getElementById("btnAddImg").onclick = () => document.getElementById("addImgFile").click();
  document.getElementById("addImgFile").onchange = e => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = ev => {
      const img = new Image();
      img.onload = () => {
        const maxDim = 96;
        const sc = Math.min(maxDim / img.width, maxDim / img.height, 1);
        const tw = Math.max(16, Math.round(img.width * sc));
        const th = Math.max(16, Math.round(img.height * sc));
        const c = document.createElement("canvas");
        c.width = tw; c.height = th;
        const cx2 = c.getContext("2d");
        cx2.fillStyle = "#ffffff";
        cx2.fillRect(0, 0, tw, th);
        cx2.drawImage(img, 0, 0, tw, th);
        const idata = cx2.getImageData(0, 0, tw, th).data;
        const gray = new Uint8Array(tw * th);
        for (let i = 0; i < tw * th; i++) {
          const a = idata[i * 4 + 3] / 255;
          const lum = 0.299 * idata[i * 4] + 0.587 * idata[i * 4 + 1] + 0.114 * idata[i * 4 + 2];
          gray[i] = Math.round(lum * a + 255 * (1 - a));
        }
        let bin = "";
        for (let i = 0; i < gray.length; i++) bin += String.fromCharCode(gray[i]);
        pushUndo();
        state.extra_parts.push({
          kind: "image",
          label: file.name.replace(/\.[^.]+$/, "").slice(0, 14),
          img_gray_b64: btoa(bin),
          img_w: tw, img_h: th,
          invert: document.getElementById("chkImgInvert").checked,
          pair: false, rotate_90: false
        });
        renderExtraList();
        schedulePreview(true);
      };
      img.src = ev.target.result;
    };
    reader.readAsDataURL(file);
    e.target.value = "";
  };

  // 3D Mode Buttons
  const setMode = (m) => {
    state.view_3d_mode = m;
    if (m === "exploded" && (!state.explode_amount || state.explode_amount < 0.1)) state.explode_amount = 0.8;
    if (m === "flat") { camYaw = 0.0; camPitch = 1.25; }
    else { camYaw = 0.62; camPitch = 0.48; }
    syncControlsFromState();
    schedulePreview(true);
  };
  document.getElementById("btnModeAsm").onclick = () => setMode("assembled");
  document.getElementById("btnModeExp").onclick = () => setMode("exploded");
  document.getElementById("btnModeFlat").onclick = () => setMode("flat");
  document.getElementById("btnResetCam").onclick = () => {
    camYaw = state.view_3d_mode === "flat" ? 0.0 : 0.62;
    camPitch = state.view_3d_mode === "flat" ? 1.25 : 0.48;
    camZoom = 1.0;
    draw3D();
  };
  document.getElementById("rngExplode").oninput = e => {
    state.explode_amount = parseFloat(e.target.value) / 100.0;
    document.getElementById("valExplode").textContent = e.target.value + "%";
    schedulePreview();
  };

  // Orbit & Zoom
  const cv = document.getElementById("cv3d");
  cv.onmousedown = e => { isDrag = true; lastMx = e.clientX; lastMy = e.clientY; };
  window.addEventListener("mouseup", () => { isDrag = false; });
  window.addEventListener("mousemove", e => {
    if (!isDrag) return;
    camYaw += (e.clientX - lastMx) * 0.012;
    camPitch = Math.max(-1.45, Math.min(1.45, camPitch + (e.clientY - lastMy) * 0.012));
    lastMx = e.clientX; lastMy = e.clientY;
    draw3D();
  });
  cv.addEventListener("wheel", e => {
    e.preventDefault();
    camZoom = Math.max(0.45, Math.min(2.8, camZoom * (e.deltaY > 0 ? 0.92 : 1.09)));
    draw3D();
  }, { passive: false });
  window.addEventListener("resize", () => draw3D());

  // Undo / Redo
  document.getElementById("btnUndo").onclick = () => {
    if (undoStack.length <= 1) return;
    redoStack.push(undoStack.pop());
    state = JSON.parse(undoStack[undoStack.length - 1]);
    syncControlsFromState(); renderCatalog(); schedulePreview(true); updateUndoBtns();
  };
  document.getElementById("btnRedo").onclick = () => {
    if (!redoStack.length) return;
    const nxt = redoStack.pop();
    undoStack.push(nxt);
    state = JSON.parse(nxt);
    syncControlsFromState(); renderCatalog(); schedulePreview(true); updateUndoBtns();
  };
  window.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); document.getElementById("btnUndo").click(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") { e.preventDefault(); document.getElementById("btnRedo").click(); }
  });

  // Exports & Fit Test
  document.getElementById("btnExport3mf").onclick = () => {
    document.getElementById("spin2d").classList.add("show");
    sendHost({ action: "export_3mf", params: state });
  };
  document.getElementById("btnExportStl").onclick = () => {
    document.getElementById("spin2d").classList.add("show");
    sendHost({ action: "export_stl", params: state });
  };
  document.getElementById("btnExportSvg").onclick = () => {
    document.getElementById("spin2d").classList.add("show");
    sendHost({ action: "export_svg", params: state });
  };
  document.getElementById("btnFitTest").onclick = () => {
    document.getElementById("spin2d").classList.add("show");
    sendHost({ action: "fit_test", params: state });
  };
  document.getElementById("btnCopyGuide").onclick = () => {
    if (lastResult && lastResult.guide_text && navigator.clipboard) {
      navigator.clipboard.writeText(lastResult.guide_text).then(() => {
        const d = I18N[state.lang] || I18N.en;
        document.getElementById("statMsg").textContent = d.toast_copy;
        showToast(d.toast_copy);
      });
    }
  };
}

// Host listeners
window.addEventListener("message", ev => handleHostMessage(ev.data));
if (window.chrome && window.chrome.webview) {
  window.chrome.webview.addEventListener("message", ev => handleHostMessage(ev.data));
}
if (window.orca && typeof window.orca.onMessage === "function") {
  window.orca.onMessage(handleHostMessage);
}

loadLocal();
pushUndo();
renderCatalog();
renderPalettes();
syncControlsFromState();
wireEvents();
setTimeout(() => schedulePreview(true), 80);
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# OrcaSlicer 2.5+ Plugin Registration (@orca.plugin + Pages + Script)
# ---------------------------------------------------------------------------
_ENGINE = KitCardEngine()
_DOCK_HANDLE: Any = None


def get_html() -> str:
    return build_ui_html()


def get_ui() -> str:
    return get_html()


def _read_active_orca_printer() -> Optional[Dict[str, Any]]:
    """Reads the live active printer name & real printable_area bed size from OrcaSlicer 2.5+."""
    if not orca or not hasattr(orca, "host") or not hasattr(orca.host, "preset_bundle"):
        return None
    try:
        bundle = orca.host.preset_bundle()
        if not bundle or not hasattr(bundle, "full_config_value"):
            return None
        pa = bundle.full_config_value("printable_area")
        pts: List[Tuple[float, float]] = []
        if isinstance(pa, (list, tuple)):
            for item in pa:
                s = str(item).strip()
                if "x" in s.lower():
                    xs, ys = s.lower().split("x", 1)
                    pts.append((float(xs), float(ys)))
        elif isinstance(pa, str) and "x" in pa.lower():
            for tok in pa.replace(";", ",").split(","):
                tok = tok.strip()
                if "x" in tok.lower():
                    xs, ys = tok.lower().split("x", 1)
                    pts.append((float(xs), float(ys)))
        if not pts:
            return None
        xs_all = [p[0] for p in pts]
        ys_all = [p[1] for p in pts]
        bx = int(round(max(xs_all) - min(xs_all)))
        by = int(round(max(ys_all) - min(ys_all)))
        if bx < 100 or by < 100:
            return None
        pname = ""
        for k in ("printer_model", "printer_settings_id", "printer_variant"):
            try:
                v = bundle.full_config_value(k)
                if v:
                    pname = str(v).strip()
                    break
            except Exception:
                pass
        return {"name": pname or "Active Printer", "bed_x": bx, "bed_y": by, "bed_min": min(bx, by)}
    except Exception:
        return None


def _dispatch_message(raw: Any, post_fn: Any) -> Dict[str, Any]:
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        action = str(data.get("action") or "preview")
        params = dict(data.get("params") or {})
        active_prn = _read_active_orca_printer()
        if active_prn and str(params.get("bed_mode") or "auto") == "auto":
            params["bed_mm"] = float(active_prn["bed_min"])

        if action == "fit_test":
            res = _ENGINE.generate_fit_test(params)
            res["download_format"] = "3mf"
            res["status_note"] = (
                f"Exported 5-Slot Fit Test 3MF ({res['triangles']:,} tris, {res['open_edges']} open edges)!"
            )
        elif action in ("export_3mf", "export_stl", "export_svg"):
            res = _ENGINE.generate(params, for_export=True)
            fmt_map = {"export_3mf": "3mf", "export_stl": "stl", "export_svg": "svg"}
            res["download_format"] = fmt_map[action]
            res["status_note"] = (
                f"Exported watertight {res['download_format'].upper()} "
                f"({res['triangles']:,} tris, {res['open_edges']} open edges)!"
            )
        else:
            res = _ENGINE.generate(params, for_export=False)
    except Exception as exc:
        res = {"ok": False, "error": str(exc)}
    if active_prn and isinstance(res, dict):
        res["active_printer"] = active_prn
    try:
        post_fn(res)
    except Exception:
        pass
    return res


def _open_or_show_dock() -> Any:
    global _DOCK_HANDLE
    if _DOCK_HANDLE is not None:
        try:
            _DOCK_HANDLE.show()
            return _DOCK_HANDLE
        except Exception:
            _DOCK_HANDLE = None
    ui = getattr(orca, "ui", None) if orca else None
    if ui is None or not hasattr(ui, "create_dock_panel"):
        return None

    def _on_msg(raw: Any) -> None:
        post_fn = (
            (lambda m: _DOCK_HANDLE.post(json.dumps(m)))
            if (_DOCK_HANDLE is not None and hasattr(_DOCK_HANDLE, "post"))
            else (lambda _m: None)
        )
        _dispatch_message(raw, post_fn)

    def _on_close() -> None:
        global _DOCK_HANDLE
        _DOCK_HANDLE = None

    _DOCK_HANDLE = ui.create_dock_panel(
        html=get_html(),
        title=f"{PLUGIN_NAME} v{PLUGIN_VERSION}",
        width=1180,
        height=760,
        on_message=_on_msg,
        on_close=_on_close,
        dock="right",
    )
    return _DOCK_HANDLE


def _close_dock() -> None:
    global _DOCK_HANDLE
    if _DOCK_HANDLE is not None:
        try:
            _DOCK_HANDLE.close()
        except Exception:
            pass
        _DOCK_HANDLE = None


_ScriptBase = getattr(getattr(orca, "script", None), "ScriptPluginCapabilityBase", object) if orca else object
_PagesBase = getattr(getattr(orca, "pages", None), "PagesPluginCapabilityBase", object) if orca else object
_PluginBase = getattr(orca, "base", object) if orca else object


class KitCardPageCapability(_PagesBase):
    def get_name(self) -> str:
        return PLUGIN_NAME

    def has_config_ui(self) -> bool:
        return False

    def get_ui(self) -> str:
        return get_html()

    def get_html(self) -> str:
        return get_html()

    def on_message(self, raw: Any) -> None:
        post_fn = (lambda m: self.post_message(json.dumps(m))) if hasattr(self, "post_message") else (lambda _m: None)
        _dispatch_message(raw, post_fn)


class KitCardScriptCapability(_ScriptBase):
    def get_name(self) -> str:
        return PLUGIN_NAME

    def on_unload(self) -> None:
        _close_dock()

    def execute(self) -> Any:
        if not orca:
            _run_self_tests()
            return None
        _open_or_show_dock()
        return orca.ExecutionResult.success(f"{PLUGIN_NAME} v{PLUGIN_VERSION} ready.")


if orca and hasattr(orca, "plugin"):
    @orca.plugin
    class OrcaKitCardStudioPlugin(_PluginBase):
        def register_capabilities(self) -> None:
            orca.register_capability(KitCardScriptCapability)
            orca.register_capability(KitCardPageCapability)


# ---------------------------------------------------------------------------
# Offline Self-Test Suite (All 13 Kits + Extra Word/Shape/Image + Fit Test)
# ---------------------------------------------------------------------------
def _run_self_tests() -> None:
    eng = KitCardEngine()
    for kit in KIT_CATALOG:
        res = eng.generate({"kit_id": kit["id"], "card_hex": kit["card_hex"], "det_hex": kit["det_hex"]}, for_export=True)
        assert res.get("ok"), f"Failed {kit['id']}: {res}"
        assert res["open_edges"] == 0, f"Open edges in {kit['id']}: {res['open_edges']}"
        assert res["triangles"] > 200, f"Too few triangles in {kit['id']}"
        assert len(res.get("b64_3mf", "")) > 400
        assert len(res.get("b64_stl", "")) > 400
        assert len(res.get("b64_svg", "")) > 200
        json.dumps(res["preview_3d"])
        m = res["meta"]
        print(
            f"PASS {kit['id']:16s} -> {m['card_w_mm']:5.1f}x{m['card_h_mm']:5.1f}mm | "
            f"parts={m['part_count']:2d} | {m['grams_pla']:4.1f}g | tris={res['triangles']:5d} | "
            f"oe={res['open_edges']} | {res['elapsed_ms']:5.1f}ms"
        )

    # Extra Word + Pair Shape + Custom Image Silhouette Test
    yy, xx = np.mgrid[0:48, 0:48]
    img = np.full((48, 48), 255, dtype=np.uint8)
    mask = ((xx - 24) ** 2 + (yy - 24) ** 2 <= 16 ** 2) & (((xx - 30) ** 2 + (yy - 20) ** 2 >= 12 ** 2))
    img[mask] = 20
    r_ex = eng.generate(
        {
            "kit_id": "eiffel_tower",
            "extra_parts": [
                {"kind": "word", "label": "ORCA"},
                {"kind": "shape", "shape": "star", "pair": True},
                {"kind": "image", "label": "Moon", "img_gray_b64": base64.b64encode(img.tobytes()).decode("ascii"), "img_w": 48, "img_h": 48},
            ],
        },
        for_export=True,
    )
    assert r_ex.get("ok") and r_ex["open_edges"] == 0
    print(f"PASS custom_addons    -> parts={r_ex['meta']['part_count']:2d} | tris={r_ex['triangles']:5d} | oe={r_ex['open_edges']} | {r_ex['elapsed_ms']:5.1f}ms")

    # 5-Slot Fit Test Gauge
    ft = eng.generate_fit_test({"card_thickness": 2.4})
    assert ft.get("ok") and ft["open_edges"] == 0 and len(ft.get("b64_3mf", "")) > 400
    print(f"PASS fit_test         -> {ft['filename']} | tris={ft['triangles']:5d} | oe={ft['open_edges']} | {ft['elapsed_ms']:5.1f}ms")
    print("ALL 50 ORCA KIT CARD STUDIO v1.0.0 TESTS PASSED (0 OPEN EDGES, JSON-SAFE 3D)!")


if __name__ == "__main__":
    _run_self_tests()
