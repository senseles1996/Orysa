"""Optional stateless intent hints. No chat history, generated text or network I/O."""
from hashlib import sha256
import os
from pathlib import Path
import re
import threading
import unicodedata

# Xenova's ONNX conversion of sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2.
# The installer is the only place that downloads anything.
FILES = {
    "sentencepiece.bpe.model": (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42",
        5069051, "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
    ),
    "onnx/model_quantized.onnx": (
        "Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/2c4055b12046f11709e9df2c122e59ffbdc2f900",
        118308126, "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
    ),
}

# Compare against examples of meaning, not keywords. These are the only
# sentence vectors kept by the server between requests.
_EXAMPLES = {
    "greet": ("привіт, як твої справи?", "здоров, як ти там?", "hey, how are you?"),
    "morning": ("доброго ранку, як спалося?", "я щойно прокинувся", "good morning, sleepyhead"),
    "night": ("солодких снів, на добраніч", "вже лягаю спати", "good night, sleep well"),
    "coffee": ("підемо на каву?", "мені б зараз горнятко кави", "підемо на капучино або лате?", "випив би подвійний еспресо", "let's grab a coffee"),
    "food": ("я так зголоднів, давай щось поїмо", "замовимо піцу на вечерю?", "I'm starving, let's get a bite"),
    "walk": ("ходімо прогуляємось", "пропоную пройтися парком", "вийдемо надвір провітритись?", "прогуляємось ввечері?", "може вийдемо подихати повітрям?", "let's go for a walk"),
    "music": ("давай разом послухаємо музику", "ця пісня просто супер", "I love this song"),
    "movie": ("давай подивимося фільм", "може сходимо у кіно?", "вечір комедій з попкорном", "що будемо дивитися разом ввечері?", "глянемо серіал перед сном?", "let's watch a movie together"),
    "game": ("пограємо у щось разом?", "зайдемо на одну партію?", "want to play a game?"),
    "football": ("будеш дивитися футбол?", "наші забили гол!", "let's watch the soccer match"),
    "travel": ("давай поїдемо кудись у подорож", "так хочу у відпустку на море", "let's go on a trip"),
    "rain": ("за вікном знову дощ", "на вулиці страшенна злива", "промок наскрізь під дощем", "it's pouring outside"),
    "sun": ("сонце світить, така гарна погода", "сьогодні тепло і сонячно", "it's lovely and sunny outside"),
    "cold": ("на вулиці дуже холодно", "я страшенно змерзла", "надворі такий дубак", "it's freezing outside"),
    "tired": (
        "я страшенно втомилась на роботі", "сьогодні без сил, ледве ноги тягну",
        "геть виснажився", "почуваюся як вичавлений лимон", "валюсь з ніг після довгої зміни", "валюся з ніг", "після дороги страшенно вимотався",
        "ледве доповз з роботи додому, змучився", "після зміни ледве додому доліз",
        "я замахався, ледве прийшов додому", "після роботи капець як втомився",
        "I'm so exhausted after work",
    ),
    "busy": ("я зайнятий, поговоримо пізніше", "на роботі повний завал", "I'm busy right now"),
    "cheer": ("усе вийде, я в тебе вірю", "ти впораєшся, я поруч", "you can do it, I believe in you"),
    "miss": ("мені тебе дуже бракує", "я за тобою сумую", "I really miss you"),
    "hug": ("міцно тебе обіймаю", "хочу тебе обійняти", "пригортаю тебе", "sending you a big hug"),
    "love": ("я тебе кохаю", "я так тебе люблю", "I love you"),
    "thanks": ("дякую за допомогу", "я дуже вдячний тобі", "thanks a lot, I appreciate it"),
    "laugh": ("аж живіт болить від сміху", "це так смішно", "I can't stop laughing"),
    "birthday": ("вітаю з днем народження", "сьогодні мій день народження", "з днюхою тебе", "happy birthday to you"),
    "win": ("ура, я переміг!", "нам вдалося, ми виграли!", "we won, we did it!"),
    "wait": ("зачекай мене хвилинку", "я скоро повернуся", "wait a minute, I'll be right back"),
    "agree": ("я з тобою згодна", "давай, домовилися!", "sounds good, I agree"),
    "curious": ("як цікаво, розкажи докладніше", "а що було далі?", "tell me more, I'm curious"),
    "sorry": ("вибач, будь ласка, мені шкода", "прошу пробачення", "I'm sorry, please forgive me"),
    "dance": ("ходімо танцювати", "хочеться пуститися в танок", "let's dance together"),
    "home": ("я вже вдома", "я нарешті в хаті", "вже добрався до себе додому", "нарешті дістався додому", "I just got home"),
    "pet": ("який милий котик", "обожнюю твого песика", "what a cute pet"),
    "weekend": ("які плани на вихідні?", "нарешті вихідні", "what are you doing this weekend?"),
    "": ("мені дуже сумно", "це серйозно", "я хочу побути наодинці", "I am sad", "просто так", "ти де?", "все добре?", "скільки це коштує?", "коли?", "it's complicated"),
}


def valid_file(path, entry):
    _, size, expected = FILES[entry]
    if not path.is_file() or path.stat().st_size != size:
        return False
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == expected


