(function () {
  var cv = document.getElementById('bodyfx');
  if (!cv) return;

  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var CW = 680, CH = 1140;
  cv.width = CW * dpr;
  cv.height = CH * dpr;

  var g = cv.getContext('2d');
  var S = 0.56;
  var OX = 30;
  var OY = 16;

  var seed = 13;
  function R(a, b) {
    seed = (seed * 16807) % 2147483647;
    return a + ((b - a) * seed) / 2147483647;
  }
  function P(d) { return new Path2D(d); }

  // Side-profile human upper-body silhouette (facing right)
  var skinD = 'M100 2020C82 1780 92 1540 132 1345C122 1150 152 960 262 880C332 840 420 840 442 760C462 700 452 640 422 580C372 500 346 420 356 330C372 162 482 65 620 62C768 65 870 170 892 300C904 348 900 370 916 390C942 425 975 440 965 465C950 480 925 478 925 495C945 515 930 530 915 537C945 550 930 575 915 580C925 610 920 660 870 675C830 685 800 685 775 705C750 740 750 800 765 860C782 904 862 934 902 1002C982 1132 1030 1300 1040 1450C1030 1580 990 1680 990 1800L1035 2020Z';
  var skin = P(skinD);

  var lungFD = 'M625 942C560 970 525 1080 500 1200C470 1340 470 1440 490 1500C505 1545 540 1555 590 1545C700 1520 790 1500 805 1450C840 1340 850 1240 830 1170C790 1070 700 960 625 942Z';
  var lungBD = 'M815 975C880 990 940 1110 970 1210C1010 1300 1045 1420 1030 1520C1010 1550 980 1550 965 1520C960 1380 920 1240 870 1150C830 1080 805 1010 815 975Z';
  var lungF = P(lungFD);
  var lungB = P(lungBD);

  var tubes = [
    'M625 930C612 840 612 740 650 660C680 590 700 530 775 522',
    'M622 780C610 660 570 580 470 560',
    'M650 665C735 650 710 560 800 540C840 533 870 545 885 540',
    'M625 930C640 990 690 1040 700 1120C720 1210 790 1260 790 1360',
    'M660 1040C620 1090 570 1110 545 1210',
    'M700 1150C650 1210 660 1300 590 1380'
  ];

  var veins = [
    'M430 870C300 930 220 1100 200 1350C180 1600 200 1800 170 2020',
    'M500 880C560 1000 470 1150 420 1350C380 1550 420 1800 300 2020',
    'M470 700C480 800 560 830 570 900',
    'M400 560C390 400 450 200 640 110C780 90 860 200 870 320',
    'M520 340C560 250 660 300 640 380C620 450 520 440 520 340',
    'M850 1150C800 1400 960 1500 930 2020',
    'M250 1300C330 1600 250 1750 330 2020',
    'M300 1780C500 1700 650 1900 900 1650'
  ];

  var ribs = [
    'M565 1035C690 1055 835 1090 935 1135',
    'M530 1125C680 1150 855 1190 975 1235',
    'M505 1225C675 1255 875 1295 1005 1340',
    'M495 1330C670 1365 875 1400 1015 1440',
    'M510 1435C675 1465 865 1495 995 1525'
  ];

  var hues = [325, 285, 215, 195, 40, 140, 25];

  function makeLayer() {
    var c = document.createElement('canvas');
    c.width = cv.width;
    c.height = cv.height;
    var x = c.getContext('2d');
    x.setTransform(S * dpr, 0, 0, S * dpr, OX * dpr, OY * dpr);
    return [c, x];
  }

  function strokeGlow(x, d, colour, w, blur) {
    x.strokeStyle = colour;
    x.lineWidth = w;
    x.shadowColor = colour;
    x.shadowBlur = blur;
    x.lineCap = 'round';
    x.stroke(typeof d === 'string' ? P(d) : d);
    x.shadowBlur = 0;
  }

  function drawFlower(x, cx, cy, r, h, glow, leaves) {
    x.save();
    x.translate(cx, cy);
    x.rotate(R(0, 6.28));
    if (leaves) {
      for (var k = 0; k < 3; k++) {
        x.rotate(2.1);
        x.fillStyle = 'hsl(' + R(95, 155) + ', 45%, 26%)';
        x.beginPath();
        x.ellipse(r * 1.28, 0, r * 0.78, r * 0.27, 0, 0, 6.284);
        x.fill();
      }
    }
    x.shadowColor = 'hsl(' + h + ', 100%, 62%)';
    x.shadowBlur = glow;
    var petals = r > 30 ? 9 : 5;
    var rings = r > 30 ? 3 : 1;
    for (var ring = 0; ring < rings; ring++) {
      for (var i = 0; i < petals; i++) {
        x.rotate(6.283 / petals + ring * 0.12);
        var s = r * (1 - ring * 0.26);
        var gr = x.createLinearGradient(0, 0, s, 0);
        gr.addColorStop(0, 'hsl(' + h + ', 92%, ' + (glow ? 88 : 26) + '%)');
        gr.addColorStop(1, 'hsl(' + h + ', 84%, ' + (glow ? 56 : 42) + '%)');
        x.fillStyle = gr;
        x.beginPath();
        x.ellipse(s * 0.54, 0, s * 0.54, s * (r > 30 ? 0.23 : 0.36), 0, 0, 6.284);
        x.fill();
      }
    }
    x.fillStyle = '#ffe8a6';
    x.beginPath();
    x.arc(0, 0, r * 0.16, 0, 6.284);
    x.fill();
    x.restore();
  }

  // 1) Base Glass Body + Botanical Flora Layer
  var base = makeLayer(), b = base[1];
  var bodyGrad = b.createLinearGradient(100, 120, 1040, 1800);
  bodyGrad.addColorStop(0, 'rgba(18, 22, 68, 0.92)');
  bodyGrad.addColorStop(0.55, 'rgba(10, 16, 52, 0.94)');
  bodyGrad.addColorStop(1, 'rgba(28, 20, 82, 0.9)');
  b.fillStyle = bodyGrad;
  b.fill(skin);

  b.save();
  b.clip(skin);

  // Subtle internal ribcage arcs
  ribs.forEach(function (d) {
    strokeGlow(b, d, 'rgba(160, 192, 255, 0.16)', 5, 6);
  });

  // Intertwined botanical vines & vascular stems
  veins.forEach(function (d, i) {
    for (var k = 0; k < 4; k++) {
      b.save();
      b.translate(k * 12 - 18, R(-8, 8));
      strokeGlow(b, d, 'hsla(' + [285, 322, 34, 215][(i + k) % 4] + ', 84%, 58%, 0.48)', R(2, 6), 10);
      b.restore();
    }
  });

  // Dense micro-flora inside body
  for (var i = 0; i < 760; i++) {
    b.globalAlpha = 0.58;
    var fx = R(100, 1040), fy = R(70, 1980);
    if (b.isPointInPath(skin, fx * S + OX, fy * S + OY)) {
      drawFlower(b, fx, fy, R(5, 16), R(0, 1) < 0.55 ? R(20, 42) : hues[i % 7], 0, false);
    }
  }
  b.globalAlpha = 1;

  // Mid-sized arm, torso, and cranial flowers
  for (i = 0; i < 68; i++) {
    drawFlower(
      b,
      i < 34 ? R(165, 470) : R(230, 880),
      i < 34 ? R(900, 1780) : R(1560, 1940),
      R(14, 29),
      hues[i % 7],
      i % 3 ? 0 : 14,
      true
    );
  }
  for (i = 0; i < 26; i++) {
    drawFlower(b, R(440, 800), R(130, 420), R(10, 23), hues[i % 7], (i % 2) * 12, true);
  }
  b.restore();

  // Signature hero blossoms (shoulder lotus, arm hydrangeas, cranial blooms)
  [
    [300, 935, 76, 322],
    [305, 1190, 68, 268],
    [385, 1215, 52, 275],
    [435, 745, 42, 212],
    [485, 550, 34, 52],
    [540, 450, 38, 132],
    [640, 1640, 44, 292],
    [500, 1720, 32, 218],
    [205, 1865, 32, 312],
    [740, 128, 38, 285],
    [590, 200, 26, 202],
    [215, 1165, 26, 195]
  ].forEach(function (f) {
    drawFlower(b, f[0], f[1], f[2], f[3], 24, true);
  });

  // Ear & jawline glass detail
  strokeGlow(b, 'M525 325C555 265 630 285 620 365C608 430 535 425 525 325Z', 'rgba(165, 190, 255, 0.28)', 3, 8);

  // Fresnel iridescent glass rim
  strokeGlow(b, skin, 'rgba(110, 155, 255, 0.88)', 7, 28);
  strokeGlow(b, skin, 'rgba(255, 185, 255, 0.58)', 2.2, 8);
  b.save();
  b.translate(12, 6);
  b.clip(skin);
  strokeGlow(b, skin, 'rgba(205, 85, 255, 0.34)', 15, 18);
  b.restore();

  // 2) Volumetric Glowing Lungs & Trachea Layer
  var lungs = makeLayer(), l = lungs[1];
  [lungB, lungF].forEach(function (p) {
    var gr = l.createRadialGradient(670, 1265, 25, 670, 1265, 420);
    gr.addColorStop(0, 'rgba(130, 62, 198, 0.56)');
    gr.addColorStop(0.55, 'rgba(255, 108, 214, 0.78)');
    gr.addColorStop(1, 'rgba(255, 175, 225, 0.86)');
    l.fillStyle = gr;
    l.shadowColor = '#ff54d4';
    l.shadowBlur = 42;
    l.fill(p);
    l.shadowBlur = 0;

    l.save();
    l.clip(p);
    for (var k = 0; k < 1200; k++) {
      l.fillStyle = 'hsl(' + hues[k % 7] + ', 100%, ' + R(66, 94) + '%)';
      l.beginPath();
      l.arc(R(470, 1050), R(940, 1560), R(1, 3.8), 0, 6.284);
      l.fill();
    }
    l.restore();
    strokeGlow(l, p, '#ffc8f5', 4, 18);
  });

  tubes.forEach(function (d, i) {
    strokeGlow(l, d, i < 3 ? '#ff4fd0' : 'rgba(155, 232, 130, 0.84)', i ? 8 : 24, 22);
  });

  // Live animated data
  var sparks = [];
  for (i = 0; i < 95; i++) {
    sparks.push([R(490, 830), R(980, 1520), R(2, 5.5), R(0, 6.28), hues[i % 7]]);
  }

  var coral = [];
  for (i = 0; i < 54; i++) {
    coral.push([R(368, 416) + (i % 9 ? 0 : -16), R(258, 408), R(3.2, 5.6), R(0, 6.28)]);
  }

  var svgPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  var routes = tubes.slice(0, 4).map(function (d) {
    svgPath.setAttribute('d', d);
    var len = svgPath.getTotalLength(), pts = [];
    for (var k = 0; k <= 64; k++) pts.push(svgPath.getPointAtLength((len * k) / 64));
    return pts;
  });

  var pointer = { x: 0.5, y: 0.5, active: false };
  var winEl = cv.parentElement;
  if (winEl && !still) {
    winEl.addEventListener('pointermove', function (e) {
      var rect = winEl.getBoundingClientRect();
      pointer.x = (e.clientX - rect.left) / rect.width;
      pointer.y = (e.clientY - rect.top) / rect.height;
      pointer.active = true;
    });
    winEl.addEventListener('pointerleave', function () {
      pointer.active = false;
    });
  }

  function dot(x, y, r, c) {
    g.fillStyle = c;
    g.shadowColor = c;
    g.shadowBlur = 16;
    g.beginPath();
    g.arc(x, y, r, 0, 6.284);
    g.fill();
  }

  function frame(ms) {
    var t = still ? 1.1 : ms / 1000;
    var breath = 1 + 0.036 * Math.sin(t * 1.28);
    var px = pointer.active ? (pointer.x - 0.5) * 8 : 0;
    var py = pointer.active ? (pointer.y - 0.5) * 8 : 0;

    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, CW, CH);

    // Draw base glass body & flora
    g.drawImage(base[0], 0, 0, CW, CH);

    // Breathing glowing lungs
    var lungCx = 700 * S + OX;
    var lungCy = 1250 * S + OY;
    g.save();
    g.translate(lungCx, lungCy);
    g.scale(breath, breath);
    g.translate(-lungCx, -lungCy);
    g.globalAlpha = 0.86 + 0.14 * Math.sin(t * 1.28);
    g.drawImage(lungs[0], 0, 0, CW, CH);
    g.restore();

    // Additive bioluminescent animations
    g.setTransform(S * dpr, 0, 0, S * dpr, (OX + px * 0.45) * dpr, (OY + py * 0.45) * dpr);
    g.globalCompositeOperation = 'lighter';

    // Pulsing shoulder lotus core & occipital amber coral
    var lotusPulse = 0.55 + 0.45 * Math.sin(t * 1.9);
    g.globalAlpha = lotusPulse * 0.75;
    dot(300, 935, 16 + 4 * lotusPulse, '#ff77e1');

    coral.forEach(function (c) {
      g.globalAlpha = 0.45 + 0.55 * Math.sin(t * 2.4 + c[3]);
      dot(c[0], c[1], c[2], '#ffa326');
    });

    // Twinkling lung stardust
    sparks.forEach(function (s) {
      g.globalAlpha = Math.max(0, Math.sin(t * 2.2 + s[3]));
      dot(s[0], s[1], s[2], s[3] > 4.2 ? '#fff4ff' : 'hsl(' + s[4] + ', 100%, 76%)');
    });

    // Oxygen / neural energy pulses flowing through trachea & vessels
    routes.forEach(function (pts, i) {
      for (var k = 0; k < 7; k++) {
        var idx = Math.max(0, Math.floor((t * 19 + i * 16) % 65) - k * 2);
        var p = pts[idx];
        g.globalAlpha = (1 - k / 7) * 0.92;
        dot(p.x, p.y, 9 - k * 1.05, '#ff9ef2');
      }
    });

    // Rising ambient bioluminescent spores
    for (var j = 0; j < 30; j++) {
      g.globalAlpha = 0.42 + 0.45 * Math.sin(t * 1.4 + j);
      var sx = 120 + ((j * 137) % 900) + px * 0.8;
      var sy = 1940 - ((t * (15 + (j % 5) * 6) + j * 211) % 1880) + py * 0.8;
      dot(sx, sy, 2 + (j % 3), 'hsl(' + hues[j % 7] + ', 100%, 72%)');
    }

    // Subtle cursor-following bioluminescent aura
    if (pointer.active) {
      var mx = (pointer.x * CW - OX) / S;
      var my = (pointer.y * CH - OY) / S;
      var aura = g.createRadialGradient(mx, my, 10, mx, my, 180);
      aura.addColorStop(0, 'rgba(110, 210, 255, 0.22)');
      aura.addColorStop(0.5, 'rgba(220, 95, 255, 0.08)');
      aura.addColorStop(1, 'rgba(0, 0, 0, 0)');
      g.globalAlpha = 1;
      g.fillStyle = aura;
      g.beginPath();
      g.arc(mx, my, 180, 0, 6.284);
      g.fill();
    }

    g.globalAlpha = 1;
    g.globalCompositeOperation = 'source-over';

    if (!still) requestAnimationFrame(frame);
  }

  requestAnimationFrame(frame);
})();
