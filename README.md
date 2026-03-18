# TTV Queue Monitor — Deploy Guide

## ধাপ ১: GitHub এ Upload করো

1. github.com এ যাও → Login করো
2. উপরে "+" বাটনে click করো → "New repository"
3. Repository name দাও: `ttv-monitor`
4. "Create repository" click করো
5. "uploading an existing file" link এ click করো
6. এই folder এর সব file drag করে upload করো:
   - app.py
   - requirements.txt
   - Procfile
   - railway.json
   - static/index.html
7. "Commit changes" click করো

---

## ধাপ ২: Railway তে Deploy করো

1. railway.app এ যাও
2. "Login with GitHub" দিয়ে login করো
3. "New Project" click করো
4. "Deploy from GitHub repo" select করো
5. তোমার `ttv-monitor` repo select করো
6. Railway automatically deploy করবে (2-3 মিনিট)
7. Deploy হলে একটা URL পাবে যেমন: `ttv-monitor.up.railway.app`

---

## ধাপ ৩: App Use করো

1. তোমার Railway URL এ যাও
2. Microworkers username ও password দিয়ে login করো
3. "SCRAPE NOW" চাপো — data আসবে!
4. Settings এ Auto-Scrape ENABLE করো
5. Interval set করো (যেমন 60 = প্রতি 1 মিনিটে auto update)

---

## Features
- Real-time position tracking
- Auto scrape every X seconds
- Live clock + time ago
- Search & filter
- Export CSV
- 24/7 running on Railway server
