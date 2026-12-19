"""A one-page demo: a website contact form and what the team receives."""

DEMO_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LeadFlow demo</title>
<style>
  :root { --ink:#1c1f24; --muted:#6b7280; --line:#e5e7eb; --accent:#2f5bea; --bg:#f6f7f9; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui, -apple-system, Segoe UI, Roboto, sans-serif; color:var(--ink); background:var(--bg); }
  main { max-width:1040px; margin:40px auto; padding:0 20px; display:grid; grid-template-columns:1fr 1fr; gap:24px; }
  @media (max-width:820px) { main { grid-template-columns:1fr; } }
  h1 { font-size:22px; margin:0 0 4px; } h2 { font-size:15px; margin:0 0 16px; color:var(--muted); font-weight:500; }
  section { background:#fff; border:1px solid var(--line); border-radius:12px; padding:24px; }
  label { display:block; font-weight:600; font-size:13px; margin:14px 0 6px; }
  input, textarea { width:100%; padding:10px 12px; border:1px solid var(--line); border-radius:8px; font:inherit; }
  textarea { min-height:150px; resize:vertical; }
  button { margin-top:18px; background:var(--accent); color:#fff; border:0; border-radius:8px; padding:11px 18px; font:inherit; font-weight:600; cursor:pointer; }
  button:disabled { opacity:.6; cursor:wait; }
  .examples { margin-top:14px; font-size:13px; color:var(--muted); }
  .examples a { color:var(--accent); cursor:pointer; margin-right:10px; }
  .empty { color:var(--muted); }
  .row { display:grid; grid-template-columns:120px 1fr; gap:8px; padding:8px 0; border-bottom:1px solid var(--line); }
  .row span:first-child { color:var(--muted); font-size:13px; }
  .badge { display:inline-block; padding:2px 10px; border-radius:99px; font-size:12px; font-weight:600; background:#eef2ff; color:var(--accent); margin-right:6px; }
  .badge.high { background:#fee2e2; color:#b91c1c; } .badge.spam { background:#f3f4f6; color:var(--muted); }
  .reply { white-space:pre-wrap; background:var(--bg); border-radius:8px; padding:12px; margin-top:8px; }
  .error { color:#b91c1c; }
</style>
</head>
<body>
<main>
  <section>
    <h1>Contact us</h1>
    <h2>A website contact form, as the visitor sees it</h2>
    <form id="lead-form">
      <label for="name">Name</label><input id="name" maxlength="100">
      <label for="contact">Email or phone</label><input id="contact" maxlength="200">
      <label for="message">Message</label><textarea id="message" maxlength="5000" required></textarea>
      <button id="send" type="submit">Send</button>
    </form>
    <div class="examples">Try:
      <a data-example="0">sales</a><a data-example="1">urgent support</a><a data-example="2">spam</a>
    </div>
  </section>
  <section>
    <h1>What the team gets</h1>
    <h2>AI analysis: saved to the sheet and sent to Telegram</h2>
    <div id="result" class="empty">Submit the form to see the result.</div>
  </section>
</main>
<script>
const nameEl = document.getElementById("name");
const contactEl = document.getElementById("contact");
const messageEl = document.getElementById("message");
const examples = [
  ["Mark Evans", "mark@evansbakery.com", "Hi! We run a family bakery with 3 locations and want a new website with online ordering for cakes. Budget is around $3,000, we'd love to launch before March. Can we have a call next week?"],
  ["Ольга", "+7 701 555 12 34", "Здравствуйте! Сайт, который вы нам делали, со вчерашнего вечера не открывается, клиенты не могут оформить заказ. Срочно помогите, пожалуйста!"],
  ["", "", "GET 1000 BACKLINKS FOR $9!!! Rank #1 on Google in 7 days. Reply now, limited offer: best-seo-deal.biz"],
];
document.querySelectorAll("[data-example]").forEach(a => a.onclick = () => {
  const [n, c, m] = examples[a.dataset.example];
  nameEl.value = n; contactEl.value = c; messageEl.value = m;
});

// Model output is shown with textContent only: never innerHTML (no XSS from a crafted lead).
function row(label, value) {
  const div = document.createElement("div"); div.className = "row";
  const l = document.createElement("span"); l.textContent = label;
  const v = document.createElement("span"); v.textContent = value || "-";
  div.append(l, v); return div;
}
function badge(text, cls) {
  const b = document.createElement("span"); b.className = "badge " + (cls || ""); b.textContent = text; return b;
}

document.getElementById("lead-form").onsubmit = async (e) => {
  e.preventDefault();
  const out = document.getElementById("result");
  const button = document.getElementById("send");
  button.disabled = true; out.className = "empty"; out.textContent = "Analysing...";
  try {
    const res = await fetch("/leads/form", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({name: nameEl.value, contact: contactEl.value, message: messageEl.value}),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    const a = data.analysis;
    out.className = ""; out.replaceChildren();
    const head = document.createElement("div");
    head.append(badge(a.category.replace("_", " "), a.category === "spam" ? "spam" : ""),
                badge(a.urgency + " urgency", a.urgency === "high" ? "high" : ""));
    out.append(head,
      row("Name", a.name), row("Email", a.email), row("Phone", a.phone), row("Company", a.company),
      row("Budget", a.budget), row("Language", a.language), row("Summary", a.summary),
      row("Telegram alert", data.notified ? "sent" : (a.category === "spam" ? "skipped (spam)" : "not configured")));
    if (a.suggested_reply) {
      const r = document.createElement("div"); r.className = "reply"; r.textContent = a.suggested_reply;
      const t = document.createElement("div"); t.style.marginTop = "14px"; t.style.fontWeight = "600";
      t.textContent = "Suggested reply"; out.append(t, r);
    }
  } catch (err) {
    out.className = "error"; out.textContent = err.message;
  } finally { button.disabled = false; }
};
</script>
</body>
</html>
"""
