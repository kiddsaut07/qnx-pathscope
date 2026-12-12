import asyncio
import math
import os
import subprocess
import tempfile
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont
from imageio_ffmpeg import get_ffmpeg_exe

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "media"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VIDEO = OUTPUT_DIR / "qnx-pathscope-demo.mp4"
SUBTITLES = OUTPUT_DIR / "qnx-pathscope-demo.srt"
VOICE = OUTPUT_DIR / "qnx-pathscope-voice.mp3"

W, H = 1920, 1080
FPS = 30
BG = (8, 13, 24)
PANEL = (17, 24, 39)
WHITE = (241, 245, 249)
MUTED = (148, 163, 184)
BLUE = (59, 130, 246)
CYAN = (56, 189, 248)
GREEN = (52, 211, 153)
VIOLET = (167, 139, 250)
AMBER = (251, 191, 36)
RED = (248, 113, 113)

scenes = [
    (17.0, "Understanding QNX pathname registrations", "On QNX Neutrino, multiple Resource Managers can register pathname prefixes in a shared namespace. Understanding which registrations are relevant to a request, and what evidence supports that conclusion, is an important systems-debugging challenge."),
    (15.0, "Target collection, host analysis", "PathScope follows a host-based architecture. Runtime information is collected from a QNX target and transferred to a Linux workstation, where PathScope analyzes pathname registrations and available process evidence."),
    (16.0, "Simulated QNX Neutrino 8.0 target", "The first step takes place on the QNX target. PathScope's intended workflow begins with gathering pathname-space information and identifying the processes associated with registered mountpoints."),
    (29.0, "Native pathname-space inspection", "QNX provides a native diagnostic workflow for inspecting pathname mountpoints and identifying their owning processes. PathScope is designed to turn this kind of information into a more structured investigation workflow."),
    (15.0, "Snapshot collection and transfer", "The project includes a read-oriented shell collector designed to gather target information into a structured snapshot. The snapshot can then be transferred to the Linux host for further analysis. Live execution on a QNX 8.0 target remains a validation step."),
    (28.0, "Linux host and PathScope execution", "On the Linux host, PathScope parses the registration manifest and analyzes the requested pathname. In this example, it identifies three relevant registrations and ranks log-manager as the inferred candidate for the exact path."),
    (16.0, "Structural conflict detection", "PathScope also reports duplicate and nested registrations. These are structural findings that help developers investigate potentially ambiguous namespace layouts. An overlap is not automatically treated as a system defect."),
    (18.0, "Simulated snapshot correlation", "PathScope can also import snapshot fixtures and correlate mount entries with available process information. This example uses synthetic data to demonstrate the correlation workflow; it is not represented as a capture from a real QNX device."),
    (11.0, "Terminal, JSON, and HTML reports", "Results are available in terminal, JSON, and HTML formats, supporting direct inspection and further development workflows."),
    (12.0, "Evidence before assumptions", "QNX PathScope is designed to make pathname-space investigation clearer, more structured, and more transparent. Its guiding principle is simple: evidence before assumptions."),
]


