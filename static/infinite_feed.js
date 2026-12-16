(() => {
  // Infinite scroll: append older archived articles as the reader nears
  // the end of the feed. Scroll behavior itself lives in vertical_feed.js
  // and is not touched here; this only adds cards to the same feed.
  const feed = document.querySelector('main[data-story-feed]');
  if (!feed || feed.dataset.feedHasMore !== '1') return;
  let loaded = Number(feed.dataset.feedLoaded || 0);
  let hasMore = true;
  let loading = false;

  const showEnd = () => {
    if (feed.querySelector('.feed-end')) return;
    const end = document.createElement('article');
    end.className = 'feed-end';
    end.innerHTML = '<div class="count">ここまで</div>' +
      '<h1>保存されている記事は以上です</h1>' +
      '<nav aria-label="記事の操作"><a class="original-link" href="/articles">一覧で読む ↗</a></nav>';
    feed.append(end);
  };

  const initAppended = () => {
    window.__gbInitCards?.(feed);
    window.__gbInitTermQuizzes?.(feed);
    window.__gbInitDetail?.(feed);
    window.__gbInitStoryActions?.(feed);
  };

  const loadMore = async () => {
    if (loading || !hasMore) return;
    loading = true;
    try {
      const response = await fetch('/api/feed?offset=' + loaded, {
        headers: {'X-Requested-With': 'fetch'},
      });
      if (!response.ok) throw new Error('feed ' + response.status);
      const html = await response.text();
      const nextLoaded = Number(response.headers.get('X-Feed-Loaded'));
      hasMore = response.headers.get('X-Feed-Has-More') === '1';
      if (html.trim()) {
        const holder = document.createElement('template');
        holder.innerHTML = html;
        feed.append(holder.content);
        initAppended();
      }
      if (Number.isFinite(nextLoaded) && nextLoaded > loaded) loaded = nextLoaded;
      else hasMore = false;
      if (!hasMore) showEnd();
    } catch (_) {
      // Leave the feed as-is; the next scroll near the end retries.
    } finally {
      loading = false;
    }
  };

  const nearEnd = () =>
    feed.scrollTop + feed.clientHeight * 6 >= feed.scrollHeight;

  feed.addEventListener('scroll', () => { if (nearEnd()) loadMore(); }, {passive: true});
  if (nearEnd()) loadMore();
})();
