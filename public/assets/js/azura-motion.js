(() => {
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const saveData = navigator.connection?.saveData || /(^|-)2g$/.test(navigator.connection?.effectiveType || '');
  const hero = document.querySelector('.elementor-element-cf6720d');
  const guide = document.querySelector('.azura-invest-guide');
  const find = selector => document.querySelector(selector);

  document.querySelectorAll('.elementor-invisible').forEach(node => node.classList.remove('elementor-invisible'));
  for (const node of document.querySelectorAll('[data-settings*="motion_fx_"]')) {
    try {
      const settings = JSON.parse(node.dataset.settings);
      for (const key of Object.keys(settings)) if (key.startsWith('motion_fx_')) delete settings[key];
      node.dataset.settings = JSON.stringify(settings);
    } catch { /* Leave unrelated Elementor settings intact. */ }
  }


  // Use the browser's own scrolling for wheel, touch and in-page navigation.
  const visible = element => element?.getClientRects().length > 0;
  const targets = {
    'overview-d': 'overview', 'design': 'design', 'features-d': 'features',
    'units': 'features', 'annual-ROI': 'calculator', 'calculator': 'calculator',
    'location': 'location', 'vision': 'vision', 'payment': 'payment'
  };
  function targetFor(id, key = targets[id]) {
    if (key) {
      const replacement = [...document.querySelectorAll('.scroll-target-' + key)].find(visible);
      if (replacement) return replacement;
    }
    const match = document.getElementById(id);
    return visible(match) ? match : null;
  }
  function go(target, animate = true) {
    target.closest('details')?.setAttribute('open', '');
    const gap = Number.parseInt(getComputedStyle(root).getPropertyValue('--azura-header-clearance'), 10) || 76;
    const top = target.getBoundingClientRect().top + scrollY - gap;
    window.scrollTo({top, behavior:animate && !reduce.matches ? 'smooth' : 'instant'});
  }

  const toggle = document.getElementById('menu-toggle');
  const trigger = find('.menu-wrapper .hamburger');
  const menu = document.getElementById('azura-primary-menu');
  let open = false;
  let returnY = 0;
  let lastScrolled;
  function syncHeader() {
    const scrolled = (open ? returnY : scrollY) > 40;
    if (lastScrolled === scrolled) return;
    lastScrolled = scrolled;
    document.body.classList.toggle('azura-scrolled', scrolled);
  }
  addEventListener('scroll', syncHeader, {passive:true});
  syncHeader();

  function setMenu(next, focusTrigger = false) {
    if (!toggle || !trigger || !menu) return;
    toggle.checked = next;
    trigger.setAttribute('aria-expanded', String(next));
    trigger.setAttribute('aria-label', next ? 'Close navigation menu' : 'Open navigation menu');
    menu.setAttribute('aria-hidden', String(!next));
    menu.inert = !next;
    if (open !== next) {
      open = next;
      root.classList.toggle('azura-menu-open', next);
      if (next) {
        returnY = scrollY;
        document.body.style.top = -returnY + 'px';
        document.body.classList.add('azura-scroll-lock');
        menu.querySelector('.menu-link')?.focus({preventScroll:true});
      } else {
        document.body.classList.remove('azura-scroll-lock');
        document.body.style.top = '';
        window.scrollTo({top:returnY,behavior:'instant'});
      }
    }
    if (focusTrigger) trigger.focus({preventScroll:true});
  }
  if (toggle && trigger && menu) {
    setMenu(false);
    trigger.addEventListener('click', event => {
      event.preventDefault();
      setMenu(!open);
    });
    trigger.addEventListener('keydown', event => {
      if (!['Enter',' '].includes(event.key)) return;
      event.preventDefault();
      setMenu(!open);
    });
    toggle.addEventListener('change', () => setMenu(toggle.checked));
    document.querySelectorAll('[data-menu-close]').forEach(button => button.addEventListener('click', event => {
      event.preventDefault();
      setMenu(false, true);
    }));
    document.addEventListener('keydown', event => {
      if (!open) return;
      if (event.key === 'Escape') setMenu(false, true);
      if (event.key !== 'Tab') return;
      const links = [trigger, ...menu.querySelectorAll('a[href],button:not([disabled])')].filter(visible);
      const index = links.indexOf(document.activeElement);
      if ((index < 0 || index === links.length-1 && !event.shiftKey) || index === 0 && event.shiftKey) {
        event.preventDefault();
        links[event.shiftKey ? links.length-1 : 0]?.focus({preventScroll:true});
      }
    });
  }
  const founder = find('[data-azura-founder-video]');
  document.addEventListener('click', event => {
    const anchor = event.target.closest?.('a[href]');
    if (!anchor || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || anchor.hasAttribute('download')) return;
    const url = new URL(anchor.href);
    if (url.origin !== location.origin || url.pathname !== location.pathname || !url.hash || anchor.target === '_blank') return;
    const id = url.hash.slice(1);
    const target = targetFor(id, anchor.dataset.target);
    if (!target) return;
    event.preventDefault();
    if (open) setMenu(false);
    if (url.hash !== location.hash) history.pushState(null, '', url.hash);
    go(target);
    if (id === 'azura-invest-enquiry' || id === 'content') target.focus({preventScroll:true});
    if (id === 'founder-story-video') founder?.play().catch(() => {});
  });
  function followHash() {
    if (!location.hash) return;
    const target = targetFor(location.hash.slice(1));
    if (target) go(target, false);
  }
  addEventListener('hashchange', followHash);
  if (location.hash) requestAnimationFrame(followHash);

  // Let people start the founder film themselves and avoid decoding it during scrolling.
  const sound = find('[data-azura-founder-sound]');
  if (founder && sound) {
    function updateLabel() {
      const label = founder.muted ? 'Play with sound' : 'Turn sound off';
      sound.setAttribute('aria-label', label);
      sound.setAttribute('aria-pressed', String(!founder.muted));
      sound.querySelector('span').textContent = label;
    }
    sound.addEventListener('click', () => {
      const paused = founder.paused;
      founder.muted = paused ? false : !founder.muted;
      if (founder.ended) founder.currentTime = 0;
      if (paused) founder.play().catch(() => {});
      updateLabel();
    });
    founder.addEventListener('volumechange', updateLabel);
    updateLabel();
  }

  const video = find('[data-azura-hero-video]');
  if (video) {
    video.removeAttribute('autoplay');
    const phone = matchMedia('(max-width: 767px)');
    let near = false;
    let armed = false;
    let armedTimer;
    function syncVideo() {
      if (!armed || !near || reduce.matches || saveData || document.hidden) {
        if (!video.paused) video.pause();
        if (reduce.matches) video.classList.remove('azura-video-ready');
        return;
      }
      if (!video.getAttribute('src')) {
        const src = phone.matches ? video.dataset.azuraVideoPhone : video.dataset.azuraVideoDesktop;
        const fallback = video.dataset.src;
        if (!src && !fallback) return;
        video.src = src || fallback;
      }
      video.play().catch(() => {});
    }
    video.addEventListener('playing', () => {
      const show = () => {
        if (!reduce.matches && !video.paused) video.classList.add('azura-video-ready');
      };
      if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(show);
      else requestAnimationFrame(show);
    });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => {
        near = entry.isIntersecting && entry.intersectionRatio > 0.3;
        syncVideo();
      }, {threshold:[0,0.31,0.6]}).observe(hero || video);
    }
    function armVideo() {
      if (armedTimer || armed) return;
      armedTimer = setTimeout(() => {
        armed = true;
        if ('requestIdleCallback' in window) requestIdleCallback(syncVideo,{timeout:450});
        else syncVideo();
      }, phone.matches ? 1200 : 400);
    }
    if (document.readyState === 'complete') armVideo();
    else addEventListener('load', armVideo, {once:true});
    reduce.addEventListener('change', syncVideo);
    document.addEventListener('visibilitychange', syncVideo);
  }

  // Each element becomes more legible in place and animates once. It is visible even without JavaScript.
  if ('IntersectionObserver' in window && !reduce.matches) {
    const observer = new IntersectionObserver(entries => {
      for (const {target,isIntersecting} of entries) {
        if (!isIntersecting) continue;
        observer.unobserve(target);
        if (reduce.matches || target.contains(document.activeElement)) continue;
        target.classList.add('azura-revealed');
      }
    }, {threshold:.2,rootMargin:'0px 0px -32px 0px'});
    const selector = guide ? '.azura-invest-guide h2, .azura-invest-guide figure' :
      'main h2, main .azura-invest-q, main .azura-invest figure';
    document.querySelectorAll(selector).forEach(element => {
      if (visible(element) && element.getBoundingClientRect().top >= innerHeight && !element.closest('[data-settings*="carousel"]')) observer.observe(element);
    });
  }

  for (const frame of document.querySelectorAll('.azura-invest-enquiry iframe')) {
    if (!frame.src.includes('leadconnectorhq.com')) continue;
    frame.setAttribute('title','Azura villa enquiry form');
  }

  // Highlight milestones as they become readable without measuring layout on every scroll event.
  const footerBooking = find('.azura-footer-body');
  if ('IntersectionObserver' in window && footerBooking) {
    new IntersectionObserver(([entry]) => {
      root.classList.toggle('azura-footer-in-view', entry.isIntersecting && entry.intersectionRatio >= .25);
    }, {threshold:[0,.25]}).observe(footerBooking);
  }

  const stages = [...document.querySelectorAll('.step, .step-desktop')];
  if ('IntersectionObserver' in window && stages.length) {
    const encountered = new IntersectionObserver(entries => {
      for (const {target,isIntersecting} of entries) {
        if (!isIntersecting) continue;
        target.classList.add('active');
        encountered.unobserve(target);
        const group = target.closest('#stepsWrapper, .stepper-container-desktop');
        const fill = group?.querySelector('#progressFill, #progressFillDesktop');
        const count = group?.querySelectorAll('.step, .step-desktop').length;
        if (fill && count) fill.style.setProperty('--azura-milestones', group.querySelectorAll('.active.step, .active.step-desktop').length / count);
      }
    }, {threshold:.35,rootMargin:'0px 0px -30px 0px'});
    stages.forEach(stage => encountered.observe(stage));
  }
})();
