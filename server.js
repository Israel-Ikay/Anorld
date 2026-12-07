const express = require('express');
const fs = require('fs');
const path = require('path');
const app = express();
const PORT = process.env.PORT || 10000;

app.use(express.json());

// --- Serve Chat ---
app.get('/', (req, res) => {
  let html = fs.readFileSync(path.join(__dirname, 'chat.html'), 'utf8');
  html = html
    .replaceAll('__FIREBASE_API_KEY__', process.env.FIREBASE_API_KEY || '')
    .replaceAll('__FIREBASE_AUTH_DOMAIN__', process.env.FIREBASE_AUTH_DOMAIN || '')
    .replaceAll('__FIREBASE_PROJECT_ID__', process.env.FIREBASE_PROJECT_ID || '')
    .replaceAll('__FIREBASE_STORAGE_BUCKET__', process.env.FIREBASE_STORAGE_BUCKET || '')
    .replaceAll('__FIREBASE_MESSAGING_SENDER_ID__', process.env.FIREBASE_MESSAGING_SENDER_ID || '')
    .replaceAll('__FIREBASE_APP_ID__', process.env.FIREBASE_APP_ID || '')
    .replaceAll('__FIREBASE_MEASUREMENT_ID__', process.env.FIREBASE_MEASUREMENT_ID || '');
  res.send(html);
});

// --- AI Brain: Gemini FREE first, OpenAI backup ---
app.post('/api/chat', async (req, res) => {
  const message = req.body.message || '';
  if (!message) return res.json({ reply: 'Type something first.' });

  // 1. Try Gemini FREE
  if (process.env.GEMINI_API_KEY) {
    try {
      const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=${process.env.GEMINI_API_KEY}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contents: [{ parts: [{ text: `You are Anorld AI, helpful South African AI. Speak the language the user uses. Keep answers clear and short. User: ${message}` }] }] })
      });
      const data = await r.json();
      const reply = data?.candidates?.[0]?.content?.parts?.[0]?.text;
      if (reply) return res.json({ reply });
    } catch (e) { console.log('Gemini failed, trying OpenAI', e.message); }
  }

  // 2. Backup: OpenAI
  if (process.env.OPENAI_API_KEY) {
    try {
      const r = await fetch('https://api.openai.com/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${process.env.OPENAI_API_KEY}` },
        body: JSON.stringify({ model: 'gpt-4o-mini', messages: [{ role: 'system', content: 'You are Anorld AI, helpful South African AI. Speak the language the user uses.' }, { role: 'user', content: message }] })
      });
      const data = await r.json();
      const reply = data?.choices?.[0]?.message?.content;
      if (reply) return res.json({ reply });
    } catch (e) { console.log('OpenAI failed', e.message); }
  }

  return res.json({ reply: 'AI is not set up yet. Add GEMINI_API_KEY or OPENAI_API_KEY in Render Environment.' });
});

app.listen(PORT, () => console.log('Running on ' + PORT));
