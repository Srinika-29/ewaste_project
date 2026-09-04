const form = document.getElementById("predict-form");
const readoutValue = document.getElementById("readout-value");
const readoutRange = document.getElementById("readout-range");
const readoutBar = document.getElementById("readout-bar");
const categorySelect = document.getElementById("category");
const ramField = document.getElementById("ram-field");
const submitBtn = document.querySelector(".submit-btn");
const btnLabel = submitBtn.querySelector(".btn-label");

const COMPUTE_CATEGORIES = new Set(["Laptop", "Desktop PC", "Tablet", "Mobile Phone"]);
const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function formatINR(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value);
}

/* ---------- collapsible spec fields (RAM / storage) ---------- */
function toggleSpecFields() {
  const isCompute = COMPUTE_CATEGORIES.has(categorySelect.value);
  const storageField = document.getElementById("storage_gb").parentElement;

  [ramField, storageField].forEach((el) => {
    if (isCompute) {
      el.style.display = "flex";
      requestAnimationFrame(() => el.classList.remove("field-hidden"));
    } else {
      el.classList.add("field-hidden");
      const finishHide = () => {
        if (el.classList.contains("field-hidden")) el.style.display = "none";
      };
      if (prefersReducedMotion) finishHide();
      else setTimeout(finishHide, 220);
    }
  });
}
categorySelect.addEventListener("change", toggleSpecFields);
toggleSpecFields();

/* ---------- animated number counting ---------- */
function animateNumber(el, target, { duration = 900, formatter } = {}) {
  if (prefersReducedMotion) {
    el.textContent = formatter(target);
    return;
  }
  const start = 0;
  const startTime = performance.now();

  function tick(now) {
    const p = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - p, 3); // ease-out cubic
    const val = start + (target - start) * eased;
    el.textContent = formatter(val);
    if (p < 1) requestAnimationFrame(tick);
    else el.textContent = formatter(target);
  }
  requestAnimationFrame(tick);
}

function makeStatFormatter(el) {
  const prefix = el.dataset.countPrefix || "";
  const suffix = el.dataset.countSuffix || "";
  const raw = el.dataset.countTo || "0";
  const decimals = (raw.split(".")[1] || "").length;
  return (val) => {
    const num = decimals ? val.toFixed(decimals) : Math.round(val).toLocaleString("en-IN");
    return `${prefix}${num}${suffix}`;
  };
}

/* ---------- scroll-triggered reveals ---------- */
const revealTargets = document.querySelectorAll(".reveal");
const statCounters = document.querySelectorAll(".stat-value[data-count-to]");
const countedStats = new WeakSet();

if ("IntersectionObserver" in window) {
  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        revealObserver.unobserve(entry.target);

        const counter = entry.target.matches("[data-count-to]")
          ? entry.target
          : entry.target.querySelector("[data-count-to]");
        if (counter && !countedStats.has(counter)) {
          countedStats.add(counter);
          animateNumber(counter, parseFloat(counter.dataset.countTo), {
            duration: 1000,
            formatter: makeStatFormatter(counter),
          });
        }
      });
    },
    { threshold: 0.2, rootMargin: "0px 0px -30px 0px" }
  );
  revealTargets.forEach((el) => revealObserver.observe(el));

  const importanceEl = document.getElementById("importance-bars");
  if (importanceEl) {
    const barObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const rows = entry.target.querySelectorAll(".imp-row");
          rows.forEach((row, i) => {
            const delay = i * 90;
            setTimeout(() => {
              row.classList.add("is-visible");
              const fill = row.querySelector(".imp-fill");
              if (fill) fill.style.width = fill.dataset.width + "%";
            }, prefersReducedMotion ? 0 : delay);
          });
          barObserver.unobserve(entry.target);
        });
      },
      { threshold: 0.2 }
    );
    barObserver.observe(importanceEl);
  }
} else {
  revealTargets.forEach((el) => el.classList.add("is-visible"));
  statCounters.forEach((el) => (el.textContent = makeStatFormatter(el)(parseFloat(el.dataset.countTo))));
  document.querySelectorAll(".imp-row").forEach((row) => {
    row.classList.add("is-visible");
    const fill = row.querySelector(".imp-fill");
    if (fill) fill.style.width = fill.dataset.width + "%";
  });
}

