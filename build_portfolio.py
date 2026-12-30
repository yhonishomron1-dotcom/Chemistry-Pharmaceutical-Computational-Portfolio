"""Runs all eight projects, writes figures/CSVs into each outputs/ folder and builds the portfolio PDF."""
import sys, re, glob, inspect, textwrap, subprocess, pathlib, warnings
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
for p in ROOT.glob("Project_*/src"): sys.path.insert(0, str(p))
import json, numpy as np, pandas as pd
PROFILE = json.load(open(pathlib.Path(__file__).resolve().parent / 'profile.json'))
import analytical, spectroscopy, lqms, twin, materials, bioprocess, dissolution, chemsafety
from reportlab.platypus import *
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle

FD = "/usr/share/fonts/truetype/dejavu/"
for n, f in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"), ("DV-BI", "DejaVuSans-BoldOblique.ttf"), ("DVM", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(n, FD + f))
for b, i, n in [(0, 0, "DV"), (1, 0, "DV-B"), (0, 1, "DV-I"), (1, 1, "DV-BI")]: addMapping("DV", b, i, n)
NAVY, GREY = colors.HexColor("#1f3a5f"), colors.HexColor("#555555")
S = dict(body=ParagraphStyle("body", fontName="DV", fontSize=9.3, leading=13.6, spaceAfter=5),
         h1=ParagraphStyle("H1", fontName="DV-B", fontSize=16, leading=20, textColor=NAVY, spaceAfter=8),
         h2=ParagraphStyle("H2", fontName="DV-B", fontSize=11, leading=14, textColor=NAVY, spaceBefore=9, spaceAfter=4, keepWithNext=1),
         cap=ParagraphStyle("cap", fontName="DV-I", fontSize=7.9, leading=10.2, textColor=GREY, spaceAfter=7),
         tc=ParagraphStyle("tc", fontName="DV", fontSize=7.9, leading=10), th=ParagraphStyle("th", fontName="DV-B", fontSize=7.9, leading=10),
         bul=ParagraphStyle("bul", fontName="DV", fontSize=9.3, leading=13.2, leftIndent=11, bulletIndent=2, spaceAfter=3),
         eq=ParagraphStyle("eq", fontName="DV-I", fontSize=9.5, leading=13.5, alignment=TA_CENTER, spaceAfter=5),
         note=ParagraphStyle("note", fontName="DV", fontSize=8.5, leading=11.8, backColor=colors.HexColor("#fff4d6"), borderPadding=5, spaceAfter=8), glance=ParagraphStyle("glance", fontName="DV", fontSize=9, leading=12.8, backColor=colors.HexColor("#e8f0fa"), borderPadding=6, borderColor=NAVY, borderWidth=.6, spaceAfter=10, spaceBefore=2))
story = []
def H1(t, brk=True):
    if brk: story.append(PageBreak())
    story.append(Paragraph(t, S["h1"]))
def H2(t): story.extend([CondPageBreak(6.5 * cm), Paragraph(t, S["h2"])])
def P(t): story.append(Paragraph(t, S["body"]))
def EQ(t): story.append(Paragraph(t, S["eq"]))
def NOTE(t): story.append(Paragraph(t, S["note"]))
def BUL(items):
    for t in items: story.append(Paragraph(t, S["bul"], bulletText="•"))
    story.append(Spacer(1, 3))
def FIG(path, cap, w=17.2):
    from PIL import Image as PILImage
    iw, ih = PILImage.open(path).size; story.append(KeepTogether([Image(str(path), w * cm, w * cm * ih / iw), Paragraph(cap, S["cap"])]))
