"""Build the DYNAMO quick start PDF: page 1 connects over Remote Desktop, page 2 runs the rubric review.

    QUICK_START_EXAMPLE_HOST=<vm hostname> uv run --no-project --with reportlab --with pillow python build_quick_start_pdf.py

QUICK_START_EXAMPLE_HOST is the example hostname printed in step 2; it is kept out of the repository. Unset, step 2
has no example.

Page 2 uses screenshots from screenshots/ (git-ignored until secrets-reviewed, like the PDF), taken in a reviewer's
RDP session on dynamo05 on 2 Dec 2026. A missing screenshot is drawn as a labelled empty frame.
"""

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
EXAMPLE_HOST = os.environ.get("QUICK_START_EXAMPLE_HOST", "").strip()
SHOTS = HERE / "screenshots"
NAVY, TEAL, BODY, RULE, MUTED, CALLOUT = (HexColor(h) for h in ("#123047", "#66D5CB", "#263746", "#CDD8DF", "#546674", "#E8590C"))
W, H = 612, 792
path = str(HERE / "dynamo-windows-rdp-quick-start.pdf")
c = canvas.Canvas(path, pagesize=(W, H))
c.setTitle("Dynamo VMs | Windows RDP quick start")
y = 0


def header(kicker, title, subtitle):
    global y
    c.setFillColor(NAVY); c.rect(0, 662, W, 130, fill=1, stroke=0)
    c.setFillColor(TEAL); c.setFont("Helvetica-Bold", 10); c.drawString(42, 751, kicker)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 25); c.drawString(42, 713, title)
    c.setFont("Helvetica", 12); c.drawString(42, 686, subtitle)
    y = 638


def _words(body):
    """Words of body as lists of (text, bold) pieces; text between ** markers is bold, and a piece that touches
    the one before it (no space between) stays in the same word, so "**Connect**." keeps its full stop."""
    words, glue = [], False
    for i, part in enumerate(body.split("**")):
        bold = i % 2 == 1
        for j, text in enumerate(part.split()):
            if j == 0 and glue and words and not part[0].isspace():
                words[-1].append((text, bold))
            else:
                words.append([(text, bold)])
        glue = bool(part) and not part[-1].isspace()
    return words


def _width(word, size):
    return sum(stringWidth(t, "Helvetica-Bold" if b else "Helvetica", size) for t, b in word)


def _wrap(body, size, width):
    """Split body into lines of words (see _words) that fit `width`."""
    lines, line, used = [], [], 0.0
    space = stringWidth(" ", "Helvetica", size)
    for word in _words(body):
        w = _width(word, size)
        if line and used + space + w > width:
            lines.append(line); line, used = [], 0.0
        used += (space if line else 0) + w
        line.append(word)
    return lines + [line] if line else lines


def block(title, body, width=524, x=42, size=10.5):
    global y
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, title); y -= 19
    c.setFillColor(BODY)
    space = stringWidth(" ", "Helvetica", size)
    for line in _wrap(body, size, width):
        cx = x
        for word in line:
            for text, b in word:
                font = "Helvetica-Bold" if b else "Helvetica"
                c.setFont(font, size); c.drawString(cx, y, text)
                cx += stringWidth(text, font, size)
            cx += space
        y -= size + 4.5
    y -= 15


def footer(text):
    c.setStrokeColor(RULE); c.line(42, 64, 570, 64)
    c.setFillColor(MUTED); c.setFont("Helvetica", 8); c.drawString(42, 49, text)


