document.addEventListener("DOMContentLoaded", () => {

    const multiselect = document.getElementById(
        "category-multiselect"
    );

    const trigger = document.getElementById(
        "category-trigger"
    );

    const triggerText = document.getElementById(
        "category-trigger-text"
    );

    const dropdown = document.getElementById(
        "category-options"
    );

    const clearButton = document.getElementById(
        "clear-categories"
    );

    const doneButton = document.getElementById(
        "category-done"
    );

    const chipsContainer = document.getElementById(
        "selected-category-chips"
    );

    if (
        !multiselect ||
        !trigger ||
        !triggerText ||
        !dropdown ||
        !chipsContainer
    ) {
        return;
    }

    const checkboxes = Array.from(
        multiselect.querySelectorAll(
            'input[name="category"]'
        )
    );


    // ==============================
    // Open and Close Dropdown
    // ==============================

    function openDropdown() {

        dropdown.hidden = false;

        trigger.setAttribute("aria-expanded", "true");

    }


    function closeDropdown() {

        dropdown.hidden = true;

        trigger.setAttribute("aria-expanded", "false");

    }


    trigger.addEventListener("click", () => {

        if (dropdown.hidden) {

            openDropdown();

        } else {

            closeDropdown();

        }

    });


    // ==============================
    // Update Selected Categories
    // ==============================

    function updateSelection() {

        const selected = checkboxes.filter(
            checkbox => checkbox.checked
        );

        // Update dropdown button

        if (selected.length === 0) {

            triggerText.textContent = "All Categories";

        } else if (selected.length === 1) {

            triggerText.textContent =
                selected[0].dataset.label;

        } else {

            triggerText.textContent =
                `${selected.length} Categories`;

        }


        // Remove previous chips

        chipsContainer.replaceChildren();


        // Create selected category chips

        selected.forEach(checkbox => {

            const chip = document.createElement("button");

            chip.type = "button";

            chip.className = "category-chip";

            chip.setAttribute(
                "aria-label",
                `Remove ${checkbox.dataset.label}`
            );


            const label = document.createElement("span");

            label.textContent = checkbox.dataset.label;


            const icon = document.createElement("i");

            icon.className = "bi bi-x-lg";

            icon.setAttribute("aria-hidden", "true");


            chip.append(label, icon);


            chip.addEventListener("click", () => {

                checkbox.checked = false;

                updateSelection();

            });


            chipsContainer.appendChild(chip);

        });

    }


    // ==============================
    // Checkbox Events
    // ==============================

    checkboxes.forEach(checkbox => {

        checkbox.addEventListener(
            "change",
            updateSelection
        );

    });


    // ==============================
    // Clear All
    // ==============================

    if (clearButton) {

        clearButton.addEventListener("click", () => {

            checkboxes.forEach(checkbox => {

                checkbox.checked = false;

            });

            updateSelection();

        });

    }


    // ==============================
    // Done Button
    // ==============================

    if (doneButton) {

        doneButton.addEventListener("click", () => {

            closeDropdown();

            trigger.focus();

        });

    }


    // ==============================
    // Close on Outside Click
    // ==============================

    document.addEventListener("click", event => {

        if (!multiselect.contains(event.target)) {

            closeDropdown();

        }

    });


    // ==============================
    // Keyboard Accessibility
    // ==============================

    document.addEventListener("keydown", event => {

        if (
            event.key === "Escape" &&
            !dropdown.hidden
        ) {

            closeDropdown();

            trigger.focus();

        }

    });


    // Restore selected categories on page load

    updateSelection();

});