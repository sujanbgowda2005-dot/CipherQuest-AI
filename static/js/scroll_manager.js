
/*
  CIPHERQUEST AI
  Smart Scroll Position Manager

  Preserves scroll position after same-page form
  submissions without changing Flask routes.
*/

(function () {
    "use strict";

    const STORAGE_KEY = "cipherquest_scroll_state";
    const MAX_AGE_MS = 30000;

    function getPageKey() {
        return window.location.pathname;
    }

    function saveScrollPosition() {
        try {
            const state = {
                path: getPageKey(),
                scrollY: window.scrollY,
                timestamp: Date.now()
            };

            sessionStorage.setItem(
                STORAGE_KEY,
                JSON.stringify(state)
            );
        } catch (error) {
            console.warn(
                "Scroll position could not be saved.",
                error
            );
        }
    }

    function restoreScrollPosition() {
        let state;

        try {
            const saved = sessionStorage.getItem(STORAGE_KEY);

            if (!saved) {
                return;
            }

            sessionStorage.removeItem(STORAGE_KEY);
            state = JSON.parse(saved);
        } catch (error) {
            return;
        }

        if (!state) {
            return;
        }

        if (state.path !== getPageKey()) {
            return;
        }

        if (Date.now() - state.timestamp > MAX_AGE_MS) {
            return;
        }

        const targetY = Math.max(0, Number(state.scrollY) || 0);

        function restore() {
            window.scrollTo({
                top: targetY,
                behavior: "instant"
            });
        }

        requestAnimationFrame(() => {
            restore();

            requestAnimationFrame(restore);
        });
    }

    document.addEventListener("submit", function (event) {
        const form = event.target;

        if (!(form instanceof HTMLFormElement)) {
            return;
        }

        if (event.defaultPrevented) {
            return;
        }

        const method = (
            form.getAttribute("method") || "GET"
        ).toUpperCase();

        if (method !== "POST") {
            return;
        }

        const action = new URL(
            form.getAttribute("action") || window.location.href,
            window.location.href
        );

        // Only preserve scroll for same-page submissions.
        if (
            action.origin !== window.location.origin ||
            action.pathname !== window.location.pathname
        ) {
            return;
        }

        saveScrollPosition();
    });

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            restoreScrollPosition,
            { once: true }
        );
    } else {
        restoreScrollPosition();
    }
})();
