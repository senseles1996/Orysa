"""Generate the offline, searchable Ukrainian Orysa motion atlas.
Run from the folder containing controls.json and available *.json chapters.
Usage: python3 catalogue.py [path-to-Orysa] [output.html]
"""
import json, sys
from pathlib import Path
from collections import Counter
base = Path.cwd()
repo = Path(sys.argv[1]) if len(sys.argv)>1 else base / "Orysa"
output = Path(sys.argv[2]) if len(sys.argv)>2 else base / "build/Orysa-Atlas.html"
output.parent.mkdir(parents=True,exist_ok=True)
sha="e4435ae5081c5c7f27eba5a4d09c50403a471ee0"
logo=(repo/"static/orysa-infinity.svg").read_text()
assert logo.startswith('<svg ') and '<script' not in logo and 'href=' not in logo
def read(name): return json.loads((base/(name+'.json')).read_text('utf-8'))
controls=read("controls")
chapters={'access':'Вхід і налаштування','content':'Стрічка й пошук','comms':'Спілкування','scenes':'Профіль і 3D'}
screens=[]
for key,chapter in chapters.items():
    if not (base/(key+'.json')).exists():
        print('Missing:',key+'.json')
        continue
    for s in read(key):
        assert all(len(row)==4 and all(isinstance(v,str) for v in row) for row in s['items']),s
        screens.append({**s,'chapter':chapter,'id':str(len(screens)+1).zfill(2)})
