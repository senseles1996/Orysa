// This standalone page deliberately loads no global draft, sharing or analytics scripts.
(async () => {
  "use strict";
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const main = document.querySelector("main");
  const uid = Number(main.dataset.viewer), peer = Number(main.dataset.peer);
  const endpoint = location.pathname.replace(/\/$/, "");
  const content = document.getElementById("content"), hint = document.getElementById("hint");
  const finish = document.getElementById("finish"), form = document.getElementById("send");
  const input = form.querySelector("textarea"), send = form.querySelector("button");
  const text = new TextEncoder();
  const encode = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes)));
  const decode = value => Uint8Array.from(atob(value), ch => ch.charCodeAt(0));
  const node = (tag, label, cls="") => {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = label;
    return el;
  };
  const action = (label, cls, fn) => {
    const button = node("button",label,cls);
    button.type = "button";
    button.onclick = fn;
    return button;
  };
  function card(title,body,...parts) {
    const box = node("div","","welcome");
    box.append(node("div","◇","symbol"),node("h1",title),node("p",body),...parts);
    content.replaceChildren(box);
  }
  if (!isSecureContext || !crypto.subtle || !window.indexedDB) {
    card(t("Потрібне захищене з’єднання","Secure connection required"),
         t("Використайте HTTPS і дозвольте зберігання ключів у браузері.","Use HTTPS and enable browser storage for keys."));
    return;
  }

  // Each invitation gets a fresh device key. Only the public half can be exported.
  const database = new Promise((resolve,reject) => {
    const request = indexedDB.open("orysa-device-chats",1);
    request.onupgradeneeded = () => request.result.createObjectStore("sessions");
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
  async function device(pub, value) {
    const db = await database;
    const id = [uid,peer,pub];
    return new Promise((resolve,reject) => {
      const tx = db.transaction("sessions", value === undefined ? "readonly" : "readwrite");
      const store = tx.objectStore("sessions");
      const req = value === undefined ? store.get(id) : value === null ? store.delete(id) : store.put(value,id);
      tx.oncomplete = () => resolve(req.result);
      tx.onabort = () => reject(tx.error);
    });
  }

  const ec = {name:"ECDH",namedCurve:"P-256"};
  async function derive(r, local) {
    const partner = r.first_id === uid ? r.second_key : r.first_key;
    const pub = await crypto.subtle.importKey("raw",decode(partner),ec,false,[]);
    const bits = await crypto.subtle.deriveBits({name:"ECDH",public:pub},local.privateKey,256);
    const material = await crypto.subtle.importKey("raw",bits,"HKDF",false,["deriveKey"]);
    new Uint8Array(bits).fill(0);
    const context = JSON.stringify(["Orysa device chat v1",r.id,r.first_id,r.first_key,r.second_id,r.second_key]);
    const digest = await crypto.subtle.digest("SHA-256",text.encode(context));
    const fingerprint = Array.from(new Uint8Array(digest), b=>b.toString(16).padStart(2,"0")).join("");
    const keys = new Map();
    for (const sender of [uid,peer]) {
      // A different AES key is used for each direction of this session.
      const key = await crypto.subtle.deriveKey({name:"HKDF",hash:"SHA-256",salt:digest,
        info:text.encode("sender:"+sender)},material,{name:"AES-GCM",length:256},false,["encrypt","decrypt"]);
      keys.set(sender,key);
    }
    return {fingerprint,keys};
  }
  function parameters(room,sender,nonce) {
    return {name:"AES-GCM",iv:decode(nonce),tagLength:128,
            additionalData:text.encode(JSON.stringify(["orysa-v1",room,sender]))};
  }

  let room = null, pub = null, current = null, busy = false, before = 0, last = "";
  let pending = null, version = 0, queued = null, through = 0, sending = false;
  const errorText = t("Не вдалося оновити чат. Перевірте з’єднання та повторіть.","Could not refresh. Check your connection and try again.");
  function clear() {
    current = null;
    through = 0;
    queued = null;
    last = "";
    pending = null;
    input.value = "";
    form.hidden = finish.hidden = true;
    content.replaceChildren();
  }
  async function api(data) {
    const response = await fetch(endpoint + (data ? "" : "/state" + (before ? "?before="+before : "")),{
      method:data ? "POST" : "GET",redirect:"error",cache:"no-store",credentials:"same-origin",
      headers:{Accept:"application/json","Content-Type":"application/json",
        "X-CSRF-Token":document.querySelector('meta[name="csrf-token"]').content},
      body:data ? JSON.stringify(data) : undefined,signal:AbortSignal.timeout(12000)
    });
    if (response.status === 423) {
      document.body.hidden = true;
      location.reload();
    }
    if ([401,403,404,423].includes(response.status)) {
      clear();
      throw new Error("session");
    }
    if (!response.ok) throw new Error("request");
    const state = await response.json();
    if (!data && (state.viewer !== uid || state.peer !== peer)) {
      clear();
      throw new Error("session");
    }
    return state;
  }
  function sessionId() {
    return room && JSON.stringify([room.id, room.first_key, room.second_key]);
  }
  async function run(job) {
    if (busy) {
      // A background refresh must never swallow an explicit action. Bind the
      // queued action to this exact session, including the displayed key pair.
      if (job && !queued) queued = {job, room:sessionId(), epoch:version};
      return;
    }
    busy = true;
    const epoch = version;
    hint.textContent = "";
    try {
      if (job) await job();
      if (epoch === version) {
        const state = await api();
        await render(state, epoch);
        if (epoch === version && room && !before && !form.hidden && !document.hidden &&
            through > (state.seen || 0)) {
          await api({action:"read",room:room.id,through});
        }
      }
    } catch (e) {
      hint.textContent = e.message === "session" ? t("Немає доступу до чату.","Chat access unavailable.") : errorText;
    } finally {
      busy = false;
      const next = queued;
      queued = null;
      if (next && next.epoch === version && next.room === sessionId()) run(next.job);
    }
  }
  async function join() {
    const pair = await crypto.subtle.generateKey(ec,false,["deriveBits"]);
    const publicKey = encode(await crypto.subtle.exportKey("raw",pair.publicKey));
    await device(publicKey,{privateKey:pair.privateKey});
    await api({action:"join",public:publicKey,room:room?.id ?? null});
  }
  finish.textContent = t("Завершити","End");
  finish.onclick = () => {
    if (!room || !confirm(t("Видалити цю розмову для обох учасників?","Delete this conversation for both participants?"))) return;
    run(async () => {
      await api({action:"close",room:room.id});
      clear();
      if (pub) await device(pub,null);
      before = 0;
    });
  };
  async function render(state, epoch) {
    if (epoch !== version) return;
    const next = state.room;
    const signature = JSON.stringify([next,before,state.messages]);
    if (signature === last) return;
    if (room?.id !== next?.id || room?.first_key !== next?.first_key || room?.second_key !== next?.second_key) {
      clear();
      if (pub && room?.id !== next?.id) await device(pub,null);
      before = 0;
    }
    room = next;
    finish.hidden = !room;
    pub = room ? (room.first_id === uid ? room.first_key : room.second_key) : null;
    if (!pub) {
      const label = room ? t("Прийняти запрошення","Accept invitation") : t("Запросити до чату","Invite to chat");
      card(t("Секретний чат","Secret chat"),
           t("Ключ залишиться в цьому браузері. Після очищення його даних прочитати розмову буде неможливо.",
             "Your key stays in this browser. Clearing browser data makes this conversation unreadable."),
           node("p",t("Лише текст. Сервер бачить учасників, час та розмір повідомлень. Експериментальний режим.",
                      "Text only. The server sees participants, time and message sizes. Experimental mode.")),
           action(label,"primary join",()=>run(join)));
    } else {
      const local = await device(pub);
      if (epoch !== version) return;
      if (!local) {
        card(t("Ключ на іншому пристрої","Key on another device"),
             t("Відкрийте браузер, у якому почали чат. Тут немає ключа для читання.",
               "Return to the browser where you started this chat. This one has no decryption key."));
      } else if (!room.first_key || !room.second_key) {
        card(t("Запрошення надіслано","Invitation sent"),
             t("Співрозмовник може прийняти його у вкладці «Чати».","Your contact can accept it from Chats."));
      } else {
        current ??= await derive(room,local);
        if (epoch !== version) return;
        if (local.verified !== current.fingerprint) {
          const code = current.fingerprint.slice(0,32).toUpperCase().match(/.{4}/g).join(" ");
          card(t("Звірте код безпеки","Compare security code"),
               t("Звірте всі групи цифр і літер особисто або під час довіреного дзвінка. Якщо код різний, завершіть чат.",
                 "Compare all groups in person or on a trusted call. End this chat if the codes differ."),
               node("code",code,"fingerprint"),
               action(t("Код збігається","Codes match"),"primary verify",()=>run(async ()=>{
                 await device(pub,{...local,verified:current.fingerprint});
                 last = "";
               })));
        } else {
          const list = document.createDocumentFragment();
          if (state.more) list.append(action(t("Раніші повідомлення","Earlier messages"),"history",()=>run(()=>{before=state.messages[0].id;})));
          list.append(node("small",t("Код звірено · Наскрізне шифрування","Code verified · End-to-end encrypted"),"verified"));
          let received = 0, valid = true;
          for (const item of state.messages) {
            const row = node("article","",item.sender_id === uid ? "mine" : "");
            try {
              const raw = await crypto.subtle.decrypt(parameters(room.id,item.sender_id,item.nonce),
                current.keys.get(item.sender_id),decode(item.packet));
              row.textContent = new TextDecoder().decode(raw);
              if (valid && item.sender_id === peer) received = item.id;
            } catch {
              row.textContent = t("Не вдалося підтвердити повідомлення","Unable to authenticate message");
              if (item.sender_id === peer && item.id > state.seen) valid = false;
              row.classList.add("invalid");
            }
            const date = new Date(item.created_at);
            row.append(node("time",date.toLocaleTimeString(uk?"uk-UA":"en",{hour:"2-digit",minute:"2-digit"})));
            list.append(row);
          }
          if (before) list.append(action(t("До останніх","Latest"),"history",()=>run(()=>{before=0;})));
          if (epoch !== version) return;
          const bottom = content.scrollHeight - content.clientHeight - content.scrollTop < 80;
          content.replaceChildren(list);
          form.hidden = !!before;
          through = received;
          if (bottom && !before) content.scrollTop = content.scrollHeight;
        }
      }
    }
    last = signature;
  }
  input.placeholder = t("Зашифроване повідомлення","Encrypted message");
  input.setAttribute("aria-label", input.placeholder);
  send.setAttribute("aria-label",t("Надіслати","Send"));
  input.onkeydown = e => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      form.requestSubmit();
    }
  };
  form.onsubmit = event => {
    event.preventDefault();
    const body = input.value.trim();
    if (!body || !room || !current || form.hidden || sending || queued) return;
    run(async ()=>{
      if (form.hidden || !room || !current) return;
      sending = true;
      try {
        await sendText(body);
      } finally {
        sending = false;
      }
    });
  };
  async function sendText(body) {
    if (pending?.body !== body) {
      const nonce = encode(crypto.getRandomValues(new Uint8Array(12)));
      const encrypted = await crypto.subtle.encrypt(parameters(room.id,uid,nonce),current.keys.get(uid),text.encode(body));
      pending = {body,request:{action:"send",room:room.id,nonce,packet:encode(encrypted)}};
    }
    await api(pending.request);
    if (input.value.trim() === body) input.value = "";
    pending = null;
  }
  addEventListener("pagehide",()=>{version++;clear();});
  addEventListener("online",()=>run());
  addEventListener("pageshow",e=>{if (e.persisted) location.reload();});
  document.addEventListener("visibilitychange",()=>{ if (!document.hidden) run(); });
  await run();
  setInterval(()=>{if (!document.hidden) run();},3500);
})();
