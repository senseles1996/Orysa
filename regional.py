"""Regional conversations. Only per-topic aliases leave the server."""
from contextlib import closing
from html import escape as esc
import secrets
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS meet_intent (
 user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 intent TEXT NOT NULL CHECK(intent IN ('any','friends','dating'))
);
CREATE TABLE IF NOT EXISTS region_messages (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 region TEXT NOT NULL,
 parent INTEGER REFERENCES region_messages(id) ON DELETE CASCADE,
 alias TEXT NOT NULL, body TEXT NOT NULL, stamp INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS region_list ON region_messages(parent,region,id);
CREATE INDEX IF NOT EXISTS region_global ON region_messages(parent,id);
CREATE INDEX IF NOT EXISTS region_author ON region_messages(owner,stamp);
CREATE INDEX IF NOT EXISTS region_alias ON region_messages(parent,owner);
CREATE TABLE IF NOT EXISTS region_flags (
 message INTEGER NOT NULL REFERENCES region_messages(id) ON DELETE CASCADE,
 reporter INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 PRIMARY KEY(message,reporter)
);
"""
INTENTS = {"any":"Відкритий вибір", "friends":"Дружба", "dating":"Стосунки"}
REGIONS = dict(enumerate(("Уся Україна","Київ","Вінницька","Волинська","Дніпропетровська",
    "Донецька","Житомирська","Закарпатська","Запорізька","Івано-Франківська",
    "Київська","Кіровоградська","Луганська","Львівська","Миколаївська","Одеська",
    "Полтавська","Рівненська","Сумська","Тернопільська","Харківська","Херсонська",
    "Хмельницька","Черкаська","Чернівецька","Чернігівська","АР Крим","Севастополь")))
REGIONS = {str(k):v for k,v in REGIONS.items()}


def links(uk, adult):
    threads = '<a href="/threads">' + ('Треди' if uk else 'Threads') + '</a>'
    meet = '<a href="/meet">' + ('Знайомства' if uk else 'Dating') + '</a>'
    return '<nav class="local-links">' + threads + (meet if adult else "") + '</nav>'


def intent_options(current):
    return '<fieldset class="intent"><legend>Що шукаєте?</legend>' + ''.join(
        f'<label><input type="radio" name="intent" value="{key}"'
        + (' checked' if current==key else '') + f'><span>{label}</span></label>'
        for key,label in INTENTS.items()) + '</fieldset>'


def preferences(db, viewer):
    row=db.execute("SELECT intent FROM meet_intent WHERE user_id=?", (viewer["id"],)).fetchone()
    key=row["intent"] if row else "any"
    return (f'<details class="intent-panel"><summary>Моя мета · {INTENTS[key]}</summary>'
            '<form method="post" action="/meet">' + token(viewer) + intent_options(key)
            + '<button class="btn" name="choice" value="open">Зберегти</button></form></details>')


def badge(key):
    return f'<span class="intent-badge">{INTENTS[key]}</span>'


def set_intent(db, uid, value):
    db.execute("""INSERT INTO meet_intent(user_id,intent) VALUES (?,?)
                  ON CONFLICT(user_id) DO UPDATE SET intent=excluded.intent""",(uid,value))


def compatible(db, uid, name):
    row=db.execute("""SELECT COALESCE(a.intent,'any') AS mine,COALESCE(b.intent,'any') AS theirs
        FROM users u JOIN meet_opt_in m ON m.user_id=? AND m.open=1
        LEFT JOIN meet_intent a ON a.user_id=m.user_id LEFT JOIN meet_intent b ON b.user_id=u.id
        WHERE u.username=? COLLATE NOCASE""",(uid,name)).fetchone()
    return bool(row and ('any' in (row['mine'],row['theirs']) or row['mine']==row['theirs']))


def token(user):
    return f'<input type="hidden" name="csrf_token" value="{esc(user["csrf_token"])}">'


def visible(alias):
    return f"""NOT EXISTS (SELECT 1 FROM blocks b WHERE
       (b.blocker_id=:uid AND b.blocked_id={alias}.owner) OR
       (b.blocked_id=:uid AND b.blocker_id={alias}.owner))"""


def number(raw):
    s=str(raw)
    return int(s) if s.isascii() and s.isdigit() and len(s)<=18 else -1


def dispatch(h, method, connect):
    if method=="POST":
        ctx=h._authed_write()
        if not ctx:
            return
        db,user,data=ctx
        with closing(db):
            return write(h,db,user,data)
    with closing(connect(h.db_path)) as db:
        user=h._require_user(db)
        if user is None:
            return
        return read(h,db,user)


def write(h,db,user,data):
    uid=user["id"]
    action=data.get("thread_action",data.get("action"))
    key=number(data.get("message",0))
    region=str(data.get("region","0"))
    if region not in REGIONS or key<0:
        return h._error("Перевірте регіон і тему.",400)
    with db:
        db.execute("BEGIN IMMEDIATE")
        item=None
        if key:
            item=db.execute("SELECT m.* FROM region_messages m WHERE m.id=:key AND "+visible("m"),
                            {"key":key,"uid":uid}).fetchone()
            if not item:
                return h._error("Обговорення недоступне.",404)
            region=item["region"]
        target="/threads?region="+region
        if action=="publish":
            body=data.get("body")
            if not isinstance(body,str) or not 1<=len(body.strip())<=600 or chr(0) in body:
                return h._error("Введіть від 1 до 600 символів.",400)
            if item and item["parent"] is not None:
                return h._error("Відповідайте в основній темі.",400)
            stamp=int(time.time())
            recent=db.execute("SELECT body,parent FROM region_messages WHERE owner=? AND stamp>? LIMIT 9",
                              (uid,stamp-60)).fetchall()
            if len(recent)>=8 or any(r["body"]==body.strip() and r["parent"]==(key or None) for r in recent):
                return h._error("Зачекайте хвилину перед повторною публікацією.",429)
            alias="Автор"
            if item and item["owner"]!=uid:
                prior=db.execute("SELECT alias FROM region_messages WHERE parent=? AND owner=? LIMIT 1",
                                 (key,uid)).fetchone()
                alias=prior["alias"] if prior else "Гість "+secrets.token_hex(3).upper()
            cur=db.execute("""INSERT INTO region_messages(owner,region,parent,alias,body,stamp)
                              VALUES(?,?,?,?,?,?)""",(uid,region,key or None,alias,body.strip(),stamp))
            target="/threads?topic="+str(key or cur.lastrowid)
        elif item and action in ("remove","flag","dismiss"):
            if action=="remove" and (item["owner"]==uid or user["is_admin"]):
                db.execute("DELETE FROM region_messages WHERE id=?",(key,))
            elif action=="flag" and item["owner"]!=uid:
                db.execute("INSERT OR IGNORE INTO region_flags VALUES(?,?)",(key,uid))
                target+="&reported=1"
            elif action=="dismiss" and user["is_admin"]:
                db.execute("DELETE FROM region_flags WHERE message=?",(key,))
                target="/threads?review=1"
            else:
                return h._error("Дія недоступна.",403)
            if action=="remove" and item["parent"]:
                target="/threads?topic="+str(item["parent"])
        else:
            return h._error("Невідома дія.",400)
    if h._wants_json():
        return h._send_json({"ok":True,"url":target})
    return h._redirect(target)

def read(h,db,user):
    def arg(name,default="0"):
        return h.query.get(name,[default])[0]
    region=arg("region")
    topic=number(arg("topic"))
    before=number(arg("before"))
    review=arg("review")=="1" and user["is_admin"]
    if region not in REGIONS or min(topic,before)<0:
        return h._error("Перевірте параметри.",400)
    params={"uid":user["id"],"topic":topic,"region":region,"before":before or 2**63-1}
    root=None
    if topic:
        root=db.execute("SELECT m.* FROM region_messages m WHERE m.id=:topic AND m.parent IS NULL AND "
                        +visible("m"),params).fetchone()
        if not root:
            return h._error("Обговорення недоступне.",404)
        region=root["region"]
    where="m.parent IS NULL"
    base="/threads?region="+region
    if review:
        where="EXISTS(SELECT 1 FROM region_flags f WHERE f.message=m.id)"
        base="/threads?review=1"
    elif topic:
        where="m.parent=:topic"
        base="/threads?topic="+str(topic)
    elif region!="0":
        where+=" AND m.region=:region"
    popular=not review and not topic and arg("sort")=="active"
    if popular:
        params["before"]=2**63-1
        params["week"]=int(time.time())-604800
        where+=" AND m.stamp>=:week"
    rows=db.execute(f"""SELECT m.*,
        (SELECT COUNT(*) FROM region_messages r WHERE r.parent=m.id AND {visible('r')}) AS responses,
        EXISTS(SELECT 1 FROM region_flags f WHERE f.message=m.id AND f.reporter=:uid) AS flagged
        FROM region_messages m WHERE {where} AND m.id<:before AND {visible('m')}
        ORDER BY m.id DESC LIMIT {100 if popular else 21}""",params).fetchall()
    if popular:
        rows=sorted(rows,key=lambda r:(r["responses"],r["id"]),reverse=True)[:10]
    def form(mid):
        return ('<form method="post" action="/threads">'+token(user)+
                f'<input type="hidden" name="message" value="{mid}">'
                f'<input type="hidden" name="region" value="{region}">')
    def card(row,main=False):
        mid=row["id"]
        name="Ви · "+row["alias"] if row["owner"]==user["id"] else row["alias"]
        age=max(0,(int(time.time())-row["stamp"])//60)
        when="щойно" if not age else f"{age} хв" if age<60 else f"{age//60} год" if age<1440 else f"{age//1440} дн"
        out=(f'<article class="rt-card"><header><strong>{esc(name)}</strong>'
             f'<span>{REGIONS[row["region"]]} · {when}</span></header>'
             f'<p dir="auto">{esc(row["body"])}</p><footer>')
        if not main and (not row["parent"] or review):
            title="Відкрити тему" if review else f'Відповіді · {row["responses"]}'
            out+=f'<a href="/threads?topic={row["parent"] or mid}">{title}</a>'
        if row["owner"]==user["id"] or user["is_admin"]:
            hint="Видалити з відповідями" if not row["parent"] else "Видалити відповідь"
            out+='<details><summary>Керувати</summary>'+form(mid)+f'<button name="thread_action" value="remove">{hint}</button></form></details>'
        elif not main and row["flagged"]:
            out+='<span>Скаргу подано</span>'
        else:
            out+=form(mid)+'<button name="thread_action" value="flag">Поскаржитися</button></form>'
        if review:
            out+=form(mid)+'<button name="thread_action" value="dismiss">Відхилити скаргу</button></form>'
        return out+'</footer></article>'
    back="/threads?region="+region if topic else "/threads" if review else "/search"
    title="Скарги" if review else "Обговорення" if topic else "Треди"
    out=(f'<section class="rt"><header><a class="rt-back" href="{esc(back)}" aria-label="Назад">'
         '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         f'<path d="m14 5-7 7 7 7"/></svg></a><h1>{title}</h1>')
    if user["is_admin"] and not review:
        out+='<a href="/threads?review=1">Скарги</a>'
    out+='</header>'
    if arg("reported")=="1":
        out+='<p role="status">Скаргу передано модератору.</p>'
    if root:
        out+=card(root,True)
    if not review:
        if not topic:
            out+='<form class="rt-filter" method="get" action="/threads"><select aria-label="Регіон" name="region">'
            for k,v in REGIONS.items():
                out+=f'<option value="{k}"'+(' selected' if k==region else '')+f'>{v}</option>'
            out+='</select>'
            if popular:
                out+='<input type="hidden" name="sort" value="active">'
            out+='<button>Показати</button></form>'
            scope="/threads?region="+region
            out+=('<nav class="rt-modes"><a href="'+scope+'"'+(' aria-current="page"' if not popular else '')+'>Нові</a>'
                  '<a href="'+scope+'&amp;sort=active"'+(' aria-current="page"' if popular else '')+'>Обговорюють</a></nav>')
            if popular:
                out+='<small>За кількістю відповідей серед 100 останніх тем за тиждень</small>'
        prompt="Ваша відповідь" if topic else "Що обговоримо?"
        if not topic:
            out+='<details class="rt-draft"><summary>Створити тему</summary>'
        out+=('<div class="rt-compose">'+form(topic)+
              f'<textarea required maxlength="600" rows="2" aria-label="{prompt}" name="body" placeholder="{prompt}"></textarea>'
              '<small>Інші бачать псевдонім у цій темі. Для модерації Orysa зберігає зв’язок з акаунтом. Не вказуйте особистих даних.</small>'
              f'<button name="thread_action" value="publish">{"Відповісти" if topic else "Створити тему"}</button></form></div>')
    if not topic and not review:
        out+="</details>"
    if not rows:
        out+='<p class="rt-empty">'+("Скарг немає" if review else "Поки немає відповідей" if topic else "Почніть першу розмову в цьому регіоні")+'</p>'
    for row in rows[:20]:
        out+=card(row)
    if not popular and len(rows)>20:
        out+=f'<a class="rt-next" href="{base}&amp;before={rows[19]["id"]}">Показати раніші</a>'
    h._send_html(h._page(title,out+"</section>",user,body_class="regional-page"))
