#!/usr/bin/env python3
"""Build the HTML figures (transparent SVG) from the TikZ blocks in bcc_spectrum.Rmd.

Usage: python3 build_figs.py      (needs pdflatex, pdftocairo and ImageMagick)
Each tikzpicture in the Rmd is compiled as a standalone page and written to
fig_standalone/<name>.svg. White fills are replaced by the Tufte page color, and plot legends are
moved below the axes.
"""
import pathlib, re, subprocess, tempfile

HERE = pathlib.Path(__file__).resolve().parent
NAMES = {"fig:encoder": "fig_encoder", "fig:trellis": "fig_trellis", "fig:puncture": "fig_puncture",
         "fig:ber_fer": "fig_berferfull", "fig:ber_qam": "fig_qam", "fig:state-partition": "fig_statepartition"}
PREAMBLE = r"""\documentclass[tikz,border=2pt]{standalone}
\usepackage{amsmath,amssymb}
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}
\usepgfplotslibrary{groupplots}
\usetikzlibrary{arrows.meta,positioning,shapes.geometric,fit,backgrounds,decorations.pathreplacing,matrix,calc}
\definecolor{tuftered}{RGB}{179,27,27}
\definecolor{tufteblue}{RGB}{31,73,125}
\definecolor{tuftegreen}{RGB}{0,110,60}
\definecolor{tuftebg}{RGB}{255,255,248}
\newcommand{\Qmat}{\mathbf{Q}}
\newcommand{\Emat}{\mathbf{E}}
\newcommand{\Rmat}{\mathbf{R}}
\newcommand{\oct}[1]{\ensuremath{#1_8}}
\begin{document}
"""

src = (HERE / "bcc_spectrum.Rmd").read_text()
out = HERE / "fig_standalone"

def compile_svg(name, body, preamble_extra=""):
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "f.tex").write_text(PREAMBLE.replace(r"\begin{document}", preamble_extra + r"\begin{document}")
                                 + r"\setlength{\linewidth}{19cm}" + "\n" + body + "\n\\end{document}\n")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "f.tex"], cwd=t, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"{name}: pdflatex failed\n{r.stdout[-1500:]}")
        subprocess.run(["pdftocairo", "-svg", "f.pdf", str(out / f"{name}.svg")], cwd=t, check=True)
    print("built", name)

# M-QAM plot: the TikZ file (verbatim from the arXiv source) is compiled as is and
# rasterized to PNG on the Tufte page color, at the size of the original web figure.
def compile_png(name, body, width_cm=19.5, dpi=300):
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "f.tex").write_text(PREAMBLE + r"\setlength{\linewidth}{%gcm}" % width_cm + "\n" + body + "\n\\end{document}\n")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "f.tex"], cwd=t, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"{name}: pdflatex failed\n{r.stdout[-1500:]}")
        subprocess.run(["pdftocairo", "-png", "-transp", "-r", str(dpi), "-singlefile", "f.pdf", "f"], cwd=t, check=True)
        subprocess.run(["magick", "f.png", "-background", "#fffff8", "-alpha", "remove", "-alpha", "off", "-strip",
                        str(out / f"{name}.png")], cwd=t, check=True)
    print("built", name)

qam = (out / "fig_qam_tikz.tex").read_text()
compile_png("fig_qam", qam.replace("fill=white", "fill=tuftebg").replace(r"\textwidth", r"\linewidth"))

for m in re.finditer(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", src, re.S):
    label = re.search(r"\\label\{(fig:[^}]+)\}", src[m.end():]).group(1)
    name = NAMES[label]
    if name == "fig_berferfull":      # data plot: original PNG with only its white background tinted to #fffff8; never regenerate
        continue
    if name == "fig_qam":             # data plot: built below from fig_standalone/fig_qam_tikz.tex
        continue
    body = m.group(0).replace("fill=white", "fill=tuftebg").replace(r"\textwidth", r"\linewidth")
    # Web version: legends go below the axes so they never cover the curves
    body = re.sub(r"at=\{\(0\.\d+,0\.\d+\)\},anchor=(south west|north east),\s*draw=gray!60,fill=tuftebg,inner sep=3pt,row sep=-1pt",
                  "at={(0.5,-0.24)},anchor=north,legend columns=2,draw=none,fill=none,inner sep=2pt,column sep=4pt", body)
    if name == "fig_statepartition":            # no backing box on the web page
        body = body.replace(",fill=tuftebg]{};", "]{};")
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "f.tex").write_text(PREAMBLE + r"\setlength{\linewidth}{19cm}" + "\n" + body + "\n\\end{document}\n")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "f.tex"], cwd=t, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"{name}: pdflatex failed\n{r.stdout[-1500:]}")
        subprocess.run(["pdftocairo", "-svg", "f.pdf", str(out / f"{name}.svg")], cwd=t, check=True)
    print("built", name)