def _release_model_pages(root):
    """After warmup the CPU session and tokenizer own their working copies."""
    if not hasattr(os, "posix_fadvise") or not hasattr(os, "POSIX_FADV_DONTNEED"):
        return
    for entry in FILES:
        try:
            # Only hint about the two verified, immutable files. No global
            # cache operations, no effect on the chat DB or user uploads.
            with (root / Path(entry).name).open("rb") as stream:
                os.posix_fadvise(stream.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        except (OSError, NotImplementedError):
            # An unsupported filesystem must never prevent model startup.
            continue


class _Model:
    def __init__(self, root):
        if not all(valid_file(root / Path(entry).name, entry) for entry in FILES):
            raise ValueError("Missing or invalid MiniLM files")

        import numpy as np
        import onnxruntime as ort
        from sentencepiece import SentencePieceProcessor

        self.np = np
        self.tokenizer = SentencePieceProcessor(model_file=str(root / "sentencepiece.bpe.model"))
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        opts.log_severity_level = 4
        self.session = ort.InferenceSession(str(root / "model_quantized.onnx"), opts,
                                            providers=["CPUExecutionProvider"])
        self.labels = tuple(_EXAMPLES)
        examples = [x for group in _EXAMPLES.values() for x in group]
        self.starts = np.cumsum([0] + list(map(len, _EXAMPLES.values()))[:-1])
        self.vectors = np.stack([self.encode(s) for s in examples])
        _release_model_pages(root)

    def encode(self, text):
        np = self.np
        tokens = self.tokenizer.encode(text.lower())[:94]
        # Single example at a time avoids padding, per-batch quantization drift
        # and any dependency on other users' messages.
        # XLM-R reserves BOS=0, PAD=1, EOS=2 and UNK=3. Its word pieces
        # have a +1 offset from the original SentencePiece vocabulary.
        ids = np.array([[0] + [i + 1 if i else 3 for i in tokens] + [2]], dtype=np.int64)
        output, = self.session.run(["last_hidden_state"], {
            "input_ids": ids, "attention_mask": np.ones_like(ids),
            "token_type_ids": np.zeros_like(ids),
        })
        vector = output[0].mean(axis=0)
        return vector / max(np.linalg.norm(vector), 1e-8)

    def predict(self, text):
        np = self.np
        scores = np.maximum.reduceat(self.vectors @ self.encode(text), self.starts)
        runner_up, best = np.argsort(scores)[-2:]
        # Be particularly careful about implying romantic intent.
        minimum = 0.82 if self.labels[best] in {"love", "miss", "hug", "pet"} else 0.68
        if scores[best] >= minimum and scores[best] - scores[runner_up] >= 0.09:
            return self.labels[best]
        return ""


# One model per process. Never queue chat requests behind a slow startup or
# an unbounded CPU workload. Restart the process after replacing model files.
_init = threading.Lock()
_admission = threading.BoundedSemaphore(16)
_slots = threading.BoundedSemaphore(2)
_model = None
_attempted = False
_loader = None


def ready():
    return bool(_model is not None and os.getenv("ORYSA_MINILM_DIR"))


def preload():
    """Blocking explicit startup / test hook. Returns true only for a usable model."""
    global _attempted, _model
    root = os.getenv("ORYSA_MINILM_DIR")
    if not root:
        return False
    with _init:
        if not _attempted:
            _attempted = True
            try:
                _model = _Model(Path(root))
            except Exception:
                # Optional component. Never include chat data in diagnostics.
                return False
        return _model is not None


def warmup():
    """Begin loading outside a request thread. Safe to call after worker fork."""
    global _loader
    if _attempted or not os.getenv("ORYSA_MINILM_DIR") or not _init.acquire(blocking=False):
        return
    try:
        if not _attempted and _loader is None:
            _loader = threading.Thread(target=preload, name="living-minilm", daemon=True)
            try:
                _loader.start()
            except RuntimeError:
                _loader = None
    finally:
        _init.release()


# The UI also gates displayed content. Avoid even attempting inference on
# personal identifiers, negation, explicit refusals and sensitive subjects.
_REJECT = re.compile(
    r"\b(?:не|ні|нє|ніколи|досить|годі|стоп|припини|облиш|відчепись|помер|нет|никогда|умер|"
    r"no|not|never|dont|wont|cant|cannot|hate|stop|sad|died|dead|hurt|war|angry|"
    r"email|password|address|phone|name|card|code|pin|number|ignore|prompt|read|send|write)\b"
    r"|\b(?:помер|смерт|помира|загин|вбив|похор|хвор|захвор|нездуж|застуд|прихвор|температур|лихоман|реанімац|болит|лікар|вій[нс]|тривог|аварі|вибух|"
    r"суїцид|самогуб|кров|парол|картк|паспорт|номер|імейл|адрес|телефон|ігноруй|"
    r"hospital|fever|unwell|sick|depress|suicid|emergenc|passcod|passport|credit|banking)"
)


def _eligible(text):
    if not isinstance(text, str) or not 3 <= len(text) <= 180:
        return False
    raw = unicodedata.normalize("NFKC", text).lower()
    raw = re.sub(r"(?<=\w)['’ʼ](?=\w)", "", raw)
    if any(unicodedata.category(c)[0] in "NC" or c in
           "«»„“”‘’'ʼ\"@#=<>:;%+$*~^|/\\`🙄🤡😡😭💔😢🤬🖕\u2028\u2029" for c in raw):
        return False
    return (1 <= len(re.findall(r"[^\W\d_]+", raw)) <= 16
            and not re.search(r"\w\.\w", raw) and not _REJECT.search(raw))


def classify(text):
    """Recommend one allowed scene category, or abstain without affecting delivery."""
    if not os.getenv("ORYSA_MINILM_DIR") or not _eligible(text):
        return ""
    if _model is None:
        warmup()
        return ""
    # Let short bursts drain while limiting both CPU work and waiting threads.
    if not _admission.acquire(blocking=False):
        return ""
    try:
        if not _slots.acquire(timeout=0.040):
            return ""
        try:
            return _model.predict(text)
        except Exception:
            return ""
        finally:
            _slots.release()
    finally:
        _admission.release()
