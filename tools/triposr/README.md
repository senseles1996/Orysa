# TripoSR для речей Orysa

Локальний конвертер одного зображення речі в GLB. Використовуйте лише власні або ліцензовані зображення предметів. Селфі, особи й файли користувачів у цей процес не входять. Модель і залежності не потрапляють у Docker вебзастосунку. Railway показує готовий приклад. Студія працює на комп’ютері з локально встановленою моделлю, без платного API.

## Студія в браузері

Потрібні Python 3.12, компілятор, локальна копія Orysa та ваги моделі (1,68 ГБ). Перевірено на Linux із 16 ГБ оперативної пам’яті без NVIDIA GPU. Виконайте команди підготовки нижче до рядка з `base64` і в тому самому терміналі запустіть

```sh
OMP_NUM_THREADS=4 PYTHONPATH="$work/TripoSR" python tools/triposr/studio.py --weights "$work/weights"
```

1. Відкрийте надруковану адресу `http://127.0.0.1:…` на тому самому комп’ютері. Не публікуйте цей порт у мережі.
2. Виберіть один предмет без людей і підтвердьте права на зображення. Межі — 10 МБ і 16 мегапікселів.
3. Натисніть «Створити 3D». Браузер передає зображення в пам’ять локального процесу. Працює одна генерація за раз. Закриття вкладки не зупиняє обчислення.
4. Порівняйте форму з фото та завантажте GLB. Студія показує кольори вершин із GLB. Відтінки можуть відрізнятися від фото. «Очистити» прибирає зображення й модель із перегляду. Завантажені файли залишаються у вас.
5. Завершіть роботу процесу через Ctrl+C. Повну перевірку з тестовою курткою можна запустити з іншого термінала з Playwright і Chromium командою `python e2e/triposr_studio.py http://127.0.0.1:ПОРТ`, підставивши виданий порт.

У перегляді речі стрілки повертають її на 30°. Коли фокус на кнопках ракурсу, діють клавіші ←, → та Home. Після ручного повороту ракурс зберігається до наступної дії або очищення.

## Відтворення на Linux із Python 3.12 і GCC

Запускайте з кореня репозиторію. Робочий каталог має бути поза репозиторієм. Під час підготовки потрібна мережа. Перевірені [TripoSR](https://github.com/VAST-AI-Research/TripoSR) і [ваги](https://huggingface.co/stabilityai/TripoSR) поширюються за MIT.

```sh
work=$(mktemp -d)
git clone https://github.com/VAST-AI-Research/TripoSR.git "$work/TripoSR"
git -C "$work/TripoSR" checkout 107cefdc244c39106fa830359024f6a2f1c78871
python3.12 -m venv "$work/env"
. "$work/env/bin/activate"
pip install torch==2.6.0+cpu --index-url https://download.pytorch.org/whl/cpu
pip install scikit-build-core pybind11 ninja wheel cmake 'numpy<2' omegaconf==2.3.0 pillow einops transformers==4.46.3 trimesh==5.2.5 imageio 'rembg[cpu]==2.0.61' scikit-image
CC=gcc CXX=g++ CMAKE_BUILD_PARALLEL_LEVEL=2 pip install --no-build-isolation git+https://github.com/tatsy/torchmcubes.git@a9ac95aa329957ba646e7bb057f825f5dfa77f38
mkdir "$work/weights"
for name in config.yaml model.ckpt; do
  curl -fL "https://huggingface.co/stabilityai/TripoSR/resolve/main/$name" -o "$work/weights/$name"
done
python -c "from huggingface_hub import hf_hub_download; hf_hub_download('facebook/dino-vitb16','config.json')"
base64 -d assets-b64/static/source-jacket.png.b64 > "$work/jacket.png"
HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 PYTHONPATH="$work/TripoSR" python tools/triposr/item.py "$work/jacket.png" "$work/jacket.glb" --weights "$work/weights" --resolution 96 --solid
```

Скрипт звіряє SHA-256 конфігурації й ваг перед завантаженням у PyTorch. Для нового предмета замініть шляхи входу й виходу. Беріть PNG з прозорим фоном або щільно кадроване фото на сірому фоні без тіней. Автоматичне видалення фону не запускається. Опція `--solid` залишає найбільшу частину, закриває дрібні отвори й може прибрати потрібні деталі. Для складених речей пропустіть її.

## Перегляд

У маркетплейсі відкрийте куртку та оберіть TripoSR. Для порівняння доступні початковий рендер куртки Orysa й каталожна модель. Браузер використовує матеріал каталогу. Реконструкція показує приблизну форму без скелета, розмірів і прив’язки до аватара. Примірка використовує тільки оригінал. Перевірка після декодування ресурсів — `python e2e/triposr.py`.

Для вебверсії використано `python scripts/optimize_glb.py "$work/jacket.glb" "$work/web.glb" 11000 --colors`. Стиснена копія зберігає геометрію, нормалі й усереднені кольори вершин. Не замінюйте оригінал для примірки.
