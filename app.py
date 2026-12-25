import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'drb_easylife_gensan_2026'
DB_NAME = 'drb_easylife.db'

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS partners (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, service_type TEXT, plate_or_skill TEXT, wallet REAL DEFAULT 0.0, status TEXT DEFAULT "Pending")')
        conn.execute('CREATE TABLE IF NOT EXISTS bookings (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, customer_phone TEXT, category TEXT, service_name TEXT, pickup_address TEXT, dropoff_address TEXT, distance_km REAL DEFAULT 0, addon_note TEXT, total_price REAL, commission REAL, status TEXT DEFAULT "Open", partner_id INTEGER, partner_name TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')

def h(s):
    return s.replace('{L}', chr(60)).replace('{R}', chr(62))

BASE = h('''
{L}!DOCTYPE html{R}{L}html{R}{L}head{R}{L}meta charset="UTF-8"{R}{L}meta name="viewport" content="width=device-width,initial-scale=1"{R}
{L}title{R}DRB EASY LIFE GenSan{L}/title{R}
{L}link rel="stylesheet" href="https://unpkg.com''' + '''/leaflet@1.9.4/dist/leaflet.css"{R}
{L}script src="https://unpkg.com''' + '''/leaflet@1.9.4/dist/leaflet.js"{R}{L}/script{R}

{L}style{R}
*{box-sizing:border-box;font-family:'Segoe UI',system-ui,sans-serif}
body{margin:0;background:#f3f4f6;color:#1f2937}
nav{background:linear-gradient(135deg,#059669,#047857);color:#fff;padding:14px 20px;box-shadow:0 4px 12px rgba(0,0,0,.12);position:sticky;top:0;z-index:999}
.nav-in{max-width:1050px;margin:auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
.brand{color:#fff;text-decoration:none;font-weight:800;font-size:1.25rem;display:flex;align-items:center;gap:8px}
.badge-drb{background:#F59E0B;color:#111827;padding:4px 10px;border-radius:8px;font-weight:900}
.nav-links a{color:#fff;text-decoration:none;font-weight:700;font-size:.88rem;padding:8px 14px;border-radius:8px;background:rgba(255,255,255,.15);margin-left:6px;display:inline-block}
.nav-links a:hover{background:#F59E0B;color:#111827}
.wrap{max-width:1050px;margin:22px auto;padding:0 16px}
.grid{display:grid;grid-template-columns:1.35fr 1fr;gap:20px}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:#fff;border-radius:16px;padding:22px;box-shadow:0 4px 15px rgba(0,0,0,.06);border-top:5px solid #059669;margin-bottom:16px}
.card-gold{border-top-color:#F59E0B}
.tabs{display:flex;gap:8px;background:#f3f4f6;padding:6px;border-radius:12px;margin-bottom:18px}
.tabs button{flex:1;padding:11px;border:none;border-radius:9px;font-weight:800;cursor:pointer;font-size:.92rem;transition:.2s}
.btn-em{background:#059669!important;color:#fff!important;box-shadow:0 3px 8px rgba(5,150,105,.3)}
.btn-gd{background:#F59E0B!important;color:#111827!important;box-shadow:0 3px 8px rgba(245,158,11,.3)}
.btn-gray{background:transparent!important;color:#4b5563!important}
input,select{width:100%;padding:11px 12px;border:1.5px solid #d1d5db;border-radius:10px;font-size:.92rem;margin-bottom:10px;outline:none}
input:focus,select:focus{border-color:#059669}
input[type=checkbox]{width:auto;margin:0}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.fare-box{background:#fffbeb;border:2px solid #F59E0B;border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center;margin:12px 0}
.fare-num{font-size:1.7rem;font-weight:900;color:#059669}
.submit-em{width:100%;padding:14px;background:#059669;color:#fff;border:none;border-radius:11px;font-weight:800;font-size:1rem;cursor:pointer}
.submit-em:hover{background:#047857}
.submit-gd{width:100%;padding:14px;background:#F59E0B;color:#111827;border:none;border-radius:11px;font-weight:800;font-size:1rem;cursor:pointer}
.hidden{display:none!important}
.feed-item{background:#f9fafb;border:1px solid #e5e7eb;border-left:4px solid #059669;border-radius:10px;padding:12px;margin-bottom:10px;font-size:.86rem}
.pill{background:#fef3c7;color:#92400e;padding:2px 8px;border-radius:99px;font-size:.72rem;font-weight:800;text-transform:uppercase}
.flash{padding:12px 16px;border-radius:10px;margin-bottom:16px;font-weight:700;background:#d1fae5;color:#065f46;border:1px solid #059669}
.flash-err{background:#fee2e2;color:#991b1b;border-color:#dc2626}
table{width:100%;border-collapse:collapse;font-size:.88rem}
th,td{padding:10px;border-bottom:1px solid #e5e7eb;text-align:left}
#map{height:240px;width:100%;border-radius:12px;border:2px solid #d1d5db;margin-bottom:6px;z-index:1}
{L}/style{R}
{L}/head{R}{L}body{R}
{L}nav{R}{L}div class="nav-in"{R}
{L}a href="/" class="brand"{R}{L}span class="badge-drb"{R}DRB{L}/span{R} EASY LIFE {L}small style="font-weight:400;opacity:.85;font-size:.8rem"{R}| General Santos City{L}/small{R}{L}/a{R}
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
{% with msgs = get_flashed_messages(with_categories=true) %}{% for c, m in msgs %}
{L}div class="flash {{ 'flash-err' if c=='error' else '' }}"{R}{{ m }}{L}/div{R}
{% endfor %}{% endwith %}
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
{L}div class="grid"{R}
{L}div class="card"{R}
{L}h1 style="margin:0 0 4px;font-size:1.5rem"{R}DRB EASY LIFE GenSan{L}/h1{R}
{L}p style="margin:0 0 16px;color:#6b7280;font-size:.88rem"{R}All-in-One Delivery, Cargo & Aircon Services{L}/p{R}
{L}div class="tabs"{R}
{L}button type="button" id="b1" onclick="tab('d')" class="btn-em"{R}🛵 Delivery & Cargo{L}/button{R}
{L}button type="button" id="b2" onclick="tab('a')" class="btn-gray"{R}❄️ Aircon Services{L}/button{R}
{L}/div{R}
{L}form id="fd" method="POST" action="/book"{R}
{L}input type="hidden" name="category" value="Delivery"{R}
{L}input type="hidden" name="total_price" id="dp" value="45"{R}
{L}input type="hidden" name="commission" id="dc" value="6.75"{R}
{L}select name="service_name" id="vt" onchange="calcD()" style="font-weight:700"{R}
{L}option value="Motor (Pabili / Express)"{R}🏍️ Motor (Pabili/Express) - P45 base (2km) + P10/km{L}/option{R}
{L}option value="Tricycle Cargo"{R}🛺 Tricycle Cargo - P90 base (2km) + P15/km{L}/option{R}
{L}option value="Multicab Cargo"{R}🚛 Multicab Cargo (Lipat-Bahay) - P350 base (3km) + P25/km{L}/option{R}
{L}/select{R}
{L}div id="map"{R}{L}/div{R}
{L}p style="font-size:.75rem;color:#6b7280;margin:0 0 10px"{R}📍 Click GenSan map: 1st click Pickup, 2nd click Drop-off{L}/p{R}
{L}div class="row2"{R}
{L}input name="pickup_address" id="pi" required placeholder="Pickup Exact Street / Brgy"{R}
{L}input name="dropoff_address" id="di" required placeholder="Drop-off Exact Street / Brgy"{R}
{L}/div{R}
{L}input name="addon_note" id="notes_box" placeholder="Exact Details: House #, Kulay ng Gate, Landmark, o Listahan ng Pabili"{R}

{L}div class="row2" style="align-items:center"{R}
{L}div{R}{L}small style="font-size:.72rem;color:#6b7280;font-weight:700"{R}Auto Distance (km){L}/small{R}{L}input type="number" step="0.1" min="1" name="distance_km" id="km" value="2" readonly style="font-weight:800;background:#f3f4f6;color:#059669"{R}{L}/div{R}

{L}label style="font-weight:700;font-size:.9rem;display:flex;align-items:center;gap:8px;margin-bottom:10px"{R}{L}input type="checkbox" id="ad" onchange="calcD()"{R}{L}span id="al"{R}+ Pabili (+P20){L}/span{R}{L}/label{R}

{L}/div{R}
{L}div class="row2"{R}
{L}input name="customer_name" required placeholder="Pangalan mo"{R}
{L}input name="customer_phone" required placeholder="09XX XXX XXXX"{R}
{L}/div{R}
{L}div class="fare-box"{R}
{L}span style="font-weight:800;color:#92400e;font-size:.85rem"{R}ESTIMATED TOTAL FARE{L}/span{R}
{L}span id="dd" class="fare-num"{R}P45.00{L}/span{R}
{L}/div{R}
{L}button class="submit-em"{R}✅ Book Delivery Now{L}/button{R}
{L}/form{R}
{L}form id="fa" method="POST" action="/book" class="hidden"{R}
{L}input type="hidden" name="category" value="Aircon"{R}
{L}input type="hidden" name="dropoff_address" value="GenSan Home Service"{R}
{L}input type="hidden" name="distance_km" value="0"{R}
{L}input type="hidden" name="addon_note" value="Tech Visit"{R}
{L}input type="hidden" name="total_price" id="ap" value="500"{R}
{L}input type="hidden" name="commission" id="ac" value="75"{R}
{L}select name="service_name" id="as" onchange="calcA()" style="font-weight:700"{R}
{L}option value="Window-Type Cleaning" data-p="500"{R}❄️ Window-Type Cleaning - P500{L}/option{R}
{L}option value="Split-Type Cleaning" data-p="1000"{R}❄️ Split-Type Cleaning - P1,000{L}/option{R}
{L}option value="Repair Diagnostics" data-p="350"{R}🔧 Repair Diagnostics - P350{L}/option{R}
{L}/select{R}
{L}input name="pickup_address" required placeholder="Complete Address sa GenSan (e.g. Brgy. Fatima / Lagao)"{R}
{L}div class="row2"{R}
{L}input name="customer_name" required placeholder="Pangalan mo"{R}
{L}input name="customer_phone" required placeholder="09XX XXX XXXX"{R}
{L}/div{R}
{L}div class="fare-box"{R}
{L}span style="font-weight:800;color:#92400e;font-size:.85rem"{R}SERVICE RATE{L}/span{R}
{L}span id="adp" class="fare-num"{R}P500.00{L}/span{R}
{L}/div{R}
{L}button class="submit-gd"{R}❄️ Book Aircon Tech Now{L}/button{R}
{L}/form{R}{L}/div{R}
{L}div class="card card-gold"{R}
{L}h2 style="margin:0 0 12px;font-size:1.15rem"{R}📡 Live Bookings Feed{L}/h2{R}
{L}div style="max-height:520px;overflow-y:auto"{R}
{% for b in bookings %}
{L}div class="feed-item"{R}
{L}div style="display:flex;justify-content:space-between;font-weight:800;margin-bottom:4px"{R}{L}span class="pill"{R}{{ b.status }}{L}/span{R}{L}span style="color:#059669;font-size:.95rem"{R}P{{ '%.2f'|format(b.total_price) }}{L}/span{R}{L}/div{R}
{L}div style="font-weight:700;font-size:.92rem"{R}{{ b.service_name }}{L}/div{R}
{L}div style="color:#4b5563;margin-top:3px"{R}📍 From: {{ b.pickup_address }}{L}/div{R}
{% if b.category=='Delivery' %}{L}div style="color:#4b5563"{R}🏁 To: {{ b.dropoff_address }} ({{ b.distance_km }}km){L}/div{R}{% endif %}
{L}div style="color:#9ca3af;font-size:.75rem;margin-top:5px"{R}Client: {{ b.customer_name }} | Partner: {{ b.partner_name or 'Waiting...' }}{L}/div{R}
{L}/div{R}
{% else %}{L}p style="color:#9ca3af;text-align:center;padding:30px 0"{R}Wala pang booking ngayon.{L}/p{R}{% endfor %}
{L}/div{R}{L}/div{R}{L}/div{R}
{L}script{R}
function tab(t){
    document.getElementById('fd').classList.toggle('hidden',t!='d');
    document.getElementById('fa').classList.toggle('hidden',t!='a');
    document.getElementById('b1').className=t=='d'?'btn-em':'btn-gray';
    document.getElementById('b2').className=t=='a'?'btn-gd':'btn-gray';
    if(t=='d' && typeof map!=='undefined')setTimeout(()=>map.invalidateSize(),200);
}
function calcD(){
    let v=document.getElementById('vt').value,km=parseFloat(document.getElementById('km').value)||0,c=document.getElementById('ad').checked,b=45,bk=2,pk=10,ap=20,cr=0.15,at='+ Pabili (+P20)';
    if(v.includes('Tricycle')){b=90;bk=2;pk=15;ap=50;cr=0.15;at='+ Helper (+P50)';}
    else if(v.includes('Multicab')){b=350;bk=3;pk=25;ap=150;cr=0.10;at='+ Helper (+P150)';}
    document.getElementById('al').innerText=at;
    let tot=b+(Math.max(0,km-bk)*pk)+(c?ap:0);
    let nb=document.getElementById('notes_box');if(c&&!nb.value.includes(at))nb.value=at+(nb.value?' | '+nb.value:'');

    document.getElementById('dp').value=tot.toFixed(2);
    document.getElementById('dc').value=(tot*cr).toFixed(2);
    document.getElementById('dd').innerText='P'+tot.toFixed(2);
}
function calcA(){
    let s=document.getElementById('as'),p=parseFloat(s.options[s.selectedIndex].getAttribute('data-p'));
    document.getElementById('ap').value=p.toFixed(2);
    document.getElementById('ac').value=(p*0.15).toFixed(2);
    document.getElementById('adp').innerText='P'+p.toFixed(2);
}
if(typeof L!=='undefined'){
    const map=L.map('map').setView([6.1164,125.1716],13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
    let mk=[];
    async function getPlace(lat, lng, id) {
    let el = document.getElementById(id);
    el.value = "Hinahanap ang exact address...";
    try {
        let url = "https://nominatim.openstreetmap" + ".org/reverse?format=json&lat=" + lat + "&lon=" + lng;
        let r = await fetch(url);
        let d = await r.json();
        el.value = d.display_name ? d.display_name.split(',').slice(0, 3).join(', ') : "GenSan (" + lat.toFixed(4) + "," + lng.toFixed(4) + ")";
    } catch (e) {
        el.value = "GenSan (" + lat.toFixed(4) + "," + lng.toFixed(4) + ")";
    }
}

map.on('click', e => {
    if (mk.length >= 2) { mk.forEach(m => map.removeLayer(m)); mk = []; }
    mk.push(L.marker(e.latlng).addTo(map));
    if (mk.length == 1) getPlace(e.latlng.lat, e.latlng.lng, 'pi');
    if (mk.length == 2) {
        getPlace(e.latlng.lat, e.latlng.lng, 'di');
        document.getElementById('km').value = Math.max(1, (mk[0].getLatLng().distanceTo(mk[1].getLatLng()) / 1000 * 1.25)).toFixed(1);
        calcD();
    }
});

}
{L}/script{R}
''')


