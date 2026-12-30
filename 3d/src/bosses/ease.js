export const near = (from, to, rate, dt) => from + (to - from) * (1 - Math.exp(-rate * dt));
export const mix = (a, b, t) => a + (b - a) * t;
