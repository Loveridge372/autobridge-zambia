import os, sqlite3, secrets
from flask import Flask, request, session, redirect, url_for, render_template_string, abort, flash
from werkzeug.security import generate_password_hash, check_password_hash
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE')=='1')
DB=os.environ.get('DATABASE_PATH','autobridge.db')
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT,role TEXT); CREATE TABLE IF NOT EXISTS cars(id INTEGER PRIMARY KEY,owner INTEGER,title TEXT,price INTEGER,year INTEGER,mileage INTEGER,province TEXT,description TEXT,status TEXT,demo INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS offers(id INTEGER PRIMARY KEY,car INTEGER,buyer INTEGER,amount INTEGER,message TEXT);''')
  if not c.execute('SELECT 1 FROM cars').fetchone():
   c.executemany("INSERT INTO cars(owner,title,price,year,mileage,province,description,status,demo) VALUES(NULL,?,?,?,?,?,?,'approved',1)", [('Volkswagen Golf GTI',385000,2022,45000,'Lusaka','Automatic • Petrol'),('Toyota Hilux 2.8 GD-6',620000,2021,82000,'Copperbelt','Automatic • Diesel'),('BMW 320i M Sport',540000,2023,28000,'Southern','Automatic • Petrol')])
  c.execute('CREATE TABLE IF NOT EXISTS market_config(key TEXT PRIMARY KEY,value TEXT)')
  if not c.execute("SELECT 1 FROM market_config WHERE key='zambia'").fetchone():
   c.execute("UPDATE cars SET status='legacy-zar' WHERE demo=0")
   c.execute("DELETE FROM cars WHERE demo=1")
   c.executemany("INSERT INTO cars(owner,title,price,year,mileage,province,description,status,demo) VALUES(NULL,?,?,?,?,?,?,'approved',1)", [('Volkswagen Golf GTI',385000,2022,45000,'Lusaka','Automatic • Petrol'),('Toyota Hilux 2.8 GD-6',620000,2021,82000,'Copperbelt','Automatic • Diesel'),('BMW 320i M Sport',540000,2023,28000,'Southern','Automatic • Petrol')])
   c.execute("INSERT INTO market_config VALUES('zambia','1')")
  email=os.environ.get('ADMIN_EMAIL'); pw=os.environ.get('ADMIN_PASSWORD')
  if email and pw and len(pw)>=12: c.execute('INSERT OR IGNORE INTO users(email,password,role) VALUES(?,?,?)',(email.lower(),generate_password_hash(pw),'admin'))
init()
@app.before_request
def csrf():
 if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
 if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf',''),session['csrf']): abort(400)
def user():
 with db() as c: return c.execute('SELECT * FROM users WHERE id=?',(session.get('uid'),)).fetchone()
def require(*roles):
 u=user()
 if not u or u['role'] not in roles: abort(403)
 return u
BASE='''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>AutoBridge Zambia | Your next drive</title><style>*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f7f8f5;color:#18221f;font:15px/1.65 system-ui,-apple-system,sans-serif}nav{background:#10251f;color:white;padding:18px max(5%,calc((100% - 1200px)/2));display:flex;gap:24px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #ffffff20}nav a{color:white;text-decoration:none;font-weight:600}nav a:first-child{margin-right:auto}nav strong{font-size:26px;letter-spacing:-1.5px;line-height:1;display:block}nav strong span{color:#e9b75b}nav strong small{display:block;font-size:9px;letter-spacing:5px;color:#e9b75b;margin-top:7px}main{max-width:1240px;margin:auto;padding:30px 24px 70px;min-height:75vh}.hero{position:relative;overflow:hidden;background:radial-gradient(ellipse at 90% 10%,#456451 0%,transparent 55%),linear-gradient(120deg,#10251f,#1d3b30);color:white;padding:76px 6%;border-radius:24px;min-height:365px}.hero:after{content:'';position:absolute;right:-100px;bottom:-240px;width:530px;height:530px;border:1px solid #e9b75b44;border-radius:50%;box-shadow:0 0 0 45px #e9b75b0b,0 0 0 90px #e9b75b0b;pointer-events:none}.hero small{letter-spacing:3px;font-weight:700;color:#e9b75b!important}.hero p{color:#d4e0d8;max-width:520px;font-size:17px;margin-bottom:25px}h1{font-size:clamp(38px,6vw,72px);line-height:1.04;letter-spacing:-2.8px;margin:20px 0 12px}h2{font-size:clamp(24px,3vw,36px);letter-spacing:-1px;line-height:1.2;margin:25px 0 14px}h3{line-height:1.3;margin:10px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:22px}.card,form{background:white;padding:24px;border:1px solid #e0e6df;border-radius:18px;box-shadow:0 8px 24px #10251f08;margin:12px 0}.card .card,.card form{box-shadow:none}.carart{background:linear-gradient(135deg,#e3e9e1,#cbd9ce);border-radius:12px;aspect-ratio:16/10;display:grid;place-items:center;overflow:hidden;color:#52675a;font-size:13px}.carart img{width:100%;height:100%;object-fit:cover}.grid img{border-radius:12px}input,select,textarea{display:block;width:100%;padding:13px;border:1px solid #cbd6cd;border-radius:9px;margin:7px 0 16px;font:inherit;background:#fbfcfa;color:#18221f}input:focus,select:focus,textarea:focus{outline:2px solid #b78a36;outline-offset:2px}button,.btn{display:inline-block;background:#10251f;color:white;padding:12px 22px;border:0;border-radius:9px;text-decoration:none;font:inherit;font-weight:650;cursor:pointer;transition:background .2s}button:hover,.btn:hover{background:#345443}.hero .btn{background:#e9b75b;color:#10251f;position:relative;z-index:1}.hero .secondary{background:transparent;color:white;border:1px solid #ffffff66}small{color:#607267;font-size:12px}footer{text-align:center;padding:35px;background:#10251f;color:#d7e0d9;border-top:3px solid #e9b75b}a{color:#235c43}.price{font-size:28px;font-weight:800;letter-spacing:-1px;color:#10251f}.notice{background:#fff2d5;padding:14px;border-radius:9px}.trust{display:flex;justify-content:space-around;gap:15px;flex-wrap:wrap;padding:24px 10px;color:#365443;font-weight:650;border-bottom:1px solid #dbe3da}.search{display:grid;grid-template-columns:1fr 1fr 1fr auto;gap:10px 18px;align-items:end}.search label{grid-row:1;font-size:12px;font-weight:700}.search input,.search select{margin:0;grid-row:2}.search button{grid-row:2}.sectionhead{margin:48px 0 18px}.sectionhead small{letter-spacing:3px;font-weight:700;color:#80601f}.sectionhead h2{margin:8px 0}.sectionhead p{color:#607267;margin:0}nav form{border:0;box-shadow:none}nav button{background:#345443}@media(max-width:700px){nav{gap:13px;padding:16px}nav a:first-child{width:100%}main{padding:16px 14px 40px}.hero{padding:42px 22px}.hero .btn{margin-bottom:8px}.search{display:block}.search input,.search select{margin:6px 0 14px}.trust{justify-content:flex-start;font-size:12px}.card,form{padding:18px}}</style></head><body><nav><a href="/"><strong>Auto<span>Bridge</span><small>ZAMBIA</small></strong></a><a href="/">Buy a car</a><a href="/sell">Sell your car</a><a href="/safety">Safety centre</a>{% if u %}<a href="/dashboard">Dashboard</a><form method="post" action="/logout" style="margin:0;padding:0;background:none"><input type="hidden" name="csrf" value="{{session.csrf}}"><button>Logout</button></form>{% else %}<a href="/login">Login</a><a href="/register">Register</a>{% endif %}</nav><main>{% for m in get_flashed_messages() %}<p class="notice">{{m}}</p>{% endfor %}BODY</main><footer>AutoBridge Zambia · Your next drive starts here.<br>Powered by NATLOP Technologies</footer></body></html>'''
def page(body,**kw): return render_template_string(BASE.replace('BODY',body),u=user(),**kw)
TOKEN='<input type="hidden" name="csrf" value="{{session.csrf}}">'
@app.route('/')
def home():
 q=request.args.get('q',''); province=request.args.get('province',''); maxp=request.args.get('max','',type=str)
 with db() as c: cars=c.execute("SELECT * FROM cars WHERE status='approved' AND title LIKE ? AND (?='' OR province=?) AND price<=? ORDER BY id DESC",('%'+q+'%',province,province,int(maxp) if maxp.isdigit() else 1000000000)).fetchall()
 return page('''<section class="hero"><small style="color:#b9eee5">THE ZAMBIAN CAR MARKETPLACE</small><h1>Your next drive<br>starts here.</h1><p>Discover your next car, or connect with your next buyer. Across Zambia.</p><a class="btn" href="#inventory">Explore cars</a> <a class="btn secondary" href="/sell">Sell your car</a></section><div class="trust"><span>01 / Seller review</span><span>02 / Ownership checks</span><span>03 / Safer buying</span></div><form class="search" method="get"><label>Search make or model</label><input name="q" value="{{request.args.get('q','')}}" placeholder="e.g. Toyota"><label>Province</label><select name="province"><option value="">All provinces</option>{% for p in provinces %}<option {% if request.args.get('province')==p %}selected{% endif %}>{{p}}</option>{% endfor %}</select><label>Maximum price (ZMW)</label><input type="number" min="0" name="max" value="{{request.args.get('max','')}}"><button>Search vehicles</button></form><div id="inventory" class="sectionhead"><small>THE COLLECTION</small><h2>Find a car you love.</h2><p>Explore our marketplace across Zambia.</p></div><div class="grid">{% for c in cars %}<article class="card"><div class="carart">{% for f in gallery if f.car==c.id %}{% if loop.first %}<img src="/upload/{{f.id}}" alt="Vehicle photo">{% endif %}{% else %}<span>Vehicle photo unavailable</span>{% endfor %}</div><small>{{'DEMO LISTING' if c.demo else 'MARKETPLACE LISTING'}}</small><h3>{{c.year}} {{c.title}}</h3><div class="price">K {{'{:,}'.format(c.price)}}</div><p>{{c.mileage}} km · {{c.province}}</p><a class="btn" href="/car/{{c.id}}">View vehicle</a></article>{% else %}<p>No matching vehicles.</p>{% endfor %}</div>''',cars=cars,provinces=PROVINCES)
PROVINCES=['Central','Copperbelt','Eastern','Luapula','Lusaka','Muchinga','Northern','North-Western','Southern','Western']
@app.route('/register',methods=['GET','POST'])
@app.route('/login',methods=['GET','POST'])
def auth():
 reg=request.path=='/register'
 if request.method=='POST':
  email=request.form.get('email','').strip().lower(); pw=request.form.get('password',''); role=request.form.get('role')
  with db() as c:
   if reg:
    if len(pw)<10 or '@' not in email or role not in ('buyer','seller'): flash('Use a valid email and at least 10 password characters.'); return redirect('/register')
    try: c.execute('INSERT INTO users(email,password,role) VALUES(?,?,?)',(email,generate_password_hash(pw),role))
    except sqlite3.IntegrityError: flash('Account already exists.'); return redirect('/login')
   u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
   if u and check_password_hash(u['password'],pw): session.clear(); session['uid']=u['id']; return redirect('/dashboard')
  flash('Invalid login.')
 return page('<h2>{{"Create account" if reg else "Login"}}</h2><form method="post">'+TOKEN+'<label>Email</label><input type="email" name="email" required><label>Password</label><input type="password" name="password" required>{% if reg %}<select name="role"><option value="buyer">Buyer</option><option value="seller">Seller</option></select>{% endif %}<button>Continue</button></form>',reg=reg)
@app.post('/logout')
def logout(): session.clear(); return redirect('/')
@app.route('/sell',methods=['GET','POST'])
def sell():
 if not user(): return redirect('/register')
 u=require('seller')
 if request.method=='POST':
  try:
   title=request.form['title'].strip(); price=int(request.form['price']); year=int(request.form['year']); mileage=int(request.form['mileage']); province=request.form['province']; desc=request.form['description']
   if not title or price<=0 or mileage<0 or not 1900<=year<=2030 or province not in PROVINCES: raise ValueError()
  except (ValueError,KeyError): abort(400)
  with db() as c: c.execute("INSERT INTO cars(owner,title,price,year,mileage,province,description,status) VALUES(?,?,?,?,?,?,?,'pending')",(u['id'],title,price,year,mileage,province,desc))
  return redirect('/dashboard')
 return page('<h2>List your vehicle</h2><form method="post">'+TOKEN+'<label>Make and model</label><input name="title" required maxlength="120"><label>Price (ZMW)</label><input name="price" type="number" min="1" required><label>Year</label><input name="year" type="number" min="1900" max="2030" required><label>Mileage (km)</label><input name="mileage" type="number" min="0" required><select name="province">{% for p in provinces %}<option>{{p}}</option>{% endfor %}</select><label>Description</label><textarea name="description" required></textarea><button>Submit for approval</button></form>',provinces=PROVINCES)
@app.route('/car/<int:id>',methods=['GET','POST'])
def car(id):
 with db() as c:
  v=c.execute("SELECT * FROM cars WHERE id=? AND status='approved'",(id,)).fetchone()
  if not v: abort(404)
  if request.method=='POST':
   u=require('buyer'); amount=request.form.get('amount',type=int)
   if v['demo'] or not amount or amount<=0: abort(400)
   c.execute('INSERT INTO offers(car,buyer,amount,message) VALUES(?,?,?,?)',(id,u['id'],amount,request.form.get('message',''))); flash('Offer submitted.'); return redirect('/dashboard')
 return page('<div class="card"><div class="carart">{% for f in gallery if f.car==v.id %}{% if loop.first %}<img src="/upload/{{f.id}}" alt="Vehicle photo">{% endif %}{% else %}<span>Vehicle photo unavailable</span>{% endfor %}</div><h2>{{v.year}} {{v.title}}</h2><div class="price">K {{v.price}}</div><p>{{v.mileage}} km · {{v.province}}</p><p>{{v.description}}</p><div class="card"><h3>Finance estimate</h3><label>Deposit (ZMW)</label><input id="dep" type="number" min="0" value="0"><label>Annual interest (%)</label><input id="rate" type="number" min="0" value="20"><label>Months</label><input id="months" type="number" min="1" value="72"><button type="button" onclick="estimate()">Calculate</button><p id="estimate"></p><small>Illustrative rate, not a lender quote; excludes fees and insurance.</small></div><script>function estimate(){let p=Math.max(0,{{v.price}}-Number(document.getElementById("dep").value)),r=Number(document.getElementById("rate").value)/1200,n=Number(document.getElementById("months").value);document.getElementById("estimate").textContent=n>0&&r>=0?"K "+(r?p*r/(1-Math.pow(1+r,-n)):p/n).toFixed(2)+" per month":"Enter valid values"}</script>{% if not v.demo and v.id in checks %}{% if v.owner in verified_sellers %}<p>✓ Identity manually reviewed</p>{% endif %}{% if checks[v.id].ownership %}<p>✓ Ownership manually reviewed</p>{% endif %}{% for k,val in public_fields(checks[v.id]).items() %}<p><strong>{{k}}:</strong> {{val}}</p>{% endfor %}<div class="grid">{% for f in gallery if f.car==v.id %}<img style="width:100%" src="/upload/{{f.id}}">{% endfor %}</div><p>Inspection: {{checks[v.id].inspection or "Not recorded"}}</p>{% endif %}{% if v.demo %}<p class="notice">Demonstration vehicle — not for sale.</p>{% elif u and u.role=="buyer" %}<form method="post">'+TOKEN+'<label>Your offer (ZMW)</label><input type="number" name="amount" min="1" required><textarea name="message" placeholder="Message"></textarea><button>Make offer</button></form><form method="post" action="/vehicle-request/{{v.id}}">'+TOKEN+'<textarea name="message" required placeholder="Preferred viewing date or fraud concern"></textarea><button name="kind" value="viewing">Request viewing</button> <button name="kind" value="fraud">Report fraud</button></form>{% else %}<a href="/login">Sign in as a buyer to make an offer</a>{% endif %}</div>',v=v)
@app.get('/dashboard')
def dashboard():
 u=require('buyer','seller','admin')
 with db() as c:
  cars=c.execute('SELECT * FROM cars WHERE owner=? OR ?=\'admin\' ORDER BY id DESC',(u['id'],u['role'])).fetchall()
  offers=c.execute('SELECT offers.*,cars.title,users.email FROM offers JOIN cars ON cars.id=offers.car JOIN users ON users.id=offers.buyer WHERE offers.buyer=? OR cars.owner=? OR ?=\'admin\'',(u['id'],u['id'],u['role'])).fetchall()
 return page('<h2>{{u.role|title}} dashboard</h2>{% if u.role=="seller" %}<a class="btn" href="/sell">Add vehicle</a> <a class="btn" href="/verification">Verify identity</a>{% endif %}{% if u.role=="admin" %}<a class="btn" href="/verification-admin">Verification centre</a>{% endif %}{% for c in cars %}<div class="card">{% if not c.demo %}<a href="/vehicle-check/{{c.id}}">Vehicle verification</a>{% endif %}<strong>{{c.title}}</strong><p>{{c.status}} · {{"Legacy ZAR amount:" if c.status=="legacy-zar" else "K"}} {{c.price}}</p>{% if u.role=="admin" and c.status=="pending" %}<form method="post" action="/review/{{c.id}}">'+TOKEN+'<button name="status" value="approved">Approve</button> <button name="status" value="rejected">Reject</button></form>{% elif u.role=="seller" and c.status=="approved" %}<form method="post" action="/sold/{{c.id}}">'+TOKEN+'<button>Mark sold</button></form>{% endif %}</div>{% endfor %}<h2>Offers</h2>{% for o in offers %}<div class="card">{{o.title}} · {{o.amount}} (confirm currency for pre-migration offers)<p>{{o.message}}</p><small>{{o.email}}</small></div>{% else %}<p>No offers yet.</p>{% endfor %}',cars=cars,offers=offers)
@app.post('/review/<int:id>')
def review(id):
 require('admin'); status=request.form.get('status')
 if status not in ('approved','rejected'): abort(400)
 with db() as c:
  if status=="approved" and not c.execute("SELECT 1 FROM cars JOIN profiles ON profiles.uid=cars.owner JOIN details ON details.car=cars.id WHERE cars.id=? AND profiles.verified=1 AND details.ownership=1",(id,)).fetchone(): flash("Identity and ownership checks required."); return redirect("/dashboard")
  c.execute("UPDATE cars SET status=? WHERE id=? AND status='pending'",(status,id))
 return redirect('/dashboard')
@app.post('/sold/<int:id>')
def sold(id):
 u=require('seller')
 with db() as c: c.execute("UPDATE cars SET status='sold' WHERE id=? AND owner=? AND status='approved'",(id,u['id']))
 return redirect('/dashboard')
from upgrade import install
install(app, db, page, require, user, TOKEN, PROVINCES)
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5001)))
