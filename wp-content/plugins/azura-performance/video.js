// The poster paints first. Load only the background film that fits this screen.
(() => {
  const video = document.querySelector("[data-azura-video-desktop]");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const connection = navigator.connection;
  if (!video || motion.matches || connection?.saveData || /(^|-)2g$/.test(connection?.effectiveType || "")) return;

  const start = () => {
    if (video.getAttribute("src") || motion.matches || video.getBoundingClientRect().bottom <= 0 || document.hidden) return;
    const mobile = matchMedia("(max-width: 767px)").matches;
    video.src = mobile ? video.dataset.azuraVideoPhone : video.dataset.azuraVideoDesktop;
    video.play().catch(() => {});
  };
  const afterFirstPaint = () => {
    if ("requestIdleCallback" in window) {
      requestIdleCallback(start, { timeout: 700 });
    } else {
      setTimeout(start, 300);
    }
  };
  if (document.readyState === "complete") {
    afterFirstPaint();
  } else {
    window.addEventListener("load", afterFirstPaint, { once: true });
    // A slow third-party frame should not be able to hold the background forever.
    setTimeout(start, 1800);
  }
})();
