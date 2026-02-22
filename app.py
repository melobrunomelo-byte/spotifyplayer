from flask import Flask, redirect, request, jsonify
import spotipy
from spotipy.oauth2 import SpotifyOAuth

app = Flask(__name__)

# ===== CONFIG =====
CLIENT_ID = "ecc0f0ae9c97425f8983a434a68509da"
CLIENT_SECRET = "0996d102f1d9424a86f5d885647c2ea4"
REDIRECT_URI = "http://127.0.0.1:5000/callback"
SCOPE = "user-read-playback-state user-modify-playback-state user-read-currently-playing"

def get_spotify():
    auth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE,
        cache_path=".cache"
    )
    token = auth.get_access_token(as_dict=False)
    return spotipy.Spotify(auth=token)

# ===== LOGIN =====
@app.route("/")
def login():
    auth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE
    )
    return redirect(auth.get_authorize_url())

@app.route("/callback")
def callback():
    auth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE
    )
    auth.get_access_token(request.args.get("code"))
    return redirect("/player")

# ===== STATUS (AJAX) =====
@app.route("/status")
def status():
    sp = get_spotify()
    current = sp.current_playback()

    if not current or not current.get("item"):
        return jsonify({"playing": False})

    track = current["item"]

    return jsonify({
        "playing": True,
        "is_playing": current["is_playing"],
        "name": track["name"],
        "artist": track["artists"][0]["name"],
        "cover": track["album"]["images"][0]["url"],
        "progress": current["progress_ms"],
        "duration": track["duration_ms"]
    })

# ===== PLAYER =====
@app.route("/player")
def player():
    return """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {
  margin: 0;
  height: 100vh;
  font-family: Arial, sans-serif;
  overflow: hidden;
  color: white;
}

.bg {
  position: fixed;
  inset: 0;
  background-size: cover;
  background-position: center;
  filter: blur(40px) brightness(0.6);
  transform: scale(1.2);
}

.overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.35);
}

.container {
  position: relative;
  display: flex;
  height: 100%;
  z-index: 2;
}

.left {
  width: 40%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.left img {
  width: 90%;
  border-radius: 26px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.6);
}

.right {
  width: 60%;
  padding: 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

h2 { font-size: 42px; margin: 0; }
h3 { font-size: 28px; color: #ddd; margin: 10px 0 30px; }

.bar {
  width: 100%;
  height: 14px;
  background: rgba(255,255,255,0.3);
  border-radius: 7px;
  overflow: hidden;
}

.progress {
  height: 100%;
  width: 0%;
  background: white;
  transition: width 0.3s linear;
}

.time { margin: 10px 0 30px; font-size: 18px; }

.controls {
  display: flex;
  gap: 30px;
}

.controls button {
  width: 90px;
  height: 90px;
  font-size: 46px;
  border-radius: 50%;
  border: none;
  background: white;
  color: black;
}
</style>
</head>

<body>
<div class="bg" id="bg"></div>
<div class="overlay"></div>

<div class="container">
  <div class="left">
    <img id="cover">
  </div>

  <div class="right">
    <h2 id="name">—</h2>
    <h3 id="artist">—</h3>

    <div class="bar">
      <div class="progress" id="progress"></div>
    </div>
    <div class="time" id="time">0:00 / 0:00</div>

    <div class="controls">
      <button onclick="control('previous')">⏮</button>
      <button onclick="control('toggle')" id="playBtn">▶</button>
      <button onclick="control('next')">⏭</button>
    </div>
  </div>
</div>

<script>
function ms(ms){
  let m = Math.floor(ms / 60000);
  let s = Math.floor((ms % 60000) / 1000);
  return m + ":" + String(s).padStart(2, "0");
}

function update(){
  fetch("/status").then(r => r.json()).then(d => {
    if(!d.playing) return;

    document.getElementById("name").innerText = d.name;
    document.getElementById("artist").innerText = d.artist;
    document.getElementById("cover").src = d.cover;
    document.getElementById("bg").style.backgroundImage = `url(${d.cover})`;
    document.getElementById("progress").style.width = (d.progress / d.duration * 100) + "%";
    document.getElementById("time").innerText = ms(d.progress) + " / " + ms(d.duration);
    document.getElementById("playBtn").innerText = d.is_playing ? "⏸" : "▶";
  });
}

function control(a){
  fetch("/control?action=" + a, {method:"POST"});
}

setInterval(update, 1000);
update();
</script>
</body>
</html>
"""

# ===== CONTROLES =====
@app.route("/control", methods=["POST"])
def control():
    sp = get_spotify()
    action = request.args.get("action")

    if action == "next":
        sp.next_track()
    elif action == "previous":
        sp.previous_track()
    elif action == "toggle":
        p = sp.current_playback()
        if p and p["is_playing"]:
            sp.pause_playback()
        else:
            sp.start_playback()

    return ("", 204)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)