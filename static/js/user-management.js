document.addEventListener("DOMContentLoaded", () => {
    const dialog = document.querySelector("#manage-groups-dialog");
    const form = dialog.querySelector("form");
    const options = form.querySelector("fieldset");
    const save = form.querySelector("[type=submit]");
    const cancel = form.querySelector("[data-group-close]");
    const status = form.querySelector("[data-group-status]");
    const notifications = form.querySelector("[data-group-notifications]");
    const effective = form.querySelector("[data-group-effective]");
    let trigger;
    let loading;
    let saving = false;

    function toast(message, type, container) {
        document.dispatchEvent(new CustomEvent("moviespace:toast", {
            detail: { message, type, container },
        }));
    }

    async function fetchGroups(method, extra = {}) {
        const response = await fetch(trigger.dataset.url, { method, cache: "no-store", ...extra });
        if (response.redirected) throw new Error("Please sign in again to manage groups.");
        const data = await response.json().catch(() => null);
        if (!response.ok || !Array.isArray(data?.lab_groups) ||
            !Array.isArray(data?.groups) || !Array.isArray(data?.effective_permissions)) {
            throw new Error(data?.message || "Unable to manage groups. Please try again.");
        }
        return data;
    }

    function showGroups(data) {
        for (const checkbox of options.querySelectorAll("[name=groups]")) {
            checkbox.checked = data.lab_groups.includes(checkbox.value);
        }
        const permissions = new Set(data.effective_permissions);
        const capabilities = [];
        for (const [app, model] of [["movies", "movie"], ["actors", "actor"]]) {
            const actions = ["add", "change", "delete"].filter(action =>
                permissions.has(app + "." + action + "_" + model)
            );
            if (actions.length) capabilities.push(app + " (" + actions.join(", ") + ")");
        }
        if (permissions.has("movies.delete_review")) capabilities.push("delete others' reviews");
        effective.querySelector("[data-group-capabilities]").textContent =
            data.is_active ? capabilities.join(" / ") || "Standard member access." : "Inactive account.";
        effective.hidden = false;
    }

    document.addEventListener("click", async event => {
        const button = event.target.closest("[data-manage-groups]");
        if (!button || dialog.open) return;

        trigger = button;
        notifications.replaceChildren();
        form.reset();
        options.disabled = true;
        save.disabled = true;
        effective.hidden = true;
        status.textContent = "Loading group memberships...";
        status.hidden = false;
        form.querySelector("[data-group-username]").textContent = trigger.dataset.username;
        dialog.showModal();
        const controller = new AbortController();
        loading = controller;
        try {
            const data = await fetchGroups("GET", { signal: controller.signal });
            if (controller.signal.aborted) return;
            showGroups(data);
            options.disabled = false;
            save.disabled = false;
        } catch (error) {
            if (!controller.signal.aborted) toast(error.message, "error", notifications);
        } finally {
            if (loading === controller) status.hidden = true;
        }
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (saving || save.disabled) return;
        const body = new FormData(form);
        saving = true;
        options.disabled = true;
        save.disabled = true;
        cancel.disabled = true;
        notifications.replaceChildren();
        try {
            const data = await fetchGroups("POST", { body });
            trigger.closest(".managed-user").querySelector("[data-user-groups]").textContent =
                data.groups.join(", ") || "None";
            dialog.close();
            toast(data.message, "success");
        } catch (error) {
            toast(error.message, "error", notifications);
        } finally {
            saving = false;
            options.disabled = false;
            save.disabled = false;
            cancel.disabled = false;
        }
    });

    cancel.addEventListener("click", () => dialog.close());
    dialog.addEventListener("cancel", event => {
        if (saving) event.preventDefault();
    });
    dialog.addEventListener("close", () => {
        loading?.abort();
        trigger?.focus({ preventScroll: true });
    });
});
