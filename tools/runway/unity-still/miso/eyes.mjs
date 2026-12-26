// Freeze the open honey eye shader from static/miso-3d.js in bind-space UVs.
// Keep the JPEG coat atlas byte-for-byte intact for every other surface.
import sharp from 'sharp'
export async function eyes(doc,attr,add,view,p,posed,indices){
 const smooth=(a,b,v)=>{const f=Math.min(1,Math.max(0,(v-a)/(b-a)));return f*f*(3-2*f)}
 const a=Buffer.alloc(256*256*4)
 for(let i=0;i<256;i++)for(let j=0;j<256;j++){
   const x=(i-127.5)/80,y=(127.5-j)/80,u=x+.155,v=y-.10
   const s=Math.hypot(x,y),r=Math.hypot(u,v)
   const glow=.88+.12*Math.sin(Math.atan2(v,u)*23+3*r)
   const pupil=smooth(.83,1,Math.hypot(u/.50,v/.75))
   const glint=1-smooth(.095,.24,Math.hypot(u+.21,v-.31))+.65*(1-smooth(.03,.14,Math.hypot(u-.30,v+.38)))
   const m=Math.max(0,Math.min(1,.5-.6*v))
   for(let k=0;k<3;k++){
     const iris=([.32,.115,.02][k]*(1-m)+[1,.81,.31][k]*m)*glow
     const color=([.007,.005,.012][k]*(1-pupil)+iris*pupil)*(1-.72*smooth(.62,1,r))
     const lash=smooth(.76,1.015,s)
     const c=(1-lash)*(color*(1-glint)+2*glint)+[.024,.012,.008][k]*lash
     a[(256*j+i)*4+k]=Math.round(255*Math.min(1,c**(1/2.2)))
   }
   a[(256*j+i)*4+3]=Math.round(255*(1-smooth(.99,1.26,s)))
 }
 const map=doc.createTexture('honey').setImage(await sharp(a,{raw:{width:256,height:256,channels:4}}).png().toBuffer()).setMimeType('image/png')
 const mat=doc.createMaterial('Miso iris').setDoubleSided(true).setMetallicFactor(0).setRoughnessFactor(1).setAlphaMode('BLEND').setBaseColorFactor([.25,.25,.25,.9215686]).setBaseColorTexture(map).setEmissiveTexture(map).setEmissiveFactor([.67,.67,.67])
 for(const t of [mat.getBaseColorTextureInfo(),mat.getEmissiveTextureInfo()])t.setWrapS(33071).setWrapT(33071)
 const bind=p.getAttribute('POSITION').getArray(),v=[],uv=[],offset=view(0,0,.00048)
 for(const [cx,cy,rx,ry,sgn] of [[.0468,.5376,.011,.0083,1],[-.009,.5367,.0125,.0086,-1]]){
   for(let j=0;j<indices.length;j+=3){
     const face=[0,1,2].map(k=>3*indices[j+k])
     if(face.every(i=>bind[i+2]<.421)||face.every(i=>bind[i]>cx+.018)||face.every(i=>bind[i]<cx-.018)||
        face.every(i=>bind[i+1]>cy+.014)||face.every(i=>bind[i+1]<cy-.014))continue
     // Clip to the atlas square. Some WebGL importers ignore CLAMP_TO_EDGE
     // on translucent materials which would repeat the eyes on the muzzle.
     let poly=face.map(i=>{
       const x=(bind[i]-cx)/rx,y=(bind[i+1]-cy)/ry-x*sgn*.16
       return [.5+x/3.2,.5-y/3.2,...[0,1,2].map(k=>posed[i+k]+offset[k])]
     })
     for(const k of [0,1])for(const boundary of [0,1]){
       const src=poly
       poly=[]
       for(let i=0;i<src.length;i++){
         const a=src[i],b=src[(i+1)%src.length]
         const inside=p=>boundary===0?p[k]>=0:p[k]<=1
         if(inside(a))poly.push(a)
         if(inside(a)!==inside(b)){
           const t=(boundary-a[k])/(b[k]-a[k])
           poly.push(a.map((c,j)=>c+(b[j]-c)*t))
         }
       }
     }
     for(let i=1;i+1<poly.length;i++)for(const pt of [poly[0],poly[i],poly[i+1]]){
       uv.push(pt[0],pt[1])
       v.push(pt[2],pt[3],pt[4])
     }
   }
 }
 add('iris',doc.createPrimitive().setAttribute('POSITION',attr(v)).setAttribute('TEXCOORD_0',attr(uv,'VEC2')).setMaterial(mat))
}
