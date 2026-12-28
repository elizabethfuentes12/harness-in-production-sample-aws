"""Build the README diagrams: docs/images/*.svg (source) and docs/images/*.png (what the README shows).

    python scripts/build_diagrams.py

Needs `rsvg-convert` (brew install librsvg) for the PNG files. No other dependency.
"""

import base64
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
ICONS = OUT / "icons"  # AgentCore service icons and official AWS Architecture Icons

# Box title -> icon file in docs/images/icons
ICON_BY_TITLE = {
    "Customer": "user",
    "Caller": "user",
    "Support team": "user",
    "AgentCore harness": "agentcore-agentcore",
    "microVM": "agentcore-runtime",
    "AgentCore Runtime": "agentcore-runtime",
    "Session microVM": "agentcore-runtime",
    "Agent in its microVM": "agentcore-runtime",
    "Your Strands agent": "agentcore-ai-agent",
    "Strands agent": "agentcore-ai-agent",
    "Module-level agent": "agentcore-ai-agent",
    "New agent": "agentcore-ai-agent",
    "Agent": "agentcore-ai-agent",
    "AgentCore Memory": "agentcore-memory",
    "Managed memory": "agentcore-memory",
    "AgentCore Observability": "agentcore-observability",
    "S3 bucket": "s3",
    "S3 Files": "s3",
    "S3 Files mount": "s3",
    "Access point": "s3",
    "CloudWatch": "cloudwatch",
}
ICON = 40

INK = "#232F3E"
PURPLE = ("#F3EEFF", "#8C4FFF")  # AgentCore
ORANGE = ("#FFF4E5", "#ED7100")  # compute, your code
GREEN = ("#EEF5E1", "#7AA116")  # storage
BLUE = ("#E8F1FB", "#3B6FB6")  # people and callers
GRAY = ("#F2F3F3", "#687078")  # neutral
PINK = ("#FDEAF1", "#CC2264")  # observability


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h = w, h
        self.parts = []
        self.title = title

    def group(self, x, y, w, h, label, color):
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" '
            f'stroke="{color[1]}" stroke-width="2" stroke-dasharray="8 6"/>'
            f'<text x="{x + 16}" y="{y + 26}" font-size="15" font-weight="700" fill="{color[1]}">{label}</text>'
        )

    def box(self, x, y, w, h, title, sub=(), color=GRAY):
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{color[0]}" '
            f'stroke="{color[1]}" stroke-width="2"/>'
        )
        lines = [(title, 16, 700, INK)] + [(s, 13, 400, "#414D5C") for s in sub]
        total = sum(size + 6 for _, size, _, _ in lines)
        cy = y + (h - total) / 2 + 14
        cx = x + w / 2
        icon = ICON_BY_TITLE.get(title)
        if icon and h >= 60:
            data = base64.b64encode((ICONS / f"{icon}.svg").read_bytes()).decode()
            self.parts.append(
                f'<image href="data:image/svg+xml;base64,{data}" x="{x + 12}" y="{y + (h - ICON) / 2:.0f}" '
                f'width="{ICON}" height="{ICON}" preserveAspectRatio="xMidYMid meet"/>'
            )
            cx = (x + 12 + ICON + 8 + x + w - 8) / 2
        for text, size, weight, fill in lines:
            self.parts.append(
                f'<text x="{cx}" y="{cy:.0f}" text-anchor="middle" font-size="{size}" '
                f'font-weight="{weight}" fill="{fill}">{text}</text>'
            )
            cy += size + 6

    def arrow(self, points, label=None, dashed=False, both=False, lx=None, ly=None):
        d = "M " + " L ".join(f"{x} {y}" for x, y in points)
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        start = ' marker-start="url(#a)"' if both else ""
        self.parts.append(
            f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2"{dash} marker-end="url(#a)"{start}/>'
        )
        if label:
            (x1, y1), (x2, y2) = points[0], points[1]
            mx = lx if lx is not None else (x1 + x2) / 2
            my = ly if ly is not None else (y1 + y2) / 2
            width = len(label) * 6.6 + 14
            self.parts.append(
                f'<rect x="{mx - width / 2:.0f}" y="{my - 11:.0f}" width="{width:.0f}" height="22" rx="4" fill="#fff"/>'
                f'<text x="{mx:.0f}" y="{my + 5:.0f}" text-anchor="middle" font-size="12" fill="{INK}">{label}</text>'
            )

    def text(self, x, y, text, size=13, anchor="middle", fill="#414D5C"):
        self.parts.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{fill}">{text}</text>'
        )

    def render(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" font-family="Helvetica, Arial, sans-serif" role="img" '
            f'aria-label="{self.title}"><title>{self.title}</title>'
            '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{INK}"/></marker></defs>'
            f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>'
            + "".join(self.parts)
            + "</svg>"
        )


