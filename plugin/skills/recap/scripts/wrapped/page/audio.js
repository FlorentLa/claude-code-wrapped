// A quiet, repeating chord progression keeps the soundtrack independent of slide timing.
const music = (() => {
  let context = null;
  let master = null;
  let beat = 0;
  let nextBeat = 0;
  let timer = null;
  const step = 60 / 92 / 2;
  const chords = [[50, 57, 64, 66], [47, 54, 61, 62], [43, 50, 57, 59], [45, 52, 59, 61]];
  const pattern = [0, 2, 1, 3, 1, 2, 3, 2];

  function tone(note, time, duration, volume, wave) {
    const osc = context.createOscillator();
    const envelope = context.createGain();
    osc.type = wave;
    osc.frequency.value = 440 * 2 ** ((note - 69) / 12);
    envelope.gain.setValueAtTime(.0001, time);
    envelope.gain.exponentialRampToValueAtTime(volume, time + .035);
    envelope.gain.exponentialRampToValueAtTime(.0001, time + duration);
    osc.connect(envelope).connect(master);
    osc.start(time);
    osc.stop(time + duration + .02);
    osc.onended = () => { osc.disconnect(); envelope.disconnect(); };
  }

  function schedule() {
    // A suspended tab can wake several bars late. Resume with a single downbeat.
    nextBeat = Math.max(nextBeat, context.currentTime);
    while (nextBeat < context.currentTime + .15) {
      const chord = chords[Math.floor(beat / 16) % chords.length];
      const note = chord[pattern[beat % pattern.length]] + 12;
      tone(note, nextBeat, step * 2.6, beat % 4 ? .075 : .12, "sine");
      if (beat % 8 === 0) tone(chord[0] - 12, nextBeat, step * 6, .12, "triangle");
      nextBeat += step;
      beat++;
    }
  }

  async function start() {
    const Audio = window.AudioContext || window.webkitAudioContext;
    context = new Audio();
    master = context.createGain();
    master.gain.value = .45;
    master.connect(context.destination);
    await context.resume();
    nextBeat = context.currentTime;
    beat = 0;
    schedule();
    timer = window.setInterval(schedule, 70);
  }

  function stop() {
    window.clearInterval(timer);
    timer = null;
    if (context) {
      const previous = context;
      master.gain.setTargetAtTime(.0001, previous.currentTime, .02);
      window.setTimeout(() => previous.close().catch(() => {}), 120);
      context = null;
    }
  }

  return { start, stop };
})();

