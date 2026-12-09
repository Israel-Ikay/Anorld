<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Anorld AI - Chat</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Arial,sans-serif;background:#EEF1FF;color:#1e1b4b;display:flex;flex-direction:column;height:100vh}
header{background:#D6DEFF;padding:12px 14px;display:flex;align-items:center;gap:10px;color:#1e1b4b}
#login{max-width:400px;margin:auto;background:#fff;padding:20px;border-radius:16px;width:90%;box-shadow:0 4px 20px rgba(0,0,0,0.08)}
input{width:100%;padding:12px;margin:8px 0;border-radius:10px;border:1px solid #D6DEFF;background:#F8F9FF;font-size:16px;color:#1e1b4b}
button{width:100%;padding:12px;background:#D6DEFF;border:none;border-radius:12px;font-weight:bold;font-size:16px;cursor:pointer;color:#1e1b4b}
button:active{background:#B8C6FF}
#guestBtn{background:#EEF1FF;color:#1e1b4b;margin-top:10px;border:1px solid #D6DEFF}
#chat{display:none;flex-direction:column;flex:1}
#messages{flex:1;overflow-y:auto;padding:12px;display:flex;flex-direction:column;gap:8px;background:#EEF1FF}
.msg{background:#fff;padding:10px 12px;border-radius:14px;max-width:80%;white-space:pre-wrap;color:#1e1b4b;box-shadow:0 1px 4px rgba(0,0,0,0.05)}
.me{background:#D6DEFF;color:#1e1b4b;align-self:flex-end}
.feedback{display:flex;gap:8px;margin-top:6px}
.feedback button{width:auto !important;padding:4px 10px !important;font-size:14px !important;background:#EEF1FF !important;border:1px solid #D6DEFF !important;border-radius:20px !important}
.feedback button.active{background:#D6DEFF !important}
#inputRow{display:flex;gap:6px;padding:8px;background:#EEF1FF;align-items:center;position:relative}
#pill{flex:1;display:flex;align-items:center;gap:8px;background:#fff;border-radius:30px;padding:6px 10px;box-shadow:0 1px 4px rgba(0,0,0,0.06)}
#msgInput{flex:1;border:none !important;background:transparent !important;margin:0 !important;padding:10px 4px !important;font-size:16px;outline:none}
.iconBtn{background:transparent !important;border:none !important;font-size:24px !important;cursor:pointer;padding:4px !important;width:auto !important;color:#8696a0}
#voiceBtn{width:52px !important;height:52px !important;border-radius:50% !important;background:#D6DEFF !important;color:#1e1b4b !important;font-size:24px !important;display:flex;align-items:center;justify-content:center;flex-shrink:0;box-shadow:0 2px 8px rgba(0,0,0,0.15)}
#voiceBtn:active{background:#B8C6FF !important}
#planBar{background:#D6DEFF;padding:8px 12px;font-size:13px;color:#1e1b4b;text-align:center;font-weight:bold}
small{color:#64748b}
#copyright{text-align:center;font-size:12px;color:#94a3b8;padding:12px;line-height:1.5}
#emojiPicker{display:none;position:absolute;bottom:70px;left:10px;background:#fff;border-radius:16px;padding:10px;box-shadow:0 4px 20px rgba(0,0,0,0.2);font-size:26px;line-height:1.6;z-index:999;max-width:90%;text-align:left}
.em{cursor:pointer}
</style>
</head>
<body>
<header>
  <div style="width:44px;height:44px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:22px;color:#1e1b4b;flex-shrink:0">A</div>
  <div style="flex:1;text-align:left;line-height:1.2">
    <div style="font-weight:bold;font-size:19px">ANORLD AI - Secure Chat</div>
    <div style="font-size:12px;color:#475569">Knows The World, Lives In South Africa</div>
  </div>
  <div style="font-size:20px">🔒</div>
</header>
<div id="login">
<h3>Login with Phone</h3>
<p><small>Enter +27 number, we send real SMS code</small></p>
<input id="phone" placeholder="+27765151465" value="+27">
<div id="recaptcha-container"></div>
<button id="sendBtn">Send SMS Code</button>
<div id="codeBox" style="display:none">
<input id="code" placeholder="Enter 6-digit SMS code">
<button id="verifyBtn">Verify & Enter Chat</button>
</div>
<p id="loginMsg"><small></small></p>
<button id="guestBtn">Continue as Guest</button>
<p><small>Guest = 5 free questions / day. No SMS needed. Type MENU to see PRO.</small></p>
</div>
<div id="chat">
<div id="planBar">You're on ZERO - 5 TOTAL / day (Text + 1 Voice + 1 Upload)</div>
<div id="messages"></div>
<div id="inputRow">
  <div id="pill">
    <button id="emojiBtn" style="background:none;border:none;font-size:24px;cursor:pointer;padding:0">😊</button>
    <input id="msgInput" placeholder="Message">
    <button class="iconBtn" id="uploadBtn" title="Upload PDF / Photo - Pin">📎</button>
    <input type="file" id="fileInput" accept=".pdf,.jpg,.jpeg,.png,.webp,.txt,.csv,.md" style="display:none">
    <button class="iconBtn" id="cameraBtn" title="Take Photo">📷</button>
    <input type="file" id="cameraInput" accept="image/*" capture="environment" style="display:none">
  </div>
  <button id="voiceBtn" title="Voice Note">🎤</button>
  <button id="sendMsgBtn" style="display:none">Send</button>
  <div id="emojiPicker">
    <span class="em">😊</span> <span class="em">😂</span> <span class="em">❤️</span> <span class="em">🔥</span> <span class="em">👍</span> <span class="em">🙏</span> <span class="em">😭</span> <span class="em">😍</span> <span class="em">🤔</span> <span class="em">👏</span> <span class="em">🇿🇦</span> <span class="em">💡</span> <span class="em">🎉</span> <span class="em">😅</span> <span class="em">🙌</span> <span class="em">😎</span> <span class="em">🥺</span> <span class="em">💪</span> <span class="em">✨</span> <span class="em">📚</span>
  </div>
</div>
</div>
<div id="copyright">
© 2026 Anorld AI. All rights reserved.<br>
Knows The World, Lives In South Africa.<br>
POPIA Compliant • Developed in North West, South Africa
</div>
<script type="module">
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import { getAuth, RecaptchaVerifier, signInWithPhoneNumber } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import { getAnalytics } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-analytics.js";
const firebaseConfig = { apiKey: "__FIREBASE_API_KEY__", authDomain: "__FIREBASE_AUTH_DOMAIN__", projectId: "__FIREBASE_PROJECT_ID__", storageBucket: "__FIREBASE_STORAGE_BUCKET__", messagingSenderId: "__FIREBASE_MESSAGING_SENDER_ID__", appId: "__FIREBASE_APP_ID__", measurementId: "__FIREBASE_MEASUREMENT_ID__" };
const app = initializeApp(firebaseConfig);
const analytics = getAnalytics(app);
const auth = getAuth(app);
auth.languageCode = 'en';
let confirmationResult = null;
let currentPhone = "web-guest";
let mediaRecorder = null;
let audioChunks = [];
let lastQuestion = "";
let lastAnswer = "";
const recaptchaVerifier = new RecaptchaVerifier(auth, 'recaptcha-container', { size: 'normal' });
window.addEventListener('load', () => {
  const saved = localStorage.getItem('anorld_logged_in');
  const savedPhone = localStorage.getItem('anorld_phone');
  if(saved === 'yes' && savedPhone){ currentPhone = savedPhone; showChat(); addMsg("Welcome back! You're still logged in as " + savedPhone, false); }
});
function showChat(){ document.getElementById('login').style.display='none'; document.getElementById('chat').style.display='flex'; localStorage.setItem('anorld_logged_in', 'yes'); localStorage.setItem('anorld_phone', currentPhone); }
function addMsg(text, me, showFeedback=false){
  const d=document.createElement('div'); d.className='msg'+(me?' me':''); d.textContent=text;
  if(showFeedback){
    const fb=document.createElement('div'); fb.className='feedback';
    const up=document.createElement('button'); up.textContent='👍 Helpful';
    const down=document.createElement('button'); down.textContent='👎 Not helpful';
    up.onclick=()=>{ sendFeedback('good', up, down); };
    down.onclick=()=>{ sendFeedback('bad', down, up); };
    fb.appendChild(up); fb.appendChild(down); d.appendChild(fb);
  }
  document.getElementById('messages').appendChild(d);
  document.getElementById('messages').scrollTop = document.getElementById('messages').scrollHeight;
}
async function sendFeedback(type, activeBtn, otherBtn){
  activeBtn.classList.add('active'); otherBtn.classList.remove('active');
  activeBtn.textContent = type==='good' ? '👍 Thanks!' : '👎 Noted, will improve';
  try{ await fetch('/api/feedback', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({phone: currentPhone, question: lastQuestion, answer: lastAnswer, feedback: type})}); }catch(e){}
}
function updatePlanBar(data){ if(data && data.plan){ document.getElementById('planBar').innerText = `You're on ${data.plan} - ${data.left ?? ''} left`; } }
async function sendToAnorld(text){
  lastQuestion = text;
  addMsg(text, true);
  try{
    const res = await fetch('/api/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({message:text, phone: currentPhone})});
    const data = await res.json();
    lastAnswer = data.reply || 'No reply';
    addMsg(lastAnswer, false, true);
    updatePlanBar(data);
  }catch(e){ addMsg('Eish, connection error. Try again.', false); }
}
document.getElementById('guestBtn').onclick = () => { let gid = localStorage.getItem('anorld_guest_id'); if(!gid){ gid = "web-guest-" + Math.random().toString(36).slice(2,8); localStorage.setItem('anorld_guest_id', gid); } currentPhone = gid; showChat(); addMsg("Sawubona! You're on ZERO as Guest - 5 TOTAL questions / day (Text + 1 Voice trial + 1 Upload trial). Type MENU for PRO plans.", false); };
document.getElementById('sendBtn').onclick = async () => { const phone = document.getElementById('phone').value.trim(); if(!phone.startsWith('+')){ alert('Start with +27 e.g +27765151465'); return; } document.getElementById('loginMsg').innerText = 'Sending SMS... please wait'; try{ confirmationResult = await signInWithPhoneNumber(auth, phone, recaptchaVerifier); document.getElementById('codeBox').style.display='block'; document.getElementById('loginMsg').innerText='SMS sent! Check your phone.'; }catch(e){ document.getElementById('loginMsg').innerText = e.message; } };
document.getElementById('verifyBtn').onclick = async () => { const code = document.getElementById('code').value.trim(); try{ const user = await confirmationResult.confirm(code); currentPhone = user.user.phoneNumber; showChat(); addMsg("Welcome! You're verified: " + currentPhone, false); }catch(e){ alert('Wrong code: '+e.message); } };
document.getElementById('msgInput').addEventListener('keydown', (e)=>{ if(e.key==='Enter'){ const txt=e.target.value.trim(); if(!txt) return; e.target.value=''; sendToAnorld(txt); } });
document.getElementById('uploadBtn').onclick = () => { document.getElementById('fileInput').click(); };
async function handleFile(file){ if(!file) return; const prompt = prompt("What do you want me to do with this file?", "Summarize this file for me, explain in simple SA English") || "Summarize this file for me"; lastQuestion = `File: ${file.name} - ${prompt}`; addMsg(`📎 Uploaded: ${file.name} - ${prompt}`, true); addMsg("📎 Reading your file... 10 seconds...", false); const fd = new FormData(); fd.append("file", file); fd.append("phone", currentPhone); fd.append("prompt", prompt); try{ const res = await fetch('/api/upload', {method:'POST', body: fd}); const data = await res.json(); if(data.reply){ lastAnswer = data.reply; addMsg(data.reply, false, true); updatePlanBar(data); } else { addMsg(data.error || "Eish, I couldn't read that file.", false); } }catch(err){ addMsg("Eish, upload failed. Try again.", false); } }
document.getElementById('fileInput').onchange = (e) => { handleFile(e.target.files[0]); e.target.value=""; };
document.getElementById('cameraBtn').onclick = () => { document.getElementById('cameraInput').click(); };
document.getElementById('cameraInput').onchange = (e) => { handleFile(e.target.files[0]); e.target.value=""; };
document.getElementById('emojiBtn').onclick = (e) => { e.stopPropagation(); const p = document.getElementById('emojiPicker'); p.style.display = p.style.display === 'none' || p.style.display === '' ? 'block' : 'none'; };
document.querySelectorAll('.em').forEach(el => { el.onclick = () => { const inp = document.getElementById('msgInput'); inp.value += el.textContent; inp.focus(); document.getElementById('emojiPicker').style.display = 'none'; }; });
document.addEventListener('click', (e) => { if(!e.target.closest('#emojiPicker') && e.target.id !== 'emojiBtn'){ document.getElementById('emojiPicker').style.display = 'none'; } });
document.getElementById('voiceBtn').onclick = async () => { if(mediaRecorder && mediaRecorder.state === "recording"){ mediaRecorder.stop(); document.getElementById('voiceBtn').innerText = "🎤"; return; } try{ const stream = await navigator.mediaDevices.getUserMedia({audio:true}); mediaRecorder = new MediaRecorder(stream); audioChunks = []; mediaRecorder.ondataavailable = (ev) => audioChunks.push(ev.data); mediaRecorder.onstop = async () => { const blob = new Blob(audioChunks, {type: "audio/webm"}); addMsg("🎤 Voice note sent... listening...", true); const fd = new FormData(); fd.append("audio", blob, "voice.webm"); fd.append("phone", currentPhone); try{ const res = await fetch('/api/voice', {method:'POST', body: fd}); const data = await res.json(); if(data.reply){ lastQuestion = data.transcript || "Voice note"; lastAnswer = data.reply; addMsg(`🎤 You said: "${data.transcript || ""}"\n\n${data.reply}`, false, true); updatePlanBar(data); } else { addMsg(data.error || "I couldn't hear that clearly.", false); } }catch(err){ addMsg("Eish, voice failed. Try again.", false); } }; mediaRecorder.start(); document.getElementById('voiceBtn').innerText = "⏹️"; addMsg("🎤 Recording... Tap ⏹️ to stop.", false); }catch(err){ addMsg("Eish, mic blocked. Allow mic in browser settings.", false); } };
</script>
</body>
</html>
