#!/usr/bin/env python3
"""Render Marwan Gamal's profile README panels as Obsidian & Champagne Gold SVGs
from live GitHub GraphQL and GitRanks data.

Usage:
  GITHUB_TOKEN=... python3 scripts/render_profile.py [out_dir]

Every panel is generated in dark mode (`<name>.svg`, default Obsidian & Gold)
and light mode (`<name>-light.svg`, Warm Alabaster & Antique Gold) for GitHub's
<picture> prefers-color-scheme switcher.

Standard library only. Reads only public, non-fork repositories.
"""
from __future__ import annotations

import base64
import datetime as dt
import http.client
import json
import os
import re
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "marwan679")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- identity
NAME = "Marwan Gamal"
TAGLINE = "Applied AI Engineer & ML Specialist"
PITCH = [
    "I engineer production RAG systems, autonomous agents,",
    "custom Arabic embeddings, and speech & vision AI.",
]
LOCATION = "Alexandria, Egypt"
STATUS = "open to collaboration"
FOCUS = "rag · agents · nlp"

STACK_ROWS = [
    [
        "PyTorch", "TensorFlow", "LangChain", "LangGraph", "LlamaIndex",
        "Ollama", "vLLM", "Unsloth", "Hugging Face", "ChromaDB",
        "FAISS", "Neo4j", "Elasticsearch",
    ],
    [
        "Python", "FastAPI", "Docker", "OpenCV", "MediaPipe", "YOLO",
        "MCP & A2A", "BERTopic", "Voxtral / ASR", "GGUF", "Streamlit",
        "C++", "Linux",
    ],
]

CHIPS = [  # (filename, label, primary)
    ("chip-portfolio", "Portfolio", True),
    ("chip-linkedin", "LinkedIn", False),
    ("chip-email", "Email", False),
    ("chip-resume", "Resume", False),
]

FEATURED = [  # (repo_name, category, display_title, tech_line)
    (
        "Milestone1_FinCon_RAG",
        "Production RAG",
        "FinCon RAG",
        "Python · Chroma · Docker",
    ),
    (
        "Fine-Tuning-for-Reasoning",
        "LLM Reasoning",
        "GRPO Reasoning",
        "Gemma 3 · Unsloth · TRL",
    ),
    (
        "Egyptian-Arabic-BGE-M3-Embeddings",
        "Arabic NLP",
        "Arabic BGE-M3",
        "BGE-M3 · PyTorch · BF16",
    ),
]

FEATURED_DESC = {
    "Milestone1_FinCon_RAG": [
        "Hybrid BM25 & ChromaDB financial",
        "RAG with reranking, FastAPI & UI.",
    ],
    "Fine-Tuning-for-Reasoning": [
        "Gemma 3 1B fine-tuned with Unsloth",
        "& TRL GRPO on GSM8K rewards.",
    ],
    "Egyptian-Arabic-BGE-M3-Embeddings": [
        "Fine-tuned 567M BGE-M3 embeddings",
        "for Egyptian Arabic retrieval.",
    ],
}

