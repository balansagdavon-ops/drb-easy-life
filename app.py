import os, sqlite3
from flask import Flask, render_template_string, request, redirect, session, flash

app = Flask(chr(95)*2 + 'name' + chr(95)*2)
app.secret_key = os.environ.get('SECRET_KEY', 'drb_gensan_secure_2026')
DB_URL = os.environ.get('DATABASE_URL', '').strip()

class DBConn:
    def __init__(self):
        if DB_URL:
            import psycopg2, psycopg2.extras
            self.pg = True
            self.conn = psycopg2.connect(DB_URL)
            self.cur_factory = psycopg2.extras.RealDictCursor
        else:
            self.pg = False
            self.conn = sqlite3.connect('drb_easylife.db')
            self.conn.row_factory = sqlite3.Row
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type: self.conn.rollback()
        else: self.conn.commit()
        self.conn.close()
    def execute(self, sql, params=()):
        if self.pg:
            sql = sql.replace('?', '%s').replace('INTEGER PRIMARY KEY AUTOINCREMENT', 'SERIAL PRIMARY KEY')
            for st in ['"Open"', '"Accepted"', '"Completed"', '"Cancelled"', '"Approved"', '"Pending"', '"1234"']:


                             sql = sql.replace(st, st.replace(chr(34), chr(39)))

            sql = sql.replace('INSERT OR IGNORE INTO blocked_numbers(phone,reason) VALUES(%s,%s)', 'INSERT INTO blocked_numbers(phone,reason) VALUES(%s,%s) ON CONFLICT (phone) DO NOTHING')
            sql = sql.replace('INSERT OR IGNORE INTO settings(k,v) VALUES(%s,%s)', 'INSERT INTO settings(k,v) VALUES(%s,%s) ON CONFLICT (k) DO NOTHING')
            cur = self.conn.cursor(cursor_factory=self.cur_factory)
            cur.execute(sql, params)
            return cur
        return self.conn.execute(sql, params)
    def insert_id(self, sql, params=()):
        if self.pg:
            cur = self.execute(sql + ' RETURNING id', params)
            return cur.fetchone()['id']
        return self.execute(sql, params).lastrowid

def get_db():
    return DBConn()

