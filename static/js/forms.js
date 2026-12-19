// Turn off a form's button once it is pressed, so a double click can't make two paid AI calls.
document.addEventListener("submit", (event) => {
  if (event.submitter) event.submitter.disabled = true;
});
// Coming back with the browser's Back button restores the page as it was, button still off.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) document.querySelectorAll("button:disabled").forEach((button) => { button.disabled = false; });
});