PART = h('''
{L}div class="grid"{R}
{L}div{R}
{L}div class="card"{R}
{L}h2 style="margin:0 0 6px;font-size:1.25rem"{R}🛵 Partner Portal{L}/h2{R}
{L}p style="margin:0 0 14px;color:#6b7280;font-size:.85rem"{R}Piliin ang account mo para makita ang Load Wallet at Job Board.{L}/p{R}
{L}form method="GET" action="/partner" style="display:flex;gap:8px"{R}
{L}select name="pid" style="margin:0;font-weight:700"{R}
{L}option value=""{R}-- Select Partner Account --{L}/option{R}
{% for p in partners %}{L}option value="{{ p.id }}" {{ 'selected' if ap and ap.id==p.id else '' }}{R}{{ p.name }} ({{ p.service_type }} - {{ p.status }}){L}/option{R}{% endfor %}
{L}/select{R}
{L}button class="submit-em" style="width:auto;padding:0 18px"{R}Open{L}/button{R}
{L}/form{R}
{% if ap %}
{L}div style="margin-top:16px;padding:16px;border-radius:12px;background:linear-gradient(135deg,#059669,#047857);color:#fff"{R}
{L}div style="display:flex;justify-content:space-between;align-items:center"{R}
{L}div{R}{L}strong style="font-size:1.05rem"{R}{{ ap.name }}{L}/strong{R}{L}div style="font-size:.8rem;opacity:.9"{R}{{ ap.service_type }} &bull; {{ ap.plate_or_skill }}{L}/div{R}{L}/div{R}
{L}span class="pill" style="background:{{ '#d1fae5' if ap.status=='Approved' else '#fef3c7' }};color:{{ '#065f46' if ap.status=='Approved' else '#92400e' }}"{R}{{ ap.status }}{L}/span{R}
{L}/div{R}
{L}div style="margin-top:14px;padding-top:12px;border-top:1px solid rgba(255,255,255,.2);display:flex;justify-content:space-between;align-items:center"{R}
{L}span style="font-size:.82rem;opacity:.9"{R}PREPAID LOAD WALLET{L}/span{R}
{L}span style="font-size:1.6rem;font-weight:900;color:#F59E0B"{R}P{{ '%.2f'|format(ap.wallet) }}{L}/span{R}
{L}/div{R}{L}/div{R}
{% endif %}
{L}/div{R}

{L}div class="card card-gold"{R}
{L}h3 style="margin:0 0 6px;font-size:1.1rem"{R}📝 Free Partner Registration{L}/h3{R}
{L}p style="margin:0 0 12px;color:#6b7280;font-size:.82rem"{R}May libreng {L}strong{R}P100 starter load{L}/strong{R} pagka-approve ng Admin!{L}/p{R}
{L}form method="POST" action="/partner/reg"{R}
{L}input name="name" required placeholder="Buong Pangalan"{R}
{L}input name="phone" required placeholder="Mobile Number (09XX...)"{R}
{L}select name="service_type" style="font-weight:700"{R}
{L}option{R}Motor Rider{L}/option{R}{L}option{R}Tricycle Cargo{L}/option{R}{L}option{R}Multicab Cargo{L}/option{R}{L}option{R}Aircon Tech{L}/option{R}
{L}/select{R}
{L}input name="plate_or_skill" required placeholder="Plate # o Aircon Specialty"{R}
{L}button class="submit-gd"{R}✅ Register Nang Libre{L}/button{R}
{L}/form{R}{L}/div{R}{L}/div{R}

{L}div class="card"{R}
{L}h2 style="margin:0 0 12px;font-size:1.2rem"{R}📢 GenSan Job Board{L}/h2{R}
{% if not ap or ap.status!='Approved' %}
{L}div style="background:#fffbeb;border:1.5px solid #F59E0B;padding:16px;border-radius:12px;color:#92400e;font-size:.9rem"{R}
Piliin muna ang {L}strong{R}Approved{L}/strong{R} Partner account sa kaliwa para maka-Accept ng trabaho.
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
{L}form method="POST" action="/partner/acc/{{ b.id }}" style="margin:0"{R}{L}input type="hidden" name="pid" value="{{ ap.id }}"{R}{L}button class="submit-em" style="padding:9px 18px;font-size:.88rem"{R}✅ Accept Job{L}/button{R}{L}/form{R}
{% elif b.status=='Accepted' and b.partner_id==ap.id %}
{L}form method="POST" action="/partner/done/{{ b.id }}" style="margin:0"{R}{L}input type="hidden" name="pid" value="{{ ap.id }}"{R}{L}button class="submit-gd" style="padding:9px 18px;font-size:.88rem"{R}🎉 Mark Completed{L}/button{R}{L}/form{R}
{% endif %}
{L}/div{R}{L}/div{R}
{% else %}{L}p style="color:#9ca3af;text-align:center;padding:30px 0"{R}Walang available jobs sa ngayon.{L}/p{R}{% endfor %}
{% endif %}
{L}/div{R}{L}/div{R}
{% if ap and ap.status=='Approved' %}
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
''')