def font(size, bold=False, mono=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if mono and bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf" if mono else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Bold.ttf" if mono and bold else "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf" if mono else "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text(draw, xy, value, size=34, color=WHITE, bold=False, mono=False, anchor=None, spacing=4):
    draw.multiline_text(xy, value, font=font(size, bold, mono), fill=color, anchor=anchor, spacing=spacing)


def header(draw, title, page, dark=False):
    text(draw, (70, 48), title, 44, WHITE, True)
    text(draw, (1840, 62), f"{page:02d}", 22, MUTED, True, False, "ra")
    draw.line((70, 108, 1850, 108), fill=(51, 65, 85), width=2)


def persistent_labels(draw, qnx=False, synthetic=False):
    labels = [("AI-GENERATED TECHNICAL SIMULATION", (132, 191, 252))]
    if qnx:
        labels.append(("SIMULATED QNX NEUTRINO 8.0 TARGET", (167, 139, 250)))
    if synthetic:
        labels.append(("SYNTHETIC EXAMPLE DATA", (251, 191, 36)))
    x = 70
    y = 1010
    for label, color in labels:
        f = font(18, True)
        box = (x, y, x + draw.textbbox((0, 0), label, font=f)[2] + 28, y + 38)
        rounded(draw, box, 18, (27, 35, 54), color, 2)
        draw.text((x + 14, y + 7), label, font=f, fill=color)
        x = box[2] + 12


def terminal(draw, box, lines, accent=BLUE, title="terminal", prompt=""):
    x1, y1, x2, y2 = box
    rounded(draw, box, 18, PANEL, (51, 65, 85), 2)
    draw.rounded_rectangle((x1, y1, x2, y1 + 52), radius=18, fill=(30, 41, 59))
    draw.rectangle((x1, y1 + 34, x2, y1 + 52), fill=(30, 41, 59))
    for i, c in enumerate((RED, AMBER, GREEN)):
        draw.ellipse((x1 + 18 + i * 24, y1 + 17, x1 + 30 + i * 24, y1 + 29), fill=c)
    text(draw, (x1 + 112, y1 + 12), title, 18, MUTED, False, True)
    yy = y1 + 78
    for line in lines:
        if isinstance(line, tuple):
            content, color = line
        else:
            content, color = line, MUTED
        text(draw, (x1 + 28, yy), content, 24, color, False, True)
        yy += 38


def scene_problem(draw, t, title):
    header(draw, title, 1)
    text(draw, (70, 150), "Shared pathname namespace", 24, MUTED, True)
    nodes = [(170, "/dev", GREEN), (520, "/dev/diag", CYAN), (940, "/dev/diag/log", VIOLET)]
    for i, (x, label, color) in enumerate(nodes):
        rounded(draw, (x, 245, x + 310, 345), 20, (15, 23, 42), color, 3)
        text(draw, (x + 155, 295), label, 30, WHITE, True, True, "mm")
        if i:
            px = nodes[i-1][0] + 310
            draw.line((px, 295, x, 295), fill=(71, 85, 105), width=5)
            ang = t % 1
            cx = px + int((x-px) * ang)
            draw.ellipse((cx-8, 287, cx+8, 303), fill=BLUE)
    text(draw, (1100, 250), "Client request", 21, MUTED, True)
    draw.line((1320, 300, 1570, 300), fill=BLUE, width=5)
    rounded(draw, (1570, 245, 1830, 345), 20, (37, 99, 235), BLUE, 2)
    text(draw, (1700, 295), "/dev/diag/log", 24, WHITE, True, True, "mm")
    text(draw, (70, 470), "Three registered prefixes · One requested pathname", 28, WHITE, True)
    text(draw, (70, 530), "The overlap is structurally interesting—not automatically an error.", 23, MUTED)
    persistent_labels(draw)


def scene_machines(draw, t, title):
    header(draw, title, 2)
    rounded(draw, (70, 180, 760, 760), 24, (12, 18, 32), (51, 65, 85), 2)
    rounded(draw, (1160, 180, 1850, 760), 24, (12, 18, 32), (51, 65, 85), 2)
    text(draw, (415, 230), "SIMULATED EMBEDDED TARGET", 24, VIOLET, True, False, "mm")
    text(draw, (120, 330), "QNX NEUTRINO 8.0", 38, WHITE, True)
    text(draw, (120, 390), "/proc/mount", 28, CYAN, True, True)
    text(draw, (120, 440), "pidin", 28, CYAN, True, True)
    text(draw, (1505, 230), "DEVELOPMENT WORKSTATION", 24, BLUE, True, False, "mm")
    text(draw, (120, 330), "QNX NEUTRINO 8.0", 38, WHITE, True)
    text(draw, (120, 390), "/proc/mount", 28, CYAN, True, True)
    text(draw, (120, 440), "pidin", 28, CYAN, True, True)
    text(draw, (1505, 230), "DEVELOPMENT WORKSTATION", 24, BLUE, True, False, "mm")
    text(draw, (1210, 330), "Linux / Kali", 38, WHITE, True)
    text(draw, (1210, 390), "Python 3.10+", 28, GREEN, True, True)
    text(draw, (1210, 440), "PathScope CLI", 28, GREEN, True, True)
    draw.line((760, 470, 1160, 470), fill=BLUE, width=7)
    offset = int((t % 2.0) / 2.0 * 400)
    draw.ellipse((800 + offset, 461, 816 + offset, 477), fill=CYAN)
    text(draw, (960, 520), "snapshot JSON", 21, MUTED, True, True, "mm")
    text(draw, (70, 820), "Collect on target", 30, VIOLET, True)
    text(draw, (1160, 820), "Analyze on host", 30, BLUE, True)
    persistent_labels(draw)


def scene_qnx_boot(draw, t, title):
    header(draw, title, 3)
    terminal(draw, (70, 150, 1850, 900), [
        ("QNX Neutrino 8.0 — simulated text console", CYAN),
        ("Starting procnto...  [illustrative boot sequence]", MUTED),
        ("Starting services...", MUTED),
        ("", MUTED),
        ("# uname -a", WHITE),
        ("Illustrative output — target-dependent details omitted", AMBER),
        ("#", WHITE),
    ], BLUE, "QNX TARGET CONSOLE")
    persistent_labels(draw, qnx=True)


def scene_qnx_inspection(draw, t, title):
    header(draw, title, 4)
    terminal(draw, (70, 150, 1050, 900), [
        ("# find /proc/mount \\", WHITE),
        ("  -name '[-0-9]*,[-0-9]*,[-0-9]*,[-0-9]*,[-0-9]*' \\", WHITE),
        ("  -prune -print > mountpoints", WHITE),
        ("", MUTED),
        ("# cut -d, -f2 < mountpoints | sort -nu > pidlist", WHITE),
        ("", MUTED),
        ("# xargs -i pidin -p {} -F \"%a %n\" < pidlist", WHITE),
        ("", MUTED),
        ("Synthetic example output", AMBER),
        ("42  before-manager", GREEN),
    ], VIOLET, "NATIVE QNX DIAGNOSTIC WORKFLOW")
    rounded(draw, (1100, 150, 1850, 900), 18, PANEL, (51, 65, 85), 2)
    text(draw, (1128, 190), "Documentation chain", 24, WHITE, True)
    chains = [("/proc/mount", "Mountpoint records"), ("mountpoints", "Extract process IDs"), ("PID 42", "pidin"), ("before-manager", "Process information")]
    y = 260
    for i, (a, b) in enumerate(chains):
        rounded(draw, (1128, y, 1818, y + 95), 14, (30, 41, 59), VIOLET if i == 2 else (71, 85, 105), 2)
        text(draw, (1150, y + 18), a, 24, CYAN if i == 0 else WHITE, True, True)
        text(draw, (1150, y + 54), b, 20, MUTED)
        y += 125
    persistent_labels(draw, qnx=True, synthetic=True)


def scene_collection(draw, t, title):
    header(draw, title, 5)
    stages = [
        ("QNX target", VIOLET, 70),
        ("qnx_snapshot.sh", BLUE, 500),
        ("Snapshot JSON", CYAN, 930),
        ("Linux host", GREEN, 1370),
    ]
    y = 330
    for i, (name, color, x) in enumerate(stages):
        rounded(draw, (x, y, x + 360 if i < 3 else x + 410, y + 170), 20, PANEL, color, 3)
        text(draw, (x + (180 if i < 3 else 205), y + 85), name, 26, WHITE, True, True, "mm")
        if i < 3:
            draw.line((x + 360, y + 85, stages[i+1][2], y + 85), fill=(71, 85, 105), width=5)
    text(draw, (70, 210), "/proc/mount  ·  pidin  ·  uname  ·  date", 24, MUTED, True, True)
    rounded(draw, (70, 690, 1850, 820), 18, (54, 38, 19), AMBER, 2)
    text(draw, (960, 755), "Collector implementation — QNX target execution pending validation", 25, AMBER, True, False, "mm")
    persistent_labels(draw, synthetic=True)


def scene_linux(draw, t, title):
    header(draw, title, 6)
    terminal(draw, (70, 150, 1850, 900), [
        ("dev@linux-host:~/qnx-pathscope$ ls", GREEN),
        ("qnx_pathscope  pathscope  collector  examples  tests  docs", WHITE),
        ("", MUTED),
        ("dev@linux-host:~/qnx-pathscope$ python3 -m pathscope validate examples/registrations.json", GREEN),
        ("Validated 3 registrations in examples/registrations.json", CYAN),
        ("", MUTED),
        ("dev@linux-host:~/qnx-pathscope$ python3 -m pathscope trace /dev/diag/log \\", GREEN),
        ("  --registrations examples/registrations.json --format terminal", GREEN),
        ("", MUTED),
        ("Candidate: /dev/diag/log — log-manager — Evidence: DECLARED", WHITE),
        ("Status: candidate_inferred  ·  Likely candidate: log-manager", AMBER),
        ("Guarantee: none", RED),
    ], GREEN, "LINUX HOST · KALI TERMINAL")
    persistent_labels(draw)


def scene_conflicts(draw, t, title):
    header(draw, title, 7)
    x0, y0 = 350, 220
    for y, label, color in [(y0, "/dev", GREEN), (y0+190, "/dev/diag", CYAN), (y0+380, "/dev/diag/log", VIOLET)]:
        draw.line((x0+155, y+50, x0+155, y+190), fill=(71,85,105), width=4)
        rounded(draw, (x0, y, x0+310, y+100), 18, PANEL, color, 3)
        text(draw, (x0+155, y+50), label, 27, WHITE, True, True, "mm")
    rounded(draw, (950, 250, 1780, 710), 20, PANEL, (51,65,85), 2)
    text(draw, (980, 300), "nested_registration", 32, AMBER, True, True)
    text(draw, (980, 380), "Potentially valid overlap", 24, WHITE, True)
    text(draw, (980, 430), "Not automatically an error", 24, WHITE)
    text(draw, (980, 480), "Runtime routing not guaranteed", 24, RED, True)
    text(draw, (980, 590), "Structural finding", 20, MUTED, True)
    persistent_labels(draw)


def scene_snapshot(draw, t, title):
    header(draw, title, 8)
    terminal(draw, (70, 150, 1050, 900), [
        ("{", MUTED),
        ("  \"schema\": \"qnx-pathscope/snapshot-v1\",", WHITE),
        ("  \"fixture_type\": \"simulated\",", AMBER),
        ("  \"mount_entries\": [", WHITE),
        ("    {\"path\": \"/dev/x\",", CYAN),
        ("     \"pid\": 42,", CYAN),
        ("     \"manager\": \"before-manager\",", CYAN),
        ("     \"raw\": \"simulated mount entry\"}", CYAN),
        ("  ]", MUTED),
        ("}", MUTED),
    ], AMBER, "examples/simulated_snapshot.json")
    chain = [("/dev/x", BLUE), ("PID 42", CYAN), ("before-manager", VIOLET), ("OBSERVED IN FIXTURE", GREEN)]
    y = 210
    for i, (label, color) in enumerate(chain):
        rounded(draw, (1120, y, 1840, y+120), 18, PANEL, color, 3)
        text(draw, (1480, y+60), label, 27, WHITE, True, True, "mm")
        y += 150
    persistent_labels(draw, synthetic=True)


def scene_reports(draw, t, title):
    header(draw, title, 9)
    cards = [("TERMINAL", CYAN, "$ python3 -m pathscope trace"), ("JSON", GREEN, '{ "status": "candidate_inferred" }'), ("HTML", VIOLET, "Local browser report")]
    x = 70
    for i, (name, color, value) in enumerate(cards):
        rounded(draw, (x, 230, x + 560, 760), 24, PANEL, color, 3)
        text(draw, (x+280, 300), name, 32, color, True, False, "mm")
        terminal(draw, (x+35, 380, x+525, 700), [(value, WHITE), ("evidence: DECLARED", MUTED), ("guarantee: false", RED)], color, name)
        x += 615
    text(draw, (960, 830), "Three representations · One bounded analysis", 28, WHITE, True, False, "mm")
    persistent_labels(draw)


def scene_close(draw, t, title):
    header(draw, title, 10)
    text(draw, (960, 170), "QNX PATHSCOPE", 58, WHITE, True, False, "mm")
    items = ["Manifest analysis", "Path candidate ranking", "Structural conflict detection", "Snapshot correlation", "Evidence-based reporting"]
    y = 280
    for i, item in enumerate(items):
        draw.ellipse((100, y+3, 116, y+19), fill=(BLUE if i < 3 else GREEN))
        text(draw, (145, y), item, 29, WHITE, True)
        y += 75
    evidence = ["DECLARED", "OBSERVED", "CORRELATED", "INFERRED", "UNKNOWN"]
    colors = [GREEN, BLUE, VIOLET, AMBER, MUTED]
    x = 790
    y = 300
    for i, (label, color) in enumerate(zip(evidence, colors)):
        rounded(draw, (x, y, x+430, y+72), 18, PANEL, color, 3)
        text(draw, (x+215, y+36), label, 22, color, True, True, "mm")
        y += 86
    rounded(draw, (790, 790, 1850, 880), 18, (54,38,19), AMBER, 2)
    text(draw, (1320, 835), "Live QNX 8.0 validation pending", 25, AMBER, True, False, "mm")
    text(draw, (960, 920), "Evidence before assumptions.", 34, WHITE, True, False, "mm")
    text(draw, (960, 960), "github.com/kiddsaut07/qnx-pathscope", 24, CYAN, True, True, "mm")
    persistent_labels(draw)


renderers = [scene_problem, scene_machines, scene_qnx_boot, scene_qnx_inspection, scene_collection, scene_linux, scene_conflicts, scene_snapshot, scene_reports, scene_close]


async def generate_voice():
    narration = "\n\n".join(text for _, _, text in scenes)
    communicate = edge_tts.Communicate(narration, "en-US-GuyNeural", rate="-3%", pitch="-2Hz")
    await communicate.save(str(VOICE))


def make_srt():
    start = 0.0
    lines = []
    for i, (duration, _, narration) in enumerate(scenes, 1):
        end = start + duration
        words = narration.split()
        chunks = []
        while words:
            chunk = words[:14]
            words = words[14:]
            chunks.append(" ".join(chunk))
        chunk_duration = duration / max(1, len(chunks))
        chunk_start = start
        for chunk in chunks:
            chunk_end = chunk_start + chunk_duration
            def stamp(v):
                h = int(v // 3600); m = int((v % 3600) // 60); s = int(v % 60); ms = int((v % 1) * 1000)
                return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
            lines.append(f"{i}\n{stamp(chunk_start)} --> {stamp(chunk_end)}\n{chunk}\n")
            chunk_start = chunk_end
        start = end
    SUBTITLES.write_text("\n".join(lines), encoding="utf-8")


def main():
    asyncio.run(generate_voice())
    make_srt()

    ffmpeg = get_ffmpeg_exe()
    proc = subprocess.Popen([
        ffmpeg, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-", "-i", str(VOICE),
        "-map", "0:v:0", "-map", "1:a:0", "-shortest", "-c:v", "libx264", "-preset", "medium",
        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-r", str(FPS), str(VIDEO)
    ], stdin=subprocess.PIPE)

    scene_start = 0.0
    for i, ((duration, title, _), renderer) in enumerate(zip(scenes, renderers), 1):
        frames = int(round(duration * FPS))
        for n in range(frames):
            t = n / FPS
            progress = (scene_start + t)
            im = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(im)
            renderer(draw, t, title)
            # subtle vignette and scene progress line
            p = int(1850 * (progress / sum(d for d, _, _ in scenes)))
            draw.rectangle((70, 988, 70+p, 992), fill=BLUE)
            proc.stdin.write(im.tobytes())
        scene_start += duration

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {proc.returncode}")
    print(VIDEO)


if __name__ == "__main__":
    main()
