document.addEventListener("DOMContentLoaded", () => {
    const session = document.querySelector("#bookmark-session");
    if (!session) return;

    const pending = new Set();
    let sessionExpired = false;
    let queue = Promise.resolve();

    function controls(movieId) {
        return document.querySelectorAll(`[data-bookmark-button][data-movie-id="${movieId}"]`);
    }

    function setBusy(movieId, busy) {
        for (const button of controls(movieId)) {
            button.disabled = busy;
            if (busy) button.setAttribute("aria-busy", "true");
            else button.removeAttribute("aria-busy");
        }
    }

    function updateControls(movieId, saved) {
        for (const button of controls(movieId)) {
            button.dataset.bookmarked = String(saved);
            button.setAttribute("aria-pressed", String(saved));
            button.setAttribute("aria-label", saved ? "Remove from watchlist" : "Add to watchlist");
            const icon = button.querySelector(".bi");
            icon.classList.toggle("bi-bookmark-fill", saved);
            icon.classList.toggle("bi-bookmark", !saved);
            const label = button.querySelector("[data-bookmark-label]");
            if (label) label.textContent = saved ? "Saved to Watchlist" : "Add to Watchlist";
        }
    }

    function toast(message, type = "error") {
        document.dispatchEvent(new CustomEvent("moviespace:toast", { detail: { message, type } }));
    }

    function promptSignIn() {
        sessionExpired = true;
        toast("Please sign in to manage your watchlist.");
        const login = new URL(session.dataset.loginUrl, window.location.href);
        login.searchParams.set("next", window.location.pathname + window.location.search);
        for (const button of document.querySelectorAll("[data-bookmark-button]")) {
            const link = document.createElement("a");
            link.href = login.href;
            link.className = button.className;
            link.setAttribute("aria-label", "Sign in to manage your watchlist");
            link.title = "Sign in to manage your watchlist";
            link.append(...button.childNodes);
            button.replaceWith(link);
        }
    }

    async function updateBookmark(button, movieId) {
        const url = button.dataset.bookmarked === "true"
            ? button.dataset.bookmarkRemoveUrl
            : button.dataset.bookmarkAddUrl;
        try {
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Accept": "application/json",
                    "X-CSRFToken": session.querySelector("[name=csrfmiddlewaretoken]").value,
                },
                credentials: "same-origin",
            });
            if (response.status === 401 || response.redirected) {
                promptSignIn();
                return;
            }

            if (!response.ok) throw new Error("Bookmark request failed.");
            const result = await response.json();
            if (result.success !== true || result.movie_id !== Number(movieId) ||
                typeof result.bookmarked !== "boolean" ||
                !Number.isSafeInteger(result.bookmark_count) || result.bookmark_count < 0 ||
                typeof result.message !== "string") {
                throw new Error("Invalid bookmark response.");
            }

            updateControls(movieId, result.bookmarked);
            for (const count of document.querySelectorAll("[data-bookmark-count]")) {
                count.textContent = result.bookmark_count;
            }
            toast(result.message, "success");

            if (document.querySelector("[data-watchlist-page]")) {
                try {
                    await window.movieSpacePagination.refreshWatchlist();
                } catch {
                    if (!result.bookmarked) {
                        for (const control of controls(movieId)) control.closest(".movie-card")?.remove();
                    }
                    toast("Your watchlist changed. Refresh the page to see the latest results.");
                }
            }
        } catch {
            toast("Unable to update your watchlist. Please try again.");
        }
    }

    document.addEventListener("click", event => {
        const button = event.target.closest("[data-bookmark-button]");
        if (!button || sessionExpired) return;
        const { movieId } = button.dataset;
        if (!/^\d+$/.test(movieId) || pending.has(movieId)) return;

        pending.add(movieId);
        setBusy(movieId, true);
        // Serialize writes so an older response cannot overwrite the latest count.
        queue = queue.then(async () => {
            try {
                if (!sessionExpired) {
                    await updateBookmark(button, movieId);
                }
            } finally {
                pending.delete(movieId);
                setBusy(movieId, false);
            }
        });
    });
});
