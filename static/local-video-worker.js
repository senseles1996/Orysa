import {Input, BlobSource, MP4, QTFF, WEBM, Output, WebMOutputFormat, Mp4OutputFormat,
  BufferTarget, Conversion, canEncodeVideo, canEncodeAudio} from "./mediabunny-1.66.8.js";

const formats = {webm: WebMOutputFormat, mp4: Mp4OutputFormat};
const check = (ok, message) => { if (!ok) throw Error(message); };
const open = blob => new Input({source: new BlobSource(blob), formats: [MP4, QTFF, WEBM]});
const MiB = 1024 * 1024;
const limit = 25 * MiB;

self.onmessage = async ({data: {file, fmt, start, end, rate, auto = false, webm = false}}) => {
  const t = performance.now();
  let input, verify;
  try {
    check(file.size > 0 && file.size <= 1e9 &&
      (/\.(mp4|webm|mov)$/i.test(file.name) || /^video\/(mp4|webm|quicktime)$/i.test(file.type)),
      "Файл або розмір не підтримується.");
    check(["webm", "mp4"].includes(fmt) && [0, 800000, 1600000, 3200000].includes(rate), "Профіль");
    input = open(file);
    // QuickTime can carry timed metadata. Never discard another picture or sound track.
    const tracks = (await input.getTracks()).filter(track => track.isAudioTrack() || track.isVideoTrack());
    const v = await input.getPrimaryVideoTrack(), a = await input.getPrimaryAudioTrack();
    check(v && tracks.length === (a ? 2 : 1), "Потрібне одне відео і максимум одна аудіодоріжка.");
    const rotation = await v.getRotation();
    check(!await v.hasHighDynamicRange(), "Відео HDR (PQ або HLG) не публікується: стрічка в SDR Rec.709, без тонального стискання.");
    const w = await v.getDisplayWidth(), h = await v.getDisplayHeight();
    check(w > 0 && h > 0 && w * h <= 3840 * 2160 && Math.max(w, h) <= 3840, "Завеликий кадр.");
    const duration = await v.computeDuration();
    // Never auto-trim an upload. Only the editor may request a shorter range.
    if (auto) check(start === 0 && end === null && rate === 0, "Автоматичне обрізання вимкнено.");
    end ??= duration;
    if (end > duration && end - duration <= 0.08) end = duration;
    check(Number.isFinite(duration) && start >= 0 && end > start && end <= duration + .001 &&
      end - start <= 180, "Вибери у монтажі фрагмент до 180 с.");

    const budget = Math.floor(23 * MiB * 8 / (end - start)) - 256000;
    // Long clips share the same upload budget. Reduce pixel count before encoding.
    const edge = budget < 1200000 ? 854 : budget < 2800000 ? 1280 : 1920;
    const scale = Math.min(1, Math.min(edge, rate === 0 ? 1920 : rate === 800000 ? 854 : 1280) / Math.max(w, h));
    const width = 2 * Math.round(w * scale / 2), height = 2 * Math.round(h * scale / 2);
    const peak = Math.min(6000000, Math.max(650000, Math.round(width * height * 3)));
    const canKeep = file.size <= limit && !/\.mov$/i.test(file.name) && file.type !== "video/quicktime";
    // Do not degrade an efficient original. Leave room for audio and container overhead.
    if (auto && canKeep && file.size * 8 / duration <= Math.min(peak, budget) * 1.1) {
      return postMessage({keep: true});
    }
    rate = Math.min(rate || Math.min(peak, Math.max(450000, Math.round(file.size * 6 / duration))), budget);
    check(await v.canDecode(), "Недоступний декодер " + await v.getCodec() + ".");
    // Android devices vary in AVC/AAC encoder support. Fall back only when the
    // browser can also play VP9/Opus. The manual editor honors the chosen format.
    const aac = !!a && await a.getCodec() === "aac";
    const supports = async mode => {
      const mp4 = mode === "mp4";
      if (!await canEncodeVideo(mp4 ? "avc" : "vp9", {width, height, bitrate: rate})) return false;
      return !a || (mp4 && aac) || await canEncodeAudio(mp4 ? "aac" : "opus");
    };
    if (!await supports(fmt)) {
      check(auto && webm && await supports("webm"), "Немає сумісного кодека. Спробуй інший формат.");
      fmt = "webm";
    }
    const codec = fmt === "webm" ? "vp9" : "avc";
    const audio = fmt === "webm" ? "opus" : "aac";
    const copyAAC = aac && audio === "aac";
    if (a && !copyAAC) check(await a.canDecode(), "Недоступний аудіодекодер " + await a.getCodec() + ".");
    const target = new BufferTarget();
    target.on("write", ({end}) => check(end <= limit, "Експорт понад 25 МіБ."));
    const output = new Output({target, format: new formats[fmt]()});
    const job = await Conversion.init({
      input, output, tracks: "primary", trim: {start, end},
      copy: {boundaryPolicy: "shrink", boundaryTolerance: .05, shiftTolerance: 0},
      tags: {creationTime: null},
      video: {codec, width, height, allowRotationMetadata: false, fit: "contain", bitrate: rate, forceTranscode: true},
      audio: copyAAC ? {codec: audio} : {codec: audio, bitrate: 96000, forceTranscode: true}
    });
    check(job.isValid && !job.discardedTracks.length && job.utilizedTracks.length === tracks.length,
      "Не вдалося зберегти всі доріжки.");
    job.onProgress = progress => postMessage({progress});
    await job.execute();
    check(target.buffer.byteLength <= limit, "Зменште бітрейт або тривалість.");
    const blob = new Blob([target.buffer], {type: "video/" + fmt});
    verify = open(blob);
    const vv = await verify.getPrimaryVideoTrack(), aa = await verify.getPrimaryAudioTrack();
    check(vv && !!a === !!aa && await vv.getCodec() === codec && (!aa || await aa.getCodec() === audio),
      "Не вдалося перевірити доріжки.");
    check(await vv.getDisplayWidth() === width && await vv.getDisplayHeight() === height && await vv.getRotation() === 0,
      "Поворот або розмір не збережено.");
    const seconds = await vv.computeDuration();
    check(Math.abs(seconds - (end - start)) < .15, "Тривалість не збігається.");
    const audioStart = aa ? await aa.getFirstTimestamp() : null, audioEnd = aa ? await aa.computeDuration() : null;
    if (aa) check(Number.isFinite(audioStart) && Number.isFinite(audioEnd) && Math.abs(audioStart) < .08 &&
      Math.abs(audioEnd - seconds) < .08, "Перевірте синхронізацію звуку або оберіть WebM.");
    postMessage({blob, metrics: {ms: Math.round(performance.now() - t), inputBytes: file.size, bytes: blob.size,
      audioStart, audioEnd, rotation, copyAAC, seconds, width, height, codec, audio: a ? audio : null}});
  } catch (e) {
    postMessage({error: String(e.message || e).slice(0, 240)});
  } finally {
    verify?.dispose();
    input?.dispose();
  }
};
