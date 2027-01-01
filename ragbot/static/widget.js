/* rag-bot widget — vanilla JS, no framework, no external CDN.
 *
 * Embed:
 *   <script src="https://your-host/widget.js"
 *           data-endpoint="https://your-host/ask"
 *           data-title="Ask Arunika"></script>
 * Or call RagBotWidget.init({ endpoint: "/ask", title: "Ask us" }).
 *
 * Answers are rendered with textContent (never innerHTML), citations are
 * listed under the answer, and refusals are shown honestly as refusals.
 */
(function () {
  "use strict";

  var CSS = [
    ".ragbot-btn{position:fixed;right:16px;bottom:16px;z-index:9999;",
    "background:#7a3b12;color:#fff;border:0;border-radius:999px;",
    "padding:12px 18px;font:600 15px system-ui,sans-serif;cursor:pointer;",
    "box-shadow:0 4px 16px rgba(0,0,0,.25)}",
    ".ragbot-panel{position:fixed;right:16px;bottom:72px;z-index:9999;",
    "width:min(92vw,380px);max-height:min(78vh,560px);display:none;",
    "flex-direction:column;background:#fff;color:#1c1917;border-radius:14px;",
    "box-shadow:0 10px 36px rgba(0,0,0,.3);overflow:hidden;",
    "font:15px/1.45 system-ui,sans-serif}",
    ".ragbot-panel.open{display:flex}",
    ".ragbot-head{background:#7a3b12;color:#fff;padding:12px 16px;",
    "font-weight:700}",
    ".ragbot-log{padding:12px 16px;overflow-y:auto;flex:1}",
    ".ragbot-msg{margin:0 0 10px;padding:9px 12px;border-radius:10px;",
    "white-space:pre-wrap;word-break:break-word}",
    ".ragbot-q{background:#f5efe8;margin-left:32px}",
    ".ragbot-a{background:#eef4ee;margin-right:32px}",
    ".ragbot-refused{background:#fdf2e3;margin-right:32px;",
    "border:1px dashed #c98a2b}",
    ".ragbot-cites{font-size:12px;color:#57534e;margin-top:6px}",
    ".ragbot-form{display:flex;gap:8px;padding:12px;border-top:1px solid #e7e5e4}",
    ".ragbot-input{flex:1;min-width:0;padding:10px;border:1px solid #d6d3d1;",
    "border-radius:9px;font:inherit}",
    ".ragbot-send{background:#7a3b12;color:#fff;border:0;border-radius:9px;",
    "padding:10px 14px;font-weight:600;cursor:pointer}",
    ".ragbot-send:disabled{opacity:.55;cursor:wait}",
    "@media (max-width:560px){.ragbot-panel{right:8px;left:8px;width:auto;",
    "bottom:68px;max-height:82vh}.ragbot-btn{right:12px;bottom:12px}}"
  ].join("");

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function init(opts) {
    opts = opts || {};
    var endpoint = opts.endpoint || "/ask";
    var title = opts.title || "Ask us";

    var style = el("style");
    style.textContent = CSS;
    document.head.appendChild(style);

    var panel = el("section", "ragbot-panel");
    panel.setAttribute("aria-label", title);
    panel.appendChild(el("div", "ragbot-head", title));
    var log = el("div", "ragbot-log");
    log.appendChild(el("p", "ragbot-msg ragbot-a",
      "Ask about our catalog, prices, or policies. " +
      "Answers cite their source document; if it is not in our " +
      "documents, I will say so instead of guessing."));
    panel.appendChild(log);

    var form = el("form", "ragbot-form");
    var input = el("input", "ragbot-input");
    input.type = "text";
    input.placeholder = "Type your question…";
    input.setAttribute("aria-label", "Your question");
    var send = el("button", "ragbot-send", "Ask");
    send.type = "submit";
    form.appendChild(input);
    form.appendChild(send);
    panel.appendChild(form);

    var btn = el("button", "ragbot-btn", title);
    btn.type = "button";
    btn.addEventListener("click", function () {
      panel.classList.toggle("open");
      if (panel.classList.contains("open")) input.focus();
    });

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var q = input.value.trim();
      if (!q) return;
      input.value = "";
      log.appendChild(el("p", "ragbot-msg ragbot-q", q));
      var pending = el("p", "ragbot-msg ragbot-a", "…");
      log.appendChild(pending);
      log.scrollTop = log.scrollHeight;
      send.disabled = true;
      fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q })
      }).then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }).then(function (data) {
        pending.textContent = "";
        pending.className = "ragbot-msg " +
          (data.refused ? "ragbot-refused" : "ragbot-a");
        pending.appendChild(document.createTextNode(data.answer || ""));
        if (data.citations && data.citations.length) {
          pending.appendChild(el("div", "ragbot-cites",
            "Source: " + data.citations.join("  ")));
        }
        if (data.refused) {
          pending.appendChild(el("div", "ragbot-cites",
            "Not in our documents — no guess made."));
        }
      }).catch(function () {
        pending.className = "ragbot-msg ragbot-refused";
        pending.textContent =
          "Sorry, the answer service is unreachable right now.";
      }).finally(function () {
        send.disabled = false;
        log.scrollTop = log.scrollHeight;
        input.focus();
      });
    });

    document.body.appendChild(panel);
    document.body.appendChild(btn);
    return { panel: panel, button: btn };
  }

  window.RagBotWidget = { init: init };

  var script = document.currentScript;
  if (script && script.dataset && script.dataset.endpoint !== undefined) {
    var start = function () {
      init({ endpoint: script.dataset.endpoint || "/ask",
             title: script.dataset.title || "Ask us" });
    };
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", start);
    } else {
      start();
    }
  }
})();
