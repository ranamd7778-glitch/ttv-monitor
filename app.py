from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import json, os, re, threading, time
from datetime import datetime

app = Flask(__name__, static_folder='static')
CORS(app)

DATA_FILE = 'data.json'
CONFIG_FILE = 'config.json'
scraping_now = False

def load_json(path, default):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default

def save_json(path, obj):
    with open(path, 'w') as f:
        json.dump(obj, f, indent=2)

def get_data():
    return load_json(DATA_FILE, {'entries': [], 'last_scraped': None, 'status': 'idle', 'error': ''})

def get_config():
    return load_json(CONFIG_FILE, {'username': '', 'password': '', 'interval': 60, 'auto_scrape': False, 'logged_in': False})

mw_session = requests.Session()
mw_session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
})

def mw_login(username, password):
    try:
        r = mw_session.get('https://microworkers.com/login.php', timeout=15)
        soup = BeautifulSoup(r.text, 'html.parser')
        csrf = ''
        for name in ['csrf_token', '_token', 'token']:
            inp = soup.find('input', {'name': name})
            if inp:
                csrf = inp.get('value', '')
                break
        data = {'username': username, 'password': password, 'csrf_token': csrf, 'submit': 'Login'}
        r2 = mw_session.post('https://microworkers.com/login.php', data=data, timeout=15, allow_redirects=True)
        if 'logout' in r2.text.lower() or 'my-account' in r2.url or 'dashboard' in r2.url:
            return True, 'Login successful'
        r3 = mw_session.get('https://microworkers.com/my-account.php', timeout=10)
        if 'my-account' in r3.url:
            return True, 'Login successful'
        return False, 'Login failed - check credentials'
    except Exception as e:
        return False, f'Connection error: {str(e)}'

def mw_scrape():
    global scraping_now
    scraping_now = True
    d = get_data()
    d['status'] = 'scraping'
    save_json(DATA_FILE, d)
    try:
        pages = [
            'https://microworkers.com/jobs.php',
            'https://microworkers.com/my-campaigns.php',
            'https://microworkers.com/campaigns.php',
        ]
        new_entries = []
        for url in pages:
            r = mw_session.get(url, timeout=15)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, 'html.parser')
            rows = soup.select('table tbody tr') or soup.select('tr')
            for row in rows:
                cells = row.find_all('td')
                if not cells:
                    continue
                text = row.get_text(separator=' ', strip=True)
                if len(text) < 5:
                    continue
                pos_m = re.search(r'(\d+)\s*/\s*(\d+)', text)
                cur = int(pos_m.group(1)) if pos_m else None
                tot = int(pos_m.group(2)) if pos_m else None
                name = ''
                a = row.find('a')
                if a and len(a.get_text(strip=True)) > 5:
                    name = a.get_text(strip=True)
                else:
                    for c in cells:
                        t = c.get_text(strip=True)
                        if len(t) > 10:
                            name = t
                            break
                if not name:
                    continue
                nl = name.lower()
                etype = 'pc' if ('pc' in nl or 'mobile' in nl) else ('images' if 'image' in nl else 'general')
                existing = next((e for e in d['entries'] if e['name'] == name), None)
                now_ts = int(time.time() * 1000)
                if existing:
                    changed = existing['cur'] != cur or existing['tot'] != tot
                    existing.update({'cur': cur, 'tot': tot, 'type': etype, 'status': 'active', 'changed': changed})
                    if changed:
                        existing['ts'] = now_ts
                    new_entries.append(existing)
                else:
                    new_entries.append({'id': now_ts, 'name': name, 'cur': cur, 'tot': tot,
                                        'type': etype, 'status': 'active', 'ts': now_ts, 'changed': True})
            if new_entries:
                break
        d['entries'] = new_entries if new_entries else d['entries']
        d['last_scraped'] = datetime.utcnow().isoformat()
        d['status'] = 'ok'
        d['error'] = ''
    except Exception as e:
        d['status'] = 'error'
        d['error'] = str(e)
        d['last_scraped'] = datetime.utcnow().isoformat()
    finally:
        save_json(DATA_FILE, d)
        scraping_now = False

def auto_loop():
    while True:
        cfg = get_config()
        if cfg.get('auto_scrape') and cfg.get('logged_in'):
            mw_scrape()
        time.sleep(cfg.get('interval', 60))

@app.route('/api/login', methods=['POST'])
def login():
    body = request.json or {}
    u = body.get('username', '').strip()
    p = body.get('password', '').strip()
    if not u or not p:
        return jsonify({'ok': False, 'msg': 'Username and password required'}), 400
    ok, msg = mw_login(u, p)
    cfg = get_config()
    cfg.update({'username': u, 'password': p, 'logged_in': ok})
    save_json(CONFIG_FILE, cfg)
    return jsonify({'ok': ok, 'msg': msg})

@app.route('/api/scrape', methods=['POST'])
def scrape_now():
    cfg = get_config()
    if not cfg.get('logged_in'):
        return jsonify({'ok': False, 'msg': 'Not logged in'}), 401
    if scraping_now:
        return jsonify({'ok': False, 'msg': 'Already scraping...'}), 429
    t = threading.Thread(target=mw_scrape)
    t.daemon = True
    t.start()
    return jsonify({'ok': True, 'msg': 'Scraping started'})

@app.route('/api/data')
def api_data():
    return jsonify(get_data())

@app.route('/api/status')
def api_status():
    cfg = get_config()
    d = get_data()
    return jsonify({
        'logged_in': cfg.get('logged_in', False),
        'username': cfg.get('username', ''),
        'auto_scrape': cfg.get('auto_scrape', False),
        'interval': cfg.get('interval', 60),
        'last_scraped': d.get('last_scraped'),
        'scrape_status': d.get('status', 'idle'),
        'error': d.get('error', ''),
        'entry_count': len(d.get('entries', [])),
    })

@app.route('/api/config', methods=['POST'])
def set_config():
    cfg = get_config()
    body = request.json or {}
    if 'interval' in body:
        cfg['interval'] = max(30, int(body['interval']))
    if 'auto_scrape' in body:
        cfg['auto_scrape'] = bool(body['auto_scrape'])
    save_json(CONFIG_FILE, cfg)
    return jsonify({'ok': True})

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path and os.path.exists(os.path.join('static', path)):
        return send_from_directory('static', path)
    return send_from_directory('static', 'index.html')

if __name__ == '__main__':
    t = threading.Thread(target=auto_loop, daemon=True)
    t.start()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