/* ---------- button ripple ---------- */
submitBtn.addEventListener("click", (e) => {
  if (submitBtn.disabled) return;
  const rect = submitBtn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const ripple = document.createElement("span");
  ripple.className = "ripple";
  ripple.style.width = ripple.style.height = size + "px";
  ripple.style.left = e.clientX - rect.left - size / 2 + "px";
  ripple.style.top = e.clientY - rect.top - size / 2 + "px";
  submitBtn.appendChild(ripple);
  setTimeout(() => ripple.remove(), 650);
});

/* ---------- readout value animation ---------- */
let lastReadoutValue = 0;

function animateReadoutTo(newValue) {
  if (prefersReducedMotion) {
    readoutValue.textContent = formatINR(newValue);
    lastReadoutValue = newValue;
    return;
  }
  const start = lastReadoutValue;
  const duration = 750;
  const startTime = performance.now();

  function tick(now) {
    const p = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - p, 3);
    const val = start + (newValue - start) * eased;
    readoutValue.textContent = formatINR(val);
    if (p < 1) requestAnimationFrame(tick);
    else {
      readoutValue.textContent = formatINR(newValue);
      lastReadoutValue = newValue;
    }
  }
  requestAnimationFrame(tick);
}

let maxSeenValue = 20000; // used to scale the readout bar sensibly

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const payload = {
    category: document.getElementById("category").value,
    brand_tier: document.getElementById("brand_tier").value,
    condition: document.getElementById("condition").value,
    original_price_inr: document.getElementById("original_price_inr").value,
    age_years: document.getElementById("age_years").value,
    weight_kg: document.getElementById("weight_kg").value,
    ram_gb: document.getElementById("ram_gb").value,
    storage_gb: document.getElementById("storage_gb").value,
    has_original_box: document.getElementById("has_original_box").checked,
    has_charger: document.getElementById("has_charger").checked,
    screen_damage: document.getElementById("screen_damage").checked,
  };

  submitBtn.disabled = true;
  submitBtn.classList.add("is-loading");
  btnLabel.textContent = "Estimating";
  readoutValue.classList.add("is-updating");

  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error || "Prediction failed");
    }

    const data = await res.json();

    readoutValue.classList.remove("is-updating");
    animateReadoutTo(data.estimated_value_inr);

    readoutValue.classList.remove("pulse");
    void readoutValue.offsetWidth; // restart animation
    readoutValue.classList.add("pulse");

    readoutRange.style.opacity = 0;
    setTimeout(() => {
      readoutRange.textContent = `Likely range: ${formatINR(data.range_low_inr)} \u2013 ${formatINR(data.range_high_inr)}`;
      readoutRange.style.opacity = 1;
    }, prefersReducedMotion ? 0 : 150);

    maxSeenValue = Math.max(maxSeenValue, data.estimated_value_inr * 1.3, Number(payload.original_price_inr));
    const pct = Math.min(100, (data.estimated_value_inr / maxSeenValue) * 100);
    readoutBar.style.width = pct + "%";
    readoutBar.classList.remove("flash");
    void readoutBar.offsetWidth;
    readoutBar.classList.add("flash");
  } catch (err) {
    readoutValue.classList.remove("is-updating");
    readoutValue.textContent = "error";
    readoutRange.textContent = err.message;
  } finally {
    submitBtn.disabled = false;
    submitBtn.classList.remove("is-loading");
    btnLabel.textContent = "Estimate value";
  }
});

// Auto-run once on load with the default values so the demo isn't blank
window.addEventListener("DOMContentLoaded", () => {
  form.requestSubmit();
});
