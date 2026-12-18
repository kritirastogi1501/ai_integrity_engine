#!/usr/bin/env python
"""Regenerate the synthetic sample dataset in ./sample_submissions (PDF, DOCX, MP4 + manifest).

Needs: reportlab, python-docx, Pillow, ffmpeg and a TTS engine (flite or espeak-ng) for the MP4 pitches.
The generated files are committed, so this script is only required to rebuild them.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import dataset_content as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sample_submissions")
REF = os.path.join(ROOT, "reference_corpus")


# ------------------------------------------------------------------------------ PDFs
def make_pdf(path, team, sections, two_col=False, table=None, page_break=True, header_text="Aurora Cycles Case Competition 2026 - Confidential"):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
                                    FrameBreak, PageBreak)
    from reportlab.lib import colors
    W, H = A4
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=12 if not two_col else 9.5, leading=17 if not two_col else 12.5)
    h2 = ParagraphStyle("h", parent=ss["Heading3"], spaceBefore=8, spaceAfter=3)

    def deco(c, d):
        c.saveState(); c.setFont("Helvetica", 8)
        c.drawString(40, H - 28, f"{header_text}   |   Team {team}")
        c.drawString(40, 24, f"Team {team} submission"); c.drawRightString(W - 40, 24, f"Page {d.page}")
        c.restoreState()

    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=48, bottomMargin=48)
    full = Frame(40, 48, W - 80, H - 96, id="full")
    gap = 24
    cw = (W - 80 - gap) / 2
    cols = [Frame(40, 48, cw, 300, id="c1"), Frame(40 + cw + gap, 48, cw, 300, id="c2")]
    top = Frame(40, H - 48 - 220, W - 80, 220, id="top")
    cols_p2 = [Frame(40, 48, cw, H - 96, id="d1"), Frame(40 + cw + gap, 48, cw, H - 96, id="d2")]
    if two_col:
        doc.addPageTemplates([PageTemplate("p1", [top] + cols, onPage=deco, autoNextPageTemplate="p2"),
                              PageTemplate("p2", cols_p2, onPage=deco)])
    else:
        doc.addPageTemplates([PageTemplate("p", [full], onPage=deco)])
    st = [Paragraph(f"Aurora Cycles Case Study - Team {team}", ss["Title"]),
          Paragraph("CASE PROMPT", h2), Paragraph(C.CASE_PROMPT, body)]
    if two_col:
        st += [FrameBreak()]
    st.append(Spacer(1, 6))
    if page_break and not two_col:
        st.append(PageBreak())
    for i, (h, p) in enumerate(sections):
        st += [Paragraph(h, h2), Paragraph(p, body)]
        if table and i == 1:
            t = Table(table, hAlign="LEFT")
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                                   ("FONTSIZE", (0, 0), (-1, -1), 8)]))
            st += [Spacer(1, 4), t, Spacer(1, 6)]
    doc.build(st)


def make_scanned_pdf(path, text):
    """Image-only PDF (no text layer) - simulates a scan."""
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    import textwrap
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22) if os.path.exists(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") else ImageFont.load_default()
    img = Image.new("L", (1240, 1754), 255)
    d = ImageDraw.Draw(img)
    y = 120
    for line in textwrap.wrap(text, 70):
        d.text((100, y), line, fill=30, font=font); y += 34
    img = img.rotate(0.6, fillcolor=255)
    c = canvas.Canvas(path, pagesize=(595, 842))
    c.drawImage(ImageReader(img), 0, 0, 595, 842); c.save()


# ----------------------------------------------------------------------------- DOCX
def make_docx(path, team, sections, page_break_after_prompt=False):
    import docx
    d = docx.Document()
    sec = d.sections[0]
    sec.header.paragraphs[0].text = f"Aurora Cycles Case Competition 2026 - Team {team}"
    sec.footer.paragraphs[0].text = "Confidential - do not distribute"
    d.add_heading(f"Aurora Cycles Case Study - Team {team}", 0)
    d.add_heading("Case prompt", 2)
    d.add_paragraph(C.CASE_PROMPT)
    if page_break_after_prompt:
        d.add_page_break()
    for h, p in sections:
        d.add_heading(h, 2)
        d.add_paragraph(p)
    d.save(path)


# ------------------------------------------------------------------------------ MP4
def tts_wav(text, wav):
    if shutil.which("flite"):
        subprocess.run(["flite", "-voice", "slt" if False else "kal16", "-t", text, "-o", wav], check=True)
    elif shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-s", "150", "-w", wav, text], check=True)
    else:
        raise RuntimeError("Install flite or espeak-ng to synthesise the MP4 pitches")


def make_mp4(path, text=None, silent=False, no_audio=False, secs=12):
    with tempfile.TemporaryDirectory() as tmp:
        vid = ["-f", "lavfi", "-i", "color=c=0x1f3a5f:s=640x360:r=10"]
        enc = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast"]
        if no_audio:
            subprocess.run(["ffmpeg", "-v", "error", "-y", *vid, "-t", str(secs), *enc, path], check=True)
        elif silent:
            subprocess.run(["ffmpeg", "-v", "error", "-y", *vid, "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", str(secs),
                            *enc, "-c:a", "aac", "-shortest", path], check=True)
        else:
            wav = os.path.join(tmp, "s.wav")
            tts_wav(text, wav)
            subprocess.run(["ffmpeg", "-v", "error", "-y", *vid, "-i", wav, *enc, "-c:a", "aac", "-shortest", path], check=True)


def corpus_sentences(fname, a, b):
    import re
    t = open(os.path.join(REF, fname), encoding="utf-8").read().strip()
    s = re.split(r"(?<=\.)\s+", t)
    return " ".join(s[a:b])


def main():
    os.makedirs(OUT, exist_ok=True)
    J = lambda f: os.path.join(OUT, f)
    ext = [C.EXTERNAL_COPY[0], ("Integration theory", corpus_sentences("vertical_integration.txt", 0, 5)),
           ("Market background", corpus_sentences("electric_bicycle_market.txt", 0, 4)), C.EXTERNAL_COPY[3]]
    make_pdf(J("submission_01_alpha_original.pdf"), "Alpha", C.ALPHA)
    make_pdf(J("submission_02_bravo_original.pdf"), "Bravo", C.BRAVO)
    make_pdf(J("submission_03_external_copy.pdf"), "Echo", ext)
    make_pdf(J("submission_04_heavy_format_original.pdf"), "Foxtrot", C.HEAVY, two_col=True, table=C.HEAVY_TABLE)
    make_scanned_pdf(J("submission_05_scanned_image_only.pdf"), " ".join(p for _, p in C.ALPHA))
    open(J("submission_06_empty.pdf"), "wb").close()
    make_docx(J("submission_07_charlie_original.docx"), "Charlie", C.CHARLIE, page_break_after_prompt=True)
    make_docx(J("submission_08_charlie_paraphrase.docx"), "Golf", C.CHARLIE_PARAPHRASE, page_break_after_prompt=True)
    make_docx(J("submission_09_copy_of_bravo.docx"), "Hotel", C.BRAVO)
    make_docx(J("submission_10_delta_original.docx"), "Delta", C.DELTA)
    make_docx(J("submission_11_ai_generated.docx"), "India", C.AI_GENERATED)
    with open(J("submission_12_corrupt.docx"), "wb") as fh:
        fh.write(b"PK\x03\x04" + random.Random(7).randbytes(600))
    make_mp4(J("pitch_01_reads_bravo_pdf.mp4"), C.PITCH_READS_BRAVO, secs=25)
    make_mp4(J("pitch_02_original.mp4"), C.PITCH_ORIGINAL)
    make_mp4(J("pitch_03_reads_reference.mp4"), C.PITCH_READS_REFERENCE)
    make_mp4(J("pitch_04_silent.mp4"), silent=True)
    make_mp4(J("pitch_05_no_audio_track.mp4"), no_audio=True)
    print("Built", len(os.listdir(OUT)), "files in", OUT)


if __name__ == "__main__":
    main()