def embed(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')
# Only the pinned, project-owned icon and these generated curves are trusted markup.
curves=[]
for i in range(23):
    u=i/22
    path=f'M-12 {105-48*u:.1f} C105 {158+40*u:.1f} 126 {-40+125*u:.1f} 221 {75+31*u:.1f} S348 {-28+60*u:.1f} 501 {70+8*u:.1f}'
    curves.append(f'<path d="{path}" stroke="url(#beam)" stroke-width="{1.65 if i in (0,22) else .9}" opacity="{.76 if i in (0,22) else .46}"/>')
motion={
 'TAP':['Дотик','80 + 180 мс','Палець притискає кнопку до 97% розміру. Після відпускання вона повертається. Зона дотику залишається на місці.','Стан натискання показати кольором і контуром.','tap'],
 'NAV':['Перехід','180–220 мс','Мітка рухається до вибраної вкладки. Значки й підписи стоять на місці. Зберегти позицію сторінки та чернетки.','Відразу змінити активну вкладку й aria-current.','nav'],
 'SHEET':['Панель','240–320 мс','Край панелі рухається від точки відкриття. Фокус переходить усередину діалогу. Повернути його на ініціатор після закриття.','Миттєве відкриття або коротка зміна прозорості.','sheet'],
 'TOGGLE':['Перемикач','140–180 мс','Маркер проходить відстань між двома станами. Для запиту до сервера остаточний результат показати після відповіді.','Одразу оновити підпис та стан перемикача.','toggle'],
 'MEDIA':['Медіа','120–180 мс','Проявити перший декодований кадр поверх постера. Дотик міняє піктограму лише після зміни стану плеєра.','Замінити постер першим кадром без переходу. Залишити паузу й керування звуком.','media'],
 'DRAG':['Перетягування','1:1 із пальцем','Вести об’єкт разом із вказівником. Після відпускання зафіксувати позицію. Скасування повертає початкове значення.','Вимкнути інерцію. Додати стрілки чи кнопки як альтернативу жесту.','drag'],
 'SEND':['Надсилання','160–200 мс','Поява повідомлення від краю поля вводу. Виділити очікування, збій і підтвердження. Не відправляти однаковий запит повторно.','Одразу показати повідомлення та текстовий статус, помилку озвучити.','send'],
 'CALL':['Дзвінок','120–180 мс','Показувати окремо виклик, з’єднання та відновлення. Мітка пристрою відповідає фактичній доріжці. Завершення доступне без затримок.','Замінити індикатор статичним написом. Без пульсації та автозапуску пристроїв.','call'],
 'FORM':['Введення','100–160 мс','Контур позначає фокус. Помилку розмістити поруч із полем. Зберегти введене та підказати, що треба виправити.','Миттєвий фокус, доступний опис помилки, жодного тремтіння.','form'],
 'DANGER':['Підтвердження','120–180 мс','Перед незворотною дією вказати предмет, наслідки та суму за потреби. Безпечний вихід легко знайти. Результат залежить від сервера.','Статичний запит з явними підписами. Фокус на безпечній дії.','danger'],
 'SCENE':['Просторова сцена','320–480 мс','Зберегти точку уваги при вході в кімнату. Поворот і масштаб камери обмежити. Зупиняти рендер за межами екрана.','Статичний постер або фіксована камера. Змінювати ракурс лише за запитом.','scene'],
}
assert {r['motion'] for r in controls}<=set(motion)
tags=Counter(item[-1] for s in screens for item in s['items'])
html=r'''<!doctype html>
<html lang="uk" data-theme="dark">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';img-src data:;base-uri 'none';form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>Orysa · Атлас взаємодій</title>
<style>
:root{color-scheme:dark;--bg:#0d0d13;--paper:#16161f;--text:#faf9ff;--body:#d9d8e4;--dim:#aaa8be;--border:#30303e;--hi:#c7adff;--select:#2d2540;--base:#8be0c4;--conditional:#ffcb8e;--risk:#ff9fb0;--surface:#211f2d;--fade:#0d0d13f5;--ease:cubic-bezier(.16,.75,.24,1)}
:root[data-theme=light]{color-scheme:light;--bg:#faf9fd;--paper:#fff;--text:#191722;--body:#363341;--dim:#646172;--border:#dfdde7;--hi:#633cb1;--select:#efe7ff;--base:#086b54;--conditional:#8b4c00;--risk:#ae2b46;--surface:#f0edf7;--fade:#faf9fdf5}
*{box-sizing:border-box}body,h1,h2,h3,h4,p,ul{margin:0}body{background:var(--bg);color:var(--text);font:1rem/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;-webkit-font-smoothing:antialiased;overflow-wrap:anywhere}
svg{display:block;flex:none}a,button,input,select{font:inherit;color:inherit}button,select{cursor:pointer}button,select,input{background:none;border:0;margin:0;min-width:0;padding:0}button,select{min-height:44px}button{display:inline-flex;align-items:center;justify-content:center;gap:8px;text-align:left}button:disabled{opacity:.38;cursor:default}a{text-decoration:none;color:var(--hi)}a:hover{text-decoration:underline}button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid var(--hi);outline-offset:2px}button:hover:not(:disabled){color:var(--hi)}
[hidden]{display:none!important}.wrap{width:min(1392px,93%);margin-inline:auto}.row,.apart,.brand,.tabs,.find,.cols,.toggles{display:flex;align-items:center}.row{gap:.8rem}.apart{justify-content:space-between;gap:12px}.muted,.note{color:var(--dim)}.mono,code,kbd,.num{font: .82rem/1.45 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:-.015em}.num{font-variant-numeric:tabular-nums}.eyebrow{font-size:.71rem;letter-spacing:.13em;text-transform:uppercase;font-weight:700;color:var(--dim)}.skip{position:absolute;left:-5000px}.skip:focus{left:12px;top:8px;z-index:8;padding:10px;background:var(--paper)}
.top{height:68px;border-bottom:1px solid var(--border)}.brand{gap:8px;font-weight:750;font-size:1.5rem;letter-spacing:-.055em}.brand svg{width:44px}.brand small{border-left:1px solid var(--border);padding-left:17px;margin-left:9px;font-size:.92rem;letter-spacing:0;color:var(--dim);font-weight:500}.round{width:44px;border:1px solid var(--border);border-radius:50%;background:var(--paper)}.src{padding:12px 0;display:flex;align-items:center;gap:5px;color:var(--dim);font-size:.87rem}
.hero{position:relative;padding:30px 0 26px;overflow:hidden;isolation:isolate}.hero h1{font-size:clamp(2.3rem,4.1vw,4.35rem);line-height:1.07;letter-spacing:-.057em;font-weight:680}.hero h1 span{color:var(--hi)}.hero p{font-size:1rem;color:var(--dim);margin-top:11px}.hero p b{color:var(--body);font-weight:600}.hero .wave{position:absolute;right:0;width:43%;height:100%;top:0;z-index:-1;mask-image:linear-gradient(90deg,transparent,#000 20%,#000 80%,transparent)}
#bar{position:sticky;top:0;z-index:5;background:var(--fade);border-bottom:1px solid var(--border);backdrop-filter:blur(14px)}
.tabs{gap:26px;flex-shrink:0}.tabs button{height:62px;position:relative;font-weight:550;color:var(--dim)}.tabs button[aria-pressed=true]{color:var(--text)}.tabs button[aria-pressed=true]:after{content:"";position:absolute;bottom:0;left:0;right:0;height:2px;border-radius:8px;background:var(--hi);box-shadow:0 -2px 14px #bc8aff88}.tabs .num{color:var(--dim);font-size:.74rem}.tabs button[aria-pressed=true] .num{color:var(--hi)}
.find{height:44px;flex:1;min-width:0;max-width:385px;background:var(--paper);padding-left:14px;border:1px solid var(--border);border-radius:13px;gap:9px;color:var(--dim)}.find input{width:100%;height:42px;color:var(--text);outline:none}.find:focus-within{border-color:var(--hi);box-shadow:0 0 0 2px var(--select)}.find input::placeholder{color:var(--dim)}.find button{min-width:40px}.find input::-webkit-search-cancel-button{display:none}.find kbd{padding:1px 6px;border-radius:5px;border:1px solid var(--border);margin-right:10px}
.filter{padding-right:22px;text-overflow:ellipsis;font-size:.9rem;color:var(--body);max-width:194px;padding-inline:10px;border-radius:10px;background:var(--paper);border:1px solid var(--border)}.tools{flex:1;justify-content:flex-end;min-width:0}.layout{display:grid;grid-template-columns:minmax(235px,23%) minmax(0,1fr);gap:clamp(26px,3.6vw,62px);margin-top:26px;padding-bottom:50px}aside{align-self:start;position:sticky;top:calc(var(--bar,64px) + 22px);height:calc(100dvh - var(--bar,64px) - 38px);overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:var(--border) transparent;padding:0 11px 10px 1px}.nav-heading{margin:1px 9px 12px;color:var(--hi)}.nav-heading:not(:first-child){margin-top:26px}
#nav button{width:100%;text-align:left;justify-content:flex-start;border-radius:10px;line-height:1.3;font-size:.92rem;padding:10px 11px;gap:11px;color:var(--body);transition:background .16s}#nav button .code{font-family:ui-monospace,monospace;color:var(--dim);font-size:.77rem;flex:none}#nav button .count{margin-left:auto;color:var(--dim);font-variant-numeric:tabular-nums;font-size:.79rem}#nav button:hover{background:var(--paper);color:var(--text)}#nav button[aria-current]{background:var(--select);color:var(--text);font-weight:600}#nav button[aria-current] .code,#nav button[aria-current] .count{color:var(--hi)}
#book{min-width:0}#book:focus{outline:0}.brief{line-height:1.5;font-size:.94rem;color:var(--body);margin-top:7px;max-width:90ch}.legend{font-size:.84rem;color:var(--dim);line-height:1.55;display:flex;gap:8px 18px;flex-wrap:wrap;align-items:center;padding:15px 0}.legend .status{margin-right:4px}.status{font-size:.8rem;font-weight:550;line-height:1.4;display:inline-flex;align-items:center;gap:7px;color:var(--hi)}.status:before{content:'';display:inline-block;width:6px;height:6px;background:currentColor;border-radius:50%;flex:none}.s0{color:var(--base)}.s1{color:var(--conditional)}.status.s1:before{border-radius:1px;transform:rotate(45deg)}.status.s2:before{border-radius:50%;background:transparent;border:1.5px solid currentColor}
#screen{padding-top:18px;border-top:1px solid var(--border)}.chapter{display:flex;align-items:center;gap:14px;justify-content:space-between}.chapter .eyebrow{color:var(--hi)}h2{font-size:clamp(1.65rem,2.6vw,2.3rem);line-height:1.18;font-weight:650;letter-spacing:-.04em}.route{color:var(--dim);margin-top:10px;display:block}.route::before{content:"";display:inline-block;width:15px;height:1px;vertical-align:middle;background:var(--hi);margin-right:8px}
.pair{display:flex;align-items:center;gap:6px;flex:none}.pair button{width:44px;border-radius:50%;border:1px solid var(--border)}.pair i{font-style:normal;color:var(--dim);font-size:.82rem}
.rows{margin-top:23px}.cols{display:grid;grid-template-columns:minmax(0,24fr) minmax(0,38fr) minmax(0,38fr);gap:clamp(14px,2.2vw,36px);align-items:start}.cols>div{min-width:0}.cols.head{font-size:.72rem;color:var(--dim);text-transform:uppercase;font-weight:600;letter-spacing:.1em;padding:0 0 11px}.cols.entry{border-top:1px solid var(--border);padding-block:19px;font-size:.95rem;line-height:1.53;color:var(--body)}.entry h3{font-size:1rem;font-weight:620;line-height:1.38;color:var(--text);letter-spacing:-.012em;margin-bottom:8px}.entry .move{color:var(--body)}.movement,.move b{color:var(--hi)}.move b{font-weight:550}.mobilelabel{display:none}.cols.reg{grid-template-columns:minmax(0,28fr) minmax(0,38fr) minmax(0,34fr)}.reg .source-link{display:inline-flex;align-items:flex-start;gap:4px;padding:6px 0;min-height:42px}.reg .source-link svg{margin-top:1px}.reg .mono{font-size:.81rem}.reg .linkbtn{color:var(--hi);font-size:.81rem;padding-inline:6px;min-height:44px;text-align:left}.scope{color:var(--dim);display:block}.kind{font-size:.8rem;color:var(--dim)}.kind b{color:var(--hi);font-weight:550}.pager{border-top:1px solid var(--border);padding-top:18px;margin-top:6px}.pager button{min-width:44px;color:var(--hi)}.pager button:last-child{text-align:right}.pager .num{white-space:nowrap}.empty{padding:34px 0}.empty p{color:var(--dim);padding:8px 0 16px}.solid{color:var(--text);background:var(--select);padding:9px 17px;border-radius:12px}
#jump{display:none}.sub{font-size:.87rem;color:var(--dim);margin-top:6px}.results{font-size:.82rem;color:var(--hi);padding:0 0 12px}.motionview{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:28px;margin:24px 0}.motionview h3{margin:20px 0 6px;font-size:1rem}.motionview p{color:var(--body);font-size:.97rem}.sample{position:relative;display:grid;place-items:center;min-height:255px;border:1px solid var(--border);border-radius:20px;background:radial-gradient(ellipse at center,var(--select),transparent 74%),var(--paper);overflow:hidden}.demo{width:84%;height:145px;display:grid;place-items:center;position:relative;overflow:hidden}.sample .play{margin-bottom:12px;color:var(--hi);font-size:.92rem}.sample .play svg{height:17px;width:17px}.chip{display:flex;justify-content:center;align-items:center;background:var(--hi);color:var(--bg);font-weight:600;font-size:.95rem;border-radius:16px;padding:15px 26px;gap:10px}.track{width:min(100%,230px);height:50px;border:1px solid var(--border);background:var(--bg);position:relative;border-radius:14px;display:flex;align-items:center;justify-content:space-around;color:var(--body)}.tracer{position:absolute;width:32%;height:3px;background:var(--hi);bottom:0;left:1px;border-radius:6px}.switch{background:var(--hi);width:74px;border-radius:28px;display:flex;padding:6px}.switch i{border-radius:50%;display:block;width:31px;height:31px;background:var(--bg);margin-left:auto}.sheet{height:128px;align-self:end;background:var(--paper);border:1px solid var(--border);width:88%;border-radius:18px 18px 0 0;display:flex;flex-direction:column;align-items:center;gap:17px;padding-top:10px}.sheet:before{content:'';width:40px;height:4px;background:var(--dim);border-radius:10px}.sheet i{height:7px;width:65%;background:var(--border);border-radius:5px}.ball{width:95px;height:95px;border-radius:50%;background:radial-gradient(circle at 34% 29%,#f9e1ff,#b497ff 29%,#7743ed 47%,#240f63 72%,#be9afb 98%);box-shadow:0 15px 35px #9058ff30}.motionview .danger{background:var(--risk)}.sticky-action{display:inline-flex;color:var(--hi);font-size:.91rem;min-height:44px;align-items:center;gap:6px}
@media(min-width:1020px){#bar .wrap{min-height:66px}.tabs button{height:66px}}
@media(max-width:1019px){#bar .wrap{align-items:stretch;flex-direction:column;gap:8px;padding-bottom:9px}.tools{justify-content:stretch}.find{max-width:none}.tabs button{height:48px}.layout{margin-top:18px}.cols{gap:15px}.hero .wave{width:36%}}
@media(max-width:790px){.wrap{width:91%}.layout{display:block;margin-top:14px}aside{display:none}#jump{display:block;width:100%;max-width:none;background:var(--paper);border-radius:12px;font-size:.92rem;height:43px;margin:0 auto}.top{height:58px}.hero{padding:22px 0 20px}.hero .wave{width:39%;opacity:.7}.hero p{font-size:.9rem}.brand small{display:none}.motionview{grid-template-columns:1fr}.cols.entry{font-size:.95rem}.nav-heading{margin-top:0}.chapter{gap:6px}.chapter .pair{display:none}.tabs{gap:20px}.legend{padding:12px 0;gap:4px 13px}.find kbd{display:none}.motionview p{max-width:60ch}#screen{padding-top:17px}.eyebrow{font-size:.69rem}.filter{font-size:.86rem}.tabs button{font-size:.94rem}.pager button svg{width:17px}.pager button{font-size:.9rem}.sample{min-height:220px}}
@media(max-width:615px){.hero h1{font-size:clamp(1.94rem,8.1vw,2.55rem)}.hero .wave{width:33%;top:-6px;height:75%}.tabs{justify-content:space-between;gap:7px}.tabs button{gap:5px}.tabs .num{font-size:.7rem}.tools{gap:8px}.top .src{font-size:.78rem}.filter{max-width:38%;padding:0 18px 0 8px}.hero p{font-size:.86rem}.find{padding-left:9px;gap:7px}.find input::placeholder{font-size:.91rem}.legend{font-size:.78rem}.brief{font-size:.9rem}.cols.head,.cols.head.reg{display:none}.cols,.cols.reg{display:flex;flex-direction:column}.cols.entry{gap:10px;padding:18px 0}.entry h3{margin:0;flex:1;font-size:1.08rem}.who{display:flex;align-items:baseline;width:100%;gap:10px}.mobilelabel{display:block;font-size:.72rem;letter-spacing:.06em;font-weight:600;text-transform:uppercase;margin-bottom:4px;color:var(--hi)}.rows{margin-top:17px}.move{color:var(--body);border-left:2px solid var(--hi);padding:0 0 0 13px}.reg .source-link{padding:10px 0}.reg .scope{display:none}.reg .who{display:block}.reg .kind{margin-top:3px}.hero .wave{mask-image:linear-gradient(90deg,transparent,#000 65%,transparent)}.reg .linkbtn{min-height:44px}.pager{align-items:flex-start}.pager .num{display:none}.status{font-size:.78rem}.chapter{margin-bottom:10px}.route{font-size:.76rem;margin-top:8px}.top .row{gap:.45rem}}
@media(max-width:370px){.tabs .num{display:none}.tabs button{font-size:.9rem}.find svg{width:15px}.hero .wave{opacity:.28}.src .mono{display:none}.hero p{font-size:.8rem}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
@media print{#bar,header,aside,.pager,.pair,.play,.hero .wave,.tools,#jump,.sticky-action{display:none!important}.layout{display:block}body{color:black;background:white}.cols.entry{break-inside:avoid}}
</style>
<body>
<a class="skip" href="#book">До вмісту</a>
<header class="wrap apart top"><div class="brand">@@LOGO@@orysa <small>Дизайн застосунку</small></div><div class="row"><a class="src" href="https://github.com/senseles1996/Orysa/tree/@@SHA@@" target="_blank" rel="noopener noreferrer">GitHub <span class="mono">e4435ae</span><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 18 18 6M6 6H18V18"/></svg></a><button id="theme" class="round" aria-label="Світла тема"></button></div></header>
<div class="wrap hero">
<h1>Атлас <span>взаємодій</span></h1>
<p>@@STATS@@</p>
<svg aria-hidden="true" class="wave" viewBox="0 0 500 158" preserveAspectRatio="none" fill="none"><defs><linearGradient id="beam"><stop stop-color="#7753e3"/><stop offset=".49" stop-color="#d6b8ff"/><stop offset="1" stop-color="#8d66ff"/></linearGradient></defs>@@CURVES@@</svg>
</div>
<section id="bar" aria-label="Керування атласом"><div class="wrap apart">
<nav class="tabs" aria-label="Подання"><button data-view="flows">Сценарії <span class="num">@@N@@</span></button><button data-view="registry">Реєстр <span class="num">@@R@@</span></button><button data-view="movement">Рух <span class="num">11</span></button></nav>
<div class="row tools"><div class="find"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><input type="search" id="q" aria-label="Пошук в усьому атласі" placeholder="Пошук в атласі" autocomplete="off" spellcheck="false"><kbd id="kbd">/</kbd><button hidden id="clear" aria-label="Очистити пошук">✕</button></div><select id="filter" class="filter" aria-label="Фільтрувати"></select></div>
<select id="jump" class="filter" aria-label="Зміст"></select>
</div></section>
<div class="wrap layout">
<aside aria-label="Зміст"><nav id="nav"></nav></aside>
<main id="book" tabindex="-1"><div id="results" class="results" role="status" aria-live="polite"></div><div id="notes"></div><div id="screen"></div><div id="pager" class="pager apart"></div></main>
</div>
<noscript><div class="wrap">Щоб відкрити інтерактивний атлас, запустіть цей HTML-файл у браузері з JavaScript. Підключення до мережі потрібне лише для перегляду коду на GitHub.</div></noscript>
<script>
const screens=@@SCREENS@@, registry=@@CONTROLS@@, motion=@@MOTION@@;
const $=id=>document.getElementById(id),el=(tag,cls='',value='')=>{const n=document.createElement(tag);if(cls)n.className=cls;n.textContent=String(value);return n};
const icons={sun:'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.3 1.3m11.4 11.4L19 19M5 19l1.3-1.3M17.7 6.3 19 5M17 12a5 5 0 1 0-10 0 5 5 0 0 0 10 0',moon:'M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z',back:'m15 6-6 6 6 6',next:'m9 6 6 6-6 6',ext:'M6 18 18 6M6 6H18V18',play:'M7 4v16l13-8Z',sound:'M5 10v4m5-9v14m5-12v10m5-7v4',send:'M3 3 21 12 3 21l3-9-3-9Zm3 9h15',home:'M3 10l9-7 9 7v11h-6v-7H9v7H3Z',chat:'M21 11a9 8 0 0 1-9 8H7l-4 2 1-6a9 8 0 1 1 17-4Z',user:'M16 8a4 4 0 1 0-8 0 4 4 0 0 0 8 0ZM4 21a8 6 0 0 1 16 0',check:'m4 12 5 5L20 6'};
function icon(name){const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path');for(const [k,v]of Object.entries({viewBox:'0 0 24 24',width:20,height:20,fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))s.setAttribute(k,v);p.setAttribute('d',icons[name]);s.append(p);return s}
const button=(cls,text,fn)=>{const b=el('button',cls,text);b.onclick=fn;return b};
const btns=[...document.querySelectorAll('[data-view]')],modes=['flows','registry','movement'],q=$('q'),filter=$('filter'),jump=$('jump'),nav=$('nav'),screenPanel=$('screen'),reduce=matchMedia('(prefers-reduced-motion: reduce)');
function theme(dark){const n=$('theme');document.documentElement.dataset.theme=dark?'dark':'light';n.replaceChildren(icon(dark?'sun':'moon'));n.title=dark?'Світла тема':'Темна тема';n.setAttribute('aria-label',n.title);n.onclick=()=>theme(!dark)}
theme(true);
const tags=['База','Умовно','Ідея'];
function status(label){return el('span','status s'+tags.indexOf(label),label)}
function accent(text){const box=el('div','move');box.append(el('span','mobilelabel','Рух і стани'));for(const word of text.split(/(\d+(?:[.,–−-]\d+)?\s?(?:мс|px|кадрів|Гц|fps|°|%|с\b))/g))box.append(/^\d/.test(word)&&word.length<22?el('b','',word):document.createTextNode(word));return box}
const kind={input:'Поле',button:'Кнопка',form:'Форма',a:'Посилання',select:'Список',summary:'Розділ',textarea:'Текстове поле',gesture:'Жест',video:'Відео',audio:'Аудіо',canvas:'Полотно'};
const norm=s=>String(s).toLocaleLowerCase('uk').replace(/['’ʼ]/g,'').replace(/[-‑–]/g,'-');
const domains=[...new Set(registry.map(x=>x.group))];
const datasets=[screens.map(s=>({...s,meta:norm([s.title,s.goal,s.route,s.chapter]),records:s.items.map(row=>({tag:row[3],row,key:norm(row)}))})),
domains.map((title,i)=>({id:'r'+i,title,chapter:'Розділи коду',meta:norm(title),records:registry.filter(x=>x.group===title).map(row=>({tag:row.motion,row,key:norm([...Object.values(row),kind[row.kind.split(':')[0]],motion[row.motion][0]])}))})),
Object.entries(motion).map(([id,row])=>({id,title:row[0],chapter:'Типи руху',meta:norm(id),records:[{tag:id,row,key:norm(row)}]}))];
let view=screens.length?0:1,available=[],chosen='',filterTag='',timer;
const totals=d=>d.reduce((s,x)=>s+x.records.length,0);
function matched(idx,words,tag){
 const matched=[];
 for(const item of datasets[idx]){
   const needed=words.filter(w=>!item.meta.includes(w)),records=item.records.filter(r=>(!tag||r.tag===tag)&&needed.every(w=>r.key.includes(w)));
   if(records.length) matched.push({...item,records});
 }
 return matched
}
function reset(){q.value='';filter.value='';refresh();goToBook();q.focus({preventScroll:true})}
function setView(n,tag='',id='',clear=false,scroll=false){
 view=n;chosen=id;if(clear)q.value='';
 filter.hidden=n===2;filter.replaceChildren(new Option(n===1?'Увесь рух':'Усі статуси',''));
 for(const key of n===1?Object.keys(motion):tags)filter.add(new Option(n===1&&window.innerWidth>615?key+' · '+motion[key][0]:key,key));
 filter.value=tag;filter.setAttribute('aria-label',n===1?'Тип руху':'Статус дії');
 refresh();if(scroll)goToBook()
}
function goToBook(){const y=document.querySelector('.hero').getBoundingClientRect().bottom+window.scrollY;window.scrollTo({top:y,behavior:'instant'});$('book').focus({preventScroll:true})}
function select(id){chosen=id;drawNav();draw();goToBook()}
function refresh(){
 const words=norm(q.value.trim()).split(/\s+/).filter(Boolean);
 filterTag=filter.value;const stats=datasets.map((d,i)=>matched(i,words,i===view?filterTag:''));
 available=stats[view];
 btns.forEach((b,i)=>{b.querySelector('.num').textContent=i===0?stats[i].length:totals(stats[i]);b.setAttribute('aria-pressed',i===view)});
 $('clear').hidden=!q.value;$('kbd').hidden=!!q.value;
 const results=$('results');results.hidden=!words.length&&!filterTag;
 results.textContent='Збігів у поданні — '+totals(available)+(view!==2?' · Розділів — '+available.length:'');
 if(!available.some(s=>s.id===chosen))chosen=available[0]?.id||'';
 drawNav();draw();updateBar();
}
function updateBar(){document.documentElement.style.setProperty('--bar',$('bar').offsetHeight+'px')}
function drawNav(){
 const position=nav.parentElement.scrollTop;nav.replaceChildren();jump.replaceChildren();jump.hidden=!available.length;
 let group='',holder;
 for(const d of available){
  if(d.chapter!==group){group=d.chapter;nav.append(el('h3','eyebrow nav-heading',group));holder=el('optgroup');holder.label=group;jump.append(holder)}
  const n=button('','',()=>select(d.id));
  if(view!==1)n.append(el('span','code',d.id));n.append(el('span','',d.title));if(view!==2)n.append(el('span','count',d.records.length));
  if(d.id===chosen)n.setAttribute('aria-current','page');nav.append(n);
  holder.append(new Option((view===1?'':d.id+' · ')+d.title,d.id));
 }
 jump.value=chosen;
 const panel=nav.parentElement;panel.scrollTop=position;
 const active=nav.querySelector('[aria-current]');
 if(active&&panel.offsetHeight){
   const dy=active.offsetTop-panel.scrollTop;
   if(dy<0||dy+active.offsetHeight>panel.clientHeight)panel.scrollTop=active.offsetTop-30;
 }
}
const notes=$('notes');
function explain(){
 notes.replaceChildren();
 if(view===0){
  notes.append(el('p','brief','Статус стосується самої дії. Рух, деталі поведінки й обробку помилок запропоновано для оновлення Orysa.'));
  const wrap=el('div','legend');
  ['дія є в коді','залежить від доступу чи пристрою','потрібна розробка'].forEach((s,i)=>{const v=el('span');v.append(status(tags[i]),' '+s);wrap.append(v)});notes.append(wrap)
 }else{
  const p=el('p','brief',view===1?registry.length.toLocaleString('uk')+' записів у коді e4435ae охоплюють шаблони кнопок, полів, жестів та інших елементів. Один шаблон може повторюватися у сотнях дописів.':'Для кожного типу дії наведено приклад і варіант зі зменшеним рухом. Точний час конкретного переходу дивись у сценаріях.');
  const n=el('p','sub',view===1?'Форми й кнопки враховано окремо, разом з умовними діями. Декор і службові поля пропущено. Код руху відкриває приклад. GitHub потребує мережі.':'Демонстрації працюють локально. Вони не вмикають камеру, не надсилають дані й не виконують операцій з акаунтом.');n.style.marginBottom='17px';notes.append(p,n)
 }
}
function addHead(labels,reg){const head=el('div','cols head'+(reg?' reg':''));head.setAttribute('aria-hidden','true');for(const l of labels)head.append(el('div','',l));head.lastChild.classList.add('movement');return head}
function draw(){
 explain();screenPanel.replaceChildren();const pager=$('pager');pager.replaceChildren();pager.hidden=!chosen;
 if(!chosen){
   const box=el('div','empty');box.append(el('h2','','Збігів не знайдено'),el('p','','Спробуй коротший запит, інший фільтр або переглянь збіги в сусідніх поданнях.'),button('solid','Скинути пошук і фільтр',reset));screenPanel.append(box);return
 }
 const ix=available.findIndex(v=>v.id===chosen),d=available[ix],head=el('div','chapter');
 const prev=available[ix-1],next=available[ix+1],index=el('span','num',(ix+1)+' / '+available.length);
 function direction(obj,fwd,compact){
   const b=button('',compact?'':obj?.title||'',()=>select(obj.id));b.disabled=!obj;b.setAttribute('aria-label',(fwd?'Далі':'Назад')+(obj?' · '+obj.title:''));b[fwd?'append':'prepend'](icon(fwd?'next':'back'));return b
 }
 head.append(el('div','eyebrow',d.chapter+(view===1?'':'  /  '+d.id)));const pair=el('div','pair');pair.append(direction(prev,false,true),direction(next,true,true));head.append(pair);
 screenPanel.append(head,el('h2','',d.title));
 pager.append(direction(prev,false,false),index,direction(next,true,false));
 if(view===2){showMotion(d);return}
 if(view===0)screenPanel.append(el('p','brief',d.goal),el('code','route',d.route));
 const list=el('div','rows');
 list.append(addHead(view===0?['Елемент','Як працює','Рух і стани']:['Елемент','Дія або маршрут','Код і рух'],view===1));
 for(const it of d.records){
  const entry=el('article','cols entry'+(view===1?' reg':'')),who=el('div','who');
  if(view===0){
    const [name,behavior,movement,tag]=it.row;who.append(el('h3','',name),status(tag));entry.append(who,el('div','',behavior),accent(movement))
  }else{
    const r=it.row,source=el('div','source'),a=el('a','source-link mono',r.file+'#L'+r.line),action=el('div','',r.action);
    a.href='https://github.com/senseles1996/Orysa/blob/@@SHA@@/'+r.file+'#L'+r.line;a.target='_blank';a.rel='noopener noreferrer';a.append(icon('ext'));
    who.append(el('h3','',r.label),el('div','kind',kind[r.kind.split(':')[0]]+' · '+r.kind));if(r.note)action.append(el('p','sub',r.note));
    const demo=button('linkbtn mono',r.motion+' ›',()=>setView(2,'',r.motion,true,true));demo.title='Зразок руху · '+motion[r.motion][0];source.append(el('div','scope mono',r.scope),a,demo);entry.append(who,action,source)
  }
  list.append(entry)
 }
 screenPanel.append(list)
}
function showMotion(d){
 const [title,time,txt,alt,type]=d.records[0].row,box=el('div','motionview'),right=el('div'),left=el('div','sample'),demo=el('div','demo');
 demo.setAttribute('aria-hidden','true');left.append(demo);
 right.append(el('span','mono movement',time),el('h3','','Звичайний режим'),el('p','',txt),el('h3','','Зменшений рух'),el('p','',alt));
 box.append(left,right);screenPanel.append(box);
 let t=el('div','chip'),frames=[{transform:'scale(1)'},{transform:'scale(.97)',offset:.35},{transform:'scale(1)'}],duration=220;
 if(type==='nav'){
  const track=el('div','track');t=el('i','tracer');track.append(icon('home'),icon('chat'),icon('user'),t);demo.append(track);frames=[{transform:'translateX(0)'},{transform:'translateX(102%)'}];
 }else if(type==='toggle'){
  const track=el('div','switch');t=el('i');track.append(t);demo.append(track);frames=[{transform:'translateX(-100%)'},{transform:'translateX(0)'}];duration=180
 }else{
  demo.append(t);
  switch(type){
   case 'sheet':t.className='sheet';t.append('Поділитися',el('i'),el('i'));frames=[{transform:'translateY(95%)',opacity:.2},{transform:'translateY(0)',opacity:1}];duration=310;break;
   case 'scene':t.className='ball';frames=[{transform:'scale(.65) translateY(18px)'},{transform:'scale(1) translateY(0)'}];duration=460;break;
   case 'drag':t.className='ball';t.style.width=t.style.height='46px';frames=[{transform:'translateX(-68px)'},{transform:'translateX(68px)'}];duration=540;break;
   case 'tap':t.append('Готово',icon('check'));break;
   case 'send':t.append('Привіт!',icon('send'));frames=[{transform:'translateY(15px)',opacity:0},{transform:'translateY(0)',opacity:1}];duration=185;break;
   case 'call':t.append(icon('sound'),'На зв’язку');frames=[{opacity:.35},{opacity:1}];duration=160;break;
   case 'form':t.className='track';t.append('@orysa');frames=[{boxShadow:'0 0 0 0 transparent'},{boxShadow:'0 0 0 3px var(--hi)'}];duration=140;break;
   case 'danger':t.classList.add('danger');t.append('Видалити допис');frames=[{opacity:0},{opacity:1}];duration=170;break;
   case 'media':t.append(icon('play'),'Відтворити');frames=[{opacity:0},{opacity:1}];duration=160;break;
  }
 }
 const play=button('play','Відтворити рух',()=>{
   if(reduce.matches||!t.animate)return;
   for(const a of t.getAnimations())a.cancel();
   t.animate(frames,{duration,easing:type==='drag'?'linear':'cubic-bezier(.22,.72,.22,1)',fill:'forwards'})
 });play.prepend(icon('play'));
 if(reduce.matches||!t.animate){play.disabled=true;play.textContent='Статичний перегляд'}
 left.append(play);const go=button('sticky-action','Перейти до реєстру · '+registry.filter(x=>x.motion===d.id).length,()=>setView(1,d.id,'',true,true));go.append(icon('next'));screenPanel.append(go)
}
btns.forEach((b,i)=>b.onclick=()=>setView(i,'','',false,true));jump.onchange=()=>select(jump.value);filter.onchange=()=>{refresh();goToBook()};
q.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>{refresh();if(window.scrollY>0)window.scrollTo(0,document.querySelector('.hero').getBoundingClientRect().bottom+window.scrollY)},65)};
$('clear').onclick=()=>{q.value='';refresh();goToBook();q.focus({preventScroll:true})};
document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&e.target!==q){e.preventDefault();q.focus();q.select()}if(e.key==='Escape'&&e.target===q){q.value='';refresh()}});
if(window.ResizeObserver)new ResizeObserver(updateBar).observe($('bar'));
reduce.addEventListener?.('change',()=>{if(view===2)draw()});setView(view)
</script></body></html>'''
def plural(n,forms):
    return forms[2] if 11<=n%100<=14 else forms[0] if n%10==1 else forms[1] if n%10 in (2,3,4) else forms[2]
count=sum(tags.values())
stats=f'<b>{count}</b> {plural(count,("дія","дії","дій"))} та {plural(count,("стан","стани","станів"))} · <b>{len(controls):,}</b> записів у коді · <b>11</b> типів руху'.replace(',',' ')
for token,val in {'LOGO':logo,'SHA':sha,'CURVES':''.join(curves),'N':str(len(screens)),'R':str(len(controls)),'STATS':stats,'MOTION':embed(motion),'CONTROLS':embed(controls),'SCREENS':embed(screens)}.items():
    html=html.replace('@@'+token+'@@',val)
output.write_text(html,encoding='utf-8')
print(len(screens),tags,count,len(controls),output,output.stat().st_size)
