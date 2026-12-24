// Each row is one deliberately asymmetric facial pose. Left and right refer
// to the wearer. Unspecified muscles relax, even if the body clip smiles.
// Head offsets are in radians, added AFTER the skeletal performance.
const poses=[
  null, // 0 keeps the original capture, gesture response and blinks
  { // 1 Smile
    mouthSmile:[.76,.70],cheekSquint:[.44,.39],eyeSquint:.12,
    mouthDimple:.16,browOuterUp:.11,jawOpen:.046,head:[.006,0,.028]
  },
  { // 2 Laughter
    mouthSmile:[.91,.85],cheekSquint:.69,eyeSquint:.42,mouthUpperUp:.115,
    jawOpen:.36,browOuterUp:.16,browInnerUp:.18,head:[-.07,.017,-.032]
  },
  { // 3 Surprise
    browInnerUp:.80,browOuterUp:[.79,.72],eyeWide:.69,jawOpen:.34,
    mouthPucker:.17,head:[-.05,0,.01]
  },
  { // 4 Worry
    browInnerUp:.91,browDown:[.33,.27],eyeWide:.16,eyeSquint:.09,
    jawOpen:.10,mouthClose:.025,mouthPucker:.13,head:[.055,-.021,.047]
  },
  { // 5 Anger
    browDown:[.94,.89],eyeSquint:.45,noseSneer:.35,mouthUpperUp:.09,
    mouthPress:.27,mouthClose:.07,jawOpen:.055,head:[.068,0,-.009]
  },
  { // 6 Doubt
    browOuterUp:[.96,0],browDown:[0,.65],browInnerUp:.16,
    eyeSquint:[.026,.43],mouthDimple:[.045,.53],mouthPress:.14,
    mouthLeft:.22,head:[-.018,.058,.088]
  },
  { // 7 Wink
    browOuterUp:[0,.47],cheekSquint:[.55,.24],mouthSmile:[.72,.43],
    mouthDimple:[.34,.08],jawOpen:.036,head:[.016,-.015,-.052]
  },
  { // 8 Focus
    browDown:.46,eyeSquint:.23,mouthClose:.045,mouthPress:.15,
    mouthDimple:.095,head:[.092,-.012,.003]
  },
  { // 9 Disgust
    noseSneer:[.84,.67],mouthUpperUp:[.46,.21],cheekSquint:.21,
    browDown:[.36,.58],eyeSquint:.35,jawOpen:.12,head:[-.064,-.041,-.052]
  },
  { // 10 Smirk
    mouthSmile:[.67,.045],mouthDimple:[.45,.025],cheekSquint:[.34,.055],
    eyeSquint:[.18,.035],browOuterUp:[.035,.43],mouthLeft:.17,
    head:[-.028,-.057,.036]
  },
  { // 11 Delight
    mouthSmile:[.87,.93],cheekSquint:.38,browInnerUp:.49,browOuterUp:[.66,.73],
    eyeWide:.37,jawOpen:.29,mouthUpperUp:.09,head:[-.045,.018,.052]
  },
  { // 12 Sadness
    browInnerUp:.96,browDown:[.53,.47],eyeBlink:.13,mouthClose:.09,
    jawOpen:.104,head:[.135,.012,-.054],gaze:[-.038,.143]
  },
  { // 13 Fear
    browInnerUp:.88,browDown:.42,browOuterUp:.47,eyeWide:[.94,.89],
    jawOpen:.225,mouthUpperUp:.092,head:[.035,-.085,-.021],gaze:[.108,0]
  },
  { // 14 Curiosity
    browOuterUp:[.88,.23],browInnerUp:.46,eyeWide:[.44,.23],
    mouthSmile:[.29,.18],jawOpen:.107,head:[.059,.038,-.149]
  },
  { // 15 Pride
    mouthDimple:[.64,.55],mouthSmile:[.38,.43],eyeSquint:.25,
    cheekSquint:.16,browOuterUp:.22,head:[-.134,-.024,.018],gaze:[0,.045]
  },
  { // 16 Bashfulness
    mouthSmile:[.55,.4],cheekSquint:.36,browInnerUp:.27,eyeBlink:.108,
    head:[.121,.085,.101],gaze:[-.142,.148]
  },
  { // 17 Relief
    mouthSmile:.31,browInnerUp:.34,eyeBlink:.9,jawOpen:.16,
    cheekSquint:.15,head:[-.096,-.019,-.037]
  },
  { // 18 Thoughtfulness
    browDown:[.24,.57],browOuterUp:[.34,0],eyeSquint:.16,
    mouthDimple:[.4,.14],mouthPress:.28,head:[.008,-.072,-.071],gaze:[.206,-.121]
  },
  { // 19 Fatigue
    eyeBlink:[.48,.53],browInnerUp:.17,browOuterUp:.13,
    jawOpen:.175,head:[.118,.024,.034],gaze:[.021,.074]
  },
  { // 20 Tenderness
    mouthSmile:[.48,.525],cheekSquint:.28,eyeSquint:.15,
    browInnerUp:.57,browOuterUp:[.21,.14],head:[.048,-.013,.121]
  }
];
const smooth=x=>x<=0?0:x>=1?1:x*x*(3-2*x);
const limit=x=>Math.min(1,Math.max(0,x));

