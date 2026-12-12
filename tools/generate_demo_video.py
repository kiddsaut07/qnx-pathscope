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

    # Distinct machine surfaces: QNX text console vs Kali graphical terminal.
    draw.rounded_rectangle((70, 170, 810, 780), 24, fill=(2, 6, 23), outline=(56,189,248), width=3)
    draw.rounded_rectangle((1110, 170, 1850, 780), 24, fill=(17,24,39), outline=(52,211,153), width=3)

    text(draw, (440, 205), "QNX NEUTRINO 8.0 TARGET", 24, CYAN, True, False, "mm")
    text(draw, (100, 260), "SIMULATED EMBEDDED CONSOLE", 18, MUTED, True, True)
    text(draw, (100, 330), "# uname -a", 25, WHITE, False, True)
    text(draw, (100, 375), "[illustrative target information — no hardware identity]", 17, AMBER, False, True)
    text(draw, (100, 450), "# find /proc/mount ...", 25, WHITE, False, True)
    text(draw, (100, 495), "# pidin -F \"%a %n\"", 25, WHITE, False, True)
    text(draw, (100, 575), "#", 25, GREEN, True, True)

    text(draw, (1480, 205), "KALI LINUX HOST", 24, GREEN, True, False, "mm")
    draw.rounded_rectangle((1140, 270, 1820, 600), 16, fill=(8,13,24), outline=(71,85,105), width=2)
    text(draw, (1170, 320), "kiddy@linux-host:~/qnx-pathscope$", 21, GREEN, False, True)
    text(draw, (1170, 375), "python3 -m pathscope validate", 22, WHITE, False, True)
    text(draw, (1170, 420), "examples/registrations.json", 22, WHITE, False, True)
    text(draw, (1170, 500), "PYTHON 3.10+ · Linux host", 20, MUTED, True, True)

    draw.line((810, 475, 1110, 475), fill=CYAN, width=6)
    draw.polygon([(1110,475),(1075,458),(1075,492)], fill=CYAN)
    packet = int((t % 3.0) / 3.0 * 300)
    rounded(draw, (820+packet, 448, 900+packet, 502), 8, (37,99,235), CYAN, 2)
    text(draw, (860+packet, 475), "JSON", 16, WHITE, True, True, "mm")
    text(draw, (960, 530), "SNAPSHOT TRANSFER", 18, CYAN, True, True, "mm")

    text(draw, (70, 820), "1  Collect native target information", 27, CYAN, True)
    text(draw, (1110, 820), "2  Transfer snapshot · 3  Analyze on Linux", 27, GREEN, True)
    persistent_labels(draw, qnx=True)


def scene_qnx_boot(draw, t, title):
    header(draw, title, 3)
    draw.rounded_rectangle((70, 150, 1850, 900), 18, fill=(1,5,12), outline=(56,189,248), width=3)
    text(draw, (110, 190), "SIMULATED QNX NEUTRINO 8.0 TARGET", 20, CYAN, True, True)
    text(draw, (110, 260), "Starting procnto  ...", 23, MUTED, False, True)
    text(draw, (110, 300), "Starting services  ...", 23, MUTED, False, True)
    text(draw, (110, 355), "# uname -a", 27, WHITE, False, True)
    text(draw, (110, 400), "Illustrative system information — omit hardware identity", 20, AMBER, False, True)
    text(draw, (110, 470), "# find /proc/mount", 27, WHITE, False, True)
    text(draw, (110, 515), "  -name '[-0-9]*,[-0-9]*,[-0-9]*,[-0-9]*,[-0-9]*'", 22, MUTED, False, True)
    text(draw, (110, 555), "  -prune -print > mountpoints", 22, MUTED, False, True)
    text(draw, (110, 625), "# cut -d, -f2 < mountpoints | sort -nu > pidlist", 25, WHITE, False, True)
    text(draw, (110, 685), "# xargs -i pidin -p {} -F \"%a %n\" < pidlist", 25, WHITE, False, True)
    text(draw, (110, 760), "#", 27, GREEN, True, True)
    persistent_labels(draw, qnx=True, synthetic=True)


def scene_qnx_inspection(draw, t, title):
    header(draw, title, 4)
    terminal(draw, (70, 150, 1050, 900), [
        ("# find /proc/mount -prune -print > mountpoints", WHITE),
        ("", MUTED),
        ("# cut -d, -f2 < mountpoints | sort -nu > pidlist", WHITE),
        ("", MUTED),
        ("# xargs -i pidin -p {} -F \"%a %n\" < pidlist", WHITE),
        ("", MUTED),
        ("SYNTHETIC EXAMPLE OUTPUT", AMBER),
        ("42  before-manager", GREEN),
    ], VIOLET, "SIMULATED QNX TARGET · NATIVE SHELL")

    rounded(draw, (1100, 150, 1850, 900), 18, PANEL, (51,65,85), 2)
    text(draw, (1128, 190), "Native evidence chain", 24, WHITE, True)
    chains = [("/proc/mount", "pathname mountpoint records"), ("mountpoints", "path and PID metadata"), ("pidlist", "sorted process identifiers"), ("PID → pidin", "process information")]
    y = 260
    phase = int((t % 4.0))
    for i, (a, b) in enumerate(chains):
        color = CYAN if i <= phase else (71,85,105)
        rounded(draw, (1128, y, 1818, y+95), 14, (30,41,59), color, 3)
        text(draw,(1150,y+18),a,24,WHITE if i <= phase else MUTED,True,True)
        text(draw,(1150,y+54),b,20,MUTED)
        y += 125
    persistent_labels(draw, qnx=True, synthetic=True)


