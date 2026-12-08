document.addEventListener("DOMContentLoaded", () => {

    let loading = false;

    const selector = ".movies-grid, .actors-grid";

    async function loadPage(url, push = true) {

        if (loading) {
            return;
        }

        const grid = document.querySelector(selector);

        const nav = document.querySelector(
            ".pagination-wrapper"
        );

        if (!grid || !nav) {

            window.location.href = url;

            return;

        }

        loading = true;

        // Save current scroll position

        const scrollPosition = window.scrollY;

        // Preserve grid height

        const height = grid.getBoundingClientRect().height;

        grid.classList.add("pagination-loading");

        grid.setAttribute("aria-busy", "true");

        try {

            // Fetch the requested page

            const response = await fetch(url);

            if (!response.ok) {

                throw new Error("Request failed");

            }

            const html = await response.text();

            const parser = new DOMParser();

            const doc = parser.parseFromString(
                html,
                "text/html"
            );

            // Extract updated cards

            const nextGrid = doc.querySelector(selector);

            const nextNav = doc.querySelector(
                ".pagination-wrapper"
            );

            if (!nextGrid || !nextNav) {

                window.location.href = url;

                return;

            }

            // Prevent layout shifts

            grid.style.minHeight = `${height}px`;

            // Update cards

            grid.innerHTML = nextGrid.innerHTML;

            // Update pagination controls

            nav.innerHTML = nextNav.innerHTML;

            // Update browser URL

            if (push) {

                window.history.pushState(
                    {},
                    "",
                    url
                );

            }

            // Restore scroll position

            window.scrollTo({
                top: scrollPosition,
                behavior: "instant"
            });

        } catch (error) {

            console.error("Pagination error:", error);

            window.location.href = url;

        } finally {

            grid.classList.remove("pagination-loading");

            grid.removeAttribute("aria-busy");

            loading = false;

        }

    }


    // Handle pagination clicks

    document.addEventListener("click", event => {

        const link = event.target.closest(
            "a.pagination-link"
        );

        if (!link) {
            return;
        }

        if (
            event.button !== 0 ||
            event.ctrlKey ||
            event.metaKey ||
            event.shiftKey ||
            event.altKey
        ) {

            return;

        }

        event.preventDefault();

        loadPage(link.href);

    });


    // Browser Back and Forward

    window.addEventListener("popstate", () => {

        if (loading) {

            window.location.reload();

        } else {

            loadPage(window.location.href, false);

        }

    });

});