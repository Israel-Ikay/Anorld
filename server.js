const express = require('express');
const fs = require('fs');
const path = require('path');
const app = express();
const PORT = process.env.PORT || 10000;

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

app.listen(PORT, () => console.log('Running on ' + PORT)); 
