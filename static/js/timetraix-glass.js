/* Alpha glass theme: motion + small behaviours. No dependencies. */
(function () {
    "use strict";
    var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* ---- 1. top progress bar + white-flower percentage loader ---- */
    var bar, loaderEl, loaderPctEl, loaderTimer, loaderVal = 0, loaderBuilt = false;
    function buildLoaderFlowers() {
        if (loaderBuilt) { return; }
        var g = document.getElementById("txFlowerLoaderPetals");
        if (!g) { return; }
        loaderBuilt = true;
        var s = 20261130;
        function r() { s |= 0; s = (s + 0x6D2B79F5) | 0; var t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
        var html = "";
        for (var i = 0; i < 24; i++) {
            var a = (i / 24) * Math.PI * 2 + (r() - 0.5) * 0.28;
            var rad = 74 + r() * 54;
            var x = 140 + Math.cos(a) * rad, y = 140 + Math.sin(a) * rad;
            var sz = 4.6 + r() * 4.2, rot = r() * 72;
            html += '<g transform="translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') rotate(' + rot.toFixed(0) + ')"><g class="tx-load-flower" style="--i:' + i + '">';
            for (var k = 0; k < 5; k++) {
                html += '<ellipse rx="' + (sz * 1.15).toFixed(1) + '" ry="' + (sz * 0.62).toFixed(1) + '" cx="' + (sz * 0.9).toFixed(1) + '" fill="url(#txLoadPetal)" stroke="rgba(255,255,255,.92)" stroke-width=".35" transform="rotate(' + (k * 72) + ')"/>';
            }
            html += '<circle r="' + (sz * 0.36).toFixed(1) + '" fill="url(#txLoadCenter)"/></g></g>';
        }
        for (var j = 0; j < 18; j++) {
            var da = r() * Math.PI * 2, dr = 62 + r() * 70;
            html += '<circle class="tx-load-flower" style="--i:' + j + '" cx="' + (140 + Math.cos(da) * dr).toFixed(1) + '" cy="' + (140 + Math.sin(da) * dr).toFixed(1) + '" r="' + (1.2 + r() * 1.8).toFixed(1) + '" fill="#ffffff" opacity=".82"/>';
        }
        g.innerHTML = html;
    }
    function ensureLoader() {
        if (!loaderEl) {
            loaderEl = document.getElementById("txFlowerLoader");
            loaderPctEl = document.getElementById("txFlowerLoaderPct");
        }
        buildLoaderFlowers();
    }
    function setLoaderPct(v) {
        loaderVal = Math.max(0, Math.min(100, Math.round(v)));
        if (loaderPctEl) { loaderPctEl.textContent = loaderVal + "%"; }
    }
    function showFlowerLoader() {
        loaderBuilt = false;
        ensureLoader();
        if (!loaderEl) { return; }
        clearInterval(loaderTimer);
        loaderEl.classList.remove("is-hidden");
        setLoaderPct(loaderVal < 12 ? 12 : loaderVal);
        loaderTimer = setInterval(function () {
            if (loaderVal < 92) {
                setLoaderPct(loaderVal + Math.max(1, (92 - loaderVal) * 0.18));
            }
        }, 70);
    }
    function hideFlowerLoader() {
        ensureLoader();
        clearInterval(loaderTimer);
        if (!loaderEl) { return; }
        setLoaderPct(100);
        setTimeout(function () {
            if (loaderEl) { loaderEl.classList.add("is-hidden"); }
            setTimeout(function () { loaderVal = 0; }, 380);
        }, 140);
    }
    function ensureBar() {
        if (bar || !document.body) { return; }
        bar = document.createElement("div");
        bar.id = "txProgress";
        document.body.appendChild(bar);
    }
    function start(withFlowers) {
        ensureBar();
        if (bar) { bar.className = ""; void bar.offsetWidth; bar.className = "run"; }
        if (withFlowers) { showFlowerLoader(); }
    }
    function done() {
        if (bar) { bar.className = "done"; setTimeout(function () { if (bar) { bar.className = ""; } }, 700); }
        hideFlowerLoader();
    }
    /* Instant Login ↔ Logout swap so the header never waits on a slow punch. */
    function punchPath(detail) {
        var p = (detail && detail.pathInfo && detail.pathInfo.requestPath) || "";
        if (!p && detail && detail.pathInfo && detail.pathInfo.requestPath === undefined) {
            p = (detail.elt && (detail.elt.getAttribute("hx-post") || detail.elt.getAttribute("data-clock-url"))) || "";
        }
        if (!p && detail && detail.elt) {
            p = detail.elt.getAttribute("hx-post") || detail.elt.getAttribute("data-clock-url") || "";
        }
        return p || "";
    }
    function pad2(n) { return n < 10 ? "0" + n : String(n); }
    function fmtHms(sec) {
        sec = Math.max(0, Math.floor(Number(sec) || 0));
        return pad2(Math.floor(sec / 3600)) + ":" + pad2(Math.floor((sec % 3600) / 60)) + ":" + pad2(sec % 60);
    }
    function optimisticPunch(clockedIn) {
        var box = document.getElementById("attendance-activity-container");
        if (!box) { return; }
        var secNode = box.querySelector(".at_work_seconds");
        var seconds = secNode
            ? Number(secNode.getAttribute("data-at-work-seconds") || secNode.dataset.atWorkSeconds || 0)
            : Number(window.at_work_seconds || 0);
        if (window.run && typeof window.at_work_seconds === "number") {
            seconds = Math.max(seconds, Number(window.at_work_seconds) || 0);
        }
        var label = fmtHms(seconds);
        var url = clockedIn ? "/attendance/clock-out/" : "/attendance/clock-in/";
        var verb = clockedIn ? "Logout" : "Login";
        var icon = clockedIn ? "fa-right-from-bracket" : "fa-right-to-bracket";
        var cls = clockedIn ? "check checkout" : "check checkin";
        var title = clockedIn
            ? "Logout — stopwatch is counting today's Login time"
            : "Login — stopwatch resumes today's worked time";
        var runnerCls = clockedIn ? "time-runner" : "at-work-seconds-display";
        box.innerHTML =
            '<button class="' + cls + '" hx-post="' + url + '" hx-target="#attendance-activity-container" hx-swap="innerHTML" hx-sync="#attendance-activity-container:replace" title="' + title + '">' +
            '<span class="date"><i class="fa-solid ' + icon + ' pe-2"></i>' +
            '<span class="hr-Check-In-out-text">' + verb + '</span>' +
            '<span class="' + runnerCls + ' ms-2">' + label + '</span></span>' +
            '<span class="con"><span class="' + runnerCls + '">' + label + '</span></span></button>' +
            '<span class="at_work_seconds" data-at-work-seconds="' + seconds + '" data-run="' + (clockedIn ? "1" : "0") + '" style="display:none"></span>';
        window.run = clockedIn ? 1 : 0;
        window.at_work_seconds = seconds;
        if (typeof window.initTimeRunner === "function") {
            try { window.initTimeRunner(); } catch (err) { /* ignore */ }
        }
        if (window.htmx && typeof window.htmx.process === "function") {
            window.htmx.process(box);
        }
    }
    document.addEventListener("htmx:beforeRequest", function (e) {
        var isMainNav = !!(e.detail && e.detail.target && e.detail.target.id === "ohMainContent");
        start(isMainNav);
        var p = punchPath(e.detail);
        if (/clock-out/.test(p)) {
            optimisticPunch(false);
        } else if (/clock-in/.test(p)) {
            optimisticPunch(true);
        } else if (e.detail && e.detail.elt) {
            e.detail.elt.classList.add("tx-busy");
        }
    });
    ["htmx:afterOnLoad", "htmx:responseError", "htmx:sendError", "htmx:timeout"].forEach(function (n) {
        document.addEventListener(n, function (e) {
            done();
            if (e.detail && e.detail.elt) { e.detail.elt.classList.remove("tx-busy"); }
            // Punch failed/timed out after optimistic swap — re-sync from server.
            if (n !== "htmx:afterOnLoad") {
                var p = punchPath(e.detail);
                if (/clock-(in|out)/.test(p) && window.htmx && typeof window.htmx.ajax === "function") {
                    try {
                        window.htmx.ajax("GET", window.location.pathname + window.location.search, {
                            target: "#attendance-activity-container",
                            select: "#attendance-activity-container",
                            swap: "outerHTML",
                        });
                    } catch (err) { /* ignore */ }
                }
            }
        });
    });
    document.addEventListener("click", function (e) {
        var a = e.target.closest && e.target.closest("a[href]");
        if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || a.target === "_blank") { return; }
        var h = a.getAttribute("href") || "";
        if (!h || h.charAt(0) === "#" || /^(javascript|mailto|tel):/i.test(h) || a.origin !== location.origin) { return; }
        if (a.hasAttribute("hx-get") || a.hasAttribute("hx-post") || a.hasAttribute("download")) { return; }
        // Defer: sidebar/top-tab soft-nav preventDefaults in bubble phase. If we
        // fade out here in capture, content stays invisible forever (no pageshow).
        setTimeout(function () {
            if (e.defaultPrevented) { return; }
            start(true);
            document.body.classList.add("tx-leaving");
        }, 0);
    }, true);
    function clearLeaving() {
        document.body.classList.remove("tx-leaving");
        done();
    }
    window.addEventListener("pageshow", clearLeaving);
    ["htmx:afterSwap", "htmx:afterSettle", "htmx:responseError", "htmx:sendError", "htmx:historyRestore"].forEach(function (n) {
        document.addEventListener(n, clearLeaving);
    });

    /* ---- 2. drawers live on <body> so the scrim covers the whole screen ---- */
    function relocate() {
        document.querySelectorAll('[class*="-customize-overlay"], [class*="-customize-panel"]:not([class*="__"])').forEach(function (el) {
            if (el.parentElement === document.body) { return; }
            if (el.id) {
                var old = document.body.querySelector(":scope > #" + el.id);
                if (old && old !== el) { old.remove(); }
            }
            document.body.appendChild(el);
        });
    }

    /* ---- 3. count-up for big numbers (only when the value really changes) ---- */
    var seen = {};
    function ease(t) { return 1 - Math.pow(1 - t, 3); }
    function countUp(el) {
        if (el.dataset.txAnim === "1" || el.dataset.txDone === el.textContent) { return; }
        var txt = el.textContent.trim();
        var m = txt.match(/^(-?\d+(?:\.\d+)?)(.*)$/);
        if (!m) { return; }
        var to = parseFloat(m[1]), suffix = m[2], dec = (m[1].split(".")[1] || "").length;
        var key = (el.className || "") + "|" + ((el.previousElementSibling && el.previousElementSibling.textContent) || "").trim();
        var from = seen[key] === undefined ? 0 : seen[key];
        seen[key] = to;
        if (reduce || from === to) { el.dataset.txDone = el.textContent; return; }
        el.dataset.txAnim = "1";
        var t0 = null, dur = 1100;
        function step(ts) {
            if (t0 === null) { t0 = ts; }
            var p = Math.min(1, (ts - t0) / dur), v = from + (to - from) * ease(p);
            el.textContent = v.toFixed(dec) + suffix;
            if (p < 1) { requestAnimationFrame(step); } else { el.textContent = txt; el.dataset.txDone = txt; el.dataset.txAnim = "0"; }
        }
        requestAnimationFrame(step);
    }
    function scan(root) {
        (root || document).querySelectorAll('[class*="-kpi-card__value"], .tx-ring__pct').forEach(countUp);
    }

    /* ---- 4. click ripple on buttons / pills ---- */
    document.addEventListener("pointerdown", function (e) {
        var t = e.target.closest && e.target.closest(".oh-btn, .tx-ai__btn, .tx-tab, [class*='-btn-customize'], [class*='-period-preset'], button.bg-primary-600");
        if (!t || reduce) { return; }
        var r = t.getBoundingClientRect(), s = document.createElement("span");
        s.className = "tx-ripple";
        s.style.left = (e.clientX - r.left) + "px";
        s.style.top = (e.clientY - r.top) + "px";
        if (getComputedStyle(t).position === "static") { t.style.position = "relative"; }
        t.style.overflow = "hidden";
        t.appendChild(s);
        setTimeout(function () { s.remove(); }, 650);
    });


    /* ---- 4b. dynamic glass pointer sheen on dashboard cards ---- */
    document.addEventListener("pointermove", function (e) {
        if (reduce) { return; }
        var card = e.target.closest && e.target.closest(".md-dashboard .tx-tiles .md-kpi-card, .md-dashboard .tx-ai, .md-dashboard .md-chart-card, .md-dashboard .md-info-panel, .md-dashboard .md-pending-card");
        if (!card) { return; }
        var r = card.getBoundingClientRect();
        card.style.setProperty("--mx", (e.clientX - r.left).toFixed(1) + "px");
        card.style.setProperty("--my", (e.clientY - r.top).toFixed(1) + "px");
    });

    /* ---- 5. dynamic initials avatars for people without a photo ---- */
    var PAIRS = [["#0a192f", "#1e40af"], ["#1e40af", "#2563eb"], ["#0f2b48", "#38bdf8"], ["#1d4ed8", "#60a5fa"],
                 ["#0284c7", "#38bdf8"], ["#0f766e", "#38bdf8"], ["#1e3a8a", "#60a5fa"], ["#0c213d", "#2563eb"]];
    function hash(str) { var h = 0; for (var i = 0; i < str.length; i++) { h = (h * 31 + str.charCodeAt(i)) | 0; } return Math.abs(h); }
    function clean(t) { return (t || "").replace(/\([^)]*\)/g, " ").replace(/[^\p{L}\p{N}\s.'-]/gu, " ").replace(/\s+/g, " ").trim(); }
    function nameFor(img) {
        var a = (img.getAttribute("alt") || "").trim();
        if (a && !/^(user|avatar|profile|image)$/i.test(a)) { return clean(a); }
        var box = img.closest("td") || img.closest("a") || (img.parentElement && img.parentElement.parentElement);
        var t = box ? (box.innerText || "").trim().split("\n")[0] : "";
        return clean(t);
    }
    function avatar(name) {
        var parts = name.split(/\s+/).filter(function (w) { return /[\p{L}\p{N}]/u.test(w[0]); }), ini = ((parts[0] || "?")[0] + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
        var c = PAIRS[hash(name) % PAIRS.length];
        var svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="' + c[0] + '"/><stop offset="1" stop-color="' + c[1] + '"/></linearGradient></defs><rect width="96" height="96" fill="url(#g)"/><circle cx="76" cy="18" r="26" fill="#fff" opacity=".14"/><text x="48" y="48" dy=".35em" text-anchor="middle" font-family="Inter,Arial,sans-serif" font-weight="600" font-size="36" fill="#fff">' + ini + '</text></svg>';
        return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    }
    function avatars(root) {
        (root || document).querySelectorAll('img[src*="default_avatar"]:not([data-tx-avatar])').forEach(function (img) {
            var n = nameFor(img);
            img.dataset.txAvatar = "1";
            if (n && n.length > 1 && n.length < 60) { img.src = avatar(n); img.style.objectFit = "cover"; }
        });
    }

    /* ---- wire up ---- */
    function init() {
        ensureBar(); showFlowerLoader(); relocate(); scan(); avatars();
        if (document.readyState === "complete") {
            hideFlowerLoader();
        } else {
            window.addEventListener("load", hideFlowerLoader, { once: true });
            setTimeout(hideFlowerLoader, 3500);
        }
        var queued = false;
        new MutationObserver(function (list) {
            var need = false;
            for (var i = 0; i < list.length; i++) { if (list[i].addedNodes.length) { need = true; break; } }
            if (!need || queued) { return; }
            queued = true;
            requestAnimationFrame(function () { queued = false; relocate(); scan(); avatars(); });
        }).observe(document.body, { childList: true, subtree: true });
    }
    if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", init); } else { init(); }
})();
