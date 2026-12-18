"""A remote control in a web page: open it on a phone on the same network as the laptop.

A small web server runs on its own thread. Buttons on the page send the same
commands you can type in the terminal ("n", "b", a song number), which go into
a queue the Player picks up between frames, just like TerminalInput. The Player
writes what's on screen into `state`, and the page asks for it every second.
"""
import json
import queue
import socket
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class RemoteInput:
    def __init__(self, port: int) -> None:
        self.port = port
        self.lines: queue.Queue[str] = queue.Queue()
        self.state: dict = {}  # replaced whole by the Player, so the server thread never sees half of one

    def start(self) -> None:
        """Start serving. Raises OSError if the port is taken."""
        remote = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == "/state":
                    self._send(json.dumps(remote.state).encode(), "application/json")
                else:
                    self._send(PAGE.encode(), "text/html; charset=utf-8")

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                remote.lines.put(self.rfile.read(min(length, 100)).decode(errors="replace"))
                self._send(b"ok", "text/plain")

            def _send(self, body: bytes, kind: str) -> None:
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args) -> None:
                pass  # keep the terminal for the setlist

        server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
        # daemon=True: don't keep the program alive for the server on quit.
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def commands(self) -> list[str]:
        """Every command sent since the last call, lowercased and stripped."""
        found = []
        while not self.lines.empty():
            found.append(self.lines.get().strip().lower())
        return found

    def addresses(self) -> list[str]:
        """Addresses a phone can open: the laptop's name on the network, and its IP."""
        found = []
        try:  # macOS's Bonjour name, which stays the same from one network to the next
            name = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
            if name:
                found.append(f"http://{name}.local:{self.port}")
        except OSError:
            pass
        try:  # connecting a UDP socket sends nothing; it only picks the network the laptop would use
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                probe.connect(("192.0.2.1", 9))
                found.append(f"http://{probe.getsockname()[0]}:{self.port}")
        except OSError:
            pass
        return found or [f"http://localhost:{self.port}"]


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#000">
<title>visual-art remote</title>
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body { margin: 0; background: #000; color: #eee; font: 18px -apple-system, system-ui, sans-serif;
         display: flex; flex-direction: column; min-height: 100vh; padding: 16px; gap: 12px; }
  #now { font-size: 26px; font-weight: 600; min-height: 2.4em; }
  #then { color: #888; min-height: 1.4em; }
  #offline { color: #f55; display: none; }
  button { border: 0; border-radius: 14px; font: inherit; font-weight: 600; color: #000; }
  #next { flex: 1; min-height: 40vh; font-size: 40px; background: #3f6; }
  #next:disabled { background: #264; color: #444; }
  #back { padding: 18px; background: #333; color: #ddd; }
  ol { margin: 8px 0 0; padding: 0; list-style: none; }
  li { padding: 12px; border-bottom: 1px solid #222; color: #aaa; }
  li.on { color: #fff; background: #133; }
</style>
</head>
<body>
  <div id="now">connecting…</div>
  <div id="then"></div>
  <div id="offline">Can't reach the laptop. Same Wi-Fi? Still running?</div>
  <button id="next">NEXT</button>
  <button id="back">back</button>
  <ol id="songs"></ol>
<script>
const $ = id => document.getElementById(id);
let state = null;

function send(command) {
  return fetch("/command", { method: "POST", body: command }).then(refresh);
}

// One tap is one song: the button rests for 2 seconds so a double tap can't skip one.
$("next").onclick = () => {
  $("next").disabled = true;
  send("n");
  setTimeout(() => { $("next").disabled = false; }, 2000);
};
$("back").onclick = () => send("b");

function refresh() {
  return fetch("/state", { cache: "no-store" }).then(r => r.json()).then(s => {
    $("offline").style.display = "none";
    state = s;
    const songs = s.songs || [];
    const i = s.index;
    if (i < 0) {
      $("now").textContent = "Black";
      $("then").textContent = songs.length ? "Next: " + songs[0] : "";
      $("next").textContent = "START";
    } else if (i >= songs.length) {
      $("now").textContent = "Black: end of the set";
      $("then").textContent = "";
      $("next").textContent = "—";
    } else {
      $("now").textContent = (i + 1) + ". " + songs[i];
      $("then").textContent = i + 1 < songs.length ? "Next: " + songs[i + 1] : "Next: fade to black";
      $("next").textContent = i + 1 < songs.length ? "NEXT" : "FADE OUT";
    }
    const list = $("songs");
    if (list.children.length !== songs.length) {
      list.innerHTML = "";
      songs.forEach((title, n) => {
        const li = document.createElement("li");
        li.textContent = (n + 1) + ". " + title;
        li.onclick = () => { if (confirm("Jump to " + title + "?")) send(String(n + 1)); };
        list.appendChild(li);
      });
    }
    [...list.children].forEach((li, n) => li.className = n === i ? "on" : "");
  }).catch(() => { $("offline").style.display = "block"; });
}

refresh();
setInterval(refresh, 1000);
</script>
</body>
</html>
"""
