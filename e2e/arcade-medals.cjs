// Exercise actual arena transitions without an external server or DOM package.
const assert=require('node:assert/strict');
class Element{
  constructor(){
    this.children=[];this.dataset={};this.style={setProperty(){}};
    this.classList={toggle(){},contains(){return false}};this.isConnected=true;
  }
  append(node){this.children.push(node);}
  remove(){this.isConnected=false;}
  querySelectorAll(){return []}
  addEventListener(){}
  hasAttribute(){return false}
  setAttribute(){}
  showModal(){this.open=true}
  close(){this.open=false}
  focus(){}
}
const box=new Element(),body=new Element(),storage=new Map();
box.dataset.catUser="practice";
global.document={body,documentElement:{lang:"en"},createElement:()=>new Element(),
  querySelector:selector=>selector.startsWith(".conversation-head")?null:box};
global.localStorage={getItem:key=>storage.get(key),setItem:(k,v)=>storage.set(k,v)};
const games={play:{layout:()=>({reset(){},start(){}})}};
global.window={OrysaBoards:games};
require("../static/chat-arena.js");
const arena=games.arena,modal=body.children[0];
const zones=n=>[[0,Array.from({length:n},(_,i)=>[i%4*64,Math.floor(i/4)*64]).flat()]];
const trials={
  pool:[1,2,4],hockey:[1,2,4],tennis:[1,3,5],race:[1,3,6],penalty:[1,2,3],
  four:[16,15,10],duel:[1,30,100],
  tower:[12,24,33],deberts:[1,20,50],sky:[1,100,200],detective:[1,2,3],
  fleet:[1,2,4],durak:[1,3,5],catapult:[1,20,60],sketch:[1,8,14],puzzle:[9,30,50]
};
let id=0;
for(const [game,values] of Object.entries(trials)){
  let stage;
  games[game]=root=>{stage=root};
  for(const tier of [0,1,2,0]){
    const n=values[tier];
    const board={winner:0,ownLeft:n,lives:n,cleared:n,lines:zones(n),count:n,hand:[],trail:[],tiles:Array(n).fill(0)};
    if(game==="four"){board.moves=n;board.scores=[4,3];}
    else if(game==="deberts")board.score=[n,0];
    else if(!["fleet","durak","detective","sketch","catapult"].includes(game))board.scores=[n,0];
    const s={solo:true,id:--id,game,me:0,revision:0,status:"active",board};
    const open=state=>arena.practice({s:state,label:[game],full:true,summary:""});
    open(s);
    if(["catapult","tennis","hockey","duel","four"].includes(game))stage.award(board);
    else open({...s,status:"complete",revision:1});
    const expected=tier===0&&arena.goal(game).includes("Gold ·")?3:tier+1;
    assert.equal(Number(modal.dataset.rank),expected,game);
    arena.close(id);
  }
  assert.match(arena.goal(game),/Gold · All three tiers cleared/);
}
assert.equal(storage.size,Object.keys(trials).length);
assert.ok([...storage.values()].every(v=>v==="3"));
console.log("16 games, 48 medal thresholds and repeat finishes passed");
