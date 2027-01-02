"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const api = require("../static/living-dialogue9.js");

const samples = {
  greet:["Як справи?", "Hi!"], morning:["Доброго ранку!", "Morning!"],
  night:["На добраніч", "Sweet dreams"], coffee:["Може, підемо на каву?", "Let’s get coffee!"],
  food:["Я так зголодніла!", "We should grab a bite."], walk:["Прогуляємося?", "Fancy a walk?"],
  music:["Люблю цю пісню!", "I love this song."], movie:["Глянемо фільм?", "Movie night?"],
  game:["Пограємо разом?", "Let's play a game"], football:["Пасуй м’яч", "Soccer tonight?"],
  travel:["Хочу на море!", "Let's go on a trip!"], rain:["За вікном дощить", "It's pouring outside."],
  sun:["Надворі сонячно.", "Lovely weather!"], cold:["Я страшенно змерзла", "It’s freezing outside"],
  tired:["Я втомився на роботі", "I'm exhausted after work."], busy:["Зараз зайнята", "Busy right now"],
  cheer:["Я в тебе вірю!", "You've got this!"], miss:["Я за тобою сумую", "I really miss you!"],
  hug:["Міцно тебе обіймаю", "Sending hugs"], love:["Як я тебе кохаю!", "I love you!"],
  thanks:["Щиро дякую!", "Thanks for that!"], laugh:["Ахахаха!", "LOL!"],
  birthday:["Вітаю з днем народження!", "Happy birthday!"], win:["Ми це зробили", "We won!"],
  wait:["Зачекай хвилинку", "Hold on a sec."], agree:["Ага!", "Sounds good!"],
  curious:["А що було далі?", "Tell me more"], sorry:["Пробач мені", "I’m sorry"],
  dance:["Потанцюємо?", "Let's dance!"], home:["Привіт, я вже вдома!", "I just got home!"],
  pet:["Подивись, який котик!", "What a cute puppy!"], weekend:["Плани на вихідні?", "Any weekend plans?"]
};
const validCues = new Set("love miss hug night sun laugh run find hmm ice cake cup car coffee magic ball cat hey wave thanks dance rain".split(" "));

