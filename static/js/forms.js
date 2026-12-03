document.addEventListener("DOMContentLoaded", () => {

    // ==============================
    // Image Preview & Drag and Drop
    // ==============================

    function setupImageUpload(
        inputId,
        uploadId,
        previewId,
        placeholderId
    ) {

        const input = document.getElementById(inputId);

        const upload = document.getElementById(uploadId);

        const preview = document.getElementById(previewId);

        const placeholder = document.getElementById(placeholderId);

        if (!input || !upload || !preview || !placeholder) {
            return;
        }

        let previewUrl = null;

        function showPreview(file) {

            if (!file) {
                return;
            }

            if (!file.type.startsWith("image/")) {

                alert("Please select a valid image file.");

                input.value = "";

                return;

            }

            if (previewUrl) {
                URL.revokeObjectURL(previewUrl);
            }

            previewUrl = URL.createObjectURL(file);

            preview.src = previewUrl;

            preview.hidden = false;

            placeholder.hidden = true;

        }

        upload.setAttribute("tabindex", "0");

        upload.setAttribute("role", "button");

        upload.setAttribute("aria-label", "Choose image");

        upload.addEventListener("click", () => {
            input.click();
        });

        upload.addEventListener("keydown", event => {

            if (event.key === "Enter" || event.key === " ") {

                event.preventDefault();

                input.click();

            }

        });

        input.addEventListener("change", () => {

            showPreview(input.files[0]);

        });

        upload.addEventListener("dragover", event => {

            event.preventDefault();

            upload.classList.add("dragging");

        });

        upload.addEventListener("dragleave", () => {

            upload.classList.remove("dragging");

        });

        upload.addEventListener("drop", event => {

            event.preventDefault();

            upload.classList.remove("dragging");

            const file = event.dataTransfer.files[0];

            if (!file) {
                return;
            }

            if (!file.type.startsWith("image/")) {

                alert("Please select a valid image file.");

                return;

            }

            const dataTransfer = new DataTransfer();

            dataTransfer.items.add(file);

            input.files = dataTransfer.files;

            showPreview(file);

        });

    }


    // Movie Poster

    setupImageUpload(
        "id_featured_image",
        "poster-upload",
        "poster-preview",
        "poster-placeholder"
    );


    // Actor Avatar

    setupImageUpload(
        "id_avatar",
        "avatar-upload",
        "avatar-preview",
        "avatar-placeholder"
    );


    // ==============================
    // Cast Search
    // ==============================

    const castSearch = document.getElementById("cast-search");

    const castOptions = document.querySelectorAll(".cast-option");

    const noResults = document.getElementById("cast-no-results");

    if (castSearch) {

        castSearch.addEventListener("input", () => {

            const query = castSearch.value.trim().toLowerCase();

            let visibleCount = 0;

            castOptions.forEach(option => {

                const name = option.textContent.toLowerCase();

                const matches = name.includes(query);

                option.hidden = !matches;

                if (matches) {
                    visibleCount++;
                }

            });

            if (noResults) {
                noResults.hidden = visibleCount !== 0;
            }

        });

    }


    // ==============================
    // Selected Cast Counter
    // ==============================

    const castCheckboxes = document.querySelectorAll(
        '.cast-option input[type="checkbox"]'
    );

    const selectedCount = document.getElementById(
        "selected-cast-count"
    );

    function updateCastCount() {

        if (!selectedCount) {
            return;
        }

        const count = Array.from(castCheckboxes).filter(
            checkbox => checkbox.checked
        ).length;

        selectedCount.textContent =
            `${count} ${count === 1 ? "actor" : "actors"} selected`;

    }

    castCheckboxes.forEach(checkbox => {

        checkbox.addEventListener("change", updateCastCount);

    });

    updateCastCount();

});