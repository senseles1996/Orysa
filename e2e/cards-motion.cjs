// Public server snapshots + real pointer handlers. Simulated DOM and Web Animations.
const assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const rounds=JSON.parse(execFileSync("python3",["-c",`
import json, chat_cards as cards
def play(game,moves):
    state=cards.new(game)
    state.update(turn=0,trump="H",hands=[["7C","8S"],["8C","AS"]])
    if game=="durak":
        state.update(attacker=0,limit=2,stock=[])
    snapshots=[]
    for seq,move in enumerate([None]+moves):
        if move:
            cards.move(game,state,state['turn'],dict(play=move))
        snapshots.append(dict(game=game,board=cards.view(game,state,0),me=0,id=7,
                              revision=seq,status="complete" if state["done"] else "active"))
    return snapshots
print(json.dumps([play("durak",["7C","8C","pass"]),play("durak",["7C","take","pass"]),
                  play("deberts",["7C","8C","AS","8S"])]))
`],{cwd:__dirname+"/.."}));
const games={arena:{}},host={},moves=[],noop=()=>{};
let animations=[],frame,reduced=false,landscape=false;
function rect(left,top,width,height){return {left,top,width,height,right:left+width,bottom:top+height};}
function node(tag){
  const listeners={};
  const item={tag,children:[],style:{setProperty:noop},dataset:{},isConnected:true,
    className:"",get childElementCount(){return this.children.length;},
    append(child){child.previousElementSibling=this.children.at(-1);this.children.push(child);},
    setAttribute(k,v){this[k]=v;},remove(){this.isConnected=false;},setPointerCapture:noop,
    addEventListener(k,f){listeners[k]=f;},dispatch(k,e){listeners[k]({...e,type:k});},
    contains(child){return this.children.includes(child);},
    click(){this.onclick();},cloneNode(){return node(tag);},
    closest(sel){return sel==="button.oc-card"?item:sel===".ob-row,dialog"?host:null;},
    offsetWidth:31,offsetHeight:50,
    getBoundingClientRect(){
      if(this.classList.contains("oc-felt"))return landscape?rect(0,40,280,200):rect(0,40,340,160);
      if(this.classList.contains("ob-cards"))return landscape?rect(0,0,640,300):rect(0,0,340,420);
      if(tag==="button")return landscape?rect(355,104,42,65):rect(140,268,42,65);
      return rect(150,105,31,50);
    },
    animate(frames,opts){
      assert.doesNotMatch(JSON.stringify(frames),/NaN|Infinity/);
      const entry={item:this,frames,opts};
      animations.push(entry);
      return entry;
    }};
  item.classList={
    contains:c=>item.className.split(" ").includes(c),
    add:c=>{item.className+=" "+c;},
    remove:c=>{item.className=item.className.split(" ").filter(x=>x!==c).join(" ");},
    toggle:(c,on)=>on?item.classList.add(c):item.classList.remove(c)
  };
  return item;
}
global.window={OrysaBoards:games};
global.document={createElement:node,querySelector:()=>null,elementFromPoint:()=>null};
global.requestAnimationFrame=fn=>{frame=fn;};
global.matchMedia=q=>({matches:reduced&&q.includes("reduced-motion")});
require("../static/chat-practice.js");
require("../static/chat-cards.js");
function show(s){
  animations=[];frame=null;
  const root=node("div");
  games[s.game](root,s,data=>moves.push(data.play),(_,en)=>en);
  frame?.();
  return root.children[0];
}
function ghosts(){
  return animations.filter(({item})=>item.classList.contains("oc-fly")).map(({item,onfinish})=>{
    assert.equal(item["aria-hidden"],"true");
    assert.equal(item.tag,"span");
    onfinish();assert.equal(item.isConnected,false);
    return item.children.map(p=>p.textContent).join("");
  });
}
async function run(){
  const [defended,taken,tricks]=rounds;
  for(landscape of [false,true]){
    const shell=show(defended[0]), hand=shell.children.find(c=>c.classList.contains("oc-hand"));
    const source=hand.children[0];
    const pointer=(event,pos,time)=>hand.dispatch("pointer"+event,{isPrimary:true,button:0,pointerId:1,
      target:source,timeStamp:time,clientX:landscape?pos:161,clientY:landscape?136:pos-80});
    moves.length=0;
    // Reversing outside the felt must cancel even with residual forward speed.
    pointer("down",380,0);pointer("move",294,21);pointer("up",300,25);
    await Promise.resolve();
    assert.deepEqual(moves,[]);assert.equal(ghosts().length,1);
    assert.ok(!source.classList.contains("oc-held"));
    pointer("down",380,26);pointer("move",242,36);pointer("cancel",242,38);
    await Promise.resolve();assert.deepEqual(moves,[]);
    // A short straight flick should play exactly one card.
    pointer("down",380,50);pointer("move",307,72);pointer("up",306,74);
    await Promise.resolve();
    assert.deepEqual(moves,["7C"]);
    show(defended[1]);assert.deepEqual(ghosts(),["7♣"]);
    show(defended[2]);assert.deepEqual(ghosts(),["8♣"]);
    show(defended[3]);assert.deepEqual(ghosts(),["7♣","8♣"]);
  }
  show(taken[1]);show(taken[2]);assert.deepEqual(ghosts(),[]);
  show(taken[3]);assert.deepEqual(ghosts(),["7♣"]);
  show(tricks[0]);show(tricks[1]);
  show(tricks[2]);assert.deepEqual(ghosts(),["7♣","8♣"]);
  assert.ok(animations.some(a=>a.item.textContent==="Opponent 0"));
  show(tricks[3]);assert.deepEqual(ghosts(),["A♠"]);
  show(tricks[4]);assert.deepEqual(ghosts(),["A♠","8♠"]);
  show(tricks[4]);assert.deepEqual(animations,[]);
  show(tricks[1]);show({...tricks[2],id:8});assert.deepEqual(animations,[]);
  reduced=true;
  for(const round of rounds)for(const state of round){show(state);assert.deepEqual(animations,[]);}
  console.log("Durak / Deberts: bidirectional flicks, cancel, take, pass, last trick, match isolation and reduced motion passed");
}
run().catch(error=>{console.error(error);process.exitCode=1;});
