"use strict";
const el = id => document.getElementById(id);
const components = Object.keys(inspection.items).sort();
const totalViews = Object.values(inspection.items).reduce((n, rows) => n + rows.length, 0);
const fmt = n => Number(n.toFixed(1)).toString();
for (const name of components) el("item").add(new Option(name, name));

function showBar(label, value, total) {
  const row = document.createElement("div");
  row.className = "policy";
  row.innerHTML = '<div class="bar-label"><span></span><b></b></div><div class="track"><i></i></div>';
  row.querySelector("span").textContent = label;
  row.querySelector("b").textContent = fmt(value);
  row.querySelector("i").style.width = (100 * value / total) + "%";
  return row;
}

function render() {
  const condition = el("condition").value;
  const budget = Number(el("budget").value);
  const name = el("item").value;
  const rows = inspection.items[name];
  const rank = [...rows].sort((a,b) => b[condition] - a[condition] || a.position - b.position);
  const selected = rank.slice(0, budget);
  const result = inspection.curves[condition][budget - 1];
  el("k").textContent = budget;
  el("found").textContent = result.found + " / " + result.components;
  el("reviewed").textContent = result.reviewed;
  el("workload").textContent = fmt(result.reviewed / totalViews * 100) + "% of " + totalViews + " unique views";
  const gain = result.found - result.uniform_expected;
  el("gain").textContent = (gain > 0 ? "+" : "") + fmt(gain);
  el("bars").replaceChildren(showBar("Ranked", result.found, result.components),
    showBar("Ranked + one random audit", result.audit_expected, result.components),
    showBar("Uniform random", result.uniform_expected, result.components));
  el("audit").textContent = "One random slot per item gives a design standard deviation of " +
    fmt(result.ht_share_sd * 100) + " percentage points for the weighted visible-defect share.";
  el("strip").replaceChildren();
  for (const row of [...rows].sort((a,b) => a.position - b.position)) {
    const card = document.createElement("div");
    card.className = (selected.includes(row) ? "selected " : "") + (row.positive ? "positive" : "");
    const photo = document.createElement("div");
    photo.className = "photo";
    photo.setAttribute("role","img");
    photo.setAttribute("aria-label","Surface " + row.position + (row.positive ? ", marked defect" : ", clear annotation") +
      (selected.includes(row) ? ", selected" : ", outside budget"));
    photo.style.backgroundSize = "800% " + (components.length * 100) + "%";
    photo.style.backgroundPosition = (row.position * 100 / 7) + "% " +
      (components.indexOf(name) * 100 / (components.length - 1)) + "%";
    const caption = document.createElement("div");
    caption.className = "caption";
    caption.textContent = "P" + row.position + " · #" + (rank.indexOf(row) + 1);
    card.append(photo, caption);
    el("strip").append(card);
  }
  el("item-result").textContent = selected.some(r => r.positive) ? "Marked surface captured" : "Marked surface missed";
}
["item","budget","condition"].forEach(id => el(id).addEventListener("input", render));
render();
