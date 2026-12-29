"""Build the committee paper as PowerPoint (native, editable charts and tables) and as PDF.

Run: python deck/build.py      needs python-pptx, and Google Chrome for the PDF
"""
import pathlib, subprocess, tempfile
from datetime import datetime
from html import escape

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from content import ROOT, SLIDES

OUT = ROOT / "public" / "downloads"
NAME = "first-review-of-new-funds"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
INK, SOFT, MARK, IDLE, RULE, TINT = "14302A", "56695F", "F4C13D", "B9C6C0", "D6DFDA", "FDF1CF"
FONT, ROW = "Arial", 0.5
rgb = RGBColor.from_string


# ---------- PowerPoint
def box(slide, x, y, w, h, paras, size=16, color=INK, bold=False, gap=9, align=None):
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, t in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = t
        r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), bold, rgb(color)
        p.space_after, p.line_spacing = Pt(gap), 1.1
        if align: p.alignment = align


def fill(shape, color):
    shape.fill.solid(); shape.fill.fore_color.rgb = rgb(color)


def ppt_table(slide, t):
    rows = [t["header"]] + t["rows"]
    tb = slide.shapes.add_table(len(rows), len(t["widths"]), Inches(t["x"]), Inches(t["y"]), Inches(sum(t["widths"])), Inches(ROW * len(rows))).table
    for j, w in enumerate(t["widths"]): tb.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tb.rows[i].height = Inches(ROW)
        for j, v in enumerate(row):
            c = tb.cell(i, j); c.text = v
            fill(c, TINT if i == 0 else "FFFFFF")
            c.margin_left = c.margin_right = Inches(0.12); c.margin_top = c.margin_bottom = Inches(0.08)
            for r in c.text_frame.paragraphs[0].runs:
                r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(14), i == 0 or j == 0, rgb(INK)


def ppt_chart(slide, c):
    box(slide, c["x"], c["y"], c["w"], 0.3, [c["label"]], 13, SOFT)
    d = CategoryChartData(); d.categories = c["cats"]; d.add_series(c["label"], c["vals"])
    ch = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(c["x"] - 0.05), Inches(c["y"] + 0.35), Inches(c["w"]), Inches(c["h"] - 0.35), d).chart
    ch.has_legend = ch.has_title = False
    ch.font.name, ch.font.size, ch.font.color.rgb = FONT, Pt(13), rgb(INK)
    plot = ch.plots[0]; plot.gap_width, plot.vary_by_categories, plot.has_data_labels = 55, False, True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = ('0.0"%"' if c["unit"] else "#,##0"), False
    dl.position, dl.font.size, dl.font.bold, dl.font.name = XL_LABEL_POSITION.OUTSIDE_END, Pt(14), True, FONT
    for i in range(len(c["vals"])):
        f = plot.series[0].points[i].format.fill; f.solid(); f.fore_color.rgb = rgb(MARK if i == c["strong"] else IDLE)
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order, ca.has_major_gridlines, va.has_major_gridlines = True, False, False
    ca.format.line.color.rgb = rgb(RULE); va.format.line.fill.background()
    va.tick_label_position = XL_TICK_LABEL_POSITION.NONE
    va.minimum_scale, va.maximum_scale = 0, max(c["vals"]) * 1.15


def powerpoint():
    prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for i, s in enumerate(SLIDES, 1):
        sl = prs.slides.add_slide(prs.slide_layouts[5])  # title only, so outline view and screen readers get the title
        h = sl.shapes.title; h.left, h.top, h.width, h.height = Inches(0.6), Inches(0.45), Inches(12.1), Inches(1.05)
        tf = h.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_top = 0; tf.vertical_anchor = 1
        tf.text = s["title"]; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
        r = p.runs[0]; r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(24), True, rgb(INK)
        if "table" in s: ppt_table(sl, s["table"])
        if "chart" in s: ppt_chart(sl, s["chart"])
        if "text" in s: box(sl, s["text"]["x"], s["text"]["y"], s["text"]["w"], 1.6, s["text"]["paras"])
        if "notes" in s: box(sl, 8.75, 1.85, 3.95, 4.6, s["notes"], 16, gap=14)
        if "side" in s:
            fill(b := sl.shapes.add_shape(1, Inches(9.3), Inches(1.85), Inches(3.43), Inches(2.75)), TINT); b.line.fill.background()
            box(sl, 9.55, 2.1, 2.95, 0.4, [s["side"]["head"]], 16, bold=True); box(sl, 9.55, 2.65, 2.95, 2.6, s["side"]["paras"])
        box(sl, 0.6, 6.95, 11.3, 0.3, [s["source"]], 11, SOFT); box(sl, 12.2, 6.95, 0.53, 0.3, [str(i)], 11, SOFT, align=PP_ALIGN.RIGHT)
    prs.core_properties.author, prs.core_properties.title = "Julius Petersen", "First review of new active funds"
    prs.core_properties.last_modified_by = "Julius Petersen"
    prs.core_properties.created = prs.core_properties.modified = datetime(2026, 12, 29)
    prs.save(OUT / f"{NAME}.pptx")


