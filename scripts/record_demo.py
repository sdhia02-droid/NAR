"""S11 - Record the backup demo video: the dashboard holds on its opening day, jumps to June, then replays the
summer to the end. Drives a headless Chrome through the DevTools protocol, then assembles the frames with ffmpeg.

Needs the API and dashboard running (scripts/start.ps1), Google Chrome and ffmpeg (on PATH, or set FFMPEG / CHROME).
Run: python -X utf8 scripts/record_demo.py http://127.0.0.1:5173 presentation/demo_backup.mp4
"""
import asyncio, base64, json, os, shutil, subprocess, sys, tempfile, time, urllib.request
import websockets

CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
assert FFMPEG, "ffmpeg not found: install it or set FFMPEG=<path to ffmpeg.exe>"
url, out = sys.argv[1], sys.argv[2]
width, height = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1440, 900)
here = os.path.join(tempfile.gettempdir(), "nar_record")  # frames and browser profile, outside the repo
frames = os.path.join(here, "frames")
shutil.rmtree(frames, ignore_errors=True); os.makedirs(frames)
p = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9334", "--user-data-dir=" + os.path.join(here, "profile"),
                      "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", "about:blank"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
shots = []  # (file, time)
try:
    for _ in range(50):
        try:
            tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9334/json")); break
        except Exception: time.sleep(0.2)
    ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")

    async def main():
        async with websockets.connect(ws_url, max_size=None) as ws:
            n = 0
            async def call(method, **params):
                nonlocal n; n += 1; i = n
                await ws.send(json.dumps({"id": i, "method": method, "params": params}))
                while True:
                    m = json.loads(await ws.recv())
                    if m.get("id") == i: return m.get("result", {})
            async def js(expr):
                return (await call("Runtime.evaluate", expression=expr, returnByValue=True)).get("result", {}).get("value")
            async def grab(seconds):
                end = time.time() + seconds
                while time.time() < end:
                    s = await call("Page.captureScreenshot", format="jpeg", quality=88)
                    f = os.path.join(frames, "f%05d.jpg" % len(shots))
                    open(f, "wb").write(base64.b64decode(s["data"]))
                    shots.append((f, time.time()))
            await call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
            await call("Page.enable")
            await call("Page.navigate", url=url)
            await asyncio.sleep(12)  # tiles and first day loaded
            await grab(6)  # opening day (most fires in high-risk cells)
            await js("document.querySelector('input[type=range]').focus()")
            for t in ("keyDown", "keyUp"):
                await call("Input.dispatchKeyEvent", type=t, key="Home", code="Home", windowsVirtualKeyCode=36)
            await grab(3)
            await js("document.querySelector('button[aria-label^=\"Rejouer\"]').click()")
            # play until the play button comes back (end of the season), 4 min at most
            t0 = time.time()
            while time.time() - t0 < 240:
                await grab(2)
                if await js("!!document.querySelector('button[aria-label^=\"Rejouer\"]')"):
                    break
            await grab(3)
    asyncio.run(main())
finally:
    p.terminate()

# concat list with the real time each frame stayed on screen
lst = os.path.join(frames, "list.txt")
with open(lst, "w") as f:
    for k, (fn, t) in enumerate(shots):
        dur = (shots[k + 1][1] - t) if k + 1 < len(shots) else 1.0
        f.write("file '%s'\nduration %.3f\n" % (fn.replace("\\", "/"), dur))
    f.write("file '%s'\n" % shots[-1][0].replace("\\", "/"))
subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "fps=25,format=yuv420p",
                "-c:v", "libx264", "-crf", "23", "-movflags", "+faststart", out], check=True)
print("saved", out, len(shots), "frames over %.0f s" % (shots[-1][1] - shots[0][1]))
