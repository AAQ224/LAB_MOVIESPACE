document.addEventListener("DOMContentLoaded", () => {

    const toasts = document.querySelectorAll(
        ".site-toast"
    );

    toasts.forEach(toast => {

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

    });

});