# ---------- PDF, same positions in inches
at = lambda x, y, w, h=None: f"left:{x}in;top:{y}in;width:{w}in" + (f";height:{h}in" if h else "")
ps = lambda items: "".join(f"<p>{escape(t)}</p>" for t in items)
CSS = f"""@page {{ size: 13.333in 7.5in; margin: 0 }} * {{ box-sizing: border-box; margin: 0 }}
body {{ font: 16pt/1.25 Arial, sans-serif; color: #{INK}; -webkit-print-color-adjust: exact }}
section {{ position: relative; width: 13.333in; height: 7.5in; overflow: hidden; break-after: page }} section:last-child {{ break-after: auto }}
section > * {{ position: absolute }} h1 {{ font-size: 24pt; line-height: 1.15 }} p {{ margin-bottom: 9pt }} .n p {{ margin-bottom: 14pt }}
table {{ border-collapse: collapse; table-layout: fixed; font-size: 14pt }} th, td {{ text-align: left; padding: .08in .12in; height: {ROW}in; border-bottom: 1px solid #{RULE}; vertical-align: middle }}
thead {{ background: #{TINT} }} td:first-child {{ font-weight: 700 }} .s {{ font-size: 11pt; color: #{SOFT} }} .l {{ font-size: 13pt; color: #{SOFT} }} .side {{ background: #{TINT}; padding: .25in }} .side b {{ display: block; margin-bottom: 12pt }}
.c {{ display: grid; grid-template-columns: 3.1in 1fr; align-items: center; font-size: 13pt }} .c span {{ padding-right: .15in; text-align: right }} .c div {{ display: flex; align-items: center; height: .5in; border-left: 1px solid #{RULE} }} .c i {{ height: 100%; margin-right: .1in }} .c b {{ font-size: 14pt }}"""


def html():
    out = []
    for i, s in enumerate(SLIDES, 1):
        b = f'<h1 style="{at(0.6, 0.45, 12.1)}">{escape(s["title"])}</h1>'
        if t := s.get("table"):
            cols = "".join(f'<col style="width:{w}in">' for w in t["widths"])
            b += f'<table style="{at(t["x"], t["y"], sum(t["widths"]))}"><colgroup>{cols}</colgroup><thead><tr>' + "".join(f"<th>{escape(h)}</th>" for h in t["header"]) + "</tr></thead><tbody>"
            b += "".join("<tr>" + "".join(f"<td>{escape(v)}</td>" for v in r) + "</tr>" for r in t["rows"]) + "</tbody></table>"
        if c := s.get("chart"):
            room = c["w"] - 3.1 - 0.95
            b += f'<div class="l" style="{at(c["x"], c["y"], c["w"])}">{escape(c["label"])}</div><div class="c" style="{at(c["x"], c["y"] + 0.35, c["w"], c["h"] - 0.35)}">'
            for k, (cat, v) in enumerate(zip(c["cats"], c["vals"])):
                show = f"{v:.1f}%" if c["unit"] else f"{v:,}"
                b += f'<span>{escape(cat)}</span><div><i style="width:{room * v / max(c["vals"]):.3f}in;background:#{MARK if k == c["strong"] else IDLE}"></i><b>{show}</b></div>'
            b += "</div>"
        if t := s.get("text"): b += f'<div style="{at(t["x"], t["y"], t["w"])}">{ps(t["paras"])}</div>'
        if "notes" in s: b += f'<div class="n" style="{at(8.75, 1.85, 3.95)}">{ps(s["notes"])}</div>'
        if "side" in s: b += f'<div class="side" style="{at(9.3, 1.85, 3.43, 2.75)}"><b>{escape(s["side"]["head"])}</b>{ps(s["side"]["paras"])}</div>'
        out.append(f'<section>{b}<div class="s" style="{at(0.6, 6.95, 11.3)}">{escape(s["source"])}</div><div class="s" style="{at(12.2, 6.95, 0.53)};text-align:right">{i}</div></section>')
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><title>First review of new active funds</title><style>{CSS}</style><body>{"".join(out)}</body></html>'


def pdf():
    with tempfile.TemporaryDirectory() as d:
        page = pathlib.Path(d) / "deck.html"; page.write_text(html())
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={d}/profile", "--no-pdf-header-footer",
                        f"--print-to-pdf={OUT / (NAME + '.pdf')}", page.as_uri()], check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    powerpoint(); pdf(); print("built", NAME)
