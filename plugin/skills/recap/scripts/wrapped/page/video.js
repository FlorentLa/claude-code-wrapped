// Saves the year as a video shaped for a phone screen. The slides that carry data-seconds are laid
// out again at phone width, drawn once each, and encoded by the browser itself: nothing is sent anywhere.
(() => {
  "use strict";
  const button = document.getElementById("video");
  if (!button) return;
  const status = document.getElementById("video-status");
  const W = 1080, H = 1920, FPS = 30, FADE = .3;
  const settings = { width: W, height: H, bitrate: 4e6, framerate: FPS };
  const pause = () => new Promise(resolve => setTimeout(resolve));

  async function codec() {
    if (!window.VideoEncoder) return null;
    for (const name of ["avc1.640028", "avc1.4d0028", "avc1.42e028"]) {
      const answer = await VideoEncoder.isConfigSupported({ codec: name, ...settings }).catch(() => ({}));
      if (answer.supported) return name;
    }
    return null;
  }

  async function stills(slides) {
    const css = Array.from(document.querySelectorAll("style"), style => style.textContent).join("\n");
    const phone = document.createElement("iframe");
    phone.setAttribute("aria-hidden", "true");
    phone.tabIndex = -1;
    phone.style.cssText = "position:fixed;left:-9999px;top:0;border:0;visibility:hidden;width:" + W / 2 + "px;height:" + H / 2 + "px";
    phone.srcdoc = '<!doctype html><html lang="en"><head><meta charset="utf-8"><style>' + css + "</style></head><body>"
      + document.querySelector(".mast").outerHTML + "<main></main></body></html>";
    const loaded = new Promise(resolve => phone.addEventListener("load", resolve, { once: true }));
    document.body.append(phone);
    await loaded;
    const page = phone.contentDocument;
    // The controls stay out of the video; a margin as tall as the header keeps each slide centred.
    page.body.style.paddingBottom = page.querySelector(".mast").offsetHeight + "px";
    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const pictures = [];
    for (const slide of slides) {
      const copy = page.importNode(slide, true);
      copy.hidden = false;
      copy.classList.remove("entered");
      page.body.dataset.theme = copy.dataset.theme;
      page.querySelector("main").replaceChildren(copy);
      fit(copy);
      // A browser draws a page into a picture only through an SVG image that wraps it.
      const drawn = new Image();
      drawn.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="' + W / 2 + '" height="' + H / 2 + '"><foreignObject width="100%" height="100%">'
        + new XMLSerializer().serializeToString(page.documentElement) + "</foreignObject></svg>");
      await drawn.decode();
      canvas.getContext("2d").drawImage(drawn, 0, 0, W, H);
      pictures.push(await createImageBitmap(canvas));
    }
    phone.remove();
    return pictures;
  }

  async function encode(name, seconds, pictures, progress) {
    const canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext("2d", { alpha: false });
    const samples = [];
    let description, failure;
    const encoder = new VideoEncoder({
      output(chunk, metadata) {
        const made = metadata && metadata.decoderConfig && metadata.decoderConfig.description;
        if (made) description = made.buffer ? new Uint8Array(made.buffer, made.byteOffset, made.byteLength) : new Uint8Array(made);
        const data = new Uint8Array(chunk.byteLength);
        chunk.copyTo(data);
        samples.push({ data, key: chunk.type === "key" });
      },
      error(error) { failure = error; }
    });
    encoder.configure({ codec: name, ...settings, avc: { format: "avc" } });
    const starts = [];
    let total = 0;
    for (const length of seconds) {
      starts.push(total);
      total += length;
    }
    const count = Math.round(total * FPS);
    for (let n = 0, i = 0; n < count && !failure; n++) {
      while (i + 1 < starts.length && starts[i + 1] <= n / FPS) i++;
      const into = n / FPS - starts[i];
      const fading = i > 0 && into < FADE;
      ctx.globalAlpha = 1;
      ctx.drawImage(pictures[fading ? i - 1 : i], 0, 0);
      if (fading) {
        ctx.globalAlpha = into / FADE;
        ctx.drawImage(pictures[i], 0, 0);
      }
      const picture = new VideoFrame(canvas, { timestamp: Math.round(n * 1e6 / FPS), duration: Math.round(1e6 / FPS) });
      encoder.encode(picture, { keyFrame: n % (2 * FPS) === 0 });
      picture.close();
      if (n % FPS === 0) {
        progress(n / count);
        await pause();
      }
      while (encoder.encodeQueueSize > 8) await pause();
    }
    if (!failure) await encoder.flush();
    encoder.close();
    if (failure || !description) throw failure || new Error("no video");
    return mp4(samples, description, W, H, FPS);
  }

  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      const name = await codec();
      if (!name) {
        status.textContent = "This browser cannot make the video. A current Chrome, Edge, Firefox or Safari can.";
        return;
      }
      const slides = Array.from(document.querySelectorAll("main section[data-seconds]"));
      const seconds = slides.map(slide => Number(slide.dataset.seconds));
      status.textContent = "Making the video: 0%";
      const pictures = await stills(slides);
      const file = await encode(name, seconds, pictures, share => {
        status.textContent = "Making the video: " + Math.round(100 * share) + "%";
      });
      pictures.forEach(picture => picture.close());
      save(file, "mp4");
      status.textContent = "Video saved: " + Math.round(seconds.reduce((sum, length) => sum + length)) + " seconds, shaped for a phone screen.";
    } catch {
      status.textContent = "Could not make the video. Please try again.";
    } finally {
      button.disabled = false;
    }
  });
})();
