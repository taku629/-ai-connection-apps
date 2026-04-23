const userId = crypto.randomUUID();
const WS_URL = `ws://${location.host}/ws/${userId}`;

const STUN_SERVERS = [
  { urls: "stun:stun.l.google.com:19302" },
  { urls: "stun:stun1.l.google.com:19302" },
];

let ws, pc;
let isMuted = false;
let timerInterval;
let localStream;
const CALL_SECONDS = 300;

// Screens
const screens = {
  landing: document.getElementById("screen-landing"),
  waiting: document.getElementById("screen-waiting"),
  call: document.getElementById("screen-call"),
  ended: document.getElementById("screen-ended"),
};

function showScreen(name) {
  Object.values(screens).forEach(s => s.classList.remove("active"));
  screens[name].classList.add("active");
}

// Timer
function startTimer() {
  let remaining = CALL_SECONDS;
  updateTimerDisplay(remaining);
  timerInterval = setInterval(() => {
    remaining--;
    updateTimerDisplay(remaining);
    if (remaining <= 0) {
      clearInterval(timerInterval);
      endCall("5分の通話が終了しました。");
    }
  }, 1000);
}

function updateTimerDisplay(sec) {
  const m = String(Math.floor(sec / 60)).padStart(1, "0");
  const s = String(sec % 60).padStart(2, "0");
  document.getElementById("timer").textContent = `${m}:${s}`;
}

// WebRTC
async function getLocalStream() {
  localStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
  return localStream;
}

async function createPeerConnection() {
  pc = new RTCPeerConnection({ iceServers: STUN_SERVERS });

  localStream.getTracks().forEach(track => pc.addTrack(track, localStream));

  pc.ontrack = (event) => {
    document.getElementById("remote-audio").srcObject = event.streams[0];
  };

  pc.onicecandidate = (event) => {
    if (event.candidate) {
      wsSend({ type: "ice", candidate: event.candidate });
    }
  };

  pc.onconnectionstatechange = () => {
    if (pc.connectionState === "connected") {
      document.getElementById("call-status").textContent = "通話中";
      startTimer();
    } else if (["disconnected", "failed", "closed"].includes(pc.connectionState)) {
      endCall("接続が切断されました。");
    }
  };
}

async function startCall(role) {
  await getLocalStream();
  await createPeerConnection();
  showScreen("call");

  if (role === "caller") {
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    wsSend({ type: "offer", sdp: offer });
  }
}

// WebSocket
function connect() {
  ws = new WebSocket(WS_URL);

  ws.onmessage = async (event) => {
    const msg = JSON.parse(event.data);

    if (msg.type === "waiting") {
      showScreen("waiting");
    } else if (msg.type === "matched") {
      await startCall(msg.role);
    } else if (msg.type === "offer") {
      await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp));
      const answer = await pc.createAnswer();
      await pc.setLocalDescription(answer);
      wsSend({ type: "answer", sdp: answer });
    } else if (msg.type === "answer") {
      await pc.setRemoteDescription(new RTCSessionDescription(msg.sdp));
    } else if (msg.type === "ice") {
      try { await pc.addIceCandidate(new RTCIceCandidate(msg.candidate)); } catch (e) {}
    } else if (msg.type === "partner_left") {
      endCall("相手が通話を終了しました。");
    }
  };

  ws.onclose = () => {
    if (screens.call.classList.contains("active")) {
      endCall("接続が切断されました。");
    }
  };
}

function wsSend(data) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(data));
  }
}

function endCall(message) {
  clearInterval(timerInterval);
  wsSend({ type: "leave" });
  if (pc) { pc.close(); pc = null; }
  if (localStream) { localStream.getTracks().forEach(t => t.stop()); localStream = null; }
  ws.close();
  document.getElementById("ended-msg").textContent = message;
  showScreen("ended");
}

// Button handlers
document.getElementById("btn-start").addEventListener("click", () => {
  connect();
});

document.getElementById("btn-cancel").addEventListener("click", () => {
  wsSend({ type: "leave" });
  ws.close();
  showScreen("landing");
});

document.getElementById("btn-mute").addEventListener("click", () => {
  isMuted = !isMuted;
  if (localStream) {
    localStream.getAudioTracks().forEach(t => { t.enabled = !isMuted; });
  }
  document.getElementById("btn-mute").textContent = isMuted ? "🔇" : "🎤";
});

document.getElementById("btn-leave").addEventListener("click", () => {
  endCall("通話を終了しました。");
});

document.getElementById("btn-again").addEventListener("click", () => {
  showScreen("landing");
});
