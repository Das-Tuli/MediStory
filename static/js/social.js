/* Fetch API client for follows and private messages. All text is inserted with textContent (no HTML injection). */
(function () {
  const csrf = () => document.querySelector('meta[name="csrf-token"]').content;

  async function api(url, options) {
    const res = await fetch(url, Object.assign({ credentials: 'same-origin', headers: { 'X-CSRFToken': csrf() } }, options));
    let data = {};
    try { data = await res.json(); } catch (e) { /* non-JSON error page */ }
    if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    return data;
  }

  // ---- Follow buttons -------------------------------------------------------
  document.addEventListener('click', async (event) => {
    const btn = event.target.closest('[data-follow-url]');
    if (!btn) return;
    btn.disabled = true;
    try {
      const data = await api(btn.dataset.followUrl, { method: 'POST' });
      btn.setAttribute('aria-pressed', data.following ? 'true' : 'false');
      btn.textContent = data.following ? 'Following' : 'Follow';
      const count = document.querySelector('[data-follower-count="' + btn.dataset.doctor + '"]');
      if (count) count.textContent = data.followers;
    } catch (err) {
      alert(err.message);
    } finally {
      btn.disabled = false;
    }
  });

  // ---- Messaging page -------------------------------------------------------
  const root = document.getElementById('messenger');
  if (!root) return;

  const list = document.getElementById('conversation-list');
  const log = document.getElementById('message-log');
  const form = document.getElementById('message-form');
  const input = document.getElementById('message-input');
  const title = document.getElementById('thread-title');
  const status = document.getElementById('message-status');
  const urls = { conversations: root.dataset.conversations, thread: root.dataset.thread, send: root.dataset.send };
  let activeId = null;
  let lastId = 0;

  const fill = (template, id) => template.replace('/0/', '/' + id + '/');

  function time(iso) {
    return new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
  }

  function addMessage(m) {
    const row = document.createElement('div');
    row.className = 'flex ' + (m.mine ? 'justify-end' : 'justify-start');
    const bubble = document.createElement('div');
    bubble.className = 'max-w-[80%] rounded-2xl px-4 py-2 text-sm ' +
      (m.mine ? 'bg-accent-600 text-white' : 'bg-slate-100 text-slate-800');
    const text = document.createElement('p');
    text.className = 'whitespace-pre-wrap break-words';
    text.textContent = m.body;
    const stamp = document.createElement('p');
    stamp.className = 'mt-1 text-xs ' + (m.mine ? 'text-white' : 'text-slate-500');
    stamp.textContent = time(m.created_at);
    bubble.append(text, stamp);
    row.appendChild(bubble);
    log.appendChild(row);
    lastId = Math.max(lastId, m.id);
  }

  function scrollDown() { log.scrollTop = log.scrollHeight; }

  async function loadConversations() {
    try {
      const data = await api(urls.conversations);
      list.replaceChildren();
      if (!data.conversations.length) {
        const empty = document.createElement('li');
        empty.className = 'p-4 text-sm text-slate-500';
        empty.textContent = 'No conversations yet.';
        list.appendChild(empty);
      }
      data.conversations.forEach((c) => {
        const li = document.createElement('li');
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-slate-50 focus:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-accent-400' +
          (c.id === activeId ? ' bg-accent-50' : '');
        const img = document.createElement('img');
        img.src = c.image; img.alt = ''; img.className = 'h-10 w-10 rounded-full object-cover';
        const body = document.createElement('span');
        body.className = 'min-w-0 flex-1';
        const name = document.createElement('span');
        name.className = 'block truncate text-sm font-semibold text-slate-900';
        name.textContent = c.name;
        const last = document.createElement('span');
        last.className = 'block truncate text-xs text-slate-500';
        last.textContent = c.last;
        body.append(name, last);
        b.append(img, body);
        if (c.unread) {
          const badge = document.createElement('span');
          badge.className = 'rounded-full bg-accent-600 px-2 py-0.5 text-xs font-semibold text-white';
          badge.textContent = c.unread;
          badge.setAttribute('aria-label', c.unread + ' unread');
          b.appendChild(badge);
        }
        b.addEventListener('click', () => openThread(c.id));
        li.appendChild(b);
        list.appendChild(li);
      });
    } catch (err) { status.textContent = err.message; }
  }

  async function openThread(id) {
    activeId = id; lastId = 0;
    log.replaceChildren();
    status.textContent = '';
    try {
      const data = await api(fill(urls.thread, id));
      title.textContent = data.partner.name + (data.partner.subtitle ? ' · ' + data.partner.subtitle : '');
      data.messages.forEach(addMessage);
      scrollDown();
      form.hidden = !data.can_send;
      if (!data.can_send) status.textContent = 'You can read this conversation but cannot send new messages.';
      input.focus();
      loadConversations();
    } catch (err) {
      title.textContent = 'Conversation';
      status.textContent = err.message;
      form.hidden = true;
    }
  }

  async function poll() {
    if (!activeId || document.hidden) return;
    try {
      const data = await api(fill(urls.thread, activeId) + '?after=' + lastId);
      if (data.messages.length) { data.messages.forEach(addMessage); scrollDown(); loadConversations(); }
    } catch (err) { /* keep quiet; next poll retries */ }
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const body = input.value.trim();
    if (!body || !activeId) return;
    form.querySelector('button[type=submit]').disabled = true;
    try {
      const m = await api(fill(urls.send, activeId), {
        method: 'POST',
        headers: { 'X-CSRFToken': csrf(), 'Content-Type': 'application/json' },
        body: JSON.stringify({ body }),
      });
      input.value = '';
      status.textContent = '';
      addMessage(m); scrollDown(); loadConversations();
    } catch (err) {
      status.textContent = err.message;
    } finally {
      form.querySelector('button[type=submit]').disabled = false;
    }
  });

  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) form.requestSubmit();
  });

  document.querySelectorAll('[data-open-thread]').forEach((el) =>
    el.addEventListener('click', () => openThread(Number(el.dataset.openThread))));

  loadConversations();
  if (root.dataset.initial) openThread(Number(root.dataset.initial));
  setInterval(poll, 5000);
})();
