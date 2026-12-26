const EASE = 500;
const SNAP = 100;

export class Clock {
  now = 0;

  tick(real: number, ms: number) {
    const next = this.now + ms;
    const gap = real - next;
    this.now = Math.abs(gap) > SNAP ? real : next + gap * (1 - Math.exp(-ms / EASE));
    return this.now;
  }
}
