// Chained combo boxes: LGA -> Ward -> Polling unit.
// When one box changes, fetch the options for the next one from our JSON API.

function fillSelect(select, items, placeholder) {
  select.innerHTML = "";
  const first = new Option(placeholder, "");
  select.add(first);
  items.forEach(item => select.add(new Option(item.name, item.id)));
  select.disabled = items.length === 0;
  if (items.length === 0) first.text = "No options found";
}

function resetSelect(select, placeholder) {
  if (!select) return;
  select.innerHTML = "";
  select.add(new Option(placeholder, ""));
  select.disabled = true;
}

document.addEventListener("DOMContentLoaded", () => {
  const lga = document.getElementById("lga");
  const ward = document.getElementById("ward");
  const unit = document.getElementById("unit");   // only on the Question 1 page
  if (!lga || !ward) return;

  lga.addEventListener("change", async () => {
    resetSelect(ward, "Loading wards…");
    resetSelect(unit, "Select a ward first");
    if (!lga.value) { resetSelect(ward, "Select an LGA first"); return; }
    const res = await fetch(`/api/wards/?lga=${encodeURIComponent(lga.value)}`);
    const data = await res.json();
    fillSelect(ward, data.items, "-- Select ward --");
    if (ward.dataset.selected) { ward.value = ward.dataset.selected; ward.dataset.selected = ""; }
  });

  // if the page was re-shown with an LGA already chosen, load its wards
  if (lga.value) lga.dispatchEvent(new Event("change"));

  if (unit) {
    ward.addEventListener("change", async () => {
      resetSelect(unit, "Loading polling units…");
      if (!ward.value) { resetSelect(unit, "Select a ward first"); return; }
      const res = await fetch(`/api/units/?lga=${encodeURIComponent(lga.value)}&ward=${encodeURIComponent(ward.value)}`);
      const data = await res.json();
      fillSelect(unit, data.items, "-- Select polling unit --");
    });
    // auto-submit when a polling unit is chosen
    unit.addEventListener("change", () => { if (unit.value) unit.form.submit(); });
  }
});
