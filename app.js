document.addEventListener("DOMContentLoaded", () => {
  const menu = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  if (menu && sidebar) menu.addEventListener("click", () => sidebar.classList.toggle("open"));

  const timer = document.getElementById("timer");
  if (!timer) return;
  const start = document.getElementById("timerStart");
  const reset = document.getElementById("timerReset");
  const caption = document.getElementById("timerCaption");
  const modes = [...document.querySelectorAll(".mode-btn")];
  let initial = 25 * 60, remaining = initial, interval = null, running = false;
  const render = () => {
    const m = Math.floor(remaining / 60).toString().padStart(2, "0");
    const s = (remaining % 60).toString().padStart(2, "0");
    timer.textContent = `${m}:${s}`;
    document.title = `${m}:${s} · Focus room`;
  };
  const stop = () => { if (interval) clearInterval(interval); interval = null; running = false; start.innerHTML = 'Start focus <span>▶</span>'; };
  modes.forEach(btn => btn.addEventListener("click", () => {
    stop(); modes.forEach(m => m.classList.remove("active")); btn.classList.add("active");
    initial = Number(btn.dataset.minutes) * 60; remaining = initial;
    caption.textContent = btn.dataset.minutes === "25" ? "ONE THING AT A TIME" : "TAKE A BREATH";
    render();
  }));
  start.addEventListener("click", () => {
    if (running) { stop(); return; }
    running = true; start.textContent = "Pause";
    interval = setInterval(() => {
      remaining--;
      render();
      if (remaining <= 0) {
        stop(); caption.textContent = "SESSION COMPLETE — WELL DONE";
        if ("Notification" in window && Notification.permission === "granted") new Notification("NOVA focus session complete", { body: "Take a breath. You earned it." });
        else alert("Focus session complete. Well done!");
      }
    }, 1000);
  });
  reset.addEventListener("click", () => { stop(); remaining = initial; render(); caption.textContent = "READY WHEN YOU ARE"; });
  render();
});
