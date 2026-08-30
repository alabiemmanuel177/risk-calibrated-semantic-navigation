#!/usr/bin/env python3
"""Build an exact 90-second, captioned, silent MP4 from publication assets."""
from __future__ import annotations

from pathlib import Path
import textwrap
import subprocess

import gi
from PIL import Image, ImageDraw, ImageFont

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper/video/risk_calibrated_nav_demo_90s.mp4"
W, H, FPS = 1920, 1080, 24
NAVY, BLUE, TEAL, RED, PAPER = "#102A43", "#147D92", "#2A9D8F", "#C94C4C", "#F7FAFC"


def font(size: int, bold: bool = False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


def wrap(draw, text, fnt, width):
    approx = max(14, int(width / max(draw.textlength("M", font=fnt), 1)))
    return textwrap.wrap(text, width=approx)


def slide(title: str, body: str, image: str | None = None, accent: str = TEAL) -> np.ndarray:
    canvas = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, 24, H), fill=accent)
    d.text((105, 76), title, font=font(58, True), fill=NAVY)
    y = 170
    if image:
        p = ROOT / image
        im = Image.open(p).convert("RGB")
        max_w, max_h = 1710, 675
        scale = min(max_w / im.width, max_h / im.height)
        im = im.resize((int(im.width*scale), int(im.height*scale)), Image.Resampling.LANCZOS)
        x = (W-im.width)//2; canvas.paste(im, (x, y))
        y += im.height + 35
    for line in wrap(d, body, font(34), 1620):
        d.text((150, y), line, font=font(34), fill=NAVY); y += 48
    d.text((150, H-70), "Risk-Calibrated Semantic Navigation · 2026", font=font(22), fill="#627D98")
    return canvas


def main() -> None:
    slides = [
        (8, "Calibration is not safety", "Does better uncertainty calibration make a mobile robot safer?", None, TEAL),
        (9, "From perception to action", "Semantic risk enters standard Nav2 costmaps; LiDAR remains authoritative.", "paper/figures/fig1_architecture.png", BLUE),
        (10, "What the robot sees", "RGB becomes semantic prediction, ensemble disagreement, and planner-facing risk.", "paper/figures/fig2_qualitative_pipeline.png", BLUE),
        (9, "A frozen paired experiment", "4 systems × 18 routes × 19 conditions × 5 seeds = 6,840 planned episodes.", None, TEAL),
        (12, "H1 supported", "Temperature scaling improved ECE by 0.0636 across 17.70 billion pixels.", "paper/figures/fig3_reliability_publication.png", TEAL),
        (10, "Two passes, two failures", "Calibration improved and clean SPL was noninferior. Collision reduction and severity interaction were unsupported.", "paper/figures/fig4_hypotheses_publication.png", RED),
        (10, "Where failures concentrated", "The novelty-hazard family dominates raw collisions. The bars are descriptive; frozen models govern inference.", "paper/figures/fig5_collision_by_family_publication.png", RED),
        (12, "Matched cases resist a simple story", "S3 uniquely succeeds, uniquely fails, and often agrees with all systems. Selected cases never decide the claim.", "paper/figures/fig6_matched_case_studies.png", BLUE),
        (10, "The result", "Better calibration did not establish safer navigation. Code, protocol, exact analysis, and a tiered data inventory are release-ready.", None, TEAL),
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Gst.init(None)
    pipeline = Gst.parse_launch(
        f"appsrc name=source is-live=false format=time "
        f"caps=video/x-raw,format=RGB,width={W},height={H},framerate={FPS}/1 "
        "! videoconvert ! x264enc tune=stillimage bitrate=3500 speed-preset=veryfast key-int-max=48 "
        f"! mp4mux faststart=true ! filesink location={OUT}"
    )
    source = pipeline.get_by_name("source")
    pipeline.set_state(Gst.State.PLAYING)
    frame_no = 0
    for seconds, title, body, image, accent in slides:
        frame = slide(title, body, image, accent)
        payload = frame.tobytes()
        for _ in range(seconds * FPS):
            buf = Gst.Buffer.new_allocate(None, len(payload), None); buf.fill(0, payload)
            buf.pts = frame_no * Gst.SECOND // FPS; buf.duration = Gst.SECOND // FPS
            if source.emit("push-buffer", buf) != Gst.FlowReturn.OK: raise RuntimeError("encoder rejected frame")
            frame_no += 1
    source.emit("end-of-stream")
    msg = pipeline.get_bus().timed_pop_filtered(180 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    pipeline.set_state(Gst.State.NULL)
    if msg is None: raise RuntimeError("encoder timed out")
    if msg.type == Gst.MessageType.ERROR:
        err, debug = msg.parse_error(); raise RuntimeError(f"encoder failed: {err}: {debug}")
    probe = subprocess.run(["gst-discoverer-1.0", str(OUT)], check=True, text=True, capture_output=True).stdout
    if frame_no != 90 * FPS or "0:01:30." not in probe:
        raise RuntimeError(f"duration check failed: {frame_no} frames\n{probe}")
    print(f"wrote {OUT} ({frame_no} frames, {FPS} fps, 90.0 s)")


if __name__ == "__main__": main()
