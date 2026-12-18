// Calibrated lighting for the SS27 atlases. Low-frequency illumination is already
// in the source photos, so add directional contrast without relighting the albedo twice.
import { ShaderMaterial, Vector3 } from 'three';

export const lights = [
  {key:[-.60,.54,.69], fill:[.48,.76,1], edge:[.45,.83,1]},
  {key:[.76,.38,.56], fill:[.94,.59,.49], edge:[1,.64,.34]},
  {key:[-.82,.24,.44], fill:[.66,.43,1], edge:[.95,.27,.75]}
];

export function material(map, number) {
  const shader = new ShaderMaterial({
    uniforms: {
      atlas:{value:map}, key:{value:new Vector3()}, tint:{value:new Vector3()},
      edge:{value:new Vector3()}, blink:{value:0}, modelID:{value:number},
      dye:{value:new Vector3(1,1,1)}, hairDye:{value:new Vector3(1,1,1)},
      glance:{value:0}, wind:{value:0}, inertia:{value:0}, stride:{value:0}
    },
    vertexShader:`
      #include <common>
      #include <skinning_pars_vertex>
      varying vec2 vUV, vZones;
      varying vec3 vN, vEye, bindPoint;
      uniform float wind, modelID, inertia, stride;
      attribute vec2 portraitZones;
      void main(){
        #include <skinbase_vertex>
        vec3 objectNormal = normal;
        #include <skinnormal_vertex>
        #include <begin_vertex>
        // Fabric moves most at the free hems and lags the torso during each step.
        float hem = smoothstep(.37,.46,position.y)*(1.-smoothstep(.46,.54,position.y));
        float flutter = .0016*sin(wind+41.*position.x)+.0013*stride*cos(2.4*wind+position.x*34.);
        float skirt = modelID==5. ? (1.-smoothstep(.1,.47,position.y))*smoothstep(.065,.09,position.y) : 0.;
        float cloth = max(hem,skirt);
        transformed += normal*cloth*flutter;
        transformed.xz += cloth*vec2(position.z,-position.x)*(.11*inertia+.017*sin(wind));
        float lock = smoothstep(.88,.921,position.y)*(1.-smoothstep(.971,1.,position.y));
        transformed.xz += vec2(.0045,.002)*lock*inertia*smoothstep(.032,.061,abs(position.x));

        if (modelID==7.) {
          // The outside of the bob is free to move. Lock roots and jaw in place.
          float hair = smoothstep(.853,.879,position.y) * (1.-smoothstep(.942,.99,position.y))
                     * max(smoothstep(.032,.068,abs(position.x)),smoothstep(.018,.045,-position.z));
          float sweep = sin(wind*1.24 - position.y*22.) + .42*sin(wind*2.27 + position.x*56.);
          transformed.xz += vec2(.0032,.0018)*hair*sweep;
        }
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
      varying vec2 vUV, vZones;
      varying vec3 vN, vEye, bindPoint;
      void main(){
        vec3 albedo = texture2D(atlas,vUV).rgb;
        albedo *= mix(vec3(1.),dye*dye,vZones.x)*mix(vec3(1.),hairDye*hairDye,vZones.y);
        float wet = 0., sparkle = 0.;
        // The paired eyelid masks are in bind space. They remain locked to the
        // sockets when the head nods or turns. Sample skin above the lash line.
        if (bindPoint.y>.88 && bindPoint.z>.025) {
          bool leo = modelID==3.;
          vec2 pp = vec2(bindPoint.x,1.-bindPoint.y) * (leo?1497.:1509.);
          pp -= leo ? vec2(3.,91.) : vec2(.5,121.);

          vec2 eye = vec2((abs(pp.x)-24.)/12.5,pp.y/6.);
          eye.y += eye.x*.15;
          if (!leo && modelID!=1.) {
            vec2 pixel = vUV * (modelID==7. ? vec2(1024.,2048.) : vec2(1536.,1536.));
            vec2 center = modelID==7.?vec2(512.,1718.):modelID==2.?vec2(768.,1175.):
              modelID==4.?vec2(256.,1198.):modelID==5.?vec2(768.,1213.):vec2(1280.,1184.);
            eye=vec2((abs(pixel.x-center.x)-(modelID==7.?55.:30.))/(modelID==7.?28.:15.),(pixel.y-center.y)/8.);
          }
          float aperture = 1.-smoothstep(.80,1.12,length(eye));
          if (abs(eye.x)<1.15 && abs(eye.y)<1.3) {
            vec3 iris = texture2D(atlas,vUV-vec2(glance*.0023,0.)).rgb;
            albedo = mix(albedo,iris,aperture);
            float curve = .28-.40*eye.x*eye.x;
            float line = mix(-1.17,curve,blink);
            float lower = mix(1.08,curve,blink);
            float lid = 1.-smoothstep(line-.11,line+.05,eye.y) + smoothstep(lower-.16,lower,eye.y);
            vec3 skin = texture2D(atlas,vUV-vec2(0.,(modelID==3.||modelID==1.?.011:.005)+eye.y*.002)).rgb;
            float lashes = 1.-smoothstep(.03,.265,abs(eye.y-line));
            albedo = mix(albedo,skin*mix(.98,.32,lashes),aperture*clamp(lid+lashes,0.,1.)*smoothstep(0.,.28,blink));
            wet = aperture*(1.-blink);
            vec2 catchLight=(eye-vec2(glance*.115-.15+key.x*.06,-.24))*vec2(1.,.52);
            sparkle=wet*exp(-170.*dot(catchLight,catchLight));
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
        col += (rim*.22+fresnel*.18)*edge*(.7+.4*cloth);
        // Warm diffuse wrap at the cheek terminator, with separate corneal reflections.
        float wrap=smoothstep(-.52,.27,nl)*(1.-smoothstep(.02,.65,nl));
        col += skin*wrap*albedo*vec3(.17,.055,.026);
        col += sparkle*vec3(.41,.39,.35);
        float threads=pow(max(0.,1.-nv),4.)*cloth;
        col += threads*sqrt(albedo)*edge*.092;
        col += max(N.y,0.)*tint*.015;
        col *= .78+.22*smoothstep(0.,.065,bindPoint.y);
        gl_FragColor = vec4(col,1.);
        #include <colorspace_fragment>
      }`
  });
  shader.map = map;
  return shader;
}
