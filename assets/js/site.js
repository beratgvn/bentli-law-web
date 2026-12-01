/* Bentli Law — site behaviour: theme toggle, header, mobile menu, scroll spy, reveals, bios, contact form. */
(function () {
  "use strict";
  var doc = document.documentElement;
  var I18N = window.BL || {};

  /* theme */
  var themeMeta = document.querySelector('meta[name="theme-color"]');
  function applyTheme(t, save) {
    doc.setAttribute("data-theme", t);
    if (themeMeta) themeMeta.setAttribute("content", t === "light" ? "#ffffff" : "#0c0c0c");
    document.querySelectorAll(".theme-btn").forEach(function (b) {
      b.setAttribute("aria-label", t === "light" ? I18N.toDark : I18N.toLight);
      b.setAttribute("title", t === "light" ? I18N.toDark : I18N.toLight);
    });
    if (save) { try { localStorage.setItem("bl-theme", t); } catch (e) {} }
  }
  applyTheme(doc.getAttribute("data-theme") || "dark", false);
  document.querySelectorAll(".theme-btn").forEach(function (b) {
    b.addEventListener("click", function () {
      applyTheme(doc.getAttribute("data-theme") === "light" ? "dark" : "light", true);
    });
  });

  /* header state */
  var header = document.querySelector(".site-header");
  var mbar = document.querySelector(".mbar");
  function onScroll() {
    var y = window.scrollY || 0;
    if (header) header.classList.toggle("is-scrolled", y > 24);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* opening sequence: two columns -> the left leans onto the right -> BENTLI -> LAW, driven by scroll */
  var intro = document.querySelector(".intro");
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (intro && !reduced) {
    var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
    var seg = function (p, a, b) { return clamp((p - a) / (b - a)); };
    var ease = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
    var queued = false;
    var drawIntro = function () {
      queued = false;
      var r = intro.getBoundingClientRect();
      var run = r.height - window.innerHeight;
      var p = run > 0 ? clamp(-r.top / run) : 1;
      intro.style.setProperty("--lean", ease(seg(p, .04, .46)).toFixed(4));
      intro.style.setProperty("--name", ease(seg(p, .5, .7)).toFixed(4));
      intro.style.setProperty("--law", ease(seg(p, .6, .8)).toFixed(4));
      intro.style.setProperty("--hint", (1 - seg(p, 0, .08)).toFixed(3));
      doc.classList.toggle("at-intro", r.bottom > window.innerHeight * .35);
    };
    var queueIntro = function () { if (!queued) { queued = true; requestAnimationFrame(drawIntro); } };
    window.addEventListener("scroll", queueIntro, { passive: true });
    window.addEventListener("resize", queueIntro);
    drawIntro();
  }

  /* hero copy and mark animate in when the hero reaches the screen (after the opening sequence) */
  var hero = document.querySelector(".hero");
  if (hero) {
    if ("IntersectionObserver" in window && !reduced) {
      var heroIO = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) { hero.classList.add("is-in"); heroIO.disconnect(); }
      }, { threshold: .3 });
      heroIO.observe(hero);
    } else { hero.classList.add("is-in"); }
  }

  /* mobile menu */
  var menu = document.getElementById("menu");
  var openBtn = document.querySelector(".menu-btn");
  function setMenu(open) {
    if (!menu) return;
    menu.classList.toggle("is-open", open);
    menu.setAttribute("aria-hidden", open ? "false" : "true");
    if (openBtn) openBtn.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.style.overflow = open ? "hidden" : "";
    if (open) { var f = menu.querySelector("a,button"); if (f) f.focus(); }
    else if (openBtn) openBtn.focus();
  }
  if (openBtn) openBtn.addEventListener("click", function () { setMenu(true); });
  if (menu) {
    menu.querySelectorAll("[data-close], nav a, .btn").forEach(function (el) {
      el.addEventListener("click", function () { setMenu(false); });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.classList.contains("is-open")) setMenu(false);
    });
  }

  /* scroll spy + reveals + hide mobile bar over the contact section */
  if ("IntersectionObserver" in window) {
    var links = {};
    document.querySelectorAll(".nav a[href*='#']").forEach(function (a) {
      links[a.getAttribute("href").split("#")[1]] = a;
    });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var a = links[en.target.id];
        if (!a) return;
        if (en.isIntersecting) {
          Object.keys(links).forEach(function (k) { links[k].classList.remove("is-active"); });
          a.classList.add("is-active");
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    Object.keys(links).forEach(function (id) { var s = document.getElementById(id); if (s) spy.observe(s); });

    var rev = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); rev.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    document.querySelectorAll("[data-reveal]").forEach(function (el) { rev.observe(el); });

    /* mobile bar: hidden while the hero buttons or the contact section are on screen */
    var contact = document.getElementById("contact");
    var heroCta = document.querySelector(".hero .actions");
    if (mbar) {
      var seen = { hero: !!heroCta, contact: false };
      var sync = function () { mbar.classList.toggle("is-hidden", seen.hero || seen.contact); };
      sync();
      var watch = function (el, key, opts) {
        if (!el) return;
        new IntersectionObserver(function (entries) { seen[key] = entries[0].isIntersecting; sync(); }, opts).observe(el);
      };
      watch(heroCta, "hero", { threshold: 0 });
      watch(contact, "contact", { threshold: 0.05 });
    }
  } else {
    document.querySelectorAll("[data-reveal]").forEach(function (el) { el.classList.add("in"); });
  }

  /* bios: keep the toggle label in step with its state */
  document.querySelectorAll(".bio details").forEach(function (d) {
    var label = d.querySelector("summary .t");
    d.addEventListener("toggle", function () {
      if (label) label.textContent = d.open ? I18N.bioLess : I18N.bioMore;
    });
  });

  /* contact form */
  var wrap = document.querySelector(".form-wrap");
  var form = wrap && wrap.querySelector("form");
  if (form) {
    var status = form.querySelector(".form-status");
    var submit = form.querySelector("button[type=submit]");
    var t0 = form.querySelector("input[name=t]");
    if (t0) t0.value = String(Date.now());
    var required = form.querySelectorAll("[required]");
    required.forEach(function (el) {
      el.addEventListener("input", function () { el.classList.remove("err"); });
      el.addEventListener("change", function () { el.classList.remove("err"); });
    });
    function say(msg, isError) {
      status.textContent = msg || "";
      status.classList.toggle("is-error", !!isError);
    }
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var bad = [];
      required.forEach(function (el) {
        var ok = el.type === "checkbox" ? el.checked : (el.value.trim() !== "" && (el.type !== "email" || /.+@.+\..+/.test(el.value)));
        el.classList.toggle("err", !ok);
        if (!ok) bad.push(el);
      });
      if (bad.length) { say(I18N.required, true); bad[0].focus(); return; }
      say(I18N.sending, false);
      submit.disabled = true;
      fetch(form.getAttribute("action"), { method: "POST", body: new FormData(form), headers: { "Accept": "application/json" } })
        .then(function (r) { return r.json().catch(function () { return { ok: false }; }); })
        .then(function (res) {
          if (res && res.ok) {
            wrap.classList.add("is-sent");
            var th = wrap.querySelector(".thanks");
            if (th) { th.setAttribute("tabindex", "-1"); th.focus(); }
          } else { say(I18N.failed, true); }
        })
        .catch(function () { say(I18N.failed, true); })
        .then(function () { submit.disabled = false; });
    });
  }

  /* footer year stays as written in the copy (© 2026) by request — no auto year */
})();