ADML = h('''
{L}div class="card" style="max-width:400px;margin:40px auto"{R}
{L}h2 style="margin:0 0 6px"{R}🔐 DRB Admin Login{L}/h2{R}
{L}p style="margin:0 0 14px;color:#6b7280;font-size:.85rem"{R}Ilagay ang password para pamahalaan ang partners at commissions.{L}/p{R}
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
{L}h2 style="margin:0 0 14px;font-size:1.2rem"{R}🛵 Partners Approval & Load Wallet Top-up{L}/h2{R}
{L}div style="overflow-x:auto"{R}
{L}table{R}
{L}tr style="background:#f9fafb"{R}{L}th{R}Partner{L}/th{R}{L}th{R}Role / Plate{L}/th{R}{L}th{R}Status{L}/th{R}{L}th{R}Load Wallet{L}/th{R}{L}th{R}Actions{L}/th{R}{L}/tr{R}
{% for p in partners %}
{L}tr{R}
{L}td{R}{L}strong{R}{{ p.name }}{L}/strong{R}{L}br{R}{L}small style="color:#6b7280"{R}{{ p.phone }}{L}/small{R}{L}/td{R}
{L}td{R}{{ p.service_type }}{L}br{R}{L}small style="color:#6b7280"{R}{{ p.plate_or_skill }}{L}/small{R}{L}/td{R}
{L}td{R}{L}span class="pill" style="background:{{ '#d1fae5' if p.status=='Approved' else '#fef3c7' }};color:{{ '#065f46' if p.status=='Approved' else '#92400e' }}"{R}{{ p.status }}{L}/span{R}{L}/td{R}
{L}td style="font-weight:900;color:#059669;font-size:1rem"{R}P{{ '%.2f'|format(p.wallet) }}{L}/td{R}
{L}td{R}{L}div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"{R}
{% if p.status=='Pending' %}{L}form method="POST" action="/admin/app/{{ p.id }}" style="margin:0"{R}{L}button class="submit-em" style="padding:7px 12px;font-size:.78rem;width:auto"{R}✅ Approve (+P100){L}/button{R}{L}/form{R}{% endif %}
{L}form method="POST" action="/admin/top/{{ p.id }}" style="margin:0;display:flex;gap:4px"{R}{L}input type="number" name="amt" value="100" min="10" step="10" style="width:75px;padding:6px 8px;margin:0;font-size:.82rem"{R}{L}button class="submit-gd" style="padding:7px 12px;font-size:.78rem;width:auto"{R}+ Load{L}/button{R}{L}/form{R}
{L}/div{R}{L}/td{R}{L}/tr{R}
{% else %}{L}tr{R}{L}td colspan="5" style="text-align:center;color:#9ca3af"{R}Wala pang registered partner.{L}/td{R}{L}/tr{R}{% endfor %}
{L}/table{R}{L}/div{R}{L}/div{R}
''')

