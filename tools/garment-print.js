// Print in rest coordinates (metres), before skinning. The same mesh can
// change its fabric without reloading the GLB or recompiling the material.
const styles = { tshirt: 1, hoodie: 2, sweater: 3, shirt: 4, blazer: 5, jacket: 6, inner: 7,
  jeans: 8, shorts: 9, skirt: 10, trousers: 11, cargo: 12,
  sneakers: 13, boots: 14, platform: 15, sandals: 16, shoes: 17,
  orysa_loop: 18, orysa_pulse: 19, orysa_grid: 20, sofia_biker: 21, sofia_bomber: 22, sofia_lilac: 23, sofia_trench: 24 };

export function setGarmentPrint(material, item) {
  const style = styles[item] || 0;
  if (material.userData.printStyle) {
    material.userData.printStyle.value = style;
    return;
  }
  const uniform = material.userData.printStyle = { value: style };
  const rim = material.onBeforeCompile;
  material.onBeforeCompile = shader => {
    rim(shader);
    shader.uniforms.orysaPrint = uniform;
    shader.vertexShader = 'varying vec3 clothPoint;\n' + shader.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nclothPoint = position;');
    shader.fragmentShader = fabric + shader.fragmentShader.replace(
      '#include <map_fragment>',
      '#include <map_fragment>\ndiffuseColor.rgb = garment(diffuseColor.rgb);');
  };
  material.customProgramCacheKey = () => 'orysa-dawn-rim-print';
}

