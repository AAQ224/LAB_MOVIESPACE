document.addEventListener("DOMContentLoaded", () => {

    const toasts = document.querySelectorAll(
        ".site-toast"
    );

    function initializeToast(toast) {

        let timer;

        const closeButton = toast.querySelector(
            ".toast-close"
        );

        function closeToast() {

            clearTimeout(timer);

            toast.remove();

        }


        // Manual dismiss

        if (closeButton) {

            closeButton.addEventListener(
                "click",
                closeToast
            );

        }


        // Automatically dismiss success and info messages

        const autoDismiss =
            toast.classList.contains("success") ||
            toast.classList.contains("info");

        if (autoDismiss) {

            function scheduleDismiss() {

                clearTimeout(timer);

                timer = setTimeout(
                    closeToast,
                    6000
                );

            }

            scheduleDismiss();


            // Pause timer when hovering

            toast.addEventListener("mouseenter", () => {

                clearTimeout(timer);

            });

            toast.addEventListener(
                "mouseleave",
                scheduleDismiss
            );


            // Keyboard accessibility

            toast.addEventListener("focusin", () => {

                clearTimeout(timer);

            });

            toast.addEventListener("focusout", event => {

                if (!toast.contains(event.relatedTarget)) {

                    scheduleDismiss();

                }

            });

        }

    }

    toasts.forEach(initializeToast);

    document.addEventListener("moviespace:toast", event => {
        const { message, type, container } = event.detail;
        const isError = type === "error";
        let stack = container || document.querySelector(".toast-stack:not(.review-dialog-notifications)");
        if (!stack) {
            stack = document.createElement("div");
            stack.className = "toast-stack";
            stack.setAttribute("aria-label", "Notifications");
            document.querySelector(".main-content").prepend(stack);
        }

        const toast = document.createElement("div");
        toast.className = `site-toast ${isError ? "error" : "success"}`;
        toast.setAttribute("role", isError ? "alert" : "status");

        const icon = document.createElement("i");
        icon.className = isError ? "bi bi-exclamation-circle-fill" : "bi bi-check-circle-fill";
        icon.setAttribute("aria-hidden", "true");

        const content = document.createElement("span");
        content.textContent = message;

        const close = document.createElement("button");
        close.type = "button";
        close.className = "toast-close";
        close.setAttribute("aria-label", "Close notification");
        const closeIcon = document.createElement("i");
        closeIcon.className = "bi bi-x-lg";
        closeIcon.setAttribute("aria-hidden", "true");
        close.append(closeIcon);

        toast.append(icon, content, close);
        stack.append(toast);
        initializeToast(toast);
    });

});
