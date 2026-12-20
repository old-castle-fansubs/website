// Snow, the way homepages did it in 1999: a hundred-odd characters drifting
// down the window on a timer. Skipped for people who ask for less motion.
(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }

  const FLAKES = 110;
  const CHARS = ["*", "❄", "·", "❅", "*"];
  const flakes = [];

  const layer = document.createElement("div");
  layer.className = "snow";
  layer.setAttribute("aria-hidden", "true");
  document.body.append(layer);

  const reset = (flake, top) => {
    flake.x = Math.random() * window.innerWidth;
    flake.y = top ? -20 : Math.random() * window.innerHeight;
    flake.speed = 1 + Math.random() * 2.2;
    flake.sway = Math.random() * Math.PI * 2;
    flake.el.style.fontSize = `${10 + Math.random() * 12}px`;
  };

  for (let i = 0; i < FLAKES; i++) {
    const el = document.createElement("span");
    el.textContent = CHARS[i % CHARS.length];
    layer.append(el);
    const flake = { el };
    reset(flake, false);
    flakes.push(flake);
  }

  const tick = () => {
    for (const flake of flakes) {
      flake.y += flake.speed;
      flake.sway += 0.02;
      if (flake.y > window.innerHeight + 20) {
        reset(flake, true);
      }
      const x = flake.x + Math.sin(flake.sway) * 20;
      flake.el.style.transform = `translate(${x}px, ${flake.y}px)`;
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();
