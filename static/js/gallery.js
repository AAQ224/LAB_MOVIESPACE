import PhotoSwipeLightbox from "../vendor/photoswipe/photoswipe-lightbox.esm.min.js";

const gallery = document.querySelector("[data-photo-gallery]");
if (gallery) {
    const lightbox = new PhotoSwipeLightbox({
        gallery,
        children: "a[data-pswp-width]",
        pswpModule: () => import("../vendor/photoswipe/photoswipe.esm.min.js"),
        showHideAnimationType: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "none" : "zoom",
    });
    lightbox.init();
}
