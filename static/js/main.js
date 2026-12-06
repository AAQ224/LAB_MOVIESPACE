document.addEventListener("DOMContentLoaded", () => {

    const menuToggle = document.getElementById("menu-toggle");
    const navLinks = document.getElementById("nav-links");

    if (menuToggle && navLinks) {

        menuToggle.addEventListener("click", () => {

            const isOpen = navLinks.classList.toggle("open");

            menuToggle.setAttribute("aria-expanded", isOpen);

            const icon = menuToggle.querySelector("use");
            const sprite = icon.getAttribute("href").split("#")[0];
            icon.setAttribute("href", sprite + (isOpen ? "#x" : "#menu"));

        });

    }

    document.querySelectorAll(".alert-close").forEach(button => {

        button.addEventListener("click", () => {

            button.closest(".alert")?.remove();

        });

    });

});
