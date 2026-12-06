// Feature transition built on the 8B film festival template's reveal (MIT).
// See static/vendor/8b/LICENSE.
const featuredHero = document.querySelector("[data-hero]");
if (window.gsap && featuredHero) {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
        let transition;
        function clearTransition() {
            if (!transition) return;
            gsap.killTweensOf(transition);
            transition.remove();
            transition = null;
        }

        function fadeFeature(event) {
            clearTransition();
            transition = event.detail.outgoing.cloneNode(true);
            transition.removeAttribute("data-slide");
            transition.classList.add("hero-transition");
            transition.hidden = false;
            transition.inert = true;
            transition.setAttribute("aria-hidden", "true");
            featuredHero.append(transition);
            gsap.to(transition, { opacity: 0, duration: .65, ease: "power2.inOut", onComplete: clearTransition });
        }

        featuredHero.addEventListener("featurechange", fadeFeature);
        return () => {
            featuredHero.removeEventListener("featurechange", fadeFeature);
            clearTransition();
        };
    });
}
