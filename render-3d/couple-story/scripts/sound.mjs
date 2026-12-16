// Narration, timing and the music bed. Everything is local: macOS `say` (or espeak-ng elsewhere) and FFmpeg.
import { execFileSync as run } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const rate = 44100,
  tau = Math.PI * 2;
const index = (t) => Math.round(rate * t);
const trim =
  'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,areverse';
function decode(file, filter) {
  const bytes = run('ffmpeg', ['-loglevel', 'error', '-i', file, '-af', filter, '-ac', '1', '-ar', String(rate), '-f', 'f32le', '-'], {
    maxBuffer: 64 * 1024 * 1024,
  });
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
}
function speak(text, file, voice, wpm) {
  if (process.platform === 'darwin') run('say', ['-v', voice || 'Reed (English (US))', '-r', String(wpm), '-o', file, '--', text]);
  else run('espeak-ng', ['-v', voice || 'en-us', '-s', String(wpm), '-w', file, '--', text]);
}
// Optional: a folder of your own recordings (1.wav, 2.wav, ... one per beat, any format FFmpeg reads).
function ownTake(plan, i, base) {
  if (!plan.voiceDir) return null;
  const dir = path.resolve(base, plan.voiceDir);
  for (const ext of ['wav', 'mp3', 'm4a', 'aiff']) {
    const f = path.join(dir, `${i + 1}.${ext}`);
    if (fs.existsSync(f)) return f;
  }
  return null;
}
// Turns plan.beats (a line of narration + its shots) into timed lines, words and shots.
export function prepare(plan, dir, voice, base, external = false) {
  const wpm = plan.rate || 190,
    gap = plan.gap ?? 0.12;
  let cursor = plan.lead ?? 0.15;
  const takes = [];
  plan.lines = [];
  plan.words = [];
  plan.shots = [];
  plan.beats.forEach((beat, i) => {
    let pcm = null;
    if (!external) {
      const own = ownTake(plan, i, base);
      const file = own || path.join(dir, `line${i}.${process.platform === 'darwin' ? 'aiff' : 'wav'}`);
      if (!own) speak(beat.say, file, beat.voice || voice || plan.voice, beat.rate || wpm);
      pcm = decode(file, trim + (beat.speed ? ',atempo=' + beat.speed : ''));
      if (!pcm.length) throw Error('No speech for beat ' + (i + 1));
    }
    const at = beat.at ?? cursor;
    if (beat.at == null && external) throw Error('With --audio, give every beat an "at" time in seconds.');
    const len = pcm ? pcm.length / rate : Math.max(0.6, beat.say.split(/\s+/).length / 2.7);
    takes.push({ at, pcm });
    plan.lines.push([at, beat.say]);
    cursor = at + len + (beat.pause ?? gap);
    // Word timing estimated from word length, so the red box follows the voice closely enough.
    const words = beat.say.trim().split(/\s+/),
      weights = words.map((w) => Math.sqrt(w.length + 1) + (/[.,!?]$/.test(w) ? 0.7 : 0)),
      step = len / weights.reduce((a, b) => a + b, 0);
    let c = at;
    const starts = [];
    words.forEach((w, j) => {
      starts.push(c);
      plan.words.push([c, c + weights[j] * step, w.replace(/^[^\w']+|[^\w'.,!?]+$/g, ''), i]);
      c += weights[j] * step;
    });
    beat._starts = starts;
  });
  plan.duration = plan.duration || +(cursor + (plan.tail ?? 0.5)).toFixed(2);
  // Shots: the first one starts with the beat; others start on a word ("word": n) or split the beat evenly.
  let prev = {};
  plan.beats.forEach((beat, i) => {
    const list = beat.shots || (beat.shot ? [beat.shot] : []),
      start = i ? takes[i].at : 0,
      stop = takes[i + 1]?.at ?? plan.duration;
    list.forEach((sh, j) => {
      let at = j === 0 ? start : sh.word != null ? beat._starts[Math.min(sh.word, beat._starts.length - 1)] : start + ((stop - start) * j) / list.length;
      const carried = {};
      if (!sh.set || sh.set === prev.set) for (const k of ['set', 'him', 'her', 'props', 'blanket']) if (k in prev && !(k in sh)) carried[k] = prev[k];
      const full = { ...carried, ...sh, at: +at.toFixed(3) };
      plan.shots.push(full);
      prev = full;
    });
    delete beat._starts;
  });
  if (!plan.shots.length) throw Error('Give at least one beat a shot.');
  return takes;
}
export function score(plan, dir, end, takes) {
  const track = new Float32Array(index(end));
  function note(time, len, hz, amp) {
    const a = index(time),
      n = index(len);
    for (let j = 0; j < n && a + j < track.length; j++) {
      const x = j / n,
        ph = ((tau * j) / rate) * hz;
      track[a + j] += amp * Math.min(1, j / 300) * Math.pow(1 - x, 2) * (Math.sin(ph) + 0.25 * Math.sin(ph * 2) + 0.08 * Math.sin(ph * 3));
    }
  }
  // A quiet, slow electric-piano bed under the voice. Set "music": false in the plan to mute it.
  if (plan.music !== false) {
    const beat = 60 / 88,
      chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [196, 246.94, 293.66], [164.81, 207.65, 246.94]];
    for (let i = 0; i * beat < end; i++) {
      const ch = chords[Math.floor(i / 4) % 4],
        v = plan.musicVolume ?? 1;
      if (i % 4 === 0) note(i * beat, beat * 3.6, ch[0] / 2, 0.05 * v);
      ch.forEach((hz, k) => note(i * beat + k * 0.012, beat * 0.9, hz * 2, (i % 2 ? 0.011 : 0.016) * v));
    }
  }
  for (const { at, pcm } of takes) {
    if (!pcm || at >= end) continue;
    let peak = 0.01;
    for (const v of pcm) peak = Math.max(peak, Math.abs(v));
    const a = index(at),
      n = Math.min(pcm.length, track.length - a);
    for (let j = 0; j < n; j++) track[a + j] += ((pcm[j] * 0.9) / peak) * Math.min(1, (n - j) / 300);
  }
  for (let j = 0; j < track.length; j++) track[j] = Math.tanh(track[j] * 1.25) * Math.min(1, (track.length - j) / 2000);
  const file = dir + '/mix.raw';
  fs.writeFileSync(file, Buffer.from(track.buffer));
  return file;
}
