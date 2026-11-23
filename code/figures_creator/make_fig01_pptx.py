"""Builds output/fig01_problem_diagram.pptx: annotated schematic of Fig. 1 (pole-sway misalignment)."""
import math
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE as DASH
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# Okabe-Ito palette, consistent with the data figures
BLUE = RGBColor(0x00, 0x72, 0xB2)
SKY = RGBColor(0x56, 0xB4, 0xE9)
VERM = RGBColor(0xD5, 0x5E, 0x00)
GREEN = RGBColor(0x00, 0x9E, 0x73)
DARK = RGBColor(0x26, 0x26, 0x26)
GRAY = RGBColor(0x8C, 0x8C, 0x8C)
LIGHT = RGBColor(0xD9, 0xD9, 0xD9)
POLE = RGBColor(0x9A, 0x9A, 0x9A)
NAVY = RGBColor(0x2F, 0x4B, 0x6E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PANEL_BG = RGBColor(0xF4, 0xF7, 0xFA)

TEXT_FONT = "Calibri"
MATH_FONT = "Times New Roman"
UPRIGHT = set("Δ0123456789")
U = 1000  # freeform local units per inch

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
S = slide.shapes


# ---------------------------------------------------------------- helpers
def _set_alpha(shape, alpha):
    clr = shape._element.spPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
    etree.SubElement(clr, qn("a:alpha")).set("val", str(int(alpha * 100000)))


def _ends(line, head=False, tail=False, size="med"):
    ln = line._get_or_add_ln()
    for tag, on in (("a:headEnd", head), ("a:tailEnd", tail)):
        if on:
            e = etree.SubElement(ln, qn(tag))
            e.set("type", "triangle"); e.set("w", size); e.set("len", size)


def _style(shape, fill=None, line=None, lw=1.0, dash=None, alpha=None):
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid(); shape.fill.fore_color.rgb = fill
        if alpha is not None:
            _set_alpha(shape, alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line; shape.line.width = Pt(lw)
        if dash:
            shape.line.dash_style = dash
    shape.shadow.inherit = False
    return shape


def line(x1, y1, x2, y2, color=DARK, lw=1.0, dash=None, head=False, tail=False, size="med"):
    c = S.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color; c.line.width = Pt(lw)
    if dash:
        c.line.dash_style = dash
    _ends(c.line, head, tail, size)
    return c


def poly(pts, closed=True, head=False, tail=False, **kw):
    b = S.build_freeform(round(pts[0][0] * U), round(pts[0][1] * U), scale=Inches(1) / U)
    b.add_line_segments([(round(x * U), round(y * U)) for x, y in pts[1:]], close=closed)
    shp = _style(b.convert_to_shape(), **kw)
    _ends(shp.line, head, tail, "sm")
    return shp


def rect(x, y, w, h, **kw):
    return _style(S.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)), **kw)


def oval(cx, cy, r, **kw):
    return _style(S.add_shape(MSO_SHAPE.OVAL, Inches(cx - r), Inches(cy - r), Inches(2 * r), Inches(2 * r)), **kw)


