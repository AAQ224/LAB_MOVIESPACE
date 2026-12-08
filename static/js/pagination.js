document.addEventListener("DOMContentLoaded", () => {

    let isLoading = false;

    const gridSelector = ".movies-grid, .actors-grid";

    async function loadPage(url, updateHistory = true) {

        if (isLoading) return;

        const currentGrid = document.querySelector(gridSelector);
        const currentPagination = document.querySelector(
            ".pagination-wrapper"
        );

        if (!currentGrid || !currentPagination) {
            window.location.href = url;
            return;
        }

        isLoading = true;

        // Save the current scroll position
        const scrollPosition = window.scrollY;

        // Prevent layout shifts when the next page is shorter
        const currentHeight = currentGrid.getBoundingClientRect().height;

        currentGrid.classList.add("pagination-loading");
        currentPagination.classList.add("pagination-loading");

        currentGrid.setAttribute("aria-busy", "true");

        try {

            // Request the next page from Django
            const response = await fetch(url);

            if (!response.ok) {
                throw new Error("Failed to load page");
            }

            const html = await response.text();

            // Convert the response into an HTML document
            const parser = new DOMParser();

            const newDocument = parser.parseFromString(
                html,
                "text/html"
            );

            // Extract the new results
            const newGrid = newDocument.querySelector(gridSelector);

            const newPagination = newDocument.querySelector(
                ".pagination-wrapper"
            );

            if (!newGrid || !newPagination) {
                window.location.href = url;
                return;
            }

            // Replace only the cards
            currentGrid.style.minHeight = `${currentHeight}px`;

            currentGrid.innerHTML = newGrid.innerHTML;

            // Replace the pagination controls
            currentPagination.innerHTML = newPagination.innerHTML;

            // Update the browser URL
            if (updateHistory) {

                window.history.pushState(
                    { pagination: true },
                    "",
                    url
                );

            }

            // Restore the original scroll position
            window.scrollTo({
                top: scrollPosition,
                behavior: "instant"
            });

        } catch (error) {

            console.error("Pagination error:", error);

            // Fallback to normal navigation
            window.location.href = url;

        } finally {

            currentGrid.classList.remove("pagination-loading");

            currentPagination.classList.remove(
                "pagination-loading"
            );

            currentGrid.removeAttribute("aria-busy");

            isLoading = false;

        }

    }


    // Handle pagination clicks
    document.addEventListener("click", event => {

        const link = event.target.closest(
            "a.pagination-link"
        );

        if (!link) return;

        // Allow opening links in a new tab
        if (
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


    // Support browser Back and Forward buttons
    window.addEventListener("popstate", () => {

        loadPage(window.location.href, false);

    });

});