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
        page.add_script_tag(path=ROOT / 'chat-moments.world.js')
        page.add_script_tag(path=ROOT / 'chat-moments.games.js')
        source = (ROOT / 'chat-moments.js').read_text()
        page.add_script_tag(content=source.replace('  let latest = Number(box.dataset.lastId)',
            '  window.probe={understand,stories,animals,draw,catalog,index,match,languages,habit,habits,translations,moods,quick,recall,saveTraits,personality,remember,memoryKey,dialoguesFor,scriptFor,emotionWords,emotionalWord,world}; let latest = Number(box.dataset.lastId)'))
        page.evaluate("""() => {
          const {understand,stories,animals,draw,catalog,index,match,languages,habit,habits,translations,moods,quick,recall,saveTraits,personality,remember,memoryKey,dialoguesFor,scriptFor,emotionWords,emotionalWord,world}=probe;
          const test=(ok,n)=>{if(!ok)throw Error(n)};
          test(index.size===512 && catalog.every(s=>s.words.every(w=>match(w)===s)), 'legacy');
          const sequence=(lines,step=900,same=false)=>{
            let prior, out=[];
            lines.forEach((line,i)=>{
              const side=same?0:i%2,time=i*step;
              const result=understand(line,prior,side,time);
              out.push(result.scene?.id);
              prior=result.cue?{side,id:result.cue.id,time,depth:result.depth||0,
                started:result.started??time,intent:result.intent,thread:result.thread}:null;
            });
            return out.slice(1).join(',');
          };
          test(stories.length===200 && new Set(stories.map(s=>s.id)).size===200,'200 stories');
          test(new Set(stories.map(s=>s.uaCue)).size===200,'unique prompts');
          test(moods.length===100 && new Set(quick.flat().map(s=>s.mood.uk)).size===100,'100 used emotions');
          test(new Set(moods.map(m=>[m.eyes,m.tilt,m.lift].join())).size===100,'distinct expressions');
          for(const scene of stories)for(const cue of [scene.uaCue,scene.enCue])
            test(sequence(cue.split(' → ')).split(',').pop()===scene.id,cue+' '+sequence(cue.split(' → ')));
          test(animals.length===106 && new Set(animals).size===106,'heroes');
          const frames=new Set();
          world.steps.forEach((_,i)=>{
            for(let k=0;k<world.gestures;k++)frames.add(JSON.stringify(world.motionFrames(i,k)));
          });
          test(frames.size===2000,'motion pairs '+frames.size);
          test(new Set(moods.flatMap(m=>[0,1,2,3,4].map(level=>{
            const a=world.shade(m,level);return [a.eyes,a.tilt,a.lift,a.smile].join();
          }))).size===500,'expression strengths');
          test(world.library.length===50,'50 story trees');
          for(const s of world.library){
            test(s.branches.length===10,s.name);
            for(let j=0;j<s.branches.length;j++){
              const branch=s.branches[j];
              for(let n=0;n<=1;n++){
                const lines=[s.open[n],s.reply[n],branch.prompt[n],branch.end[n]];
                const result=sequence(lines);
                const expected=[1,2,3].map(p=>world.sceneFor(s,p===1?0:j,p).id);
                test(result===expected.join(','),lines+' >> '+result);
              }
            }
          }
          const signs=new Set();
          for(const item of world.inventory) {
            signs.add(item.sign);
            for(const [k,r] of world.routes.entries())for(const [j,a] of r[2].entries())
              for(const lang of [0,1]){
                const lines=[r[lang]+' '+item.sign,a[lang]];
                test(sequence(lines)===world.propScene(item,k,j).id,lines);
              }
          }
          test(signs.size===world.inventory.length && signs.size>=1000,'distinct props');
          test(world.exchanges.size===languages.length,'item languages');
          for (const [code] of languages) {
            const pack=world.exchanges.get(code);
            test(pack?.length===3,code);
            pack.forEach(([start,...options],r)=>{
              test(options.length===4,code+' responses');
              options.forEach((answer,j)=>{
                const want='gift-0-'+r+'-'+j;
                const lines=[start+' 🍇',answer];
                test(sequence(lines)===want,code+' '+lines+' '+sequence(lines));
                test(sequence([start+' 🍇',world.exchanges.get('uk')[r][j+1]])===want,code+' mixed '+lines);
              });
            });
          }
          test(!sequence(['Лови 🍒','Назад'],200,true),'single voice');
          test(!sequence(['Для тебе 🥝','Дякую'],61000),'item expiry');
          test(!sequence(['Лови 🍒','Стоп']),'item interruption');
          const failed=[];
          for(const [code] of translations){
            const samples=dialoguesFor(code);
            test(samples.length===200 && new Set(samples.map(row=>row.join(" → "))).size===200,code+" uniqueness");
            samples.forEach((lines,i)=>{
              const got=sequence(lines).split(",").pop();
              if(got!==stories[i].id) failed.push([code,lines,stories[i].id,got]);
            });
          }
          for(const [code] of languages){
            const arcs=scriptFor(code);
            for(const [i,expected] of ['chase,hideout,found','truce,forgive,friends','unwrap,starlight,wish'].entries()){
              const result=sequence(arcs[i]);
              if (result!==expected) failed.push([code,arcs[i],expected,result]);
            }
          }
          test(emotionWords.length===40 && emotionWords.every(([code,...terms])=>
            terms.length===12 && terms.every(w=>emotionalWord(w)?.mood && understand(w,null,0,0).mood)), '480 emotions');
          test(!failed.length,JSON.stringify(failed));
          test(translations.length===40,'40 quick sets');
          for(const [code,...terms] of translations){
            const [yes,no]=languages.find(row=>row[0]===code).slice(-2);
            test(terms.length===10,code);
            for(let i=0;i<6;i++){
              for(const [j,answer] of [yes,no].entries())
                test(sequence([terms[i]+'?',answer])===quick[i][j].id,code+terms[i]+answer);
            }
            for(const [q,a,j] of [[1,6,2],[5,6,2],[2,7,2],[3,7,2],[0,8,4],[4,8,2],[1,9,3],[3,9,3]])
              test(sequence([terms[q]+'?',terms[a]])===quick[q][j].id,code+terms[q]+terms[a]);
          }
          test(sequence(['疲れた？','Дуже','Я поруч'])==='short3_2,listen','mixed');
          test(!sequence(['Busy?','Yes'],65000),'stale quick');
          test(!sequence(['Busy?','Yes'],900,true),'self quick');
          test(!recall(),'opt in');
          saveTraits([0,0,0]);
          for(let i=1;i<=24;i++){
            remember({prop:'ball'});
            const p=personality(recall());
            test(p.level===(i>=24?3:i>=10?2:i>=3?1:0)&&p.style===1,'development');
          }
          document.querySelector('.conversation').dataset.hidden='1';
          test(!recall(),'private');
          delete document.querySelector('.conversation').dataset.hidden;
          localStorage.setItem(memoryKey,JSON.stringify({until:1,traits:[1,2,3]}));
          test(!recall()&&!localStorage.getItem(memoryKey),'expiry');
          test(new Set(languages.map(row=>row[0])).size===101,'language count');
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
          // Ordinary speech works without choosing a story, an item, or a hero.
          for (const [lines,expected] of [
            [['Після роботи може сходимо в кіно?', 'О котрій тобі зручно?', 'о 19:30',
              'Домовились','Я вже в дорозі','Чекаю','Я на місці'],
              'life-time,life-clock,life-agree,life-road,life-wait,life-meet'],
            [['Привііііт, як там у тебе справи?', 'Ой щось зовсім без сил після роботи',
              'Я поруч, розповідай', 'Дякую що вислухала'], 'life-care,life-listen,life-share'],
            [['Все вийшло нарешті','Ура! Ти молодець!', 'Дякуююю'], 'life-happy,life-happy'],
            [['В нас дощ ллє','Візьми парасольку'], 'life-shelter'],
            [['Хочеш прикол?', '😂😂'], 'life-laugh'],
            [['Хочу їсти','Замовимо піцу?', 'Я за'], 'life-eat,life-eat'],
            [['Слухай трек','Врубай'], 'life-music'],
            [['Як твої справи?', 'Та все добре, дякую'], 'life-bright'],
            [['Привіт, як справи?', 'Норм, а в тебе?', 'У мене був важкий день'], 'life-return,life-care'],
            [['Wanna go out?', 'о якій годині?', 'at 8 pm', 'sounds good'], 'life-time,life-clock,life-agree'],
            [['Go for a walk?', 'Zgoda'], 'life-walk'],
            [["Пора спати", "Солодких снів"], "life-sleep"],
            [['Давай прогуляємось сьогодні?', 'Я тільки за'], 'life-walk'],
            [['Го ввечері в кіно?', '👍'], 'life-movie'],
            [['Го ввечері в кіно?', 'Так втомився сьогодні'], ''],
            [['Хочеш чаю?', 'Так, я вже сплю'], ''],
            [['Може кави?', 'Так, але точно не сьогодні'], ''],
            [['Фільм глянемо?', 'Давай потім'], ''],
            [['Го ввечері в кіно?', 'Ти серйозно?', 'Я за'], ','],
            [['Пішли гуляти?', 'Мені написали з лікарні', 'Домовились'], ','],
            [['Го ввечері в кіно?', 'Залиш мене', 'Так'], ',']
          ]) test(sequence(lines)===expected,lines+' '+sequence(lines));
          test(!sequence(['Фільм глянемо?', 'Я за'],60500),'expired plan');
          test(!sequence(['Фільм глянемо?', 'Я за'],500,true),'self acceptance');
          const original=understand('Підемо в кіно?',null,0,0);
          const invitation={...original,side:0,id:original.cue.id,time:0,started:0,depth:0};
          test(understand('Після роботи',invitation,0,1400).bridge,'clarification');
          test(!understand('Після роботи',invitation,0,16000).bridge,'old clarification');
          test(!understand('Передумав',invitation,0,1100).bridge,'retracted');
          test(!understand('Після роботи',{...invitation,bridged:true},0,1000).bridge,'bounded');
          test(!understand('Після роботи',invitation,1,2000).bridge,'different speaker');
          test(!understand('Так, але я не можу',invitation,1,3000).scene,'refusal');
          test(!understand('Так, я вже сплю',invitation,1,3000).scene,'ambiguous reply');
          test(!understand('«Го ввечері в кіно?»',null,0,0).cue,'quote');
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
        language=page.locator('.lw-language')
        assert language.locator("option").count()==101
        language.select_option("be")
        assert page.locator('.lw-deck option').count()==15
        for code,example in [('es','Cómo estás'),('ja','元気'),('ar','كيف حالك'),('uk','Як ти')]:
            language.select_option(code)
            page.select_option('.lw-deck select','goodDay')
            assert example.casefold() in page.locator('.lw-deck strong').text_content().casefold()
        tabs=page.locator('.lw8-tabs button')
        for i in range(5):
            tabs.nth(i).click()
            assert page.locator('.lw8-shelf').evaluate('n=>n.scrollWidth<=n.clientWidth+1'),i
            if i==2:
                page.locator('.lw8-icons button').nth(1).click()
                glyph=page.locator('.lw8-icons button[aria-pressed=true]').inner_text()
                assert page.locator('.lw8-stage .lw-prop text').all_text_contents()==[glyph,glyph]
                assert page.locator('.lw8-stage .lw-token text').text_content()==glyph
                exchange=page.locator('.lw8-locale')
                assert exchange.locator('option').count()==101
                exchange.select_option('en')
                assert 'Catch '+glyph in page.locator('.lw8-shelf>p').first.inner_text()
                exchange.select_option('uk')
                page.locator('.lw8-shelf .lw8-draft').first.click()
                assert page.locator('#reply-box').input_value()=='Лови '+glyph
                assert page.locator('.conversation .bubble-row').count()==0
                page.wait_for_function("()=>document.querySelector('.lw8-shelf').hidden")
                page.evaluate("document.querySelector('dialog').showModal()")
                page.locator('.moments-settings summary').click()
                tabs.nth(i).click()
                assert page.locator('.lw8-shelf .lw8-draft').is_disabled()
                page.locator('#reply-box').evaluate("e=>e.value=''")
        games=page.locator('.lw8-shelf select')
        count=0
        for i in range(5):
            games.first.select_option(str(i))
            count+=games.last.locator('option').count()
        assert count==51
        games.first.select_option("0")
        page.locator('.lw8-shelf>button').click()
        for i in range(1,10):
            page.locator('.lw8-board button').filter(has_text=str(i)).click()
        assert 'Вийшло' in page.locator('.lw8-game-head').inner_text()
        tabs.nth(4).click()
        search=page.locator('.lw-deck input')
        for q in ['Виснаження','EstoyZZZ','疲れた','Дуже']:
            search.fill(q)
            count=page.locator('.lw-deck option').count()
            assert (count==0 if q=='EstoyZZZ' else count>0),q
        search.fill('')
        assert page.locator('.lw-deck option').count()==225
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
        # Freeze one frame at the crossing and make sure each hit target travels with its actor.
        say(6,'Catch me')
        say(7,'Біжу')
        page.wait_for_function("document.querySelectorAll('[data-travel=chase]').length===2",timeout=6200)
        assert page.evaluate("""()=>{
          const actors=[...document.querySelectorAll('[data-travel=chase]')];
          const paths=actors.map(n=>n.getAnimations().find(a=>a.id==='lw-travel'));
          paths.forEach(a=>{a.pause();a.currentTime=665});
          const [a,b]=actors.map(n=>n.getBoundingClientRect());
          return a.top>b.top && actors.every(n=>{
            const r=n.getBoundingClientRect();
            const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
            return n.contains(hit) && actors.every(other=>{
              const t=other.closest('.bubble').querySelector('p').getBoundingClientRect();
              return t.right<=r.left || t.left>=r.right;
            });
          });
        }""")
        page.locator('#reply-box').fill('typing')
        assert not page.locator('[data-travel]').count()
        page.locator('#reply-box').fill('')
        say(8,"I'm hiding")
        assert page.locator('[data-duet=hideout]').count()==2
        say(9,"Знайшла")
        assert page.locator('[data-duet=found]').count()==2
        page.emulate_media(reduced_motion='reduce')
        say(10,'Гол!')
        assert not page.locator('.moment-word').count()
        assert not errors, errors
        browser.close()
        print('Dialogue, safety, character rigs, previews and live exchanges passed')


if __name__ == '__main__':
    run()
