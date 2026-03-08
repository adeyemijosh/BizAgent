/**
 * BizAgent Embeddable Chat Widget v1.0.0
 * ───────────────────────────────────────
 * Drop-in AI business intelligence for any website.
 * Paste one <script> tag — done.
 *
 * Usage:
 *   <script>
 *     window.BizAgentConfig = {
 *       apiKey:       "biz_your_key_here",
 *       datasourceId: "your-datasource-uuid",  // optional
 *       businessName: "Acme Corp",
 *       theme:        "dark",          // "dark" | "light"
 *       position:     "bottom-right"   // "bottom-right" | "bottom-left"
 *     };
 *   </script>
 *   <script src="https://yourdomain.com/bizagent.js" async></script>
 */

(function () {
  "use strict";

  const cfg          = window.BizAgentConfig || {};
  const API_KEY      = cfg.apiKey       || "";
  const DS_ID        = cfg.datasourceId || "";
  const BIZ_NAME     = cfg.businessName || "Your Business";
  const THEME        = cfg.theme        || "dark";
  const POSITION     = cfg.position     || "bottom-right";
  const API_BASE     = cfg.apiBase      || "https://yourdomain.com/api/v1";

  if (!API_KEY) {
    console.warn("[BizAgent] No apiKey set in BizAgentConfig. Widget not loaded.");
    return;
  }

  // ── Theme tokens ──────────────────────────────────────────────
  const T = THEME === "dark"
    ? {
        bg:          "#0d0f1a",
        surface:     "#13162a",
        surface2:    "#1a1e35",
        border:      "#252a45",
        text:        "#e8eaf6",
        muted:       "#5c6394",
        accent:      "#5b6af0",
        accentDark:  "#4453d4",
        userBubble:  "#5b6af0",
        botBubble:   "#1a1e35",
        inputBg:     "#0d0f1a",
        green:       "#22d3a0",
      }
    : {
        bg:          "#ffffff",
        surface:     "#f7f8fc",
        surface2:    "#eef0f8",
        border:      "#e0e4f0",
        text:        "#111827",
        muted:       "#8b93b8",
        accent:      "#5b6af0",
        accentDark:  "#4453d4",
        userBubble:  "#5b6af0",
        botBubble:   "#eef0f8",
        inputBg:     "#ffffff",
        green:       "#16a37a",
      };

  const isRight = POSITION !== "bottom-left";

  // ── Default questions ─────────────────────────────────────────
  const SUGGESTIONS = [
    "What was my revenue this week?",
    "Which products are selling best?",
    "How many new customers this month?",
    "Any unusual patterns in my data?",
  ];

  // ── State ─────────────────────────────────────────────────────
  let isOpen    = false;
  let isLoading = false;
  let history   = [];

  // ── CSS ───────────────────────────────────────────────────────
  const CSS = `
    #bza-root *, #bza-root *::before, #bza-root *::after {
      box-sizing: border-box; margin: 0; padding: 0;
      font-family: 'DM Sans', ui-sans-serif, system-ui, sans-serif;
    }
    #bza-root {
      position: fixed; z-index: 2147483647;
      ${isRight ? "right: 24px" : "left: 24px"}; bottom: 24px;
    }

    /* ── Trigger button ── */
    #bza-btn {
      width: 56px; height: 56px; border-radius: 50%;
      background: ${T.accent}; border: none; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 8px 30px rgba(91,106,240,0.45);
      transition: transform .2s ease, box-shadow .2s ease;
      color: #fff;
    }
    #bza-btn:hover { transform: scale(1.1); box-shadow: 0 12px 40px rgba(91,106,240,0.6); }
    #bza-btn svg   { width: 24px; height: 24px; }

    /* ── Panel ── */
    #bza-panel {
      position: absolute; bottom: 68px;
      ${isRight ? "right: 0" : "left: 0"};
      width: 380px; height: 570px;
      background: ${T.bg}; border-radius: 20px;
      border: 1px solid ${T.border};
      box-shadow: 0 24px 80px rgba(0,0,0,0.3);
      display: flex; flex-direction: column; overflow: hidden;
      transition: opacity .25s ease, transform .25s cubic-bezier(.4,0,.2,1);
      transform-origin: bottom ${isRight ? "right" : "left"};
    }
    #bza-panel.bza-hidden  { opacity: 0; transform: scale(.92) translateY(10px); pointer-events: none; }
    #bza-panel.bza-visible { opacity: 1; transform: scale(1)   translateY(0);    }

    /* ── Header ── */
    #bza-header {
      display: flex; align-items: center; gap: 10px;
      padding: 14px 18px; background: ${T.surface};
      border-bottom: 1px solid ${T.border}; flex-shrink: 0;
    }
    .bza-avatar {
      width: 34px; height: 34px; border-radius: 50%;
      background: linear-gradient(135deg, ${T.accent}, ${T.accentDark});
      display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    }
    .bza-avatar svg { width: 18px; height: 18px; stroke: #fff; }
    .bza-htext      { flex: 1; min-width: 0; }
    .bza-hname      { font-size: 13.5px; font-weight: 700; color: ${T.text}; }
    .bza-hstatus    { font-size: 11px; color: ${T.green}; display: flex; align-items: center; gap: 5px; margin-top: 1px; }
    .bza-dot        { width: 6px; height: 6px; border-radius: 50%; background: ${T.green}; flex-shrink: 0; }
    .bza-close      {
      background: none; border: none; cursor: pointer; color: ${T.muted};
      padding: 6px; border-radius: 8px; transition: color .15s, background .15s;
      display: flex;
    }
    .bza-close:hover { color: ${T.text}; background: ${T.surface2}; }

    /* ── Messages ── */
    #bza-msgs {
      flex: 1; overflow-y: auto; padding: 16px;
      display: flex; flex-direction: column; gap: 12px;
      scroll-behavior: smooth;
    }
    #bza-msgs::-webkit-scrollbar       { width: 4px; }
    #bza-msgs::-webkit-scrollbar-track { background: transparent; }
    #bza-msgs::-webkit-scrollbar-thumb { background: ${T.border}; border-radius: 4px; }

    .bza-msg        { display: flex; flex-direction: column; gap: 5px; max-width: 86%; animation: bzaFade .2s ease; }
    .bza-msg.user   { align-self: flex-end; align-items: flex-end; }
    .bza-msg.bot    { align-self: flex-start; align-items: flex-start; }
    .bza-bubble     { padding: 10px 14px; border-radius: 16px; font-size: 13.5px; line-height: 1.55; }
    .bza-msg.user .bza-bubble {
      background: ${T.userBubble}; color: #fff;
      border-bottom-right-radius: 4px;
    }
    .bza-msg.bot .bza-bubble {
      background: ${T.botBubble}; color: ${T.text};
      border: 1px solid ${T.border}; border-bottom-left-radius: 4px;
    }
    .bza-insight {
      font-size: 11.5px; color: ${T.muted};
      padding: 6px 10px; border-left: 2px solid ${T.accent};
      background: ${THEME === "dark" ? "rgba(91,106,240,0.07)" : "rgba(91,106,240,0.05)"};
      border-radius: 0 6px 6px 0;
    }
    .bza-followup {
      font-size: 12px; color: ${T.accent}; cursor: pointer;
      padding: 5px 10px; border: 1px solid ${T.accent};
      border-radius: 20px; transition: all .15s; display: inline-block;
    }
    .bza-followup:hover { background: ${T.accent}; color: #fff; }

    /* ── Typing indicator ── */
    .bza-typing {
      display: flex; gap: 4px; align-items: center;
      padding: 12px 14px; background: ${T.botBubble};
      border: 1px solid ${T.border};
      border-radius: 16px; border-bottom-left-radius: 4px;
    }
    .bza-typing span {
      width: 7px; height: 7px; border-radius: 50%; background: ${T.muted};
      animation: bzaBounce 1.3s infinite;
    }
    .bza-typing span:nth-child(2) { animation-delay: .18s; }
    .bza-typing span:nth-child(3) { animation-delay: .36s; }

    /* ── Suggestions ── */
    #bza-sugg {
      padding: 0 16px 10px; display: flex; flex-wrap: wrap;
      gap: 6px; flex-shrink: 0;
    }
    .bza-sugg-btn {
      font-size: 11.5px; color: ${T.muted}; cursor: pointer;
      padding: 5px 11px; border: 1px solid ${T.border};
      border-radius: 20px; background: transparent;
      transition: border-color .15s, color .15s; white-space: nowrap;
    }
    .bza-sugg-btn:hover { border-color: ${T.accent}; color: ${T.accent}; }

    /* ── Input area ── */
    #bza-input-wrap {
      padding: 12px 16px; border-top: 1px solid ${T.border};
      display: flex; gap: 8px; background: ${T.surface}; flex-shrink: 0;
    }
    #bza-input {
      flex: 1; background: ${T.inputBg}; border: 1px solid ${T.border};
      color: ${T.text}; border-radius: 12px; padding: 10px 14px;
      font-size: 13.5px; outline: none; resize: none;
      transition: border-color .15s; line-height: 1.45; max-height: 100px;
    }
    #bza-input:focus     { border-color: ${T.accent}; }
    #bza-input::placeholder { color: ${T.muted}; }
    #bza-send {
      width: 40px; height: 40px; border-radius: 12px;
      background: ${T.accent}; border: none; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      flex-shrink: 0; align-self: flex-end;
      transition: background .15s, transform .1s;
    }
    #bza-send:hover    { background: ${T.accentDark}; transform: scale(1.05); }
    #bza-send:disabled { opacity: .45; cursor: not-allowed; transform: none; }
    #bza-send svg      { width: 18px; height: 18px; stroke: #fff; }

    /* ── Branding ── */
    #bza-brand {
      text-align: center; font-size: 10.5px; color: ${T.muted};
      padding: 5px; flex-shrink: 0;
    }
    #bza-brand a { color: ${T.muted}; text-decoration: none; }
    #bza-brand a:hover { color: ${T.accent}; }

    /* ── Animations ── */
    @keyframes bzaFade   { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
    @keyframes bzaBounce { 0%,60%,100% { transform: translateY(0); } 30% { transform: translateY(-7px); } }

    /* ── Mobile ── */
    @media (max-width: 430px) {
      #bza-panel { width: calc(100vw - 32px); ${isRight ? "right: 0" : "left: 0"}; }
    }
  `;

  // ── HTML ──────────────────────────────────────────────────────
  function buildHTML() {
    return `
      <button id="bza-btn" aria-label="Open BizAgent chat">
        ${iconChat()}
      </button>

      <div id="bza-panel" class="bza-hidden" role="dialog" aria-modal="true" aria-label="BizAgent">

        <div id="bza-header">
          <div class="bza-avatar">${iconSpark()}</div>
          <div class="bza-htext">
            <div class="bza-hname">BizAgent · ${esc(BIZ_NAME)}</div>
            <div class="bza-hstatus"><span class="bza-dot"></span>Ready to answer</div>
          </div>
          <button class="bza-close" id="bza-close" aria-label="Close">
            ${iconX()}
          </button>
        </div>

        <div id="bza-msgs">
          <div class="bza-msg bot">
            <div class="bza-bubble">
              👋 Hi! I'm your business intelligence agent.<br>Ask me anything about your data — revenue, customers, orders, trends.
            </div>
          </div>
        </div>

        <div id="bza-sugg">
          ${SUGGESTIONS.map(s => `<button class="bza-sugg-btn">${esc(s)}</button>`).join("")}
        </div>

        <div id="bza-input-wrap">
          <textarea
            id="bza-input"
            placeholder="Ask about your business..."
            rows="1"
            aria-label="Ask a question"
          ></textarea>
          <button id="bza-send" aria-label="Send">${iconSend()}</button>
        </div>

        <div id="bza-brand">Powered by <a href="https://yourdomain.com" target="_blank">BizAgent</a></div>
      </div>
    `;
  }

  // ── Icons ─────────────────────────────────────────────────────
  function iconChat() {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`;
  }
  function iconX() {
    return `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`;
  }
  function iconSend() {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`;
  }
  function iconSpark() {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`;
  }

  // ── Core ──────────────────────────────────────────────────────
  function esc(str) {
    return String(str)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  async function sendMessage(question) {
    question = question.trim();
    if (!question || isLoading) return;

    isLoading = true;
    addUserMsg(question);
    clearInput();
    hideSuggestions();
    const typingEl = showTyping();

    history.push({ role: "user", content: question });

    try {
      const res = await fetch(`${API_BASE}/widget/query`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({
          question,
          api_key:       API_KEY,
          datasource_id: DS_ID || undefined,
          history:       history.slice(-8),
        }),
      });

      typingEl.remove();

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        addBotMsg({ answer: err.error || "Something went wrong. Please try again." });
        return;
      }

      const data = await res.json();
      addBotMsg(data);
      history.push({ role: "assistant", content: data.answer });

    } catch (e) {
      typingEl.remove();
      addBotMsg({ answer: "Connection error. Check your internet and try again." });
    } finally {
      isLoading = false;
      document.getElementById("bza-send").disabled = false;
    }
  }

  function addUserMsg(text) {
    const msgs = document.getElementById("bza-msgs");
    const el   = document.createElement("div");
    el.className = "bza-msg user";
    el.innerHTML = `<div class="bza-bubble">${esc(text)}</div>`;
    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function addBotMsg(data) {
    const msgs = document.getElementById("bza-msgs");
    const el   = document.createElement("div");
    el.className = "bza-msg bot";

    let html = `<div class="bza-bubble">${esc(data.answer || "")}</div>`;
    if (data.insight)   html += `<div class="bza-insight">💡 ${esc(data.insight)}</div>`;
    if (data.follow_up) html += `<div class="bza-followup" data-q="${esc(data.follow_up)}">→ ${esc(data.follow_up)}</div>`;

    el.innerHTML = html;

    const fq = el.querySelector(".bza-followup");
    if (fq) fq.addEventListener("click", () => sendMessage(fq.dataset.q));

    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function showTyping() {
    const msgs = document.getElementById("bza-msgs");
    const el   = document.createElement("div");
    el.className = "bza-msg bot";
    el.innerHTML = `<div class="bza-typing"><span></span><span></span><span></span></div>`;
    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
    document.getElementById("bza-send").disabled = true;
    return el;
  }

  function hideSuggestions() {
    const s = document.getElementById("bza-sugg");
    if (s) s.style.display = "none";
  }

  function clearInput() {
    const inp = document.getElementById("bza-input");
    if (inp) { inp.value = ""; inp.style.height = "auto"; }
  }

  function togglePanel() {
    isOpen = !isOpen;
    const panel = document.getElementById("bza-panel");
    const btn   = document.getElementById("bza-btn");
    panel.classList.toggle("bza-hidden",  !isOpen);
    panel.classList.toggle("bza-visible",  isOpen);
    btn.innerHTML = isOpen
      ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`
      : iconChat();
    if (isOpen) setTimeout(() => document.getElementById("bza-input")?.focus(), 220);
  }

  // ── Init ──────────────────────────────────────────────────────
  function init() {
    // Inject Google Font
    const link = document.createElement("link");
    link.rel  = "stylesheet";
    link.href = "https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap";
    document.head.appendChild(link);

    // Inject styles
    const style = document.createElement("style");
    style.textContent = CSS;
    document.head.appendChild(style);

    // Inject widget HTML
    const root = document.createElement("div");
    root.id    = "bza-root";
    root.innerHTML = buildHTML();
    document.body.appendChild(root);

    // Events
    document.getElementById("bza-btn").addEventListener("click", togglePanel);
    document.getElementById("bza-close").addEventListener("click", togglePanel);

    const inp = document.getElementById("bza-input");
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage(inp.value);
      }
    });
    inp.addEventListener("input", () => {
      inp.style.height = "auto";
      inp.style.height = Math.min(inp.scrollHeight, 100) + "px";
    });

    document.getElementById("bza-send").addEventListener("click", () => sendMessage(inp.value));

    document.querySelectorAll(".bza-sugg-btn").forEach((btn) => {
      btn.addEventListener("click", () => sendMessage(btn.textContent));
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();