# Background-free 68-col ASCII portrait silhouette (rows 3..36)
PORTRAIT_LINES = [
    "                       mqhW%oqobk#8#Z",
    "                   WWw&aWL8W*8W8&&&*8a80",
    "               Oou0XfmtvYJ8Ldk#Qk8&WW8&W&#",
    "              ZMJ0XUL&M@pbB88&&&bqhW&&&8&8%Z",
    "             ZQv#ah&p%a*hZmO0Zpb*k#8&888&8%%X",
    "            XbOzb88aLv{->!l><i_?}(txumpM#%%%8",
    "            oBkObb(<l>;,:;!I!~>?}(||{xCLqW&88",
    "             %p8[~!l`:^\"^^:>l~]]1)1()vJLd*M&BO",
    "             %o_+++i:IIIl<,iii~<[}1(\\fJpdhoW&%",
    "              q][<_>!l:lIl^`,![[tfvcufuZdkbpp*",
    "              m/{]?~I\":;^!;;{npWBoXtYmZbpOqohk",
    "              wZ1-{\\Lhbn(}^+X*%8OO1$8BmZZmwhoowX8",
    "               Z1uwr~O&8ozl^]kMCrvfJdUr|(zOqhkwqW",
    "               mr/|Ua@dcc_!`-qqv|?!!:\"~](Xwkqb8pb",
    "                 }|1uC>,:ll^I|qq/<l,!!~[rLpbdo%W",
    "                 }_,;;;^,il.'-ZLqt;;i~1fUZb*b#d8",
    "                 |i:\",\",\".^?%frbB%pr1-_?[UwpkppWwb",
    "                  |1ill;;\"<r(-uJkUXq&kcCwwbhk",
    "                   \\t+~fvq<)|-\\uq&B@YZZqawdka",
    "                    |-+o&ab<^'.]zwwct1Jqmpbko",
    "                     ({]f!?|vpbhZx\\1(nqwwkbob",
    "                      f\\1i!<,<+?J/U\\xOkWbkohpZ",
    "                       mnw\\{~uXhZo#aqW&whbhkpq",
    "                       i+XoW*&oBB#$%%#*#ooahkk8W",
    "                     k@iI+[rk%8B%%B&Wo*M##ohko8W&",
    "                    Q&8_-^:,)|/nzCqk**MMoao**&%&&B",
    "                   Cp@$l\":\"l>{)\\tz0OOp0JOwbMM&a#&%%*a*",
    "                  QUh*B?:\":i:l}[/nxnnX}(c0kobbdo8W%dmC0Uzd",
    "                -OYYqq%X_\"!<;>l<+~}1\\|{)YkkLCOOMW8%kZQYZ|_\\Ucd",
    "           \\1+1i?QzvX0a8t~>>i_+-{)f(1[[rJkntC%8b&&8*OZ0nt{+[U(f1tM",
    "       \\|t-]?\\l+LXbBB#Ydp|?>i^l--)([><tCwc}pB%&8o88&qLLJf>+??r\\|{(bh",
    "   Qq#(]~l</{_<~LBB%%B&*ppX~,;^<_?I<l]ncf[bB888&@&%MbZJJ{\\1!<\\}r<>d#",
    "0Mp**_?]>!~~_!<\"w8aoQJQvUk8#OU\"l}l`'^|]?CmhO&8&&MhULXX\\-]{\":<+n1[qa",
    "hbkk<l;:<~l_?>~_-ihvftfuxCC#bwM%1<\",l,`*qphO%%WMMo||r}[(>}}-}:()>i&o",
]

# ---------------------------------------------------------------- palette
# Obsidian & Champagne Gold (matching Marwan's portfolio design system)
THEMES = {
    "": dict(  # dark (Obsidian & Champagne Gold)
        PANEL="#121216",
        CARD="#18181F",
        LINE="#2C2820",
        DIVIDER="#25232A",
        SHEEN="#F5E6AD",
        SHEEN_OP="0.45",
        TEXT="#F6F4EE",
        MUTED="#A19E95",
        DIM="#6E6C66",
        ACCENT="#D4AF37",
        ACCENT_LIGHT="#F5E6AD",
        ACCENT_DARK="#9A7B38",
        CHIP="#18181F",
        CHIP_STROKE="#3A3326",
        PRIMARY_FILL="url(#goldBtn)",
        PRIMARY_STROKE="#E6CA65",
        PRIMARY_TEXT="#0A0A0C",
        DUST="#D4AF37",
        DUST_OP="0.28",
        MARK="mark-dark.svg",
        ASCII_STOPS=("#FFF4D0", "#F5E6AD", "#D4AF37", "#9A7B38"),
        # contribution nodes: (radius, color, opacity)
        STARS=[
            (1.5, "#3E3A32", 0.78),
            (2.4, "#856B2B", 0.90),
            (3.1, "#B89333", 0.96),
            (3.9, "#E6CA65", 1.00),
            (4.8, "#FFF4D0", 1.00),
        ],
        DOMAIN=["#D4AF37", "#F5E6AD", "#B08D57", "#7D7668", "#504C44"],
    ),
    "-light": dict(  # light (Warm Alabaster & Antique Gold)
        PANEL="#FAF7F0",
        CARD="#F2ECDE",
        LINE="#E2D8C3",
        DIVIDER="#E5DCC8",
        SHEEN="#FFFFFF",
        SHEEN_OP="0.90",
        TEXT="#14141A",
        MUTED="#5C584F",
        DIM="#8D877A",
        ACCENT="#9A7422",
        ACCENT_LIGHT="#B89333",
        ACCENT_DARK="#6E5114",
        CHIP="#F2ECDE",
        CHIP_STROKE="#D9CCB0",
        PRIMARY_FILL="#14141A",
        PRIMARY_STROKE="#14141A",
        PRIMARY_TEXT="#FAF7F0",
        DUST="#9A7422",
        DUST_OP="0.22",
        MARK="mark-light.svg",
        ASCII_STOPS=("#7A5A14", "#9A7422", "#6E5114", "#3E2E0C"),
        STARS=[
            (1.3, "#DDD5C2", 0.90),
            (2.2, "#DEC88A", 1.00),
            (3.0, "#C39D3E", 1.00),
            (3.8, "#9A7422", 1.00),
            (4.7, "#18181F", 1.00),
        ],
        DOMAIN=["#9A7422", "#C69F3D", "#6F6554", "#9A9180", "#C8C0AE"],
    ),
}
T: dict = {}