def overview():
    s = Svg(
        1200, 680, "Architecture: a customer service agent on Amazon Bedrock AgentCore"
    )
    s.box(40, 250, 220, 90, "Customer", ("actor ID + session ID",), BLUE)
    s.group(300, 40, 380, 200, "Part 1: AgentCore harness", PURPLE)
    s.box(
        330,
        85,
        320,
        60,
        "AgentCore harness",
        ("instructions + tool, no agent code",),
        PURPLE,
    )
    s.box(330, 160, 320, 60, "Session microVM", ("model + agent loop",), PURPLE)
    s.group(300, 330, 380, 250, "Parts 2 to 4: AgentCore Runtime", ORANGE)
    s.box(330, 375, 320, 60, "AgentCore Runtime", ("one microVM per session",), PURPLE)
    s.box(
        330,
        465,
        320,
        90,
        "Your Strands agent",
        ("BedrockAgentCoreApp entrypoint", "3 tools, 3 skills"),
        ORANGE,
    )
    s.box(800, 85, 300, 60, "Remote MCP tool", ("Exa web search",), GRAY)
    s.box(
        800,
        240,
        300,
        80,
        "AgentCore Memory",
        ("facts, preferences, summaries",),
        PURPLE,
    )
    s.box(800, 460, 300, 80, "S3 Files mount", ("skills as a folder, no VPC",), GREEN)
    s.box(
        300,
        610,
        800,
        50,
        "AgentCore Observability",
        ("traces, sessions and spans (part 5)",),
        PINK,
    )
    s.arrow([(260, 295), (280, 295), (280, 115), (330, 115)])
    s.arrow([(260, 295), (280, 295), (280, 405), (330, 405)])
    s.arrow([(490, 435), (490, 465)])
    s.arrow([(650, 115), (800, 115)])
    s.arrow([(650, 190), (740, 190), (740, 270), (800, 270)], both=True)
    s.arrow([(650, 480), (760, 480), (760, 300), (800, 300)], both=True)
    s.arrow([(650, 520), (800, 520)])
    s.arrow([(490, 580), (490, 610)], dashed=True)
    return s


def harness():
    s = Svg(1100, 340, "Part 1: the managed harness")
    s.box(
        40,
        60,
        200,
        80,
        "Config files",
        ("system-prompt.md", "harness.yaml with tool"),
        GRAY,
    )
    s.box(40, 200, 200, 80, "Caller", ("agentcore invoke", "--harness"), BLUE)
    s.group(400, 60, 280, 240, "AgentCore harness", PURPLE)
    s.box(
        420,
        120,
        240,
        140,
        "Session microVM",
        ("model + agent loop", "one per session"),
        PURPLE,
    )
    s.box(800, 40, 240, 70, "Remote MCP tool", ("Exa web search",), GRAY)
    s.box(
        800,
        190,
        240,
        110,
        "Managed memory",
        ("semantic facts", "summaries per session"),
        PURPLE,
    )
    s.arrow([(240, 100), (400, 100)])
    s.text(320, 90, "agentcore deploy", 12, fill=INK)
    s.arrow([(240, 240), (420, 240)])
    s.text(330, 230, "actorId, session ID", 12, fill=INK)
    s.arrow([(660, 150), (730, 150), (730, 75), (800, 75)])
    s.arrow([(660, 220), (730, 220), (730, 245), (800, 245)], both=True)
    return s


def runtime():
    s = Svg(1100, 400, "Part 2: one microVM per session on AgentCore Runtime")
    s.box(40, 160, 190, 80, "Caller", ("agentcore invoke",), BLUE)
    s.box(310, 160, 220, 80, "AgentCore Runtime", ("routes by session ID",), PURPLE)
    s.group(640, 40, 410, 140, "microVM A", ORANGE)
    s.box(
        660,
        75,
        370,
        80,
        "Module-level agent",
        ("keeps the conversation of session A",),
        ORANGE,
    )
    s.group(640, 220, 410, 140, "microVM B", ORANGE)
    s.box(660, 255, 370, 80, "New agent", ("no memory of session A",), ORANGE)
    s.arrow([(230, 200), (310, 200)])
    s.arrow(
        [(530, 190), (585, 190), (585, 115), (660, 115)],
        "same session ID",
        lx=585,
        ly=152,
    )
    s.arrow(
        [(530, 210), (585, 210), (585, 295), (660, 295)],
        "new session ID",
        lx=585,
        ly=252,
    )
    return s


