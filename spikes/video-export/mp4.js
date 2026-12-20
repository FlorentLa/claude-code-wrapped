// One H.264 track at a constant frame rate. The index is written before the pictures,
// so a player can start before the whole file has arrived.
// samples: [{ data: Uint8Array, key: boolean }] in display order; avcC: the encoder's description.
function mp4(samples, avcC, width, height, fps) {
  const text = s => Array.from(s, c => c.charCodeAt(0));
  const u16 = n => [n >>> 8 & 255, n & 255];
  const u32 = n => [n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255];
  const zeros = n => new Array(n).fill(0);
  const box = (type, ...parts) => {
    const body = parts.flat();
    return [...u32(body.length + 8), ...text(type), ...body];
  };
  const full = (type, flags, ...parts) => box(type, u32(flags), ...parts);
  const tick = 1000, scale = fps * tick, duration = samples.length * tick;
  const matrix = [0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000].flatMap(u32);
  const keys = samples.flatMap((sample, i) => sample.key ? [i + 1] : []);
  const entry = box("avc1", zeros(6), u16(1), zeros(16), u16(width), u16(height), u32(0x480000), u32(0x480000),
    zeros(4), u16(1), zeros(32), u16(24), u16(0xffff), box("avcC", Array.from(avcC)));
  const table = offset => box("stbl",
    full("stsd", 0, u32(1), entry),
    full("stts", 0, u32(1), u32(samples.length), u32(tick)),
    full("stss", 0, u32(keys.length), keys.flatMap(u32)),
    full("stsc", 0, u32(1), u32(1), u32(samples.length), u32(1)),
    full("stsz", 0, u32(0), u32(samples.length), samples.flatMap(sample => u32(sample.data.length))),
    full("stco", 0, u32(1), u32(offset)));
  const index = offset => box("moov",
    full("mvhd", 0, zeros(8), u32(scale), u32(duration), u32(0x10000), u16(0x100), zeros(10), matrix, zeros(24), u32(2)),
    box("trak",
      full("tkhd", 3, zeros(8), u32(1), zeros(4), u32(duration), zeros(16), matrix, u32(width << 16), u32(height << 16)),
      box("mdia",
        full("mdhd", 0, zeros(8), u32(scale), u32(duration), u16(0x55c4), u16(0)),
        full("hdlr", 0, zeros(4), text("vide"), zeros(12), text("Video"), [0]),
        box("minf",
          full("vmhd", 1, zeros(8)),
          box("dinf", full("dref", 0, u32(1), full("url ", 1))),
          table(offset)))));
  const type = box("ftyp", text("isom"), u32(512), text("isomiso2avc1mp41"));
  const size = samples.reduce((sum, sample) => sum + sample.data.length, 0);
  const head = [...type, ...index(type.length + index(0).length + 8), ...u32(size + 8), ...text("mdat")];
  return new Blob([new Uint8Array(head), ...samples.map(sample => sample.data)], { type: "video/mp4" });
}