def pg(t, **k):
    return render_template_string(BASE, body=render_template_string(t, **k))

@app.route('/')
def idx():
    with get_db() as c:
        b = c.execute('SELECT * FROM bookings ORDER BY id DESC LIMIT 15').fetchall()
    return pg(CUST, bookings=b)

@app.route('/book', methods=['POST'])
def bk():
    f = request.form
    with get_db() as c:
        c.execute('INSERT INTO bookings(customer_name,customer_phone,category,service_name,pickup_address,dropoff_address,distance_km,addon_note,total_price,commission) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (f['customer_name'], f['customer_phone'], f['category'], f['service_name'], f['pickup_address'], f.get('dropoff_address', ''), float(f.get('distance_km') or 0), f.get('addon_note', ''), float(f['total_price']), float(f['commission'])))
    flash('Booking submitted!', 'success')
    return redirect('/')

@app.route('/partner')
def prt():
    pid = request.args.get('pid')
    with get_db() as c:
        ps = c.execute('SELECT * FROM partners ORDER BY id DESC').fetchall()
        ap = c.execute('SELECT * FROM partners WHERE id=?', (pid,)).fetchone() if pid else None
        jb = c.execute('SELECT * FROM bookings WHERE status="Open" OR (status="Accepted" AND partner_id=?) ORDER BY id DESC', (pid,)).fetchall() if pid else []
    return pg(PART, partners=ps, ap=ap, jobs=jb)

@app.route('/partner/reg', methods=['POST'])
def preg():
    f = request.form
    with get_db() as c:
        nid = c.execute('INSERT INTO partners(name,phone,service_type,plate_or_skill) VALUES(?,?,?,?)',
                        (f['name'], f['phone'], f['service_type'], f['plate_or_skill'])).lastrowid
    flash('Registered! Wait for Admin approval (+P100 load).', 'success')
    return redirect(f'/partner?pid={nid}')

L, R, U = chr(60), chr(62), chr(95)*2

@app.route(f'/partner/acc/{L}int:bid{R}', methods=['POST'])
def pacc(bid):
    pid = request.form['pid']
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
            flash('Job Accepted!', 'success')
    return redirect(f'/partner?pid={pid}')

@app.route(f'/partner/done/{L}int:bid{R}', methods=['POST'])
def pdone(bid):
    pid = request.form['pid']
    with get_db() as c:
        c.execute('UPDATE bookings SET status="Completed" WHERE id=?', (bid,))
    flash('Job Completed!', 'success')
    return redirect(f'/partner?pid={pid}')

@app.route('/admin', methods=['GET', 'POST'])
def adm():
    if request.method == 'POST':
        if request.form.get('pw') == 'badongbalansag05':
            session['adm'] = True
            return redirect('/admin')
        flash('Wrong password!', 'error')
    if not session.get('adm'):
        return pg(ADML)
    with get_db() as c:
        ps = c.execute('SELECT * FROM partners ORDER BY id DESC').fetchall()
        tc = c.execute('SELECT COALESCE(SUM(commission),0) FROM bookings WHERE status IN("Accepted","Completed")').fetchone()[0]
        cc = c.execute('SELECT COUNT(*) FROM bookings WHERE status="Completed"').fetchone()[0]
    return pg(ADMD, partners=ps, tc=tc, cc=cc)

@app.route(f'/admin/app/{L}int:pid{R}', methods=['POST'])
def aapp(pid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('UPDATE partners SET status="Approved",wallet=wallet+100 WHERE id=?', (pid,))
        flash('Partner Approved (+P100)!', 'success')
    return redirect('/admin')

@app.route(f'/admin/top/{L}int:pid{R}', methods=['POST'])
def atop(pid):
    if session.get('adm'):
        with get_db() as c:
            c.execute('UPDATE partners SET wallet=wallet+? WHERE id=?', (float(request.form['amt']), pid))
        flash('Wallet Top-up Added!', 'success')
    return redirect('/admin')

@app.route('/admin/out')
def aout():
    session.pop('adm', None)
    return redirect('/admin')
init_db()
if globals()[f'{U}name{U}'] == f'{U}main{U}':
    init_db()
    print('DRB EASY LIFE RUNNING AT http://127.0.0.1:8080')
    app.run(debug=True, host='0.0.0.0', port=8080)
