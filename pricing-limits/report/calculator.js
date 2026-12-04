// Workload calculator for the AI Transcription Pricing & Free Limits Benchmark.
// Reads calculator-data.json (built from results/scenario_results.csv); computes nothing new.
(function () {
  "use strict";
  var form = document.getElementById("calc-form");
  if (!form || !window.fetch) return;
  var hoursSel = document.getElementById("calc-hours");
  var lenSel = document.getElementById("calc-length");
  var annual = document.getElementById("calc-annual");
  var showAll = document.getElementById("calc-all");
  var documented = document.getElementById("calc-documented");
  var out = document.querySelector("#calc-out tbody");
  var wrap = document.getElementById("calc-wrap");
  var summary = document.getElementById("calc-summary");
  var STATUS = ["estimate", "estimate †", "unknown", "excluded", "separate tier"];
  var data = null;

  function money(v) {
    return "$" + Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function cell(row, text, cls) {
    var td = document.createElement("td");
    if (cls) td.className = cls;
    td.textContent = text;
    row.appendChild(td);
    return td;
  }
  function fillLengths() {
    var h = Number(hoursSel.value);
    var prev = Number(lenSel.value) || 60;
    lenSel.innerHTML = "";
    data.scenarios.filter(function (s) { return s.hours === h; }).forEach(function (s) {
      var o = document.createElement("option");
      o.value = s.file_minutes;
      o.textContent = s.files + " × " + s.file_minutes + " min";
      if (s.file_minutes === prev) o.selected = true;
      lenSel.appendChild(o);
    });
  }
  function render() {
    var h = Number(hoursSel.value), len = Number(lenSel.value);
    var sc = data.scenarios.filter(function (s) { return s.hours === h && s.file_minutes === len; })[0];
    if (!sc) return;
    var rows = data.results[sc.id].filter(function (r) {
      var p = data.plans[r[0]];
      if (!annual.checked && (p.billing === "annual" || p.billing === "unresolved")) return false;
      if (documented.checked) return r[1] === 0;
      return showAll.checked || r[1] <= 1;
    });
    rows.sort(function (a, b) {
      var ac = a[2] === null ? Infinity : Number(a[2]), bc = b[2] === null ? Infinity : Number(b[2]);
      return ac - bc || a[1] - b[1];
    });
    out.innerHTML = "";
    rows.forEach(function (r) {
      var p = data.plans[r[0]];
      var tr = document.createElement("tr");
      cell(tr, p.provider);
      cell(tr, p.plan);
      cell(tr, p.billing + (p.billing === "annual" && p.upfront ? " (" + money(p.upfront) + "/yr)" : ""));
      cell(tr, r[2] === null ? "–" : money(r[2]), "n");
      cell(tr, STATUS[r[1]], "st");
      var why = cell(tr, data.reasons[r[3]] || "", "small");
      var a = document.createElement("a");
      a.href = p.source; a.rel = "nofollow noopener"; a.textContent = " source";
      why.appendChild(a);
      out.appendChild(tr);
    });
    var numeric = data.results[sc.id].filter(function (r) { return r[1] <= 1; }).length;
    var full = data.results[sc.id].filter(function (r) { return r[1] === 0; }).length;
    summary.textContent = sc.files + " files of " + sc.file_minutes + " minutes (" + h + " h) per month: " +
      numeric + " of " + data.plans.length + " plan variants have a numeric estimate, " + full +
      " of them fully documented (the rest are conditional, marked †); showing " + rows.length +
      ". Prices observed " + data.observed + ", model " + data.version + ".";
    wrap.hidden = false;
  }
  // The page loads this script as calculator.js?v=<release>; fetch the data file of that release.
  var own = document.querySelector('script[src^="calculator.js"]');
  var src = own ? own.getAttribute("src") : "";
  var query = src.indexOf("?") > 0 ? src.slice(src.indexOf("?")) : "";
  fetch("calculator-data.json" + query).then(function (r) { return r.json(); }).then(function (d) {
    data = d;
    form.hidden = false;
    fillLengths();
    render();
    hoursSel.addEventListener("change", function () { fillLengths(); render(); });
    [lenSel, annual, showAll, documented].forEach(function (el) { el.addEventListener("change", render); });
  }).catch(function () {
    summary.textContent = "The calculator data could not be loaded; use the tables above or scenario_results.csv.";
  });
})();
