// Ghi âm thành wav 16 kHz một kênh, đúng định dạng SmartVoice nhận. Bấm lại nút để dừng sớm.
export async function record(btn, seconds = 12) {
  if (!navigator.mediaDevices?.getUserMedia) throw Error("Trình duyệt này không cho ghi âm");
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 } }); } catch { throw Error("Chưa được phép dùng micro"); }
  const ctx = new AudioContext(), src = ctx.createMediaStreamSource(stream), node = ctx.createScriptProcessor(4096, 1, 1), parts = [];
  node.onaudioprocess = (e) => parts.push(new Float32Array(e.inputBuffer.getChannelData(0)));
  src.connect(node); node.connect(ctx.destination);
  btn.disabled = false; btn.textContent = "Đang nghe, bấm để dừng";
  await new Promise((done) => { const t = setTimeout(done, seconds * 1000); btn.addEventListener("click", (ev) => { ev.stopPropagation(); clearTimeout(t); done(); }, { once: true, capture: true }); });
  btn.disabled = true; btn.textContent = "Đang xử lý…";
  node.disconnect(); src.disconnect(); stream.getTracks().forEach((t) => t.stop()); const rate = ctx.sampleRate; await ctx.close();
  const all = new Float32Array(parts.reduce((n, p) => n + p.length, 0)); let at = 0; for (const p of parts) { all.set(p, at); at += p.length; }
  const step = rate / 16000, n = Math.floor(all.length / step), out = new DataView(new ArrayBuffer(44 + n * 2)), str = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF"); out.setUint32(4, 36 + n * 2, true); str(8, "WAVEfmt "); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, 16000, true); out.setUint32(28, 32000, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true); str(36, "data"); out.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) { const a = Math.floor(i * step), b = Math.max(a + 1, Math.floor((i + 1) * step)); let v = 0; for (let j = a; j < b; j++) v += all[j]; v = Math.max(-1, Math.min(1, v / (b - a))); out.setInt16(44 + i * 2, v * 32767, true); }
  return new File([out.buffer], "hoi.wav", { type: "audio/wav" });
}
let playing;
/** Đọc tóm tắt: SmartVoice nếu đã nối, không thì giọng tiếng Việt có sẵn trên máy. Bấm lần nữa để dừng. */
export async function play(id, brief) {
  if (playing) { playing(); playing = null; return "Đã dừng"; }
  if (brief.vnpt) {
    const a = new Audio(`/api/reports/${id}/brief.mp3`); await a.play().catch(() => { throw Error("Không phát được âm thanh từ SmartVoice"); });
    playing = () => a.pause(); a.onended = () => { playing = null; }; return "Đang đọc bằng SmartVoice, bấm lần nữa để dừng";
  }
  const synth = window.speechSynthesis; if (synth && !synth.getVoices().length) await new Promise((d) => { synth.onvoiceschanged = d; setTimeout(d, 700); });
  const v = synth?.getVoices().find((x) => x.lang.startsWith("vi") && x.localService);
  if (!v) throw Error("Máy này chưa có giọng đọc tiếng Việt. Nối SmartVoice để nghe tóm tắt.");
  const u = new SpeechSynthesisUtterance(brief.text); u.voice = v; u.lang = v.lang; u.onend = () => { playing = null; }; synth.speak(u);
  playing = () => synth.cancel(); return "Đang đọc bằng giọng có sẵn trên máy, bấm lần nữa để dừng";
}
