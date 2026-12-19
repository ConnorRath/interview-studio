// Home page scroll effects: sections fade in, and the lines between steps draw as you scroll.
const root = document.documentElement;

const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    entry.target.classList.add("is-revealed");
    observer.unobserve(entry.target);
  }
}, { rootMargin: "0px 0px -12% 0px", threshold: 0.08 });
document.querySelectorAll("[data-reveal]").forEach((element) => observer.observe(element));

const stages = document.querySelectorAll("[data-stage]");
const connectors = [...document.querySelectorAll("[data-connector]")].map((element) => {
  const line = element.querySelector(".connector-blue");
  const length = line.getTotalLength();
  line.style.strokeDasharray = length;
  return { element, line, length, tag: element.querySelector(".process-tag") };
});

function update() {
  const middle = window.innerHeight / 2;
  for (const { element, line, length, tag } of connectors) {
    const box = element.getBoundingClientRect();
    const drawn = Math.min(1, Math.max(0, (middle - box.top) / box.height));
    line.style.strokeDashoffset = length * (1 - drawn);
    element.classList.toggle("is-drawn", drawn > 0.05);
    tag.classList.toggle("is-passed", drawn > 0.4);
  }
  for (const stage of stages) {
    const top = stage.getBoundingClientRect().top / window.innerHeight;
    stage.classList.toggle("is-active", top > 0.3 && top <= 0.72);
    stage.classList.toggle("is-completed", top <= 0.3);
  }
}

root.classList.add("reveal-ready", "journey-ready");
window.addEventListener("scroll", update, { passive: true });
window.addEventListener("resize", update);
update();
