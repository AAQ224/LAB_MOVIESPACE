document.addEventListener("DOMContentLoaded", () => {
    const gridSelector = ".profile-review-list, .movies-grid, .actors-grid";
    const paginationSelector = ".pagination-wrapper";
    const profileSelector = "[data-profile-review-page]";
    const watchlistSelector = "[data-watchlist-page]";
    let activeRequest;

    if ("scrollRestoration" in window.history) {
        window.history.scrollRestoration = "manual";
    }

    function updateProfile(doc, profile, url) {
        const nextProfile = doc.querySelector(profileSelector);
        const stats = document.querySelector("[data-profile-review-stats]");
        const count = document.querySelector("[data-profile-review-count]");
        const nextStats = doc.querySelector("[data-profile-review-stats]");
        const nextCount = doc.querySelector("[data-profile-review-count]");
        if (!nextProfile || !stats || !count || !nextStats || !nextCount) {
            throw new Error("Profile review sections are missing.");
        }

        profile.replaceWith(nextProfile);
        stats.replaceWith(nextStats);
        count.replaceWith(nextCount);

        if (url.searchParams.has("page") &&
            url.searchParams.get("page") !== nextProfile.dataset.profileReviewPage) {
            url.searchParams.set("page", nextProfile.dataset.profileReviewPage);
        }
    }

    async function loadPage(href, mode = "push") {
        if (activeRequest && mode === "push") return;

        const profile = document.querySelector(profileSelector);
        const watchlist = document.querySelector(watchlistSelector);
        const grid = watchlist || profile?.querySelector(".profile-review-list") || document.querySelector(gridSelector);
        const isRefresh = mode === "review" || mode === "watchlist";
        const nav = document.querySelector(paginationSelector);
        if (!grid || (!watchlist && !profile && !nav)) {
            if (!isRefresh) window.location.assign(href);
            return;
        }

        activeRequest?.abort();
        const controller = new AbortController();
        activeRequest = controller;
        const scrollPosition = window.scrollY;

        if (!isRefresh) {
            grid.style.minHeight = `${grid.getBoundingClientRect().height}px`;
            grid.classList.add("pagination-loading");
            grid.setAttribute("aria-busy", "true");
        }

        try {
            const response = await fetch(href, { cache: "no-store", signal: controller.signal });
            if (!response.ok) throw new Error("Could not refresh the page.");
            const doc = new DOMParser().parseFromString(await response.text(), "text/html");
            if (controller.signal.aborted) return;
            const url = new URL(href, window.location.href);

            if (watchlist) {
                const nextWatchlist = doc.querySelector(watchlistSelector);
                if (response.redirected || !nextWatchlist) {
                    throw new Error("Could not refresh the watchlist.");
                }

                const active = document.activeElement;
                const restoreFocus = mode === "watchlist" &&
                    (watchlist.contains(active) || active === document.body);
                watchlist.replaceWith(nextWatchlist);
                if (restoreFocus) {
                    nextWatchlist.querySelector("[data-bookmark-button], [data-watchlist-focus]")
                        ?.focus({ preventScroll: true });
                }
                if (url.searchParams.has("page") &&
                    url.searchParams.get("page") !== nextWatchlist.dataset.watchlistPage) {
                    url.searchParams.set("page", nextWatchlist.dataset.watchlistPage);
                }
            } else if (profile) {
                updateProfile(doc, profile, url);
            } else {
                const nextGrid = doc.querySelector(gridSelector);
                const nextNav = doc.querySelector(paginationSelector);
                if (!nextGrid || !nextNav) throw new Error("Pagination sections are missing.");
                grid.replaceChildren(...nextGrid.childNodes);
                nav.replaceChildren(...nextNav.childNodes);
            }

            if (url.href !== window.location.href) {
                if (mode === "push") window.history.pushState({}, "", url);
                else window.history.replaceState(window.history.state, "", url);
            }
            requestAnimationFrame(() => {
                if (!controller.signal.aborted) {
                    window.scrollTo({ top: scrollPosition, behavior: "instant" });
                }
            });
        } catch (error) {
            if (controller.signal.aborted) return;
            if (isRefresh) throw error;
            window.location.assign(href);
        } finally {
            if (activeRequest === controller) {
                activeRequest = null;
                grid.style.removeProperty("min-height");
                grid.classList.remove("pagination-loading");
                grid.removeAttribute("aria-busy");
            }
        }
    }

    window.movieSpacePagination = {
        refreshProfile: () => loadPage(window.location.href, "review"),
        refreshWatchlist: () => loadPage(window.location.href, "watchlist"),
    };

    document.addEventListener("click", event => {
        const link = event.target.closest(".pagination-wrapper a.pagination-link");
        if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (!document.querySelector(".review-dialog[open]")) loadPage(link.href);
    });

    window.addEventListener("popstate", () => loadPage(window.location.href, "history"));
});
