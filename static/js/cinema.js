const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const header = document.querySelector(".site-header");
const updateHeader = () => header.classList.toggle("scrolled", window.scrollY > 24);
window.addEventListener("scroll", updateHeader, { passive: true });
updateHeader();

const addContent = header.querySelector(".add-content");
if (addContent) {
    const addContentSummary = addContent.querySelector("summary");
    document.addEventListener("click", event => {
        if (addContent.open && !addContent.contains(event.target)) addContent.open = false;
    });
    addContent.addEventListener("keydown", event => {
        if (event.key === "Escape" && addContent.open) {
            event.preventDefault();
            addContent.open = false;
            addContentSummary.focus();
        }
    });
}

document.querySelectorAll("[data-star-rating]").forEach(rating => {
    const readout = rating.parentElement.querySelector("[data-rating-readout]");
    function showScore() {
        const checked = rating.querySelector("input:checked");
        readout.textContent = checked ? checked.value + " / 5 selected" : "Choose a score";
    }
    rating.addEventListener("change", showScore);
    window.addEventListener("pageshow", showScore);
    showScore();
});

const trailerDialog = document.getElementById("trailer-dialog");
const player = trailerDialog.querySelector("[data-trailer-player]");
const trailerTitle = trailerDialog.querySelector("#trailer-title");
const fallback = trailerDialog.querySelector(".trailer-fallback");
let trailerTrigger;

document.addEventListener("click", event => {
    const link = event.target.closest("[data-trailer]");
    if (!link || event.defaultPrevented) return;
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const videoId = link.dataset.trailer;
    if (!/^[\w-]{11}$/.test(videoId) || !trailerDialog.showModal) return;

    event.preventDefault();
    trailerTrigger = link;
    trailerTitle.textContent = link.dataset.movieTitle + " · Trailer";
    fallback.href = link.href;

    const iframe = document.createElement("iframe");
    iframe.title = trailerTitle.textContent;
    iframe.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture";
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = "strict-origin-when-cross-origin";
    iframe.src = "https://www.youtube-nocookie.com/embed/" + videoId + "?autoplay=1&playsinline=1";
    trailerDialog.showModal();
    player.append(iframe);
    document.dispatchEvent(new Event("trailerchange"));
});

function closeTrailer() {
    player.replaceChildren();
    trailerDialog.close();
}

trailerDialog.querySelector("[data-trailer-close]").addEventListener("click", closeTrailer);
trailerDialog.addEventListener("cancel", event => {
    event.preventDefault();
    closeTrailer();
});
trailerDialog.addEventListener("click", event => {
    if (event.target === trailerDialog) closeTrailer();
});
trailerDialog.addEventListener("close", () => {
    player.replaceChildren();
    trailerTrigger?.focus();
    document.dispatchEvent(new Event("trailerchange"));
});

const hero = document.querySelector("[data-hero]");
const controls = hero?.querySelector("[data-hero-controls]");
if (controls) {
    let slides = [...hero.querySelectorAll("[data-slide]")];
    let indicators = [...hero.querySelectorAll("[data-slide-index]")];
    const pause = controls.querySelector("[data-hero-pause]");
    controls.hidden = false;
    let current = 0;
    let timer;
    let pausePreference = null;

    function isPaused() {
        return pausePreference ?? reducedMotion.matches;
    }

    function updatePauseButton() {
        const paused = isPaused();
        pause.setAttribute("aria-label", paused ? "Play slideshow" : "Pause slideshow");
        pause.firstElementChild.textContent = paused ? "▶" : "Ⅱ";
    }

    function schedule() {
        clearTimeout(timer);
        if (isPaused() || trailerDialog.open) return;
        timer = setTimeout(() => showSlide(current + 1), 6000);
    }

    function showSlide(index) {
        const outgoing = slides[current];
        const next = (index + slides.length) % slides.length;
        if (next !== current && outgoing.contains(document.activeElement)) {
            pause.focus({ preventScroll: true });
        }
        current = next;
        syncSlideState();
        if (outgoing !== slides[current]) {
            hero.dispatchEvent(new CustomEvent("featurechange", { detail: { outgoing } }));
        }
        schedule();
    }

    function syncSlideState() {
        slides.forEach((slide, position) => {
            slide.hidden = position !== current;
            indicators[position].setAttribute("aria-current", String(position === current));
        });
    }

    controls.addEventListener("click", event => {
        const button = event.target.closest("[data-hero-step], [data-slide-index]");
        if (!button) return;
        const { heroStep, slideIndex } = button.dataset;
        showSlide(slideIndex === undefined ? current + Number(heroStep) : Number(slideIndex));
    });

    hero.addEventListener("moviespace:hero-rankings", event => {
        const nextHero = event.detail;
        const activeMovie = slides[current].dataset.featureMovie;
        const existing = new Map(slides.map(slide => [slide.dataset.featureMovie, slide]));
        const incoming = [...nextHero.querySelectorAll("[data-slide]")];
        const nextIndicators = [...nextHero.querySelectorAll("[data-slide-index]")];
        if (!incoming.length || incoming.length !== nextIndicators.length) return;

        slides = incoming.map(slide => {
            const liveSlide = existing.get(slide.dataset.featureMovie);
            if (!liveSlide) return slide;
            liveSlide.querySelector(".hero-rating").replaceWith(slide.querySelector(".hero-rating"));
            existing.delete(slide.dataset.featureMovie);
            return liveSlide;
        });
        existing.forEach(slide => slide.remove());
        let anchor = controls;
        for (const slide of [...slides].reverse()) {
            if (slide.nextElementSibling !== anchor) hero.insertBefore(slide, anchor);
            anchor = slide;
        }

        current = slides.findIndex(slide => slide.dataset.featureMovie === activeMovie);
        if (current < 0) current = 0;
        indicators = nextIndicators;
        controls.querySelector(".hero-indicators").replaceChildren(...indicators);
        syncSlideState();
    });
    pause.addEventListener("click", () => {
        pausePreference = !isPaused();
        updatePauseButton();
        schedule();
    });
    document.addEventListener("trailerchange", schedule);
    reducedMotion.addEventListener("change", event => {
        if (event.matches && pausePreference === false) pausePreference = null;
        updatePauseButton();
        schedule();
    });
    updatePauseButton();
    showSlide(0);
}
