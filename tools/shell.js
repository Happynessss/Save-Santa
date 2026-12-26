const canvas = document.getElementById('canvas');
const loader = document.getElementById('loading');
const fullscreen = document.getElementById('fullscreen');
fullscreen.addEventListener('click', async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
    canvas.focus();
  } catch { fullscreen.textContent = 'Полный экран недоступен'; }
});
const ready = new MutationObserver(() => {
  if (canvas.width >= 960 && canvas.height >= 540) {
    loader.hidden = true;
    canvas.setAttribute('aria-label', 'Save Santa. Enter: старт. Space: прыжок. Down: присесть. P: пауза.');
    ready.disconnect();
    canvas.focus();
  }
});
ready.observe(canvas, { attributes: true, attributeFilter: ['width', 'height'] });
window.addEventListener('keydown', (event) => {
  if (['Space','ArrowUp','ArrowDown'].includes(event.code) && !event.ctrlKey && !event.metaKey) event.preventDefault();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) window.dispatchEvent(new Event('blur'));
});
