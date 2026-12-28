from pathlib import Path
from playwright.sync_api import sync_playwright
from shutil import which
import base64, subprocess
Path('review').mkdir(exist_ok=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),args=["--disable-webgl"])
    page=b.new_page()
    s=Path('static/radio-player.js').read_text()
    core=s[s.index("  const levels="):s.index("  function paintWave(")]
    page.set_content('<body style="background:#0d0d18"><canvas width="1080" height="1440"></canvas></body>')
    page.add_script_tag(content="""
const c=document.querySelector('canvas'),ink=c.getContext('2d');
let phase,style;
const still={matches:false};
"""+core+"""
window.render=(i)=>{
 const t=i/30, d=2.4;
 phase=t*2*Math.PI/1.65/4;
 const beat=Math.pow(Math.max(0,Math.cos(4*Math.PI*t)),5);
 ink.setTransform(d,0,0,d,0,0);
 const bg=ink.createLinearGradient(0,0,450,600);bg.addColorStop(0,'#141122');bg.addColorStop(1,'#080914');
 ink.fillStyle=bg;ink.fillRect(0,0,450,600);
 ink.font="bold 22px sans-serif";ink.fillStyle="#f2eeff";ink.fillText("Orysa",20,33);
 ink.fillStyle="#c1b1e1";ink.font="13px sans-serif";ink.fillText("Радіо   /   Еквалайзер",288,30);
 const rows=[['wings','12','Крила'],['silk','02','Шовк'],['aurora','04','Сяйво'],['infinity','05','Orysa ∞'],['spectrum','06','Спектр']];
 for(const [index,row] of rows.entries()){
    style=row[0];ink.save();ink.translate(0,49+index*108);
    ink.fillStyle='#30293e';ink.fillRect(18,0,414,.55);
    ink.fillStyle='#bba2ee';ink.font='bold 12px sans-serif';ink.fillText(row[1],20,22);
    ink.fillStyle='#faf7ff';ink.font='bold 15px sans-serif';ink.fillText(row[2],49,23);
    ink.translate(0,24);
    ink.fillStyle='#0c0d18';ink.fillRect(0,9,450,67);
    ink.save();ink.beginPath();ink.rect(0,10,450,66);ink.clip();
    drawLight(450,55,beat,d);
    ink.restore();
    ink.fillStyle='#000';ink.strokeStyle='#423953';ink.lineWidth=.55;
    ink.beginPath();ink.roundRect(161,24,128,35,18);ink.fill();ink.stroke();
    ink.fillStyle='#fff';ink.font='bold 14px sans-serif';ink.fillText('9:41',27,46);
    for(let j=0;j<4;j++)ink.fillRect(374+4*j,46-3*(j+1),2.7,3*(j+1));
    ink.strokeStyle='#e4dfea';ink.lineWidth=1;ink.beginPath();ink.roundRect(398,35,22,11,3);ink.stroke();
    ink.fillRect(400,37,16,7);ink.fillRect(421,38,1.5,5);
    ink.restore();
 }
 return c.toDataURL('image/png').split(',')[1];
};
""")
    proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-crf','16','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart','review/Radio.mp4'],stdin=subprocess.PIPE)
    for i in range(240):
        frame=base64.b64decode(page.evaluate('i=>render(i)',i))
        if i==15:Path('review/Still.png').write_bytes(frame)
        proc.stdin.write(frame)
    proc.stdin.close()
    assert proc.wait()==0
    b.close()