def init_db():
    with get_db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)''')
        c.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", ('admin_pass', 'drbGenSan2026!'))
        c.execute('''CREATE TABLE IF NOT EXISTS partners (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT UNIQUE,
            pin TEXT DEFAULT '1234', pin_reset INTEGER DEFAULT 0,
            service_type TEXT, plate_or_skill TEXT, wallet REAL DEFAULT 0, status TEXT DEFAULT 'Pending'
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, customer_phone TEXT,
            category TEXT, service_name TEXT, pickup_address TEXT, dropoff_address TEXT,
            distance_km REAL, addon_note TEXT, total_price REAL, commission REAL,
            status TEXT DEFAULT 'Open', partner_id INTEGER, partner_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS blocked_numbers (
            phone TEXT PRIMARY KEY, reason TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        try: c.execute('ALTER TABLE bookings ADD COLUMN rider_lat REAL')
        except Exception: pass
        try: c.execute('ALTER TABLE bookings ADD COLUMN rider_lng REAL')
        except Exception: pass


def get_admin_pass():
    with get_db() as c:
        row = c.execute("SELECT v FROM settings WHERE k='admin_pass'").fetchone()
        return row['v'] if row else 'drbGenSan2026!'


def h(s):
    return s.replace('{L}', chr(60)).replace('{R}', chr(62))

BASE = h('''
{L}!DOCTYPE html{R}{L}html{R}{L}head{R}{L}meta charset="utf-8"{R}{L}meta name="viewport" content="width=device-width,initial-scale=1"{R}
{L}title{R}DRB EASY LIFE - General Santos City{L}/title{R}
{L}link rel="stylesheet" href="''' + 'https://unpkg' + '''.com/leaflet@1.9.4/dist/leaflet.css"/{R}
{L}script src="''' + 'https://unpkg' + '''.com/leaflet@1.9.4/dist/leaflet.js"{R}{L}/script{R}

{L}style{R}
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:#f3f4f6;color:#111827}
nav{background:linear-gradient(135deg,#065f46,#059669);color:#fff;padding:14px 20px;box-shadow:0 4px 12px rgba(0,0,0,.12)}
.nav-in{max-width:1100px;margin:auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:#fff}
.badge-logo{background:#F59E0B;color:#111827;font-weight:900;padding:6px 10px;border-radius:10px;font-size:1.1rem}
.nav-links a{color:#fff;text-decoration:none;font-weight:700;font-size:.86rem;background:rgba(255,255,255,.16);padding:7px 13px;border-radius:8px;margin-left:6px}
.wrap{max-width:1100px;margin:20px auto;padding:0 16px}
.grid{display:grid;grid-template-columns:1.15fr .85fr;gap:20px}@media(max-width:850px){.grid{grid-template-columns:1fr}}
.card{background:#fff;border-radius:16px;padding:20px;box-shadow:0 4px 15px rgba(0,0,0,.06);border-top:5px solid #059669;margin-bottom:18px}
.card-gold{border-top-color:#F59E0B}
.tabs{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:16px}
.tab-btn{padding:12px;border-radius:12px;border:2px solid #e5e7eb;background:#f9fafb;font-weight:800;cursor:pointer;font-size:.92rem}
.tab-btn.active{background:#ecfdf5;border-color:#059669;color:#065f46}
.svc-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:14px}
.svc-card{border:2px solid #e5e7eb;border-radius:12px;padding:10px 6px;text-align:center;cursor:pointer;background:#fff}
.svc-card.sel{border-color:#F59E0B;background:#fffbeb}
.svc-card b{display:block;font-size:.82rem;margin-top:4px}.svc-card small{color:#059669;font-weight:800;font-size:.75rem}
input,select{width:100%;padding:11px 12px;border:1.5px solid #d1d5db;border-radius:10px;font-size:.92rem;margin-bottom:10px}
input:focus,select:focus{outline:none;border-color:#059669}
#map{height:240px;border-radius:12px;border:2px solid #059669;margin-bottom:10px;z-index:1}
.fare-box{background:linear-gradient(135deg,#ecfdf5,#fef3c7);border:2px solid #059669;border-radius:14px;padding:14px;display:flex;justify-content:space-between;align-items:center;margin:12px 0}
.submit-em{width:100%;background:#059669;color:#fff;border:none;padding:14px;border-radius:12px;font-weight:800;font-size:1rem;cursor:pointer}
.submit-gd{width:100%;background:#F59E0B;color:#111827;border:none;padding:14px;border-radius:12px;font-weight:800;font-size:1rem;cursor:pointer}
.feed-item{border:1px solid #e5e7eb;border-left:5px solid #F59E0B;border-radius:12px;padding:12px;margin-bottom:10px;background:#fafafa}
.pill{display:inline-block;padding:3px 9px;border-radius:99px;font-size:.74rem;font-weight:800;background:#d1fae5;color:#065f46}
.alert{padding:12px 16px;border-radius:10px;margin-bottom:14px;font-weight:700;font-size:.9rem}
.alert-success{background:#d1fae5;color:#065f46}.alert-error{background:#fee2e2;color:#991b1b}
table{width:100%;border-collapse:collapse;font-size:.86rem}th,td{padding:10px 8px;border-bottom:1px solid #e5e7eb;text-align:left}
{L}/style{R}{L}/head{R}{L}body{R}
{L}nav{R}{L}div class="nav-in"{R}
{L}a href="/" class="brand"{R}{L}span class="badge-logo"{R}DRB{L}/span{R}{L}div{R}{L}strong style="font-size:1.15rem;letter-spacing:.5px"{R}DRB EASY LIFE{L}/strong{R}{L}div style="font-size:.75rem;color:#FDE68A"{R}General Santos City Delivery &amp; Aircon{L}/div{R}{L}/div{R}{L}/a{R}
{L}div class="nav-links"{R}
{% if request.path == '/' %}
{L}span style="font-size:.82rem;opacity:.9;font-weight:700"{R}General Santos City{L}/span{R}
{% elif request.path.startswith('/partner') %}
{L}a href="/partner"{R}Partner Dashboard{L}/a{R}
{% elif request.path.startswith('/admin') %}
{L}a href="/admin"{R}Admin Control{L}/a{R}{L}a href="/"{R}View Customer Site{L}/a{R}
{% endif %}
{L}/div{R}{L}/div{R}{L}/nav{R}
{L}div class="wrap"{R}
{% with ms = get_flashed_messages(with_categories=true) %}{% for cat,m in ms %}{L}div class="alert alert-{{ cat }}"{R}{{ m }}{L}/div{R}{% endfor %}{% endwith %}
{{ body|safe }}
{L}/div{R}
{% if request.path == '/' %}
{L}footer style="text-align:center;padding:24px 16px;color:#6b7280;font-size:.82rem"{R}
Gusto mo bang kumita bilang Rider o Aircon Technician sa GenSan?
{L}a href="/partner" style="color:#059669;font-weight:800;text-decoration:underline"{R}Apply as DRB Partner &rarr;{L}/a{R}
{L}/footer{R}
{% endif %}
{L}/body{R}{L}/html{R}
''')
CUST = h('''
{L}style{R}
.mx-box{background:#fff;border-radius:16px;padding:14px;box-shadow:0 4px 16px rgba(0,0,0,.07);margin-bottom:14px}
.mx-row{display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;background:#f9fafb;border:1.5px solid #e5e7eb;cursor:pointer;margin-bottom:8px;transition:.15s}
.mx-row:active{background:#ecfdf5;border-color:#059669}
.dot-r{width:14px;height:14px;border-radius:50%;border:4px solid #ef4444;flex-shrink:0}
.dot-b{width:14px;height:14px;border-radius:50%;border:4px solid #2563eb;flex-shrink:0}
.mx-lbl{font-size:.72rem;font-weight:800;color:#6b7280;text-transform:uppercase}
.mx-val{font-size:.95rem;font-weight:800;color:#111827;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:250px}
.svc-strip{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px;margin-bottom:12px;-webkit-overflow-scrolling:touch}
.svc-pill{min-width:112px;border:2px solid #e5e7eb;border-radius:14px;padding:10px 8px;text-align:center;cursor:pointer;background:#fff;flex-shrink:0;transition:.15s}
.svc-pill.sel{border-color:#F59E0B;background:#fffbeb;box-shadow:0 4px 10px rgba(245,158,11,.2)}
.mx-modal{display:none;position:fixed;inset:0;background:#fff;z-index:9999;flex-direction:column}
.mx-mtop{display:flex;align-items:center;gap:8px;padding:10px 12px;background:#065f46;color:#fff}
.mx-pin-wrap{position:relative;flex:1;min-height:240px}
#pickMap{width:100%;height:100%}
.center-pin{position:absolute;top:50%;left:50%;transform:translate(-50%,-100%);font-size:2.3rem;z-index:500;pointer-events:none;filter:drop-shadow(0 3px 4px rgba(0,0,0,.35))}
.mx-plist{max-height:145px;overflow-y:auto;border-top:1px solid #e5e7eb;background:#fff}
.mx-pitem{padding:10px 14px;border-bottom:1px solid #f3f4f6;font-size:.86rem;font-weight:700;cursor:pointer}
.mx-mbot{padding:12px 14px;background:#fff;border-top:1.5px solid #e5e7eb;box-shadow:0 -4px 14px rgba(0,0,0,.08)}
.bnav{position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid #e5e7eb;display:flex;justify-content:space-around;padding:8px 0;z-index:900}
.bnav button,.bnav a{background:none;border:none;font-size:.75rem;font-weight:800;color:#6b7280;text-decoration:none;display:flex;flex-direction:column;align-items:center;gap:2px;cursor:pointer}
.bnav .on{color:#059669}
body{padding-bottom:68px}
{L}/style{R}

{L}div id="tabHome"{R}
{L}div class="mx-box"{R}
{L}div class="mx-row" onclick="openPicker(1)"{R}
{L}div class="dot-r"{R}{L}/div{R}
{L}div style="flex:1;min-width:0"{R}{L}div class="mx-lbl"{R}Pickup Location (Pindutin){L}/div{R}{L}div class="mx-val" id="pTxt"{R}Piliin sa mapa o listahan...{L}/div{R}{L}/div{R}
{L}span style="color:#9ca3af;font-weight:900"{R}›{L}/span{R}
{L}/div{R}

{L}div class="mx-row" onclick="openPicker(2)" id="dropRow"{R}
{L}div class="dot-b"{R}{L}/div{R}
{L}div style="flex:1;min-width:0"{R}{L}div class="mx-lbl"{R}Drop-off Location (Pindutin){L}/div{R}{L}div class="mx-val" id="dTxt"{R}Saan ihahatid?{L}/div{R}{L}/div{R}
{L}span style="color:#9ca3af;font-weight:900"{R}›{L}/span{R}
{L}/div{R}

{L}input name="addon_note" placeholder="🏢 House #, Landmark, o Listahan ng Pabili..." style="margin:4px 0 0;background:#f9fafb"{R}
{L}/div{R}

{L}div class="mx-box"{R}
{L}div style="font-size:.78rem;font-weight:800;color:#6b7280;margin-bottom:8px"{R}PILIIN ANG SERVICE SA GENSAN:{L}/div{R}
{L}div class="svc-strip"{R}
{L}div class="svc-pill sel" onclick="pickSvc(this,'Delivery','Motor',45,10)"{R}{L}div style="font-size:1.5rem"{R}🛵{L}/div{R}{L}b{R}Motor{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}from P45{L}/div{R}{L}/div{R}
{L}div class="svc-pill" onclick="pickSvc(this,'Delivery','Tricycle',120,25)"{R}{L}div style="font-size:1.5rem"{R}🛺{L}/div{R}{L}b{R}Tricycle{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}from P120{L}/div{R}{L}/div{R}
{L}div class="svc-pill" onclick="pickSvc(this,'Delivery','Multicab Cargo',350,45)"{R}{L}div style="font-size:1.5rem"{R}🚚{L}/div{R}{L}b{R}Multicab{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}from P350{L}/div{R}{L}/div{R}
{L}div class="svc-pill" onclick="pickSvc(this,'Aircon','Window Aircon Cleaning',500,0)"{R}{L}div style="font-size:1.5rem"{R}❄️{L}/div{R}{L}b{R}Aircon Clean{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}P500 fixed{L}/div{R}{L}/div{R}
{L}div class="svc-pill" onclick="pickSvc(this,'Aircon','Split-Type Aircon Cleaning',1000,0)"{R}{L}div style="font-size:1.5rem"{R}🌬️{L}/div{R}{L}b{R}Split-Type{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}P1,000 fixed{L}/div{R}{L}/div{R}
{L}div class="svc-pill" onclick="pickSvc(this,'Aircon','Aircon Repair / Freon',800,0)"{R}{L}div style="font-size:1.5rem"{R}🔧{L}/div{R}{L}b{R}AC Repair{L}/b{R}{L}div style="font-size:.74rem;color:#059669;font-weight:800"{R}from P800{L}/div{R}{L}/div{R}
{L}/div{R}

{L}div id="delOpts" style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;font-size:.82rem"{R}
{L}label style="display:flex;align-items:center;gap:6px;font-weight:700;cursor:pointer"{R}{L}input type="checkbox" id="addOn" onchange="recalc()" style="width:auto;margin:0"{R}{L}span id="addLbl"{R}🛍️ Pabili (+P20){L}/span{R}{L}/label{R}
{L}div style="display:flex;align-items:center;gap:4px"{R}{L}b{R}KM:{L}/b{R}{L}input type="number" id="kmIn" value="2" min="1" step="0.5" oninput="recalc()" style="width:62px;padding:6px;margin:0;text-align:center"{R}{L}/div{R}
{L}/div{R}

{L}form method="POST" action="/book" onsubmit="return prepBook()"{R}
{L}input type="hidden" name="category" id="cat" value="Delivery"{R}
{L}input type="hidden" name="service_name" id="sn" value="Motor"{R}
{L}input type="hidden" name="pickup_address" id="pa"{R}
{L}input type="hidden" name="dropoff_address" id="da"{R}
{L}input type="hidden" name="distance_km" id="dk" value="2"{R}
{L}input type="hidden" name="total_price" id="tp" value="45"{R}
{L}input type="hidden" name="commission" id="cm" value="6.75"{R}

{L}div class="fare-box"{R}
{L}div{R}{L}div style="font-size:.72rem;font-weight:800;color:#065f46"{R}ESTIMATED FARE (CASH){L}/div{R}{L}small id="fDesc" style="color:#047857;font-weight:700"{R}Motor • 2 km{L}/small{R}{L}/div{R}
{L}div style="font-size:1.75rem;font-weight:900;color:#059669" id="dp"{R}P45.00{L}/div{R}
{L}/div{R}

{L}div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"{R}
{L}input name="customer_name" required placeholder="Pangalan mo"{R}
{L}input name="customer_phone" required type="tel" maxlength="11" pattern="09[0-9]{9}" placeholder="09XXXXXXXXX"{R}
{L}/div{R}
{L}button type="submit" class="submit-gd" id="subBtn"{R}✅ ORDER / BOOK NOW{L}/button{R}
{L}/form{R}{L}/div{R}{L}/div{R}
{L}div id="tabAct" style="display:none"{R}
{L}div class="mx-box"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px"{R}
{L}h3 style="margin:0;font-size:1.05rem"{R}📋 Live Bookings & Rider Tracker{L}/h3{R}
{L}span style="font-size:.72rem;color:#059669;font-weight:800"{R}● Auto-Updating{L}/span{R}
{L}/div{R}
{% for b in bookings %}
{L}div style="padding:12px 0;border-bottom:1px solid #f3f4f6"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center;gap:8px"{R}
{L}div{R}{L}b{R}{{ b.service_name }}{L}/b{R} {L}span class="badge b-{{ b.status }}"{R}{{ b.status }}{L}/span{R}{L}br{R}
{L}small style="color:#4b5563"{R}📍 {{ b.pickup_address }} {% if b.dropoff_address %}→ {{ b.dropoff_address }}{% endif %}{L}/small{R}{L}/div{R}
{L}div style="text-align:right"{R}
{L}b style="color:#059669;display:block"{R}P{{ "%.0f"|format(b.total_price) }}{L}/b{R}
{% if b.status == "Open" %}
{L}form method="POST" action="/cancel/{{ b.id }}" style="margin-top:4px" onsubmit="return confirm('I-cancel ang booking na ito?')"{R}
{L}button style="background:#fee2e2;color:#991b1b;border:1px solid #fca5a5;border-radius:6px;padding:2px 8px;font-size:.72rem;font-weight:800;cursor:pointer"{R}✕ Cancel{L}/button{R}
{L}/form{R}
{% endif %}
{L}/div{R}{L}/div{R}
{% if b.status == "Accepted" and b.partner_name %}
{L}div style="margin-top:8px;padding:8px 10px;background:#ecfdf5;border:1px solid #a7f3d0;border-radius:10px;display:flex;justify-content:space-between;align-items:center;gap:8px"{R}
{L}div style="font-size:.82rem"{R}{L}b style="color:#065f46"{R}🛵 Rider: {{ b.partner_name }}{L}/b{R}{L}br{R}{L}small style="color:#047857"{R}Papunta na sa pickup/dropoff mo!{L}/small{R}{L}/div{R}
{L}button type="button" onclick="trackRider({{ b.id }},'{{ b.partner_name }}')" style="background:#059669;color:#fff;border:none;border-radius:8px;padding:7px 10px;font-size:.78rem;font-weight:800;cursor:pointer;white-space:nowrap"{R}📍 Track Live{L}/button{R}
{L}/div{R}
{% endif %}
{L}/div{R}
{% else %}{L}p style="color:#6b7280;font-size:.88rem"{R}Wala pang booking ngayon.{L}/p{R}{% endfor %}
{L}/div{R}{L}/div{R}

{L}div id="trkModal" class="mx-modal"{R}
{L}div class="mx-mtop"{R}
{L}button type="button" onclick="closeTrk()" style="background:none;border:none;color:#fff;font-size:1.3rem;font-weight:900;cursor:pointer;padding:0 6px"{R}‹{L}/button{R}
{L}b id="trkTitle" style="font-size:.95rem"{R}🛵 Live Rider Location{L}/b{R}
{L}/div{R}
{L}div id="trkMap" style="flex:1;width:100%"{R}{L}/div{R}
{L}div class="mx-mbot"{R}
{L}div id="trkStat" style="font-size:.88rem;font-weight:800;color:#065f46;margin-bottom:8px"{R}Hinahanap ang live GPS ng rider...{L}/div{R}
{L}button type="button" onclick="closeTrk()" class="submit-gd" style="margin:0"{R}Isara ang Tracker{L}/button{R}
{L}/div{R}{L}/div{R}



{L}div id="mxModal" class="mx-modal"{R}
{L}div class="mx-mtop"{R}
{L}button type="button" onclick="closePicker()" style="background:none;border:none;color:#fff;font-size:1.3rem;font-weight:900;cursor:pointer;padding:0 6px"{R}‹{L}/button{R}
{L}input id="mxSrch" placeholder="Enter an address or landmark in GenSan..." oninput="filterMx()" onkeydown="if(event.key==='Enter'){event.preventDefault();geoSearch();}" style="margin:0;padding:9px 12px;font-size:.9rem"{R}
{L}button type="button" onclick="geoSearch()" style="background:#F59E0B;color:#111827;border:none;border-radius:8px;padding:8px 12px;font-weight:800;cursor:pointer"{R}Go{L}/button{R}
{L}/div{R}
{L}div class="mx-pin-wrap"{R}
{L}div id="pickMap"{R}{L}/div{R}
{L}div class="center-pin"{R}📍{L}/div{R}
{L}/div{R}
{L}div id="mxList" class="mx-plist"{R}{L}/div{R}
{L}div class="mx-mbot"{R}
{L}div style="font-size:.72rem;font-weight:800;color:#6b7280"{R}PINNED ADDRESS (I-drag ang mapa para itama):{L}/div{R}
{L}div id="mxAddr" style="font-size:.95rem;font-weight:900;color:#111827;margin:3px 0 10px"{R}General Santos City{L}/div{R}
{L}button type="button" onclick="confirmPin()" class="submit-gd" style="margin:0"{R}Done{L}/button{R}
{L}/div{R}{L}/div{R}

{L}div class="bnav"{R}
{L}button type="button" id="navH" class="on" onclick="swTab('H')"{R}{L}span style="font-size:1.2rem"{R}🏠{L}/span{R}Home{L}/button{R}
{L}button type="button" id="navA" onclick="swTab('A')"{R}{L}span style="font-size:1.2rem"{R}📋{L}/span{R}Activity{L}/button{R}
{L}a href="/partner"{R}{L}span style="font-size:1.2rem"{R}🛵{L}/span{R}Rider / Menu{L}/a{R}
{L}/div{R}

{L}script{R}
let curSlot=1,pLL=null,dLL=null,pName='',dName='',curCat='Delivery',curSvc='Motor',curBase=45,curRate=10;
let pMap=null,mvTmr=null;

const GENSAN=[
  {n:"Lagao Gym / Public Market",c:[6.1248,125.1882]},{n:"KCC Mall of GenSan",c:[6.1182,125.1818]},
  {n:"SM City General Santos",c:[6.1154,125.1783]},{n:"Robinsons Place GenSan",c:[6.1193,125.1862]},
  {n:"Gaisano Mall of GenSan",c:[6.1171,125.1774]},{n:"Veranza Mall GenSan",c:[6.1189,125.1825]},
  {n:"Oval Plaza / City Hall",c:[6.1128,125.1717]},{n:"Bulaong Terminal",c:[6.1144,125.1642]},
  {n:"GenSan Fish Port Complex",c:[6.0592,125.1503]},{n:"GenSan Airport (Tambler)",c:[6.0580,125.0961]},
  {n:"MSU General Santos (Fatima)",c:[6.0682,125.1264]},{n:"NDDU (Notre Dame of Dadiangas)",c:[6.1178,125.1712]},
  {n:"St. Elizabeth Hospital",c:[6.1195,125.1768]},{n:"GenSan Doctors Hospital",c:[6.1218,125.1762]},
  {n:"Socsargen County Hospital",c:[6.1258,125.1845]},{n:"GenSan District Hospital (Lagao)",c:[6.1295,125.1912]},
  {n:"Jollibee Highway / Pioneer",c:[6.1142,125.1718]},{n:"McDonald's Highway / Aparente",c:[6.1245,125.1812]},
  {n:"Brgy. Labangal",c:[6.1086,125.1528]},{n:"Brgy. Calumpang",c:[6.0858,125.1561]},
  {n:"Brgy. Lagao",c:[6.1264,125.1895]},{n:"Brgy. Fatima (Uhaw)",c:[6.0715,125.1186]},
  {n:"Brgy. San Isidro",c:[6.1436,125.1831]},{n:"Brgy. Apopong",c:[6.1362,125.1384]},
  {n:"Brgy. Bula",c:[6.1035,125.1852]},{n:"Brgy. City Heights",c:[6.1292,125.1731]},
  {n:"Brgy. Dadiangas North",c:[6.1205,125.1715]},{n:"Brgy. Dadiangas South",c:[6.1088,125.1722]},
  {n:"Brgy. Dadiangas East",c:[6.1145,125.1788]},{n:"Brgy. Dadiangas West",c:[6.1122,125.1655]},
  {n:"Brgy. Tambler",c:[6.0465,125.1342]},{n:"Brgy. Mabuhay",c:[6.1685,125.1692]},
  {n:"Brgy. Katangawan",c:[6.1552,125.2185]},{n:"Brgy. Tinagacan",c:[6.2185,125.2042]}
];
function swTab(t){
  tabHome.style.display=t==='H'?'block':'none';
  tabAct.style.display=t==='A'?'block':'none';
  navH.classList.toggle('on',t==='H');
  navA.classList.toggle('on',t==='A');
}
function openPicker(slot){
  curSlot=slot;
  mxModal.style.display='flex';
  mxSrch.value='';
  renderMx(GENSAN);
  let start=(slot===1&&pLL)?pLL:(slot===2&&dLL)?dLL:[6.1164,125.1716];
  if(!pMap){
    pMap=L.map('pickMap').setView(start,15);
    L.tileLayer('https://{s}.tile.openstreetmap' + '.org/{z}/{x}/{y}.png',{maxZoom:19}).addTo(pMap);
    pMap.on('moveend',()=>{
      clearTimeout(mvTmr);
      mvTmr=setTimeout(()=>{
        let ctr=pMap.getCenter();
        revPin(ctr.lat,ctr.lng);
      },350);
    });
  } else {
    setTimeout(()=>{pMap.invalidateSize();pMap.setView(start,15);},100);
  }
  revPin(start[0],start[1]);
}
function closePicker(){mxModal.style.display='none';}
function renderMx(arr){
  mxList.innerHTML='';
  arr.forEach(item=>{
    let d=document.createElement('div');
    d.className='mx-pitem';
    d.textContent='📍 '+item.n;
    d.onclick=()=>{mxAddr.innerText=item.n;pMap.setView(item.c,16);};
    mxList.appendChild(d);
  });
}
function filterMx(){
  let q=mxSrch.value.toLowerCase();
  renderMx(GENSAN.filter(x=>x.n.toLowerCase().includes(q)));
}
function geoSearch(){
  let q=mxSrch.value.trim();if(!q)return;
  let ql=q.toLowerCase();
  let hit=GENSAN.find(x=>x.n.toLowerCase().includes(ql));
  if(hit){
    pMap.setView(hit.c,16);
    mxAddr.innerText=hit.n;
    return;
  }
  mxAddr.innerText='Searching '+q+'...';
  fetch('https://nominatim.openstreetmap' + '.org/search?format=json&limit=1&viewbox=125.05,6.25,125.25,6.02&bounded=1&q='+encodeURIComponent(q+', General Santos'))
  .then(r=>r.json()).then(d=>{
    if(!d.length){alert('Hindi mahanap ang "'+q+'". Pumili sa listahan sa ibaba o i-drag ang mapa.');mxAddr.innerText=q+', GenSan';return;}
    let lat=parseFloat(d[0].lat),lng=parseFloat(d[0].lon);
    pMap.setView([lat,lng],16);
    mxAddr.innerText=d[0].display_name.split(',').slice(0,2).join(',');
  }).catch(()=>{mxAddr.innerText=q+', GenSan';});
}

function revPin(lat,lng){
  mxAddr.innerText=lat.toFixed(4)+', '+lng.toFixed(4)+' (Locating...)';
  fetch('https://nominatim.openstreetmap' + '.org/reverse?format=json&lat='+lat+'&lon='+lng)
  .then(r=>r.json()).then(d=>{
    let a=d.address||{};
    let st=a.road||a.amenity||a.shop||a.pedestrian||a.suburb||'';
    let br=a.village||a.suburb||a.quarter||a.town||'GenSan';
    mxAddr.innerText=st?(st+', '+br):(d.display_name?d.display_name.split(',').slice(0,2).join(','):br);
  }).catch(()=>{mxAddr.innerText=lat.toFixed(4)+', '+lng.toFixed(4);});
}
function confirmPin(){
  let ctr=pMap.getCenter();
  let txt=mxAddr.innerText;
  if(curSlot===1){pLL=[ctr.lat,ctr.lng];pName=txt;pTxt.innerText=txt;}
  else{dLL=[ctr.lat,ctr.lng];dName=txt;dTxt.innerText=txt;}
  if(pLL&&dLL){
    let km=Math.max(1,+(L.latLng(pLL).distanceTo(L.latLng(dLL))/1000*1.25).toFixed(1));
    kmIn.value=km;
  }
  recalc();
  closePicker();
}
function pickSvc(el,c,s,b,r){
  document.querySelectorAll('.svc-pill').forEach(x=>x.classList.remove('sel'));
  el.classList.add('sel');
  curCat=c;curSvc=s;curBase=b;curRate=r;
  cat.value=c;sn.value=s;
  dropRow.style.display=c==='Delivery'?'flex':'none';
  delOpts.style.display=c==='Delivery'?'flex':'none';
  addLbl.innerText=s==='Motor'?'🛍️ Pabili (+P20)':'💪 Helper (+P50)';
  recalc();
}
function recalc(){
  let km=parseFloat(kmIn.value)||2;
  let ex=curCat==='Delivery'?Math.max(0,km-2)*curRate:0;
  let ad=(curCat==='Delivery'&&addOn.checked)?(curSvc==='Motor'?20:50):0;
  let tot=curBase+ex+ad;
  dp.innerText='P'+tot.toFixed(2);
  fDesc.innerText=curCat==='Delivery'?(curSvc+' • '+km+' km'):curSvc;
  tp.value=tot;cm.value=(tot*0.15).toFixed(2);dk.value=curCat==='Delivery'?km:0;
}
function prepBook(){
  if(!pName){alert('Pindutin muna ang Pickup Location!');return false;}
  if(curCat==='Delivery'&&!dName){alert('Pindutin muna ang Drop-off Location!');return false;}
  pa.value=pName;da.value=curCat==='Delivery'?dName:'';
  subBtn.disabled=true;subBtn.innerText='⏳ Submitting...';
  return true;
}
let tMap=null,tMk=null,tInt=null;
function trackRider(bid,rname){
  trkModal.style.display='flex';
  trkTitle.innerText='🛵 Live Byahe: '+rname;
  if(!tMap){
    tMap=L.map('trkMap').setView([6.1164,125.1716],15);
    L.tileLayer('https://{s}.tile.openstreetmap' + '.org/{z}/{x}/{y}.png',{maxZoom:19}).addTo(tMap);
  } else { setTimeout(()=>tMap.invalidateSize(),100); }
  function poll(){
    fetch('/api/gps/'+bid).then(r=>r.json()).then(d=>{
      if(d.rider_lat&&d.rider_lng){
        let ll=[d.rider_lat,d.rider_lng];
        if(!tMk) tMk=L.marker(ll).addTo(tMap); else tMk.setLatLng(ll);
        tMap.setView(ll,16);
        trkStat.innerText='🟢 Live GPS Active ('+d.status+') • Updated just now';
      } else {
        trkStat.innerText='🟡 Naka-accept na si '+rname+' (Hinihintay ang GPS signal ng phone niya)';
      }
    });
  }
  poll(); clearInterval(tInt); tInt=setInterval(poll,4000);
}
function closeTrk(){trkModal.style.display='none';clearInterval(tInt);}
setInterval(()=>{if(tabAct.style.display==='block'&&trkModal.style.display!=='flex')location.reload();},10000);


{L}/script{R}
''')


PART = h('''
{% if not ap %}
{L}div class="grid"{R}
{L}div class="card"{R}
{L}h2 style="margin:0 0 6px;font-size:1.25rem"{R}🔐 Partner Login (Riders &amp; Techs){L}/h2{R}
{L}p style="margin:0 0 14px;color:#6b7280;font-size:.85rem"{R}Ilagay ang registered Mobile Number at 4-Digit PIN mo.{L}/p{R}
{L}form method="POST" action="/partner/login"{R}
{L}input name="phone" required placeholder="Mobile Number (09171234567)"{R}
{L}input type="password" name="pin" maxlength="4" pattern="[0-9]{4}" required placeholder="4-Digit PIN (hal. 1234)"{R}
{L}button class="submit-em"{R}🔓 Login to Partner Account{L}/button{R}
{L}/form{R}
{L}details style="margin-top:14px;font-size:.82rem;color:#6b7280"{R}
{L}summary style="cursor:pointer;font-weight:700;color:#059669"{R}Nakalimutan ang 4-Digit PIN? Request Reset sa Admin{L}/summary{R}
{L}form method="POST" action="/partner/req_reset" style="margin-top:8px;display:flex;gap:6px"{R}
{L}input name="phone" required placeholder="Registered Mobile # mo" style="margin:0"{R}
{L}button class="submit-gd" style="width:auto;padding:0 14px;font-size:.8rem"{R}Request Reset{L}/button{R}
{L}/form{R}
{L}/details{R}
{L}/div{R}

{L}div class="card card-gold"{R}
{L}h3 style="margin:0 0 6px;font-size:1.1rem"{R}📝 Free Partner Registration{L}/h3{R}
{L}p style="margin:0 0 12px;color:#6b7280;font-size:.82rem"{R}Gumawa ng sariling 4-Digit PIN. May libreng {L}strong{R}P100 starter load{L}/strong{R} pagka-approve ng Admin!{L}/p{R}
{L}form method="POST" action="/partner/reg"{R}
{L}input name="name" required placeholder="Buong Pangalan"{R}
{L}input name="phone" required placeholder="Mobile Number (09171234567)"{R}
{L}input type="password" name="pin" maxlength="4" pattern="[0-9]{4}" required placeholder="Gumawa ng 4-Digit PIN (Numbers lang)"{R}
{L}select name="service_type" style="font-weight:700"{R}
{L}option{R}Motor Rider{L}/option{R}{L}option{R}Tricycle Cargo{L}/option{R}{L}option{R}Multicab Cargo{L}/option{R}{L}option{R}Aircon Tech{L}/option{R}
{L}/select{R}
{L}input name="plate_or_skill" required placeholder="Plate # o Aircon Specialty"{R}
{L}button class="submit-gd"{R}✅ Register Nang Libre{L}/button{R}
{L}/form{R}{L}/div{R}{L}/div{R}
{% else %}
{L}div class="grid"{R}
{L}div{R}
{L}div class="card"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px"{R}
{L}h2 style="margin:0;font-size:1.15rem"{R}🛵 Partner Account{L}/h2{R}
{L}a href="/partner/out" style="background:#fee2e2;color:#991b1b;padding:6px 11px;border-radius:8px;text-decoration:none;font-weight:700;font-size:.78rem"{R}Logout{L}/a{R}
{L}/div{R}
{L}div style="padding:16px;border-radius:12px;background:linear-gradient(135deg,#059669,#047857);color:#fff"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center"{R}
{L}div{R}{L}strong style="font-size:1.05rem"{R}{{ ap.name }}{L}/strong{R}{L}div style="font-size:.8rem;opacity:.9"{R}{{ ap.service_type }} &bull; {{ ap.plate_or_skill }}{L}/div{R}{L}/div{R}
{L}span class="pill" style="background:{{ '#d1fae5' if ap.status=='Approved' else '#fef3c7' }};color:{{ '#065f46' if ap.status=='Approved' else '#92400e' }}"{R}{{ ap.status }}{L}/span{R}
{L}/div{R}
{L}div style="margin-top:14px;padding-top:12px;border-top:1px solid rgba(255,255,255,.2);display:flex;justify-content:space-between;align-items:center"{R}
{L}span style="font-size:.82rem;opacity:.9"{R}PREPAID LOAD WALLET{L}/span{R}
{L}span style="font-size:1.6rem;font-weight:900;color:#F59E0B"{R}P{{ '%.2f'|format(ap.wallet) }}{L}/span{R}
{L}/div{R}{L}/div{R}
{L}/div{R}

{L}div class="card card-gold"{R}
{L}h3 style="margin:0 0 10px;font-size:1.05rem"{R}📜 Transaction History ({{ history|length }} Completed){L}/h3{R}
{% for h_item in history %}
{L}div style="border-bottom:1px solid #e5e7eb;padding:8px 0;font-size:.82rem"{R}
{L}div style="display:flex;justify-content:space-between"{R}{L}strong{R}#{{ h_item.id }} &bull; {{ h_item.service_name }}{L}/strong{R}{L}span style="color:#059669;font-weight:800"{R}+P{{ '%.2f'|format(h_item.total_price - h_item.commission) }} Net{L}/span{R}{L}/div{R}
{L}div style="color:#4b5563"{R}Client: {{ h_item.customer_name }} | Fare: P{{ '%.2f'|format(h_item.total_price) }} (Comm: P{{ '%.2f'|format(h_item.commission) }}){L}/div{R}
{L}/div{R}
{% else %}{L}p style="color:#9ca3af;font-size:.85rem;margin:0"{R}Wala pang natapos na trabaho.{L}/p{R}{% endfor %}
{L}/div{R}
{L}/div{R}

{L}div class="card"{R}
{L}h2 style="margin:0 0 12px;font-size:1.2rem"{R}📢 GenSan Job Board{L}/h2{R}
{% if ap.status!='Approved' %}
{L}div style="background:#fffbeb;border:1.5px solid #F59E0B;padding:16px;border-radius:12px;color:#92400e;font-size:.9rem"{R}
Naka-{L}strong{R}Pending{L}/strong{R} pa ang account mo. Hintayin ang Admin approval (+P100 starter load) bago maka-accept ng bookings.
{L}/div{R}
{% else %}
{% for b in jobs %}
{L}div class="feed-item" style="border-left-width:5px"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"{R}
{L}strong style="font-size:1rem;color:#111827"{R}#{{ b.id }} &bull; {{ b.service_name }}{L}/strong{R}
{L}span class="pill"{R}Comm: P{{ '%.2f'|format(b.commission) }}{L}/span{R}
{L}/div{R}
{L}div style="font-size:.86rem;color:#374151;line-height:1.5"{R}
{L}div{R}👤 {L}strong{R}Client:{L}/strong{R} {{ b.customer_name }} ({{ b.customer_phone }}){L}/div{R}
{L}div{R}📍 {L}strong{R}Pickup:{L}/strong{R} {{ b.pickup_address }}{L}/div{R}
{% if b.category=='Delivery' %}{L}div{R}🏁 {L}strong{R}Drop-off:{L}/strong{R} {{ b.dropoff_address }} ({{ b.distance_km }}km){L}/div{R}{% endif %}
{% if b.addon_note and b.addon_note!='None' %}{L}div style="background:#fef3c7;padding:6px 10px;border-radius:8px;margin-top:5px;color:#92400e"{R}📝 {L}strong{R}Exact Details / Notes:{L}/strong{R} {{ b.addon_note }}{L}/div{R}{% endif %}
{L}/div{R}
{L}div style="display:flex;justify-content:space-between;align-items:center;margin-top:12px;padding-top:10px;border-top:1px solid #e5e7eb"{R}
{L}span style="font-size:1.15rem;font-weight:900;color:#059669"{R}Collect: P{{ '%.2f'|format(b.total_price) }}{L}/span{R}
{% if b.status=='Open' %}
{L}form method="POST" action="/partner/acc/{{ b.id }}" style="margin:0"{R}{L}button class="submit-em" style="padding:9px 18px;font-size:.88rem"{R}✅ Accept Job{L}/button{R}{L}/form{R}
{% elif b.status=='Accepted' and b.partner_id==ap.id %}
{L}div style="font-size:.78rem;color:#059669;font-weight:800;margin-bottom:6px" id="gpsSt{{ b.id }}"{R}📡 Live GPS Tracking Active{L}/div{R}
{L}script{R}
if(navigator.geolocation){
  navigator.geolocation.watchPosition(p=>{
    fetch('/api/gps/{{ b.id }}',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lat:p.coords.latitude,lng:p.coords.longitude})});
    document.getElementById('gpsSt{{ b.id }}').innerText='🟢 Live GPS Sent ('+p.coords.latitude.toFixed(4)+', '+p.coords.longitude.toFixed(4)+')';
  },()=>{document.getElementById('gpsSt{{ b.id }}').innerText='⚠️ I-allow ang Location/GPS sa browser para makita ka ng customer';},{enableHighAccuracy:true});
}
{L}/script{R}

{L}form method="POST" action="/partner/done/{{ b.id }}" style="margin:0"{R}{L}button class="submit-gd" style="padding:9px 18px;font-size:.88rem"{R}🎉 Mark Completed{L}/button{R}{L}/form{R}
{% endif %}
{L}/div{R}{L}/div{R}
{% else %}{L}p style="color:#9ca3af;text-align:center;padding:30px 0"{R}Walang available jobs sa ngayon.{L}/p{R}{% endfor %}
{L}script{R}
let lastCount = {{ jobs|length }};
function ringBell(){
  try {
    let ctx = new (window.AudioContext || window.webkitAudioContext)();
    [880, 1100, 880, 1320].forEach((f, i) => {
      let o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = f; o.connect(g); g.connect(ctx.destination);
      o.start(ctx.currentTime + i * 0.15); o.stop(ctx.currentTime + i * 0.15 + 0.14);
    });
  } catch(e){}
}
if (lastCount > 0) ringBell();
setInterval(() => { location.reload(); }, 10000);
{L}/script{R}
{% endif %}
{L}/div{R}{L}/div{R}
{% endif %}
''')

ADML = h('''
{L}div class="card" style="max-width:400px;margin:40px auto"{R}
{L}h2 style="margin:0 0 6px"{R}🔐 DRB Admin Login{L}/h2{R}
{L}p style="margin:0 0 14px;color:#6b7280;font-size:.85rem"{R}Ilagay ang secret password para pamahalaan ang partners at transactions.{L}/p{R}
{L}form method="POST"{R}
{L}input type="password" name="pw" placeholder="Enter Admin Password" required{R}
{L}button class="submit-em"{R}Login to Admin Panel{L}/button{R}
{L}/form{R}{L}/div{R}
''')
ADMD = h('''
{L}div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:18px"{R}
{L}div class="card" style="margin:0"{R}{L}div style="font-size:.75rem;font-weight:800;color:#6b7280"{R}TOTAL COMMISSION{L}/div{R}{L}div style="font-size:1.7rem;font-weight:900;color:#059669;margin-top:4px"{R}P{{ '%.2f'|format(tc) }}{L}/div{R}{L}/div{R}
{L}div class="card card-gold" style="margin:0"{R}{L}div style="font-size:.75rem;font-weight:800;color:#6b7280"{R}COMPLETED JOBS{L}/div{R}{L}div style="font-size:1.7rem;font-weight:900;margin-top:4px"{R}{{ cc }}{L}/div{R}{L}/div{R}
{L}div class="card" style="margin:0;display:flex;justify-content:space-between;align-items:center"{R}{L}div{R}{L}div style="font-size:.75rem;font-weight:800;color:#6b7280"{R}PARTNERS{L}/div{R}{L}div style="font-size:1.7rem;font-weight:900;color:#F59E0B;margin-top:4px"{R}{{ partners|length }}{L}/div{R}{L}/div{R}{L}a href="/admin/out" style="background:#fee2e2;color:#991b1b;padding:7px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:.8rem"{R}Logout{L}/a{R}{L}/div{R}
{L}/div{R}

{L}div class="card"{R}
{L}h2 style="margin:0 0 14px;font-size:1.2rem"{R}🛵 Partners Approval, PIN Reset &amp; Load Wallet{L}/h2{R}
{L}div style="overflow-x:auto"{R}
{L}table{R}
{L}tr style="background:#f9fafb"{R}{L}th{R}Partner{L}/th{R}{L}th{R}Role / Plate{L}/th{R}{L}th{R}Status / PIN{L}/th{R}{L}th{R}Load Wallet{L}/th{R}{L}th{R}Actions{L}/th{R}{L}/tr{R}
{% for p in partners %}
{L}tr{R}
{L}td{R}{L}strong{R}{{ p.name }}{L}/strong{R}{L}br{R}{L}small style="color:#6b7280"{R}{{ p.phone }}{L}/small{R}{L}/td{R}
{L}td{R}{{ p.service_type }}{L}br{R}{L}small style="color:#6b7280"{R}{{ p.plate_or_skill }}{L}/small{R}{L}/td{R}
{L}td{R}
{L}span class="pill" style="background:{{ '#d1fae5' if p.status=='Approved' else '#fef3c7' }};color:{{ '#065f46' if p.status=='Approved' else '#92400e' }}"{R}{{ p.status }}{L}/span{R}
{% if p.pin_reset == 1 %}{L}div style="margin-top:4px;font-size:.74rem;font-weight:800;color:#dc2626"{R}⚠️ PIN Reset Requested!{L}/div{R}{% endif %}
{L}/td{R}
{L}td style="font-weight:900;color:#059669;font-size:1rem"{R}P{{ '%.2f'|format(p.wallet) }}{L}/td{R}
{L}td{R}{L}div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"{R}
{% if p.status=='Pending' %}{L}form method="POST" action="/admin/app/{{ p.id }}" style="margin:0"{R}{L}button class="submit-em" style="padding:7px 11px;font-size:.76rem;width:auto"{R}✅ Approve (+P100){L}/button{R}{L}/form{R}{% endif %}
{% if p.pin_reset == 1 %}{L}form method="POST" action="/admin/reset_pin/{{ p.id }}" style="margin:0"{R}{L}button style="background:#fee2e2;color:#991b1b;border:1px solid #ef4444;padding:7px 11px;border-radius:8px;font-size:.76rem;font-weight:800;cursor:pointer"{R}🔑 Reset PIN (1234){L}/button{R}{L}/form{R}{% endif %}
{L}form method="POST" action="/admin/top/{{ p.id }}" style="margin:0;display:flex;gap:4px"{R}{L}input type="number" name="amt" value="100" min="10" step="10" style="width:70px;padding:6px 8px;margin:0;font-size:.82rem"{R}{L}button class="submit-gd" style="padding:7px 11px;font-size:.76rem;width:auto"{R}+ Load{L}/button{R}{L}/form{R}
{L}/div{R}{L}/td{R}{L}/tr{R}
{% else %}{L}tr{R}{L}td colspan="5" style="text-align:center;color:#9ca3af"{R}Wala pang registered partner.{L}/td{R}{L}/tr{R}{% endfor %}
{L}/table{R}{L}/div{R}{L}/div{R}

{L}div class="card card-gold"{R}
{L}h2 style="margin:0 0 14px;font-size:1.2rem"{R}📋 Transactions Monitor (With Partner Name &amp; Delete){L}/h2{R}
{L}div style="overflow-x:auto"{R}
{L}table{R}
{L}tr style="background:#f9fafb"{R}{L}th{R}ID / Service{L}/th{R}{L}th{R}Customer{L}/th{R}{L}th{R}Assigned Rider/Tech{L}/th{R}{L}th{R}Fare / Comm{L}/th{R}{L}th{R}Status &amp; Actions{L}/th{R}{L}/tr{R}
{% for b in bookings %}
{L}tr{R}
{L}td{R}{L}strong{R}#{{ b.id }}{L}/strong{R}{L}br{R}{{ b.service_name }}{L}/td{R}
{L}td{R}{L}strong{R}{{ b.customer_name }}{L}/strong{R}{L}br{R}{L}small style="color:#6b7280"{R}{{ b.customer_phone }}{L}/small{R}{L}/td{R}
{L}td{R}{L}strong style="color:#059669"{R}{{ b.partner_name or 'Wala pa (Open)' }}{L}/strong{R}{L}/td{R}
{L}td{R}{L}strong{R}P{{ '%.2f'|format(b.total_price) }}{L}/strong{R}{L}br{R}{L}small style="color:#6b7280"{R}Comm: P{{ '%.2f'|format(b.commission) }}{L}/small{R}{L}/td{R}
{L}td{R}
{L}span class="pill"{R}{{ b.status }}{L}/span{R}
{L}div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:6px"{R}
{% if b.status in ['Open', 'Accepted'] %}
{L}form method="POST" action="/admin/cancel/{{ b.id }}" style="margin:0"{R}{L}button style="background:#fef3c7;color:#92400e;border:1px solid #f59e0b;padding:4px 8px;border-radius:6px;font-size:.73rem;font-weight:700;cursor:pointer"{R}↩ Cancel &amp; Refund{L}/button{R}{L}/form{R}
{% endif %}
{L}form method="POST" action="/admin/del_tx/{{ b.id }}" style="margin:0" onsubmit="return confirm('Sigurado ka bang burahin ang transaction #{{ b.id }}?')"{R}{L}button style="background:#fee2e2;color:#991b1b;border:1px solid #ef4444;padding:4px 8px;border-radius:6px;font-size:.73rem;font-weight:700;cursor:pointer"{R}🗑️ Delete{L}/button{R}{L}/form{R}
{L}form method="POST" action="/admin/block" style="margin:0"{R}{L}input type="hidden" name="phone" value="{{ b.customer_phone }}"{R}{L}button style="background:#f3f4f6;color:#374151;border:1px solid #d1d5db;padding:4px 8px;border-radius:6px;font-size:.73rem;font-weight:700;cursor:pointer"{R}🚫 Block #{L}/button{R}{L}/form{R}
{L}/div{R}{L}/td{R}{L}/tr{R}
{% endfor %}
{L}/table{R}{L}/div{R}
{% if blocked %}
{L}div style="margin-top:14px;padding-top:12px;border-top:1px solid #e5e7eb;font-size:.82rem"{R}
{L}strong style="color:#991b1b"{R}🚫 Blocked Scammer Numbers:{L}/strong{R}
{% for bl in blocked %}
{L}form method="POST" action="/admin/unblock" style="display:inline-block;margin:4px 4px 0 0"{R}{L}input type="hidden" name="phone" value="{{ bl.phone }}"{R}{L}button style="background:#f3f4f6;border:1px solid #d1d5db;padding:3px 8px;border-radius:6px;font-size:.75rem;cursor:pointer"{R}{{ bl.phone }} (Unblock ✕){L}/button{R}{L}/form{R}
{% endfor %}
{L}/div{R}
{% endif %}
{L}/div{R}

{L}div class="card" style="max-width:460px"{R}
{L}h3 style="margin:0 0 8px;font-size:1.05rem"{R}🔑 Change Admin Password{L}/h3{R}
{L}form method="POST" action="/admin/chpass" style="display:flex;gap:8px"{R}
{L}input type="password" name="new_pw" required placeholder="New Admin Password (min 4 chars)" style="margin:0"{R}
{L}button class="submit-em" style="width:auto;padding:0 16px;font-size:.85rem"{R}Save Password{L}/button{R}
{L}/form{R}{L}/div{R}
''')

def pg(t, **k):
    return render_template_string(BASE, body=render_template_string(t, **k))

@app.route('/')
def idx():
    with get_db() as c:
        b = c.execute('SELECT * FROM bookings WHERE status!="Cancelled" ORDER BY id DESC LIMIT 15').fetchall()
    return pg(CUST, bookings=b)

@app.route('/book', methods=['POST'])
def bk():
    f = request.form
    ph = ''.join(ch for ch in f.get('customer_phone', '') if ch.isdigit())
    if len(ph) != 11 or not ph.startswith('09'):
        flash('Mali ang mobile number! Gamitin ang 11-digit format (hal. 09171234567).', 'error')
        return redirect('/')
    with get_db() as c:
        if c.execute('SELECT 1 FROM blocked_numbers WHERE phone=?', (ph,)).fetchone():
            flash('Blocked ang mobile number na ito dahil sa fake booking report.', 'error')
            return redirect('/')
        if list(c.execute("SELECT COUNT(*) FROM bookings WHERE customer_phone=? AND status='Open'", (ph,)).fetchone().values())[0] >= 2:

            flash('May 2 active bookings ka pa. Hintayin munang ma-accept bago mag-book ulit.', 'error')
            return redirect('/')
        c.execute('INSERT INTO bookings(customer_name,customer_phone,category,service_name,pickup_address,dropoff_address,distance_km,addon_note,total_price,commission) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (f['customer_name'], ph, f['category'], f['service_name'], f['pickup_address'], f.get('dropoff_address', ''), float(f.get('distance_km') or 0), f.get('addon_note', ''), float(f['total_price']), float(f['commission'])))
    flash('Booking submitted! Tatawagan ka ng rider/tech para i-confirm.', 'success')
    return redirect('/')
@app.route(f'/cancel/{chr(60)}int:bid{chr(62)}', methods=['POST'])
def cust_cancel(bid):
    with get_db() as c:
        b = c.execute('SELECT * FROM bookings WHERE id=?', (bid,)).fetchone()
        if b and b['status'] == 'Open':
            c.execute("UPDATE bookings SET status='Cancelled' WHERE id=?", (bid,))
            flash('Na-cancel na ang booking mo!', 'success')
        else:
            flash('Hindi na ma-cancel dahil may rider nang tumanggap o tapos na.', 'error')
    return redirect('/')
@app.route(f'/api/gps/{chr(60)}int:bid{chr(62)}', methods=['GET', 'POST'])
def api_gps(bid):
    from flask import jsonify
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        if data.get('lat') and data.get('lng'):
            with get_db() as c:
                c.execute('UPDATE bookings SET rider_lat=?, rider_lng=? WHERE id=?', (float(data['lat']), float(data['lng']), bid))
        return jsonify({'ok': True})
    with get_db() as c:
        b = c.execute('SELECT status, partner_name, rider_lat, rider_lng FROM bookings WHERE id=?', (bid,)).fetchone()
    return jsonify(dict(b)) if b else jsonify({})


@app.route('/partner')
def prt():
    pid = session.get('pid')
    with get_db() as c:
        ap = c.execute('SELECT * FROM partners WHERE id=?', (pid,)).fetchone() if pid else None
        jb = c.execute('SELECT * FROM bookings WHERE status="Open" OR (status="Accepted" AND partner_id=?) ORDER BY id DESC', (pid,)).fetchall() if ap else []
        hs = c.execute('SELECT * FROM bookings WHERE status="Completed" AND partner_id=? ORDER BY id DESC LIMIT 20', (pid,)).fetchall() if ap else []
    return pg(PART, ap=ap, jobs=jb, history=hs)

@app.route('/partner/login', methods=['POST'])
def plogin():
    ph = ''.join(ch for ch in request.form.get('phone', '') if ch.isdigit())
    pin = request.form.get('pin', '').strip()
    with get_db() as c:
        p = c.execute('SELECT * FROM partners WHERE phone=? AND pin=?', (ph, pin)).fetchone()
    if p:
        session['pid'] = p['id']
        flash(f'Welcome back, {p["name"]}!', 'success')
    else:
        flash('Mali ang Mobile Number o 4-Digit PIN!', 'error')
    return redirect('/partner')

@app.route('/partner/req_reset', methods=['POST'])
def preq_reset():
    ph = ''.join(ch for ch in request.form.get('phone', '') if ch.isdigit())
    with get_db() as c:
        p = c.execute('SELECT * FROM partners WHERE phone=?', (ph,)).fetchone()
        if p:
            c.execute('UPDATE partners SET pin_reset=1 WHERE id=?', (p['id'],))
            flash('Naipadala na sa Admin ang request mo para ma-reset ang PIN sa 1234!', 'success')
        else:
            flash('Hindi mahanap ang mobile number na iyan.', 'error')
    return redirect('/partner')

@app.route('/partner/out')
def pout():
    session.pop('pid', None)
    return redirect('/partner')

@app.route('/partner/reg', methods=['POST'])
def preg():
    f = request.form
    ph = ''.join(ch for ch in f.get('phone', '') if ch.isdigit())
    pin = f.get('pin', '').strip()
    if len(ph) != 11 or not ph.startswith('09'):
        flash('Gamitin ang 11-digit mobile number (hal. 09171234567).', 'error')
        return redirect('/partner')
    if len(pin) != 4 or not pin.isdigit():
        flash('Dapat 4 na numero ang PIN mo!', 'error')
        return redirect('/partner')
    try:
        with get_db() as c:
            nid = c.insert_id('INSERT INTO partners(name,phone,pin,service_type,plate_or_skill) VALUES(?,?,?,?,?)',
                              (f['name'], ph, pin, f['service_type'], f['plate_or_skill']))
        session['pid'] = nid
        flash('Registered! Hintayin ang Admin approval (+P100 starter load).', 'success')
    except Exception:
        flash('Naka-register na ang mobile number na ito. Mag-login gamit ang 4-Digit PIN mo.', 'error')
    return redirect('/partner')

L, R, U = chr(60), chr(62), chr(95)*2

@app.route(f'/partner/acc/{L}int:bid{R}', methods=['POST'])
def pacc(bid):
    pid = session.get('pid')
    if not pid:
        return redirect('/partner')
    with get_db() as c:
        p = c.execute('SELECT * FROM partners WHERE id=?', (pid,)).fetchone()
        b = c.execute('SELECT * FROM bookings WHERE id=?', (bid,)).fetchone()
        if not p or p['status'] != 'Approved':
            flash('Not approved yet.', 'error')
        elif p['wallet'] < b['commission']:
            flash('Insufficient wallet load!', 'error')
        elif b['status'] != 'Open':
            flash('Already taken.', 'error')
        else:
            c.execute('UPDATE partners SET wallet=wallet-? WHERE id=?', (b['commission'], pid))
            c.execute('UPDATE bookings SET status="Accepted",partner_id=?,partner_name=? WHERE id=?', (pid, p['name'], bid))
            flash('Job Accepted! PAALALA: Tawagan muna ang customer bago bumili o bumiyahe.', 'success')
    return redirect('/partner')

@app.route(f'/partner/done/{L}int:bid{R}', methods=['POST'])
def pdone(bid):
    pid = session.get('pid')
    if pid:
        with get_db() as c:
            c.execute('UPDATE bookings SET status="Completed" WHERE id=? AND partner_id=?', (bid, pid))
        flash('Job Completed! Naidagdag na sa Transaction History mo.', 'success')
    return redirect('/partner')

@app.route('/admin', methods=['GET', 'POST'])
def adm():
    if request.method == 'POST':
        if request.form.get('pw') == get_admin_pass():
            session['adm'] = True
            return redirect('/admin')
        flash('Wrong password!', 'error')
    if not session.get('adm'):
        return pg(ADML)
    with get_db() as c:
        ps = c.execute('SELECT * FROM partners ORDER BY id DESC').fetchall()
        bk_list = c.execute('SELECT * FROM bookings ORDER BY id DESC LIMIT 40').fetchall()
        bl_list = c.execute('SELECT * FROM blocked_numbers ORDER BY created_at DESC').fetchall()
        tc = list(c.execute("SELECT COALESCE(SUM(commission),0) FROM bookings WHERE status IN('Accepted','Completed')").fetchone().values())[0]
        cc = list(c.execute("SELECT COUNT(*) FROM bookings WHERE status='Completed'").fetchone().values())[0]

    return pg(ADMD, partners=ps, bookings=bk_list, blocked=bl_list, tc=tc, cc=cc)

@app.route('/admin/chpass', methods=['POST'])
def achpass():
    if session.get('adm'):
        npw = request.form.get('new_pw', '').strip()
        if len(npw) >= 4:
            with get_db() as c:
                c.execute("UPDATE settings SET v=? WHERE k='admin_pass'", (npw,))
            flash('Bagong Admin Password na-save na sa permanent database!', 'success')
        else:
            flash('Dapat at least 4 characters ang password.', 'error')
    return redirect('/admin')

@app.route(f'/admin/app/{L}int:pid{R}', methods=['POST'])
def aapp(pid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('UPDATE partners SET status="Approved",wallet=wallet+100 WHERE id=?', (pid,))
        flash('Partner Approved (+P100)!', 'success')
    return redirect('/admin')

@app.route(f'/admin/reset_pin/{L}int:pid{R}', methods=['POST'])
def areset_pin(pid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('UPDATE partners SET pin="1234",pin_reset=0 WHERE id=?', (pid,))
        flash('Partner PIN na-reset na sa 1234!', 'success')
    return redirect('/admin')

@app.route(f'/admin/top/{L}int:pid{R}', methods=['POST'])
def atop(pid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('UPDATE partners SET wallet=wallet+? WHERE id=?', (float(request.form['amt']), pid))
        flash('Wallet Top-up Added!', 'success')
    return redirect('/admin')

@app.route(f'/admin/cancel/{L}int:bid{R}', methods=['POST'])
def acancel(bid):
    if session.get('adm'):
        with get_db() as c:
            b = c.execute('SELECT * FROM bookings WHERE id=?', (bid,)).fetchone()
            if b and b['status'] == 'Accepted' and b['partner_id']:
                c.execute('UPDATE partners SET wallet=wallet+? WHERE id=?', (b['commission'], b['partner_id']))
            c.execute('UPDATE bookings SET status="Cancelled" WHERE id=?', (bid,))
        flash('Booking Cancelled & Rider Commission Refunded!', 'success')
    return redirect('/admin')

@app.route(f'/admin/del_tx/{L}int:bid{R}', methods=['POST'])
def adel_tx(bid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('DELETE FROM bookings WHERE id=?', (bid,))
        flash(f'Transaction #{bid} permanently deleted!', 'success')
    return redirect('/admin')

@app.route('/admin/block', methods=['POST'])
def ablock():
    if session.get('adm'):
        ph = request.form['phone']
        with get_db() as c:
            c.execute('INSERT OR IGNORE INTO blocked_numbers(phone,reason) VALUES(?,?)', (ph, 'Fake booking'))
        flash(f'Blocked number {ph}!', 'success')
    return redirect('/admin')

@app.route('/admin/unblock', methods=['POST'])
def aunblock():
    if session.get('adm'):
        with get_db() as c:
            c.execute('DELETE FROM blocked_numbers WHERE phone=?', (request.form['phone'],))
        flash('Number unblocked!', 'success')
    return redirect('/admin')

@app.route('/admin/out')
def aout():
    session.pop('adm', None)
    return redirect('/admin')

init_db()
if globals()[f'{U}name{U}'] == f'{U}main{U}':
    print('DRB EASY LIFE RUNNING AT http://127.0.0.1:8080')
    app.run(debug=True, host='0.0.0.0', port=8080)
