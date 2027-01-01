#!/usr/bin/env python3
"""Curtain Studio: draw pictures and animations for a Govee H70BC curtain (20x20 LEDs).
Python 3.8+, no dependencies. LAN Control must be on in the Govee app.

  python curtain_studio.py 192.168.1.23     open the editor for this curtain
  python curtain_studio.py                   find the curtain first

The editor opens in your browser and is reachable from this computer only. Designs are
saved as plain data (JSON) in a "designs" folder next to this script. The editor never
runs code from a file. Press Ctrl+C here to quit.

This uses Govee's unofficial "ptReal" LAN command; a firmware update could change it.
Upload:  A3 packets carrying 53 <background rgb> <brightness> 00 <layers>, then per layer
<length> 00 <PNG length> <PNG> <motion> <speed> <brightness> <priority> <duration>.
"""
import argparse
import base64
import http.server
import ipaddress
import json
import os
import pathlib
import re
import socket
import struct
import threading
import time
import webbrowser
import zlib

SIZE, GROUP = 20, "239.255.255.250"
PER_MESSAGE, MESSAGE_GAP = 12, 0.04  # packets per datagram, seconds between datagrams
MAX_FPS, MAX_FRAMES = 10, 400
DESIGNS = pathlib.Path(__file__).resolve().parent / "designs"


class Problem(Exception):
    """Something to tell the user in the editor."""


# ---------------------------------------------------------------- packets
def seal(body):
    """Pad to 19 bytes and append the XOR of all bytes."""
    body = bytes(body).ljust(19, b"\0")
    checksum = 0
    for b in body:
        checksum ^= b
    return body + bytes([checksum])


def upload(data):
    """Split data into numbered 20-byte A3 packets."""
    parts = [data[:15]] + [data[i:i + 17] for i in range(15, len(data), 17)]
    packets = [seal(bytes([0xA3, 0, 1, len(parts)]) + parts[0])]
    for i, part in enumerate(parts[1:], 1):
        packets.append(seal(bytes([0xA3, 0xFF if i == len(parts) - 1 else i]) + part))
    return packets


def png(pixels):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    row = SIZE * 3
    raw = b"".join(b"\0" + pixels[i:i + row] for i in range(0, len(pixels), row))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def drawing(pixels, background=b"\0\0\0", motion=0, speed=0):
    """Packets for one picture. motion: 0 still, 1 up, 2 down, 3 left, 4 right."""
    image = png(pixels)
    layer = (b"\0" + struct.pack("<H", len(image)) + image
             + bytes([motion, speed if motion else 0, 100, 1]) + struct.pack("<H", 10000))
    data = b"\x53" + background + bytes([100, 0, 1]) + struct.pack("<H", len(layer)) + layer
    return upload(data) + [seal(b"\x33\x05\x0A\x20\x03")]


def messages(packets):
    encoded = [base64.b64encode(p).decode() for p in packets]
    return [encoded[i:i + PER_MESSAGE] for i in range(0, len(encoded), PER_MESSAGE)]


# ---------------------------------------------------------------- curtain
class Curtain:
    def __init__(self, ip=None):
        self.ip = ip
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.lock = threading.Lock()  # one picture at a time
        self.control = threading.Lock()  # one start or stop at a time
        self.player, self.halt = None, threading.Event()

    def send(self, cmd, data):
        if not self.ip:
            raise Problem("No curtain connected. Type its address and press Connect, or press Find it.")
        try:
            self.sock.sendto(json.dumps({"msg": {"cmd": cmd, "data": data}}).encode(), (self.ip, 4003))
        except OSError as e:
            raise Problem(f"Could not send to {self.ip}: {e}")

    def picture(self, parts):
        with self.lock:
            for i, part in enumerate(parts):
                if i:
                    time.sleep(MESSAGE_GAP)
                self.send("ptReal", {"command": part})

    def stop(self):
        with self.control:
            self._stop()

    def _stop(self):
        self.halt.set()
        if self.player:
            self.player.join()
            self.player = None

    def show(self, parts):
        with self.control:
            self._stop()
            self.picture(parts)

    def play(self, frames, fps):
        """Loop the pictures in the background; return the rate that is really used."""
        interval = max(1 / fps, max(map(len, frames)) * MESSAGE_GAP + 0.02)

        def loop():
            due, n, sent, sent_at = time.monotonic(), 0, None, 0
            while not halt.is_set():
                frame, now = frames[n % len(frames)], time.monotonic()
                if frame != sent or now - sent_at > 60:  # a repeat makes the curtain dim briefly, so only rarely
                    try:
                        self.picture(frame)
                    except Problem as e:
                        print(e)
                        return
                    sent, sent_at = frame, now
                n += 1
                due = max(due + interval, time.monotonic() - interval)
                halt.wait(max(0, due - time.monotonic()))

        with self.control:
            self._stop()
            if not self.ip:
                raise Problem("No curtain connected. Type its address and press Connect, or press Find it.")
            self.halt = halt = threading.Event()
            self.player = threading.Thread(target=loop, daemon=True)
            self.player.start()
        return round(1 / interval, 1)

    def find(self, seconds=3):
        """Look for a Govee curtain by multicast; prefer an H70BC."""
        found = []
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.bind(("", 4002))
                s.sendto(json.dumps({"msg": {"cmd": "scan", "data": {"account_topic": "reserve"}}}).encode(), (GROUP, 4001))
            except OSError as e:
                raise Problem(f"Cannot search the network: {e}. Type the curtain's address instead.")
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                s.settimeout(max(0.01, end - time.monotonic()))
                try:
                    raw, (sender, _) = s.recvfrom(4096)
                    found.append((json.loads(raw)["msg"]["data"]["sku"], sender))
                except (OSError, ValueError, KeyError, TypeError):
                    continue
        for sku, ip in found:
            if sku == "H70BC":
                self.stop()
                self.ip = ip
                return {"sku": sku, "ip": ip}
        return {}