def TBL(rows, widths, hdr=True, zebra=True):
    data = [[Paragraph(str(c), S["th"] if (hdr and i == 0) else S["tc"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if hdr else 0)
    st = [("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#999999")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if hdr: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e6f5")))
    t.setStyle(TableStyle(st)); story.append(KeepTogether([t, Spacer(1, 6)]) if len(rows) <= 14 else t)
def CODE(mod, fn, maxlines=12, start=None, end=None):
    src = inspect.getsource(getattr(mod, fn)).rstrip().split("\n")
    if start:
        i = next(k for k, l in enumerate(src) if start in l); j = next(k for k in range(i, len(src)) if end in src[k]); src = src[i:j + 1]
    lines = []
    for l in src:
        ind = len(l) - len(l.lstrip()); lines += textwrap.wrap(l, 100, subsequent_indent=" " * (ind + 4), replace_whitespace=False, break_long_words=False) or [""]
    if len(lines) > maxlines: lines = lines[:maxlines] + ["    # ... (see repository for full source)"]
    story.append(Preformatted("\n".join(lines), ParagraphStyle("code", fontName="DVM", fontSize=7.3, leading=9.2, backColor=colors.HexColor("#f3f3f3"), borderPadding=4, spaceAfter=8)))
    story.append(Paragraph(f"Code extract from <font name='DVM'>{mod.__name__}.{fn}</font>.", S["cap"]))
def GLANCE(question, built, result):
    story.append(Paragraph(f"<b>At a glance.</b> <b>Question:</b> {question} <b>Built:</b> {built} <b>Headline result:</b> {result}", S["glance"]))
def fx(x, n=2): return f"{float(x):.{n}f}"

# ---------- drawing helpers ----------
def box(d, x, y, w, h, text, fill="#d9e6f5", fs=7):
    d.add(Rect(x, y, w, h, fillColor=colors.HexColor(fill), strokeColor=colors.HexColor("#333333"), strokeWidth=.7))
    ls = text.split("\n")
    for i, l in enumerate(ls): d.add(String(x + w / 2, y + h / 2 + (len(ls) / 2 - i - .8) * (fs + 1.5), l, fontName="DV", fontSize=fs, textAnchor="middle"))
def arrow(d, x1, y1, x2, y2, dash=None):
    d.add(Line(x1, y1, x2, y2, strokeDashArray=dash, strokeWidth=.8))
    dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** .5; ux, uy = dx / L, dy / L
    d.add(Polygon([x2, y2, x2 - 6 * ux - 2.5 * uy, y2 - 6 * uy + 2.5 * ux, x2 - 6 * ux + 2.5 * uy, y2 - 6 * uy - 2.5 * ux], fillColor=colors.black, strokeWidth=0))
def txt(d, x, y, s, fs=6.5, anchor="middle"): d.add(String(x, y, s, fontName="DV", fontSize=fs, textAnchor=anchor))
def bubble(d, x, y, tag, r=11, fill="#ffffff"):
    d.add(Circle(x, y, r, fillColor=colors.HexColor(fill), strokeColor=colors.black, strokeWidth=.7)); a, b = tag.split("-"); txt(d, x, y + 1.5, a, 6); txt(d, x, y - 6, b, 6)

# ---------- run projects ----------
def out(n): return ROOT / n / "outputs"
R1 = analytical.run(); analytical.make_figures(R1, out("Project_01_Analytical_Chemistry"))
R2 = spectroscopy.run(); spectroscopy.make_figures(R2, out("Project_02_Spectroscopy"))
R3 = lqms.run()
R4 = twin.run(); twin.make_figures(R4, out("Project_04_Digital_Twin"))
R5 = materials.run(); materials.make_figures(R5, out("Project_05_Materials_Analytics"))
R6 = bioprocess.run(); bioprocess.make_figures(R6, out("Project_06_Biopharma_Process_Analytics"))
R7 = dissolution.run(); dissolution.make_figures(R7, out("Project_07_Pharma_Formulation_Dissolution"))
R8 = chemsafety.run(); chemsafety.make_figures(R8, out("Project_08_Chemical_Safety"))
R1["batches"].to_csv(out("Project_01_Analytical_Chemistry") / "batch_results.csv", index=False); R1["summary"].to_csv(out("Project_01_Analytical_Chemistry") / "validation_summary.csv", index=False)
R4["table"].to_csv(out("Project_04_Digital_Twin") / "detection_summary.csv", index=False)
R5["train"].to_csv(out("Project_05_Materials_Analytics") / "synthetic_dataset.csv", index=False); R6["cyc"].to_csv(out("Project_06_Biopharma_Process_Analytics") / "cycle_data.csv", index=False)
R8["reg"].drop(columns=["hl", "pictograms"]).to_csv(out("Project_08_Chemical_Safety") / "risk_register.csv", index=False)
pyt = subprocess.run([sys.executable, "-m", "pytest", "-v", "-W", "ignore", "-p", "no:cacheprovider", str(ROOT)], capture_output=True, text=True, cwd=ROOT).stdout
tests = pd.DataFrame(re.findall(r"(Project_\d\d_\w+?)/tests/\S+::(\S+) (PASSED|FAILED|ERROR)", pyt), columns=["proj", "test", "res"])
assert (tests.res == "PASSED").all() and len(tests) > 30, pyt[-800:]
O = {k: ROOT / v / "outputs" for k, v in dict(p1="Project_01_Analytical_Chemistry", p2="Project_02_Spectroscopy", p4="Project_04_Digital_Twin", p5="Project_05_Materials_Analytics", p6="Project_06_Biopharma_Process_Analytics", p7="Project_07_Pharma_Formulation_Dissolution", p8="Project_08_Chemical_Safety").items()}

# ================= COVER =================
story += [Spacer(1, 1.6 * cm), Paragraph("Chemistry, Pharmaceutical Sciences and Laboratory Engineering", ParagraphStyle("t", fontName="DV-B", fontSize=24, leading=30, textColor=NAVY)),
          Spacer(1, 6), Paragraph("Computational Research and Applied Data Science Portfolio", ParagraphStyle("t2", fontName="DV", fontSize=14, leading=19, textColor=GREY)), Spacer(1, .5 * cm),
          Paragraph("Eight tested Python projects spanning analytical chemistry, spectroscopy, laboratory quality management, process engineering, materials science, biopharmaceutical processing, pharmaceutical formulation and chemical safety.", S["body"]), Spacer(1, .4 * cm)]
TBL([["", "Project", "Discipline"], ["1", "Analytical Chemistry Data Intelligence", "Analytical chemistry"], ["2", "Spectroscopy and Materials Characterisation", "Spectroscopy"],
     ["3", "Laboratory Quality Management System", "Quality assurance"], ["4", "Chemical Process Monitoring Digital Twin", "Process engineering"], ["5", "Materials Characterisation and Predictive Analytics", "Materials science, ML"],
     ["6", "Biopharmaceutical Process Analytics", "Biotechnology"], ["7", "Pharmaceutical Formulation and Dissolution Analytics", "Pharmaceutical sciences"], ["8", "Chemical Safety and Intelligence", "Safety and compliance"]], [1, 11, 5])
story += [Spacer(1, .8 * cm), Paragraph(PROFILE["name"], ParagraphStyle("nm", fontName="DV-B", fontSize=18, leading=22, textColor=NAVY, spaceAfter=3))]
for k in ("qualifications", "contact"):
    if PROFILE.get(k): story.append(Paragraph(PROFILE[k], S["body"]))
story += [Spacer(1, 3), Paragraph("<b>Professional profile</b>", S["h2"]), Paragraph(PROFILE["profile"], S["body"]), Spacer(1, .6 * cm),
          Paragraph("All data in this portfolio are synthetic and generated by the code described. The projects are demonstrators of skills and methods. They are not validated for GxP, safety-critical or regulatory use, and they do not describe any employer’s work. December 2026.", S["note"])]

# ================= CONTENTS + SUMMARY =================
story.append(PageBreak()); story.append(Paragraph("Contents", S["h1"]))
toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("toc", fontName="DV", fontSize=8.6, leading=13, leftIndent=8)]; story.append(toc)
H2("Executive summary")
P(f"This portfolio demonstrates the full path from a scientific question to a computational model, its results and a critical evaluation. Each of the eight projects is implemented as a small, tested Python package ({len(tests)} automated tests, all passing). Every figure, table and number in this document is generated by that code, with fixed random seeds so results are reproducible.")
P("The emphasis is on method and judgement as much as on code: each project states its equations and assumptions, reports uncertainty and failure modes, and ends with what the result does <b>not</b> show. Where an early version looked too good (for example, a 100 % classification accuracy), the weakness is analysed rather than celebrated.")
H2("Capability map")
D = "●"
TBL([["Capability", "1", "2", "3", "4", "5", "6", "7", "8"],
     ["Analytical chemistry, method validation (ICH Q2)", D, D, "", "", "", D, D, ""], ["Spectroscopy, chemometrics (PCA, preprocessing)", "", D, "", "", D, "", "", ""],
     ["Quality systems, GxP concepts, data integrity", D, "", D, "", "", "", D, D], ["Process engineering, balances, control, SPC", "", "", "", D, "", D, "", ""],
     ["Statistics: regression, ANOVA, bootstrap, CIs", D, D, "", D, D, D, D, ""], ["Machine learning with honest validation", "", D, "", "", D, "", "", ""],
     ["Pharmaceutical science, biopharma unit operations", "", "", "", "", "", D, D, ""], ["Risk assessment and EHS", "", "", D, D, "", "", "", D],
     ["Software engineering: APIs, databases, tests, reproducibility", "", "", D, D, "", "", "", D]], [8.6, 1, 1, 1, 1, 1, 1, 1, 1])

# ================= METHODOLOGY =================
H1("Software architecture and methodology")
P("All projects follow one engineering pattern so that the scientific content, not the plumbing, is what a reader evaluates.")
d = Drawing(480, 78)
for i, (t, f) in enumerate([("Scientific\nquestion", "#fff4d6"), ("Model and\nassumptions", "#d9e6f5"), ("Python\nimplementation", "#d9e6f5"), ("Automated\ntests", "#d5ecd4"), ("Figures, tables\nand statistics", "#d9e6f5"), ("Critical\nevaluation", "#fff4d6")]):
    box(d, 4 + i * 79, 18, 66, 42, t, f, 7)
    if i < 5: arrow(d, 70 + i * 79, 39, 83 + i * 79, 39)
story += [d, Paragraph("Figure 1. Common workflow applied to every project.", S["cap"])]
H2("Repository structure")
story.append(Preformatted("""Chemistry_Laboratory_Portfolio/
  conftest.py  requirements.txt  README.md  run_all.py
  Project_0N_<name>/
      src/        implementation (one importable module; run() and make_figures())
      tests/      pytest verification
      outputs/    generated figures and CSV evidence
      data/       reserved for real instrument exports (none used here)
  Documentation/  build_portfolio.py -> this PDF""", ParagraphStyle("c2", fontName="DVM", fontSize=7, leading=9, backColor=colors.HexColor("#f3f3f3"), borderPadding=4, spaceAfter=8)))
H2("Engineering principles")
BUL(["<b>Synthetic data by design.</b> Each generator encodes known truth (true concentrations, true capacity, true class labels), so a method can be tested against it. The cost is that results describe the method on idealised data, not real instruments or samples.",
     "<b>Reproducibility.</b> Fixed seeds, pinned library families in requirements.txt, and one command (<font name='DVM'>python Documentation/build_portfolio.py</font>) that regenerates every figure and table.",
     "<b>Verification before presentation.</b> Tests check scientific invariants (for example, simulated tank temperature against its analytic solution; peak areas against Gaussian theory) and software behaviour (validation errors, permissions, audit-chain tampering).",
     "<b>Stack.</b> NumPy, SciPy, pandas, scikit-learn, Matplotlib, FastAPI, Pydantic, SQLite, pytest."])
H2("Verification summary")
tc = tests.groupby("proj").size()
TBL([["Project", "Automated tests", "Passed"]] + [[k.replace("_", " ").replace("Project ", "P"), str(v), str((tests[(tests.proj == k) & (tests.res == "PASSED")]).shape[0])] for k, v in tc.items()] + [["<b>Total</b>", f"<b>{len(tests)}</b>", f"<b>{(tests.res == 'PASSED').sum()}</b>"]], [10, 3.5, 3.5])
NOTE("Verification (does the code do what it claims?) is not validation (is it fit for a regulated purpose?). No project here has undergone computerised-system validation, and none should be described as compliant with any regulation.")


# ================= PRACTICAL APPLICATIONS =================
H1("From portfolio to practice")
P("This portfolio is not a record of employment, and it does not claim operational experience. Its purpose is to show how the thinking used in laboratories and plants (review the data, decide against a specification, investigate, record, improve) can be turned into tested tools, and where that thinking has to stop and hand over to validated systems and trained people. The chapter maps the eight projects to four kinds of role.")
d = Drawing(480, 150)
for i, (t, f) in enumerate([("Sample or batch\nreceived", "#fff4d6"), ("Analysis and\ndata review\n(P1, P2, P7)", "#d9e6f5"), ("Result against\nspecification\n(OOS / OOT)", "#d9e6f5"), ("Deviation,\ninvestigation,\nCAPA (P3)", "#f8d0d0"), ("Disposition\nand release", "#d5ecd4")]):
    box(d, 4 + i * 95, 88, 82, 50, t, f, 7)
    if i < 4: arrow(d, 86 + i * 95, 113, 99 + i * 95, 113)
box(d, 4, 12, 150, 44, "Process monitoring\n(P4, P5, P6)\nyield, capacity, equipment health", "#d9e6f5", 7); box(d, 195, 12, 120, 44, "Safety and compliance\n(P8)\nhazards, storage, incidents", "#fff4d6", 7); box(d, 355, 12, 120, 44, "Quality records (P3)\naudit trail, signatures,\nmetrics", "#d5ecd4", 7)
arrow(d, 79, 56, 285, 88); arrow(d, 255, 56, 285, 88); arrow(d, 415, 56, 290, 88)
story += [d, Paragraph("Figure 2. Where each project sits in a laboratory and manufacturing quality workflow.", S["cap"])]
H2("Laboratory supervision")
P("A supervisor reviews analysts’ work, keeps instruments and reagents in a state of control, decides what happens to a doubtful result, and protects people.")
BUL(["<b>Second-person data review</b> (Project 1): checking residuals as well as R², asking whether a result is inside the uncertainty of the limit, and sending Batch D-type results for retest or escalation rather than release.",
     "<b>Control of equipment and materials</b> (Project 3): calibration due dates and reagent expiry that block results, and separate analyst and QA permissions.",
     "<b>Safe working</b> (Project 8): a hazard register, risk ranking, segregation checks, SDS review dates and incidents that open corrective actions."])
H2("Quality assurance")
P("QA owns the system that shows results can be trusted: deviations, CAPA, change control, trending and inspection readiness.")
BUL(["<b>Deviation and CAPA flow</b> (Projects 1 and 3): an OOS result opens a deviation, a deviation cannot close while its CAPA is open, and every step is recorded.",
     "<b>Data integrity</b> (Project 3): ALCOA+ mapped honestly to what exists and what is missing, and an audit trail that can be verified on request.",
     "<b>Trending</b> (Projects 4, 6 and 7): control charts, process capability, yield charts and stability regression with confidence bounds, which are the raw material of quality reviews.",
     "<b>Boundary:</b> a real quality system needs validation, authentication, procedures and training. This demonstrator shows the logic, not a compliant system."])
H2("Analytical development")
P("Development scientists build and justify methods, then show they are fit for purpose.")
BUL(["<b>Method performance</b> (Project 1): linearity, accuracy, precision, LOD and LOQ, with the reasoning for choosing between calculation approaches and for moving to weighted regression.",
     "<b>Spectral and multivariate methods</b> (Project 2): preprocessing choices, PCA and cross-validation that avoids leakage.",
     "<b>Product performance</b> (Project 7): dissolution comparison with f2 plus bootstrap and equivalence limits, release-model selection and stability-based shelf-life estimates.",
     "<b>Chromatography in biologics</b> (Project 6): capacity, resolution and pooling decisions."])
H2("Manufacturing operations")
P("Operations teams keep processes on target, find problems early and decide when to maintain or replace equipment.")
BUL(["<b>Early fault detection</b> (Project 4): the energy-balance residual flags a degrading heater while temperature still looks normal, which supports planned maintenance rather than a failure.",
     "<b>Asset and consumable planning</b> (Project 6): resin ageing regression estimates when capacity will fall below an acceptable level.",
     "<b>Process capability and yield</b> (Projects 4 and 6): Cpk, I-charts and step-yield tracking.",
     "<b>Data screening</b> (Project 5): robust detection of unit errors and implausible records before they enter reports."])
H2("What a real role needs beyond this portfolio")
BUL(["Working inside a validated quality system and written procedures (SOPs), with GMP training and inspection experience.",
     "Real instrument and chromatography data systems, measured data, and method transfer between sites and analysts.",
     "People leadership: training, coaching, prioritising work and managing investigations with other departments.",
     "Regulatory judgement: knowing when a statistical result is sufficient and when a risk assessment or expert opinion is also required."])
H2("Summary of transferable skills")
TBL([["Skill", "Evidence in this portfolio", "Projects"], ["Statistical judgement", "Residual diagnostics, ANOVA precision, bootstrap, confidence bounds, equivalence margins", "1, 5, 7"],
     ["Quality-system thinking", "OOS/OOT, deviation–CAPA rules, ALCOA+ gap analysis, audit-trail verification", "1, 3, 8"], ["Process understanding", "Mass and energy balances, PI control, fault detection, resin and yield trending", "4, 6"],
     ["Scientific software engineering", "Tested modules, APIs, databases, reproducible figures", "1–8"], ["Critical evaluation", "Every project states what it does not show, including where results looked too good", "1–8"]], [4, 10.2, 2.8])

# ================= PROJECT 1 =================
c = R1["cal"]; pr = R1["prec"]; rc = R1["rec"]; tb = R1["example"]["table"]
H1("Project 1 — Analytical Chemistry Data Intelligence")
GLANCE("Can an HPLC method be shown fit for purpose, and when is a passing result still risky?", "chromatogram processing, calibration, precision and recovery statistics, and a release decision rule.", f"repeatability RSD {fx(pr['rep_rsd'])} % and recovery {fx(rc['mean'], 1)} %; Batch C is OOS and Batch D passes but sits within the uncertainty of the limit.")
H2("Purpose and scientific background")
P("A reversed-phase HPLC-UV assay and impurity method is simulated, then processed the way an analyst would: baseline correction, peak integration, calibration, and evaluation of the performance characteristics defined in ICH Q2(R2) (linearity, range, accuracy, precision, detection and quantitation limits), ending with batch release decisions and out-of-specification (OOS) handling.")
H2("Data and methods")
BUL(["<b>Chromatograms.</b> Gaussian peaks for impurity A (2.6 min), analyte (4.0 min) and impurity B (5.8 min) on a drifting baseline (1.0 + 0.12t − 0.008t² mAU) with 0.05 mAU noise and 0.8 % injection-to-injection variability. Nominal analyte concentration 50 µg/mL; specification 95.0–105.0 % of label.",
     "<b>Baseline.</b> Asymmetric least squares: minimise Σ wᵢ(yᵢ − zᵢ)² + λ Σ (Δ²zᵢ)², with weights updated so points above the baseline (peaks) are down-weighted (λ = 10⁸, p = 0.001).",
     "<b>Integration.</b> Apex found on a Savitzky–Golay-smoothed trace; window ±3 × FWHM; trapezoidal area. Efficiency N = 5.54 (tR / W½)².",
     "<b>Calibration.</b> Six levels (5–100 µg/mL) in triplicate; ordinary least squares; residual standard deviation s<sub>yx</sub>; LOD = 3.3 s<sub>yx</sub>/S and LOQ = 10 s<sub>yx</sub>/S; lack-of-fit F test from replicate pure error.",
     "<b>Precision.</b> Repeatability (6 preparations) and intermediate precision (3 days × 6) by one-way ANOVA variance components: s²<sub>IP</sub> = s²<sub>within</sub> + s²<sub>between</sub>.",
     "<b>Decision rule.</b> Expanded uncertainty U = 2 s<sub>IP</sub>; a result passing the limit by less than U is flagged as within uncertainty of the limit."])
CODE(analytical, "als_baseline", 12)
FIG(O["p1"] / "p1_chromatogram.png", "Figure 3. Simulated chromatogram: raw signal and ALS baseline (a); baseline-corrected trace with integrated peaks (b).")
H2("Results")
TBL([["Peak", "tR (min)", "Height (mAU)", "Area (mAU·min)", "FWHM (min)", "Plates N"]] + [[n, fx(p["rt"]), fx(p["height"]), fx(p["area"], 3), fx(p["fwhm"], 3), f"{p['plates']:.0f}"] for n, p in tb.items()], [3, 2.2, 2.8, 3.2, 2.8, 2.5])
FIG(O["p1"] / "p1_validation.png", "Figure 4. Calibration with fitted line (a); residuals against concentration (b); recovery at 80, 100 and 120 % spike levels (c).")
TBL([["Validation parameter", "Result", "Criterion", "Met"]] + [[r.parameter, r.result, r.criterion, "yes" if r.met else "<b>no</b>"] for r in R1["summary"].itertuples()], [6.5, 3, 3.5, 2])
TBL([["Batch", "Result (% label)", "U (k=2)", "Imp. A area %", "Imp. B area %", "Status"]] + [[r.batch, fx(r.result_pct, 1), "± " + fx(r.U_pct, 1), fx(r.imp_A_area_pct), fx(r.imp_B_area_pct), r.status] for r in R1["batches"].itertuples()], [2, 2.8, 2, 2.6, 2.6, 5.6])
d = Drawing(480, 92); box(d, 2, 36, 78, 34, "OOS result\n(< 95 or > 105 %)", "#f8d0d0"); box(d, 100, 36, 96, 34, "Phase I laboratory\ninvestigation:\ncalc., standards, instrument,\nsample prep", "#fff4d6", 6.3)
box(d, 222, 52, 100, 28, "Assignable cause found:\ninvalidate, retest per SOP", "#d5ecd4", 6.5); box(d, 222, 8, 100, 30, "No assignable cause:\nPhase II investigation\n(process, batch records)", "#fff4d6", 6.3)
box(d, 352, 30, 120, 40, "Disposition, root cause,\nCAPA, record in QMS\n(Project 3)", "#d9e6f5", 6.5); arrow(d, 80, 53, 100, 53); arrow(d, 196, 60, 222, 64); arrow(d, 196, 46, 222, 24); arrow(d, 322, 64, 352, 56); arrow(d, 322, 24, 352, 44)
story += [d, Paragraph("Figure 5. OOS investigation flow implemented conceptually; Project 3 records its outputs.", S["cap"])]
H2("Critical evaluation")
BUL([f"<b>R² = {fx(c['r2'], 5)} is not proof of a good method.</b> It rewards range, not accuracy. The residuals here widen with concentration (Spearman ρ between |residual| and concentration = {fx(c['hetero_rho'])}) and fail a normality test (Shapiro p = {fx(c['shapiro_p'], 3)}), although the lack-of-fit test passes (p = {fx(c['lof_p'], 2)}). Weighted least squares (1/x or 1/x²) would be the next step.",
     f"<b>LOD depends on the method used.</b> The regression approach gives LOD = {fx(c['lod_reg'])} µg/mL (LOQ = {fx(c['loq_reg'])}); a baseline signal-to-noise approach (3 × noise / height) gives {fx(c['lod_sn'], 2)} µg/mL. The regression value is inflated by the proportional injection error at high concentration. ICH Q2 permits either, so the basis must be stated.",
     f"<b>Precision and accuracy are good because the simulation is kind.</b> Repeatability RSD {fx(pr['rep_rsd'])} %, intermediate precision {fx(pr['ip_rsd'])} %, mean recovery {fx(rc['mean'], 1)} % (95 % CI ± {fx(rc['ci'])}). There is no matrix effect, no sample-preparation error, no co-eluting peak and no column ageing.",
     "<b>Batch D</b> passes numerically but lies within the expanded uncertainty of the lower limit, which is exactly the situation where a simple pass/fail rule hides risk.",
     "<b>Not demonstrated:</b> specificity/forced degradation, robustness, system suitability limits, real instrument file import."])

# ================= PROJECT 2 =================
H1("Project 2 — Spectroscopy and Materials Characterisation")
GLANCE("Which polymer is this, and how should raw spectra be cleaned and compared?", "baseline correction, smoothing, peak assignment, PCA, clustering and a UV-Vis Beer–Lambert study.", f"four polymers separate perfectly ({R2['acc']*100:.0f} % cross-validated), which I treat as a limit of the synthetic data; stray light biases the UV-Vis ε low.")
H2("Purpose and scientific background")
P("Infrared spectroscopy identifies polymers by their characteristic vibrational bands. This project simulates FTIR-style spectra for four polymers with partly overlapping bands (polyethylene and polypropylene share C–H stretches), preprocesses them, assigns peaks, separates the classes by principal component analysis (PCA), and adds a UV-Vis Beer–Lambert example. Predictive materials modelling is deliberately left to Project 5.")
H2("Methods")
BUL(["<b>Synthetic spectra.</b> 30 spectra per polymer: Gaussian bands at literature-style positions, per-sample band shifts (σ = 1.5 cm⁻¹), 5 % intensity jitter, log-normal path-length scaling, curved baseline and noise.",
     "<b>Preprocessing.</b> ALS baseline removal, Savitzky–Golay smoothing (window 11, order 3), standard normal variate (SNV): x′ = (x − x̄)/s.",
     "<b>Peak assignment.</b> Prominence-based peak detection on class means, nearest-band lookup within ±14 cm⁻¹. This is a lookup, not identification: assignments require reference libraries and chemical judgement.",
     "<b>Chemometrics.</b> PCA on SNV spectra; k-means (k = 4) on the first three scores scored by adjusted Rand index; logistic regression on five principal components with PCA refitted inside each cross-validation fold to avoid leakage.",
     "<b>UV-Vis.</b> A = ε c l with 0.5 % stray light, A<sub>meas</sub> = −log₁₀[(T + s)/(1 + s)], showing non-linearity at high absorbance."])
FIG(O["p2"] / "p2_spectra.png", "Figure 6. Raw PET spectrum with ALS baseline (a); preprocessed class-mean spectra with detected peak positions (b).")
CODE(spectroscopy, "detect_peaks", 6); CODE(spectroscopy, "assign", 5)
H2("Results")
FIG(O["p2"] / "p2_pca_uvvis.png", "Figure 7. PCA score plot (a); simulated UV-Vis spectra at four concentrations (b); Beer–Lambert plot with fit to the linear range and visible deviation at high absorbance (c).")
uv = R2["uv"]; rows = [[k, ", ".join(f"{w:.0f}" for w, h, a in v[:5])] for k, v in R2["peaks"].items()]
TBL([["Polymer", "Detected peaks (cm⁻¹)"]] + rows, [4, 13])
P(f"PC1 and PC2 explain {R2['ratio'][0]*100:.0f} % and {R2['ratio'][1]*100:.0f} % of the variance. Five-fold cross-validated accuracy is {R2['acc']*100:.0f} % (SD {R2['acc_sd']*100:.1f}) and k-means recovers the classes with adjusted Rand index {fx(R2['ari'])}. In the UV-Vis example λ<sub>max</sub> = {uv['lam_max']:.0f} nm and ε = {uv['eps']:.0f} ± {uv['eps_ci']:.0f} L mol⁻¹ cm⁻¹ (true value 50 000); absorbance at 40 µM is {fx(uv['dev40'], 1)} % below the linear prediction.")
H2("Critical evaluation")
BUL(["<b>Perfect classification is a warning sign, not a result.</b> Synthetic classes differ by construction in a few strong bands, and the generator contains none of the real complications: additives and fillers, crystallinity changes, weathering, water, instrument drift between days, or ATR contact variability.",
     f"<b>The ε confidence interval excludes the true value.</b> The estimate is {fx((50000-uv['eps'])/500, 1)} % low because stray light also affects points inside the 'linear' range. This is a systematic error that the statistical interval cannot see.",
     "<b>Automated band assignment is only a lookup.</b> For example, the weak 2960 cm⁻¹ band in the synthetic PET is labelled by nearest match as a CH₃ stretch, and unmatched bands are reported as unassigned rather than forced.",
     "<b>Not demonstrated:</b> Raman spectroscopy (a possible extension), real spectral libraries, calibration transfer, validation on measured spectra."])

# ================= PROJECT 3 =================
H1("Project 3 — Laboratory Quality Management System")
GLANCE("How do laboratory records stay trustworthy when something goes wrong?", "an API with roles, OOS/OOT detection, CAPA rules, signatures and a hash-chained audit trail.", "results on out-of-calibration instruments are blocked, deviations open automatically, and a test shows altered audit rows are detected.")
H2("Purpose and scientific background")
P("A laboratory generates records, and a quality system makes them trustworthy: who did what, when, with which equipment, and what happened when something went wrong. This demonstrator implements the core data model and workflow logic as a FastAPI service on SQLite: samples, results, equipment calibration, reagents, deviations (including automatic OOS and OOT detection), CAPA, change control, controlled documents, role-based permissions, signatures and a hash-chained audit trail.")
d = Drawing(480, 96); box(d, 4, 34, 80, 34, "Client\n(Swagger UI, scripts)", "#fff4d6"); box(d, 120, 8, 170, 80, "", "#eef3fa"); txt(d, 205, 77, "FastAPI service", 7.5)
box(d, 128, 46, 70, 24, "RBAC check\n(X-Role header)", "#d9e6f5", 6.3); box(d, 212, 46, 70, 24, "Pydantic\nvalidation", "#d9e6f5", 6.3); box(d, 170, 14, 76, 24, "Business rules\nOOS / OOT / blocks", "#d9e6f5", 6.3)
box(d, 326, 54, 140, 30, "records (JSON)  |  signatures", "#d5ecd4", 6.5); box(d, 326, 10, 140, 34, "audit: append-only triggers\n+ SHA-256 hash chain", "#d5ecd4", 6.5)
arrow(d, 84, 51, 120, 51); arrow(d, 290, 66, 326, 69); arrow(d, 290, 34, 326, 28)
story += [d, Paragraph("Figure 8. Architecture. Identity is taken from request headers (demonstration only; production needs authentication).", S["cap"])]
H2("Implemented modules and honest coverage")
TBL([["Module", "Status", "What exists"], ["Sample management", "Implemented", "Registration with batch link; results require an existing sample"],
     ["Equipment", "Implemented", "Calibration due date; results on an out-of-calibration instrument are rejected (HTTP 409)"], ["Reagents", "Implemented", "Lot and expiry; expired reagent blocks results"],
     ["OOS management", "Implemented", "Result outside limits opens a major deviation automatically"], ["OOT management", "Simple rule", "Within-spec result more than 3 SD from the mean of ≥ 5 prior in-spec results opens a minor deviation"],
     ["CAPA", "Implemented", "Linked to a deviation; a deviation cannot close while a linked CAPA is open"], ["Change control, documents", "Records only", "Status fields stored; no approval routing or version enforcement"],
     ["Audit trail", "Tamper-evident", "Append-only triggers plus SHA-256 chain; verification endpoint detects altered rows"], ["Electronic signature", "Concept", "HMAC over user, record, meaning, time and content hash; becomes invalid if the record changes"],
     ["Reporting", "Basic", "/metrics: open deviations, open CAPA, overdue equipment, expired reagents"]], [3.4, 2.9, 10.7])
FIG_STEPS = [["Step", "Request", "HTTP", "Response (truncated)"]] + [[a, b, str(cd), "<font name='DVM' size='6'>" + re.sub(r"[<>&]", "", e) + "</font>"] for a, b, cd, e in R3["steps"]]
H2("Evidence: scripted API session"); TBL(FIG_STEPS, [3.4, 4.0, 1.4, 8.2])
m = R3["metrics"]
P(f"After the session the metrics endpoint reports {m['results']} results, {m['oos_deviations']} OOS deviation, {m['open_capa']} open CAPA, {m['overdue_equipment']} overdue instrument and {m['audit_events']} audit events; the hash-chain verification returns <b>{'valid' if R3['chain_valid'] else 'INVALID'}</b>. A test then alters an audit row and confirms that verification fails and names the first bad row.")
CODE(lqms, "log", 12)
H2("Data-integrity principles (ALCOA+) mapped honestly")
TBL([["Principle", "Demonstrated", "Gap"], ["Attributable", "User and role stored with every audit event", "Identity is a header, not authenticated"], ["Contemporaneous", "Server-side UTC timestamps", "No clock synchronisation or instrument time checks"],
     ["Original / Accurate", "Schema validation; limits checked on entry", "No raw instrument data capture"], ["Complete / Consistent", "Referential checks; deviation–CAPA rules", "No dual review or batch-record linkage"],
     ["Enduring / Available", "SQLite; read endpoints", "Demo uses in-memory storage; no backup, retention or restore tests"]], [3.5, 7, 6.5])
H2("Critical evaluation")
BUL(["<b>Database triggers and a hash chain make tampering detectable, not impossible.</b> Anyone with database owner rights could rebuild the entire chain. Real systems need access control, external anchoring or write-once storage, and procedural controls.",
     "<b>Regulatory frameworks are design inputs here, not claims.</b> GMP principles, ISO/IEC 17025 expectations, EU GMP Annex 11 and 21 CFR Part 11 inform the feature choices. Compliance would additionally require authentication, signature manifestation and linking, validation (for example following a GAMP 5 risk-based approach), SOPs and training.",
     "<b>The OOT rule is deliberately simple.</b> It ignores trends, seasonality and method changes."])

# ================= PROJECT 4 =================
H1("Project 4 — Chemical Process Monitoring Digital Twin")
GLANCE("How can a heater fault be detected when the temperature controller hides it?", "a dynamic tank model with PI control, five fault scenarios and four monitoring methods.", "a heater efficiency loss is caught only by the energy-balance residual, a capacity loss only by temperature and saturation signals, and SPC alone gives false alarms.")
H2("Purpose and process description")
P("A continuous stirred tank holds 500 kg of water-like liquid (c<sub>p</sub> = 4.18 kJ/kg·K). Feed enters at 10 kg/s and 20 °C and is heated to a 50 °C set-point by an electric heater (1254 kW at design duty, 1500 kW capacity; a hypothetical pilot-scale specification chosen for clean numbers). The twin simulates the process, controls it with a PI loop, injects faults and compares monitoring methods.")
d = Drawing(480, 150); box(d, 205, 40, 90, 80, "", "#d9e6f5"); txt(d, 250, 98, "TK-101", 8); txt(d, 250, 86, "Stirred tank, 500 kg", 6.5)
d.add(Rect(222, 52, 56, 12, fillColor=colors.white, strokeColor=colors.black)); txt(d, 250, 55, "E-101 heater", 6.5)
d.add(Circle(120, 100, 14, fillColor=colors.white, strokeColor=colors.black)); txt(d, 120, 98, "P-101", 6.5)
arrow(d, 10, 100, 106, 100); txt(d, 55, 108, "S1 feed", 6.5); arrow(d, 134, 100, 205, 100); arrow(d, 295, 100, 470, 100); txt(d, 385, 108, "S2 product", 6.5)
txt(d, 55, 88, "10 kg/s, 20 °C", 6.3); txt(d, 385, 88, "10 kg/s, 50 °C", 6.3); txt(d, 250, 28, "Q = 1254 kW (design)", 6.5); arrow(d, 250, 34, 250, 52)
story += [d, Paragraph("Figure 9. Process flow diagram (concept; omits relief, utilities and downstream).", S["cap"])]
d = Drawing(480, 150); box(d, 205, 40, 90, 70, "", "#d9e6f5"); txt(d, 250, 92, "TK-101", 8); d.add(Rect(222, 52, 56, 12, fillColor=colors.white, strokeColor=colors.black)); txt(d, 250, 55, "E-101", 6.5)
arrow(d, 10, 90, 205, 90); arrow(d, 295, 90, 470, 90); bubble(d, 90, 105, "FT-101"); d.add(Line(90, 94, 90, 90))
bubble(d, 330, 112, "TT-101"); d.add(Line(330, 101, 330, 90)); bubble(d, 400, 135, "TIC-101", 12); bubble(d, 250, 135, "TAL-101", 12); bubble(d, 120, 30, "JT-101", 11)
bubble(d, 330, 30, "TY-101", 11); arrow(d, 336, 101, 392, 128, [2, 2]); arrow(d, 388, 128, 340, 40, [2, 2]); arrow(d, 322, 34, 262, 52, [2, 2]); arrow(d, 322, 106, 262, 130, [2, 2]); arrow(d, 250, 52, 130, 32, [2, 2])
txt(d, 440, 138, "set-point 50 °C", 6)
story += [d, Paragraph("Figure 10. Instrumentation diagram (ISA-style tags, concept only). TT: temperature transmitter, TIC: PI controller, TY: heater power controller, TAL: low-temperature alarm, FT: feed flow, JT: heater power. Dashed lines are signals.", S["cap"])]
TBL([["Stream", "Mass flow (kg/s)", "T (°C)", "Phase", "Note"], ["S1 feed", "10.0", "20", "liquid", "water-like; 1 bar"], ["S2 product", "10.0", "50", "liquid", "holdup constant (overflow)"], ["E-101 duty", "–", "–", "–", "1254 kW = 10 × 4.18 × 30"]], [3, 3, 2, 2.5, 6.5])
H2("Model and monitoring methods")
EQ("M c<sub>p</sub> dT/dt = F c<sub>p</sub> (T<sub>in</sub> − T) + η Q &nbsp;&nbsp;&nbsp;&nbsp; τ = M/F = 50 s &nbsp;&nbsp;&nbsp;&nbsp; T<sub>ss</sub> = T<sub>in</sub> + η Q / (F c<sub>p</sub>)")
EQ("u = K<sub>p</sub> e + ∫ K<sub>i</sub> e dt (clamped to 0…Q<sub>max</sub>, with anti-windup) &nbsp;&nbsp; K<sub>p</sub> = 100 kW/K, K<sub>i</sub> = 2 kW/(K·s)")
BUL(["<b>SPC.</b> Individuals chart on 1-minute means; limits x̄ ± 2.66 MR̄ from the first 50 minutes; alerts on one point outside (rule 1) or three consecutive (rule 3). Process capability C<sub>pk</sub> against 48–52 °C.",
     "<b>Energy-balance residual.</b> r = Q<sub>cmd</sub> − F c<sub>p</sub> (T − T<sub>in</sub>), 10-minute rolling mean; alert above 5 % of design duty (62.7 kW). It sees heater degradation even when the controller hides it.",
     "<b>Alarms.</b> Low-temperature alarm below 48 °C for two minutes; heater-saturation alarm when the command sits at capacity for five minutes.",
     "<b>Scenarios (fault at t = 150 min).</b> Normal; disturbance (−5 K feed for 10 min from t = 60); heater efficiency η = 0.85 under PI control; capacity cut to 75 % under PI control; open-loop duty cut to 75 %."])
CODE(twin, "simulate", 10, start='if cfg.get("open")', end="I += KI * e")
H2("Results")
FIG(O["p4"] / "p4_scenarios.png", "Figure 11. Scenario comparison: temperature with SPC limits (a), controller output (b) and energy-balance residual (c). Vertical line: fault time.")
FIG(O["p4"] / "p4_response.png", "Figure 12. Simulated open-loop response to a 100 → 75 % duty reduction against the analytic first-order solution (a); PI rejection of a −5 K feed-temperature step, 1 s data (b).")
tt = R4["table"]; cols = ["SPC 3-in-row", "SPC single point", "Low-temp alarm (<48 C)", "Energy residual", "Heater saturation"]
TBL([["Scenario"] + ["SPC rule 3", "SPC rule 1", "Low-T alarm", "Energy residual", "Saturation"]] + [[r["scenario"]] + [f"{r[k]}  [{r[k + ' (pre-fault false)']}]" for k in cols] for _, r in tt.iterrows()], [2.8, 2.9, 2.9, 2.9, 2.9, 2.9])
n = R4["res"]
P(f"Detection times are minutes after the fault; numbers in square brackets count alerts raised <i>before</i> t = 150, which are false alarms. Measured C<sub>pk</sub> in normal operation is {fx(n['normal']['cpk'])}. For the 85 % efficiency fault the estimated heater effectiveness over the last hour is {fx(n['efficiency']['heater_effectiveness'], 2)}.")
H2("Critical evaluation")
BUL(["<b>Closed-loop control hides faults.</b> With η = 0.85 the temperature stays on target after a short transient while the heater works 17 % harder; only the energy residual flags it. With a capacity cut the opposite holds: the residual is silent (the heater is saturated and the balance still closes) while temperature, SPC and the saturation alarm respond. The methods are complementary.",
     f"<b>False alarms are real.</b> The single-point SPC rule alerts in fault-free operation, and the disturbance scenario produces {int(tt.loc[tt.scenario=='disturbance', 'SPC 3-in-row (pre-fault false)'].iloc[0])} rule-3 alerts before the fault because limits learned from calm data are too tight for a known disturbance. Real implementations need disturbance-aware logic, alarm deadbands and rationalisation.",
     "<b>It is a lumped model.</b> Perfect mixing, constant properties, no heater lag, no sensor dynamics, ideal level control. The PI tuning is not optimised, and real alarm management follows a documented philosophy (for example, EEMUA 191 principles).",
     "<b>Not demonstrated:</b> gradual degradation and trend-based predictive maintenance, nonlinear valves, multivariable control, HAZOP/SIL work."])

NICE = {'hardness_HV': 'hardness', 'modulus_GPa': 'Young’s modulus', 'conductivity_WmK': 'thermal conductivity', 'density': 'density', 'strength_MPa': 'tensile strength'}
# ================= PROJECT 5 =================
H1("Project 5 — Materials Characterisation and Predictive Analytics")
GLANCE("Can material class be predicted from bulk properties, and how are bad records found?", "a random forest with repeated cross-validation, baselines, an external set and two anomaly detectors.", f"accuracy {fx(R5['acc'])} against a {fx(R5['dummy'])} baseline, but logistic regression does as well; the robust detector recalls {fx(R5['rec'])} of injected errors at {fx(R5['prec'])} precision.")
H2("Purpose and data")
P("This project tests whether material class (polymer, alloy, ceramic, composite) can be predicted from bulk properties: density, Young’s modulus, tensile strength, hardness and thermal conductivity. Data are generated from log-normal distributions with orders of magnitude typical of each class and a shared stiffness/hardness latent factor. Classes deliberately overlap (for example, composites with polymers in density and with alloys in strength). The earlier 100 % accuracy in the first version of this portfolio came from near-perfectly separated classes; this version reduces that problem but cannot remove it, because the generator is still simple.")
TBL([["Class (n = 100 each)", "Density g/cm³", "Modulus GPa", "Strength MPa", "Hardness HV", "Conductivity W/m·K"]] + [[k] + [fx(R5["summary"].loc[k, p], 1 if p != "conductivity_WmK" else 2) for p in materials.PROPS] for k in materials.CLASSES], [3.6, 2.7, 2.7, 2.9, 2.7, 3])
P("Table: class medians of the generated training set. Values are illustrative orders of magnitude, not a materials database.")
H2("Methods")
BUL(["<b>Validation design.</b> Repeated stratified 5 × 3 cross-validation; baselines (majority class and logistic regression); then an <i>external</i> set of 160 records generated with a different seed, a +8 % modulus shift, −10 % hardness shift and 30 % wider strength scatter to mimic a different laboratory.",
     "<b>Model.</b> Random forest (300 trees) on log₁₀ properties; feature importance by permutation on a held-out quarter of the training data.",
     "<b>Correlation.</b> Spearman rank correlation of pooled properties.",
     "<b>Anomaly detection.</b> Twelve records are corrupted by unit-style errors (a property multiplied or divided by 10) and detected per class with Isolation Forest and with a robust Mahalanobis distance (minimum covariance determinant, χ² 99 % threshold), scored by precision and recall against the known corruptions."])
CODE(materials, "mahalanobis_flags", 8)
FIG(O["p5"] / "p5_overview.png", "Figure 13. Density–modulus map with flagged anomalies (a); Spearman correlations (b); permutation feature importance (c).")
H2("Results")
FIG(O["p5"] / "p5_confusion.png", "Figure 14. Confusion matrices: cross-validated predictions on the training data (a) and the external shifted set (b).")
TBL([["Evaluation", "Accuracy", "Comment"], ["Majority-class baseline", fx(R5["dummy"]), "Chance level for 4 balanced classes"], ["Logistic regression (CV)", fx(R5["lr_acc"]), "A simple linear model does as well or better"],
     ["Random forest (CV)", f"{fx(R5['acc'])} ± {fx(R5['acc_sd'])}", f"Macro F1 {fx(R5['f1'])}; errors mostly alloy/ceramic/composite"], ["Random forest, external set", fx(R5["ext_acc"]), f"Macro F1 {fx(R5['ext_f1'])}"]], [5, 3, 9])
TBL([["Anomaly method", "Recall", "Precision"], ["Isolation Forest (per class)", fx(R5["rec_if"]), fx(R5["prec_if"])], ["Robust Mahalanobis (per class)", fx(R5["rec"]), fx(R5["prec"])]], [7, 3, 3])
imp = R5["imp"].sort_values(ascending=False)
P(f"Hardness is the most informative property (permutation importance {fx(imp.iloc[0], 2)}), followed by {NICE[imp.index[1]]} and {NICE[imp.index[2]]}. Density and modulus are positively correlated in the pooled data (Spearman ρ = {fx(R5['corr'].loc['density', 'modulus_GPa'])}), largely through class differences.")
H2("Critical evaluation")
BUL([f"<b>The external set did not make the task harder.</b> Accuracy on it ({fx(R5['ext_acc'])}) is not lower than cross-validation ({fx(R5['acc'])}) because it comes from the same generator with a mild shift. It tests code and procedure, not generalisation. Only measured data from an independent source can do that.",
     "<b>Model complexity is not justified.</b> Logistic regression performs at least as well as the random forest, which is the usual outcome when classes differ mostly in log-property means.",
     f"<b>The robust detector finds more errors but at a price.</b> Recall {fx(R5['rec'])} against {fx(R5['rec_if'])} for Isolation Forest, with precision only {fx(R5['prec'])}, so most flags would need review. Using known class labels also gives the detectors an advantage over a real screening setting.",
     "<b>Explainability here is limited to permutation importance.</b> Importances of correlated features are shared unpredictably; they describe the model, not the physics."])

# ================= PROJECT 6 =================
H1("Project 6 — Biopharmaceutical Process Analytics")
GLANCE("How much antibody can a Protein A column capture, and how long will the resin last?", "breakthrough-curve fitting, cycle yield and clearance statistics, resin ageing, and ion-exchange pooling.", f"DBC10 rises from {fx(R6['bt'][0]['dbc_fit'], 0)} to {fx(R6['bt'][2]['dbc_fit'], 0)} mg/mL with residence time, and resin reaches 80 % of initial capacity after about {R6['n80']:.0f} cycles.")
H2("Purpose and scientific background")
P("Monoclonal antibody purification typically captures product on Protein A resin and polishes charge variants by ion exchange. This project models the quantities process scientists track: dynamic binding capacity (DBC) from breakthrough curves, step yield, host-cell-protein (HCP) clearance, resin ageing, and the yield–purity trade-off when pooling a cation-exchange (CEX) elution.")
H2("Methods")
BUL(["<b>Breakthrough (Thomas model).</b> C/C₀ = 1 / {1 + exp[(k<sub>Th</sub>/Q)(q₀ V<sub>c</sub> − C₀ V)]}. A 5 mL column, 5 mg/mL feed, true capacity q₀ = 45 mg/mL and k<sub>Th</sub> = 0.10 mL/(mg·min); curves at 2, 4 and 6 min residence time with 1 % noise; q₀ and k<sub>Th</sub> recovered by non-linear least squares.",
     "<b>DBC10.</b> Capacity at 10 % breakthrough, from the fitted model: DBC10 = q₀ − (Q/k<sub>Th</sub>) ln 9 / V<sub>c</sub>, so it rises with residence time.",
     "<b>Cycles.</b> 40 simulated cycles loaded to 80 % of DBC10 with 0.35 % capacity loss per cycle; flow-through loss by numerical integration of the breakthrough curve; elution recovery 95 ± 1 %; HCP log reduction value (LRV) 2.5 ± 0.12 from 300 000 ppm feed. Resin lifetime from linear regression of DBC10; yield I-chart (limits from the first 20 cycles).",
     "<b>CEX profile.</b> Three Gaussian variants (acidic 22 %, main 68 %, basic 10 %); fitted by non-linear least squares; resolution R<sub>s</sub> = 1.18 Δt / (W<sub>½,1</sub> + W<sub>½,2</sub>); pool window chosen by scanning start/end points for maximum main-peak recovery with ≥ 90 % main-variant purity."])
CODE(bioprocess, "thomas", 4); CODE(bioprocess, "dbc10", 3)
FIG(O["p6"] / "p6_breakthrough.png", "Figure 15. Simulated breakthrough data with Thomas fits at three residence times (a); fitted and true DBC10 (b).")
H2("Results")
FIG(O["p6"] / "p6_cycles.png", "Figure 16. CEX variant deconvolution with the selected pool (a); DBC10 against cycle number (b); step-yield individuals chart (c).")
bt = R6["bt"]; cy = R6["cyc"]; ix = R6["iex"]; pl = ix["pool"]
TBL([["Residence time", "q₀ fitted", "DBC10 fitted", "DBC10 model truth"]] + [[f"{b['rt']:.0f} min", fx(b["q0"], 1) + " mg/mL", fx(b["dbc_fit"], 1) + " mg/mL", fx(b["dbc_true"], 1) + " mg/mL"] for b in bt], [3.5, 3.5, 3.5, 4])
TBL([["Quantity", "Value"], ["Mean step yield over 40 cycles", f"{fx(cy.yield_pct.mean(), 1)} % (SD {fx(cy.yield_pct.std(), 1)})"], ["Mean HCP in pool", f"{cy.hcp_ppm.mean():.0f} ppm (LRV {fx(cy.lrv.mean())})"],
     ["DBC10 trend", f"{fx(R6['reg'].slope, 3)} mg/mL per cycle; 80 % of initial reached after about {R6['n80']:.0f} cycles"], ["Yield chart", f"{int(cy.out.sum())} of 40 cycles outside limits"],
     ["CEX variants (fitted vs true)", f"{ix['pct'][0]:.1f} / {ix['pct'][1]:.1f} / {ix['pct'][2]:.1f} % vs 22 / 68 / 10 %"], ["Resolution, acidic/main and main/basic", f"{fx(ix['rs_acidic'])} and {fx(ix['rs_basic'])} (baseline separation needs ≥ 1.5)"],
     ["Selected pool", f"{fx(pl['start'], 1)}–{fx(pl['end'], 1)} CV: purity {pl['purity']*100:.1f} %, main-variant recovery {pl['recovery']*100:.1f} %"]], [6.5, 10.5])
H2("Critical evaluation")
BUL(["<b>The Thomas model is empirical.</b> It assumes second-order reversible kinetics, no axial dispersion and no pore diffusion limitation. Fitted parameters recover the simulation exactly because the simulation uses the same equation; real breakthrough data rarely fit so well, and a mechanistic model (for example, general rate) would be needed for scale-up.",
     "<b>HCP, DNA and monomer values are random draws</b> around typical orders of magnitude, with no link to resin state. They illustrate how clearance is summarised, not what a real clone will do.",
     "<b>Pooling uses the known component curves.</b> In practice purity is measured off-line on fractions, so the real optimisation is noisier and slower.",
     "<b>Resin ageing is linear by construction.</b> Real capacity loss often accelerates and depends on cleaning chemistry (caustic exposure) and feed.",
     "<b>Not demonstrated:</b> viral clearance, affinity-ligand leaching, scale-up, process validation."])

# ================= PROJECT 7 =================
H1("Project 7 — Pharmaceutical Formulation and Dissolution Analytics")
GLANCE("Are two formulations similar, and how long does the product stay within specification?", "f2 similarity with bootstrap, release-model selection, acceptance staging and stability regression.", f"Test A is similar (f2 = {fx(R7['comp'][0]['f2'], 1)}), Test B is not (f2 = {fx(R7['comp'][1]['f2'], 1)}); the limiting statistical shelf-life estimate is {fx(R7['claim'], 1)} months.")
H2("Purpose and scientific background")
P("Dissolution testing links formulation to performance. This project simulates 12-tablet dissolution profiles for a reference and two test formulations, compares them with the f2 similarity factor and complementary statistics, fits release-kinetic models, applies a simplified acceptance scheme, and estimates shelf life from stability data.")
H2("Methods")
BUL(["<b>Profiles.</b> Weibull release F(t) = F<sub>max</sub>[1 − exp(−(t/t<sub>d</sub>)<sup>β</sup>)]; reference t<sub>d</sub> = 16 min, test A 18 min (similar), test B 32 min (slower); 5 % tablet-to-tablet variation in t<sub>d</sub> and 1.5 % absolute assay noise; sampling at 5, 10, 15, 20, 30, 45, 60 and 90 min.",
     "<b>f2.</b> f<sub>2</sub> = 50 log₁₀{[1 + (1/n) Σ (R<sub>t</sub> − T<sub>t</sub>)²]<sup>−1/2</sup> × 100} on mean profiles, using only one point after both exceed 85 % and requiring CV ≤ 20 % at the first point and ≤ 10 % after; f2 ≥ 50 indicates similarity. A bootstrap over tablets (2000 resamples) gives the 5th percentile of f2.",
     "<b>Complementary statistic.</b> Welch t-test and 90 % confidence interval of the 30-minute difference against a ±10 % margin.",
     "<b>Kinetic models.</b> Zero order, first order, Higuchi, Korsmeyer–Peppas (points ≤ 70 % released, exponent n) and Weibull; ranking by AIC on the full data set only (Peppas uses a subset and is not ranked).",
     "<b>Acceptance.</b> Simplified two-stage scheme at Q = 80 % at 45 min (S1: six units each ≥ Q + 5 %; S2: twelve units, mean ≥ Q, none below Q − 15 %). This is a teaching simplification, not a pharmacopoeial implementation.",
     "<b>Stability.</b> Three batches, 0–24 months: linear regression and the one-sided 95 % confidence bound on the mean for assay (limit 95.0 %) and a degradant (limit 0.5 %), after the principle of ICH Q1E."])
CODE(dissolution, "f2", 8)
FIG(O["p7"] / "p7_dissolution.png", "Figure 17. Mean dissolution profiles (± SD, n = 12) with Weibull fit (a); bootstrap distributions of f2 (b); AIC of full-data kinetic models for the reference (c).")
H2("Results")
A, B = R7["comp"]; mo = R7["models"]; kp = mo["Korsmeyer-Peppas"]["params"]
TBL([["Comparison to reference", "f2", "Points used", "CV rule met", "f2 bootstrap 5th pct", "30 min difference (90 % CI)", "Welch p"]] +
    [[c_["test"], fx(c_["f2"], 1), str(c_["points"]), "yes" if c_["cv_ok"] else "no", fx(c_["f2_boot_p5"], 1), f"{fx(c_['d30'], 1)} ({fx(c_['ci30'][0], 1)} to {fx(c_['ci30'][1], 1)})", f"{c_['p30']:.3g}"] for c_ in (A, B)], [2.5, 1.5, 2, 2, 2.8, 4.2, 2])
TBL([["Model (reference mean)", "Adjusted R²", "AIC"]] + [[k, fx(v["r2adj"], 4) if np.isfinite(v["r2adj"]) else "–", fx(v["aic"], 1) if np.isfinite(v["aic"]) else "not ranked (subset)"] for k, v in mo.items()], [6, 3, 5])
P(f"Weibull is selected (t<sub>d</sub> = {fx(mo['Weibull']['params'][1], 1)} min, β = {fx(mo['Weibull']['params'][2], 2)}, recovering the generating values). The Korsmeyer–Peppas exponent is n = {fx(kp[1], 2)} from three points only. Acceptance results: " + ", ".join(f"{k} {v}" for k, v in R7["acc"].items()) + ".")
FIG(O["p7"] / "p7_stability.png", "Figure 18. Stability regression for Batch 1: assay (a) and degradant (b), with the one-sided 95 % bound and the time at which it meets the limit.")
TBL([["Batch", "Assay slope (%/month)", "Shelf life, assay bound (months)", "Shelf life, degradant bound (months)"]] + [[k, fx(v["a"]["r"].slope, 3), fx(v["a"]["shelf"], 1), fx(v["d"]["shelf"], 1) + (" (capped)" if v["d"]["capped"] else "")] for k, v in R7["stab"].items()], [3, 4, 5, 5])
P(f"The most limiting statistical estimate is <b>{fx(R7['claim'], 1)} months</b>.")
H2("Critical evaluation")
BUL([f"<b>Statistical significance and practical equivalence differ.</b> Test A is {fx(abs(A['d30']), 1)} % lower at 30 min with p = {A['p30']:.3f}, yet f2 = {fx(A['f2'], 1)} and the whole 90 % interval lies well within ±10 %. A p-value alone would have mislabelled it as different.",
     "<b>f2 has known limits.</b> It ignores variability beyond the CV rule, depends on the chosen time points and is not valid for very rapidly dissolving products; model-independent and model-dependent multivariate approaches exist for those cases.",
     "<b>AIC with eight points is weak evidence.</b> Weibull wins partly because it has three parameters and generated the data. n from Korsmeyer–Peppas is phenomenological; mechanistic labels (Fickian, anomalous, case II) would be over-interpretation here.",
     f"<b>The shelf-life figure is a statistical estimate, not a claim.</b> A real claim needs batch poolability testing (ANCOVA, which is not implemented; the minimum across batches is used instead), long-term and accelerated conditions, packaging, and regulatory limits on extrapolation beyond the observed 24 months."])

# ================= PROJECT 8 =================
H1("Project 8 — Chemical Safety and Intelligence")
GLANCE("What hazards are on site, and are the controls and storage adequate?", "a register with GHS parsing, risk scoring, segregation checks, SDS review and incident-to-CAPA rules.", f"{len(R8['reg'])} chemicals scored, 2 seeded storage conflicts detected, {len(R8['sds'])} safety data sheets overdue for review.")
H2("Purpose and scientific background")
P("Laboratories must know what they hold, what it can do and whether controls are adequate (in the UK, under COSHH and CLP/GHS). This project builds a chemical register with GHS hazard parsing, a transparent semi-quantitative risk score, storage-segregation checks, safety-data-sheet (SDS) review dates, and incident reporting that opens CAPA automatically.")
NOTE("The H-statements, quantities and scores are illustrative demonstration data entered from general knowledge. They must not be used for real hazard assessment. Always use the supplier SDS and a suitable and sufficient COSHH assessment.")
H2("Methods")
BUL(["<b>Hazard parsing.</b> Combined codes such as H302+H312+H332 are split; pictograms are derived by rule (flammable, oxidiser, corrosive, acute toxic, harmful/irritant, health hazard, environment).",
     "<b>Hazard score H (1–5)</b> is the highest score of any H-statement (for example H300/H310/H340/H350 = 5; H314, H301, H225 = 3–4). <b>Exposure score E (1–5)</b> = round of the mean of quantity, volatility and frequency scores, minus one if used in a fume cupboard or LEV.",
     "<b>Risk R = H × E</b>: ≤ 4 low, 5–9 medium, 10–15 high, ≥ 16 very high. A precautionary floor sets chemicals with H = 5 to at least High, because the product alone ranked a 0.1 kg acute toxin below ethanol.",
     "<b>Segregation.</b> Cabinet contents are checked for incompatible pairs: acid/base, azide/acid, oxidiser/flammable.",
     "<b>SDS review</b> flags sheets older than three years (an organisational policy, adjustable). <b>Incidents</b> with severity ≥ 2 open a CAPA automatically; closure time and overdue (> 60 day) open CAPA are tracked."])
CODE(chemsafety, "exposure_score", 8); CODE(chemsafety, "level", 6)
FIG(O["p8"] / "p8_risk.png", "Figure 19. Risk matrix with register entries (a) and distribution of risk levels (b).")
H2("Results")
reg = R8["reg"].sort_values("risk", ascending=False)
TBL([["Chemical", "H", "E", "R", "Level", "Main controls"]] + [[r["name"], str(r.H), str(r.E), str(r.risk), r.level, r.controls] for _, r in reg.head(8).iterrows()], [3.2, .8, .8, .8, 1.8, 9.6])
sg = R8["seg"]
TBL([["Cabinet", "Conflict", "Chemicals involved"]] + [[r.cabinet, r.pair, r.incompatible] for r in sg.itertuples()], [2.5, 3, 11.5])
FIG(O["p8"] / "p8_incidents.png", "Figure 20. GHS pictograms across the register (a) and simulated incident frequency by month (b).")
P(f"The register holds {len(R8['reg'])} chemicals: " + ", ".join(f"{v} {k.lower()}" for k, v in R8["levels"].items()) + f". Two seeded storage errors (sodium azide and ammonia solution in the acids cabinet) are detected as {len(sg)} conflict findings and cleared when the items are relocated (verified by a test). {len(R8['sds'])} safety data sheets are older than three years. Of {len(R8['inc'])} simulated incidents over 18 months, CAPA closure averaged {fx(R8['mean_ttc'], 0)} days, with {R8['open_capa']} open and {R8['overdue_capa']} overdue.")
H2("Critical evaluation")
BUL(["<b>H × E scoring is crude.</b> It trades quantity and frequency against intrinsic hazard, so large-volume, moderately hazardous solvents outrank small quantities of severe poisons unless a floor rule intervenes. A real assessment also considers physical form, dustiness, exposure limits, task duration and who is exposed.",
     "<b>The HSE’s COSHH Essentials control-banding approach is not implemented</b>; this scheme is a transparent teaching alternative.",
     "<b>Segregation rules are generic.</b> They omit water-reactives, peroxide formers, hypochlorite–acid and many specific incompatibilities.",
     "<b>Incident data are random.</b> The trend chart demonstrates reporting mechanics, not safety performance."])

# ================= VALIDATION & LIMITS =================
H1("Validation, testing and limitations")
H2("What the tests establish")
TBL([["Project", "Representative checks"], ["1 Analytical", "Peak area equals Gaussian theory within 2 %; retention times recovered; OOS, pass and within-uncertainty decisions"], ["2 Spectroscopy", "Classification and clustering thresholds; PET carbonyl band found and assigned; Beer–Lambert ε and stray-light deviation"],
     ["3 QMS", "Schema errors (422), role denial (403), OOS/OOT deviations, blocked results on overdue equipment and expired reagents, CAPA–deviation rule, signature invalidation, audit-chain tamper detection"],
     ["4 Digital twin", "Design duty 1254 kW; simulation within 0.2 K of the analytic first-order solution; steady-state energy balance; no false alarms in normal runs; each fault path detected"],
     ["5 Materials", "Balanced classes; accuracy well above baseline but below 100 %; separate external set; anomaly recall"], ["6 Biopharma", "Thomas limits; fitted DBC10 within 1.5 mg/mL of truth; resin trend; CEX resolution and pool purity"],
     ["7 Dissolution", "f2 identity and known value; similarity decisions; Weibull selected by AIC; acceptance stages; confidence-bound shelf-life logic"], ["8 Chemical safety", "H-code parsing, pictograms, scores, segregation conflicts found and resolved, SDS and CAPA rules"]], [3, 14])
H2("Consolidated limitations")
BUL(["<b>All data are synthetic.</b> No instrument files, real samples, patient or product data are used. Results show that methods work on data with known structure.",
     "<b>No project is validated or compliant.</b> References to GMP, ISO/IEC 17025, Annex 11, Part 11 and COSHH describe design considerations only.",
     "<b>Idealised noise.</b> Errors are Gaussian or log-normal and independent; real data bring drift, outliers, matrix effects and human error.",
     "<b>Where results looked too good, that is reported</b> (spectral classification, Thomas fit, Weibull selection): each reflects the generator, not nature.",
     "<b>Safety content is illustrative</b> and must not be used for real decisions."])

# ================= CONCLUSIONS =================
H1("Conclusions and future development")
P("Taken together, the eight projects show the ability to translate a scientific or quality problem into a computational model, implement it with tests, analyse the results statistically and state what the analysis cannot support. The depth of the engineering (APIs, databases, simulations, validation logic) is matched by attention to limitations.")
H2("Priority next steps")
TBL([["Area", "Next step", "Why it matters"], ["Real data", "Import vendor exports (CSV, JCAMP-DX, mzML) and public datasets; place in each data/ folder", "Moves from demonstrator to evidence on measured data"],
     ["Analytical", "Weighted regression; specificity and robustness studies; system suitability", "Addresses heteroscedasticity and completes ICH Q2 coverage"], ["QMS", "Authentication (OAuth2), signature manifestation, PostgreSQL, backup and restore tests, GAMP 5 style validation pack", "Closes the main data-integrity gaps"],
     ["Digital twin", "Gradual-degradation scenarios, CUSUM/EWMA, disturbance-aware alarms, tuning study", "Reduces false alarms and enables predictive maintenance"], ["Materials / ML", "Independent measured dataset; calibration and uncertainty of predictions", "Tests real generalisation"],
     ["Biopharma", "General rate model fitted to real breakthrough data", "Supports scale-up decisions"], ["Dissolution", "ANCOVA poolability, multivariate similarity, IVIVC concepts", "Aligns with regulatory practice"], ["Safety", "COSHH Essentials banding, SDS import, water-reactive and peroxide rules", "Reduces gaps in risk logic"],
     ["Engineering", "Continuous integration, containers, type checking, version-controlled releases", "Reproducibility at scale"]], [2.6, 8, 6.4])

# ================= REFERENCES =================
H1("References and technical documentation")
for r in ["ICH Q2(R2). Validation of Analytical Procedures. International Council for Harmonisation, 2023.", "ICH Q1E. Evaluation of Stability Data. International Council for Harmonisation.", "ICH Q9(R1). Quality Risk Management. International Council for Harmonisation.",
          "Eilers PHC, Boelens HFM. Baseline correction with asymmetric least squares smoothing. Leiden University Medical Centre report, 2005.", "Savitzky A, Golay MJE. Smoothing and differentiation of data by simplified least squares procedures. Anal Chem 1964;36:1627–1639.",
          "Barnes RJ, Dhanoa MS, Lister SJ. Standard normal variate transformation and de-trending of near-infrared diffuse reflectance spectra. Appl Spectrosc 1989;43:772–777.", "Thomas HC. Heterogeneous ion exchange in a flowing system. J Am Chem Soc 1944;66:1664–1666.",
          "Moore JW, Flanner HH. Mathematical comparison of dissolution profiles. Pharm Technol 1996;20(6):64–74.", "FDA. Guidance for Industry: Dissolution Testing of Immediate Release Solid Oral Dosage Forms, 1997.",
          "Korsmeyer RW, Gurny R, Doelker E, Buri P, Peppas NA. Mechanisms of solute release from porous hydrophilic polymers. Int J Pharm 1983;15:25–35.", "Costa P, Lobo JMS. Modeling and comparison of dissolution profiles. Eur J Pharm Sci 2001;13:123–133.",
          "Åström KJ, Hägglund T. PID Controllers: Theory, Design and Tuning. ISA, 1995.", "Seborg DE, Edgar TF, Mellichamp DA, Doyle FJ. Process Dynamics and Control. Wiley.", "Montgomery DC. Introduction to Statistical Quality Control. Wiley.",
          "Breiman L. Random forests. Mach Learn 2001;45:5–32.", "Liu FT, Ting KM, Zhou ZH. Isolation forest. Proc IEEE ICDM 2008.", "Pedregosa F et al. Scikit-learn: machine learning in Python. J Mach Learn Res 2011;12:2825–2830.",
          "Virtanen P et al. SciPy 1.0. Nat Methods 2020;17:261–272.", "Harris CR et al. Array programming with NumPy. Nature 2020;585:357–362.", "ISO/IEC 17025:2017. General requirements for the competence of testing and calibration laboratories.",
          "EU GMP Annex 11: Computerised Systems. European Commission.", "US FDA. 21 CFR Part 11: Electronic Records; Electronic Signatures.", "MHRA. ‘GXP’ Data Integrity Guidance and Definitions, 2018.",
          "Control of Substances Hazardous to Health Regulations 2002 (COSHH), UK; HSE guidance L5.", "Regulation (EC) No 1272/2008 (CLP) and UK CLP; UN Globally Harmonized System of Classification and Labelling of Chemicals."]:
    story.append(Paragraph(r, S["bul"], bulletText="–"))
H2("Source code")
P("Each project folder contains its implementation (src/), tests (tests/), generated evidence (outputs/) and, in the repository root, run_all.py reproduces the tests and this document.")

class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "H1": self.notify("TOCEntry", (0, f.getPlainText(), self.page))
def deco(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(GREY)
    if d.page > 1:
        c.drawString(1.7 * cm, 28.6 * cm, "Chemistry, Pharmaceutical Sciences and Laboratory Engineering Portfolio"); c.line(1.7 * cm, 28.4 * cm, 19.3 * cm, 28.4 * cm)
        c.drawString(1.7 * cm, 1.1 * cm, PROFILE["name"] + "  |  Synthetic data; demonstration only, not validated for regulatory or safety use."); c.drawRightString(19.3 * cm, 1.1 * cm, str(d.page))
    c.restoreState()
outp = ROOT / "Documentation" / "Chemistry_Laboratory_Portfolio.pdf"
Doc(str(outp), pagesize=(21 * cm, 29.7 * cm), leftMargin=1.7 * cm, rightMargin=1.7 * cm, topMargin=1.7 * cm, bottomMargin=1.6 * cm, title="Chemistry, Pharmaceutical Sciences and Laboratory Engineering Portfolio").multiBuild(story, onFirstPage=deco, onLaterPages=deco)
print("built", outp)
