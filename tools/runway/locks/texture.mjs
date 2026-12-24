// Tileable strand detail. Generated greyscale image, no source photos.
import {deflateSync,crc32} from 'node:zlib'
function number(n){const b=Buffer.alloc(4);b.writeUInt32BE(n);return b}
function chunk(name,data){
 const packet=Buffer.concat([Buffer.from(name),data])
 return Buffer.concat([number(data.length),packet,number(crc32(packet))])
}
function fiberMap(){
 const size=256,data=Buffer.alloc((size+1)*size)
 for(let y=0;y<size;y++){
  const t=2*Math.PI*y/size
  for(let x=0;x<size;x++){
   const u=2*Math.PI*x/size+.029*Math.sin(3*t+x*.015)+.01*Math.cos(5*t)
   const v=222+13*Math.sin(u*9+t)+11*Math.cos(u*24-t)+14*Math.sin(u*42+2*t)+10*Math.sin(u*76+3*t)
   data[y*(size+1)+1+x]=Math.min(255,Math.round(v))
  }
 }
 return Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
  chunk('IHDR',Buffer.concat([number(size),number(size),Buffer.from([8,0,0,0,0])])),
  chunk('IDAT',deflateSync(data)),chunk('IEND',Buffer.alloc(0))])
}
export function fibers(doc,p){
 const tex=doc.createTexture('Filaments').setMimeType('image/png').setImage(fiberMap())
 const mat=p.getMaterial()
 mat.setBaseColorTexture(tex)
 const uv=p.getAttribute('TEXCOORD_0')
 // Densely woven sections retain their longitudinal detail.
 for(let i=0;i<uv.getCount();i++){
  const [u,v]=uv.getElement(i,[])
  uv.setElement(i,[u,Math.min(1,v)])
 }
 mat.setRoughnessFactor(.57)
}