# ---------------------------------------------------------------- editor requests
def pixels(text):
    data = bytes.fromhex(text)
    if len(data) != SIZE * SIZE * 3:
        raise ValueError("wrong picture size")
    return data


def rgb(text):
    data = bytes.fromhex(text.lstrip("#"))
    if len(data) != 3:
        raise ValueError("wrong colour")
    return data


def clamp(value, low, high):
    return max(low, min(high, int(value)))


def design_path(name):
    name = re.sub(r"[^\w .()-]", "", str(name)).strip(" .")[:60]
    if not name:
        raise Problem("Use letters or numbers in the name.")
    return DESIGNS / f"{name}.curtain.json"


def design_names():
    return sorted((p.name[:-len(".curtain.json")] for p in DESIGNS.glob("*.curtain.json")), key=str.lower)


def handle(curtain, action, body):
    if action == "status":
        return {"ip": curtain.ip, "designs": design_names()}
    if action == "connect":
        try:
            ip = ipaddress.IPv4Address(body["ip"])
        except ValueError:
            raise Problem("That isn't an address like 192.168.1.23.")
        if not ip.is_private:
            raise Problem("Use the curtain's address in your home network, like 192.168.1.23.")
        curtain.stop()
        curtain.ip = str(ip)
        return {"ip": curtain.ip}
    if action == "scan":
        return curtain.find()
    if action == "show":
        parts = messages(drawing(pixels(body["pixels"]), rgb(body["background"]),
                                 clamp(body.get("motion", 0), 0, 4), clamp(body.get("speed", 0), 0, 100)))
        curtain.show(parts)
        return {"slow": len(parts) > 2}
    if action == "play":
        if not 1 <= len(body["frames"]) <= MAX_FRAMES:
            raise Problem(f"An animation can have up to {MAX_FRAMES} pictures.")
        background = rgb(body["background"])
        frames = [messages(drawing(pixels(f), background)) for f in body["frames"]]
        return {"fps": curtain.play(frames, clamp(body["fps"], 1, MAX_FPS))}
    if action == "stop":
        curtain.stop()
        return {}
    if action == "power":
        if not body["on"]:
            curtain.stop()
        curtain.send("turn", {"value": 1 if body["on"] else 0})
        return {}
    if action == "brightness":
        curtain.send("brightness", {"value": clamp(body["value"], 1, 100)})
        return {}
    if action == "save":
        path, d = design_path(body["name"]), body["design"]
        design = {"frames": [pixels(f).hex() for f in d["frames"][:MAX_FRAMES]], "background": "#" + rgb(d["background"]).hex(),
                  "fps": clamp(d["fps"], 1, MAX_FPS), "motion": clamp(d["motion"], 0, 4), "speed": clamp(d["speed"], 1, 100)}
        DESIGNS.mkdir(exist_ok=True)
        path.write_text(json.dumps(design), encoding="utf-8")
        return {"name": path.name[:-len(".curtain.json")], "designs": design_names()}
    if action == "open":
        try:
            design = json.loads(design_path(body["name"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise Problem("That design can't be opened. Its file may be missing or damaged.")
        return {"design": design}
    raise Problem("Unknown request.")


def make_handler(curtain, port):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(http.server.BaseHTTPRequestHandler):
        def reply(self, status, kind, data):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            """Only the editor itself may use this server, not other web pages."""
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (origin is None or origin.split("://")[-1] in hosts)

        def answer(self, action, body):
            try:
                result = handle(curtain, action, body)
            except Problem as e:
                result = {"error": str(e)}
            except (KeyError, TypeError, ValueError, AttributeError) as e:
                result = {"error": f"The editor sent something unexpected ({e})."}
            self.reply(200, "application/json", json.dumps(result).encode())

        def do_GET(self):
            if not self.allowed():
                self.reply(403, "text/plain", b"Not allowed")
            elif self.path == "/":
                self.reply(200, "text/html; charset=utf-8", PAGE.encode())
            elif self.path == "/api/status":
                self.answer("status", {})
            else:
                self.reply(404, "text/plain", b"Not found")

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if (not self.allowed() or not self.path.startswith("/api/") or size > 4_000_000
                    or self.headers.get("Content-Type") != "application/json"):
                self.close_connection = True
                self.reply(403, "text/plain", b"Not allowed")
                return
            try:
                body = json.loads(self.rfile.read(size))
            except ValueError:
                body = None
            self.answer(self.path[5:], body)

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Draw for a Govee H70BC curtain")
    ap.add_argument("ip", nargs="?", help="the curtain's address, e.g. 192.168.1.23")
    ap.add_argument("--port", type=int, default=8070)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    curtain = Curtain()
    if args.ip:
        try:
            handle(curtain, "connect", {"ip": args.ip})
        except Problem as e:
            raise SystemExit(str(e))
    http.server.ThreadingHTTPServer.allow_reuse_address = os.name != "nt"  # on Windows it would allow two copies
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(curtain, args.port))
    except OSError:
        raise SystemExit(f"Port {args.port} is in use. Is Curtain Studio already open? If not, add --port 8071.")
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Curtain Studio is running at {url}\nKeep this window open. Press Ctrl+C to quit.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGoodbye.")
    finally:
        curtain.stop()


PAGE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>Curtain Studio</title>
<style>
:root{--wall:#d5dce3;--paper:#f3f6f9;--ink:#1a2636;--soft:#4c5b6d;--line:#a9b5c2;--night:#0e1a36;--bulb:#ffb63d}
*{box-sizing:border-box}
body{margin:0;background:var(--wall);color:var(--ink);font:16px/1.4 Bahnschrift,"DIN Alternate","Segoe UI",system-ui,sans-serif}
button,input,select{font:inherit;color:inherit}
button{background:var(--paper);border:1px solid var(--line);border-radius:4px;padding:6px 11px;cursor:pointer}
button:hover{border-color:var(--ink)}
button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
button.go{background:var(--bulb);border-color:#a86a00;font-weight:600}
button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid #1f6fd6;outline-offset:2px}
input[type=text],input[type=number],select{background:#fff;border:1px solid var(--line);border-radius:4px;padding:6px 8px;min-width:0}
input[type=range]{accent-color:var(--ink);min-width:0;flex:1}
header{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:12px 20px}
h1{font-size:21px;font-weight:600;margin:0 auto 0 0}
h2{font-size:17px;font-weight:600;margin:0 0 8px}
main{display:grid;grid-template-columns:minmax(0,1fr) 350px;gap:20px;padding:0 20px 20px;align-items:start;max-width:1240px;margin:auto}
.window,aside{min-width:0}
.window{background:var(--paper);padding:14px 14px 0;border-radius:3px;box-shadow:0 1px 0 #fff inset,0 10px 24px #1a263633}
#curtain{display:block;width:100%;max-width:min(100%,calc(100vh - 250px));aspect-ratio:1;margin:auto;background:var(--night);touch-action:none;cursor:crosshair}
.sill{margin:12px -14px 0;padding:10px 14px 12px;border-top:6px solid #fff;background:#e6ebf0}
#frames{display:flex;gap:6px;overflow-x:auto;padding:4px 2px 8px}
#frames button{padding:3px;flex:none;line-height:0;background:var(--night)}
#frames button[aria-current=true]{outline:3px solid var(--bulb);outline-offset:0}
#frames canvas{width:44px;height:44px;image-rendering:pixelated}
.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.row+.row{margin-top:8px}
section{padding:14px 0;border-top:1px solid var(--line)}
aside section:first-child{border:0;padding-top:0}
#palette{display:grid;grid-template-columns:repeat(10,1fr);gap:4px;margin:8px 0}
#palette button{aspect-ratio:1;padding:0;border-radius:50% 50% 50% 50%/38% 38% 62% 62%}
#palette button[aria-pressed=true]{outline:3px solid var(--ink);outline-offset:1px}
input[type=color]{width:42px;height:34px;padding:2px;border:1px solid var(--line);border-radius:4px;background:#fff}
label{display:flex;gap:7px;align-items:center}
label.grow,.grow{flex:1;min-width:0}
p{margin:6px 0 0;color:var(--soft);font-size:14px}
#note{min-height:1.4em;padding:0 20px 8px;max-width:1240px;margin:auto;color:var(--ink)}
#note.bad{color:#9c1c1c;font-weight:600}
@media(max-width:860px){main{grid-template-columns:minmax(0,1fr)}#curtain{max-width:100%}}
</style>
</head>
<body>
<header>
  <h1>Curtain Studio</h1>
  <label>Curtain address <input type="text" id="ip" size="14" placeholder="192.168.1.23" spellcheck="false"></label>
  <button id="connect">Connect</button><button id="scan">Find it</button>
  <button id="on">Light on</button><button id="off">Light off</button>
  <label>Brightness <input type="range" id="bright" min="1" max="100" value="60"></label>
</header>
<div id="note" role="status"></div>
<main>
  <div class="window">
    <canvas id="curtain" tabindex="0" aria-label="Curtain, 20 by 20 LEDs. Arrow keys move the cursor, Space draws."></canvas>
    <div class="sill">
      <div id="frames" aria-label="Pictures in this animation"></div>
      <div class="row">
        <button id="add">Add picture</button><button id="dup">Duplicate</button><button id="del">Delete</button>
        <button id="left" aria-label="Move picture earlier">◀</button><button id="right" aria-label="Move picture later">▶</button>
        <span class="grow"></span>
        <button id="preview" aria-pressed="false">Preview here</button>
        <label><input type="number" id="fps" min="1" max="10" value="5" style="width:58px"> per second</label>
      </div>
    </div>
  </div>
  <aside>
    <section>
      <div class="row">
        <button class="go" id="show">Show picture on curtain</button>
        <button class="go" id="play">Play animation</button><button id="stop">Stop</button>
      </div>
      <div class="row"><label><input type="checkbox" id="live"> Update the curtain while I draw</label></div>
    </section>
    <section>
      <div class="row" id="tools">
        <button data-tool="draw" title="B">Draw</button><button data-tool="erase" title="E">Erase</button>
        <button data-tool="fill" title="F">Fill</button><button data-tool="pick" title="I">Pick colour</button>
        <button id="undo" title="Ctrl+Z">Undo</button><button id="redo" title="Ctrl+Y">Redo</button>
      </div>
      <div id="palette"></div>
      <div class="row">
        <label>Colour <input type="color" id="color" value="#ff2040"></label>
        <label>Background <input type="color" id="back" value="#000000"></label>
        <button id="noback">No background</button>
      </div>
      <p>Unlit LEDs show the background colour.</p>
    </section>
    <section>
      <h2>Move and flip</h2>
      <div class="row">
        <button data-shift="-1,0" aria-label="Shift left">◀</button><button data-shift="1,0" aria-label="Shift right">▶</button>
        <button data-shift="0,-1" aria-label="Shift up">▲</button><button data-shift="0,1" aria-label="Shift down">▼</button>
        <button id="mirror">Mirror</button><button id="clear">Clear</button>
      </div>
    </section>
    <section>
      <h2>Let the curtain move it</h2>
      <div class="row">
        <select id="motion"><option value="0">Hold still</option><option value="1">Drift up</option><option value="2">Drift down</option><option value="3">Drift left</option><option value="4">Drift right</option></select>
        <label class="grow">Speed <input type="range" id="speed" min="1" max="100" value="85"></label>
      </div>
      <p>For a single picture. It keeps moving with the computer off.</p>
    </section>
    <section>
      <h2>Scrolling text</h2>
      <div class="row"><input type="text" id="text" class="grow" maxlength="40" placeholder="Happy New Year!" aria-label="Text to scroll">
      <select id="size" aria-label="Text size"><option value="2">Large</option><option value="1">Small</option></select>
      <button id="maketext">Create</button></div>
    </section>
    <section>
      <h2>Image or GIF</h2>
      <input type="file" id="file" accept="image/*" aria-label="Choose an image or GIF">
      <p>Cropped to a square and reduced to 20 × 20.</p>
    </section>
    <section>
      <h2>Designs</h2>
      <div class="row"><input type="text" id="name" class="grow" maxlength="60" placeholder="Name" aria-label="Design name"><button id="save">Save</button></div>
      <div class="row"><select id="designs" class="grow" aria-label="Saved designs"></select><button id="open">Open</button><button id="fresh">New</button></div>
    </section>
  </aside>
</main>
<script>
"use strict";
const N=20,$=id=>document.getElementById(id),blank=()=>new Uint8Array(N*N*3);
let frames=[blank()],cur=0,tool="draw",color=[255,32,64],back=[0,0,0],cursor=[10,10],showCursor=false;
let undo=[],redo=[],dirty=false,timer=null;
const hex=c=>"#"+[...c].map(v=>v.toString(16).padStart(2,"0")).join("");
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const pack=f=>Array.from(f,v=>v.toString(16).padStart(2,"0")).join("");
const unpack=s=>Uint8Array.from(s.match(/../g),h=>parseInt(h,16));

function note(text,bad){$("note").textContent=text;$("note").className=bad?"bad":""}
async function api(path,body){
  let answer;
  try{const r=await fetch("/api/"+path,body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});answer=await r.json()}
  catch(e){note("Curtain Studio isn't running any more. Start it again in the terminal.",true);throw e}
  if(answer.error){note(answer.error,true);throw new Error(answer.error)}
  return answer}

/* ---- drawing the curtain ---- */
const cv=$("curtain"),cx=cv.getContext("2d");
function fit(){const w=Math.round(cv.clientWidth*(window.devicePixelRatio||1));if(w&&cv.width!==w){cv.width=cv.height=w}render()}
function bead(x,y,r,c,lit){
  if(lit){const g=cx.createRadialGradient(x,y,r*.2,x,y,r*2);g.addColorStop(0,`rgba(${c},.6)`);g.addColorStop(1,`rgba(${c},0)`);cx.fillStyle=g;cx.fillRect(x-r*2,y-r*2,r*4,r*4)}
  cx.beginPath();cx.moveTo(x,y-r*1.25);cx.bezierCurveTo(x+r*.45,y-r*.6,x+r*.9,y-r*.2,x+r*.9,y+r*.25);cx.arc(x,y+r*.25,r*.9,0,Math.PI);cx.bezierCurveTo(x-r*.9,y-r*.2,x-r*.45,y-r*.6,x,y-r*1.25);
  cx.fillStyle=lit?`rgb(${c})`:"#22325a";cx.fill()}
function render(f=frames[cur]){
  const w=cv.width,s=w/N;cx.globalCompositeOperation="source-over";cx.fillStyle="#0e1a36";cx.fillRect(0,0,w,w);
  cx.strokeStyle="#33456f";cx.lineWidth=Math.max(1,s*.035);
  for(let x=0;x<N;x++){cx.beginPath();cx.moveTo((x+.5)*s,0);cx.lineTo((x+.5)*s,w);cx.stroke()}
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=(y*N+x)*3;let c=[f[i],f[i+1],f[i+2]];if(!(c[0]|c[1]|c[2]))c=back;bead((x+.5)*s,(y+.5)*s,s*.32,c,c[0]|c[1]|c[2])}
  if(showCursor){cx.strokeStyle="#fff";cx.lineWidth=Math.max(2,s*.07);cx.strokeRect(cursor[0]*s,cursor[1]*s,s,s)}}
function thumb(c,f){const im=c.getContext("2d").createImageData(N,N);for(let i=0;i<N*N;i++){let p=[f[i*3],f[i*3+1],f[i*3+2]];if(!(p[0]|p[1]|p[2]))p=back;im.data.set([...p,255],i*4)}c.getContext("2d").putImageData(im,0,0)}
function strip(){
  const box=$("frames");box.textContent="";
  frames.forEach((f,i)=>{const b=document.createElement("button"),c=document.createElement("canvas");c.width=c.height=N;b.append(c);b.setAttribute("aria-label","Picture "+(i+1));b.onclick=()=>{stopPreview();cur=i;mark();render();live()};box.append(b);thumb(c,f)});mark()}
function mark(){[...$("frames").children].forEach((b,i)=>{b.setAttribute("aria-current",i===cur);if(i===cur){const box=$("frames");if(b.offsetLeft<box.scrollLeft||b.offsetLeft+b.offsetWidth>box.scrollLeft+box.clientWidth)box.scrollLeft=b.offsetLeft-60}});$("del").disabled=frames.length<2;$("left").disabled=cur===0;$("right").disabled=cur===frames.length-1;buttons()}
function changed(){dirty=true;render();const b=$("frames").children[cur];if(b)thumb(b.firstChild,frames[cur]);live()}
function buttons(){$("undo").disabled=!undo.length;$("redo").disabled=!redo.length}

/* ---- editing ---- */
const state=()=>({frames:frames.slice(),cur,back});
function step(){stopPreview();undo.push(state());if(undo.length>80)undo.shift();redo=[];frames[cur]=frames[cur].slice();buttons()}
function restore(s){frames=s.frames.slice();cur=s.cur;back=s.back;$("back").value=hex(back);strip();dirty=true;render();live()}
$("undo").onclick=()=>{if(undo.length){stopPreview();redo.push(state());restore(undo.pop())}};
$("redo").onclick=()=>{if(redo.length){stopPreview();undo.push(state());restore(redo.pop())}};
function put(x,y,c){if(x>=0&&y>=0&&x<N&&y<N)frames[cur].set(c,(y*N+x)*3)}
function get(x,y){const i=(y*N+x)*3;return[...frames[cur].slice(i,i+3)]}
function line(a,b,c){const n=Math.max(Math.abs(b[0]-a[0]),Math.abs(b[1]-a[1]),1);for(let i=0;i<=n;i++)put(Math.round(a[0]+(b[0]-a[0])*i/n),Math.round(a[1]+(b[1]-a[1])*i/n),c)}
function flood(x,y,c){const from=get(x,y).join();if(from===c.join())return;const q=[[x,y]];while(q.length){const[a,b]=q.pop();if(a<0||b<0||a>=N||b>=N||get(a,b).join()!==from)continue;put(a,b,c);q.push([a+1,b],[a-1,b],[a,b+1],[a,b-1])}}
function use(x,y,erase){
  if(tool==="pick"&&!erase){const c=get(x,y);if(c.some(v=>v)){setColor(c);setTool("draw")}return false}
  step();const c=erase||tool==="erase"?[0,0,0]:color;
  if(tool==="fill")flood(x,y,c);else put(x,y,c);changed();return tool!=="fill"?c:false}
let stroke=null,last=null;
const at=e=>{const r=cv.getBoundingClientRect();return[Math.floor((e.clientX-r.left)/r.width*N),Math.floor((e.clientY-r.top)/r.height*N)]};
cv.onpointerdown=e=>{if(e.button&&e.button!==2)return;showCursor=false;cursor=last=at(e).map(v=>Math.min(N-1,Math.max(0,v)));cv.setPointerCapture(e.pointerId);stroke=use(...last,e.button===2)};
cv.onpointermove=e=>{if(!stroke)return;const p=at(e);if(p.join()!==last.join()){line(last,p,stroke);last=p;changed()}};
cv.onpointerup=cv.onpointercancel=()=>{stroke=null};cv.oncontextmenu=e=>e.preventDefault();
cv.onblur=()=>{showCursor=false;render()};
cv.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(d){cursor=cursor.map((v,i)=>Math.min(N-1,Math.max(0,v+d[i])));showCursor=true;render();e.preventDefault()}
  if(e.key===" "){showCursor=true;use(...cursor);e.preventDefault()}};
document.onkeydown=e=>{if(/INPUT|SELECT/.test(e.target.tagName)&&e.target.type!=="color"&&e.target.type!=="checkbox"&&e.target.type!=="range")return;
  const k=e.key.toLowerCase();if(e.ctrlKey||e.metaKey){if(k==="z"){$(e.shiftKey?"redo":"undo").click();e.preventDefault()}if(k==="y"){$("redo").click();e.preventDefault()}return}
  const t={b:"draw",e:"erase",f:"fill",i:"pick"}[k];if(t)setTool(t)};
function setTool(t){tool=t;document.querySelectorAll("[data-tool]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.tool===t))}
document.querySelectorAll("[data-tool]").forEach(b=>b.onclick=()=>setTool(b.dataset.tool));
const colors=["#ffffff","#ff0000","#ff5500","#ffaa00","#ffee00","#80ff00","#00ff00","#00ff90","#00ffff","#0090ff","#0000ff","#5000ff","#a000ff","#ff00ff","#ff0080","#ff8080","#ffc080","#804000","#004010","#404040"];
function setColor(c){color=c;$("color").value=hex(c);[...$("palette").children].forEach((b,i)=>b.setAttribute("aria-pressed",colors[i]===hex(c)))}
colors.forEach(c=>{const b=document.createElement("button");b.style.background=c;b.setAttribute("aria-label","Colour "+c);b.onclick=()=>{setColor(rgb(c));if(tool==="erase"||tool==="pick")setTool("draw")};$("palette").append(b)});
$("color").oninput=e=>setColor(rgb(e.target.value));
function setBack(c){stopPreview();undo.push(state());redo=[];back=c;$("back").value=hex(c);strip();dirty=true;render();live()}
$("back").onchange=e=>setBack(rgb(e.target.value));$("noback").onclick=()=>setBack([0,0,0]);
function remap(fn){step();const old=frames[cur],f=blank();for(let y=0;y<N;y++)for(let x=0;x<N;x++){const[a,b]=fn(x,y),i=(((b+N)%N)*N+(a+N)%N)*3;f.set(old.subarray(i,i+3),(y*N+x)*3)}frames[cur]=f;changed()}
document.querySelectorAll("[data-shift]").forEach(b=>b.onclick=()=>{const[dx,dy]=b.dataset.shift.split(",").map(Number);remap((x,y)=>[x-dx,y-dy])});
$("mirror").onclick=()=>remap((x,y)=>[N-1-x,y]);
$("clear").onclick=()=>{step();frames[cur]=blank();changed()};

/* ---- pictures ---- */
function list(fn){step();fn();dirty=true;strip();render();live()}
$("add").onclick=()=>list(()=>frames.splice(++cur,0,blank()));
$("dup").onclick=()=>list(()=>{frames.splice(cur+1,0,frames[cur].slice());cur++});
$("del").onclick=()=>list(()=>{frames.splice(cur,1);cur=Math.min(cur,frames.length-1)});
const swap=d=>list(()=>{[frames[cur],frames[cur+d]]=[frames[cur+d],frames[cur]];cur+=d});
$("left").onclick=()=>swap(-1);$("right").onclick=()=>swap(1);
const fps=()=>Math.min(10,Math.max(1,+$("fps").value||5));
function stopPreview(){if(timer){clearInterval(timer);timer=null;$("preview").setAttribute("aria-pressed",false);render()}}
$("preview").onclick=()=>{if(timer)return stopPreview();let i=cur;$("preview").setAttribute("aria-pressed",true);timer=setInterval(()=>{i=(i+1)%frames.length;render(frames[i])},1000/fps())};
$("fps").onchange=()=>{$("fps").value=fps();if(timer){stopPreview();$("preview").click()}};
function replace(next,rate){step();frames=next;cur=0;if(rate)$("fps").value=Math.min(10,Math.max(1,Math.round(rate)));dirty=true;strip();render();live()}

/* ---- text ---- */
const FONT=("0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000 001C224100 0041221C00 14083E0814 08083E0808 0050300000 0808080808 0060600000 2010080402 "+
"3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503 3649494936 064949291E 0036360000 0056360000 0814224100 1414141414 0041221408 0201510906 324979413E "+
"7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090901 3E4149497A 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F 3E4141413E 7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 3F4038403F 6314081463 0708700807 6151494543").split(" ");
function columns(text){ /* bits 0-6: letter, bit 7: umlaut dots above it */
  const out=[];
  for(const ch of text.replace(/ß/g,"SS").toUpperCase()){
    if(ch===" "){out.push(0,0,0);continue}
    const parts=ch.normalize("NFD"),base=parts[0],dots=parts.includes("\u0308");
    let g=FONT[base.charCodeAt(0)-32];if(!g)g=FONT[31];
    let c=g.match(/../g).map(h=>parseInt(h,16));while(c.length>1&&!c[0])c.shift();while(c.length>1&&!c[c.length-1])c.pop();
    if(dots){c[0]|=128;c[c.length-1]|=128}out.push(...c,0)}
  return out}
$("maketext").onclick=()=>{
  const t=$("text").value.trim();if(!t){note("Type some text first.",true);$("text").focus();return}
  const k=+$("size").value,c=columns(t),top=k===2?5:7,next=[];
  for(let o=-N;o<c.length*k&&next.length<400;o++){const f=blank();
    for(let x=0;x<N;x++){const bits=c[Math.floor((x+o)/k)]||0;if(x+o<0)continue;
      for(let r=0;r<7;r++)if(bits>>r&1)for(let j=0;j<k;j++)f.set(color,((top+r*k+j)*N+x)*3);
      if(bits&128)for(let j=0;j<k;j++)f.set(color,((top-2*k+j+(k===2?1:0))*N+x)*3)}
    next.push(f)}
  replace(next,10);cur=Math.min(N,frames.length-1);mark();render();note(`Created ${next.length} pictures. Press Play animation to run them on the curtain.`)};

/* ---- images ---- */
const small=document.createElement("canvas");small.width=small.height=N;
function shrink(src,w,h){const g=small.getContext("2d",{willReadFrequently:true}),s=Math.min(w,h);let c=document.createElement("canvas"),z=s;c.width=c.height=s;c.getContext("2d").drawImage(src,(w-s)/2,(h-s)/2,s,s,0,0,s,s);
  while(z>N*2){const d=document.createElement("canvas"),q=Math.ceil(z/2);d.width=d.height=q;d.getContext("2d").drawImage(c,0,0,q,q);c=d;z=q}
  g.fillStyle="#000";g.fillRect(0,0,N,N);g.imageSmoothingEnabled=z>N;g.drawImage(c,0,0,N,N);const p=g.getImageData(0,0,N,N).data,f=blank();for(let i=0;i<N*N;i++)f.set(p.subarray(i*4,i*4+3),i*3);return f}
$("file").onchange=async e=>{const file=e.target.files[0];if(!file)return;
  try{let next=[],rate=0;
    if(file.type==="image/gif"&&window.ImageDecoder){const d=new ImageDecoder({data:await file.arrayBuffer(),type:file.type});await d.tracks.ready;await d.completed;const n=Math.min(200,d.tracks.selectedTrack.frameCount);let ms=0;
      for(let i=0;i<n;i++){const{image}=await d.decode({frameIndex:i});next.push(shrink(image,image.displayWidth,image.displayHeight));ms+=(image.duration||1e5)/1000;image.close()}rate=1000*n/ms}
    else{const b=await createImageBitmap(file);next=[shrink(b,b.width,b.height)]}
    replace(next,next.length>1?rate:0);note(next.length>1?`Loaded ${next.length} pictures from ${file.name}.`:`Loaded ${file.name}.`+(file.type==="image/gif"?" This browser reads only the first picture of a GIF; Chrome or Edge read them all.":""))}
  catch(x){note("That file can't be read as an image. Try a PNG, JPG or GIF.",true)}e.target.value=""};

/* ---- curtain ---- */
const picture=()=>({pixels:pack(frames[cur]),background:hex(back).slice(1),motion:+$("motion").value,speed:+$("speed").value});
let busy=false,again=false;
async function live(){if(!$("live").checked)return;if(busy){again=true;return}busy=true;try{await api("show",picture());await new Promise(r=>setTimeout(r,110))}catch(e){$("live").checked=false}busy=false;if(again){again=false;live()}}
$("live").onchange=live;$("motion").onchange=live;$("speed").onchange=live;
const click=(id,fn)=>$(id).onclick=()=>fn().catch(()=>{});
click("show",async()=>{const r=await api("show",picture());note(r.slow?"Sent. This picture is detailed, so it takes a moment to appear.":"Sent to the curtain.")});
click("play",async()=>{const r=await api("play",{frames:frames.map(pack),background:hex(back).slice(1),fps:fps()});note(`Playing at ${r.fps} pictures per second.`+(r.fps<fps()?" These pictures are too detailed to go faster.":"")+" Keep the terminal open.")});
click("stop",async()=>{await api("stop",{});note("Stopped. The last picture stays on the curtain.")});
click("on",()=>api("power",{on:true}));click("off",()=>api("power",{on:false}));
$("bright").onchange=e=>api("brightness",{value:+e.target.value}).catch(()=>{});
click("connect",async()=>{const r=await api("connect",{ip:$("ip").value.trim()});note(`Sending to ${r.ip}.`)});
click("scan",async()=>{note("Looking for the curtain. This takes 3 seconds.");const r=await api("scan",{});if(r.ip){$("ip").value=r.ip;note(`Found ${r.sku} at ${r.ip}.`)}else note("No curtain answered. Check that LAN Control is on, or type its address.",true)});

/* ---- designs ---- */
function menu(names,pick){const s=$("designs");s.textContent="";names.forEach(n=>s.add(new Option(n,n,false,n===pick)));$("open").disabled=!names.length;if(!names.length)s.add(new Option("Nothing saved yet",""))}
click("save",async()=>{const name=$("name").value.trim();if(!name){note("Give the design a name first.",true);$("name").focus();return}
  const r=await api("save",{name,design:{frames:frames.map(pack),background:hex(back),fps:fps(),motion:+$("motion").value,speed:+$("speed").value}});dirty=false;$("name").value=r.name;menu(r.designs,r.name);note(`Saved as ${r.name}.`)});
click("open",async()=>{const name=$("designs").value;if(!name)return;const d=(await api("open",{name})).design;step();frames=d.frames.map(unpack);cur=0;back=rgb(d.background);$("back").value=d.background;$("fps").value=d.fps;$("motion").value=d.motion;$("speed").value=d.speed;$("name").value=name;strip();render();live();dirty=false;note(`Opened ${name}. Undo brings back what you had.`)});
$("fresh").onclick=()=>{replace([blank()]);$("name").value="";dirty=false};
window.onbeforeunload=e=>{if(dirty)e.preventDefault()};

const HEART=["01100110","11111111","11111111","11111111","01111110","00111100","00011000"];
HEART.forEach((r,y)=>[...r].forEach((v,x)=>{if(v==="1")for(const[a,b]of[[0,0],[1,0],[0,1],[1,1]])put(2+x*2+a,3+y*2+b,[255,32,64])}));
setColor(color);setTool("draw");strip();new ResizeObserver(fit).observe(cv);fit();
api("status").then(s=>{menu(s.designs);if(s.ip){$("ip").value=s.ip;note(`Sending to ${s.ip}.`)}else $("scan").click()}).catch(()=>{});
</script>
</body>
</html>'''

if __name__ == "__main__":
    main()
