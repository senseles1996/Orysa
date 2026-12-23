"""Render the live hockey table in Chromium and count actual lit goal lamps."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


STATIC = Path(__file__).resolve().parents[1] / 'static'


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which('chromium') or which('google-chrome'),
                                     args=['--disable-webgl'])
        page = browser.new_page(has_touch=True, device_scale_factor=2)
        for name in ('chat-table.js', 'chat-rally.js'):
            page.add_script_tag(path=STATIC / name)
        page.evaluate('window.court=OrysaRally.surface(document.body,true,true)')
        # The host rotates 90° in landscape. The renderer receives local dimensions.
        for size in ([320, 506], [390, 740], [412, 915]):
            scores = [[0, 0], [2, 4], [5, 3], [1, 5], [0, 0]]
            measured = page.evaluate("""([size, scores]) => {
                if (!court.size(...size)) throw Error('Cannot create table');
                const {width:w,height:h}=court.canvas;
                const ctx=court.canvas.getContext('2d');
                function draw(points) {
                    court.paint({players:[[0,4.56,1,0],[0,-4.56,-1,0]],
                        ball:[0,0,.176],scores:points,twist:0,tail:[],reduced:true});
                    return ctx.getImageData(0,0,w,h).data;
                }
                const off=draw([0,0]);
                return scores.map(points=>{
                    const pixels=draw(points);
                    // A lit capsule has a white core. Compare with the unlit
                    // table to exclude reflections, markings and the puck.
                    return [1,0].map(end=>{
                        const columns=new Uint8Array(w);
                        for(let i=end*w*h*2;i<(end+1)*w*h*2;i+=4){
                            if(off[i]<130 && off[i+1]<130 && pixels[i]>210 &&
                               pixels[i+1]>210 && pixels[i+2]>210 && pixels[i+3]>245)
                                columns[i/4%w]=1;
                        }
                        // Ignore isolated antialiased pixels around the glow.
                        return columns.reduce((n,on,x)=>
                            n+(!columns[x-1]&&on&&columns[x+1]&&columns[x+2]?1:0),0);
                    });
                });
            }""", [size, scores])
            assert measured == scores, (size, measured)
            print('Hockey score lamps', size, measured)
        browser.close()


if __name__ == '__main__':
    run()
