"""Generates the animated header, terminal and divider SVGs in assets/.

Usage: python scripts/make_assets.py assets
"""
import math
import sys
from html import escape

OUT = sys.argv[1]


def wave(amp, base, phase, period, w=2400, h=240):
    pts = [f"M0 {h}"]
    for x in range(0, w + 1, 10):
        y = base + amp * math.sin(2 * math.pi * x / period + phase)
        pts.append(f"L{x} {y:.1f}")
    pts.append(f"L{w} {h} Z")
    return " ".join(pts)


# ---------------------------------------------------------------- header
header = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="240" viewBox="0 0 1200 240">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="50%" stop-color="#312e81">
        <animate attributeName="stop-color" values="#312e81;#6d28d9;#0e7490;#312e81" dur="12s" repeatCount="indefinite"/>
      </stop>
      <stop offset="100%" stop-color="#0e7490">
        <animate attributeName="stop-color" values="#0e7490;#312e81;#6d28d9;#0e7490" dur="12s" repeatCount="indefinite"/>
      </stop>
    </linearGradient>
    <linearGradient id="txt" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="50%" stop-color="#a5f3fc"/>
      <stop offset="100%" stop-color="#ffffff"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="5s" repeatCount="indefinite"/>
    </linearGradient>
    <clipPath id="card"><rect width="1200" height="240" rx="18"/></clipPath>
  </defs>
  <style>
    .t {{ font-family: 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; }}
    .name {{ font-size: 64px; font-weight: 800; letter-spacing: 1px; opacity: 0; animation: up 1s ease-out .2s forwards; }}
    .sub {{ font-size: 21px; font-weight: 500; fill: #e0e7ff; opacity: 0; animation: up 1s ease-out .7s forwards; }}
    @keyframes up {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  </style>
  <g clip-path="url(#card)">
    <rect width="1200" height="240" fill="url(#bg)"/>
    <g fill="#ffffff">
      <circle cx="120" cy="50" r="2"><animate attributeName="opacity" values="0.2;1;0.2" dur="3s" repeatCount="indefinite"/></circle>
      <circle cx="1040" cy="40" r="2.5"><animate attributeName="opacity" values="1;0.2;1" dur="4s" repeatCount="indefinite"/></circle>
      <circle cx="960" cy="110" r="1.5"><animate attributeName="opacity" values="0.3;1;0.3" dur="2.5s" repeatCount="indefinite"/></circle>
      <circle cx="230" cy="130" r="1.8"><animate attributeName="opacity" values="1;0.3;1" dur="3.5s" repeatCount="indefinite"/></circle>
      <circle cx="1120" cy="150" r="2"><animate attributeName="opacity" values="0.2;1;0.2" dur="5s" repeatCount="indefinite"/></circle>
    </g>
    <path d="{wave(12, 196, 0, 400)}" fill="#ffffff" fill-opacity="0.10">
      <animateTransform attributeName="transform" type="translate" values="0 0;-400 0" dur="7s" repeatCount="indefinite"/>
    </path>
    <path d="{wave(9, 212, 1.4, 600)}" fill="#ffffff" fill-opacity="0.12">
      <animateTransform attributeName="transform" type="translate" values="-600 0;0 0" dur="10s" repeatCount="indefinite"/>
    </path>
    <text class="t name" x="600" y="112" text-anchor="middle" fill="url(#txt)">Aravind Nethi</text>
    <text class="t sub" x="600" y="156" text-anchor="middle">Founder &amp; Lead Engineer @ Showcaseme  ·  Tech Team Lead @ Geeth LLC</text>
  </g>
</svg>
"""
open(f"{OUT}/header.svg", "w").write(header)

# ---------------------------------------------------------------- terminal
PROMPT = "aravind@showcaseme:~$ "
lines = [
    ("cmd", "whoami"),
    ("out", "Aravind Nethi · full-stack engineer & startup founder · Hyderabad, IN"),
    ("cmd", "cat now.txt"),
    ("out", "> building showcaseme.in, an AI career platform (540+ sign-ups, 300+ portfolios)"),
    ("out", "> leading 4 engineers on Maya, an AI drag-and-drop app builder @ Geeth LLC"),
    ("cmd", "ls ./stack"),
    ("out", "nestjs  react  angular  python  rabbitmq  mongodb  redis  aws  docker  llms  mcp"),
    ("cmd", "cat ./numbers"),
    ("out", "12 microservices · 200+ RabbitMQ contracts · 4,600+ tests · 9 interns mentored"),
]
CH = 9.65          # monospace char width at 16px
X0, Y0, LH = 28, 80, 30
CYCLE = 22.0
W, H = 900, Y0 + LH * (len(lines) + 1) + 6

parts = []
t = 0.6
for i, (kind, text) in enumerate(lines):
    y = Y0 + i * LH
    if kind == "cmd":
        full_w = (len(PROMPT) + len(text)) * CH + 4
        start_w = len(PROMPT) * CH
        t_type0, t_type1 = t + 0.35, t + 0.35 + 0.08 * len(text)
        vals = f"0;0;{start_w:.0f};{start_w:.0f};{full_w:.0f};{full_w:.0f};0"
        kt = [0, t, t + 0.01, t_type0, t_type1, CYCLE - 0.4, CYCLE]
        t = t_type1 + 0.35
        content = (f'<tspan fill="#7ee787">aravind@showcaseme</tspan><tspan fill="#8b949e">:</tspan>'
                   f'<tspan fill="#79c0ff">~</tspan><tspan fill="#8b949e">$ </tspan>'
                   f'<tspan fill="#f0f6fc">{escape(text)}</tspan>')
    else:
        full_w = len(text) * CH + 4
        vals = f"0;0;{full_w:.0f};{full_w:.0f};0"
        kt = [0, t, t + 0.25, CYCLE - 0.4, CYCLE]
        t = t + 0.45
        color = "#d2a8ff" if text.startswith(">") else "#c9d1d9"
        content = f'<tspan fill="{color}">{escape(text)}</tspan>'
    key_times = ";".join(f"{k / CYCLE:.4f}" for k in kt)
    parts.append(f'''  <clipPath id="c{i}"><rect x="{X0}" y="{y - 20}" width="0" height="{LH}">
    <animate attributeName="width" values="{vals}" keyTimes="{key_times}" dur="{CYCLE}s" repeatCount="indefinite"/>
  </rect></clipPath>
  <text x="{X0}" y="{y}" clip-path="url(#c{i})">{content}</text>''')

# final prompt with blinking cursor, shown after the last line
y = Y0 + len(lines) * LH
cx = X0 + len(PROMPT) * CH + 2
appear = t / CYCLE
parts.append(f'''  <g opacity="0">
    <animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{appear:.4f};{appear + 0.001:.4f};{(CYCLE - 0.4) / CYCLE:.4f};1" dur="{CYCLE}s" repeatCount="indefinite"/>
    <text x="{X0}" y="{y}"><tspan fill="#7ee787">aravind@showcaseme</tspan><tspan fill="#8b949e">:</tspan><tspan fill="#79c0ff">~</tspan><tspan fill="#8b949e">$ </tspan></text>
    <rect x="{cx:.0f}" y="{y - 15}" width="9" height="19" fill="#f0f6fc">
      <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/>
    </rect>
  </g>''')

terminal = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>
    text {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; font-size: 16px; white-space: pre; }}
    .title {{ font-family: 'Segoe UI', Ubuntu, sans-serif; font-size: 13px; fill: #8b949e; }}
  </style>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="#0d1117" stroke="#30363d"/>
  <path d="M0.5 40 V12.5 a12 12 0 0 1 12 -12 H{W - 12.5} a12 12 0 0 1 12 12 V40 Z" fill="#161b22" stroke="#30363d"/>
  <circle cx="22" cy="20" r="6.5" fill="#ff5f57"/>
  <circle cx="44" cy="20" r="6.5" fill="#febc2e"/>
  <circle cx="66" cy="20" r="6.5" fill="#28c840"/>
  <text class="title" x="{W / 2}" y="25" text-anchor="middle">aravind@showcaseme: ~</text>
{chr(10).join(parts)}
</svg>
"""
open(f"{OUT}/terminal.svg", "w").write(terminal)

# ---------------------------------------------------------------- divider
divider = """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="8" viewBox="0 0 900 8">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="0" spreadMethod="repeat">
      <stop offset="0%" stop-color="#22d3ee"/>
      <stop offset="33%" stop-color="#a78bfa"/>
      <stop offset="66%" stop-color="#f472b6"/>
      <stop offset="100%" stop-color="#22d3ee"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;1 0" dur="4s" repeatCount="indefinite"/>
    </linearGradient>
  </defs>
  <rect x="0" y="2" width="900" height="4" rx="2" fill="url(#g)"/>
</svg>
"""
open(f"{OUT}/divider.svg", "w").write(divider)
print("ok", W, H)
