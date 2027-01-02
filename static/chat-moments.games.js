// One-device quick games. Timers and pending AI moves belong to a single mounted round.
window.OrysaLivingGames = (root, {t,button,select,draw,hero,perform,motion,notify})=>{
  const all=[], categories=[t("Числа","Numbers"),t("Пам’ять","Memory"),t("Логіка","Logic"),t("Поле","Board"),t("Увага","Focus")];
  const add=(uk,en,start)=>all.push({name:t(uk,en),start});
  const rand=n=>Math.floor(Math.random()*n);
  const choose=arr=>arr[rand(arr.length)];
  const seq=(n=9)=>Array.from({length:n},(_,i)=>i);
  const shuffle=arr=>{
    arr=arr.slice();
    for(let i=arr.length-1;i>0;i--) {const k=rand(i+1);[arr[k],arr[i]]=[arr[i],arr[k]];}
    return arr;
  };
  const colors=["🍎","🍋","🍇","🥝","🍊","🫐","🍒","🍐","🥥","🍑","🥭","🍓"];
  const fruit=()=>shuffle(colors).slice(0,9);
  const stars=["✦","●","■","▲","◆","♥","✿","✕","☾"];
  const near=(i,j)=>Math.abs(i%3-j%3)+Math.abs(Math.floor(i/3)-Math.floor(j/3))===1;
  const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
  const win=(a,x)=>lines.some(line=>line.every(i=>a[i]===x));
  const cat=select(t("Жанр","Genre"),categories);
  const game=select(t("Мінігра","Minigame"),[]);
  const top=document.createElement("div"),pet=document.createElement("span"),hint=document.createElement("strong");
  top.className="lw8-game-head";pet.className="lw-partner";
  hint.setAttribute("role","status");top.append(pet,hint);
  const board=document.createElement("div");board.className="lw8-board";board.dir="ltr";
  const again=button(t("Грати","Play"),play);
  const scope=new Set();
  let playing=false, hit=()=>{},values=[],cells=[];
  const tiles=seq().map(i=>{const b=button("",()=>{if(playing)hit(i);});board.append(b);return b;});
  function cancel(){for(const id of scope)clearTimeout(id);scope.clear();playing=false;hit=()=>{};}
  function delay(ms,fn){const id=setTimeout(()=>{scope.delete(id);if(playing)fn();},ms);scope.add(id);}
  function say(msg){hint.textContent=msg;}
  function render(arr,selected=[],inactive=[]){
    values=arr;cells=selected;
    tiles.forEach((b,i)=>{
      b.textContent=arr[i]??"";
      b.classList.toggle("picked",selected.includes(i));
      b.disabled=inactive.includes(i);
      b.setAttribute("aria-label",(i+1)+" · "+(arr[i]??""));
    });
  }
  function finish(success,msg="") {
    cancel();tiles.forEach(b=>b.disabled=true);
    say((success?t("Вийшло!","You did it!"):t("Спробуй ще","Try again"))+(msg?" · "+msg:""));
    draw(pet,success?"cup":"hmm",hero(),true);
    if (success) {perform(pet,22,27);notify();}
  }
  function ordered(arr,targets,instruction,hide=false) {
    let done=[];
    render(arr);say(instruction);
    hit=i=>{
      if(i!==targets[done.length]) return finish(false);
      done.push(i);
      render(hide?arr.map((x,k)=>done.includes(k)?x:"·"):arr,done,done);
      if(done.length===targets.length) finish(true);
    };
  }
  function collect(arr,target,instruction) {
    const done=[];
    render(arr);say(instruction);
    hit=i=>{
      if(!target.includes(i)) return finish(false);
      done.push(i);render(arr,done,done);
      if(done.length===target.length)finish(true);
    };
  }
  function reveal(arr,msg,next,seconds=1900){
    say(msg);render(arr,[],seq());delay(seconds,next);
  }
  function sortNumbers(reverse,cover=false){
    const a=shuffle(seq().map(x=>x+1)), order=seq().sort((i,j)=>reverse?a[j]-a[i]:a[i]-a[j]);
    ordered(a,order,reverse?"9 → 1":"1 → 9",cover);
  }
  add("Підйом","Climb",()=>sortNumbers(false));
  add("Зворотний відлік","Countdown",()=>sortNumbers(true));
  for (const [ua,en,sign,fn] of [
    ["Сума","Sum","+ ",(x,y)=>x+y],["Добуток","Product","×",(x,y)=>x*y],
    ["Різниця","Distance","−",(x,y)=>Math.abs(x-y)]]) {
    add(ua,en,()=>{
      const a=shuffle(seq().map(i=>i+1)),goal=fn(a[0],a[1]),b=shuffle(a);
      say((sign==="−"?"|A − B|":"A "+sign+" B")+" = "+goal);render(b);
      hit=i=>{if(!cells.length)render(b,[i]);else if(i===cells[0])render(b);else finish(fn(b[cells[0]],b[i])===goal);};
    });
  }
  add("Прості числа","Primes",()=>{
    const a=shuffle(seq(20)).slice(0,9).map(n=>n+2);a[0]=2;
    collect(a,seq().filter(i=>[2,3,5,7,11,13,17,19].includes(a[i])),t("Знайди всі прості числа","Find all prime numbers"));
  });
  add("Трійка","Triples",()=>{
    const a=shuffle(seq(12)).slice(0,9).map(x=>x+1);
    collect(a,seq().filter(i=>a[i]%3===0),t("Збери кратні трьом","Collect multiples of three"));
  });
  add("Баланс","Balance",()=>{
    const a=shuffle(seq().map(x=>x+1));
    say(t("Три числа із сумою 15","Three numbers totaling 15"));render(a);
    hit=i=>{const c=[...cells,i];render(a,c,c);if(c.length===3)finish(c.reduce((s,k)=>s+a[k],0)===15);};
  });
  add("Усна лічба","Mental math",()=>{
    const a=shuffle(seq(30)).slice(0,9).map(x=>x+5),n=rand(9),k=2+rand(3);
    say(k+" × "+Math.ceil(a[n]/k)+" − "+(k*Math.ceil(a[n]/k)-a[n])+" = ?");render(a);hit=i=>finish(i===n);
  });
  add("Середина","Median",()=>{
    const a=shuffle(seq(40)).slice(0,9);say(t("Знайди медіану","Find the median"));render(a);
    hit=i=>finish(a[i]===a.slice().sort((a,b)=>a-b)[4]);
  });

  add("Двійнята","Pairs",()=>{
    const f=fruit().slice(0,4),a=shuffle([...f,...f,"★"]),done=[a.indexOf("★")];
    const show=(extra=[])=>render(a.map((x,i)=>done.includes(i)||extra.includes(i)?x:"?"),done,[...done,...extra]);
    say(t("Відкрий чотири пари","Uncover four pairs"));show();
    let pick=-1,busy=false;
    hit=i=>{
      if(busy)return;
      if(pick===-1){pick=i;show([i]);return;}
      if(a[pick]===a[i]){done.push(pick,i);pick=-1;show();if(done.length===9)finish(true);}
      else {busy=true;show([pick,i]);delay(690,()=>{pick=-1;busy=false;show();});}
    };
  });
  add("Сліди","Footprints",()=>sortNumbers(false,true));
  add("Схованка","Hidden fruit",()=>{
    const a=fruit(),n=rand(9);reveal(a,t("Запам’ятай фрукти","Remember the fruit"),()=>{
      say(t("Де ","Where is ")+a[n]+"?");render(seq().map(()=>"?"));hit=i=>finish(i===n);
    });
  });
  add("Заміна","Swap",()=>{
    const a=fruit(),[i,j]=shuffle(seq());
    reveal(a,t("Які два поміняються?","Which two will swap?"),()=>{
      [a[i],a[j]]=[a[j],a[i]];collect(a,[i,j],t("Знайди обидва","Find both"));
    },2800);
  });
  add("Сузір’я","Constellation",()=>{
    const path=shuffle(seq()).slice(0,4);
    reveal(seq().map(i=>path.includes(i)?"⭐":"·"),t("Запам’ятай зірки","Remember the stars"),()=>
      collect(seq().map(()=>"·"),path,t("Віднови сузір’я","Restore the constellation")));
  });
  function echo(backward) {
    const path=shuffle(seq()).slice(0,4),a=shuffle(stars);
    say(backward?t("Запам’ятай навпаки","Remember in reverse"):t("Запам’ятай порядок","Remember the sequence"));
    render(a,[],seq());path.forEach((n,i)=>delay(300+i*550,()=>render(a,[n],seq())));
    delay(2600,()=>ordered(a,backward?path.reverse():path,t("Твоя черга","Your turn")));
  }
  add("Відлуння","Echo",()=>echo(false));
  add("Перемотка","Rewind",()=>echo(true));
  add("Пропажа","Missing one",()=>{
    const a=fruit(),n=rand(9);
    reveal(a,t("Що зникне?","What will disappear?"),()=>{
      const left=shuffle(a.filter((_,i)=>i!==n)),b=shuffle(a);
      say(left.join(" ")+" · ?");render(b);hit=i=>finish(b[i]===a[n]);
    },2600);
  });
  add("Парні сліди","Even trails",()=>{
    const a=shuffle(seq().map(n=>n+1));
    reveal(a,t("Запам’ятай парні числа","Remember the even numbers"),()=>
      collect(seq().map(()=>"?"),seq().filter(i=>a[i]%2===0),t("Знайди чотири парні","Find all four evens")));
  });
  add("Рекорд","High mark",()=>{
    const a=shuffle(seq(90)).slice(0,9).map(x=>x+10),n=a.indexOf(Math.max(...a));
    reveal(a,t("Запам’ятай найбільше","Remember the highest number"),()=>{
      render(seq().map(()=>"?"));say(t("Де максимум?","Where was the maximum?"));hit=i=>finish(i===n);
    },1250);
  });

  add("Зайвий","Odd one out",()=>{
    const [x,y]=fruit(),n=rand(9);
    render(seq().map(i=>i===n?x:y));say(t("Знайди зайвий","Find the odd one out"));hit=i=>finish(i===n);
  });
  add("Єдиний","Singleton",()=>{
    const f=fruit(),a=shuffle([...f.slice(0,4),...f.slice(0,5)]);
    render(a);say(t("Хто без пари?","Which has no pair?"));hit=i=>finish(a[i]===f[4]);
  });
  add("Повтор","Double",()=>{
    const a=fruit();a[rand(8)]=a[8];const b=shuffle(a);
    collect(b,seq().filter(i=>b[i]===a[8]),t("Вибери пару","Pick both duplicates"));
  });
  add("Більшість","Majority",()=>{
    const [x,y,z]=fruit(),a=shuffle([x,x,x,x,y,y,y,z,z]);
    say(t("Чого найбільше?","Which is most common?"));render(a);hit=i=>finish(a[i]===x);
  });
  add("Візерунок","Pattern",()=>{
    const a=fruit(),[x,y,z]=a;
    say(x+y+z+z+y+" ?");render(shuffle(a));hit=i=>finish(values[i]===x);
  });
  add("Дзеркало","Mirror",()=>{
    const a=shuffle(stars),n=choose([0,2,3,5,6,8]),j=n%3===0?n+2:n-2;
    say(t("Дзеркально по горизонталі","Reflect left to right"));render(a,[n]);hit=i=>finish(i===j);
  });
  add("Поворот","Rotate",()=>{
    const n=choose([0,1,2,3,5,6,7,8]),j=n%3*3+2-Math.floor(n/3);
    say(t("Поверни на 90° вправо","Rotate 90° clockwise"));render(stars,[n]);hit=i=>finish(i===j);
  });
  add("Порядок","Next number",()=>{
    const d=rand(5)+2,x=rand(9)+1,n=x+3*d;
    say([x,x+d,x+2*d,"?"].join(" · "));render(shuffle(seq().map(i=>n-4+i)));hit=i=>finish(values[i]===n);
  });
  add("Розподіл","Groups",()=>{
    const baskets=[["🍇","🥝","🍎"],["🐶","🐭","🐱"],["🚲","🚀","🚕"]],n=rand(3),a=shuffle(baskets.flat());
    collect(a,seq().filter(i=>baskets[n].includes(a[i])),t(["Фрукти","Тварини","Транспорт"],["Fruit","Animals","Vehicles"])[n]);
  });
  add("Код","Code",()=>{
    const code=shuffle(seq()).slice(0,3),tiles=seq().map(i=>i+1);let tries=0,picks=[];
    say(t("Вгадай 3 різні цифри","Guess 3 different digits"));render(tiles);
    hit=i=>{picks.push(i);render(tiles,picks,picks);if(picks.length<3)return;
      const exact=picks.filter((n,k)=>code[k]===n).length,any=picks.filter(n=>code.includes(n)).length;
      if(exact===3||++tries===12)return finish(exact===3,code.map(n=>n+1).join(""));
      say(picks.map(n=>n+1).join("")+" · "+exact+" ✓ "+(any-exact)+" ↔ "+tries+"/12");picks=[];render(tiles);
    };
  });

  add("Три в ряд","Three in a row",()=>{
    const a=seq().map(()=>"·");say(t("Збери ряд хрестиків","Line up three crosses"));render(a);
    hit=i=>{
      a[i]="×";
      const free=seq().filter(n=>a[n]==="·");
      if(win(a,"×")||!free.length){render(a);return finish(win(a,"×"));}
      const completes=x=>free.find(n=>win(a.map((v,j)=>j===n?x:v),x));
      a[completes("○")??completes("×")??choose(free)]="○";
      render(a,[],seq().filter(n=>a[n]!=="·"));
      if(win(a,"○"))finish(false);
    };
  });
  add("Погаси світло","Lights out",()=>{
    const a=seq().map(()=>0);
    function flip(i){for(const k of seq())if(i===k||near(i,k))a[k]^=1;}
    shuffle(seq()).slice(0,3).forEach(flip);
    const show=()=>render(a.map(n=>n?"💡":"·"));
    say(t("Гаси світло. Натискання змінює хрест","Clear the lights. Taps flip a cross"));show();
    hit=i=>{flip(i);show();if(!a.includes(1))finish(true);};
  });
  add("П’ятнашки","Slider",()=>{
    const a=seq().map(i=>i+1);
    function slide(i){const gap=a.indexOf(9);if(near(i,gap))[a[i],a[gap]]=[9,a[i]];}
    for(let j=0;j<16;j++)slide(choose(seq().filter(n=>near(n,a.indexOf(9)))));
    const solved=()=>a.every((x,i)=>x===i+1);
    if(solved())slide(7);
    const show=()=>render(a.map(n=>n===9?"":n));
    say(t("Пересунь плитки у порядок 1–8","Slide tiles into order 1–8"));show();
    hit=i=>{slide(i);show();if(solved())finish(true);};
  });
  add("Одна лінія","One stroke",()=>{
    const start=choose([0,2,6,8]),path=[start];
    function show(){render(seq().map(i=>i===path.at(-1)?"✦":path.includes(i)?"•":"·"),path,path);}
    say(t("Обійди всі клітинки без повторів ↕ ↔","Visit every tile once ↕ ↔"));show();
    hit=i=>{
      if(!near(i,path.at(-1)))return;
      path.push(i);show();
      if(!seq().some(n=>near(n,i)&&!path.includes(n)))finish(path.length===9);
    };
  });
  add("Хід конем","Knight",()=>{
    const ring=[0,5,6,1,8,3,2,7],start=choose(ring),path=[start];
    say(t("Пройди всі краї конем 2+1","Visit every edge with knight moves"));
    const show=()=>render(seq().map(n=>n===path.at(-1)?"♞":n===4?"×":"·"),path,path.concat(4));show();
    hit=i=>{
      if(![1,7].includes(Math.abs(ring.indexOf(i)-ring.indexOf(path.at(-1)))))return finish(false);
      path.push(i);show();if(path.length===8)finish(true);
    };
  });
  add("Зіркові вежі","Star towers",()=>{
    render(seq().map(()=>"·"));say(t("Три зірки в різних рядах і колонках","Place three stars in separate rows and columns"));
    hit=i=>{
      if(cells.some(k=>k%3===i%3||Math.floor(i/3)===Math.floor(k/3)))return finish(false);
      const next=[...cells,i];render(seq().map(n=>next.includes(n)?"⭐":"·"),next,next);if(next.length===3)finish(true);
    };
  });
  add("Скарб","Treasure",()=>{
    const target=rand(9),a=seq().map(()=>"?"),seen=[];
    render(a);say(t("Знайди скарб за 4 ходи. Цифра — відстань ↕ ↔","4 guesses. Clues show distance ↕ ↔"));
    hit=i=>{
      seen.push(i);a[i]=i===target?"💎":Math.abs(target%3-i%3)+Math.abs(Math.floor(target/3)-Math.floor(i/3));
      render(a,seen,seen);
      if(target===i||seen.length===4){a[target]="💎";render(a);finish(target===i);}
    };
  });
  add("Шлях додому","Way home",()=>{
    const paths=[[0,1,4,3,6,7,8],[0,3,4,1,2,5,8],[0,3,6,7,4,5,8]],p=choose(paths);
    const a=seq().map(n=>p.includes(n)?"·":"🌲");
    let at=0; a[0]="🐾";a[p[3]]="🔑";a[8]="🏠";render(a,[0]);
    say(t("Забери ключ і йди додому ↕ ↔","Get the key, then go home ↕ ↔"));
    hit=i=>{
      if(!near(i,at)||a[i]==="🌲")return;
      if(i===8&&a.includes("🔑"))return;
      a[at]="·";a[i]="🐾";at=i;render(a,[at]);if(i===8)finish(true);
    };
  });
  add("Приплив","Tide",()=>{
    const a=seq().map(()=>rand(3)),inks=["🌊","🌸","🌿"];a[8]=(a[0]+1)%3;
    let steps=0;
    const show=()=>{render(a.map(n=>inks[n]),[0]);say(t("Залий усе зліва вгорі. Обери колір ","Flood from top left. Pick a color ")+(6-steps));};
    show();hit=i=>{
      const from=a[0],to=a[i];if(from===to)return;
      const visit=k=>{a[k]=to;for(const n of seq())if(near(k,n)&&a[n]===from)visit(n);};
      visit(0);steps++;show();
      if(a.every(v=>v===to)||steps===6)finish(a.every(v=>v===to));
    };
  });
  add("Останній камінь","Last stone",()=>{
    let count=7;
    const show=()=>render(seq().map(i=>i<2?"−"+(i+1):i-2<count?"🪨":"·"),[],seq().slice(2));
    const prompt=()=>say(t("Візьми 1 або 2. Виграє останній. Залишилось ","Take 1 or 2. Take the last to win. Left ")+count);
    show();prompt();hit=i=>{
      if(i+1>count)return;
      count-=i+1;if(!count){show();return finish(true);}
      count-=Math.min(count,choose([1,2]));show();prompt();if(!count)finish(false);
    };
  });

  // Each attention game has a different target rule. All use buttons, not a canvas.
  add("Зелений сигнал","Green light",()=>{
    say(t("Тисни тільки на зелене","Wait for green"));render(seq().map(()=>"🔴"));let open=false;
    hit=()=>finish(open);
    delay(800+rand(2200),()=>{open=true;render(seq().map(()=>"🟢"));delay(1200,()=>finish(false));});
  });
  add("Кріт","Burrow",()=>{
    let n=rand(9),count=0;
    function show(){say(t("Спіймай крота ","Tap the mole ")+count+"/6");render(seq().map(i=>i===n?"🐹":"·"));}
    show();delay(9000,()=>finish(false));
    hit=i=>{if(i!==n)return finish(false);if(++count===6)return finish(true);n=(n+rand(8)+1)%9;show();};
  });
  add("Влучний момент","Center shot",()=>{
    const path=[0,4,8,7,4,1,2,4,6,3,4,5];let j=0,k=0;
    say(t("Тисни на зірку в центрі тричі","Tap the star in the center three times"));
    const step=()=>{render(seq().map(i=>i===path[j%12]?"⭐":"·"));j++;delay(motion.matches?1100:480,step);};
    step();let last=-1;
    hit=i=>{if(i!==4||values[i]!=="⭐")return finish(false);if(last!==j&&++k===3)return finish(true);last=j;say(k+"/3");};
  });
  add("Дощ","Raindrops",()=>{
    let n=0;
    function show(){
      const b=shuffle(["💧","💧","💧",...Array(6).fill("☁️")]);render(b);
      say(t("Збери краплі за 10 секунд ","Catch drops in 10 seconds ")+n+"/9");
    }
    show();delay(10000,()=>finish(false));hit=i=>{
      if(values[i]!=="💧")return finish(false);
      if(++n===9)return finish(true);if(n%3===0)return show();
      values[i]="·";const c=[...cells,i];render(values,c,c);
    };
  });
  add("Світлячок","Firefly",()=>{
    let start=performance.now();say(t("Натисни рівно через 3 секунди","Tap 3 seconds after the start"));
    render(seq().map(()=>"✦"));hit=()=>{const sec=(performance.now()-start)/1000;finish(Math.abs(sec-3)<.45,sec.toFixed(2)+" s");};
  });
  add("Чіткий ритм","Three taps",()=>{
    let last;let elapsed;render(stars);say(t("Три натиски з однаковою паузою","Three evenly spaced taps"));
    hit=()=>{
      const now=performance.now();
      if(last==null)say("1/3");
      else if(!elapsed){elapsed=now-last;say("2/3");}
      else return finish(elapsed>200&&Math.abs(now-last-elapsed)<140);
      last=now;
    };
  });
  add("Полювання","Hunt",()=>{
    let n=0;const go=()=>{
      const a=fruit(),x=choose(a);render(a);say(t("Знайди ","Find ")+x+" · "+n+"/5");
      hit=i=>{if(a[i]!==x)return finish(false);if(++n===5)finish(true);else go();};
    };go();delay(12000,()=>finish(false));
  });
  add("Стрілки","Arrows",()=>{
    const keys=[1,3,5,7],a=["","↑","","←","·","→","","↓",""];let n=0;
    const show=()=>{const k=choose(keys);say(t("Протилежний напрямок ","Opposite direction ")+a[k]+" "+n+"/6");
      hit=i=>{if(i!==8-k)return finish(false);if(++n===6)finish(true);else show();};};
    render(a,[],[0,2,4,6,8]);show();delay(14000,()=>finish(false));
  });
  add("Ланцюг","Chain",()=>{
    const a=shuffle(seq().map(i=>i+1)),start=rand(9)+1;
    ordered(a,seq().map(i=>a.indexOf((start-1+i)%9+1)),seq().map(i=>(start-1+i)%9+1).join(" ")+" · 12 s");
    delay(12000,()=>finish(false));
  });
  add("Вразливе місце","Weak link",()=>{
    let n=0;
    const turn=()=>{
      const a=shuffle(seq(40)).slice(0,9);render(a);say((n%2?"MAX":"MIN")+" · "+n+"/6");
      hit=i=>{if(a[i]!== (n%2?Math.max(...a):Math.min(...a)))return finish(false);if(++n===6)finish(true);else turn();};
    };turn();delay(13000,()=>finish(false));
  });
  add("Естафета","Relay",()=>{
    let n=0;const path=[0,2,8,6,0,2,8,6];
    say(t("Вісім кроків від лівого верхнього кута за годинником","Eight clockwise corner taps from top left"));
    render(seq().map(i=>path.includes(i)?"✦":"·"));hit=i=>{
      if(i!==path[n])return finish(false);render(values,[i]);if(++n===path.length)finish(true);
    };delay(6000,()=>finish(false));
  });

  function play() {
    cancel();playing=true;board.hidden=false;
    draw(pet,"wave",hero(),true);again.textContent=t("Заново","Restart");
    all[+game.value].start();
  }
  function reset() {
    cancel();board.hidden=true;again.textContent=t("Грати","Play");
    draw(pet,"hey",hero(),true);
    say(t("Локальна гра з героєм","Local game with your hero"));
  }
  function pick(){
    const pos=+cat.value;
    game.replaceChildren();
    all.forEach(({name},i)=>{if(Math.min(4,Math.floor(i/10))===pos)game.add(new Option(name,i));});
    reset();
  }
  cat.onchange=pick;game.onchange=reset;
  root.append(cat,game,top,board,again);
  pick();
  return {cancel,count:all.length};
};
