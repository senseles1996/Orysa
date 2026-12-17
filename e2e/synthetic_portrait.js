(count=1, width=1, hair='#342420') => {
  const c = document.createElement('canvas');
  c.width=512; c.height=512;
  const g = c.getContext('2d');
  g.fillStyle='#d7cfd5';g.fillRect(0,0,512,512);
  function oval(x,y,w,h,color) {
    g.beginPath(); g.ellipse(x,y,w,h,0,0,Math.PI*2); g.fillStyle=color;g.fill();
  }
  function line(p,color,width) {
    g.beginPath();g.moveTo(...p[0]);g.bezierCurveTo(...p[1],...p[2],...p[3]);
    g.lineWidth=width;g.strokeStyle=color;g.stroke();
  }
  for (let n=0;n<count;n++) {
    g.save();g.translate(count===1?256:128+256*n,256);
    if(count===2) g.scale(.52,.52);
    g.scale(width,1);
    oval(0,265,200,85,'#363150');
    g.fillStyle='#be8465';g.fillRect(-50,86,100,116);
    oval(0,-58,137,167,hair);
    for(const sign of [-1,1]) oval(sign*119,0,17,37,'#ce8b71');
    let t=g.createRadialGradient(-22,-42,28,0,0,162);
    t.addColorStop(0,'#ffe3bf'); t.addColorStop(.75,'#e8ac85');t.addColorStop(1,'#a76651');
    oval(0,-10,123,160,t);
    for (const sign of [-1,1]) {
      g.save();g.scale(sign,1);
      oval(49,-20,37,22,'#cd9573');
      oval(49,-20,29,12,'#fff2df');oval(48,-20,12,12,'#593c2c');oval(48,-20,7,8,'#211918');oval(45,-23,3,3,'#fff');
      line([[20,-19],[32,-37],[65,-39],[79,-19]],'#58342d',4);
      line([[19,-48],[37,-58],[64,-64],[87,-47]],'#492c21',8);
      line([[9,-14],[9,8],[30,27],[14,34]],'#b57458',3);
      oval(11,33,6,3,'#653932');g.restore();
    }
    oval(0,26,13,7,'#f1bf96');
    oval(0,71,40,11,'#b05b52');line([[-43,66],[-18,74],[11,74],[43,66]],'#74362f',3);
    g.restore();
  }
  return c;
}