def _image(name, crop, redact=(), blur=()):
    """screenshots/<name>.png cropped to `crop` (pixels l, t, r, b), with `redact` boxes (pixels) painted over in
    the colour just left of each box, and `blur` boxes blurred past reading. None when the screenshot is missing."""
    file = SHOTS / f"{name}.png"
    if not file.exists():
        return None
    img = Image.open(file).convert("RGB")
    draw = ImageDraw.Draw(img)
    for l, t, r, b in redact:
        draw.rectangle([l, t, r, b], fill=img.getpixel((max(l - 4, 0), (t + b) // 2)))
    for box in blur:
        img.paste(img.crop(box).filter(ImageFilter.GaussianBlur(radius=(box[3] - box[1]) // 2)), box[:2])
    return img.crop(crop)


def shot(name, crop, x, top, width, marks=(), redact=(), blur=()):
    """Draw a screenshot crop with its top-left at (x, top); `marks` are callout boxes in pixels of the full
    screenshot. Returns the drawn height."""
    part = _image(name, crop, redact, blur)
    l, t = crop[0], crop[1]
    if part is not None:
        height = width * part.height / part.width
        c.drawImage(ImageReader(part), x, top - height, width, height)
        k = width / part.width
        c.setStrokeColor(CALLOUT); c.setLineWidth(1.5)
        for ml, mt, mr, mb in marks:
            c.roundRect(x + (ml - l) * k - 1.5, top - (mb - t) * k - 1, (mr - ml) * k + 3, (mb - mt) * k + 2, 3, fill=0, stroke=1)
    else:
        height = width * 0.5
        c.setFillColor(MUTED); c.setFont("Helvetica", 9); c.drawCentredString(x + width / 2, top - height / 2, f"[{name}.png]")
    c.setStrokeColor(RULE); c.setLineWidth(0.75); c.rect(x, top - height, width, height, fill=0, stroke=1)
    return height


def _height(images, width):
    total = 0
    for img in images:
        l, t, r, b = img["crop"]
        total += width * (b - t) / (r - l) + 8
    return total


PAGE2_FOOTER = "Captured on dynamo05, 2 Dec 2026 | Rubric review notebook installed on every DYNAMO VM"


def new_page():
    global y
    footer(PAGE2_FOOTER); c.showPage()
    c.setFillColor(NAVY); c.rect(0, 742, W, 50, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 14); c.drawString(42, 761, "Run the rubric review (continued)")
    y = 712


def step(title, body, images, wide=False):
    """One numbered step. Side by side: text left, screenshots right. Wide: text, then full-width screenshots."""
    global y
    width = 524 if wide else 280
    text_lines = len(_wrap(body, 9.5, 524 if wide else 230))
    needed = _height(images, width) + (19 + text_lines * 14 if wide else 0)
    if y - needed < 74:  # continue on a new page rather than run into the footer
        new_page()
    if wide:
        block(title, body, size=9.5)
        top = y + 8
        for img in images:
            top -= shot(img["name"], img["crop"], 42, top, width, img.get("marks", ()), img.get("redact", ()),
                        img.get("blur", ())) + 8
        y = top - 18
        return
    top = y + 12
    text_top = y
    block(title, body, width=230, size=9.5)
    text_h = text_top - y
    img_top = top
    for img in images:
        img_top -= shot(img["name"], img["crop"], 290, img_top, width, img.get("marks", ()), img.get("redact", ()),
                        img.get("blur", ())) + 8
    y = min(y, img_top) - 14


# Page 1: connect
header("DYNAMO  /  QUICK START", "Connect from Windows", "Direct access using Remote Desktop Connection (RDP)")
block('Before you begin', 'Have your assigned VM hostname and Windows login details ready. Your username is your account name followed by @production.tacc.utexas.edu, for example yourname@production.tacc.utexas.edu. This guide uses direct RDP; no VPN, gateway, or SSH tunnel step is included.')
block('1  Open Remote Desktop Connection', 'On your Windows computer, press Windows + R, type mstsc, and press Enter.')
block('2  Enter your assigned VM', 'In Computer, enter the full hostname, then select Connect.'
      + (f' Example: {EXAMPLE_HOST}.' if EXAMPLE_HOST else '') + ' Use the VM assigned to you. If Windows asks '
      '"Do you trust this remote connection?", check that Remote computer shows your assigned hostname, then '
      'select **Connect**. Leave "Don\'t ask me again" unticked so the check happens each time.')
block('3  Sign in', 'In the username field, enter your account name followed by @production.tacc.utexas.edu (for example yourname@production.tacc.utexas.edu), then your password. The @production.tacc.utexas.edu suffix is required; a bare username is rejected. If Windows shows the wrong account, select **More choices**, then **Use a different account**. Complete the two-factor prompt if one appears.')
block('4  Check the destination', 'If a certificate warning appears, check the hostname and confirm the expected certificate with your administrator before continuing. Once connected, verify that you reached the assigned VM.')
block('5  Finish your session', 'Save your work. Closing the RDP window disconnects the session and can leave applications running. Sign out from the remote Start menu only when your work is finished; signing out closes your applications. Do not shut down or restart a shared VM.')
block('Connection trouble?', 'Recheck the assigned hostname and internet connection. For a rejected login, confirm the username ends in @production.tacc.utexas.edu; avoid repeated password guesses. Report the VM hostname and exact error message, without sending your password.')
footer('Verified 4 Nov 2026, updated 9 Dec 2026 | Windows Remote Desktop Connection to a Dynamo VM')
c.linkURL('https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/mstsc', (42, 30, 570, 43))
c.drawString(42, 34, 'Reference: Microsoft Learn - mstsc (Remote Desktop Connection)')
c.showPage()

# Page 2: run the rubric review. Crops and callouts are pixel boxes in each screenshot (left, top, right, bottom).
# The notebook's comments that name the shared automation account are painted over (secrets review item 1), and
# the reviewer's Windows profile name in folder paths is blurred (recheck of 2026-12-14).
header("DYNAMO  /  QUICK START", "Run the rubric review", "Check a model submission against the FPPG checklist, on the VM")
step("1  Open the shortcut",
     "After you sign in, TWDB Rubric Review (the blue checklist icon) is in the top-right corner of the desktop. "
     "Double-click it. A console window starts JupyterLab and your browser opens the review notebook. Keep the "
     "console window open until the review has finished.",
     [dict(name="01-desktop", crop=(0, 0, 1728, 1040), marks=[(1648, 4, 1726, 92)])])
step("2  Put the zip in your models folder",
     "Download the submission zip from SharePoint inside the Remote Desktop session, or copy it from your computer, "
     "into C:\\Users\\<you>\\twdb-review\\models. Keep only one zip there. A zip on your own computer is not "
     "visible to the VM.",
     [dict(name="02-inbox", crop=(308, 273, 1433, 907), marks=[(420, 336, 880, 360), (486, 402, 1084, 421)],
           blur=[(661, 337, 720, 361)])])
step("3  Check section 1, then run all cells",
     "Leave LOCAL_MODELS_ZIP = None to use the zip in the models folder. Set EXPECTED_EVENTS to the Scope of Work "
     "events, or leave [] to review the events yourself. MODE is already \"local\". Then choose Run > Run All Cells.",
     [dict(name="03-notebook", crop=(370, 1495, 1250, 1762), marks=[(379, 1521, 612, 1535), (379, 1684, 930, 1698)],
           redact=[(660, 1537, 1250, 1553), (660, 1700, 1250, 1716)])], wide=True)
step("4  Let it run",
     "Section 3 prints the zip it found and the files extracted. Section 4 then computes every plan in turn, with "
     "a progress table that updates every 30 seconds. A large 2D plan takes 10 to 25 minutes; a six-plan submission "
     "about 75. Closing the Remote Desktop window keeps the review running; signing out stops it. One review per VM.",
     [dict(name="03-notebook", crop=(370, 3462, 1250, 3530), blur=[(630, 3469, 692, 3491), (673, 3503, 735, 3525)]),
      dict(name="03-notebook", crop=(370, 4035, 1250, 4290))], wide=True)
step("5  Open the results",
     "The report (report.html) and the filled checklist workbook (..._REVIEWED.xlsx) are in your twdb-review "
     "folder, under run-outputs \\ rubric-review \\ <date>-<vm>. Double-click report.html to open it.",
     [dict(name="04-results", crop=(308, 273, 1433, 907), marks=[(486, 423, 1084, 462)], blur=[(450, 337, 509, 361)])])
step("6  Read the report",
     "Each plan gets the three checklist tests. Pass and Fail are automated findings, with the evidence beside them "
     "(here, the HEC-RAS mesh error behind 1%_Alt1). Reviewer marks an item for you to decide; in the workbook it is "
     "a blank Included cell with a comment.",
     [dict(name="05-report", crop=(196, 0, 1204, 805), blur=[(402, 215, 470, 243), (279, 503, 340, 525)])])
block("Something wrong?",
      "\"Put exactly one submission zip in ...\" means the models folder is empty or holds several zips. A newer "
      "notebook version replaces yours on the next launch; your old copy stays as "
      "rubric-fppg-deliverables-review.previous.ipynb. Report the VM name and the error text in the notebook.",
      size=9.5)
footer(PAGE2_FOOTER)
c.showPage()
c.save()
print("Wrote", path)