MONO = "'JetBrains Mono','Fira Code','SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "'Plus Jakarta Sans','Inter','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
DISPLAY = "OutfitDisplay,'Outfit','Inter','Segoe UI',sans-serif"
FONT_PATH = ROOT / "scripts/fonts/Outfit-Bold.woff2"
FONT_B64 = base64.b64encode(FONT_PATH.read_bytes()).decode() if FONT_PATH.exists() else ""

W = 840          # full panel width
HALF = 412       # half panel width (two per row)
THIRD = 272      # project card width (three per row)


# ---------------------------------------------------------------- data
def gql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "User-Agent": "marwan679-profile-renderer",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
    repositories(first: 100, privacy: PUBLIC, isFork: false,
                 ownerAffiliations: OWNER,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name description pushedAt stargazerCount
        primaryLanguage { name }
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch() -> dict:
    fixture = os.environ.get("PROFILE_FIXTURE")
    if fixture:
        return json.loads(Path(fixture).read_text())
    return gql(QUERY, {"login": USER})["user"]


# ---------------------------------------------------------------- GitRanks
RANKS_BADGE = f"https://gitranks.com/badge/user/{USER}/profile-card.svg"
RANKS_PUBLISHED = f"https://raw.githubusercontent.com/{USER}/{USER}/identity/"
UA = {"User-Agent": "marwan679-profile-renderer"}


def get_text(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read(1_000_000).decode("utf-8")


def parse_ranks(badge: str) -> list[tuple[str, str]]:
    start = badge.index('<g class="d">')
    paths = re.findall(r'<path fill="#[0-9a-f]{6}" d="([MLQCHVZ0-9 .,-]+)"', badge[start:])
    texts = paths[2:]
    if not 2 <= len(texts) <= 8 or len(texts) % 2:
        raise ValueError(f"unexpected badge layout: {len(paths)} text outlines")
    return list(zip(texts[::2], texts[1::2]))


def fetch_ranks() -> list[tuple[str, str]] | None:
    fixture = os.environ.get("RANKS_FIXTURE")
    try:
        return parse_ranks(Path(fixture).read_text() if fixture else get_text(RANKS_BADGE))
    except (OSError, ValueError, http.client.HTTPException) as e:
        print(f"::warning::GitRanks badge not read ({e}); keeping fallback panel")
        return None


def bounds(d: str) -> tuple[float, float, float, float]:
    if re.search("[HV]", d):
        raise ValueError("unexpected path commands")
    n = [float(v) for v in re.findall(r"-?[0-9.]+", d)]
    return min(n[::2]), min(n[1::2]), max(n[::2]), max(n[1::2])


# ---------------------------------------------------------------- helpers
def x(s: str) -> str:
    return escape(str(s), quote=True)


def svg(w: int, h: int, body: str, label: str, style: str = "", display: bool = False) -> str:
    font = (
        f"@font-face{{font-family:OutfitDisplay;font-weight:700;"
        f"src:url(data:font/woff2;base64,{FONT_B64}) format('woff2')}}"
        if (display and FONT_B64)
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{x(label)}">'
        f"<style>{font}.m{{font-family:{MONO}}}.s{{font-family:{SANS}}}"
        f".f{{font-family:{DISPLAY};font-weight:700}}{style}</style>"
        f"{body}</svg>\n"
    )


def panel_defs(gid: str = "topSheen") -> str:
    return (
        f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{T["SHEEN"]}" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="{T["SHEEN"]}" stop-opacity="{T["SHEEN_OP"]}"/>'
        f'<stop offset="100%" stop-color="{T["SHEEN"]}" stop-opacity="0"/>'
        f"</linearGradient>"
    )


def panel(w: int, h: int, rx: int = 16, sheen_id: str = "topSheen") -> str:
    return (
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="{rx}" '
        f'fill="{T["PANEL"]}" stroke="{T["LINE"]}"/>'
        f'<line x1="{rx+6}" y1="0.75" x2="{w-rx-6}" y2="0.75" '
        f'stroke="url(#{sheen_id})" stroke-width="1"/>'
    )


def heading(text: str, x0: int = 28, y0: int = 44) -> str:
    return f'<text x="{x0}" y="{y0}" class="f" font-size="20" letter-spacing="-0.2" fill="{T["TEXT"]}">{x(text)}</text>'


def dust(points) -> str:
    return "".join(
        f'<circle cx="{px}" cy="{py}" r="{r}" fill="{T["DUST"]}" opacity="{T["DUST_OP"]}"/>'
        for px, py, r in points
    )


def mono_w(text: str, size: float) -> float:
    return len(text) * size * 0.6


def sans_w(text: str, size: float) -> float:
    return len(text) * size * 0.56


def fmt_date(iso: str) -> str:
    d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {d.strftime('%b %Y')}"


def brand_mark(x0: float, y0: float, size: float) -> str:
    src = (ROOT / "brand" / T["MARK"]).read_text(encoding="utf-8")
    inner = src[src.index(">") + 1 : src.rindex("</svg>")]
    return f'<svg x="{x0:.1f}" y="{y0:.1f}" width="{size}" height="{size}" viewBox="0 0 512 512">{inner}</svg>'


# ---------------------------------------------------------------- panels
def hero(user: dict) -> str:
    w, h = W, 248
    fx0, fy0, fw, fh = 26, 22, 190, 204
    c0, c1, c2, c3 = T["ASCII_STOPS"]

    defs = (
        "<defs>"
        + panel_defs()
        + f'<linearGradient id="asciiGold" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{c0}"/>'
        f'<stop offset="32%" stop-color="{c1}"/>'
        f'<stop offset="72%" stop-color="{c2}"/>'
        f'<stop offset="100%" stop-color="{c3}"/>'
        f"</linearGradient>"
        + f'<radialGradient id="portraitGlow" cx="50%" cy="46%" r="54%">'
        f'<stop offset="0%" stop-color="{T["ACCENT"]}" stop-opacity="0.14"/>'
        f'<stop offset="100%" stop-color="{T["ACCENT"]}" stop-opacity="0"/>'
        f"</radialGradient>"
        + f'<clipPath id="portraitClip">'
        f'<rect x="{fx0+2}" y="{fy0+2}" width="{fw-4}" height="{fh-4}" rx="18"/>'
        f"</clipPath>"
        + "</defs>"
    )

    # Render background-free ASCII portrait inside the glass frame.
    # Position each row numerically by leading spaces so whitespace never collapses in <img>.
    font_sz = 4.45
    char_w = font_sz * 0.602  # monospace advance width
    grid_w = 68 * char_w
    px = fx0 + (fw - grid_w) / 2.0
    py = fy0 + 18.0
    line_step = 5.45
    ascii_rows = ""
    for i, line in enumerate(PORTRAIT_LINES):
        stripped = line.lstrip(" ")
        if not stripped:
            continue
        lead = len(line) - len(stripped)
        lx = px + lead * char_w
        ascii_rows += f'<text x="{lx:.2f}" y="{py + i * line_step:.2f}">{x(stripped)}</text>'
    portrait_box = (
        f'<rect x="{fx0}" y="{fy0}" width="{fw}" height="{fh}" rx="20" '
        f'fill="{T["CARD"]}" stroke="{T["CHIP_STROKE"]}"/>'
        f'<rect x="{fx0+1}" y="{fy0+1}" width="{fw-2}" height="{fh-2}" rx="19" fill="url(#portraitGlow)"/>'
        # Subtle corner blueprint nodes
        f'<circle cx="{fx0+12}" cy="{fy0+12}" r="1.5" fill="{T["ACCENT"]}" opacity="0.45"/>'
        f'<circle cx="{fx0+fw-12}" cy="{fy0+12}" r="1.5" fill="{T["ACCENT"]}" opacity="0.45"/>'
        f'<g clip-path="url(#portraitClip)">'
        f'<g class="m ascii" font-size="{font_sz}" fill="url(#asciiGold)" xml:space="preserve">{ascii_rows}</g>'
        f"</g>"
    )

    tx = 242
    body = defs + panel(w, h) + dust([(612, 30, 1.4), (812, 118, 1.2), (566, 224, 1.1)])
    body += portrait_box
    body += (
        f'<text x="{tx}" y="62" class="m" font-size="12" fill="{T["MUTED"]}">@{x(USER.lower())}</text>'
        f'<text x="{tx-2}" y="108" class="f" font-size="39" fill="{T["TEXT"]}" letter-spacing="-0.8">{x(NAME)}</text>'
        f'<text x="{tx}" y="138" class="s" font-size="15.5" font-weight="600" fill="{T["ACCENT"]}">{x(TAGLINE)}</text>'
    )
    for i, line in enumerate(PITCH):
        body += f'<text x="{tx}" y="{166 + i*19}" class="s" font-size="13" fill="{T["MUTED"]}">{x(line)}</text>'
    body += (
        f'<text x="{tx}" y="216" class="s" font-size="12" fill="{T["DIM"]}">{x(LOCATION)}'
        f'<tspan>  ·  </tspan><tspan fill="{T["MUTED"]}">{x(STATUS)}</tspan></text>'
    )

    repos = user["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    since = user["createdAt"][:4]
    facts = [
        ("Focus", FOCUS),
        ("Public repos", str(repos["totalCount"])),
        ("Stars earned", str(stars)),
        ("On GitHub", f"since {since}"),
    ]
    rx = 668
    body += f'<line x1="{rx-24}" y1="42" x2="{rx-24}" y2="{h-42}" stroke="{T["DIVIDER"]}"/>'
    for i, (k, v) in enumerate(facts):
        y = 58 + i * 44
        body += (
            f'<text x="{rx}" y="{y}" class="s" font-size="11" fill="{T["DIM"]}">{k}</text>'
            f'<text x="{rx}" y="{y+19}" class="f" font-size="17" fill="{T["TEXT"]}">{x(v)}</text>'
        )

    style = (
        ".ascii{white-space:pre;animation:pulse 4.2s ease-in-out infinite}"
        "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.86}}"
    )
    return svg(w, h, body, f"{NAME}. {TAGLINE} {' '.join(PITCH)}", style, display=True)


def chip(text: str, primary: bool) -> str:
    t = f"{text} ↗"
    w = int(sans_w(t, 13) + 38)
    h = 36
    defs = (
        f'<defs><linearGradient id="goldBtn" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="#F5E6AD"/>'
        f'<stop offset="55%" stop-color="#D4AF37"/>'
        f'<stop offset="100%" stop-color="#B89333"/>'
        f"</linearGradient></defs>"
        if primary
        else ""
    )
    if primary:
        fill, stroke, color = T["PRIMARY_FILL"], T["PRIMARY_STROKE"], T["PRIMARY_TEXT"]
    else:
        fill, stroke, color = T["PANEL"], T["CHIP_STROKE"], T["TEXT"]
    body = (
        defs
        + f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{fill}" stroke="{stroke}"/>'
        + f'<text x="{w/2}" y="22.5" text-anchor="middle" class="s" font-size="13" '
        f'fill="{color}" font-weight="600">{x(t)}</text>'
    )
    return svg(w, h, body, text)


def stack() -> str:
    w, h = W, 160
    rows = ""
    for r, items in enumerate(STACK_ROWS):
        x0, parts = 0.0, []
        for it in items:
            cw = mono_w(it, 12) + 28
            parts.append(
                f'<rect x="{x0:.1f}" y="0" width="{cw:.1f}" height="30" rx="15" '
                f'fill="{T["CHIP"]}" stroke="{T["CHIP_STROKE"]}"/>'
                f'<text x="{x0 + cw/2:.1f}" y="19.5" text-anchor="middle" class="m" '
                f'font-size="12" fill="{T["TEXT"]}">{x(it)}</text>'
            )
            x0 += cw + 10
        seq = "".join(parts)
        width = x0
        direction = "l" if r == 0 else "r"
        rows += (
            f'<g transform="translate(0 {70 + r*42})"><g class="{direction}" style="--w:{width:.1f}px">'
            f'{seq}<g transform="translate({width:.1f} 0)">{seq}</g></g></g>'
        )
    defs = (
        "<defs>"
        + panel_defs()
        + f'<linearGradient id="fade" x1="0" x2="1">'
        f'<stop offset="0" stop-color="{T["PANEL"]}"/>'
        f'<stop offset=".06" stop-color="{T["PANEL"]}" stop-opacity="0"/>'
        f'<stop offset=".94" stop-color="{T["PANEL"]}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{T["PANEL"]}"/>'
        f'</linearGradient><clipPath id="c"><rect x="1" y="58" width="{w-2}" height="90"/></clipPath>'
        + "</defs>"
    )
    body = (
        defs
        + panel(w, h)
        + heading("Stack")
        + f'<g clip-path="url(#c)">{rows}</g>'
        + f'<rect x="1" y="58" width="{w-2}" height="90" fill="url(#fade)"/>'
    )
    style = (
        ".l{animation:l 42s linear infinite}.r{animation:r 42s linear infinite}"
        "@keyframes l{from{transform:translateX(0)}to{transform:translateX(calc(-1*var(--w)))}}"
        "@keyframes r{from{transform:translateX(calc(-1*var(--w)))}to{transform:translateX(0)}}"
    )
    return svg(w, h, body, "Stack: " + ", ".join(sum(STACK_ROWS, [])), style, display=True)


def contributions(user: dict) -> str:
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for wk in cal["weeks"] for d in wk["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    total = cal["totalContributions"]
    active = sum(1 for c in counts if c > 0)
    busiest = max(counts) if counts else 0

    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c > 0 else 0
        longest = max(longest, cur)
    current = 0
    for i, c in enumerate(reversed(counts)):
        if c > 0:
            current += 1
        elif i == 0:
            continue
        else:
            break

    nz = sorted(c for c in counts if c > 0)
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)] if nz else [1, 2, 3]

    def level(c: int) -> int:
        if c == 0:
            return 0
        return 1 + sum(c > t for t in q)

    def node(cx: float, cy: float, lv: int, cls: str = "") -> str:
        r, col, op = T["STARS"][lv]
        c = f' class="{cls}"' if cls else ""
        return f'<circle{c} cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{col}" opacity="{op}"/>'

    w, h = W, 300
    step = 15
    gx, gy = 34, 162
    weeks = cal["weeks"]
    grid, months, last_month, last_label_wi = "", "", None, -10
    for wi, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            lv = level(d["contributionCount"])
            grid += node(
                gx + wi * step,
                gy + d["weekday"] * step,
                lv,
                f"tw t{(wi + d['weekday']) % 3}" if lv == 4 else "",
            )
        m = wk["contributionDays"][0]["date"][5:7]
        if m != last_month and wi < len(weeks) - 2:
            # Avoid overlapping adjacent labels when the calendar starts late in a month
            if wi - last_label_wi >= 3:
                name = dt.date(2000, int(m), 1).strftime("%b")
                months += (
                    f'<text x="{gx + wi*step - 4}" y="{gy - 16}" class="s" font-size="10" '
                    f'fill="{T["DIM"]}">{name}</text>'
                )
                last_label_wi = wi
            last_month = m

    stats = [
        (str(current), "current streak"),
        (str(longest), "longest streak"),
        (str(active), "active days"),
        (str(busiest), "busiest day"),
    ]
    sx = 420
    stat_svg = ""
    for i, (v, a) in enumerate(stats):
        px = sx + i * 102
        stat_svg += (
            f'<text x="{px}" y="92" class="f" font-size="24" fill="{T["TEXT"]}">{v}</text>'
            f'<text x="{px}" y="110" class="s" font-size="11" fill="{T["MUTED"]}">{a}</text>'
        )
    legend = "".join(node(w - 34 - (4 - i) * 15, h - 25, i) for i in range(5))
    tw = len(f"{total:,}") * 28
    body = (
        f"<defs>{panel_defs()}</defs>"
        + panel(w, h)
        + heading("Contributions")
        + f'<text x="28" y="104" class="f" font-size="48" fill="{T["TEXT"]}" letter-spacing="-1">{total:,}</text>'
        + f'<text x="{38 + tw}" y="90" class="s" font-size="12.5" font-weight="600" fill="{T["TEXT"]}">contributions</text>'
        + f'<text x="{38 + tw}" y="106" class="s" font-size="11" fill="{T["MUTED"]}">in the last year</text>'
        + stat_svg
        + months
        + f'<g class="grid">{grid}</g>'
        + f'<text x="28" y="{h-21}" class="s" font-size="11" fill="{T["DIM"]}">One node per day. Brighter means busier.</text>'
        + legend
    )
    style = (
        ".grid{animation:in 1.2s ease-out both}@keyframes in{from{opacity:0}to{opacity:1}}"
        ".tw{animation:tw 3.6s ease-in-out infinite}.t1{animation-delay:1.2s}.t2{animation-delay:2.4s}"
        "@keyframes tw{0%,100%{opacity:1}50%{opacity:.45}}"
    )
    return svg(w, h, body, f"{total} contributions in the last year", style, display=True)


def outline(d: str, px: float, baseline: float, scale: float, base: float, color: str) -> str:
    x0 = bounds(d)[0]
    return (
        f'<path transform="translate({px:.2f} {baseline:.2f}) scale({scale:.4f}) '
        f'translate({-x0:.2f} {-base:.2f})" fill="{color}" d="{d}"/>'
    )


def ranks(items: list[tuple[str, str]] | None) -> str:
    w, h = W, 172
    today = dt.date.today()
    note = (
        f"From gitranks.com, updated {fmt_date(today.isoformat())}"
        if items
        else "See live ranks on gitranks.com"
    )
    body = (
        f"<defs>{panel_defs()}</defs>"
        + panel(w, h)
        + dust([(340, 26, 1.2), (540, 42, 1.0), (806, 98, 1.2)])
        + heading("GitHub ranks")
        + f'<text x="{w-28}" y="42" text-anchor="end" class="s" font-size="13" fill="{T["ACCENT"]}">↗</text>'
    )
    items = items or []
    col = (w - 56) / max(len(items), 1)
    for i, (rank, label) in enumerate(items):
        px = 28 + i * col
        hash_ = rank[: rank.index("Z") + 1]
        base = bounds(hash_)[3]
        scale = 24 / (base - bounds(hash_)[1])
        lx0, _, lx1, _ = bounds(label)
        lbase = bounds(label[: label.index("Z") + 1])[3]
        lscale = min(1.15, (col - 24) / max(lx1 - lx0, 1.0))
        body += outline(rank, px, 104, scale, base, T["TEXT"])
        body += outline(label, px, 126, lscale, lbase, T["MUTED"])
        if i:
            body += f'<line x1="{px-24:.1f}" y1="76" x2="{px-24:.1f}" y2="130" stroke="{T["DIVIDER"]}"/>'
    body += f'<text x="28" y="{h-16}" class="s" font-size="11" fill="{T["DIM"]}">{x(note)}</text>'
    return svg(w, h, body, "GitHub ranks from GitRanks", display=True)


def classify_domain(repo: dict) -> str:
    blob = f"{repo['name']} {repo.get('description') or ''}".lower()
    if any(k in blob for k in ("speech", "diariz", "voxtral", "tts", "voice", "audio")):
        return "Speech & Audio AI"
    if any(k in blob for k in ("arabic", "arab", "camelbert", "bge-m3", "matryoshka", "ner", "word2vec", "siamese", "text-similarity")):
        return "Arabic NLP & Embeddings"
    if any(k in blob for k in ("augment", "vision", "image", "video", "object-localization", "opencv", "yolo")):
        return "Computer Vision & AR"
    if any(k in blob for k in ("rag", "agent", "llm", "mcp", "swarm", "supervisor", "graph", "prompt", "fine-tuning", "chatbot", "bertopic", "llamaindex", "mile-1", "echo-ai")):
        return "LLMs, RAG & Agents"
    return "Core ML & Systems"


def domains(user: dict) -> str:
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    counts: dict[str, int] = {}
    for r in repos:
        d = classify_domain(r)
        counts[d] = counts.get(d, 0) + 1
    total = sum(counts.values()) or 1
    rows = sorted(counts.items(), key=lambda kv: -kv[1])[:5]

    w, h = HALF, 262
    bx, bw, by = 28, w - 56, 68
    bar, cx0 = "", 0.0
    for i, (_, v) in enumerate(rows):
        seg = bw * v / total
        bar += (
            f'<rect x="{bx + cx0:.1f}" y="{by}" width="{max(seg - 3, 2):.1f}" '
            f'height="8" rx="4" fill="{T["DOMAIN"][i]}"/>'
        )
        cx0 += seg

    lst = ""
    for i, (name, v) in enumerate(rows):
        y = 110 + i * 24
        pct = 100 * v / total
        lst += (
            f'<circle cx="32" cy="{y-4}" r="4" fill="{T["DOMAIN"][i]}"/>'
            f'<text x="46" y="{y}" class="s" font-size="12.5" fill="{T["TEXT"]}">{x(name)}</text>'
            f'<text x="{w-28}" y="{y}" text-anchor="end" class="m" font-size="11" fill="{T["MUTED"]}">'
            f"{pct:.0f}% · {v}</text>"
        )

    body = (
        f"<defs>{panel_defs()}</defs>"
        + panel(w, h)
        + heading("Focus areas")
        + bar
        + lst
        + f'<text x="28" y="{h-20}" class="s" font-size="11" fill="{T["DIM"]}">'
        f"Across {len(repos)} public repos · Python &amp; Jupyter</text>"
    )
    return svg(w, h, body, "Focus areas: " + ", ".join(n for n, _ in rows), display=True)


def recent(user: dict) -> str:
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != USER.lower()][:4]
    w, h = HALF, 262
    items = ""
    for i, r in enumerate(repos):
        y = 82 + i * 45
        lang = (r["primaryLanguage"] or {}).get("name", "—")
        name = r["name"] if len(r["name"]) <= 28 else r["name"][:27] + "…"
        items += (
            f'<text x="28" y="{y}" class="s" font-size="13" font-weight="600" fill="{T["TEXT"]}">{x(name)}</text>'
            f'<text x="28" y="{y+17}" class="s" font-size="11" fill="{T["MUTED"]}">{x(lang)}</text>'
            f'<text x="{w-28}" y="{y}" text-anchor="end" class="s" font-size="11" fill="{T["MUTED"]}">'
            f'{fmt_date(r["pushedAt"])}</text>'
        )
        if i < len(repos) - 1:
            items += f'<line x1="28" y1="{y+29}" x2="{w-28}" y2="{y+29}" stroke="{T["DIVIDER"]}"/>'
    body = f"<defs>{panel_defs()}</defs>" + panel(w, h) + heading("Recently pushed") + items
    return svg(w, h, body, "Recently pushed: " + ", ".join(r["name"] for r in repos), display=True)


def section(text: str) -> str:
    w, h = W, 52
    tw = len(text) * 11
    body = (
        f"<defs>{panel_defs()}</defs>"
        + panel(w, h, rx=14)
        + heading(text, 28, 33)
        + f'<line x1="{44 + tw}" y1="26" x2="{w-28}" y2="26" stroke="{T["DIVIDER"]}"/>'
    )
    return svg(w, h, body, text, display=True)


def project(repo: dict | None, name: str, cat: str, title: str, tech: str) -> str:
    w, h = THIRD, 204
    stars = repo["stargazerCount"] if repo else 0
    desc = FEATURED_DESC.get(name, [])
    body = (
        f"<defs>{panel_defs()}</defs>"
        + panel(w, h)
        + f'<text x="22" y="38" class="s" font-size="11.5" font-weight="600" letter-spacing="0.3" fill="{T["ACCENT"]}">{x(cat)}</text>'
        + f'<text x="{w-22}" y="38" text-anchor="end" class="s" font-size="13" fill="{T["ACCENT"]}">↗</text>'
        + f'<text x="22" y="76" class="f" font-size="21" fill="{T["TEXT"]}">{x(title)}</text>'
    )
    for j, line in enumerate(desc):
        body += f'<text x="22" y="{104 + j*18}" class="s" font-size="12.5" fill="{T["MUTED"]}">{x(line)}</text>'
    body += (
        f'<line x1="22" y1="{h-48}" x2="{w-22}" y2="{h-48}" stroke="{T["DIVIDER"]}"/>'
        f'<text x="22" y="{h-22}" class="m" font-size="10.5" fill="{T["MUTED"]}">{x(tech)}</text>'
        f'<text x="{w-22}" y="{h-22}" text-anchor="end" class="s" font-size="11.5" font-weight="600" fill="{T["ACCENT"]}">★ {stars}</text>'
    )
    return svg(w, h, body, f"{title}: {' '.join(desc)}", display=True)


def footer() -> str:
    w, h = W, 46
    text = f"Updated {dt.date.today().day} {dt.date.today().strftime('%b %Y')} · thanks for visiting"
    tw = sans_w(text, 11.5)
    icon = 26
    gap = 10
    block_w = icon + gap + tw
    left_x = (w - block_w) / 2
    right_x = left_x + block_w
    body = (
        f'<line x1="0" y1="23" x2="{left_x - 16:.1f}" y2="23" stroke="{T["LINE"]}"/>'
        f'<line x1="{right_x + 16:.1f}" y1="23" x2="{w}" y2="23" stroke="{T["LINE"]}"/>'
        + brand_mark(left_x, 10, icon)
        + f'<text x="{left_x + icon + gap:.1f}" y="27" class="s" font-size="11.5" '
        f'fill="{T["DIM"]}">{x(text)}</text>'
    )
    return svg(w, h, body, "Thanks for visiting")


# ---------------------------------------------------------------- main
def main() -> None:
    user = fetch()
    rank_items = fetch_ranks()
    OUT.mkdir(parents=True, exist_ok=True)
    by_name = {r["name"]: r for r in user["repositories"]["nodes"]}
    n = 0
    for suffix, theme in THEMES.items():
        T.clear()
        T.update(theme)
        files = {
            "hero": hero(user),
            "stack": stack(),
            "contributions": contributions(user),
            "domains": domains(user),
            "recent": recent(user),
            "section-work": section("Selected work"),
            "footer": footer(),
        }
        files["ranks"] = ranks(rank_items)
        if rank_items is None:
            try:
                files["ranks"] = get_text(f"{RANKS_PUBLISHED}ranks{suffix}.svg")
            except (OSError, http.client.HTTPException):
                pass
        for fname, label, primary in CHIPS:
            files[fname] = chip(label, primary)
        for i, (name, cat, title, tech) in enumerate(FEATURED, 1):
            files[f"project-{i}"] = project(by_name.get(name), name, cat, title, tech)
        for fname, content in files.items():
            (OUT / f"{fname}{suffix}.svg").write_text(content, encoding="utf-8")
            n += 1
    print(f"wrote {n} files to {OUT}/")


if __name__ == "__main__":
    main()
