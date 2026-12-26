// Check the CPU renderer with the actual game handlers and a simulated DOM.
const assert=require('node:assert/strict');
function createCanvas(){
  const surface={};
  const ctx={
    createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
    putImageData:image=>{surface.pixels=image.data}
  };
  surface.getContext=()=>ctx;
  return surface;
}
let clock=0,frame=null,reduced=false,moves=[],captures={},cars=[],count=0;
function element(tag){
 const self=tag==='canvas'?createCanvas(1,1):{};
 const includes=key=>self.className.split(' ').includes(key);
 return Object.assign(self,{tag, className:'',dataset:{},style:{setProperty(){}},attributes:{},
 children:[],setAttribute(k,v){this.attributes[k]=v},getAttribute(k){return this.attributes[k]},removeAttribute(k){delete this.attributes[k]},
 remove(){},append(...items){this.children.push(...items)},prepend(...items){this.children.unshift(...items)},
 closest(){return null},contains(item){return !!item && (this===item||this.children.some(c=>c.contains(item)))},
 classList:{add(key){if(!includes(key))self.className+=' '+key;},remove(key){self.className=self.className.split(' ').filter(v=>v!==key).join(' ')}, toggle(key,on){this[on?'add':'remove'](key)},contains:includes},
 querySelector(selector){for(const child of this.children){const key=selector.split('[')[0];if((child.tag===key||child.classList.contains(key.slice(1)))&&(!selector.includes('[')||child.dataset.slot===selector.split('"')[1]))return child; const nested=child.querySelector(selector);if(nested)return nested;}return null;},
 isConnected:true,clientWidth:340,clientHeight:164,
 getBoundingClientRect(){return {width:340,top:0,bottom:164,left:0}},getClientRects(){return [{}]}});
}
global.document={createElement:element,createElementNS:(_,tag)=>element(tag)};
global.window={OrysaBoards:{touchTrack(surface,selector,start){captures[selector]=start}},devicePixelRatio:2};
global.performance={now:()=>clock};global.matchMedia=()=>({matches:reduced});
global.innerHeight=720;global.requestAnimationFrame=func=>{frame=func;return 1};
for (const file of ['chat-table','chat-adventures'])require(__dirname+'/../static/'+file+'.js');
const scene=window.Orysa3D.scene;
window.Orysa3D.scene=(canvas,opt)=>{
 if(canvas.classList.contains('adv-desk'))canvas.clientHeight=136;
 const w=scene(canvas,opt);
 return {...w,clear(){cars=[];w.clear()},box(...params){
  assert.ok(params.slice(0,6).every(Number.isFinite));
  if(params[3]===3.49)cars.push(params);
  w.box(...params);
 },draw(){count++;w.draw()}};
};
function start(game,b,root=element(),me=0,solo=true){
 root.children=[]; captures={};moves=[];
 const s={id:12,board:b,status:(b.lap===6||b.lives===0||b.trail?.length===3)?'complete':'active',me,solo};
 window.OrysaBoards[game](root,s,d=>moves.push(d),(uk,en)=>en);
 return root;
}
function verifyScene(root){
  const pixels=root.querySelector('.adv-scene').pixels;
  assert.ok(pixels.some((v,i)=>i%4===3&&v));
}
function tick(dt){clock+=dt;const next=frame;frame=null;next(clock)}
function flush(){let n=0;while(frame){assert.ok(++n<50);tick(34)}}
const b={pick:null,track:[1,0,2,0,1,2],last:null,lap:0,scores:[0,0]};
let root=start('race',b);
verifyScene(root);
const guide=root.querySelector('.adv-note').textContent;
for(const [dx,dy,pick] of [[84,0,0],[0,84,1],[0,-84,2],[-84,0,null],[2,0,null]]){
 const drag=captures['.adv-drive'](); const option=drag.preview({dx,dy});
 flush();
 if(pick===null)assert.equal(option,null);
 else{
  assert.equal(option.dataset.slot,String(pick));assert.match(root.querySelector('.adv-note').textContent,pick===1?/\+3.*\+5/:/\+2.*\+4/);
  verifyScene(root);
  if(pick===1){
   assert.ok(Math.abs(cars[0][7].ry)>10);
   assert.ok(cars[0][7].rz<0,"weight shifts forward on a drift");
  }
  if(pick===2)assert.ok(cars[0][2]>-1.1);
  if(pick===0){
   assert.ok(cars[0][0]>-1.1);
   assert.ok(cars[0][7].rz>0,"the nose rises under acceleration");
  }
  assert.equal(cars[1][7].rz,0,"preview never tilts the rival's car");
 }
 drag.clear();flush();assert.equal(root.querySelector('.adv-note').textContent,guide);
 assert.equal(cars[0][0],cars[1][0]);assert.deepEqual(moves,[]);
}
root=start('race',{...b,last:{picks:[1,0],gain:[5,2]},lap:1,scores:[5,2]},root);
tick(200); verifyScene(root);flush();
assert.ok(cars[0][0]>cars[1][0]);
for(const scores of [[22,21],[21,22],[21,21]]){
 root=start('race',{...b,last:{picks:[1,0],gain:[5,2]},lap:6,scores},root);
 verifyScene(root);
 for(const i of [0,1])assert.equal(cars[i][0]+1.795>3.17,scores[i]>=scores[1-i]);
}
reduced=true;root=start('race',b,root);const drag=captures['.adv-drive']();drag.preview({dx:0,dy:99});assert.equal(frame,null);drag.clear();
root=start('race',{...b,last:{picks:[1,0],gain:[5,2]},lap:1,scores:[5,2]},root);assert.equal(frame,null);
const sets=[[[0,0,20],[1,0,21],[2,1,22],[3,1,23]],[[0,0,3],[1,0,5],[2,1,4],[3,1,6]],[[1,4,7],[2,7,8],[8,6,1],[9,1,5]]];
for (let step=0;step<3;step++) for (const solo of [false,true]){
 const board={pick:null,case:0,lives:3,rows:sets[step],trail:sets.slice(0,step).map(r=>r[0]),clue:[0,1],extra:solo?[1,1]:null};
 root=start('detective',board,element(),0,solo);
 const clue=root.querySelector('.adv-clue'),tip=root.querySelector('.adv-note'),opt=root.querySelector('.adv-pairs');
 const item=root.querySelector('.adv-object');
 item.onclick();
 assert.equal(item.getAttribute('aria-pressed'),'true');
 assert.ok(opt.children[0].classList.contains('adv-inspected'));
 assert.deepEqual(moves,[]);
 clue.onclick();assert.equal(opt.children.filter(o=>o.classList.contains('adv-match')).length,2);
 assert.equal(item.getAttribute('aria-pressed'),'false');
 assert.ok(!opt.children[0].classList.contains('adv-inspected'));
 const original=tip.textContent,drag=captures['.adv-clue,.adv-pairs button'](clue);
 opt.children.forEach((over,i)=>{
  assert.equal(drag.preview({x:55,y:34,drag:true,over}),over);
  assert.ok(tip.textContent.includes(solo?['0/2','1/2','1/2','2/2'][i]:(i>=2?'Your clue ✓':'Your clue ✕')));
 });
 drag.clear();assert.equal(tip.textContent,original);assert.deepEqual(moves,[]);
 verifyScene(root);
}
console.log('OK',count,'3D frames, 5 gestures, 3 finish states, reduced motion, 3 co-op and 3 solo comparisons');
reduced=false;
for(const me of [0,1]){
 const before={...b,last:{picks:[0,1],gain:[2,5]},lap:5,scores:[20,18]};
 root=start('race',before,element(),me);
 root=start('race',{...before,last:{picks:[1,2],gain:[2,5]},lap:6,scores:[22,23]},root,me);
 tick(265);flush();
 assert.equal(cars[0][0]+1.795>3.17,me===1);assert.equal(cars[1][0]+1.795>3.17,me===0);
}
console.log("OK",count,"frames inc. final overtake from both seats");
