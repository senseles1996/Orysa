// Calibrated lighting for the SS27 atlases. Low-frequency illumination is already
// in the source photos, so add directional contrast without relighting the albedo twice.
import { DoubleSide, ShaderMaterial, Vector3 } from 'three';

export const lights = [
  {key:[-.60,.54,.69], fill:[.48,.76,1], edge:[.45,.83,1]},
  {key:[.76,.38,.56], fill:[.94,.59,.49], edge:[1,.64,.34]},
  {key:[-.82,.24,.44], fill:[.66,.43,1], edge:[.95,.27,.75]},
  {key:[-.66,.45,.6], fill:[.79,.84,.94], edge:[.99,.87,.68]},
  {key:[-.79,.29,.55], fill:[.98,.76,.59], edge:[1,.68,.34]},
  {key:[-.74,.26,.55], fill:[.59,.51,.87], edge:[1,.46,.61]}
];

// Each projected eye is [pixel x, pixel y, vertical radius, eyelid slope].
// These are local to the 512px face inset of the 2048 x 2560 texture.
const runwaySockets={
  8:[[215,223,9.8,-.29],[318,226,9.8,.23]],
  9:[[210,211,9.8,0],[319,202,9.8,0]],
  10:[[213,258,8.1,0],[327,262,8.1,0]],
  11:[[187,228,9.8,0],[292,230,9.8,0]],
  12:[[190,288,9.8,0],[306,277,9.8,0]],
  13:[[198,234.5,9.7,-.21],[311,238,9.1,.05]],
  14:[[203,244.7,9.3,-.08],[310,242.8,8.7,.20]]
};
export function material(map, number) {
  const eyes=runwaySockets[number]||runwaySockets[8];

  const shader = new ShaderMaterial({
    side: DoubleSide,
    uniforms: {
      atlas:{value:map}, key:{value:new Vector3()}, tint:{value:new Vector3()},
      edge:{value:new Vector3()}, blink:{value:0}, modelID:{value:number},
      leftSocket:{value:eyes[0]},rightSocket:{value:eyes[1]},
      dye:{value:new Vector3(1,1,1)}, hairDye:{value:new Vector3(1,1,1)},
      glance:{value:0}
    },
    vertexShader:`
      #include <common>
      #include <skinning_pars_vertex>
      varying vec2 vUV, vZones;
      varying vec3 vN, vEye, bindPoint;
      attribute vec2 portraitZones;
      void main(){
        #include <skinbase_vertex>
        vec3 objectNormal = normal;
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vec4 mv = modelViewMatrix*vec4(transformed,1.);
        vEye = -mv.xyz;
        vUV = uv;
        vZones = portraitZones;
        vN = normalMatrix*objectNormal;
        bindPoint = position;
        gl_Position = projectionMatrix*mv;
      }`,
    fragmentShader:`
      uniform sampler2D atlas;
      uniform vec3 key, tint, edge, dye, hairDye;
      uniform float blink, modelID, glance;
      uniform vec4 leftSocket, rightSocket;
      varying vec2 vUV, vZones;
      varying vec3 vN, vEye, bindPoint;
      void main(){
        vec3 albedo = texture2D(atlas,vUV).rgb;
        albedo *= mix(vec3(1.),dye*dye,vZones.x)*mix(vec3(1.),hairDye*hairDye,vZones.y);
        // Resolve existing atlas detail only at portrait distance. Bound the
        // residual per channel to avoid halos at the lips and hairline.
        vec2 texel=1./vec2(2048.,2560.);
        vec2 footprint=fwidth(vUV)/texel;
        float headLight=modelID>7.?smoothstep(.817,.883,bindPoint.y):0.;
        float closeFace=headLight*(1.-smoothstep(1.25,3.,max(footprint.x,footprint.y)));
        if(closeFace>.001 && vUV.y>.802 && vUV.x<.248 && vZones.y<.01){
          vec3 around=texture2D(atlas,vUV+texel*vec2(1.,0.)).rgb+
            texture2D(atlas,vUV-texel*vec2(1.,0.)).rgb+
            texture2D(atlas,vUV+texel*vec2(0.,1.)).rgb+
            texture2D(atlas,vUV-texel*vec2(0.,1.)).rgb;
          vec3 band=clamp(albedo-.25*around,-.032,.032);
          albedo=max(vec3(0.),albedo+.48*closeFace*band);
        }
        // Keep the split neck and jacket islands continuous in bind space.
        if(modelID==3. && bindPoint.y>.838 && bindPoint.y<.89) {
          float side=abs(bindPoint.x);
          float fade=smoothstep(.838,.853,bindPoint.y)*(1.-smoothstep(.873,.89,bindPoint.y));
          float neckline=.034-.009*smoothstep(.0,.032,bindPoint.z);
          float throat=(1.-smoothstep(neckline-.002,neckline+.002,side))*smoothstep(-.027,.007,bindPoint.z);
          throat=mix(throat,1.,smoothstep(.861,.876,bindPoint.y)*smoothstep(-.026,-.005,bindPoint.z));
          vec2 neckUV=vec2(258.+bindPoint.x*1050.,218.+(.875-bindPoint.y)*1200.);
          vec3 neck=texture2D(atlas,neckUV/vec2(1024.,2304.)).rgb;
          vec2 lapel=vec2(768.+bindPoint.x*980.,235.+(.875-bindPoint.y)*1550.);
          vec3 jacket=texture2D(atlas,lapel/vec2(1024.,2304.)).rgb*mix(vec3(1.),dye*dye,vZones.x);
          float collar=1.-smoothstep(.873,.878,bindPoint.y);
          albedo=mix(albedo,mix(jacket,neck,throat),fade*max(throat,collar));
        }
        float wet = 0., sparkle = 0.;
        // The paired eyelid masks are in bind space. They remain locked to the
        // sockets when the head nods or turns. Sample skin above the lash line.
        if (bindPoint.y>.88 && (bindPoint.z>.025 || (modelID>7. && vUV.y>.8 && vUV.x<.25))) {
          bool rawEdge = modelID==3.;
          vec2 pp = vec2(bindPoint.x,1.-bindPoint.y) * (rawEdge?1497.:1509.);
          pp -= rawEdge ? vec2(3.,91.) : vec2(.5,121.);

          vec2 eye = vec2((abs(pp.x)-24.)/12.5,pp.y/6.);
          eye.y += eye.x*.15;
          if (modelID>7.) {
            vec2 pixel = vUV*vec2(2048.,2560.)-vec2(0.,2048.);
            vec4 socket = pixel.x<256.?leftSocket:rightSocket;
            eye=(pixel-socket.xy)/vec2(24.,socket.z);
            eye.y+=eye.x*socket.w;
          } else if (rawEdge) {
            // Anchor each eyelid to the portrait atlas, including its tilt.
            vec2 px = vUV*vec2(1024.,2304.);
            bool leftEye = px.x<263.;
            eye=(px-(leftEye?vec2(208.,1822.):vec2(319.,1825.)))/vec2(30.,12.);
            eye.y += eye.x*(leftEye?.14:-.14);
          } else if (modelID!=1.) {
            vec2 pixel = vUV * (modelID==7. ? vec2(1024.,2048.) : vec2(1536.,1536.));
            vec2 center = modelID==7.?vec2(512.,1718.):modelID==2.?vec2(768.,1175.):
              modelID==4.?vec2(256.,1198.):modelID==5.?vec2(768.,1213.):vec2(1280.,1184.);
            eye=vec2((abs(pixel.x-center.x)-(modelID==7.?55.:30.))/(modelID==7.?28.:15.),(pixel.y-center.y)/8.);
          }
          float aperture = 1.-smoothstep(.80,1.12,length(eye));
          if (abs(eye.x)<1.15 && abs(eye.y)<1.3) {
            vec3 iris = texture2D(atlas,vUV-vec2(glance*(rawEdge?.004:.0023),0.)).rgb;
            albedo = mix(albedo,iris,aperture);
            float curve = .28-.40*eye.x*eye.x;
            float line = mix(-1.17,curve,blink);
            float lower = mix(1.08,curve,blink);
            float lid = 1.-smoothstep(line-.11,line+.05,eye.y) + smoothstep(lower-.16,lower,eye.y);
            vec3 skin = texture2D(atlas,vUV-vec2(0.,(modelID==3.||modelID==1.?.011:.005)+eye.y*.002)).rgb;
            if(rawEdge)skin=texture2D(atlas,vec2(vUV.x,(vUV.x<.257?1845.:1848.)/2304.+eye.y*.0015)).rgb;
            float lashes = 1.-smoothstep(.03,.265,abs(eye.y-line));
            albedo = mix(albedo,skin*mix(.98,.32,lashes),aperture*clamp(lid+lashes,0.,1.)*smoothstep(0.,.28,blink));
            wet = aperture*(1.-blink);
            vec2 catchLight=(eye-vec2(glance*.115-.15+key.x*.06,-.24))*vec2(1.,.52);
            // The corneal highlight follows the iris. The tear line stays
            // attached to the lower lid, including a partial recorded wink.
            if(modelID>7.){
              wet*=1.-clamp(lid+lashes,0.,1.);
              catchLight.x-=glance*.081;
              float tear=1.-smoothstep(.035,.16,abs(eye.y-lower+.18+.21*eye.x*eye.x));
              sparkle=.095*tear*wet*closeFace;
            }
            sparkle+=wet*exp(-170.*dot(catchLight,catchLight));
          }
        }
        vec3 N = normalize(vN);
        vec3 V = normalize(vEye);
        vec3 L = normalize(key);
        float nv = max(dot(N,V),0.);
        float nl = dot(L,N);
        float face = smoothstep(.824,.874,bindPoint.y);
        float cloth = (1.-face)*smoothstep(.052,.101,bindPoint.y);
        float skin = face*smoothstep(.04,.16,albedo.r-albedo.b);
        float rough = mix(.41,.78,cloth);
        rough = mix(rough,.52,skin);
        rough = mix(rough,.24,wet);
        // Microfacet reflection with GGX distribution and Schlick fresnel.
        vec3 H = normalize(L+V);
        float nh = max(dot(N,H),0.);
        float a = rough*rough;
        float denom = nh*nh*(a*a-1.)+1.;
        float D = a*a/(3.14159*denom*denom+.0001);
        float k = (rough+1.)*(rough+1.)/8.;
        float G = .25/(mix(nv,1.,k)*mix(max(nl,0.),1.,k)+.0001);
        float F = .026 + .97*pow(1.-max(dot(H,V),0.),5.);
        float fresnel = pow(1.-nv,3.);
        float rim = pow(max(dot(N,normalize(vec3(.85,.35,-.32))),0.),2.);
        float diffuse = clamp((nl+.21+.19*skin)/(1.21+.19*skin),0.,1.);
        vec3 ambient = mix(vec3(.41),tint*.56+.12,.62);
        vec3 light = ambient + diffuse*vec3(.74,.726,.70);
        vec3 col = albedo * light + vec3(D*G*F*max(nl,0.))*(.55+wet);
        // Damp grazing light on scanned hair and under the jaw. Keep
        // the selected room light on textiles and the silhouette.
        vec3 rimTint=mix(edge,mix(edge,vec3(.74),.32),headLight);
        float edgeGain=1.-headLight*(.58+.17*max(0.,-N.y));
        col += (rim*.22+fresnel*.18)*rimTint*edgeGain*(.7+.4*cloth);
        // Warm diffuse wrap at the cheek terminator, with separate corneal reflections.
        float wrap=smoothstep(-.52,.27,nl)*(1.-smoothstep(.02,.65,nl));
        col += skin*wrap*albedo*vec3(.17,.055,.026);
        float tissue=headLight*skin*(1.-wet)*(1.-vZones.y);
        col+=tissue*albedo*(vec3(.10,.054,.035)*wrap+.045*(1.-diffuse));
        col+=headLight*vZones.y*albedo*rim*.16;
        col += sparkle*vec3(.41,.39,.35);
        float threads=pow(max(0.,1.-nv),4.)*cloth;
        col += threads*sqrt(albedo)*edge*.092;
        col += max(N.y,0.)*tint*.015*(1.-.61*headLight);
        col *= .78+.22*smoothstep(0.,.065,bindPoint.y);
        gl_FragColor = vec4(col,1.);
        #include <colorspace_fragment>
      }`
  });
  shader.map = map;
  return shader;
}
