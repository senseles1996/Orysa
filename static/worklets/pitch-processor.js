// Simple pitch shifter AudioWorklet (granular-style)
class PitchProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Float32Array(4096);
    this.writeIdx = 0;
    this.readIdx = 0;
    this.ratio = 1.0;
    this.port.onmessage = (e) => {
      if (e.data.ratio) this.ratio = e.data.ratio;
    };
  }
  process(inputs, outputs) {
    const input = inputs[0];
    const output = outputs[0];
    if (!input || !input[0]) return true;
    const ch = input[0];
    const out = output[0];
    for (let i = 0; i < ch.length; i++) {
      this.buffer[this.writeIdx] = ch[i];
      this.writeIdx = (this.writeIdx + 1) % this.buffer.length;
      this.readIdx = (this.readIdx + this.ratio) % this.buffer.length;
      const idx = Math.floor(this.readIdx);
      const frac = this.readIdx - idx;
      const a = this.buffer[idx];
      const b = this.buffer[(idx + 1) % this.buffer.length];
      out[i] = a + (b - a) * frac;
    }
    return true;
  }
}
registerProcessor("pitch-processor", PitchProcessor);
