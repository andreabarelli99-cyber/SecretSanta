import os,secrets,hashlib,random,json
import psycopg
from flask import Flask,request,redirect,session,render_template_string,url_for,abort
app=Flask(__name__); app.secret_key=os.environ['SECRET_KEY']
app.config.update(SESSION_COOKIE_SECURE=True,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
def db(): return psycopg.connect(os.environ['DATABASE_URL'])
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def token(): return secrets.token_urlsafe(24)
def csrf():
 if 'csrf' not in session: session['csrf']=token()
 return session['csrf']
@app.before_request
def check():
 if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf',''),csrf()): abort(403)
@app.after_request
def headers(r):
 r.headers['Cache-Control']='no-store'; r.headers['Referrer-Policy']='no-referrer'; r.headers['X-Content-Type-Options']='nosniff'; return r
T='''<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SecretSanta</title><style>*{box-sizing:border-box}body{background:#f7f4ec;color:#194638;font:17px system-ui;margin:0}main{max-width:480px;margin:auto;padding:24px}header{text-align:center;margin:20px 0 32px}h1{margin:8px}small{color:#53675d}section{background:white;border:1px solid #dddcd2;border-radius:16px;padding:20px;margin:16px 0}input,button{font:inherit;width:100%;padding:13px;border-radius:9px;margin:7px 0 15px;border:1px solid #b9c5bb}button{background:#194638;color:white;border:0;cursor:pointer;font-weight:600}a{color:#194638}label{display:block}li{padding:8px 0}code{overflow-wrap:anywhere} .error{color:#a32b35}summary{cursor:pointer;font-weight:bold}footer{text-align:center;font-size:13px;margin:30px 0}</style><main><header><span style="font-size:44px">🎁</span><h1>SecretSanta</h1><small>Un regalo. Un nome. Un segreto.</small></header>{% if error %}<p class="error">{{error}}</p>{% endif %}{{body|safe}}<footer><a href="/">Home</a> · Non condividere il codice personale.</footer></main></html>'''
def page(body,error='',**kw): return render_template_string(T,body=render_template_string(body,csrf=csrf(),**kw),error=error)
F='<input type="hidden" name="csrf" value="{{csrf}}">'
@app.route('/',methods=['GET','POST'])
def home():
 if request.method=='POST':
  name=request.form.get('name','').strip()[:60]; title=request.form.get('title','').strip()[:80]; budget=request.form.get('budget','').strip()[:40]
  if not name or not title: return page('<p>Inserisci nome e gruppo.</p><a href="/">Riprova</a>')
  g=secrets.token_urlsafe(9); p=token()
  with db() as c:
   c.execute('insert into groups(id,title,budget) values(%s,%s,%s)',(g,title,budget)); c.execute('insert into members(id,gid,name,organizer) values(%s,%s,%s,true)',(digest(p),g,name))
  session['member_'+g]=p; return redirect(url_for('group',g=g))
 return page('''<section><h2>Crea un gruppo</h2><form method="post">'''+F+'''<label>Nome del gruppo<input name="title" required maxlength="80"></label><label>Il tuo nome<input name="name" required maxlength="60"></label><label>Budget (facoltativo)<input name="budget" maxlength="40" placeholder="20 €"></label><button>Crea gruppo</button></form></section><section><h2>Partecipa</h2><form action="/join" method="get"><label>Codice gruppo<input name="g" required></label><button>Apri gruppo</button></form></section>{% if groups %}<section><h2>I miei gruppi</h2>{% for g in groups %}<p><a href="{{url_for('group',g=g)}}">{{g}}</a></p>{% endfor %}</section>{% endif %}''',groups=[k[7:] for k in session if k.startswith('member_')])
@app.get('/join')
def join(): return redirect(url_for('group',g=request.args.get('g','').strip()))
@app.route('/g/<g>',methods=['GET','POST'])
def group(g):
 if len(g)>40: abort(404)
 p=session.get('member_'+g,''); mid=digest(p); error=''
 with db() as c:
  row=c.execute('select title,budget,drawn from groups where id=%s for update',(g,)).fetchone()
  if not row: return page('<p>Gruppo non trovato.</p>'),404
  title,budget,drawn=row
  me=c.execute('select name,organizer,recipient,seen from members where gid=%s and id=%s',(g,mid)).fetchone()
  if request.method=='POST':
   action=request.form.get('action')
   if action=='recover':
    key=request.form.get('key','').strip(); found=c.execute('select 1 from members where gid=%s and id=%s',(g,digest(key))).fetchone()
    if found: session['member_'+g]=key; return redirect(url_for('group',g=g))
    error='Codice personale non valido.'
   elif action=='join' and not me and not drawn:
    name=request.form.get('name','').strip()[:60]
    if not name: error='Inserisci il nome.'
    elif c.execute('select 1 from members where gid=%s and lower(name)=lower(%s)',(g,name)).fetchone(): error='Nome già presente: usa un nome diverso o recupera il codice.'
    elif c.execute('select count(*) from members where gid=%s',(g,)).fetchone()[0]>=100: error='Gruppo completo.'
    else:
     p=token(); c.execute('insert into members(id,gid,name) values(%s,%s,%s)',(digest(p),g,name)); session['member_'+g]=p; return redirect(url_for('group',g=g))
   elif action=='draw' and me and me[1] and not drawn:
    ids=[r[0] for r in c.execute('select id from members where gid=%s',(g,))]; n=len(ids)
    if n<2: error='Servono almeno due partecipanti.'
    else:
     dest=ids.copy(); rng=random.SystemRandom()
     while True:
      rng.shuffle(dest)
      if all(a!=b for a,b in zip(ids,dest)): break
     for a,b in zip(ids,dest): c.execute('update members set recipient=%s where id=%s',(b,a))
     c.execute('update groups set drawn=true where id=%s',(g,)); return redirect(url_for('group',g=g))
   elif action=='reveal' and me and drawn:
    result=c.execute('select name from members where id=%s and gid=%s',(me[2],g)).fetchone()[0]; c.execute('update members set seen=true where id=%s',(mid,)); return page('<section><h2>Farai un regalo a…</h2><h1>{{result}}</h1><p>{{budget}}</p><a href="{{url_for(\'group\',g=g)}}">Nascondi risultato</a></section>',result=result,budget=budget,g=g)
   else: error='Operazione non disponibile.'
  people=c.execute('select name,seen from members where gid=%s order by name',(g,)).fetchall() if me else []
 return page('''<h2>{{title}}</h2>{% if budget %}<p>Budget: {{budget}}</p>{% endif %}{% if me %}<section>Ciao, <b>{{me[0]}}</b><p>Codice gruppo: <code>{{g}}</code></p><button type="button" onclick="navigator.clipboard.writeText(location.origin+location.pathname).then(()=>this.textContent='Link copiato').catch(()=>prompt('Copia il link',location.href))">Copia link di invito</button><details><summary>Il tuo codice personale</summary><p>Salvalo in privato per recuperare l’accesso.</p><code>{{p}}</code></details></section><section><h3>Partecipanti ({{people|length}})</h3><ul>{% for name,seen in people %}<li>{{name}} {% if drawn and me[1] %}{{'✓' if seen else '· in attesa'}}{% endif %}</li>{% endfor %}</ul>{% if drawn %}<form method="post">'''+F+'''<button name="action" value="reveal">Scopri chi hai estratto</button></form>{% elif me[1] %}<form method="post" onsubmit="return confirm('Tutti iscritti? Il sorteggio chiude le iscrizioni.')">'''+F+'''<button name="action" value="draw" {% if people|length<2 %}disabled{% endif %}>Avvia estrazione</button></form>{% else %}<p>In attesa dell’estrazione.</p><a href="">Aggiorna</a>{% endif %}</section>{% else %}{% if not drawn %}<section><form method="post">'''+F+'''<label>Il tuo nome<input name="name" required maxlength="60"></label><button name="action" value="join">Partecipa</button></form></section>{% endif %}<section><form method="post">'''+F+'''<label>Hai già partecipato? Codice personale<input name="key" required></label><button name="action" value="recover">Recupera accesso</button></form></section>{% endif %}''',error,title=title,budget=budget,me=me,g=g,p=p,people=people,drawn=drawn)