def memory():
    s = Svg(1240, 460, "Part 3: AgentCore Memory keyed by actor ID and session ID")
    s.box(40, 190, 200, 80, "Caller", ("prompt + actor_id",), BLUE)
    s.box(
        300,
        160,
        300,
        140,
        "Agent in its microVM",
        ("Strands agent", "AgentCoreMemorySessionManager"),
        ORANGE,
    )
    s.group(700, 30, 500, 400, "AgentCore Memory (CustomerMemory)", PURPLE)
    s.box(740, 80, 420, 70, "Events", ("the conversation, per session ID",), PURPLE)
    s.box(
        740,
        195,
        420,
        70,
        "Extraction",
        ("SEMANTIC, USER_PREFERENCE", "asynchronous: a minute or more"),
        PURPLE,
    )
    s.box(
        740,
        310,
        420,
        90,
        "Long-term records",
        ("/users/{actorId}/facts", "/users/{actorId}/preferences"),
        PURPLE,
    )
    s.arrow([(240, 230), (300, 230)])
    s.arrow(
        [(600, 190), (650, 190), (650, 115), (740, 115)], "save events", lx=650, ly=152
    )
    s.arrow([(950, 150), (950, 195)])
    s.arrow([(950, 265), (950, 310)])
    s.arrow(
        [(740, 355), (650, 355), (650, 270), (600, 270)], "retrieve", lx=650, ly=312
    )
    s.text(450, 330, "A new session of the same actor", 13)
    s.text(450, 350, "retrieves the records", 13)
    return s


def s3files():
    s = Svg(1200, 400, "Part 4: skills on an S3 Files mount, no VPC")
    s.box(40, 90, 200, 90, "Support team", ("edits SKILL.md",), BLUE)
    s.box(290, 90, 200, 90, "S3 bucket", ("skills/ prefix",), GREEN)
    s.box(540, 90, 200, 90, "S3 Files", ("file system",), GREEN)
    s.box(790, 90, 200, 90, "Access point", ("scoped to skills/",), GREEN)
    s.box(1010, 90, 160, 90, "microVM", ("/mnt/s3files",), ORANGE)
    s.arrow([(240, 135), (290, 135)])
    s.arrow([(490, 135), (540, 135)])
    s.arrow([(740, 135), (790, 135)])
    s.arrow([(990, 135), (1010, 135)])
    s.box(930, 250, 240, 90, "Agent", ("AgentSkills(SKILLS_DIR)",), ORANGE)
    s.arrow([(1090, 180), (1090, 250)], "new session", lx=1090, ly=215)
    s.text(40, 250, "PUBLIC network mode, platform version V2 (preview)", 13, "start")
    s.text(40, 274, "The skill is read when a session's agent is created:", 13, "start")
    s.text(
        40,
        296,
        "an edit in S3 applies to the next new session, no redeploy.",
        13,
        "start",
    )
    return s


def observability():
    s = Svg(1200, 330, "Part 5: built-in observability")
    s.box(40, 80, 260, 90, "Strands agent", ("emits OpenTelemetry spans",), ORANGE)
    s.box(
        350,
        80,
        230,
        90,
        "ADOT",
        ("aws-opentelemetry-distro", "in pyproject.toml"),
        GRAY,
    )
    s.box(630, 80, 230, 90, "CloudWatch", ("Transaction Search",), PINK)
    s.box(910, 80, 260, 90, "AgentCore Observability", ("Sessions and traces",), PINK)
    s.arrow([(300, 125), (350, 125)])
    s.arrow([(580, 125), (630, 125)])
    s.arrow([(860, 125), (910, 125)])
    s.box(910, 220, 260, 70, "Spans", ("memory, model, tools, skills",), PINK)
    s.arrow([(1040, 170), (1040, 220)])
    s.text(40, 250, "agentcore deploy runs the agent under ADOT", 13, "start")
    s.text(40, 272, "and turns on Transaction Search. No tracing code.", 13, "start")
    return s


DIAGRAMS = {
    "architecture": overview,
    "part1-harness": harness,
    "part2-runtime": runtime,
    "part3-memory": memory,
    "part4-s3-files": s3files,
    "part5-observability": observability,
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, build in DIAGRAMS.items():
        svg = OUT / f"{name}.svg"
        svg.write_text(build().render())
        subprocess.run(
            ["rsvg-convert", "-z", "2", "-o", str(OUT / f"{name}.png"), str(svg)],
            check=True,
        )
        print("wrote", name)
