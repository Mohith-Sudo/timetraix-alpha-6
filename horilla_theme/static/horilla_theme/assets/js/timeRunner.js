/**
 * Alpha navbar stopwatch — cumulative Login / Logout time for today.
 *
 * - Starts / resumes when the employee is clocked in (Attendance Login)
 * - Pauses when they Logout (clock-out) and keeps today's total frozen
 * - Next Login the same day continues from the saved total
 * - A fresh calendar day resets to 00:00:00 (yesterday never carries over)
 * - Uses wall-clock anchors so the display stays smooth (no setInterval drift)
 */
(function (window, $) {
    "use strict";

    var timerId = null;
    var atWorkSeconds = 0;
    var baseSeconds = 0;
    var tickStartedAt = 0;
    var running = false;
    var activeDayKey = "";
    var whiteLabelCompany =
        ($("#whiteLabelCompany").data("company") || "Alpha").toString();

    function pad(n) {
        return n < 10 ? "0" + n : String(n);
    }

    function localDayKey(d) {
        d = d || new Date();
        return (
            d.getFullYear() +
            "-" +
            pad(d.getMonth() + 1) +
            "-" +
            pad(d.getDate())
        );
    }

    function secondsToDuration(seconds) {
        seconds = Math.max(0, Math.floor(Number(seconds) || 0));
        var hours = Math.floor(seconds / 3600);
        var minutes = Math.floor((seconds % 3600) / 60);
        var remainingSeconds = Math.floor(seconds % 60);
        return pad(hours) + ":" + pad(minutes) + ":" + pad(remainingSeconds);
    }

    function readStateFromDom() {
        var $node = $(".at_work_seconds").first();
        if (!$node.length) {
            atWorkSeconds = Math.max(0, Math.floor(Number(window.at_work_seconds) || 0));
            running = !!window.run;
            baseSeconds = atWorkSeconds;
            tickStartedAt = Date.now();
            activeDayKey = localDayKey();
            return;
        }
        var raw = $node.data("at-work-seconds");
        atWorkSeconds = Math.max(0, Math.floor(Number(raw) || 0));
        running = String($node.data("run")) === "1" || Number($node.data("run")) === 1;
        window.at_work_seconds = atWorkSeconds;
        window.run = running ? 1 : 0;
        baseSeconds = atWorkSeconds;
        tickStartedAt = Date.now();
        activeDayKey = localDayKey();
    }

    function currentSeconds() {
        if (!running) {
            return atWorkSeconds;
        }
        var elapsed = Math.floor((Date.now() - tickStartedAt) / 1000);
        return baseSeconds + Math.max(0, elapsed);
    }

    function paint() {
        atWorkSeconds = currentSeconds();
        window.at_work_seconds = atWorkSeconds;
        var label = secondsToDuration(atWorkSeconds);
        $(".time-runner").not("title").text(label);
        $(".at-work-seconds-display").text(label);
        if (running) {
            $("title.time-runner").text(" " + whiteLabelCompany + " | " + label);
        } else {
            $("title.time-runner").text(whiteLabelCompany);
        }
    }

    function clearTick() {
        if (timerId !== null) {
            clearInterval(timerId);
            timerId = null;
        }
    }

    function resetForFreshDay() {
        clearTick();
        running = false;
        atWorkSeconds = 0;
        baseSeconds = 0;
        tickStartedAt = Date.now();
        window.at_work_seconds = 0;
        window.run = 0;
        activeDayKey = localDayKey();
        paint();
        // Re-sync Login/Logout button from the server for the new day
        var box = document.getElementById("attendance-activity-container");
        if (box && window.htmx && typeof window.htmx.ajax === "function") {
            try {
                window.htmx.ajax("GET", window.location.pathname + window.location.search, {
                    target: "#attendance-activity-container",
                    select: "#attendance-activity-container",
                    swap: "outerHTML",
                });
            } catch (e) {
                /* ignore — display already reset */
            }
        }
    }

    function ensureFreshDay() {
        var nowKey = localDayKey();
        if (!activeDayKey) {
            activeDayKey = nowKey;
            return;
        }
        if (nowKey !== activeDayKey) {
            resetForFreshDay();
        }
    }

    function startTick() {
        clearTick();
        if (!running) {
            return;
        }
        tickStartedAt = Date.now();
        baseSeconds = atWorkSeconds;
        // ~4 Hz paint keeps HH:MM:SS smooth without burning CPU
        timerId = setInterval(function () {
            ensureFreshDay();
            if (!running) {
                return;
            }
            paint();
        }, 250);
    }

    function initTimeRunner() {
        readStateFromDom();
        ensureFreshDay();
        paint();
        startTick();
    }

    window.secondsToDuration = secondsToDuration;
    window.initTimeRunner = initTimeRunner;

    $(function () {
        initTimeRunner();
    });

    document.body.addEventListener("htmx:afterSwap", function (event) {
        var target = event.target;
        if (
            target &&
            (target.id === "attendance-activity-container" ||
                (target.querySelector &&
                    target.querySelector("#attendance-activity-container, .at_work_seconds")))
        ) {
            initTimeRunner();
        }
    });

    // Keep accurate if the tab was backgrounded (browsers throttle intervals)
    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") {
            ensureFreshDay();
            if (running) {
                paint();
            }
        }
    });
})(window, window.jQuery);
