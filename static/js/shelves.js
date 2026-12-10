function initializeShelf(shelf) {
    const track = shelf.querySelector("[data-rail-track]");
    const items = shelf.querySelector("[data-rail-items]");
    const controls = shelf.querySelector("[data-rail-controls]");
    if (!track || !controls) return;
    const [previous, next] = controls.querySelectorAll("button");
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");

    if (window.Swiper) {
        track.classList.add("swiper");
        items.classList.add("swiper-wrapper");
        Array.from(items.children).forEach(item => item.classList.add("swiper-slide"));
        const swiper = new Swiper(track, {
            speed: motion.matches ? 0 : 450,
            spaceBetween: 12,
            slidesPerView: 2.26,
            watchOverflow: true,
            breakpoints: {
                650: { slidesPerView: 3.55, spaceBetween: 14 },
                900: { slidesPerView: 4.5, spaceBetween: 16 },
                1180: { slidesPerView: 6, spaceBetween: 18 },
            },
            a11y: {
                enabled: true,
                prevSlideMessage: previous.getAttribute("aria-label"),
                nextSlideMessage: next.getAttribute("aria-label"),
            },
            navigation: { prevEl: previous, nextEl: next },
        });
        const updateControls = () => { controls.hidden = swiper.isLocked; };
        swiper.on("lock unlock", updateControls);
        motion.addEventListener("change", () => { swiper.params.speed = motion.matches ? 0 : 450; });
        updateControls();
        return;
    }

    function updateControls() {
        const end = track.scrollWidth - track.clientWidth;
        controls.hidden = end <= 1;
        previous.disabled = track.scrollLeft <= 1;
        next.disabled = track.scrollLeft >= end - 1;
    }

    [previous, next].forEach(button => button.addEventListener("click", () => {
        track.scrollBy({
            left: track.clientWidth * Number(button.dataset.railStep),
            behavior: motion.matches ? "instant" : "smooth",
        });
    }));
    track.addEventListener("scroll", updateControls, { passive: true });
    new ResizeObserver(updateControls).observe(track);
    updateControls();
}

document.querySelectorAll("[data-rail]").forEach(initializeShelf);

document.addEventListener("moviespace:ranked-shelf", event => {
    const incoming = event.detail;
    const shelf = document.querySelector('[data-rail="top-films"]');
    const track = shelf.querySelector("[data-rail-track]");
    const nextItems = incoming.querySelector("[data-rail-items]");
    const items = track?.querySelector("[data-rail-items]");
    const swiper = track?.swiper;

    if (!items || !nextItems ||
        Boolean(shelf.querySelector("[data-rail-controls]")) !== Boolean(incoming.querySelector("[data-rail-controls]"))) {
        swiper?.destroy();
        shelf.replaceWith(incoming);
        initializeShelf(incoming);
        return;
    }

    const active = swiper?.slides[swiper.activeIndex]?.dataset.railMovie;
    const existing = new Map([...items.children].map(item => [item.dataset.railMovie, item]));
    const slides = [...nextItems.children].map(next => {
        const item = existing.get(next.dataset.railMovie);
        if (item) {
            item.querySelector("[data-review-rating]").replaceWith(next.querySelector("[data-review-rating]"));
            return item;
        }
        if (swiper) next.classList.add("swiper-slide");
        return next;
    });
    items.replaceChildren(...slides);
    if (swiper) {
        const position = slides.findIndex(slide => slide.dataset.railMovie === active);
        swiper.update();
        swiper.slideTo(position < 0 ? swiper.activeIndex : position, 0);
    }
});
