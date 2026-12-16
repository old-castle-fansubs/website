// Opens gallery screenshots full size; arrow keys or buttons step through,
// Escape or a click on the backdrop closes.
(() => {
  const links = [...document.querySelectorAll("ul.screenshots a")];
  if (!links.length) return;

  const dialog = document.createElement("dialog");
  dialog.className = "lightbox";
  dialog.tabIndex = -1;
  dialog.innerHTML = `
    <img alt="">
    <button type="button" class="prev" aria-label="Previous screenshot">←</button>
    <button type="button" class="next" aria-label="Next screenshot">→</button>
    <button type="button" class="close" aria-label="Close">×</button>
    <p class="count" aria-live="polite"></p>`;
  document.body.append(dialog);
  const img = dialog.querySelector("img");
  const count = dialog.querySelector(".count");
  let current = 0;

  const show = (index) => {
    current = (index + links.length) % links.length;
    img.src = links[current].href;
    img.alt = links[current].querySelector("img").alt;
    count.textContent = `${current + 1} / ${links.length}`;
    // Warm the cache for the neighbours so stepping feels instant.
    for (const step of [-1, 1]) {
      new Image().src = links[(current + step + links.length) % links.length].href;
    }
  };

  links.forEach((link, index) =>
    link.addEventListener("click", (event) => {
      event.preventDefault();
      show(index);
      dialog.showModal();
      // Focus the dialog itself, not the first button, so no ring shows.
      dialog.focus();
    }),
  );
  dialog.querySelector(".prev").addEventListener("click", () => show(current - 1));
  dialog.querySelector(".next").addEventListener("click", () => show(current + 1));
  dialog.querySelector(".close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") show(current - 1);
    else if (event.key === "ArrowRight") show(current + 1);
    else return;
    event.preventDefault();
  });
})();
