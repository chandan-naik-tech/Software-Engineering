/**
 * "Ask the Notes" Smart Study Assistant Chat Drawer (VTU BCS501 + Groq AI)
 */
(function initAssistantWidget() {
  function formatAssistantMarkdown(text) {
    return escapeHtml(text)
      .replace(/^###\s+(.+)$/gm, '<strong style="color:var(--primary);display:block;margin-top:0.5rem;">$1</strong>')
      .replace(/^##\s+(.+)$/gm, '<strong style="color:var(--primary);font-size:1rem;display:block;margin-top:0.55rem;">$1</strong>')
      .replace(/\*\*(.+?)\*\*/g, '<strong style="color:var(--primary);">$1</strong>')
      .replace(/\*(.+?)\*/g, '<em>$1</em>')
      .replace(/`([^`]+)`/g, '<code style="font-family:var(--font-mono);font-size:0.82em;padding:0.1rem 0.35rem;border-radius:6px;background:var(--bg-deep);color:var(--primary-gold);">$1</code>')
      .replace(/^\s*[-*]\s+/gm, '&bull; ')
      .replace(/\n/g, '<br/>');
  }

  document.addEventListener('DOMContentLoaded', () => {
    const fab = document.createElement('button');
    fab.type = 'button';
    fab.className = 'assistant-fab';
    fab.id = 'assistant-fab-btn';
    fab.setAttribute('aria-label', 'Open Smart Study Assistant');
    fab.innerHTML = `
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
      <span>Ask AI · BCS501</span>
    `;

    const drawer = document.createElement('aside');
    drawer.className = 'assistant-drawer';
    drawer.id = 'assistant-drawer';
    drawer.setAttribute('aria-label', 'Smart Study Assistant');
    drawer.innerHTML = `
      <div class="modal-header">
        <div>
          <span class="eyebrow">Smart Study Assistant</span>
          <strong style="font-family:var(--font-display);font-size:1.3rem;color:var(--primary);display:block;">VTU BCS501 Doubt Solver</strong>
        </div>
        <button type="button" class="icon-btn" id="close-assistant-btn" aria-label="Close Assistant">&times;</button>
      </div>
      <div class="assistant-messages" id="assistant-messages">
        <div class="chat-msg bot">
          Ask any doubt from the <strong>VTU BCS501 Software Engineering</strong> syllabus (Modules 1&ndash;5) &mdash; e.g. <em>&ldquo;Compare Waterfall vs Spiral&rdquo;</em>, <em>&ldquo;Explain COCOMO II formula&rdquo;</em>, <em>&ldquo;What is Cyclomatic Complexity?&rdquo;</em>, or <em>&ldquo;Explain MVC architecture&rdquo;</em>.
        </div>
      </div>
      <form class="assistant-form" id="assistant-form">
        <input type="text" id="assistant-input" class="input" placeholder="Ask any BCS501 doubt..." required minlength="2"/>
        <button type="submit" class="btn btn-primary btn-sm">Ask</button>
      </form>
    `;

    document.body.appendChild(fab);
    document.body.appendChild(drawer);

    fab.addEventListener('click', () => {
      const isOpen = drawer.classList.toggle('open');
      if (isOpen) document.getElementById('assistant-input')?.focus();
    });
    document.getElementById('close-assistant-btn').addEventListener('click', () => {
      drawer.classList.remove('open');
    });

    document.getElementById('assistant-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const input = document.getElementById('assistant-input');
      const question = input.value.trim();
      if (!question) return;
      input.value = '';

      const list = document.getElementById('assistant-messages');
      const userBubble = document.createElement('div');
      userBubble.className = 'chat-msg user';
      userBubble.textContent = question;
      list.appendChild(userBubble);

      const botBubble = document.createElement('div');
      botBubble.className = 'chat-msg bot';
      botBubble.textContent = 'Thinking on VTU BCS501 syllabus...';
      list.appendChild(botBubble);
      list.scrollTop = list.scrollHeight;

      try {
        const res = await apiFetch('/api/assistant/ask', {
          method: 'POST',
          body: JSON.stringify({ question }),
        });

        const formatted = formatAssistantMarkdown(res.answer || '');
        const citesHtml = (res.citations || [])
          .map((c) => `<a class="chat-citation-link" href="${escapeHtml(c.url)}">${escapeHtml(c.title)}</a>`)
          .join('');

        botBubble.innerHTML = `
          <div>${formatted}</div>
          ${citesHtml ? `<div class="chat-citations">${citesHtml}</div>` : ''}
        `;
      } catch (err) {
        botBubble.textContent = `Unable to answer right now: ${err.message}`;
      }
      list.scrollTop = list.scrollHeight;
    });
  });
})();
