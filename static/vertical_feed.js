/* One wheel gesture = one story. Touch uses the native vertical snap feed. */
(() => {
  const feed = document.querySelector('main[data-story-feed]');
  if (!feed) return;
  const stories = () => [...feed.querySelectorAll('article')];
  // Story transitions always animate, including visits with an old OFF preference.
  const immersive = feed.dataset.layout === 'immersive';
  // Give the media all space left by this story's actual headline and controls.
  // A fixed percentage leaves large gaps on tall phones and short headlines.
  let fitFrame = 0;
  const fitMedia = () => {
    cancelAnimationFrame(fitFrame);
    fitFrame = requestAnimationFrame(() => {
      for (const story of stories()) {
        const style = getComputedStyle(story);
        let contentHeight = 0;
        for (const child of story.children) {
          const css = getComputedStyle(child);
          if (css.display === 'none' || ['absolute', 'fixed'].includes(css.position)) continue;
          contentHeight += child.getBoundingClientRect().height + parseFloat(css.marginTop) + parseFloat(css.marginBottom);
        }
        const headerSpace = immersive ? document.querySelector('header').getBoundingClientRect().height + 14 : 0;
        const available = feed.clientHeight - contentHeight - parseFloat(style.paddingBottom) - 17 - headerSpace;
        const height = Math.max(120, Math.floor(available));
        if (story.style.getPropertyValue('--media-height') !== height + 'px') story.style.setProperty('--media-height', height + 'px');
      }
    });
  };
  const sizeObserver = new ResizeObserver(fitMedia);
  sizeObserver.observe(feed);
  const observeStories = root => root.querySelectorAll('article').forEach(story =>
    [...story.children].forEach(child => {
      if (child.matches('h1,nav,.credit,.count,.status,.thinking-teaser')) sizeObserver.observe(child);
    }));
  observeStories(feed);
  // Cards appended by infinite scroll get the same media fitting.
  new MutationObserver(records => {
    let added = false;
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType === 1 && node.matches('article')) { observeStories(node.parentNode); added = true; }
    }
    if (added) fitMedia();
  }).observe(feed, {childList: true});
  document.fonts?.ready.then(fitMedia);
  fitMedia();
  let locked = false, delta = 0;
  const current = list => list.reduce((best, story, i) =>
    Math.abs(story.offsetTop - feed.scrollTop) < Math.abs(list[best].offsetTop - feed.scrollTop) ? i : best, 0);
  const move = direction => {
    const list = stories();
    if (locked || !list.length) return;
    const from = current(list);
    const target = Math.max(0, Math.min(list.length - 1, from + direction));
    if (target === from) return;
    locked = true;
    const start = feed.scrollTop, end = list[target].offsetTop;
    // Native smooth scroll can be snapped immediately by the browser.
    // Temporarily release snapping and animate the whole viewport explicitly.
    feed.style.scrollSnapType = 'none';
    feed.style.scrollBehavior = 'auto';
    feed.classList.add('is-sliding');
    const started = performance.now();
    const slide = now => {
      const progress = Math.min(1, (now - started) / 480);
      const eased = progress < .5 ? 4 * progress ** 3 : 1 - (-2 * progress + 2) ** 3 / 2;
      feed.scrollTop = start + (end - start) * eased;
      if (progress < 1) requestAnimationFrame(slide);
      else {
        feed.scrollTop = end;
        feed.style.scrollSnapType = '';
        feed.style.scrollBehavior = '';
        feed.classList.remove('is-sliding');
        setTimeout(() => { locked = false; delta = 0; }, 100);
      }
    };
    requestAnimationFrame(slide);
  };
  window.addEventListener('wheel', event => {
    if (document.querySelector('.saved-stories-dialog[open]')) return;
    if (event.ctrlKey || event.target.closest('select,input,textarea') || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
    // Only hand the gesture to an inner panel while it can actually scroll
    // in this direction. A quiz that fits must never become a dead zone.
    const inner = event.target.closest('aside,.inline-quiz');
    if (inner && inner.scrollHeight > inner.clientHeight + 2) {
      const room = event.deltaY > 0
        ? inner.scrollTop + inner.clientHeight < inner.scrollHeight - 2
        : inner.scrollTop > 2;
      if (room) { delta = 0; return; }
    }
    event.preventDefault();
    if (locked) return;
    delta += event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? feed.clientHeight : 1);
    if (Math.abs(delta) >= 18) { const direction = Math.sign(delta); delta = 0; move(direction); }
  }, {passive: false});
  window.addEventListener('keydown', event => {
    if (document.querySelector('.saved-stories-dialog[open]')) return;
    if (event.target.closest('aside,button,a,input,select,textarea')) return;
    const direction = {ArrowDown: 1, PageDown: 1, ArrowUp: -1, PageUp: -1}[event.key];
    if (direction) { event.preventDefault(); move(direction); }
  });
})();
