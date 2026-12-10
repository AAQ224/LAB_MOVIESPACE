(() => {
    const dialog = document.getElementById("review-dialog");
    if (!dialog) return;

    const form = dialog.querySelector("form");
    const title = dialog.querySelector("[data-review-dialog-title]");
    const movie = dialog.querySelector("[data-review-dialog-movie]");
    const loading = dialog.querySelector("[data-review-loading]");
    const editFields = dialog.querySelector("[data-review-edit-fields]");
    const confirmation = dialog.querySelector("[data-review-confirmation]");
    const deleteIcon = dialog.querySelector("[data-review-delete-icon]");
    const notifications = dialog.querySelector("[data-review-notifications]");
    const submit = dialog.querySelector("[data-review-submit]");
    const cancel = dialog.querySelector("[data-review-cancel]");
    const textField = form.elements.namedItem("text");
    const scores = [...form.querySelectorAll('input[name="score"]')];
    const scoreError = dialog.querySelector("#review-edit-score-error");
    const textError = dialog.querySelector("#review-edit-text-error");
    let active;

    function notify(message, type, container) {
        document.dispatchEvent(new CustomEvent("moviespace:toast", {
            detail: { message, type, container },
        }));
    }

    function clearErrors() {
        notifications.replaceChildren();
        for (const error of [scoreError, textError]) {
            error.hidden = true;
            error.textContent = "";
        }
        [textField, ...scores].forEach(field => field.removeAttribute("aria-invalid"));
    }

    function showErrors(errors) {
        const fields = [
            [errors.score, scoreError, scores],
            [errors.text, textError, [textField]],
        ];
        let firstInvalid;
        for (const [messages, error, inputs] of fields) {
            if (!messages?.length) continue;
            error.textContent = messages.join(" ");
            error.hidden = false;
            inputs.forEach(input => input.setAttribute("aria-invalid", "true"));
            firstInvalid ??= inputs.find(input => input.checked) || inputs[0];
        }
        if (errors.__all__?.length || !firstInvalid) {
            notify(errors.__all__?.join(" ") || "Please check your review.", "error", notifications);
        }
        firstInvalid?.focus();
    }

    function requestError(response, data) {
        if (response.status === 401 || response.redirected) return "Your session has expired. Please sign in again.";
        if (data?.message) return data.message;
        if (response.status === 403) return "This action was denied. If your session ended, sign in again.";
        if (response.status === 404) return "This review no longer exists.";
        return "Could not complete the review action. Please try again.";
    }

    function closeDialog() {
        const operation = active;
        if (!operation || operation.pending) return;
        active = null;
        dialog.close();
        const replacement = document.querySelector(
            `[data-review-id="${operation.id}"] .review-action-toggle`
        );
        const target = operation.trigger.isConnected ? operation.trigger :
            replacement || document.querySelector("[data-review-focus]");
        target?.focus({ preventScroll: true });
    }

    document.addEventListener("beforetoggle", event => {
        const menu = event.target;
        if (!menu.matches?.(".review-menu")) return;
        const invoker = menu.previousElementSibling;
        const opening = event.newState === "open";
        invoker.setAttribute("aria-expanded", String(opening));
        if (!opening) return;

        const bounds = invoker.getBoundingClientRect();
        menu.style.right = `${Math.max(8, document.documentElement.clientWidth - bounds.right)}px`;
        const opensUp = bounds.bottom + 100 > window.innerHeight && bounds.top > 100;
        menu.style.top = opensUp ? "auto" : `${bounds.bottom + 4}px`;
        menu.style.bottom = opensUp ? `${window.innerHeight - bounds.top + 4}px` : "auto";
    }, true);

    document.addEventListener("click", async event => {
        const button = event.target.closest("[data-review-action]");
        if (!button || active || document.querySelector("dialog[open], .pswp--open")) return;

        const menu = button.closest(".review-menu");
        const operation = {
            id: menu.closest("[data-review-id]").dataset.reviewId,
            trigger: menu.previousElementSibling,
            editing: button.dataset.reviewAction === "edit",
            url: button.dataset.reviewUrl,
            pending: false,
        };
        active = operation;
        menu.hidePopover();
        form.reset();
        clearErrors();
        title.textContent = operation.editing ? "Edit Review" : "Delete Review?";
        movie.textContent = menu.dataset.reviewMovie;
        confirmation.hidden = operation.editing;
        deleteIcon.hidden = operation.editing;
        loading.hidden = !operation.editing;
        editFields.hidden = true;
        submit.textContent = operation.editing ? "Save Changes" : "Delete Review";
        submit.classList.toggle("btn-primary", operation.editing);
        submit.classList.toggle("btn-danger", !operation.editing);
        submit.disabled = operation.editing;
        dialog.showModal();

        if (!operation.editing) return;
        try {
            const response = await fetch(operation.url, { cache: "no-store" });
            const data = await response.json().catch(() => null);
            if (active !== operation) return;
            if (!response.ok || !data?.success) throw new Error(requestError(response, data));

            textField.value = data.text;
            const score = scores.find(input => Number(input.value) === data.score);
            if (score) {
                score.checked = true;
                score.dispatchEvent(new Event("change", { bubbles: true }));
            }
            editFields.hidden = false;
            submit.disabled = false;
            if (document.activeElement === cancel) textField.focus();
        } catch (error) {
            if (active === operation) {
                notify(error.message || "Could not load this review.", "error", notifications);
            }
        } finally {
            if (active === operation) loading.hidden = true;
        }
    });

    cancel.addEventListener("click", closeDialog);
    dialog.addEventListener("cancel", event => {
        event.preventDefault();
        closeDialog();
    });

    async function refreshReviews() {
        if (document.querySelector("[data-profile-review-page]")) {
            await window.movieSpacePagination.refreshProfile();
            return;
        }

        const response = await fetch(window.location.href, { cache: "no-store" });
        if (!response.ok) throw new Error("Could not refresh reviews.");
        const doc = new DOMParser().parseFromString(await response.text(), "text/html");

        for (const section of document.querySelectorAll("[data-review-refresh]")) {
            const selector = `[data-review-refresh="${section.dataset.reviewRefresh}"]`;
            const updated = doc.querySelector(selector);
            if (!updated) throw new Error("Review section is missing.");
            section.replaceWith(updated);
        }

        const hero = document.querySelector("[data-hero]");
        if (!hero) return;
        const nextHero = doc.querySelector("[data-hero]");
        if (hero.querySelector("[data-hero-controls]")) {
            hero.dispatchEvent(new CustomEvent("moviespace:hero-rankings", { detail: nextHero }));
        } else {
            const nextRating = nextHero.querySelector(".hero-rating");
            if (nextRating) hero.querySelector(".hero-rating")?.replaceWith(nextRating);
        }

        const shelf = doc.querySelector('[data-rail="top-films"]');
        document.dispatchEvent(new CustomEvent("moviespace:ranked-shelf", { detail: shelf }));

        const recent = document.getElementById("recent-films");
        const rankings = new Map([...doc.querySelectorAll("#recent-films [data-review-rating]")]
            .map(rating => [rating.dataset.reviewRating, rating]));
        recent?.querySelectorAll("[data-review-rating]").forEach(rating => {
            const next = rankings.get(rating.dataset.reviewRating);
            if (next) rating.replaceWith(next);
        });
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();
        const operation = active;
        if (!operation || operation.pending || submit.disabled) return;

        operation.pending = true;
        clearErrors();
        const formData = new FormData(form);
        cancel.disabled = true;
        submit.disabled = true;
        textField.readOnly = true;
        scores.forEach(input => { input.disabled = true; });
        form.setAttribute("aria-busy", "true");

        let success;
        let refreshFailed = false;
        let fieldErrors;
        const scroll = window.scrollY;
        try {
            const response = await fetch(operation.url, { method: "POST", body: formData });
            const data = await response.json().catch(() => null);
            if (response.status === 400 && data?.errors) {
                fieldErrors = data.errors;
            } else if (!response.ok || !data?.success) {
                throw new Error(requestError(response, data));
            } else {
                success = data.message;
                try {
                    await refreshReviews();
                } catch {
                    refreshFailed = true;
                }
            }
        } catch (error) {
            notify(error.message || "Could not save your change.", "error", notifications);
        } finally {
            operation.pending = false;
            cancel.disabled = false;
            submit.disabled = false;
            textField.readOnly = false;
            scores.forEach(input => { input.disabled = false; });
            form.removeAttribute("aria-busy");
        }

        if (fieldErrors) showErrors(fieldErrors);
        if (success) {
            closeDialog();
            requestAnimationFrame(() => window.scrollTo({ top: scroll, behavior: "instant" }));
            if (refreshFailed) {
                notify(`${success} Reload the page to see the updated reviews.`, "error");
            } else {
                notify(success, "success");
            }
        }
    });
})();
