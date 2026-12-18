window.__gbInitDetail = root => {
  // Detail sheet: opened by tapping the headline (no separate button),
  // closed via ×, backdrop click, and Esc (native <dialog> behavior).
  root.querySelectorAll('[data-detail-open]:not([data-gb-bound])').forEach(button => {
    const sheet = document.getElementById(button.dataset.detailOpen);
    if (!sheet) return;
    button.dataset.gbBound='1';
    button.addEventListener('click', () => sheet.showModal());
    button.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        sheet.showModal();
      }
    });
    sheet.querySelector('.detail-close').addEventListener('click', () => sheet.close());
    sheet.addEventListener('click', event => {
      const rect = sheet.getBoundingClientRect();
      if (event.target === sheet &&
          (event.clientX < rect.left || event.clientX > rect.right ||
           event.clientY < rect.top || event.clientY > rect.bottom)) {
        sheet.close();
      }
    });
    sheet.addEventListener('close', () => button.focus());
  });

  // Like button: one heart reaction per story, backed by /api/reactions.
  const liked = () => {
    try { return new Set(JSON.parse(localStorage.getItem('user_reactions') || '[]')); }
    catch (_) { return new Set(); }
  };
  root.querySelectorAll('.story-like:not([data-gb-bound])').forEach(button => {
    button.dataset.gbBound='1';
    const hash = button.dataset.hash;
    const count = button.querySelector('.story-like-count');
    const sync = on => {
      button.setAttribute('aria-pressed', String(on));
      button.setAttribute('aria-label', on ? 'いいねを取り消す' : 'いいね');
    };
    sync(liked().has(hash + '_heart'));
    fetch('/api/reactions', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({hashes: [hash]}),
    }).then(r => r.json()).then(data => {
      if (data && data[hash]) count.textContent = data[hash].heart || 0;
    }).catch(() => {});
    button.addEventListener('click', async () => {
      const set = liked();
      const key = hash + '_heart';
      const action = set.has(key) ? 'remove' : 'add';
      try {
        const response = await fetch('/api/react', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({url_hash: hash, reaction: 'heart', action}),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'failed');
        if (action === 'add') set.add(key); else set.delete(key);
        localStorage.setItem('user_reactions', JSON.stringify([...set]));
        count.textContent = data.count;
        sync(action === 'add');
      } catch (_) { /* Leave the button as-is when the API is unavailable. */ }
    });
  });

  // Recall cards: answer each question once, then show the correct option.
  root.querySelectorAll('.recall-card:not([data-gb-bound])').forEach(card => {
    card.dataset.gbBound='1';
    const questions = [...card.querySelectorAll('.recall-question')];
    const progress = card.querySelector('.recall-progress');
    let answered = 0;
    const bar = card.querySelector('.recall-progress-bar i');
    const update = () => { progress.textContent = answered + ' / ' + questions.length + '問回答済み' + (answered === questions.length ? ' — おつかれさま！' : ''); if (bar) bar.style.width = (answered / questions.length * 100) + '%'; };
    update();
    questions.forEach(question => {
      const answer = Number(question.dataset.answer);
      const buttons = [...question.querySelectorAll('.recall-choices button')];
      buttons.forEach((button, index) => {
        button.addEventListener('click', () => {
          buttons.forEach((b, i) => {
            b.disabled = true;
            b.classList.toggle('right', i === answer);
            b.classList.toggle('wrong', i === index && i !== answer);
          });
          answered += 1;
          update();
        });
      });
    });
  });
};
window.__gbInitDetail(document);
