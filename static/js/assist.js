/* Source finder for doctors. Calls our own server, which talks to PubMed / MedlinePlus. */
(function () {
  document.querySelectorAll('[data-assist]').forEach((panel) => {
    const url = panel.dataset.assistUrl;
    const input = panel.querySelector('[data-assist-query]');
    const button = panel.querySelector('[data-assist-search]');
    const status = panel.querySelector('[data-assist-status]');
    const results = panel.querySelector('[data-assist-results]');
    const target = document.getElementById(panel.dataset.assistTarget || '');
    const seed = document.getElementById(panel.dataset.assistSeed || '');

    if (seed && !input.value) input.value = seed.value;

    function el(tag, cls, text) {
      const node = document.createElement(tag);
      if (cls) node.className = cls;
      if (text) node.textContent = text;
      return node;
    }

    async function search() {
      status.textContent = 'Searching…';
      results.replaceChildren();
      button.disabled = true;
      try {
        const res = await fetch(url + '?q=' + encodeURIComponent(input.value), { credentials: 'same-origin' });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Search failed.');
        status.textContent = data.sources.length
          ? data.sources.length + ' source' + (data.sources.length === 1 ? '' : 's') + ' found for "' + data.query + '".'
          : 'No sources found. Try different words.';
        data.sources.forEach((s) => {
          const li = el('li', 'rounded-xl border border-slate-200 bg-white p-3 text-sm');
          li.appendChild(el('span', 'mb-1 inline-block rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700', s.type));
          const link = el('a', 'block font-semibold text-sky-800 underline', s.title);
          link.href = s.url; link.target = '_blank'; link.rel = 'noopener noreferrer';
          li.appendChild(link);
          const meta = [s.authors, s.journal, s.year].filter(Boolean).join(' · ');
          if (meta) li.appendChild(el('p', 'text-xs text-slate-600', meta));
          if (s.summary) li.appendChild(el('p', 'mt-1 text-xs text-slate-600', s.summary));
          const actions = el('div', 'mt-2 flex flex-wrap gap-2');
          const copy = el('button', 'rounded-lg border border-slate-300 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50', 'Copy citation');
          copy.type = 'button';
          copy.addEventListener('click', async () => {
            try { await navigator.clipboard.writeText(s.citation); copy.textContent = 'Copied'; }
            catch (e) { copy.textContent = 'Copy failed'; }
          });
          actions.appendChild(copy);
          if (target) {
            const add = el('button', 'rounded-lg bg-sky-700 px-2 py-1 text-xs font-medium text-white hover:bg-sky-800', 'Add to sources');
            add.type = 'button';
            add.addEventListener('click', () => {
              target.value = (target.value ? target.value.replace(/\s+$/, '') + '\n' : '') + 'Source: ' + s.citation;
              add.textContent = 'Added';
            });
            actions.appendChild(add);
          }
          li.appendChild(actions);
          results.appendChild(li);
        });
      } catch (err) {
        status.textContent = err.message;
      } finally {
        button.disabled = false;
      }
    }

    button.addEventListener('click', search);
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); search(); } });
  });
})();