def arc_pts(cx, cy, r, a0, a1, n=48):
    """Points on a circle; angles in degrees, math convention (CCW, y up)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy - r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def at(p, r, ang):
    return (p[0] + r * math.cos(math.radians(ang)), p[1] - r * math.sin(math.radians(ang)))


def _parse(s):
    """'$...$' = math: single letters italic, '_x'/'_{..}' subscript, '^x' superscript."""
    runs = []
    for k, seg in enumerate(s.split("$")):
        if k % 2 == 0:
            if seg:
                runs.append((seg, False, 0, False))
            continue
        i = 0
        while i < len(seg):
            ch = seg[i]
            if ch in "_^":
                base = -25000 if ch == "_" else 30000
                if seg[i + 1] == "{":
                    j = seg.index("}", i); g = seg[i + 2:j]; i = j + 1
                else:
                    g = seg[i + 1]; i += 2
                runs.append((g, len(g) == 1 and g.isalpha(), base, True))
            elif ch.isalpha() and ch not in UPRIGHT:
                j = i
                while j < len(seg) and seg[j].isalpha() and seg[j] not in UPRIGHT:
                    j += 1
                word = seg[i:j]
                runs.append((word, len(word) == 1, 0, True)); i = j
            else:
                j = i + 1
                while j < len(seg) and seg[j] not in "_^" and not (seg[j].isalpha() and seg[j] not in UPRIGHT):
                    j += 1
                runs.append((seg[i:j], False, 0, True)); i = j
    return runs


def text(x, y, w, h, markup, size=14, color=DARK, align="l", anchor="m", bold=False,
         italic=False, bg=None, spacing=None):
    tb = S.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if bg is not None:
        tb.fill.solid(); tb.fill.fore_color.rgb = bg
    for li, ln_ in enumerate(markup.split("\n")):
        p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        if spacing:
            p.line_spacing = spacing
        for txt, ital, base, is_math in _parse(ln_):
            r = p.add_run(); r.text = txt
            f = r.font
            f.size = Pt(size + (1 if is_math else 0)); f.color.rgb = color; f.bold = bold
            f.italic = ital if is_math else italic
            f.name = MATH_FONT if is_math else TEXT_FONT
            if base:
                r._r.get_or_add_rPr().set("baseline", str(base))
    return tb


def dim(x1, y1, x2, y2, color=DARK, lw=1.0):
    line(x1, y1, x2, y2, color, lw, head=True, tail=True, size="sm")


def angle_arc(c, r, a0, a1, color=VERM, lw=1.75):
    poly(arc_pts(c[0], c[1], r, a0, a1), closed=False, line=color, lw=lw, head=True, tail=True)


def beam(apex, axis_deg, half_deg, length):
    pts = [apex] + arc_pts(apex[0], apex[1], length, axis_deg - half_deg, axis_deg + half_deg, 24)
    poly(pts, fill=SKY, alpha=0.35, line=BLUE, lw=1.0)


def wind_arrow(x1, y1, x2, y2):
    line(x1, y1, x2, y2, GREEN, 2.5, tail=True, size="lg")


# ---------------------------------------------------------------- header
text(0.45, 0.22, 9.8, 0.5, "Wind-induced pole sway and beam misalignment in an mmWave backhaul link",
     size=20, bold=True)
text(10.4, 0.24, 2.48, 0.5, "Schematic \u2013 not to scale;\nangles exaggerated", size=10, color=GRAY,
     italic=True, align="r")
line(0.45, 0.8, 12.88, 0.8, LIGHT, 1.0)
line(6.65, 0.95, 6.65, 5.15, LIGHT, 1.0)
text(0.45, 0.92, 6.0, 0.32, "(a) Top view \u2013 along-wind sway $L_d$", size=16, bold=True)
text(6.9, 0.92, 6.0, 0.32, "(b) Side view \u2013 cross-wind sway $L_c$", size=16, bold=True)

# ---------------------------------------------------------------- (a) top view
P0, P, R = (1.6, 3.15), (1.6, 4.2), (5.95, 3.15)
r_pole = 0.13

for x in (0.95, 1.6, 2.25):
    wind_arrow(x, 1.5, x, 2.4)
text(2.45, 1.7, 3.6, 0.5, "$ū$  mean wind (\u27c2 link)", size=14, color=GREEN)

# nominal (no-wind) position and boresight
oval(*P0, r_pole, line=GRAY, lw=1.0, dash=DASH.DASH)
rect(P0[0] + r_pole, P0[1] - 0.3, 0.08, 0.6, line=GRAY, lw=1.0, dash=DASH.DASH)
line(P0[0] + r_pole + 0.08, P0[1], 5.74, P0[1], GRAY, 1.0, DASH.DASH)
text(0.85, 2.62, 1.5, 0.26, "nominal (no wind)", size=11, color=GRAY, italic=True, align="c")
text(2.5, 2.85, 2.6, 0.26, "nominal boresight (aligned)", size=11, color=GRAY, italic=True, align="c")

# remote station
oval(*R, r_pole, fill=POLE, line=DARK, lw=0.75)
rect(R[0] - r_pole - 0.08, R[1] - 0.3, 0.08, 0.6, fill=NAVY, line=None)
text(4.75, 2.42, 1.85, 0.3, "Remote station (static)", size=12, align="r")

# swayed pole with its array, beam, LOS
A = (P[0] + r_pole + 0.08, P[1])
Rf = (R[0] - r_pole - 0.08, R[1])
theta_d = math.degrees(math.atan2(A[1] - Rf[1], Rf[0] - A[0]))
beam(A, 0, 6, 3.7)
line(A[0], A[1], A[0] + 3.95, A[1], BLUE, 1.25, DASH.DASH_DOT)
line(A[0], A[1], *Rf, DARK, 1.25, DASH.DASH)
oval(*P, r_pole, fill=POLE, line=DARK, lw=0.75)
rect(P[0] + r_pole, P[1] - 0.3, 0.08, 0.6, fill=NAVY, line=None)
text(0.1, 4.36, 1.35, 0.26, "swayed pole + array", size=11, align="r")

angle_arc(A, 2.9, 0, theta_d)
text(4.6, 3.58, 0.45, 0.28, "$θ_d$", size=16, color=VERM, align="c")
angle_arc(A, 2.2, -6, 0)
text(3.72, 4.5, 0.75, 0.3, "$Δθ_{max}$", size=14, color=VERM, align="c")

# dimensions
line(0.92, P0[1], P0[0] - r_pole, P0[1], GRAY, 0.75)
line(0.92, P[1], P[0] - r_pole, P[1], GRAY, 0.75)
dim(1.05, P0[1], 1.05, P[1])
text(0.5, P0[1] + 0.38, 0.45, 0.3, "$L_d$", size=16, align="c")
line(P[0], 4.68, P[0], 5.08, GRAY, 0.75)
line(R[0], R[1] + r_pole, R[0], 5.08, GRAY, 0.75)
dim(P[0], 4.98, R[0], 4.98)
text(3.43, 4.83, 0.7, 0.3, "$D_{link}$", size=16, align="c", bg=WHITE)

# ---------------------------------------------------------------- (b) side view
phi = 15.0
B = (8.3, 5.0)
Hpx = 3.0
u = (math.sin(math.radians(phi)), -math.cos(math.radians(phi)))   # along pole (screen coords)
n = (math.cos(math.radians(phi)), math.sin(math.radians(phi)))    # pole normal, towards remote


def off(p, a, v, b=0.0, w=(0, 0)):
    return (p[0] + a * v[0] + b * w[0], p[1] + a * v[1] + b * w[1])


T = off(B, Hpx, u)
T0 = (B[0], B[1] - Hpx)

# ground
line(6.95, 5.0, 12.85, 5.0, DARK, 1.25)
for k in range(24):
    x = 7.1 + 0.245 * k
    line(x, 5.0, x - 0.12, 5.12, GRAY, 0.75)

# nominal pole and array
rect(B[0] - 0.07, T0[1], 0.14, Hpx, line=GRAY, lw=1.0, dash=DASH.DASH)
rect(B[0] + 0.09, T0[1] - 0.28, 0.08, 0.56, line=GRAY, lw=1.0, dash=DASH.DASH)

# tilted pole, base plate, array
poly([off(B, -0.07, n), off(B, 0.07, n), off(T, 0.05, n), off(T, -0.05, n)], fill=POLE, line=DARK, lw=0.75)
rect(B[0] - 0.28, B[1] - 0.07, 0.56, 0.07, fill=DARK, line=None)
C = off(T, 0.10, n)
poly([off(C, -0.32, u, -0.045, n), off(C, 0.32, u, -0.045, n), off(C, 0.32, u, 0.045, n),
      off(C, -0.32, u, 0.045, n)], fill=NAVY, line=None)
A2 = off(T, 0.145, n)

# remote station
Rf2 = (12.28, A2[1])
rect(12.36, A2[1], 0.1, B[1] - A2[1], fill=POLE, line=DARK, lw=0.75)
rect(12.28, A2[1] - 0.3, 0.08, 0.6, fill=NAVY, line=None)
text(10.55, 3.55, 1.65, 0.3, "Remote station (static)", size=12, align="r")

# beam, boresight, LOS
beam(A2, -phi, 6, 1.9)
bx = at(A2, 2.6, -phi)
line(*A2, *bx, BLUE, 1.25, DASH.DASH_DOT)
line(*A2, *Rf2, DARK, 1.25, DASH.DASH)
angle_arc(A2, 2.4, -phi, 0)
text(11.7, 2.35, 0.45, 0.3, "$θ_c$", size=16, color=VERM, align="c")
angle_arc(A2, 1.75, -phi - 6, -phi + 6, color=BLUE, lw=1.25)
text(10.45, 2.86, 0.85, 0.28, "HPBW", size=13, color=BLUE, align="c")

# pole tilt angle at the base
angle_arc(B, 1.6, 90 - phi, 90)
text(8.37, 3.02, 0.34, 0.28, "$θ_c$", size=16, color=VERM, align="c")

# dimensions
line(7.62, T0[1], B[0] - 0.08, T0[1], GRAY, 0.75)
dim(7.75, B[1], 7.75, T0[1])
text(7.6, 3.35, 0.3, 0.3, "$H$", size=16, align="c", bg=WHITE)
line(T0[0], T0[1] - 0.05, T0[0], 1.52, GRAY, 0.75)
line(T[0], T[1] - 0.05, T[0], 1.52, GRAY, 0.75)
dim(T0[0], 1.6, T[0], 1.6)
text(T0[0] + 0.14, 1.29, 0.5, 0.28, "$L_c$", size=16, align="c")

# array call-out; (b) is viewed from the downwind side of (a), so the wind points out of the page
top_end = off(C, 0.32, u)
line(9.6, 1.5, top_end[0] + 0.03, top_end[1] - 0.02, DARK, 0.75)
text(9.65, 1.3, 2.4, 0.3, "Hybrid array (aperture $D$)", size=12)
oval(9.95, 4.35, 0.16, fill=WHITE, line=GREEN, lw=2.0)
oval(9.95, 4.35, 0.045, fill=GREEN, line=None)
text(10.2, 4.2, 1.9, 0.3, "$ū$  (out of page)", size=14, color=GREEN)

# ---------------------------------------------------------------- legend row
y = 5.42
x = 0.5
items = [("beam", "Main beam (HPBW)", 2.05), ("bore", "Beam boresight", 1.85),
         ("los", "Line of sight to remote", 2.35), ("nom", "Nominal (no-wind) position", 2.6),
         ("ang", "Misalignment angle", 2.05), ("wind", "Mean wind", 1.5)]
for kind, label, width in items:
    if kind == "beam":
        poly([(x, y), (x + 0.36, y - 0.1), (x + 0.36, y + 0.1)], fill=SKY, alpha=0.35, line=BLUE, lw=1.0)
    elif kind == "bore":
        line(x, y, x + 0.36, y, BLUE, 1.25, DASH.DASH_DOT)
    elif kind == "los":
        line(x, y, x + 0.36, y, DARK, 1.25, DASH.DASH)
    elif kind == "nom":
        oval(x + 0.18, y, 0.09, line=GRAY, lw=1.0, dash=DASH.DASH)
    elif kind == "ang":
        angle_arc((x, y + 0.12), 0.38, 10, 45, lw=1.5)
    else:
        line(x, y, x + 0.36, y, GREEN, 2.5, tail=True, size="lg")
    text(x + 0.45, y - 0.14, width - 0.45, 0.28, label, size=12)
    x += width
line(0.45, 5.68, 12.88, 5.68, LIGHT, 1.0)

# ---------------------------------------------------------------- bottom band
# (1) planar array with L-shaped tracking subarray
ax, ay, side, ncell = 0.55, 5.85, 1.2, 9
cell = side / ncell
rect(ax, ay, side, side, fill=PANEL_BG, line=GRAY, lw=0.75)
for k in range(ncell):
    rect(ax + k * cell, ay + side - cell, cell, cell, fill=BLUE, line=WHITE, lw=0.5)
    rect(ax, ay + k * cell, cell, cell, fill=BLUE, line=WHITE, lw=0.5)
for k in range(1, ncell):
    line(ax + k * cell, ay, ax + k * cell, ay + side - cell, LIGHT, 0.5)
    line(ax + cell, ay + k * cell, ax + side, ay + k * cell, LIGHT, 0.5)
dim(ax, 7.2, ax + side, 7.2)
text(ax + side / 2 - 0.15, 7.06, 0.3, 0.28, "$D$", size=14, align="c", bg=WHITE)
text(1.92, 5.82, 2.2, 1.3,
     "Planar hybrid array\n180 \u00d7 180 elements at 90 GHz\nL-shaped tracking subarray:\n"
     "$N_{rf}$ = 6 subarrays \u00d7 $N_{ant}$ = 6\nelements per axis",
     size=11, anchor="t")

# (2) variable definitions
text(4.3, 5.76, 3.0, 0.22, "VARIABLES", size=10, bold=True, color=GRAY)
text(4.3, 6.0, 2.45, 1.35,
     "$ū$   mean wind speed (13 m/s)\n$L_d$   along-wind displacement\n$L_c$   cross-wind displacement\n"
     "$D_{link}$   link distance (100 m)\n$H$   pole height (10 m)",
     size=12, anchor="t")
text(6.8, 6.0, 2.6, 1.35,
     "$θ_d$, $θ_c$   misalignment angles (DOA)\n$D$   array aperture (30.48 cm)\n"
     "$λ$   carrier wavelength (90 GHz)\nHPBW   half-power beamwidth\n"
     "$f_n$, $ζ$, $m$   pole oscillator parameters",
     size=12, anchor="t")

# (3) key relations
box = S.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.55), Inches(5.8), Inches(3.33), Inches(1.55))
_style(box, fill=PANEL_BG, line=LIGHT, lw=0.75)
box.adjustments[0] = 0.08
text(9.72, 5.86, 3.0, 0.22, "KEY RELATIONS", size=10, bold=True, color=GRAY)
text(9.72, 6.1, 3.1, 1.2,
     "$θ_d$ = arctan($L_d$ / $D_{link}$)\n$θ_c$ = arctan($L_c$ / $H$)\n"
     "$Δθ_{max}$ = \u00bd HPBW \u2248 90$λ$/(π$D$) \u2248 0.31\u00b0\n"
     "Outage when pointing error > $Δθ_{max}$",
     size=12, anchor="t", spacing=1.05)

out = Path(__file__).with_name("output") / "fig01_problem_diagram.pptx"
prs.save(out)
print("saved", out)
