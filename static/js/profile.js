document.addEventListener("DOMContentLoaded", () => {

    const avatarInput = document.getElementById("avatar-input");

    const avatarPreview = document.getElementById("avatar-preview");

    const avatarPlaceholder = document.getElementById(
        "avatar-placeholder"
    );

    const avatarFileName = document.getElementById(
        "avatar-file-name"
    );

    let previewUrl = null;

    if (avatarInput && avatarPreview) {

        avatarInput.addEventListener("change", () => {

            const file = avatarInput.files[0];

            if (!file) return;

            if (!file.type.startsWith("image/")) {

                alert("Please select a valid image.");

                avatarInput.value = "";

                return;
            }

            if (file.size > 5 * 1024 * 1024) {

                alert("Profile picture must be smaller than 5 MB.");

                avatarInput.value = "";

                return;
            }

            if (previewUrl) {

                URL.revokeObjectURL(previewUrl);

            }

            previewUrl = URL.createObjectURL(file);

            avatarPreview.src = previewUrl;

            avatarPreview.hidden = false;

            if (avatarPlaceholder) {

                avatarPlaceholder.hidden = true;

            }

            if (avatarFileName) {

                avatarFileName.textContent = file.name;

            }

        });

    }

    // Biography Character Counter

    const bio = document.getElementById("id_bio");

    const bioCount = document.getElementById("bio-count");

    if (bio && bioCount) {

        const updateCount = () => {

            bioCount.textContent = `${bio.value.length} / 500`;

        };

        bio.addEventListener("input", updateCount);

        updateCount();

    }

});