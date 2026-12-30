// Run the hall and its real game selectors together, without a server.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const noop=()=>{};
const graphics=new Proxy({
  createLinearGradient:()=>({addColorStop:noop}),
  createRadialGradient:()=>({addColorStop:noop})
},{get:(o,k)=>o[k]??noop});
class Element{
  constructor(tag='div',cls=''){
    this.tag=tag;this.className=cls;this.dataset={};this.attrs={};this.style={setProperty:noop};
    this.events={};this.children=[];this.clientWidth=390;this.clientHeight=310;
    this.classList={remove:noop,add:t=>{this.className+=' '+t},contains:t=>this.className.split(' ').includes(t),toggle:noop};
  }
  get firstElementChild(){return this.children[0]}
  get isConnected(){return this===body||!!this.parentNode?.isConnected}
  setAttribute(k,v){this.attrs[k]=String(v)}
  getAttribute(k){return this.attrs[k]}
  hasAttribute(k){return k in this.attrs}
  getContext(){return graphics}
  focus(){}
  getBoundingClientRect(){return {left:0,top:0,width:this.clientWidth,height:this.clientHeight}}
  setPointerCapture(){}
  addEventListener(k,fn){this.events[k]=fn}
  dispatchEvent(){}
  click(){
    if(this.disabled)return;
    const evt={target:this,stopPropagation:noop,preventDefault:noop};
    for(let p=this;p;p=p.parentNode)p.events.click?.(evt);
    this.onclick?.(evt);
  }
  remove(){if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.parentNode=null}
  append(...nodes){for(const n of nodes){n.remove();this.children.push(n);n.parentNode=this}}
  prepend(...nodes){for(const n of nodes.reverse()){n.remove();this.children.unshift(n);n.parentNode=this}}
  before(n){n.remove();n.parentNode=this.parentNode;const list=n.parentNode.children;list.splice(list.indexOf(this),0,n)}
  replaceChildren(...list){for(const n of [...this.children])n.remove();this.append(...list)}
  matches(q){
    return this.tag===q||q.startsWith('.')&&this.classList.contains(q.slice(1))||
      q==='[aria-pressed=true]'&&this.attrs['aria-pressed']==='true'||
      this.dataset.activity&&(q==='[data-activity]'||q==='[data-activity="'+this.dataset.activity+'"]');
  }
  closest(q){return this.matches(q)?this:this.parentNode?.closest(q)}
  querySelectorAll(q){return this.children.flatMap(n=>[...(n.matches(q)?[n]:[]),...n.querySelectorAll(q)])}
  querySelector(q){return this.querySelectorAll(q)[0]}
}
const body=new Element(),hall=new Element('section'),content=new Element('div','practice-body');
hall.dataset.catUser='82';hall.setAttribute('data-practice-hall','');
body.append(hall);
hall.append(new Element('a'),new Element('h1'),new Element('div','pair-warning'),content);
const games={};
const storage=new Map();
global.window={OrysaBoards:games,scrollTo:noop,addEventListener:noop};
global.document={body,documentElement:{lang:'uk'},addEventListener:noop,createElement:tag=>new Element(tag),
  querySelector:q=>q.includes('data-practice-hall')||q.includes('data-cat-user')?hall:null};
