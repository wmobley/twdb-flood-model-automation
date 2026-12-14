"""Build the DYNAMO quick start video: recaption the 8 Dec 2026 cut so its steps match page 1 of the PDF.

    uv run --no-project --with pillow python build_quick_start_video.py

The input is source/dynamo-windows-rdp-quick-start-2026-12-08-cut.mp4 (git-ignored, like the rest of source/). It is
the video committed in 9c4a77f; to restore it, run this from this folder:

    git show 9c4a77f:./dynamo-windows-rdp-quick-start.mp4 > source/dynamo-windows-rdp-quick-start-2026-12-08-cut.mp4

Each shot in SHOTS plays a range of the cut's frames and can hold its last frame so that a longer caption can be read.
A shot with a caption gets a new caption bar painted over the cut's own, in the cut's style (Arial on navy, measured
from its frames); a shot without one keeps the cut's caption. Captions are drawn with Pillow because this Mac's ffmpeg
has no drawtext filter; ffmpeg (with libx264) decodes and encodes. The fonts are the macOS Arial files.

Not covered yet: the cut has no shot of the "Do you trust this remote connection?" dialog (PDF step 2). When one is
recorded, add it after the step 2 shot.
"""

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
SOURCE = HERE / "source" / "dynamo-windows-rdp-quick-start-2026-12-08-cut.mp4"
OUT = HERE / "dynamo-windows-rdp-quick-start.mp4"
W, H, FPS = 1920, 1200, 30
COLOR = "bt709"  # the cut's colour space (limited range); kept through decode and encode

# Caption bar, matched to the cut: 170 px tall at the top or bottom edge, title baseline 54 px and text baseline 110 px
# below the bar's top, both starting 48 px from the left.
BAR_H = 170
BAR_Y = {"top": 0, "bottom": H - BAR_H}
LEFT, TITLE_BASE, TEXT_BASE = 48, 54, 110
NAVY, TEAL, WHITE = (11, 34, 54), (110, 222, 214), (244, 252, 255)
FONTS = Path("/System/Library/Fonts/Supplemental")
TITLE_FONT = ImageFont.truetype(str(FONTS / "Arial Bold.ttf"), 32)
TEXT_FONT = ImageFont.truetype(str(FONTS / "Arial.ttf"), 30)

# Step numbers and wording follow page 1 of the PDF (build_quick_start_pdf.py).
CAPTIONS = {
    "open": ("top", "01  OPEN REMOTE DESKTOP CONNECTION",
             "Search Windows for Remote Desktop, or press Windows + R, type mstsc, and press Enter."),
    "account": ("bottom", "03  SIGN IN", "Wrong account shown? Select More choices, then Use a different account."),
    "username": ("bottom", "03  SIGN IN",
                 "Enter your username as yourname@production.tacc.utexas.edu, then your password."),
    "two_factor": ("bottom", "03  SIGN IN", "Complete the two-factor prompt if one appears."),
    "certificate": ("bottom", "04  CHECK THE DESTINATION",
                    "If a certificate warning appears, confirm it with your administrator before continuing."),
    "destination": ("bottom", "04  CHECK THE DESTINATION", "Check that the bar at the top shows your assigned VM."),
    "save": ("bottom", "05  FINISH YOUR SESSION",
             "Save your work. Closing this window disconnects you and can leave apps running."),
    "sign_out": ("bottom", "05  FINISH YOUR SESSION",
                 "When you are finished, sign out from the Start menu. Never shut down or restart a shared VM."),
}

# (first frame, last frame, seconds to hold the last frame, caption key or None to keep the cut's caption).
# Frames are the cut's, at 30 fps; shots must not go back in the cut.
SHOTS = [
    (0, 89, 2.0, "open"),             # Start menu search
    (90, 269, 0, None),               # Computer field; keeps "02 ENTER YOUR ASSIGNED VM"
    (270, 300, 4.0, "account"),       # credentials prompt; frame 300 is held while the password field is still empty
    (300, 300, 2.0, "username"),
    (301, 389, 0, "username"),
    (390, 476, 0, "two_factor"),      # login screen; not held (secrets-review-2026-11-04.md, row 3)
    (477, 548, 3.5, "certificate"),   # connected desktop, with the connection bar at the top
    (549, 622, 1.5, "destination"),
    (622, 622, 5.0, "save"),          # last frame held for the closing step
    (622, 622, 5.5, "sign_out"),
]


def caption_bar(title, text):
    bar = Image.new("RGB", (W, BAR_H), NAVY)
    draw = ImageDraw.Draw(bar)
    for line, font in ((title, TITLE_FONT), (text, TEXT_FONT)):
        if draw.textlength(line, font=font) > W - 2 * LEFT:
            raise SystemExit(f"Caption does not fit on one line: {line!r}")
    draw.text((LEFT, TITLE_BASE), title, font=TITLE_FONT, fill=TEAL, anchor="ls")
    draw.text((LEFT, TEXT_BASE), text, font=TEXT_FONT, fill=WHITE, anchor="ls")
    return bar


def source_frames():
    """Yield (index, RGB image) for each frame of SOURCE."""
    decode = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(SOURCE), "-vf", f"scale=in_color_matrix={COLOR}:in_range=tv",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE)
    size = W * H * 3
    try:
        index = 0
        while len(raw := decode.stdout.read(size)) == size:
            yield index, Image.frombytes("RGB", (W, H), raw)
            index += 1
    finally:
        decode.stdout.close()
        decode.wait()


if not SOURCE.exists():
    raise SystemExit(f"Missing {SOURCE}; the docstring says how to restore it from git.")
bars = {key: caption_bar(title, text) for key, (_, title, text) in CAPTIONS.items()}
encode = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(FPS),
     "-i", "-", "-vf", f"scale=out_color_matrix={COLOR}:out_range=tv,format=yuv420p",
     "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-colorspace", COLOR, "-color_primaries", COLOR,
     "-color_trc", COLOR, "-color_range", "tv", "-movflags", "+faststart", str(OUT)],
    stdin=subprocess.PIPE)
frames = source_frames()
index, frame = next(frames)
written = 0
for first, last, hold, key in SHOTS:
    if first < index:
        raise SystemExit(f"Shot {first}-{last} goes back in the cut (already at frame {index})")
    while index < first:
        index, frame = next(frames)
    while True:
        shown = frame.copy()
        if key:
            shown.paste(bars[key], (0, BAR_Y[CAPTIONS[key][0]]))
        data = shown.tobytes()
        encode.stdin.write(data)
        written += 1
        if index == last:
            break
        index, frame = next(frames)
    for _ in range(round(hold * FPS)):
        encode.stdin.write(data)
        written += 1
frames.close()
encode.stdin.close()
if encode.wait() != 0:
    raise SystemExit("ffmpeg failed to encode the video")
print(f"Wrote {OUT} ({written} frames, {written / FPS:.1f} s)")
