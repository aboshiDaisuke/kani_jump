// 読みこむ前に、グラフィックの力をおおまかに測る (0.1〜0.3 秒)。
// ねらいは「どの材質を用意するか」を先に決めること。弱いパソコンで重い材質を作ってから捨てると、何秒も待たせてしまう。
// 細かい段は、本当の絵で測って決める (quality.js の tune)。

const SIZE = 512;
const WARM = 60; // 休んでいたグラフィックが、本気の速さになるまで回しておく ms
// この測定の 1ms が、本当の絵の何 ms にあたるか (M4 の Mac で、両方を測って合わせた)
const PER_M = 15;
const FIXED = 9.5;

const VERTEX = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID % 2, gl_VertexID / 2) * 4.0 - 1.0, 0.0, 1.0); }`;
// 光の計算と、絵の読みとりを、本当の材質と似た割合でまぜる
const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D map; uniform float seed; out vec4 color;
void main() {
  vec2 uv = gl_FragCoord.xy / 97.0 + seed;
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 24; i++) {
    vec4 t = texture(map, uv);
    vec3 n = normalize(t.xyz - 0.45);
    float d = max(dot(n, vec3(0.3, 0.8, 0.5)), 0.0);
    sum += t.rgb * (d + pow(d, 9.0 + t.a * 20.0)) / (0.2 + d * d);
    uv = uv * 1.07 + n.xy * 0.13;
  }
  color = vec4(sum / 2400.0, 1.0);
}`;

/** { perM, fixed } を返す (quality.js の firstLevel へ)。測れなければ null */
export function measurePower() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  try {
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      gl.attachShader(program, s);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
    gl.useProgram(program);
    const noise = new Uint8Array(256 * 256 * 4);
    for (let i = 0, v = 7; i < noise.length; i++) noise[i] = (v = (v * 16807) % 2147483647) & 255;
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, noise);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.viewport(0, 0, SIZE, SIZE);
    gl.enable(gl.BLEND); // 重ねないと、「上から塗りつぶされる下の絵」を描かずに済ませる機種がある
    gl.blendFunc(gl.ONE, gl.ONE);
    const seed = gl.getUniformLocation(program, 'seed');
    const pixel = new Uint8Array(4);
    const drain = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); // 描き終わるまで待つ
    const draw = (n) => {
      const from = performance.now();
      for (let i = 0; i < n; i++) {
        gl.uniform1f(seed, i * 0.01);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      drain();
      return performance.now() - from;
    };
    draw(1);
    let n = 1;
    let spent = 0;
    while (spent < WARM) {
      const ms = draw(n);
      spent += ms;
      if (ms < 12) n = Math.min(400, n * 2);
    }
    const ms = Math.min(draw(n), draw(n), draw(n)) / n; // 512×512 を 1 回ぬる ms
    return { perM: ms * PER_M, fixed: ms * FIXED };
  } catch {
    return null;
  } finally {
    gl.getExtension('WEBGL_lose_context')?.loseContext(); // 使い終わったら、すぐ返す
  }
}
