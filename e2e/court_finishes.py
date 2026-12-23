"""Chromium regression for themed courts, replay poses and the long-set lamps."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


STATIC = Path(__file__).resolve().parents[1] / 'static'


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which('chromium') or which('google-chrome'))
        page = browser.new_page(has_touch=True, device_scale_factor=2)
        for name in ('chat-table.js', 'chat-rally.js'):
            page.add_script_tag(path=STATIC / name)
        for game in ('hockey', 'tennis'):
            for size in ([324, 268], [320, 506], [390, 740]):
                page.evaluate("""([game, size]) => {
                    const hockey=game==='hockey';
                    function check(ok, label) {
                        if (!ok) throw Error([game, ...size, label].join(' '));
                    }
                    const courts=['classic','aurora','solar','unavailable'].map(skin=>{
                        const host=document.createElement('div');
                        const court=OrysaRally.surface(host,hockey,true,skin);
                        check(court.size(...size),'resize '+skin);
                        return court;
                    });
                    const home=[-1,4.52,1,.4,1],away=[1,-4.44,-1,.2,-1];
                    function render(court,scores=[3,1],limit=5,grip=1,rival=away){
                        const {canvas}=court;
                        court.paint({players:[[...home.slice(0,4),grip],rival],
                            scores,limit,twist:.8,ball:[2.1,.5,hockey ? .176 : 1.41],
                            flash:[1.7,-1.8,.42,.38,'strike'],tail:[]});
                        return canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
                    }
                    // Compare rendered pixels. A change to one LED strip must
                    // leave the opponent's strip and all equipment untouched.
                    function difference(a,b) {
                        const count=[0,0];
                        for (let i=0;i<a.length;i+=4) {
                            const delta=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
                            if (delta>60) count[i>=a.length/2?0:1]++;
                        }
                        return count;
                    }
                    const [classic,aurora,solar,fallback]=courts.map(c=>render(c));
                    const area=classic.length/4;
                    for (const [a,b] of [[classic,aurora],[classic,solar],[aurora,solar]]) {
                        check(difference(a,b).every(n=>n>area*.025),'distinct finishes');
                    }
                    check(difference(classic,fallback).every(n=>n===0),'unknown finish');
                    const expected=courts[0].pick(123,209,.31);
                    for (const court of courts.slice(0,3)) {
                        check(court.pick(123,209,.31).every((x,i)=>x===expected[i]),'touch projection');
                        // The far paddle can hide the centre lamp in the
                        // shallow projection used by a video dock.
                        const far=[0,hockey?-4.86:-5.21,-1,1,-1];
                        const off=render(court,[2,2],5,1,far);
                        const on=render(court,[2,3],5,1,far);
                        check(difference(off,on)[1]>1,'far centre lamp');
                        if (!hockey) {
                            const five=render(court,[5,5]),long=render(court,[5,5],11);
                            check(difference(five,long).every(n=>n>0),'long set layout');
                            const tie=render(court,[10,10],11);
                            const lead=render(court,[11,10],11);
                            const tiedAgain=render(court,[12,12],11);
                            const awayLead=render(court,[12,13],11);
                            const final=render(court,[12,14],11);
                            check(difference(tie,tiedAgain).every(n=>n===0),'deuce reset');
                            for(const [a,b,side] of [[tie,lead,0],[tie,awayLead,1],[awayLead,final,1]]){
                                const diff=difference(a,b);
                                check(diff[side]>1&&diff[1-side]===0,'advantage or victory lamp');
                            }
                            const backhand=render(court,[10,10],11,-1);
                            check(difference(tie,backhand)[0]>20,'grip change');
                        }
                    }
                    check(difference(aurora,render(courts[1])).every(n=>n===0),'replay consistency');
                }""", [game, size])
                print('Court finishes', game, size, 'OK')
        browser.close()


if __name__ == '__main__':
    run()