global.location={search:''};
global.localStorage={getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)};
global.matchMedia=()=>({matches:false});
global.devicePixelRatio=1;
let resize,frame;
global.ResizeObserver=class{constructor(cb){resize=cb}observe(){}disconnect(){}};
global.requestAnimationFrame=fn=>{frame=fn;return 1};
global.cancelAnimationFrame=()=>{frame=null};
require('../static/chat-arena.js');
require('../static/chat-pool.js');
require('../static/chat-sky.js');
require('../static/chat-boards.js');
const get=q=>content.querySelector('.'+q);
const rows=content.querySelectorAll('.ob-goal');
assert.equal(rows.length,16);
assert.equal(new Set(rows.map(row=>row.querySelector('strong').textContent)).size,16);
assert.ok(rows.every(row=>row.querySelector('small').textContent.includes('Бронза')));
assert.equal(get('ob-rank-count').textContent,'0 / 48');
for(const name of ['pool','tennis'])storage.set('orysa:arcade:medal:1:82:'+name,'3');
games.refreshCollection();
assert.equal(get('ob-seal').textContent,2);
assert.equal(get('ob-rank-count').textContent,'6 / 48');
rows[0].click();
const tabs=get('pc-tabs');
const modes=content.querySelectorAll('.pool-mode');
assert.equal(modes.length,5);
modes.at(-1).click();
assert.equal(modes.at(-1).dataset.mode,'free');
assert.match(get('arena-guide').textContent,/Вільна піраміда/);
assert.equal(get('pc-training').hidden,true);
tabs.children[1].click();
assert.equal(get('ob-solo').textContent,'Почати вправу 1');
get('pc-chapter').children[2].click();
get('pc-levels').children[4].click();
assert.equal(get('ob-solo').textContent,'Почати вправу 10');
tabs.children[0].click();
assert.equal(get('pc-match').hidden,false);
assert.equal(get('ob-solo').textContent,'Почати гру');
let local;
games.practiceOther=g=>{local=g};
hall.close();
content.querySelectorAll('.ob-goal').at(-1).click();
assert.equal(local,'duel');
const sketch=new Element(),sky=new Element();
content.append(sketch,sky);
const lines=[[0,[50,0,50,0,255,0]],[1,[76,130]]];
const original=JSON.stringify(lines);
games.sketch(sketch,{id:-9,me:0,board:{done:true,lines}},assert.fail);
get('ob-retrace').click();
frame(performance.now()+30);
frame(performance.now()+5000);
assert.equal(get('ob-retrace').textContent,'Повтор');
assert.equal(JSON.stringify(lines),original);
const b=JSON.parse(execFileSync('python3',['-c','import chat_sky,json; print(json.dumps(chat_sky.new("sky")))'],{cwd:__dirname+'/..'}));
const moves=[];
games.sky(sky,{id:-10,me:0,board:b},shot=>moves.push(shot),(uk,en)=>en);
resize();frame(performance.now()+100);
const pad=get('sky-field');
const event=x=>({clientX:x,clientY:100,isPrimary:true,button:0,pointerId:3});
pad.onpointerdown(event(50));pad.onpointermove(event(150));
get('sky-map').clientWidth=680;resize();
pad.onpointerup(event(250));
assert.equal(moves.length,0);
console.log('Hall selection, local level, academy tabs, drawing replay and Sky Patrol resize passed');

// Resolve the same dynamically imported reef engine locally in Node.
async function localPractice(){
  const {readFileSync}=require('node:fs');
  const source=readFileSync(__dirname+'/../static/chat-practice.js','utf8');
  const reef=readFileSync(__dirname+'/../static/pet-bay.js','utf8');
  const moduleURL='data:text/javascript;base64,'+Buffer.from(reef).toString('base64');
  new Function(source.replace('"/static/pet-bay.js"',JSON.stringify(moduleURL)))();
  const modal=body.querySelector('.arena-room'),stage=new Element();
  modal.append(stage);
  const translate=(uk,en)=>en;
  let callback;
  const timer=global.setTimeout;
  global.setTimeout=fn=>{callback=fn;return 1};
  try{
    games.four(stage,{board:{}},noop,translate);
    const select=stage.querySelector('.practice-choice');
    assert.equal(select.children.length,3);
    for(const level of ['0','1','2']){
      select.value=level;
      const board=stage.querySelector('.practice-slots');
      board.children[3].click();
      assert.equal(select.disabled,true);
      callback();
      assert.equal(board.querySelectorAll('.practice-disc').length,2);
      stage.querySelector('.practice-again').onclick();
      assert.equal(select.disabled,false);
    }
    // The rookie wins after a missed vertical four in column 1.
    // Retry must restore the position, without paying out a second result.
    select.value='0';
    const board=stage.querySelector('.practice-slots'),retry=stage.querySelector('.practice-retry');
    const awards=[];
    stage.award=result=>awards.push(result);
    for(const col of [0,0,3,0,1]){
      board.children[col].click();
      callback();
    }
    assert.equal(board.querySelectorAll('.practice-disc').length,10);
    assert.equal(retry.hidden,false);
    retry.click();
    assert.equal(board.querySelectorAll('.practice-disc').length,8);
    assert.equal(retry.hidden,true);
    board.children[0].click();
    assert.equal(stage.querySelector('.practice-title').textContent,"You won!");
    assert.deepEqual(awards,[]);
    stage.querySelector('.practice-again').click();
    assert.equal(select.hidden,false);
    stage.replaceChildren();
    global.MutationObserver=class{observe(){}disconnect(){}};
    await games.duel(stage,{board:{}},noop,translate);
    const reefPicker=stage.querySelector('.practice-choice');
    assert.deepEqual(reefPicker.children.map(o=>o.textContent),['Lagoon','Reef','Deep sea']);
    for(const i of ['2','1','0']){
      reefPicker.value=i;reefPicker.onchange();
      assert.equal(reefPicker.value,i);
      assert.equal(reefPicker.disabled,false);
    }
    stage.querySelector('.practice-fire').click();
    assert.equal(reefPicker.disabled,true);
    assert.ok(frame);
  }finally{global.setTimeout=timer}
  console.log('All three Four opponents, reef selection and first-shot lock passed');
}
localPractice().catch(error=>{console.error(error.message,error.stack.split('\n').slice(1,4).map(s=>s.slice(0,130)));process.exitCode=1});
