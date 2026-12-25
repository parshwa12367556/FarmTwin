// Real-time dashboard updates (simulated). Replace with backend API calls when available.
(function () {
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const rnd = (delta) => (Math.random() * 2 - 1) * delta;

  let temp = 28.4, hum = 67, sm = 34, ph = 6.5, ec = 1.2;
  let z = [23, 36, 41, 38];
  let irr = 70, bat = 78;

  function tick() {
    temp = clamp(temp + rnd(0.3), 20, 35);
    hum = clamp(hum + rnd(1.0), 40, 90);
    sm = clamp(sm + rnd(1.5), 10, 60);
    ph = clamp(ph + rnd(0.05), 5.5, 7.5);
    ec = clamp(ec + rnd(0.05), 0.5, 2.0);
    z = z.map((v, i) => clamp(v + rnd(i === 0 ? 1.2 : 0.8), 10, 60));

    document.getElementById('temp').textContent = temp.toFixed(1) + ' °C';
    document.getElementById('hum').textContent = Math.round(hum) + ' %';
    document.getElementById('sm').textContent = Math.round(sm) + ' %';
    document.getElementById('ph').textContent = ph.toFixed(1);
    document.getElementById('ec').textContent = ec.toFixed(1) + ' dS/m';

    document.getElementById('z1m').textContent = Math.round(z[0]);
    document.getElementById('z2m').textContent = Math.round(z[1]);
    document.getElementById('z3m').textContent = Math.round(z[2]);
    document.getElementById('z4m').textContent = Math.round(z[3]);

    irr = clamp(irr + rnd(2), 30, 95);
    bat = clamp(bat + rnd(0.5), 20, 100);
    document.getElementById('irrProgress').style.width = irr.toFixed(0) + '%';
    document.getElementById('battery').textContent = Math.round(bat);
    document.getElementById('batProgress').style.width = bat.toFixed(0) + '%';
  }

  setInterval(tick, 2000);
})();
PYEOF
echo done