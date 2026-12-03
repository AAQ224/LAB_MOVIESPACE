document.addEventListener("DOMContentLoaded", () => {

    const lightbox = document.getElementById("gallery-lightbox");

    const lightboxImage = document.getElementById("lightbox-image");

    const closeButton = document.getElementById("lightbox-close");

    const galleryItems = document.querySelectorAll("[data-gallery-src]");

    if (!lightbox || !lightboxImage || !closeButton) {
        return;
    }

    galleryItems.forEach(item => {

        item.addEventListener("click", () => {

            lightboxImage.src = item.dataset.gallerySrc;

            lightbox.showModal();

        });

    });

    closeButton.addEventListener("click", () => {
        lightbox.close();
    });

    lightbox.addEventListener("click", event => {

        if (event.target === lightbox) {
            lightbox.close();
        }

    });

    lightbox.addEventListener("close", () => {
        lightboxImage.removeAttribute("src");
    });

});