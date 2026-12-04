'use strict';
(() => {
 const stage = document.getElementById('cs-img');
 const caption = document.getElementById('cs-cap');
 const tabs = [...document.querySelectorAll('.cs-tab')];
 for (const tab of tabs) {
  tab.addEventListener('click', () => {
   for (const option of tabs) {
    option.classList.toggle('active', option === tab);
    option.setAttribute('aria-selected', String(option === tab));
   }
   stage.src = tab.dataset.src;
   stage.alt = tab.dataset.cap;
   stage.className = tab.dataset.fit === 'square' ? 'fit-square' : 'fit-wide';
   caption.textContent = tab.dataset.cap + ' Select the image to zoom.';
  });
 }

 const lightbox = document.getElementById('lightbox');
 const image = document.getElementById('lb-img');
 const description = document.getElementById('lb-cap');
 function openLightbox(thumb) {
  image.src = thumb.currentSrc || thumb.src;
  image.alt = thumb.alt;
  description.textContent = thumb.closest('figure')?.querySelector('figcaption')?.textContent.trim() || thumb.alt;
  lightbox.showModal();
 }
 document.addEventListener('click', (event) => {
  const thumb = event.target.closest('img[data-lightbox]') || event.target.closest('a')?.querySelector('img[data-lightbox]');
  if (!thumb || !lightbox?.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  openLightbox(thumb);
 });
 stage?.addEventListener('keydown', (event) => {
  if (!lightbox?.showModal || !['Enter', ' '].includes(event.key)) return;
  event.preventDefault();
  openLightbox(stage);
 });
 document.getElementById('lb-close')?.addEventListener('click', () => lightbox.close());
 lightbox?.addEventListener('click', (event) => { if (event.target === lightbox) lightbox.close(); });
})();
