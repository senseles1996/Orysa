// Keep one WebGL context per slot. The scan renderer is still used by archived
// campaigns. The three new FBXs have their own materials and animation clips.
export function dispatch(version, options, legacy, engine) {
  let active, rigged, disposed=false, generation=0;
  const pending=new Map();
  const api={
    async select(node,index) {
      if(disposed)return;
      const id=index+1, modern=id>=15 && id<=17;
      const token=++generation;
      if(active && modern!==rigged){active.dispose();active=null;}
      if(!active){
        if(modern){
          const mod=await import('./portrait-player.js?v='+encodeURIComponent(version));
          if(disposed || token!==generation)return;
          active=mod.portraitPlayer(engine,version,options);
        }else active=legacy(version,options);
        rigged=modern;
        for(const [key,args] of pending)active[key]?.(...args);
      }
      return active.select(node,index);
    },
    dispose(){disposed=true;generation++;active?.dispose();active=null;pending.clear();},
    snapshot(){if(!active)throw Error('Select a model');return active.snapshot();}
  };
  for(const key of ['turn','light','suspend','frame','react','gaze','pose','portrait','fit']){
    api[key]=(...args)=>{
      if(disposed)return;
      if(['light','suspend','frame'].includes(key))pending.set(key,args);
      active?.[key]?.(...args);
    };
  }
  return api;
}
