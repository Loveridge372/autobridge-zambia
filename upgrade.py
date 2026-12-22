import os, uuid, json
from pathlib import Path
from flask import send_from_directory

def install(app, db, page, require, user, TOKEN, PROVINCES):
 from flask import request, abort, redirect, flash
 root=Path(os.environ.get('UPLOAD_DIR','private_uploads')).resolve(); root.mkdir(mode=0o700,exist_ok=True)
 app.config['MAX_CONTENT_LENGTH']=48*1024*1024
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS profiles(uid INTEGER PRIMARY KEY,name TEXT,phone TEXT,address TEXT,kind TEXT,company TEXT,verified INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS details(car INTEGER PRIMARY KEY,data TEXT,ownership INTEGER DEFAULT 0,inspection TEXT DEFAULT ''); CREATE TABLE IF NOT EXISTS uploads(id INTEGER PRIMARY KEY,uid INTEGER,car INTEGER,kind TEXT,path TEXT); CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,uid INTEGER,car INTEGER,kind TEXT,message TEXT,status TEXT DEFAULT 'pending');''')
 fields=['VIN','Engine number','Registration number','Transmission','Fuel type','Engine capacity','Service history','Accident history','Outstanding finance','Previous owners','Warranty','Known defects','Roadworthy status','Import / customs clearance status (or not applicable)']
 def save(f,uid,car,kind,c):
  b=f.read(5*1024*1024+1)
  if len(b)>5*1024*1024 or not b: abort(400,'File must be under 5 MB')
  ext='.jpg' if b.startswith(b'\xff\xd8\xff') else '.png' if b.startswith(b'\x89PNG\r\n\x1a\n') else '.pdf' if b.startswith(b'%PDF-') and kind!='photo' else None
  if not ext: abort(400,'Use JPG, PNG or PDF (documents only)')
  name=uuid.uuid4().hex+ext; (root/name).write_bytes(b); os.chmod(root/name,0o600)
  c.execute('INSERT INTO uploads(uid,car,kind,path) VALUES(?,?,?,?)',(uid,car,kind,name))
 @app.route('/verification',methods=['GET','POST'])
 def verification():
  u=require('seller')
  if request.method=='POST':
   with db() as c:
    c.execute('INSERT OR REPLACE INTO profiles(uid,name,phone,address,kind,company,verified) VALUES(?,?,?,?,?,?,0)',(u['id'],*[request.form.get(k,'') for k in ['name','phone','address','kind','company']]))
    c.execute("UPDATE cars SET status='pending' WHERE owner=? AND status='approved'",(u['id'],))
    for k in ['identity','address_proof','company_proof']:
     f=request.files.get(k)
     if f and f.filename: save(f,u['id'],None,k,c)
   flash('Submitted for manual review.'); return redirect('/dashboard')
  return page('<h2>Seller verification</h2><p>Local demo only: use sample documents, not real identity records.</p><form method="post" enctype="multipart/form-data">'+TOKEN+'<label>Full name</label><input name="name" required><label>Zambian phone number</label><input name="phone" placeholder="+260" required><label>Address</label><input name="address" required><select name="kind"><option>Private seller</option><option>Dealership</option></select><label>PACRA company registration (dealers)</label><input name="company"><label>Identity document</label><input type="file" name="identity" required><label>Proof of address</label><input type="file" name="address_proof" required><label>Company proof (dealers)</label><input type="file" name="company_proof"><button>Submit</button></form>')
 @app.route('/vehicle-check/<int:id>',methods=['GET','POST'])
 def vehicle_check(id):
  u=require('seller','admin')
  with db() as c:
   v=c.execute('SELECT * FROM cars WHERE id=?',(id,)).fetchone()
   if not v or (u['role']!='admin' and v['owner']!=u['id']): abort(403)
   d=c.execute('SELECT * FROM details WHERE car=?',(id,)).fetchone()
   if request.method=='POST':
    if u['role']=='admin':
     if not d: abort(400)
     c.execute('UPDATE details SET ownership=?,inspection=? WHERE car=?',(int(request.form.get('ownership')=='yes'),request.form.get('inspection',''),id))
    else:
     data={k:request.form.get(k,'').strip() for k in fields}; photos=[f for f in request.files.getlist('photos') if f.filename]
     if not all(data.values()) or not 8<=len(photos)<=12 or not request.files.get('ownership'): abort(400,'Complete all fields and upload 8–12 photos and ownership proof')
     c.execute('INSERT OR REPLACE INTO details(car,data,ownership,inspection) VALUES(?,?,0,\'\')',(id,json.dumps(data)))
     c.execute("UPDATE cars SET status='pending' WHERE id=?",(id,))
     for f in photos: save(f,u['id'],id,'photo',c)
     save(request.files['ownership'],u['id'],id,'ownership',c)
    return redirect('/dashboard')
   files=c.execute('SELECT * FROM uploads WHERE car=?',(id,)).fetchall()
  return page('<h2>Vehicle verification: {{v.title}}</h2><form method="post" enctype="multipart/form-data">'+TOKEN+'{% if u.role=="admin" %}<p>{{data}}</p>{% for f in files %}<p><a href="/upload/{{f.id}}">{{f.kind}} #{{f.id}}</a></p>{% endfor %}<label>Ownership manually checked</label><select name="ownership"><option value="no">No</option><option value="yes">Yes</option></select><label>Independent inspection findings, inspector and date (leave blank if none)</label><textarea name="inspection">{{d.inspection if d else ""}}</textarea>{% else %}{% for k in fields %}<label>{{k}}</label><input name="{{k}}" value="{{data.get(k,\'\')}}" required>{% endfor %}<label>8–12 vehicle photos</label><input type="file" name="photos" multiple accept="image/jpeg,image/png" required><label>Ownership proof (RTSA registration / authority to sell)</label><input type="file" name="ownership" required>{% endif %}<button>Save review / submission</button></form>',v=v,d=d,data=json.loads(d['data']) if d else {},fields=fields,files=files)
 @app.get('/upload/<int:id>')
 def upload(id):
  u=user()
  with db() as c:
   f=c.execute('SELECT uploads.*,cars.status FROM uploads LEFT JOIN cars ON cars.id=uploads.car WHERE uploads.id=?',(id,)).fetchone()
  if not f or not ((f['kind']=='photo' and f['status']=='approved') or (u and (u['role']=='admin' or u['id']==f['uid']))): abort(404)
  response=send_from_directory(root,f['path'],as_attachment=f['kind']!='photo'); response.headers['X-Content-Type-Options']='nosniff'; response.headers['Cache-Control']='private, no-store'; return response
 @app.route('/verification-admin',methods=['GET','POST'])
 def verification_admin():
  require('admin')
  with db() as c:
   if request.method=='POST':
    uid=request.form.get('uid',type=int); verified=int(request.form.get('verified')=='yes'); c.execute('UPDATE profiles SET verified=? WHERE uid=?',(verified,uid))
    if not verified: c.execute("UPDATE cars SET status='pending' WHERE owner=? AND status='approved'",(uid,))
    return redirect('/verification-admin')
   profiles=c.execute('SELECT * FROM profiles').fetchall(); files=c.execute('SELECT * FROM uploads WHERE car IS NULL').fetchall(); requests=c.execute('SELECT * FROM requests').fetchall()
  return page('<h2>Verification centre</h2>{% for p in profiles %}<form method="post">'+TOKEN+'<p>{{p.name}} · {{p.phone}} · {{p.address}} · {{p.kind}} · {{p.company}} · Verified: {{p.verified}}</p>{% for f in files if f.uid==p.uid %}<p><a href="/upload/{{f.id}}">{{f.kind}}</a></p>{% endfor %}<input type="hidden" name="uid" value="{{p.uid}}"><button name="verified" value="yes">Confirm manual identity check</button> <button name="verified" value="no">Revoke</button></form>{% endfor %}<h2>Viewing and fraud reports</h2>{% for r in requests %}<p>{{r.kind}} · Vehicle {{r.car}} · {{r.message}}</p>{% endfor %}',profiles=profiles,files=files,requests=requests)
 @app.post('/vehicle-request/<int:id>')
 def vehicle_request(id):
  u=require('buyer'); kind=request.form.get('kind'); msg=request.form.get('message','').strip()
  if kind not in ('viewing','fraud') or not msg: abort(400)
  with db() as c:
   if not c.execute("SELECT 1 FROM cars WHERE id=? AND status='approved' AND demo=0",(id,)).fetchone(): abort(404)
   c.execute('INSERT INTO requests(uid,car,kind,message) VALUES(?,?,?,?)',(u['id'],id,kind,msg))
  flash('Request recorded for admin review.'); return redirect('/car/'+str(id))
 @app.get('/safety')
 def safety(): return page('<h2>Buyer safety centre</h2><p>Never pay before checking ownership, inspecting the vehicle and confirming settlement arrangements independently. AutoBridge does not hold funds or guarantee vehicle history. This is a local prototype; do not upload real identity documents.</p><h2>Privacy and terms</h2><p>Draft only: Zambian data protection policy, retention rules, company details and sale terms require legal review.</p>')
 def context():
  with db() as c:
   return dict(checks={r['car']:r for r in c.execute('SELECT * FROM details')},verified_sellers={r['uid'] for r in c.execute('SELECT uid FROM profiles WHERE verified=1')},gallery=c.execute("SELECT id,car FROM uploads WHERE kind='photo'").fetchall(),public_fields=lambda d:{k:v for k,v in json.loads(d['data']).items() if k not in fields[:3]})
 app.context_processor(context)
