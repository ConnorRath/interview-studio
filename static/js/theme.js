// Light or dark theme: your saved choice, otherwise the system setting.
// Loaded in <head> so the page never flashes the wrong colors.
(function () {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  root.dataset.theme = localStorage.getItem("studio-theme") || system;

  document.addEventListener("DOMContentLoaded", function () {
    const button = document.getElementById("theme-toggle");
    const show = () => button.setAttribute("aria-pressed", root.dataset.theme === "dark");
    show();
    button.addEventListener("click", function () {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("studio-theme", root.dataset.theme);
      show();
    });
  });
})();
