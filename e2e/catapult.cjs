// Campaign regression. For each level replay a legal three-star solution.
// Each launch is [speed, angle in hundredths of a radian, skill tick or -1,
// optional cat index]. No simulation internals are patched for these wins.
const assert=require("node:assert/strict");
const {course,count}=require("../static/chat-catapult.js");
const solutions=[
  [[411,36,107]],
  [[453,42,107]],
  [[467,32,107]],
  [[530,119,-1]],
  [[530,124,-1]],
  [[530,128,-1],[570,46,107]],
  [[530,119,-1],[361,42,107]],
  [[530,124,-1],[361,42,107],[531,28,107]],
  [[530,128,-1],[531,28,107]],
  [[530,119,-1],[226,70,107],[371,40,107]],
  [[530,124,-1],[549,63,107]],
  [[530,128,-1],[564,78,139]],
  [[530,119,-1],[411,64,107]],
  [[530,124,-1]],
  [[530,128,-1],[553,76,139]],
  [[530,119,-1],[356,42,107]],
  [[530,124,-1],[316,99,107],[528,71,139]],
  [[530,128,-1],[531,28,107]],
  [[530,119,-1],[226,70,107],[552,27,107]],
  [[530,124,-1],[226,70,107]],
  [[530,128,-1],[396,49,107],[548,68,139]],
  [[530,119,-1],[335,45,107]],
  [[530,124,-1],[489,72,107]],
  [[530,128,-1],[288,98,107],[541,41,107]],
  [[530,119,-1]],
  [[530,124,-1],[420,78,107]],
  [[530,128,-1],[496,73,107]],
  [[530,119,-1],[247,63,107]],
  [[530,124,-1],[244,64,107],[451,63,107],[574,58,75,1]],
  [[530,128,-1],[204,80,107]],
  [[530,119,-1],[546,60,139]],
  [[530,124,-1]],
  [[530,128,-1],[431,61,107],[491,50,139]],
  [[530,119,-1],[446,84,107]],
  [[530,124,-1],[442,34,107]],
  [[530,128,-1],[338,45,107],[524,77,139]],
  [[530,119,-1],[281,55,107],[485,65,161]],
  [[530,124,-1],[277,105,107],[401,82,107]],
  [[530,128,-1],[378,40,107]],
  [[530,119,-1],[212,76,107],[354,43,107]],
  [[530,124,-1],[545,65,139]],
  [[530,128,-1],[426,81,107]],
  [[530,119,-1],[574,40,45,1]],
  [[530,124,-1],[211,76,107]],
  [[530,128,-1],[383,51,107]],
  [[530,119,-1],[278,88,107],[429,97,185]],
  [[530,124,-1],[545,89,107]],
  [[530,128,-1]],
  [[530,119,-1],[250,62,107],[574,40,45,1]],
  [[530,124,-1],[198,83,107],[305,50,107]],
  [[530,128,-1],[567,74,139]],
  [[530,119,-1],[209,77,107]],
  [[530,124,-1],[541,62,139]],
  [[530,128,-1],[227,70,107]],
  [[530,119,-1],[305,90,107],[452,98,185],[551,61,139]],
  [[530,124,-1],[261,97,107]],
  [[530,128,-1],[402,37,107],[574,40,45,1]],
  [[530,119,-1],[251,102,107]],
  [[530,124,-1],[240,65,107],[527,64,139]],
  [[530,128,-1],[207,78,107]]
];
assert.equal(count,60);
assert.equal(solutions.length,count);
function shoot(game,[speed,angle,tick,cat=0]){
  assert.ok(speed>=68&&speed<=574&&angle>=-23&&angle<=142);
  assert.ok(game.remaining>0&&game.shots<game.limit);
  game.launch(speed*Math.cos(angle/100),-speed*Math.sin(angle/100),cat);
  for(let i=0;game.cat;i++){
    assert.ok(i<=482,"Simulation must reach a bounded rest state");
    if(i===tick)game.skill();
    game.step();
  }
  for(const body of game.all){
    assert.ok([body.x,body.y,body.angle,body.vx,body.vy,body.spin].every(Number.isFinite));
  }
}
for(const [level,shots] of solutions.entries()){
  const untouched=course(level);
  shoot(untouched,[70,142,-1]);
  assert.equal(untouched.remaining,untouched.initial,"Undisturbed islands must not fall");
  const game=course(level),limit=game.limit;
  for(const shot of shots)shoot(game,shot);
  assert.equal(game.remaining,0,"Uncleared level "+(level+1));
  assert.equal(game.stars,3,"Unreachable third star on level "+(level+1));
  assert.equal(game.limit,limit+(level>=3?1:0),"At most one bonus per level");
}
console.log("Miso in Flight: 60/60 levels cleared with three stars");
