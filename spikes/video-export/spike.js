// Runs inside a rendered page. Lays chosen slides out in a phone-shaped frame, turns each into a
// picture, encodes them as H.264 and returns the MP4 with what was observed on the way.
// Expects mp4() from mp4.js in scope. Called as spike({ slides: [[id, seconds], ...] }).
async function spike(options) {
  const W = 1080, H = 1920, FPS = 30, FADE = 0.3;
  const seen = { secure: window.isSecureContext, encoder: typeof VideoEncoder, recorder: typeof MediaRecorder };
  const started = performance.now();

  const css = Array.from(document.querySelectorAll("style"), style => style.textContent).join("\n");
  const frame = document.createElement("iframe");
  frame.style.cssText = "position:fixed;left:-9999px;top:0;width:540px;height:960px;border:0;visibility:hidden";
  frame.srcdoc = '<!doctype html><html lang="en"><head><meta charset="utf-8"><style>' + css
    + "\nbody{padding-bottom:70px}</style></head><body>" + document.querySelector(".mast").outerHTML
    + "<main></main></body></html>";
  const loaded = new Promise(resolve => frame.addEventListener("load", resolve, { once: true }));
  document.body.append(frame);
  await loaded;
  const doc = frame.contentDocument;
  seen.frame = Boolean(doc && doc.body);
  if (!seen.frame) return { seen };

  function fit(section) {
    const view = doc.defaultView, box = section.querySelector(".frame"), page = box.firstElementChild;
    for (const value of page.querySelectorAll(".stats dd, .token-total")) {
      if (value.scrollWidth > value.clientWidth && value.clientWidth) {
        const size = parseFloat(view.getComputedStyle(value).fontSize);
        value.style.fontSize = size * value.clientWidth / value.scrollWidth * .98 + "px";
      }
    }
    const style = view.getComputedStyle(box);
    const room = box.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
    const scale = Math.min(1, room / page.offsetHeight);
    if (scale < 1) page.style.transform = "scale(" + scale + ")";
    return scale;
  }

  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d", { alpha: false });
  const stills = [];
  seen.scales = {};
  for (const [id] of options.slides) {
    const section = doc.importNode(document.getElementById(id), true);
    section.hidden = false;
    section.classList.remove("entered");
    doc.body.dataset.theme = section.dataset.theme;
    doc.querySelector("main").replaceChildren(section);
    seen.scales[id] = Number(fit(section).toFixed(3));
    const xhtml = new XMLSerializer().serializeToString(doc.documentElement);
    const picture = new Image();
    picture.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" width="540" height="960"><foreignObject width="540" height="960">'
      + xhtml + "</foreignObject></svg>");
    await picture.decode();
    ctx.drawImage(picture, 0, 0, W, H);
    try {
      ctx.getImageData(0, 0, 1, 1);
      seen.tainted = false;
    } catch (error) {
      seen.tainted = String(error);
      return { seen };
    }
    stills.push(await createImageBitmap(canvas));
  }
  seen.capture_ms = Math.round(performance.now() - started);
  frame.remove();
  if (seen.encoder === "undefined") return { seen };

  seen.codecs = {};
  let codec;
  for (const name of ["avc1.640028", "avc1.4d0028", "avc1.42e028"]) {
    const answer = await VideoEncoder.isConfigSupported({ codec: name, width: W, height: H, bitrate: 4e6, framerate: FPS })
      .catch(error => ({ supported: false, error: String(error) }));
    seen.codecs[name] = answer.supported;
    if (answer.supported && !codec) codec = name;
  }
  if (!codec) return { seen };

  const samples = [];
  let description, failure, last = -1;
  seen.ordered = true;
  const encoder = new VideoEncoder({
    output(chunk, metadata) {
      if (metadata && metadata.decoderConfig && metadata.decoderConfig.description) {
        description = new Uint8Array(metadata.decoderConfig.description);
      }
      if (chunk.timestamp <= last) seen.ordered = false;
      last = chunk.timestamp;
      const data = new Uint8Array(chunk.byteLength);
      chunk.copyTo(data);
      samples.push({ data, key: chunk.type === "key" });
    },
    error(error) { failure = error; }
  });
  encoder.configure({ codec, width: W, height: H, bitrate: 4e6, framerate: FPS, avc: { format: "avc" } });

  const starts = [];
  let total = 0;
  for (const [, seconds] of options.slides) {
    starts.push(total);
    total += seconds;
  }
  const encoding = performance.now();
  const count = Math.round(total * FPS);
  for (let n = 0; n < count; n++) {
    const time = n / FPS;
    let i = starts.length - 1;
    while (i > 0 && starts[i] > time) i--;
    const into = time - starts[i];
    ctx.globalAlpha = 1;
    ctx.drawImage(i > 0 && into < FADE ? stills[i - 1] : stills[i], 0, 0);
    if (i > 0 && into < FADE) {
      ctx.globalAlpha = into / FADE;
      ctx.drawImage(stills[i], 0, 0);
    }
    const picture = new VideoFrame(canvas, { timestamp: Math.round(n * 1e6 / FPS), duration: Math.round(1e6 / FPS) });
    encoder.encode(picture, { keyFrame: n % (2 * FPS) === 0 });
    picture.close();
    while (encoder.encodeQueueSize > 8) await new Promise(resolve => setTimeout(resolve, 2));
    if (failure) break;
  }
  if (!failure) await encoder.flush().catch(error => { failure = error; });
  seen.encode_ms = Math.round(performance.now() - encoding);
  seen.failure = failure ? String(failure) : null;
  seen.codec = codec;
  seen.frames = samples.length;
  seen.description = description ? description.length : 0;
  if (failure || !description) return { seen };

  const file = mp4(samples, description, W, H, FPS);
  seen.bytes = file.size;
  const url = await new Promise(resolve => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.readAsDataURL(file);
  });
  return { seen, base64: url.slice(url.indexOf(",") + 1) };
}