def scene_collection(draw, t, title):
    header(draw, title, 5)

    rounded(draw, (70, 170, 610, 760), 22, (2,6,23), VIOLET, 3)
    text(draw, (340, 215), "QNX TARGET", 26, VIOLET, True, False, "mm")
    text(draw, (110, 300), "/proc/mount", 24, CYAN, True, True)
    text(draw, (110, 350), "pidin", 24, CYAN, True, True)
    text(draw, (110, 400), "uname · date", 24, CYAN, True, True)
    text(draw, (110, 520), "NATIVE COLLECTION", 20, MUTED, True, True)

    rounded(draw, (690, 170, 1230, 760), 22, PANEL, BLUE, 3)
    text(draw, (960, 215), "SNAPSHOT", 26, BLUE, True, False, "mm")
    rounded(draw, (760, 320, 1160, 590), 16, (8,13,24), (71,85,105), 2)
    text(draw, (960, 355), "qnx_snapshot.sh", 22, WHITE, True, True, "mm")
    text(draw, (960, 420), "mount_status", 19, GREEN, False, True, "mm")
    text(draw, (960, 460), "processes", 19, GREEN, False, True, "mm")
    text(draw, (960, 500), "host · collection", 19, GREEN, False, True, "mm")

    rounded(draw, (1310, 170, 1850, 760), 22, (17,24,39), GREEN, 3)
    text(draw, (1580, 215), "KALI WORKSTATION", 26, GREEN, True, False, "mm")
    text(draw, (1350, 320), "qnx snapshot JSON", 22, CYAN, False, True)
    text(draw, (1350, 390), "transfer to host", 22, WHITE, False, True)
    text(draw, (1350, 460), "PathScope analysis", 22, WHITE, False, True)

    packet = int((t % 3.0) / 3.0 * 5)
    xx = 610 + packet * 120
    draw.line((610,470,1310,470),fill=(71,85,105),width=7)
    rounded(draw,(xx-55,445,xx+55,495),10,(37,99,235),CYAN,2)
    text(draw,(xx,470),"JSON",16,WHITE,True,True,"mm")

    rounded(draw, (70, 810, 1850, 900), 18, (54,38,19), AMBER, 2)
    text(draw, (960,855), "Collector implementation — QNX target execution pending validation",25,AMBER,True,False,"mm")
    persistent_labels(draw, qnx=True, synthetic=True)


def scene_linux(draw, t, title):
    header(draw, title, 6)
    draw.rounded_rectangle((70,150,1850,900),18,fill=(7,12,22),outline=(52,211,153),width=3)
    text(draw,(110,190),"KALI LINUX · DEVELOPMENT WORKSTATION",20,GREEN,True,True)

    visible = min(11, 2 + int(t * 1.6))
    lines = [
        ("kiddy@linux-host:~/qnx-pathscope$ ls", GREEN),
        ("qnx_pathscope  pathscope  collector  examples  tests  docs", WHITE),
        ("", MUTED),
        ("kiddy@linux-host:~/qnx-pathscope$ python3 -m pathscope validate examples/registrations.json", GREEN),
        ("Validated 3 registrations in examples/registrations.json", CYAN),
        ("", MUTED),
        ("kiddy@linux-host:~/qnx-pathscope$ python3 -m pathscope trace /dev/diag/log", GREEN),
        ("  --registrations examples/registrations.json --format terminal", GREEN),
        ("", MUTED),
        ("/dev/diag/log  log-manager  Evidence: DECLARED", WHITE),
        ("Status: candidate_inferred  ·  Likely candidate: log-manager", AMBER),
        ("Guarantee: none", RED),
    ]
    yy=260
    for i,(line,color) in enumerate(lines[:visible]):
        text(draw,(110,yy),line,21,color,False,True)
        yy += 47

    rounded(draw,(1110,690,1810,850),14,(17,24,39),(71,85,105),2)
    text(draw,(1135,720),"Model behavior",18,MUTED,True,True)
    text(draw,(1135,765),"Longest matching prefix → exact candidate",20,WHITE,True,True)
    text(draw,(1135,805),"No routing guarantee",20,RED,True,True)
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
