const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const header = document.querySelector(".site-header");
const updateHeader = () => header.classList.toggle("scrolled", window.scrollY > 24);
window.addEventListener("scroll", updateHeader, { passive: true });
updateHeader();

const addContent = header.querySelector(".add-content");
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

document.querySelectorAll("[data-trailer]").forEach(link => {
    link.addEventListener("click", event => {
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
    const slides = [...hero.querySelectorAll("[data-slide]")];
    const indicators = [...hero.querySelectorAll("[data-slide-index]")];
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
        slides.forEach((slide, position) => {
            slide.hidden = position !== current;
            indicators[position].setAttribute("aria-current", String(position === current));
        });
        if (outgoing !== slides[current]) {
            hero.dispatchEvent(new CustomEvent("featurechange", { detail: { outgoing } }));
        }
        schedule();
    }

    controls.querySelectorAll("[data-hero-step]").forEach(button => {
        button.addEventListener("click", () => showSlide(current + Number(button.dataset.heroStep)));
    });
    indicators.forEach((button, index) => button.addEventListener("click", () => showSlide(index)));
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
