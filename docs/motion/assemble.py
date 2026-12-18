"""Assemble the offline interactive design study. See README.md. Never served by the app."""
from pathlib import Path
import json,base64
import sys
p=Path('../../static')
def enc(f): return base64.b64encode(f.read_bytes()).decode()
demo=Path('prototype.html').read_text().replace('</style>',Path('extra.css').read_text()+'</style>')
for key,f,m in [('ART',Path('portraits.webp'),'webp'),('GARMENT',p/'wardrobe-garments.png','png'),('LOFT',p/'world-loft.webp','webp'),('LOGO',p/'orysa-infinity.svg','svg+xml')]:
 demo=demo.replace('@@'+key+'@@','data:image/'+m+';base64,'+enc(f))
engine=(p/'avatar3d.js').read_text().replace('It.load(We+C+".glb"','It.load(modelUrl(C)').replace('a=r||matchMedia("(prefers-reduced-motion: reduce)").matches','a=r||quiet||matchMedia("(prefers-reduced-motion: reduce)").matches')
mods={n:enc(p/'models'/(n+'.glb')) for n in ['body-female','hair-bob','bottoms-jeans','shoes','top-hoodie','top-tshirt','top-shirt','top-jacket']}
demo=demo.replace('@@MODELS@@',json.dumps(mods)).replace('@@ENGINE@@',engine).replace('<script src="demo.js"></script>','<script>'+Path('demo.js').read_text()+'</script>')
demo=demo.replace('</body>','<!-- Orysa e4435ae · MakeHuman CC0 · Offline demonstration, GLB source changed to local data URIs.\n'+Path('../../ASSETS_LICENSES.md').read_text().split('## MIT notices')[1].split('### Microsoft')[0]+'\nIN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE. -->\n</body>')
destination = Path(sys.argv[1])
if 'It.load(modelUrl(C)' not in demo or '@@ENGINE@@' in demo or '@@MODELS@@' in demo:
    raise SystemExit('Viewer changed. Review the local model URL adapter before building.')
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(demo, encoding='utf-8')