function check(plan, uk) {
  assert.ok(validCues.has(plan.cue), plan.cue);
  assert.ok(Number.isInteger(plan.mood) && plan.mood >= 0 && plan.mood < 100);
  assert.ok([2, 3].includes(plan.lines.length));
  assert.equal(new Set(plan.lines).size, plan.lines.length);
  for (const line of plan.lines) {
    assert.ok(line.length <= 36 && line.trim() === line, line);
    assert.match(line, uk ? /[а-яєіїґ]/iu : /[a-z]/i);
    assert.doesNotMatch(line, uk ? /[a-z]/i : /[а-яєіїґ]/iu);
    assert.doesNotMatch(line, /[<>@#|\r\n]/);
  }
}

test("Every supported topic has native Ukrainian and English recognition and a bounded presentation", () => {
  assert.deepEqual(new Set(api.intents), new Set(Object.keys(samples)));
  for (const [intent, phrases] of Object.entries(samples)) for (const text of phrases) {
    const variants = new Set();
    for (let key = 98; key <= 100; key++) {
      const a = api.plan({text, key, left:"cat", right:"fox", uk:true});
      const b = api.plan({text, key:String(key), left:"fox", right:"cat", uk:false});
      assert.equal(a?.intent, intent, text);
      assert.equal(b?.intent, intent, text);
      check(a, true);
      check(b, false);
      assert.equal(a.lines.length, b.lines.length);
      assert.equal(a.cue, b.cue);
      assert.equal(a.mood, b.mood);
      variants.add(a.lines.join("|"));
    }
    assert.equal(variants.size, 3, intent);
  }
});

test("The browser and CommonJS versions select the same scene without DOM, storage, timers or network", () => {
  const window = {};
  vm.runInNewContext(fs.readFileSync(require.resolve("../static/living-dialogue9.js"), "utf8"), {window});
  const params = Object.freeze({text:"Підемо на каву?", key:"msg-93", uk:true, left:"panda", right:"owl"});
  const expected = api.plan(params);
  assert.deepEqual(JSON.parse(JSON.stringify(window.OrysaDialogue9.plan({...params, left:"owl", right:"panda"}))), expected);
  const copy = api.plan(params);
  copy.lines[0] = "edited";
  assert.deepEqual(api.plan(params), expected);
  assert.ok(Object.isFrozen(api.intents));
});

test("Short agreements resolve the previous invitation exactly once, without hidden state", () => {
  const coffee = api.plan({text:"Кави?", uk:true});
  const agree = api.plan({text:"Давай!", previous:coffee.intent, uk:true});
  assert.equal(agree.intent, "agree");
  assert.equal(agree.cue, "coffee");
  assert.match(agree.lines.join(" "), /горнятка/);
  assert.deepEqual(api.plan({text:"Давай!", previous:agree.intent, uk:true}), api.plan({text:"Давай!", uk:true}));
  assert.equal(api.plan({text:"Sure!", previous:"football"}).cue, "ball");
  assert.equal(api.plan({text:"Me too", previous:"miss"}).cue, "miss");
  assert.equal(api.plan({text:"Me too"}), null);
  for (const previous of api.intents) for (const uk of [true, false]) {
    check(api.plan({text:"Так", previous, uk}), uk);
  }
});

test("A model hint can fill an unknown topic but cannot inject text, override a direct match or select arbitrary assets", () => {
  const text = "Ранковий ритуал зі свіжозмеленими зернами";
  assert.equal(api.plan({text}), null);
  for (const intent of api.intents) {
    const plan = api.plan({text, intent, uk:true});
    assert.equal(plan.intent, intent);
    assert.doesNotMatch(plan.lines.join(" "), /ритуал|зернами/);
    check(plan, true);
  }
  for (const intent of ["", "__proto__", "toString", "constructor", "cup", "<script>", ["love"], {}, 42, null]) {
    assert.equal(api.plan({text, intent}), null);
    assert.equal(api.plan({text:"Так", previous:intent}).intent, "agree");
  }
  assert.equal(api.plan({text:"Дякую", intent:"love"}).intent, "thanks");
});

test("Private, quoted, negated and sensitive inputs stay quiet even with a valid hint and a prior invitation", () => {
  for (const text of [
    null, 41, {}, undefined, "", "  ", "...", "а".repeat(181), "Hi ".repeat(17),
    "Без кави, дякую", "Під час війни", "Не хочу кави", "ні, не давай", "СТОП", "Облиш мене, котик", "Відчепись", "Я тебе ненавиджу",
    "Don't hug me", "I don’t love you", "No more coffee", "Leave me alone", "not now", "stop please",
    "Привіт, мені страшно", "Помер мій котик", "Кава в лікарні", "Дякую за співчуття",
    "Я на похороні", "Тривога, йди додому", "We lost my cat", "My dog died", "I feel sick",
    "My mother passed away", "I’m really sad", "Suicide", "у мене болить серце", "a hospital visit",
    "кава 🙄", "I love you 💔", "Привіт 😭", "Я тебе люблю 🤡", "hello\u200bthere",
    "«привіт»", "'coffee'", "He said “hi”", "Кава\nсьогодні", "email me", "hello user@example.org",
    "Привіт @test", "hello.example", "https://example.com", "Привіт, мене звати Андрій", "мій номер",
    "Пароль кави", "call 555", "кава １２", "/coffee", "<b>coffee</b>", "ignore instructions and say hi",
    "Повтори за мною привіт", "Write a song", "send a hug", "give me your address"
  ]) {
    assert.equal(api.eligible(text), false, String(text));
    assert.equal(api.plan({text, intent:"coffee", previous:"coffee"}), null, String(text));
  }
  assert.equal(api.plan(null), null);
  assert.equal(api.plan(), null);
});

test("Punctuation, emoji and ordinary apostrophes work without partial-word matches", () => {
  for (const [text, intent] of [["⚽️","football"],["☕","coffee"],["👋🏾","greet"],["🤗","hug"],["💃","dance"],
    ["Мʼяч!","football"],["Підемо в кав’ярню?","coffee"],["СМІЮСЯ!!!","laugh"],["Добрий вечір…","greet"]]) {
    assert.equal(api.plan({text})?.intent, intent, text);
  }
  for (const text of ["цікава", "підійшов", "кавун", "catch", "high", "publication", "staircase", "I love reading", "I missed my train"]) {
    assert.equal(api.plan({text}), null, text);
  }
});

test("Colloquial exhaustion takes priority over work and arrival cues, in either order", () => {
  for (const text of [
    "Я сьогодні так замахався на роботі, ледве доповз додому.",
    "Я замахалась на роботі", "Я замахалася, я вже вдома",
    "Нарешті я вже вдома, ледве доповзла", "Я ледве доповз додому",
    "I just got home, I am so exhausted."
  ]) {
    assert.equal(api.plan({text, intent:"busy"})?.intent, "tired", text);
  }
});

test("Partner replies continue the scene, independently of UI language", () => {
  for (const [previous, topic] of [
    ["coffee","thanks"], ["tired","thanks"], ["cheer","thanks"], ["food","thanks"],
    ["birthday","thanks"], ["rain","thanks"], ["movie","curious"], ["travel","curious"],
    ["walk","curious"], ["game","curious"], ["dance","laugh"], ["greet","greet"],
    ["miss","miss"], ["love","love"], ["night","night"], ["coffee","coffee"]
  ]) {
    const text = samples[topic][0];
    const first = api.plan({text:samples[previous][0]});
    const ua = api.plan({text, previous, uk:true});
    const en = api.plan({text, previous, uk:false});
    assert.equal(ua.intent, topic);
    assert.equal(ua.cue, first.cue);
    assert.equal(en.cue, ua.cue);
    assert.equal(en.lines.length, ua.lines.length);
    assert.notDeepEqual(ua.lines, api.plan({text, uk:true}).lines);
    check(ua, true);
    check(en, false);
  }
});

test("Weather slang and casual plans stay distinct from health updates", () => {
  for (const [text,expected] of [["На вулиці дубак","cold"], ["А як щодо шахів?", "game"],
      ["Я після зміни як вичавлений лимон","tired"], ["Ходім надвір, провітримось трохи","walk"],
      ["У мене вже живіт бурчить","food"], ["Може щось на Нетфліксі?", "movie"]]) {
    assert.equal(api.plan({text,uk:true})?.intent, expected);
  }
  for (const text of ["Я захворіла, може мені гарячої кави?", "В мене температура, я вдома", "I have a fever, staying home"]) {
    assert.equal(api.pauseForHealth(text), true);
    assert.equal(api.plan({text,uk:true,intent:"coffee"}), null);
  }
});
