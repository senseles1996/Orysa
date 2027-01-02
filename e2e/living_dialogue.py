"""Local, synthetic chat. Run with Playwright and optional CHROMIUM_PATH."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'static'
HTML = """<!doctype html><html lang="uk"><meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<style>body{margin:0}main{padding:8px}header{height:48px}form{position:fixed;bottom:0}
.bubble-row{display:flex;margin:10px}.mine{justify-content:end}
.bubble{position:relative;padding:12px;border-radius:20px;background:#eee}
p{margin:0}dialog{width:90%;box-sizing:border-box;max-height:92vh}
</style><body class="direct-chat"><main><header class="conversation-head">
<span class="chat-portrait"></span></header>
<section class="conversation" data-cat-user="7" data-inbox-id="3" data-poll-user="4"></section>
<form class="message-form"><input id="reply-box"></form><dialog class="chat-tools"></dialog></main>"""


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        page = browser.new_page(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(4500)
        page.route('**/*', lambda r: r.fulfill(content_type='text/html', body=HTML))
        page.goto('https://fixture.invalid/')
        page.add_style_tag(path=ROOT / 'chat-moments.css')
        source = (ROOT / 'chat-moments.js').read_text()
        page.add_script_tag(content=source.replace('  let latest = Number(box.dataset.lastId)',
            '  window.probe={understand,stories,animals,draw,catalog,index,match,languages,habit,habits}; let latest = Number(box.dataset.lastId)'))
        page.evaluate("""() => {
          const {understand,stories,animals,draw,catalog,index,match,languages,habit,habits}=probe;
          const test=(ok,n)=>{if(!ok)throw Error(n)};
          test(index.size===512 && catalog.every(s=>s.words.every(w=>match(w)===s)), 'legacy');
          const sequence=(lines,step=900,same=false)=>{
            let prior, out=[];
            lines.forEach((line,i)=>{
              const side=same?0:i%2,time=i*step;
              const result=understand(line,prior,side,time);
              out.push(result.scene?.id);
              prior=result.cue?{side,id:result.cue.id,time,depth:result.depth||0,
                started:result.started??time,intent:result.intent}:null;
            });
            return out.slice(1).join(',');
          };
          test(new Set(languages.map(row=>row[0])).size===40,'language count');
          for (const row of languages) {
            const [lang,hi,thanks,night,morning,love,miss,too,check,good,bad,care,sorry,coffee,yes,no]=row;
            test(row.length===16,lang);
            for(const [i,w] of [hi,thanks,night,morning,love,miss,sorry].entries())
              test(understand(w,null,0,0).cue?.id===['wave','thanks','night','sun','love','miss','hmm'][i],lang+w);
            test(sequence([hi,hi])==='helloBack',lang+' wave');
            test(sequence([love,too])==='echo',lang+' love');
            test(sequence([miss,too])==='reunion',lang+' miss');
            test(sequence([check,good])==='goodDay',lang+' fine');
            test(sequence([check,bad,care,thanks])==='roughDay,listen,gratitude',lang+' care');
            test(sequence([coffee,yes])==='acceptCoffee',lang+' coffee');
            test(!sequence([coffee,no]),lang+' refusal');
          }
          test(understand('Щиро дякуую',null,0,0).cue?.id==='thanks','typo');
          test(!sequence(['Хочеш кави?','Yess']),'no approximate yes');
          for(const [lines,expected] of [
            [['Cómo estás?', 'Так собі','我在你身边','شكرا'],'roughDay,listen,gratitude'],
            [['おはよう','Привіт'],''],[['¿Quieres café?', 'نعم'],'acceptCoffee'],
            [['Як ти?', 'Норм'],'goodDay'],[['Привіт','Hi!'],'helloBack'],
            [['Я хвилююся','Я поруч','Мені вже краще'],'listen,ease'],
            [['Я нервую','Я слухаю','Досі хвилююся','Я поруч'],'listen,steady,listen'],
            [["I'm nervous","I'm here","Still worried"],'listen,steady'],
            [['У мене вийшло','Вітаю','Це наша перемога'],'proud,shareWin'],
            [['Я нервую','Мені вже краще'],''],
            [['Я нервую','Стоп','Я поруч'],','],
            [['Може, випʼємо кави разом?', 'Так!', 'Ось тобі', 'Ого, яка смачна!'],'acceptCoffee,serve,savour'],
            [['Потанцюємо?', 'Так!'],'acceptDance'],[['Можна тебе обійняти?', 'Так!'],'acceptHug'],
            [['Зіграємо у футбол?', 'Так!'],'kickoff'],[['Зіграємо у футбол?', 'Так, але завтра'],''],
            [['Я так за тобою скучила сьогодні','Я теж дуже'],'reunion'],
            [['Я сьогодні просто без сил','Можеш на мене розраховувати'],'rest'],
            [['Скажи, де ти зараз?', 'Я у дорозі, буду за 5 хв', 'Вже чекаю'],'onway,arrived'],
            [['Do you want coffee?', 'Sure!'],'acceptCoffee'],[['Shall we dance?', 'Maybe later'],''],
            [['Я тебе кохаю', 'Я теж, але не зараз'],''],[['Ти де?', 'За вікном дощ'],''],
            [['Доброго ранку','Де моя кава?','Тримай','Гаряча!'],'brew,serve,steam'],
            [['Morning','My coffee?','Here you go','Too hot!'],'brew,serve,steam'],
            [['Ти де?','Вже їду','Чекаю'],'onway,arrived'],
            [['Дай пас','Лови','Гол!'],'assist,score'],
            [['Не можу заснути','Я поруч'],'rest'],[['Вибач','Все добре'],'peace'],
            [['Мені холодно','Обіймаю'],'blanket'],[['Вже їду','Чекаю'],'arrived'],
            [['Сумую','Я теж'],'reunion'],[['Люблю','Я теж'],'echo'],
            [['Tęsknię','Ja też'],'reunion'],[['Я устал','Я рядом'],'rest'],
            [['Сумую','Про роботу','Я теж'],','],[['Привіт','Я теж'],'']
          ]) test(sequence(lines)===expected,lines);
          test(!sequence(['Люблю','Я теж'],61000),'expiry');
          test(!sequence(['Люблю','Я теж'],200,true),'speaker');
          for(const raw of ['Не люблю','Я більше не люблю тебе','Не хочу обіймів','Не смішно',
              'I do not love you','Я люблю каву','Сумую, він помер','«Люблю»','Стоп'])
            test(!understand(raw,null,0,0).cue,raw);
          const el=document.createElement('span');
          for(const a of animals.slice(1))for(const scene of catalog){
            draw(el,scene.id,a,true);
            test(el.dataset.animal===a && el.querySelector('.lw-mouth') &&
              el.querySelectorAll('.lw-gesture').length===2,a+scene.id);
          }
          document.body.append(el);
          for(const a of animals.slice(1)){
            draw(el,'wave',a,true);
            habit(el);
            test(el.querySelector(habits[a][1]).getAnimations().some(x=>x.id==='lw-habit'),a+' habit');
          }
          el.remove();
          document.querySelector('dialog').showModal();
        }""")
        page.locator('summary').click()
        choices = page.locator('label select')
        choices.nth(2).select_option('panda')
        choices.nth(3).select_option('bruno')
        page.locator('.lw-preview').click()
        for width in [320,390,430]:
            page.set_viewport_size({'width':width,'height':844})
            assert page.locator('.lw-deck').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        for option in page.locator('.lw-deck option').evaluate_all('opts=>opts.map(o=>o.value)'):
            page.select_option('.lw-deck select',option)
            assert page.locator('.lw-stage [data-duet="'+option+'"]').count()==2
        page.evaluate("document.querySelector('dialog').close()")

        def say(i, text):
            page.evaluate("""([id,text])=>{
              const box=document.querySelector('.conversation');
              const row=document.createElement('div');
              row.className='bubble-row bubble-new'+(id%2?' mine':'');
              row.id='msg-'+id;
              row.innerHTML='<div class="bubble"><p></p></div>';
              row.querySelector('p').textContent=text;
              box.append(row);
              box.dataset.lastId=id;
              box.dispatchEvent(new CustomEvent('chatack'));
            }""", [i,text])
            page.wait_for_timeout(520)
        for i,(line,duet) in enumerate([('Доброго ранку',''),('Де моя кава?','brew'),
                                         ('Тримай','serve'),('Гаряча!','steam')],1):
            say(i,line)
            if duet:
                assert page.locator('.moment-word[data-duet="'+duet+'"]').count()==2, duet
                assert page.locator('.mine [data-animal=panda]').count()==1
                assert page.locator('.bubble-row:not(.mine) [data-animal=bruno]').count()==1
        page.wait_for_timeout(550)
        assert page.locator('.lw-token').evaluate("e=>e.getAnimations().some(a=>a.id==='lw-flight')")
        say(5,'Стоп')
        assert not page.locator('.moment-word').count()
        page.emulate_media(reduced_motion='reduce')
        say(6,'Гол!')
        assert not page.locator('.moment-word').count()
        assert not errors, errors
        browser.close()
        print('Dialogue, safety, character rigs, previews and live exchanges passed')


if __name__ == '__main__':
    run()
