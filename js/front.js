/* The front page: a circle over the table shows the signals around the things on it, and the D2's screen shows the one
   under the circle. The circle follows the pointer, a finger, the buttons in the list, or on a phone the scrolling; it
   never holds the page. The waves are a shader on one canvas. They are drawn only while the table is in view, and one
   still frame at a time for people who asked for less motion. Without WebGL the page keeps its still drawing. */
(function () {
  'use strict';
  var front = document.querySelector('.front'), world = front && front.querySelector('.front-world');
  if (!world || !window.IntersectionObserver) return;
  var stage = front.querySelector('.front-stage'), scene = world.querySelector('.scene'), inner = world.querySelector('.inner');
  var canvas = world.querySelector('canvas'), panel = world.querySelector('.front-screen'), tag = world.querySelector('.front-tag');
  var pause = front.querySelector('.front-pause');

  // what site/front_scene.py prints: the table's millimetres -> the drawing, and the panel of the D2 on the drawing
  var H = [[2712.72, -349.548, 691913.0], [-517.451, -1060.93, 309514.0], [0.363426, 0.745134, 638.557]];
  var PANEL = 'matrix3d(0.594508,-0.131485,0,8.1336e-05,0.209085,0.249094,0,-0.00021128,0,0,1,0,132.715,434.5,0,1)';
  var WIDE = 1440, small = matchMedia('(max-width: 820px)'), less = matchMedia('(prefers-reduced-motion: reduce)');
  // where each name stands, beside its thing: from the middle of the thing, on the wide drawing and on a phone
  var THINGS = [
    { id: 'weather', wide: [-52, 88], tall: [-62, 92] }, { id: 'wifi', wide: [-60, 78], tall: [-70, 82] },
    { id: 'tv', wide: [-70, 42], tall: [172, 44], aim: [105, -18] }, { id: 'garage', wide: [92, -78], tall: [-96, 62] }, { id: 'card', wide: [-86, -88], tall: [-60, -114] }
  ];

  var GLSL = [
    'precision highp float;',
    'uniform vec2 off; uniform float k; uniform mat3 inv; uniform vec3 lens; uniform float edge; uniform vec3 red, amber, veil; uniform vec2 dim;',
    'uniform vec2 at[5]; uniform vec2 on[5];',      // where on the table; how much of it shows, and its own clock
    'const float V = 27.;',                         // millimetres a second, for all of them
    // one set of rings: a soft swell and a fine line on its crest. They thin out as they go
    'float rings(float d, float t, float len, float px){ float x = (d - V * t) / len, c = .5 + .5 * cos(6.2832 * x), q = abs(fract(x + .5) - .5) * len;',
    '  return (.5 * c * c * c + .75 * (1. - smoothstep(px * .5, px * 1.6, q))) / (1. + d * .011); }',
    'float gate(float a, float b, float x){ return smoothstep(a, a + .12, x) * (1. - smoothstep(b - .12, b, x)); }',
    'void main(){',
    '  vec2 p = (vec2(gl_FragCoord.x, -gl_FragCoord.y) + off) * k;',       // the place on the drawing
    '  float far = distance(p, lens.xy); if (far > lens.z * 1.04) { gl_FragColor = vec4(0.); return; }',
    '  vec3 g = inv * vec3(p, 1.); vec2 m = g.xy / g.z; float px = .3 * max(1., k * 1.1);',
    '  float r = 0., a = 0., d, t, e;',
    // weather: a short burst, then quiet
    '  d = distance(m, at[0]); t = on[0].y; e = t - d / V; r += on[0].x * rings(d, t, 53.1, px) * step(0., e) * gate(0., 2.4, mod(e, 8.));',
    // the router: always something
    '  d = distance(m, at[1]); t = on[1].y; e = t - d / V; r += on[1].x * rings(d, t, 9.5, px) * step(0., e) * (.35 + .65 * gate(0., 1.1, mod(e, 1.6))) * smoothstep(2., 12., d);',
    // the TV remote: light, straight ahead, in pulses
    '  vec2 w = m - at[2]; d = length(w); t = on[2].y; float ang = dot(w / max(d, .01), vec2(.9848, -.1736));',
    '  float beam = smoothstep(.86, .985, ang) * smoothstep(0., 5., d) / (1. + d * .009);',
    '  a += on[2].x * beam * (.4 + .6 * smoothstep(.25, .45, abs(fract((d - 48. * t) / 17.) - .5)) * step(.3, fract((d - 48. * t) / 85.)));',
    // the key card: no wave leaves it. The field of a reader, close around its coil
    '  w = m - at[3]; w = vec2(dot(w, vec2(.9397, -.342)), dot(w, vec2(.342, .9397))); vec2 b = abs(w) - vec2(17., 9.); d = length(max(b, 0.)) + min(max(b.x, b.y), 0.); d = max(d, 0.); t = on[3].y;',
    '  e = sqrt(d) * 1.25; r += on[3].x * exp(-d * .042) * (.7 + .3 * sin(t * 1.7)) * (.22 + 1. * (1. - smoothstep(.02, .16, abs(fract(e + .5) - .5)))) * step(.05, d);',
    // the garage remote: only while it is pressed
    '  d = distance(m, at[4]); t = on[4].y; e = t - d / V; r += on[4].x * rings(d, t, 73.2, px) * step(0., e) * gate(0., 5.2, mod(e, 8.5));',
    '  float table = smoothstep(edge, edge + 14., p.y), L = 1. - smoothstep(lens.z * .74, lens.z, far);',
    '  r = min(r * table, 1.); a = min(a * table, 1.);',
    '  float rim = (1. - smoothstep(0., 1.3 * k, abs(far - lens.z * .985))) * .3 * table;',
    '  float v = L * dim.x * table, s = min(1., r + a) * L * dim.y;',
    '  vec3 c = (red * r + amber * a) / max(r + a, .001);',
    '  float o = s + v * (1. - s); vec3 q = c * s + veil * v * (1. - s);',
    '  gl_FragColor = vec4(q + mix(red, amber, on[2].x) * rim * (1. - o), o + rim * (1. - o));',
    '}'].join('\n');

  // ---- WebGL, or leave the page as it is ----
  var gl = canvas.getContext('webgl', { alpha: true, antialias: false, depth: false, powerPreference: 'low-power' }), U = {}, ok = false;
  if (!gl) return;
  function build() {
    var pr = gl.createProgram();
    [[gl.VERTEX_SHADER, 'attribute vec2 a; void main(){ gl_Position = vec4(a, 0., 1.); }'], [gl.FRAGMENT_SHADER, GLSL]].forEach(function (q) {
      var s = gl.createShader(q[0]); gl.shaderSource(s, q[1]); gl.compileShader(s); gl.attachShader(pr, s);
    });
    gl.bindAttribLocation(pr, 0, 'a'); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return false;
    gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    ['off', 'k', 'inv', 'lens', 'edge', 'red', 'amber', 'veil', 'dim', 'at', 'on'].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });
    return true;
  }
  if (!(ok = build())) return;

  var INV = (function (m) {       // the drawing -> the table
    var a = m[0][0], b = m[0][1], c = m[0][2], d = m[1][0], e = m[1][1], f = m[1][2], g = m[2][0], h = m[2][1], i = m[2][2];
    return [[e * i - f * h, c * h - b * i, b * f - c * e], [f * g - d * i, a * i - c * g, c * d - a * f], [d * h - e * g, b * g - a * h, a * e - b * d]].map(function (r) { return r.map(function (v) { return v / 1e6; }); });
  })(H);
  function table(x, y) { var q = INV.map(function (r) { return r[0] * x + r[1] * y + r[2]; }); return [q[0] / q[2], q[1] / q[2]]; }

  // ---- the list becomes buttons ----
  THINGS.forEach(function (t, i) {
    var li = front.querySelector('[data-thing="' + t.id + '"]'), b = li.querySelector('b'), btn = document.createElement('button');
    btn.type = 'button'; btn.textContent = b.textContent; btn.setAttribute('aria-pressed', 'false');
    li.replaceChild(btn, b);
    t.li = li; t.btn = btn; t.name = btn.textContent; t.band = li.querySelector('span').textContent;
    t.screen = panel.querySelector('[data-for="' + t.id + '"]'); t.show = 0; t.clock = 0;
    btn.addEventListener('click', function () {
      // on a phone the table may be out of sight above the list: whoever asks for a thing gets to see it
      fresh(); if (box.bottom < innerHeight * .55) stage.scrollIntoView({ block: 'center', behavior: 'instant' });
      go(i);
    });
    btn.addEventListener('focus', function () { if (btn.matches(':focus-visible')) go(i); });
  });

  // ---- measures ----
  var k = 1, box, tall = false, ratio = 1, edge = 176, order = [0, 1, 2, 4, 3];
  var lens = { x: 0, y: 0, r: 0 }, to = { x: 0, y: 0 }, cur = -1, byHand = false, seen = false, stopped = false, frame = 0, last = 0, slow = 0;
  function measure() {
    box = world.getBoundingClientRect(); tall = small.matches; k = WIDE / box.width; edge = tall ? 46 : 176;
    THINGS.forEach(function (t) {
      var m = scene.querySelectorAll('.marks .t-' + t.id + ' circle'), a = [].map.call(m, function (c) { var r = c.getBoundingClientRect(); return [((r.left + r.right) / 2 - box.left) * k, ((r.top + r.bottom) / 2 - box.top) * k]; });
      t.src = table(a[0][0], a[0][1]); t.mid = a[1];
    });
    size();
    panel.style.transform = 'scale(' + 1 / k + ') ' + PANEL;
    place();
  }
  function size() {
    // the canvas is the whole width of the window, not only of the drawing
    var s = stage.getBoundingClientRect(), w = Math.round(s.width * ratio), h = Math.round(box.height * ratio);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    canvas.style.cssText = 'inset:0 auto auto ' + (s.left - box.left) + 'px;width:' + s.width + 'px;height:' + box.height + 'px';
    canvas.left = s.left - box.left;
    gl.viewport(0, 0, w, h);
  }
  function colors() {
    var c = getComputedStyle(front), light = document.documentElement.getAttribute('data-theme') === 'light';
    function rgb(n) { var v = parseInt(c.getPropertyValue(n).trim().slice(1), 16); return [(v >> 16) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]; }
    gl.uniform3fv(U.red, rgb('--wave')); gl.uniform3fv(U.amber, rgb('--ir'));
    gl.uniform3fv(U.veil, light ? [1, 1, 1] : [.02, .021, .026]); gl.uniform2f(U.dim, light ? .5 : .46, light ? .85 : .95);
  }

  // ---- which thing is under the circle ----
  function pick() {
    var best = -1, d = 1e9;
    THINGS.forEach(function (t, i) { var q = Math.hypot(t.mid[0] - to.x, (t.mid[1] - to.y) * 1.25); if (q < d) { d = q; best = i; } });
    if (best === cur || (cur >= 0 && d > 190)) return;
    var was = THINGS[cur], t = THINGS[best];
    if (was) { was.li.classList.remove('on'); was.btn.setAttribute('aria-pressed', 'false'); was.screen.classList.remove('on'); }
    cur = best;
    t.li.classList.add('on'); t.btn.setAttribute('aria-pressed', 'true'); t.screen.classList.add('on');
    t.clock = less.matches || t.show > .05 ? Math.max(t.clock, 2.6) : 1.1;      // its first ring is already on its way
    tag.firstChild.textContent = t.name; tag.lastChild.textContent = t.band; tag.classList.toggle('ir', t.id === 'tv');
    place();
  }
  function place() {
    if (cur < 0) return;
    var t = THINGS[cur], q = tall ? t.tall : t.wide;
    tag.style.transform = 'translate(' + (t.mid[0] + q[0]) / k + 'px,' + (t.mid[1] + q[1]) / k + 'px)';
  }
  function aim(i) { var t = THINGS[i], q = t.aim || [0, 0]; to.x = t.mid[0] + q[0]; to.y = t.mid[1] + q[1]; }
  function go(i) { byHand = true; left = scrollY; aim(i); pick(); wake(); }

  // ---- drawing ----
  function draw() {
    front.style.setProperty('--x', lens.x / k + 'px'); front.style.setProperty('--y', lens.y / k + 'px'); front.style.setProperty('--r', lens.r / k + 'px');
    var p = k / ratio, at = [], on = [];
    [0, 1, 2, 4, 3].forEach(function (i) { var t = THINGS[i]; at.push(t.src[0], t.src[1]); on.push(t.show, t.clock); });
    gl.uniform2f(U.off, canvas.left * ratio, canvas.height); gl.uniform1f(U.k, p);
    gl.uniformMatrix3fv(U.inv, false, [INV[0][0], INV[1][0], INV[2][0], INV[0][1], INV[1][1], INV[2][1], INV[0][2], INV[1][2], INV[2][2]]);
    gl.uniform3f(U.lens, lens.x, lens.y, lens.r); gl.uniform1f(U.edge, edge);
    gl.uniform2fv(U.at, at); gl.uniform2fv(U.on, on);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function step(dt) {
    var near = cur < 0 ? 1e9 : Math.hypot(THINGS[cur].mid[0] + (THINGS[cur].aim ? 60 : 0) - to.x, THINGS[cur].mid[1] - to.y);
    var r = (tall ? 185 : 175) + (tall ? 75 : 95) * Math.max(0, 1 - near / 170), f = 1 - Math.exp(-dt * 11), g = 1 - Math.exp(-dt * 4.5);
    if (less.matches) f = g = 1;
    lens.x += (to.x - lens.x) * f; lens.y += (to.y - lens.y) * f; lens.r += (r - lens.r) * g;
    var moves = Math.abs(to.x - lens.x) + Math.abs(to.y - lens.y) + Math.abs(r - lens.r) > .4;
    THINGS.forEach(function (t, i) {
      var goal = i === cur ? 1 : 0; t.show += (goal - t.show) * (less.matches ? 1 : 1 - Math.exp(-dt * 7));
      if (Math.abs(goal - t.show) > .01) moves = true; else t.show = goal;
      if (!stopped && !less.matches) t.clock += dt;
    });
    return moves;
  }
  function tick(now) {
    frame = 0;
    var dt = Math.min(.05, (now - last) / 1000 || .016), gap = now - last; last = now;
    // a machine that cannot keep up gets a coarser canvas, once or twice
    if (gap < 200) { slow = slow * .95 + (gap > 24 ? .05 : 0); if (slow > .6 && ratio > .5) { ratio = Math.max(.5, ratio * .7); slow = 0; size(); } }
    var moves = step(dt); draw();
    if (seen && !document.hidden && (moves || (!stopped && !less.matches))) frame = requestAnimationFrame(tick);
  }
  function wake() { if (!frame && seen && !document.hidden) { last = performance.now() - 16; frame = requestAnimationFrame(tick); } }

  // ---- what moves the circle ----
  function point(e) { left = scrollY; to.x = (e.clientX - box.left) * k; to.y = (e.clientY - box.top) * k; byHand = true; pick(); wake(); }
  function fresh() { box = world.getBoundingClientRect(); }
  stage.addEventListener('pointerenter', fresh);
  // A finger that goes up or down is scrolling, and the circle goes on following the page. Only a tap, or a finger that
  // goes sideways, takes the circle; it goes back to the scrolling once the page has moved on a little.
  var finger = null, left = 0;
  stage.addEventListener('pointerdown', function (e) { fresh(); finger = e.pointerType === 'mouse' ? null : { x: e.clientX, y: e.clientY, drags: false }; });
  stage.addEventListener('pointermove', function (e) {
    if (e.pointerType !== 'mouse') {
      if (!finger) return;
      if (!finger.drags && Math.abs(e.clientX - finger.x) < 10 + Math.abs(e.clientY - finger.y)) return;
      finger.drags = true;
    }
    fresh(); point(e);
  });
  stage.addEventListener('click', function (e) { fresh(); point(e); });
  stage.addEventListener('pointercancel', function () { finger = null; });
  stage.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && cur >= 0) go(cur); });
  // on a phone the page scrolls by, and the circle goes from thing to thing, resting at each
  function scrolled() {
    if (byHand && tall && Math.abs(scrollY - left) > 90) byHand = false;
    if (!tall || byHand || !seen || less.matches) return;
    fresh();
    var a = innerHeight * .72, b = innerHeight * .1, mid = box.top + box.height * .3, x = Math.max(0, Math.min(.9999, (a - mid) / (a - b))) * 4;
    var i = Math.floor(x), f = Math.max(0, Math.min(1, (x - i - .3) / .4)), p = THINGS[order[i]].mid, q = THINGS[order[i + 1]].mid;
    f = f * f * (3 - 2 * f);
    to.x = p[0] + (q[0] - p[0]) * f; to.y = p[1] + (q[1] - p[1]) * f; pick(); wake();
  }
  addEventListener('scroll', scrolled, { passive: true });

  function start() { aim(1); pick(); lens.x = to.x; lens.y = to.y; lens.r = 120; }
  new IntersectionObserver(function (e) {
    seen = e[e.length - 1].isIntersecting;
    if (!seen) byHand = false; else { scrolled(); wake(); }
  }).observe(stage);
  document.addEventListener('visibilitychange', wake);
  document.addEventListener('themechange', function () { colors(); wake(); });
  if (less.addEventListener) less.addEventListener('change', function () { pause.hidden = less.matches; wake(); });
  pause.hidden = less.matches;
  pause.addEventListener('click', function () { stopped = !stopped; pause.textContent = stopped ? 'Start the waves' : 'Pause the waves'; wake(); });
  canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); front.classList.remove('live'); });
  canvas.addEventListener('webglcontextrestored', function () { if (build()) { colors(); size(); front.classList.add('live'); wake(); } });

  ratio = Math.min(1.5, window.devicePixelRatio || 1);
  front.classList.add('live');
  measure(); colors(); start();
  new ResizeObserver(function () { var i = cur; measure(); if (i >= 0) aim(i); scrolled(); wake(); }).observe(world);
})();