// Closed-form, critically damped muscle response. A change of expression
// midway through the last one starts with the current position AND velocity.
function muscle(rate){
  let x=0,v=0;
  return (target,dt,snap)=>{
    if(snap){v=0;return x=target;}
    const d=x-target,h=v+rate*d,e=Math.exp(-rate*dt);
    x=target+(d+h*dt)*e;
    v=(v-h*rate*dt)*e;
    return x;
  };
}

export function portraitEmotions(faces,bones,id){
  // Resolve names once on all matching meshes. Eyelashes and lower teeth
  // must follow the same pose as the skin. Some heads have extra lip shapes.
  const channels=[];
  const seed=id*.61803398875%1,side=id%2?1:-1;
  const names=new Set(poses.slice(1).flatMap(p=>Object.keys(p)));
  names.delete('head');
  names.delete('gaze');
  for(const dir of ['Down','Up','In','Out'])names.add('eyeLook'+dir);
  for(const key of names){
    const single=['jawOpen','mouthClose','mouthPucker','browInnerUp','mouthLeft'].includes(key);
    for(let i=0;i<(single?1:2);i++){
      const name=key+(single?'':i?'Right':'Left'),links=[];
      for(const mesh of faces){
        const j=mesh.morphTargetDictionary?.[name];
        if(j!=null)links.push({weights:mesh.morphTargetInfluences,j});
      }
      if(!links.length)continue;
      const values=poses.map(p=>{
        const value=p?.[key]||0;
        return Array.isArray(value)?value[side>0?i:1-i]:value;
      });
      const upper=key.startsWith('brow')||key.startsWith('eye');
      const rate=key==='eyeBlink'?42:upper?20:key==='jawOpen'?18:15;
      channels.push({key,i,upper,links,values,relax:muscle(rate),move:muscle(rate)});
    }
  }
  const head=[muscle(13),muscle(12),muscle(12)],eyes=[bones.LeftEye,bones.RightEye];
  const lookX=muscle(29),lookY=muscle(25);
  const laugh=muscle(15),speech=muscle(16),rounding=muscle(23),emphasis=muscle(14);
  let selected=0,age=0;
  return (dt,key,time,choice,blink,freeze)=>{
    const index=Number.isInteger(choice)&&poses[choice]?choice:0;
    if(selected!==index){selected=index;age=0;}
    age+=dt;
    // A still or reduced-motion preview shows the apex of the expression.
    const t=freeze?.47:age;
    const pose=poses[index],w=t%(3.75+.7*seed);
    const wink=index===7?smooth((w-.27)/.105)*smooth((.71-w)/.18):0;
    const burst=smooth((.87+Math.cos(2.67*t-.97))*.82);
    const ha=.5+.5*Math.sin(t*23.4+.9*Math.sin(t*3.8)-2.1);
    const ripple=laugh(index===2?burst*(ha-.36):0,dt,freeze);
    const accent=index===3?.8+.23*Math.exp(-.8*t)+.1*Math.cos(2.8*t):1;
    const pulse=.95+.047*Math.sin(2.31*t+seed*5)+.021*Math.sin(t*4.13);
    // Silent conversational articulation. Keep the underlying emotion
    // between syllables and ease the jaw back when changing the action.
    const syllable=time*14.8+1.25*Math.sin(3.81*time);
    const phrase=smooth(.63+.84*Math.sin(2.71*time));
    const talk=key===18?phrase:0;
    const jaw=speech(talk*(.15+.089*Math.sin(syllable)+.05*Math.sin(1.85*syllable)),dt,freeze);
    const round=rounding(talk*.079*(1+Math.cos(.55*syllable)),dt,freeze);
    const brow=emphasis(talk*(.09+.064*Math.cos(3.64*time)),dt,freeze);
    const nod=pose?.head;
    const pitch=head[0]((nod?.[0]||0)*accent,dt,freeze);
    const yaw=head[1]((nod?.[1]||0)*side*pulse,dt,freeze);
    const tilt=head[2](((nod?.[2]||0)*pulse-.041*wink)*side,dt,freeze);
    bones.Head.rotateX(pitch-.054*ripple);
    bones.Head.rotateY(yaw);
    bones.Head.rotateZ(tilt);
    bones.Spine2.rotateX(-.025*ripple);
    // A shy or thoughtful glance leads the head. Ease back to eye contact
    // between glances, including when a second pose interrupts the first.
    const glance=.24+.76*smooth((w-.04)/.29)*smooth((2.26-w)/.78);
    const x=lookX((pose?.gaze?.[0]||0)*side*glance,dt,freeze);
    const y=lookY((pose?.gaze?.[1]||0)*glance,dt,freeze);
    for(const eye of eyes){
      eye.rotateY(x-.72*yaw);
      eye.rotateX(y-.56*pitch+.023*ripple);
    }
    for(const channel of channels){
      const {key:k,i,links,values,upper}=channel;
      const lid=k.startsWith('eyeLook');
      const cover=channel.relax((lid?pose?.gaze:pose)?1:0,dt,freeze);
      let target=values[index]*(upper?accent*(.94+.075*Math.cos(t*3.1+.19*i)):pulse);
      if(index===2&&k==='jawOpen')target=.25+burst*(.055+.21*ha);
      if(k==='eyeBlink'){
        if(index===7)target=(side>0?i===0:i===1)?wink:0;
        if(index===17)target*=.17+.83*smooth((w-.12)/.24)*smooth((1.36-w)/.63);
      }
      if(index===19&&k==='jawOpen')target*=.38+.62*smooth((w-.07)/.38)*smooth((1.46-w)/.68);
      // The eyeLook shapes drive both the eyelid and its lash line.
      if(lid){
        const outward=i===0?x:-x;
        const angle=k==='eyeLookDown'?y:k==='eyeLookUp'?-y:k==='eyeLookOut'?outward:-outward;
        target=limit(angle*2.15);
      }
      const weight=channel.move(target,dt,freeze);
      for(const {weights,j} of links){
        let value=weights[j]*(1-cover)+weight;
        if(k==='eyeBlink'){
          // A wink never forces the second eye shut. Normal blinks still
          // close both eyelids between winks, including over wide eyes.
          value=Math.max(value,blink[i]*(1-wink));
        }else if(k==='eyeWide'||k==='eyeSquint'||lid)value*=1-blink[i];
        else if(k==='jawOpen')value+=jaw*(1-.91*value);
        else if(k==='mouthClose'||k==='mouthPress')value*=1-2.6*jaw;
        else if(k==='mouthPucker')value+=round;
        else if(k==='browInnerUp')value+=brow*(1-value);
        weights[j]=limit(value);
      }
    }
  };
}
