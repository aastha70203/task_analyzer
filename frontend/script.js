// script.js — Prioritiq Advanced UI (No logo version)

const ANALYZE_URL = "/api/tasks/analyze/";
const $ = id => document.getElementById(id);

const bulkInput = $("bulk-json");
const analyzeBtn = $("analyze-btn");
const clearBtn = $("clear-btn");
const strategySelect = $("strategy");
const scopeSelect = $("scope");
const persistCheckbox = $("persist-checkbox");
const outputSection = $("output");
const resultsBody = document.querySelector("#results-table tbody");
const metaBox = $("meta");
const metaInfo = $("meta-info");
const weightsLegend = $("weights-legend");
const depModal = $("dep-modal");
const depCanvas = $("dep-canvas");
const depClose = $("dep-close");
const themeToggle = $("theme-toggle");

// Strategy weights % for animation
const STRATEGY_WEIGHTS = {
  smart_balance: {u:35,i:35,e:15,d:15},
  fastest_wins: {u:20,i:20,e:50,d:10},
  high_impact: {u:15,i:60,e:10,d:15},
  deadline_driven: {u:60,i:25,e:5,d:10},
};

// ---------- Theme persistence ----------
(() => {
  const saved = localStorage.getItem("prio_theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  themeToggle.checked = saved === "dark";
})();
themeToggle.addEventListener("change", () => {
  const t = themeToggle.checked ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", t);
  localStorage.setItem("prio_theme", t);
});

// ---------- Utility ----------
function safeParseJSON(s){ try{return JSON.parse(s);}catch{return null;} }
function format(n){ return Math.round(n*10)/10; }
function scoreClass(s){ return s>=80?"score-high":s>=60?"score-med":"score-low"; }

// ---------- Weight legend ----------
function renderWeights(strategy){
  const w = STRATEGY_WEIGHTS[strategy];
  weightsLegend.innerHTML = "";
  const labels = {u:"Urgency", i:"Importance", e:"Effort", d:"Dependency"};

  Object.keys(w).forEach(k=>{
    const pill = document.createElement("div");
    pill.className="weight-pill";
    pill.innerHTML = `
      <span>${labels[k]}</span>
      <div class="weight-bar"><div class="weight-fill" style="width:0%"></div></div>
      <span class="pct">${w[k]}%</span>
    `;
    weightsLegend.appendChild(pill);

    requestAnimationFrame(()=>{
      pill.querySelector(".weight-fill").style.width = w[k] + "%";
    });
  });
}

// ---------- Highlight driving column ----------
function highlightColumn(strategy){
  const mapping = {
    smart_balance:"importance",
    fastest_wins:"effort",
    high_impact:"importance",
    deadline_driven:"urgency"
  };
  const col = mapping[strategy] || "importance";

  document.querySelectorAll("#results-table .col")
    .forEach(c=>c.classList.remove("highlight"));

  const header = document.querySelector(`#results-table th.col.${col}`);
  if(!header) return;

  // highlight header
  header.classList.add("highlight");

  // highlight column cells
  const idx = Array.from(header.parentNode.children).indexOf(header);
  document.querySelectorAll("#results-table tbody tr").forEach(tr=>{
    tr.children[idx].classList.add("highlight");
  });
}

// ---------- Radar chart ----------
function radarSvg(c){
  const size=72, cx=size/2, cy=size/2, r=26;
  const keys=["urgency","importance","effort","dependency"];

  const pts = keys.map((k,i)=>{
    const angle = (-Math.PI/2) + i*(Math.PI*2/4);
    const val = Math.max(0,Math.min(100,c[k]||0));
    const rr = (val/100)*r;
    return [cx + rr*Math.cos(angle), cy + rr*Math.sin(angle)];
  });

  return `
  <svg class="radar-svg" viewBox="0 0 ${size} ${size}">
    <circle cx="${cx}" cy="${cy}" r="${r}" stroke="rgba(0,0,0,0.05)" fill="none"/>
    <polygon points="${pts.map(p=>p.join(",")).join(" ")}"
             stroke="var(--brand-500)"
             stroke-width="1.2"
             fill="var(--brand-500)"
             fill-opacity="0.12"/>
  </svg>`;
}

// ---------- Dependency Graph ----------
function openDepModal(task){
  const inputTasks = safeParseJSON(bulkInput.value) || [];
  const map = {};

  inputTasks.forEach(t=>map[t.id]=t);

  const deps = task.dependencies || [];
  const dependents = Object.values(map)
    .filter(t => (t.dependencies||[]).includes(task.id));

  const width = 860, height=380;
  let svg = `<svg width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 z" fill="#6b7280"></path>
      </marker>
    </defs>
  `;

  const boxW=160, boxH=40, pad=40;
  const cx=width/2-boxW/2, cy=height/2-boxH/2;

  function box(x,y,id,label,border){
    return `
      <rect x="${x}" y="${y}" width="${boxW}" height="${boxH}" rx="8" ry="8"
            fill="#fff" stroke="${border || '#ccc'}"/>
      <text x="${x+12}" y="${y+25}" font-size="13">${label}</text>
    `;
  }

  svg += box(cx, cy, task.id, task.title, "#0F4C81");

  // top dependencies
  deps.forEach((d,i)=>{
    const x = pad + i*(boxW+20);
    const y = pad;
    svg += box(x,y,d, d);
    svg += `
      <path d="M${x+boxW/2} ${y+boxH} 
               C ${x+boxW/2} ${y+boxH+40}, ${cx+boxW/2} ${cy-40}, ${cx+boxW/2} ${cy}"
            stroke="#6b7280" stroke-width="1.6" fill="none" marker-end="url(#arrow)"/>
    `;
  });

  // bottom dependents
  dependents.forEach((d,i)=>{
    const x = pad + i*(boxW+20);
    const y = height-pad-boxH;
    svg += box(x,y,d.id, d.title);
    svg += `
      <path d="M${cx+boxW/2} ${cy+boxH}
               C ${cx+boxW/2} ${cy+boxH+40}, ${x+boxW/2} ${y-40}, ${x+boxW/2} ${y}"
            stroke="#6b7280" stroke-width="1.6" fill="none" marker-end="url(#arrow)"/>
    `;
  });

  svg += `</svg>`;

  depCanvas.innerHTML = svg;
  depModal.classList.add("show");
  depModal.setAttribute("aria-hidden","false");
}

depClose.addEventListener("click",()=>{
  depModal.classList.remove("show");
  depModal.setAttribute("aria-hidden","true");
});

// ---------- Render table ----------
function renderTasks(tasks){
  resultsBody.innerHTML = "";
  tasks.forEach((t,i)=>{
    const comp = t.components || {};
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${i+1}</td>
      <td>${t.id}</td>
      <td>${t.title}</td>
      <td class="col urgency">${format(comp.urgency)}</td>
      <td class="col importance">${format(comp.importance)}</td>
      <td class="col effort">${format(comp.effort)}</td>
      <td class="col dependency">${format(comp.dependency)}</td>
      <td>${format(comp.overdue_bonus||0)}</td>
      <td class="${scoreClass(t.score)}">${format(t.score)}</td>
      <td>${t.priority}</td>
      <td>${radarSvg(comp)}</td>
    `;
    tr.addEventListener("click", ()=>openDepModal(t));
    resultsBody.appendChild(tr);
  });

  outputSection.hidden = false;
  highlightColumn(strategySelect.value);
}

// ---------- Analyze ---------