const fabric = /* glsl */ `
varying vec3 clothPoint;
uniform int orysaPrint;

// Smooth edges for both close-ups and small wardrobe thumbnails.
float ink(float d, float width) {
  return 1.0 - smoothstep(-width, width, d);
}
vec3 garment(vec3 base) {
  vec2 p = clothPoint.xy;
  float x = abs(p.x);
  float y = p.y - 1.235;
  float aa = max(0.0005, length(fwidth(p)) * 0.55);
  vec3 cream = vec3(0.94, 0.80, 0.57);
  vec3 red = vec3(0.76, 0.068, 0.033);
  vec3 navy = vec3(0.009, 0.019, 0.045);
  if (orysaPrint >= 21) {
    bool biker=orysaPrint==21;
    bool trench=orysaPrint==24;
    float seam=abs(p.x+(biker ? (y+.18)*.35 : 0.));
    float glint=ink(abs(seam-.033)-.002,aa)*step(.01,clothPoint.z);
    if (trench) {
      float belt=ink(abs(y+.23)-.023,aa);
      return mix(base,base*.5,belt*.68+glint*.6);
    }
    if (orysaPrint==22 || orysaPrint==23) {
      float cuff=ink(y+.35,aa);
      base*=1.-cuff*(.17+.1*sin(p.x*590.));
    }
    return mix(base,vec3(.65,.61,.60),glint*.83);
  }
  if (orysaPrint >= 18 && orysaPrint <= 20) {
    vec3 violet = vec3(0.32,0.095,0.94);
    vec3 pearl = vec3(0.92,0.92,1.0);
    bool pulse = orysaPrint == 19;
    bool grid = orysaPrint == 20;
    bool front = clothPoint.z > 0.0;
    if (grid) {
      // Tonal windowpane weave. Offset the front badge past the placket.
      vec2 cell = abs(mod(p+0.026,0.052)-0.026);
      base = mix(base,navy,0.32*ink(min(cell.x,cell.y)-0.0013,aa));
    } else if (pulse) {
      float rail = abs(y-0.24*x+0.079);
      base = mix(base,violet,ink(rail-0.012,aa));
      base = mix(base,pearl,ink(abs(rail-0.021)-0.002,aa));
    }
    float size = front ? (grid ? 0.036 : pulse ? 0.060 : 0.095) : 0.112;
    vec2 q = vec2(p.x,y);
    if (front && grid) q -= vec2(0.083,0.032);
    if (front && pulse) q.y -= 0.024;
    q /= size;
    // Gerono lemniscate, outlined so the ribbon reads on either light or dark fabric.
    float d = abs(length(vec2(q.x*q.x,q.y))-abs(q.x))*size;
    base = mix(base,navy,ink(d-size*0.142,aa));
    vec3 ribbon = mix(violet,pearl,smoothstep(-0.65,0.55,q.x+q.y));
    return mix(base,ribbon,ink(d-size*0.089,aa));
  }
  if (orysaPrint == 1 && clothPoint.z > 0.0) {
    // A setting sun and two ridges inside a circular chest print.
    vec2 q = vec2(p.x, y);
    float r = length(q);
    vec3 sunset = mix(red, cream, smoothstep(-0.05, 0.095, y));
    sunset = mix(sunset, cream, ink(length(q-vec2(0.024,0.031))-0.029,aa));
    float ridge = min(abs(q.x+0.043)*0.88-0.033, abs(q.x-0.046)*0.76-0.012);
    sunset = mix(sunset, vec3(0.11,0.20,0.22), ink(y+ridge,aa));
    sunset = mix(sunset, navy, ink(y+0.055-0.027*sin(39.0*q.x),aa));
    base = mix(base, sunset, ink(r-0.09,aa));
    base = mix(base, cream, ink(abs(r-0.098)-0.002,aa));
  } else if (orysaPrint == 2) {
    float v = y - min(x,0.21)*0.47 + 0.045;
    base = mix(base, cream, ink(abs(v)-0.024,aa));
    base = mix(base, red, ink(abs(v+0.042)-0.010,aa));
  } else if (orysaPrint == 3) {
    // Woven diamond band with a pair of narrow borders.
    float cell = abs(mod(p.x+0.042,0.084)-0.042);
    float d = cell + abs(y);
    float edge = abs(abs(y)-0.068);
    base = mix(base,navy,ink(abs(y)-0.054,aa));
    base = mix(base,cream,ink(abs(d-0.033)-0.006,aa));
    base = mix(base,red,ink(d-0.017,aa));
    base = mix(base,cream,ink(edge-0.004,aa));
    base = mix(base,cream,ink(abs(cell-0.042)+abs(y)-0.009,aa));
  } else if (orysaPrint == 4) {
    vec2 grid = abs(mod(p+0.04,0.08)-0.04);
    vec2 bands = 1.0-smoothstep(vec2(0.011-aa),vec2(0.011+aa),grid);
    base *= (1.0-0.46*bands.x)*(1.0-0.46*bands.y);
    float thread = min(abs(grid.x-0.023),abs(grid.y-0.023));
    base = mix(base,cream,0.46*ink(thread-0.0015,aa)*min(1.0,0.002/aa));
  } else if (orysaPrint == 5) {
    float pin = abs(mod(p.x+0.014,0.028)-0.014);
    base = mix(base,cream,0.28*ink(pin-0.0012,aa)*min(1.0,0.002/aa));
  } else if (orysaPrint == 6) {
    float panel = y - 0.081 + min(x,0.21)*0.28;
    base = mix(base, navy, 0.89*ink(-panel,aa));
    base = mix(base, cream, ink(abs(panel)-0.003,aa));
  }
  if (orysaPrint == 7) return vec3(0.76, 0.69, 0.55);
  if (orysaPrint == 8) {
    // Turned denim cuff with a double row of honey-coloured thread.
    base = mix(base, base * 1.8 + vec3(0.045,0.055,0.07), ink(p.y-0.148,aa));
    float stitch = min(abs(p.y-0.144),abs(p.y-0.134));
    base = mix(base,cream,0.66*ink(stitch-0.0018,aa));
  } else if (orysaPrint == 9) {
    float hem = p.y - 0.60;
    base = mix(base,cream,ink(abs(hem)-0.012,aa));
    base = mix(base,red,ink(abs(hem-0.026)-0.005,aa));
  } else if (orysaPrint == 10) {
    // Bias-cut tartan with contrasting hem tape.
    vec2 bias = abs(mod(vec2(p.y+p.x,p.y-p.x)+0.065,0.13)-0.065);
    vec2 bands = 1.0-smoothstep(vec2(0.017-aa),vec2(0.017+aa),bias);
    base *= (1.0-0.56*bands.x)*(1.0-0.56*bands.y);
    float stripe = min(abs(bias.x-0.038),abs(bias.y-0.038));
    base = mix(base,cream,0.48*ink(stripe-0.0025,aa)*min(1.0,0.004/aa));
    base = mix(base,navy,ink(p.y-0.591,aa));
    base = mix(base,cream,ink(abs(p.y-0.584)-0.003,aa));
  } else if (orysaPrint == 11) {
    float pin = abs(mod(x+0.014,0.028)-0.014);
    base = mix(base,cream,0.23*ink(pin-0.0012,aa)*min(1.0,0.002/aa));
  } else if (orysaPrint == 12) {
    base *= 1.0-0.55*ink(p.y-0.175,aa);
    base *= 1.0-0.38*ink(abs(p.y-0.463)-0.054,aa);
  } else if (orysaPrint >= 13) {
    float z = clothPoint.z;
    float sole = p.y - 0.025 - max(z-0.155,0.0)*0.23;
    if (orysaPrint == 13) {
      base = mix(base,cream,ink(sole,aa));
      base = mix(base,red,ink(abs(sole-0.009)-0.005,aa));
      base = mix(base,cream,ink(abs(z-0.04+p.y*0.6)-0.014,aa)*smoothstep(0.04,0.06,p.y));
    } else if (orysaPrint == 14 || orysaPrint == 15) {
      bool high = orysaPrint == 15;
      base = mix(base,navy,ink(sole-(high ? 0.026 : 0.0),aa));
      float trim = high ? 0.023 : 0.002;
      base = mix(base,high ? cream : vec3(0.48,0.22,0.06),ink(abs(sole-trim)-0.004,aa));
      base = mix(base,navy,ink(0.17-p.y,aa));
    } else if (orysaPrint == 16) {
      base = mix(base,cream,ink(sole,aa));
      base = mix(base,navy,ink(abs(z-0.14)-0.023,aa)*smoothstep(0.024,0.045,p.y));
    } else {
      base *= 1.0-0.7*ink(sole,aa);
      base *= 1.0-0.35*ink(0.15-z,aa);
    }
  }
  return base;
}
`;
