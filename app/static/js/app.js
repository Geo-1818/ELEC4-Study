(function () {
  "use strict";

  const token = localStorage.getItem("cs26_token");
  let user = null;
  try { user = JSON.parse(localStorage.getItem("cs26_user")); } catch (_) {}
  const publicPages = ["/architecture", "/compare", "/pipeline"];
  if (!token && !publicPages.includes(window.location.pathname)) {
    window.location.replace("/login");
    return;
  }
  if (!token) {
    document.body.classList.add("public-project-page");
    document.getElementById("public-login").hidden = false;
  }
  document.body.classList.remove("public-project-initial");

  const content = document.getElementById("page-content");
  const pageTitle = document.getElementById("page-title");
  const printButton = document.getElementById("print-button");
  let philippineLocationsPromise;
  const titles = {
    dashboard:"Dashboard", sites:"Planting Sites", activities:"Planting Activities",
    species:"Tree Species", seedlings:"Seedling Records", monitoring:"Survival Monitoring",
    "monitoring/import":"Import Monitoring CSV",
    analytics:"Analytics & Reports", map:"Interactive Site Map", users:"User Management",
    pipeline:"Processing Pipeline", architecture:"System Architecture", compare:"Slop vs Engineered",
    contributors:"Project Contributors"
  };

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value).replace(/[&<>"']/g, (char) => ({
      "&":"&amp;", "<":"&lt;", ">":"&gt;", "\"":"&quot;", "'":"&#039;"
    }[char]));
  }
  function number(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed.toLocaleString() : "0";
  }
  function rate(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? `${parsed.toFixed(2)}%` : "0.00%";
  }
  function formatDate(value) {
    if (!value) return "—";
    const date = new Date(`${value}T00:00:00`);
    return Number.isNaN(date.getTime()) ? escapeHtml(value) : date.toLocaleDateString(undefined, {year:"numeric",month:"short",day:"numeric"});
  }

  async function apiResponse(path, options = {}) {
    const config = Object.assign({headers:{}}, options);
    if (token) config.headers.Authorization = `Bearer ${token}`;
    if (config.body && typeof config.body !== "string" && !(config.body instanceof FormData)) {
      config.headers["Content-Type"] = "application/json";
      config.body = JSON.stringify(config.body);
    }
    let response;
    try {
      response = await fetch(path, config);
    } catch (_) {
      throw new Error("Cannot reach the server. Check the connection and try again.");
    }
    let payload = {};
    try { payload = await response.json(); } catch (_) {}
    if (response.status === 401) {
      localStorage.removeItem("cs26_token");
      localStorage.removeItem("cs26_user");
      window.location.replace("/login");
      throw new Error("Your session has expired.");
    }
    if (!response.ok) throw new Error(payload.error?.message || `Request failed (${response.status}).`);
    return payload;
  }

  async function api(path, options = {}) {
    const payload = await apiResponse(path, options);
    return payload.data;
  }

  function toast(message, type = "") {
    const node = document.createElement("div");
    node.className = `toast ${type}`;
    node.textContent = message;
    document.getElementById("toast-region").appendChild(node);
    setTimeout(() => node.remove(), 3600);
  }
  function errorState(message) {
    content.innerHTML = `<div class="panel"><div class="alert alert-error">${escapeHtml(message)}</div><button class="button button-secondary" type="button" data-retry>Try again</button></div>`;
    content.querySelector("[data-retry]").addEventListener("click", () => render());
  }
  function emptyRow(columns, message) {
    return `<tr><td class="empty-state" colspan="${columns}">${escapeHtml(message)}</td></tr>`;
  }
  function tablePanel(headers, rows, footer = "") {
    return `<div class="table-panel"><div class="table-wrap"><table><thead><tr>${headers.map((h) => `<th>${escapeHtml(h)}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>${footer}</div>`;
  }

  async function loadPhilippineLocations() {
    if (!philippineLocationsPromise) {
      const fetchRows = async (path) => {
        const response = await fetch(`https://psgc.cloud/api/${path}`, {headers:{Accept:"application/json"}});
        if (!response.ok) throw new Error(`Location list request failed (${response.status}).`);
        const payload = await response.json();
        const rows = Array.isArray(payload) ? payload : payload.data;
        if (!Array.isArray(rows)) throw new Error("Location service returned invalid data.");
        return rows;
      };

      philippineLocationsPromise = Promise.all([
        fetchRows("v2/provinces"),
        fetchRows("v2/cities-municipalities")
      ]).then(([rawProvinces, rawLocalities]) => {
        const provinces = [
          ...rawProvinces.map((province) => ({name:province.name,code:province.code})),
          {name:"Metro Manila",code:"1300000000"},
          {name:"Special Geographic Area (BARMM)",code:"1999900000"}
        ].sort((a,b) => a.name.localeCompare(b.name));
        const provinceNames = new Set(provinces.map((province) => province.name));
        const municipalities = rawLocalities.filter((place) => place.type !== "SubMun").map((place) => {
          let provinceName = place.province;
          if (place.region === "National Capital Region (NCR)") provinceName = "Metro Manila";
          else if (place.type === "SGU") provinceName = "Special Geographic Area (BARMM)";
          else if (place.code === "0990101000") provinceName = "Basilan";
          if (!provinceNames.has(provinceName)) {
            throw new Error(`Could not match ${place.name} to a Philippine province.`);
          }
          return {name:place.name,province:provinceName};
        }).sort((a,b) => a.name.localeCompare(b.name));
        return {provinces,municipalities};
      }).catch((error) => {
        philippineLocationsPromise = null;
        throw new Error(`Unable to load Philippine province and city/municipality options. ${error.message}`);
      });
    }
    return philippineLocationsPromise;
  }

  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  function closeSidebar() {
    sidebar.classList.remove("open");
    backdrop.classList.remove("open");
  }
  document.getElementById("menu-button").addEventListener("click", () => {
    sidebar.classList.add("open");
    backdrop.classList.add("open");
  });
  document.getElementById("sidebar-close").addEventListener("click", closeSidebar);
  backdrop.addEventListener("click", closeSidebar);

  document.querySelectorAll(".nav-list a").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventEvent?.();
      event.preventDefault();
      closeSidebar();
      history.pushState({}, "", link.getAttribute("href"));
      render();
    });
  });
  window.addEventListener("popstate", render);

  if (user) {
    document.getElementById("nav-user-name").textContent = user.name || user.username;
    document.getElementById("nav-user-role").textContent = user.role || "member";
    document.getElementById("user-avatar").textContent = (user.name || user.username || "U").charAt(0).toUpperCase();
  }
  document.querySelectorAll(".admin-only").forEach((element) => {
    if (user?.role !== "admin") element.remove();
  });
  document.getElementById("logout-button").addEventListener("click", () => {
    localStorage.removeItem("cs26_token");
    localStorage.removeItem("cs26_user");
    window.location.replace("/login");
  });
  printButton.addEventListener("click", () => window.print());

  async function render() {
    let page = window.location.pathname.replace(/^\//, "") || "dashboard";
    const adminPages = ["users", "contributors", "monitoring", "monitoring/import", "analytics"];
    if (adminPages.includes(page) && user?.role !== "admin") {
      history.replaceState({}, "", "/dashboard");
      page = "dashboard";
    }
    if (!titles[page]) page = "dashboard";
    document.querySelectorAll(".nav-list a").forEach((link) => link.classList.toggle("active", link.dataset.page === page));
    pageTitle.textContent = titles[page];
    printButton.hidden = page !== "analytics";
    content.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Loading data…</p></div>`;

    try {
      if (page === "dashboard") await renderDashboard();
      else if (page === "sites") await renderSites();
      else if (page === "activities") await renderActivities();
      else if (page === "species") await renderSpecies();
      else if (page === "seedlings") await renderSeedlings();
      else if (page === "monitoring") await renderMonitoring();
      else if (page === "monitoring/import") await renderMonitoringImport();
      else if (page === "analytics") await renderAnalytics();
      else if (page === "map") await renderMap();
      else if (page === "users") await renderUsers();
      else if (page === "pipeline") await renderPipeline();
      else if (page === "architecture") await renderArchitecture();
      else if (page === "compare") await renderCompare();
      else if (page === "contributors") await renderContributors();
    } catch (error) {
      errorState(error.message);
    }
  }

  async function renderDashboard(municipality = "") {
    const filterQuery = municipality ? `?municipality=${encodeURIComponent(municipality)}` : "";
    const [dashboard, siteRows, sites] = await Promise.all([
      api(`/api/reports/dashboard${filterQuery}`),
      user?.role === "admin" ? api(`/api/reports/survival-by-site${filterQuery}`) : Promise.resolve([]),
      api("/api/sites")
    ]);
    const planted = Number(dashboard.seedlings_planted || 0);
    const alive = Number(dashboard.alive || 0);
    const accounted = alive + Number(dashboard.dead || 0) + Number(dashboard.missing || 0);
    const donutAlive = planted ? (alive / planted) * 360 : 0;
    const donutDead = planted ? (Number(dashboard.dead || 0) / planted) * 360 : 0;
    const chartMax = Math.max(...siteRows.map((row) => Number(row.survival_rate || 0)), 100);

    content.innerHTML = `
      <section class="dashboard-filter panel">
        <div>
          <span class="eyebrow">Dashboard scope</span>
          <h2>${municipality ? `Trees in ${escapeHtml(municipality)}` : "All planting locations"}</h2>
          <p>${municipality ? "Showing data for the selected city or municipality." : "Choose a city or municipality to focus the dashboard."}</p>
        </div>
        <label for="dashboard-city-filter">City / Municipality</label>
        <select id="dashboard-city-filter">
          <option value="">All cities and municipalities</option>
          ${[...new Set(sites.map((site) => site.municipality).filter(Boolean))]
            .sort((a,b) => a.localeCompare(b))
            .map((city) => `<option value="${escapeHtml(city)}"${city === municipality ? " selected" : ""}>${escapeHtml(city)}</option>`)
            .join("")}
        </select>
      </section>
      <div class="stats-grid">
        ${statCard("Planting Sites", dashboard.total_sites, "Registered locations", "⌖")}
        ${statCard("Planting Activities", dashboard.total_activities, "Planting events", "◷")}
        ${statCard("Seedlings Planted", dashboard.seedlings_planted, `${number(dashboard.total_species)} species`, "❖")}
        ${statCard("Survival Rate", rate(dashboard.overall_survival_rate), `${number(alive)} of ${number(planted)} alive`, "◉")}
      </div>
      <div class="stats-grid">
        ${statCard("Alive", dashboard.alive, "Latest monitoring", "●")}
        ${statCard("Dead", dashboard.dead, "Latest monitoring", "●")}
        ${statCard("Missing", dashboard.missing, "Latest monitoring", "●")}
        ${statCard("Accounted", accounted, "Alive + dead + missing", "◆")}
      </div>
      <div class="dashboard-grid">
        ${user?.role === "admin" ? `<section class="panel">
          <div class="panel-header"><h3>Survival by planting site</h3><a href="/analytics">View report</a></div>
          <div class="bar-chart" aria-label="Survival rate chart">
            ${siteRows.length ? siteRows.map((row) => {
              const value = Number(row.survival_rate || 0);
              const height = chartMax ? (value / chartMax) * 100 : 0;
              return `<div class="bar-column" title="${escapeHtml(row.site_name)}: ${rate(value)}"><span class="bar-value">${value.toFixed(1)}%</span><div class="bar" style="height:${height}%"></div><span class="bar-label">${escapeHtml(row.site_name)}</span></div>`;
            }).join("") : `<p class="empty-state">No planting sites available.</p>`}
          </div>
        </section>` : ""}
        <section class="panel">
          <div class="panel-header"><h3>Latest status</h3></div>
          <div class="donut-wrap">
            <div class="donut" style="background:conic-gradient(var(--green-700) 0deg ${donutAlive}deg,#d79a32 ${donutAlive}deg ${donutAlive + donutDead}deg,#dfe7e2 ${donutAlive + donutDead}deg 360deg)">
              <div class="donut-center"><strong>${rate(dashboard.overall_survival_rate)}</strong><span>overall survival</span></div>
            </div>
          </div>
        </section>
      </div>
      <section class="panel dashboard-tools-panel">
        <div class="panel-header"><h3>Project tools</h3></div>
        <div class="dashboard-tool-buttons">
          ${user?.role === "admin" ? '<a class="button button-secondary" href="/pipeline">Processing Pipeline</a>' : ""}
          <a class="button button-secondary" href="/architecture">System Architecture</a>
          <a class="button button-secondary" href="/compare">Slop vs Engineered</a>
        </div>
      </section>`;
    document.getElementById("dashboard-city-filter").addEventListener("change", (event) => {
      renderDashboard(event.target.value);
    });
  }
  function statCard(label, value, note, icon) {
    return `<article class="stat-card"><div class="stat-card-top"><div><span class="stat-card-label">${escapeHtml(label)}</span><strong class="stat-card-value">${typeof value === "number" ? number(value) : escapeHtml(value)}</strong></div><div class="stat-card-icon stat-icon">${escapeHtml(icon)}</div></div><span class="stat-card-note">${escapeHtml(note)}</span></article>`;
  }

  function openDialog(title, fields, submitLabel, onSubmit) {
    const backdropNode = document.getElementById("dialog-backdrop");
    const form = document.getElementById("dialog-form");
    document.getElementById("dialog-title").textContent = title;
    form.innerHTML = `<div class="form-grid">${fields.map((field) => `
      <div class="field ${field.full ? "field-full" : ""}">
        <label for="field-${escapeHtml(field.name)}">${escapeHtml(field.label)}${field.required ? " *" : ""}</label>
        ${field.type === "textarea"
          ? `<textarea id="field-${escapeHtml(field.name)}" name="${escapeHtml(field.name)}"${field.required ? " required" : ""}>${escapeHtml(field.value ?? "")}</textarea>`
          : field.options
            ? `<select id="field-${escapeHtml(field.name)}" name="${escapeHtml(field.name)}"${field.required ? " required" : ""}${field.disabled ? " disabled" : ""}><option value="">${escapeHtml(field.placeholder || "Select…")}</option>${field.options.map((option) => `<option value="${escapeHtml(option.value)}"${String(option.value) === String(field.value) ? " selected" : ""}>${escapeHtml(option.label)}</option>`).join("")}</select>`
            : `<input id="field-${escapeHtml(field.name)}" name="${escapeHtml(field.name)}" type="${escapeHtml(field.type || "text")}" value="${escapeHtml(field.value ?? "")}"${field.required ? " required" : ""}${field.min !== undefined ? ` min="${escapeHtml(field.min)}"` : ""}${field.step !== undefined ? ` step="${escapeHtml(field.step)}"` : ""}>`
        }
        <span class="field-error"></span>
      </div>`).join("")}</div>
      <div class="form-actions"><button class="button button-secondary" type="button" data-cancel>Cancel</button><button class="button button-primary" type="submit">${escapeHtml(submitLabel)}</button></div>`;
    backdropNode.hidden = false;
    form.querySelector("[data-cancel]").addEventListener("click", closeDialog);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      const values = {};
      fields.forEach((field) => {
        const input = form.elements[field.name];
        if (field.type === "number") values[field.name] = input.value === "" ? null : Number(input.value);
        else values[field.name] = input.value;
      });
      const submit = form.querySelector('[type="submit"]');
      submit.disabled = true;
      try {
        await onSubmit(values);
        closeDialog();
      } catch (error) {
        toast(error.message, "error");
      } finally {
        submit.disabled = false;
      }
    };
  }
  function closeDialog() {
    document.getElementById("dialog-backdrop").hidden = true;
  }
  document.getElementById("dialog-close").addEventListener("click", closeDialog);
  document.getElementById("dialog-backdrop").addEventListener("click", (event) => {
    if (event.target.id === "dialog-backdrop") closeDialog();
  });

  async function renderSites() {
    const rows = await api("/api/sites");
    content.innerHTML = `
      <div class="page-header"><div><h2>Planting Sites</h2><p>Locations, area information, and coordinates.</p></div><button class="button button-primary" id="add-site" type="button">+ Add site</button></div>
      ${tablePanel(["Name","Municipality","Province","Area","Location","Actions"], rows.length ? rows.map((row) => `
        <tr><td><strong>${escapeHtml(row.name)}</strong></td><td>${escapeHtml(row.municipality || "—")}</td><td>${escapeHtml(row.province || "—")}</td><td>${row.area_hectares == null ? "—" : `${escapeHtml(row.area_hectares)} ha`}</td><td>${row.latitude == null || row.longitude == null ? "Not set" : `${escapeHtml(row.latitude)}, ${escapeHtml(row.longitude)}`}</td><td><div class="table-actions"><button type="button" data-weather="${row.id}">Weather</button><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`).join("") : emptyRow(6,"No planting sites have been recorded."))}
      </div>`;
    bindCrud(rows, "site");
    content.querySelectorAll("[data-weather]").forEach((button) => button.addEventListener("click", async () => {
      try {
        const weather = await api(`/api/sites/${button.dataset.weather}/weather`);
        toast(`${number(weather.total_rain_mm)} mm rain · ${number(weather.average_temperature_c)}°C average`);
      } catch (error) { toast(error.message, "error"); }
    }));
  }

  function bindCrud(rows, kind) {
    const add = document.getElementById(`add-${kind}`);
    const showDialog = (record) => openKindDialog(kind, record).catch((error) => toast(error.message, "error"));
    if (add) add.addEventListener("click", () => showDialog(null));
    content.querySelectorAll("[data-edit]").forEach((button) => button.addEventListener("click", () => {
      showDialog(rows.find((row) => row.id === Number(button.dataset.edit)));
    }));
    content.querySelectorAll("[data-delete]").forEach((button) => button.addEventListener("click", async () => {
      if (!window.confirm("Delete this record? This may also remove related records.")) return;
      try {
        await api(`/api/${kind === "site" ? "sites" : kind === "activity" ? "activities" : kind === "species" ? "species" : kind === "seedling" ? "seedlings" : kind === "monitoring" ? "monitoring" : "users"}/${button.dataset.delete}`, {method:"DELETE"});
        toast("Record deleted.");
        render();
      } catch (error) { toast(error.message, "error"); }
    }));
  }

  async function openKindDialog(kind, existing) {
    let fields, path, method, title, siteLocations;
    if (kind === "site") {
      siteLocations = await loadPhilippineLocations();
      const provinceOptions = siteLocations.provinces.map((province) => ({value:province.name,label:province.name}));
      if (existing?.province && !provinceOptions.some((option) => option.value === existing.province)) {
        provinceOptions.unshift({value:existing.province,label:existing.province});
      }
      const municipalityOptions = siteLocations.municipalities
        .filter((place) => place.province === existing?.province)
        .map((place) => ({value:place.name,label:place.name}));
      if (existing?.municipality && !municipalityOptions.some((option) => option.value === existing.municipality)) {
        municipalityOptions.unshift({value:existing.municipality,label:existing.municipality});
      }
      title = existing ? "Edit planting site" : "Add planting site";
      fields = [
        {name:"name",label:"Site name",required:true,value:existing?.name,full:true},
        {name:"address",label:"Address",value:existing?.address,full:true},
        {name:"municipality",label:"Municipality / City",value:existing?.municipality,options:municipalityOptions,placeholder:existing?.province ? "Select a municipality or city…" : "Select a province first…",disabled:!existing?.province && !existing?.municipality},
        {name:"province",label:"Province",value:existing?.province,options:provinceOptions,placeholder:"Select a province…"},
        {name:"latitude",label:"Latitude",type:"number",step:"any",value:existing?.latitude},
        {name:"longitude",label:"Longitude",type:"number",step:"any",value:existing?.longitude},
        {name:"area_hectares",label:"Area (hectares)",type:"number",value:existing?.area_hectares,full:true}
      ];
      path = existing ? `/api/sites/${existing.id}` : "/api/sites"; method = existing ? "PUT" : "POST";
    } else if (kind === "activity") {
      const sites = await api("/api/sites");
      title = existing ? "Edit planting activity" : "Add planting activity";
      fields = [
        {name:"name",label:"Activity name",required:true,value:existing?.name,full:true},
        {name:"site_id",label:"Planting site",required:true,type:"number",value:existing?.site_id,options:sites.map((site) => ({value:site.id,label:site.name}))},
        {name:"planting_date",label:"Planting date",required:true,type:"date",value:existing?.planting_date},
        {name:"notes",label:"Notes",type:"textarea",value:existing?.notes,full:true}
      ];
      path = existing ? `/api/activities/${existing.id}` : "/api/activities"; method = existing ? "PUT" : "POST";
    } else if (kind === "species") {
      title = existing ? "Edit tree species" : "Add tree species";
      fields = [
        {name:"name",label:"Common name",required:true,value:existing?.name,full:true},
        {name:"scientific_name",label:"Scientific name",value:existing?.scientific_name,full:true},
        {name:"description",label:"Description",type:"textarea",value:existing?.description,full:true},
        {name:"color",label:"Label color",type:"color",value:existing?.color || "#277153",full:true}
      ];
      path = existing ? `/api/species/${existing.id}` : "/api/species"; method = existing ? "PUT" : "POST";
    } else if (kind === "seedling") {
      const [activities,species] = await Promise.all([api("/api/activities"),api("/api/species")]);
      title = existing ? "Edit seedling record" : "Add seedling record";
      fields = [
        {name:"activity_id",label:"Planting activity",required:true,type:"number",value:existing?.activity_id,options:activities.map((activity) => ({value:activity.id,label:activity.name}))},
        {name:"species_id",label:"Tree species",required:true,type:"number",value:existing?.species_id,options:species.map((item) => ({value:item.id,label:item.name}))},
        {name:"quantity_planted",label:"Quantity planted",required:true,type:"number",min:0,value:existing?.quantity_planted}
      ];
      path = existing ? `/api/seedlings/${existing.id}` : "/api/seedlings"; method = existing ? "PUT" : "POST";
    } else if (kind === "monitoring") {
      const seedlings = await api("/api/seedlings");
      title = existing ? "Edit monitoring record" : "Record survival monitoring";
      fields = [
        {name:"seedling_record_id",label:"Seedling record",required:true,type:"number",value:existing?.seedling_record_id,options:seedlings.map((record) => ({value:record.id,label:`Record #${record.id} · ${record.species_name || "Species"} · ${record.quantity_planted} planted`}))},
        {name:"monitoring_date",label:"Monitoring date",required:true,type:"date",value:existing?.monitoring_date},
        {name:"alive_count",label:"Alive",required:true,type:"number",min:0,value:existing?.alive_count},
        {name:"dead_count",label:"Dead",required:true,type:"number",min:0,value:existing?.dead_count},
        {name:"missing_count",label:"Missing",required:true,type:"number",min:0,value:existing?.missing_count},
        {name:"notes",label:"Notes",type:"textarea",value:existing?.notes,full:true}
      ];
      path = existing ? `/api/monitoring/${existing.id}` : "/api/monitoring"; method = existing ? "PUT" : "POST";
    } else if (kind === "user") {
      title = existing ? "Edit user" : "Add user";
      fields = [
        {name:"name",label:"Full name",required:true,value:existing?.name,full:true},
        {name:"username",label:"Username",required:true,value:existing?.username},
        {name:"role",label:"Role",required:true,value:existing?.role,options:[{value:"admin",label:"Administrator"},{value:"member",label:"Member"}]},
        {name:"password",label:"Password",type:"password",value:"",required:!existing,full:true}
      ];
      path = existing ? `/api/users/${existing.id}` : "/api/users"; method = existing ? "PUT" : "POST";
    }
    openDialog(title, fields, existing ? "Save changes" : "Create record", async (values) => {
      if (kind === "user" && existing && !values.password) delete values.password;
      await api(path, {method,body:values});
      toast(existing ? "Changes saved." : "Record created.");
      render();
    });
    if (kind === "site") {
      const provinceSelect = document.getElementById("field-province");
      const municipalitySelect = document.getElementById("field-municipality");
      const updateMunicipalities = (selectedValue = "") => {
        const provinceName = provinceSelect.value;
        const options = siteLocations.municipalities
          .filter((place) => place.province === provinceName)
          .map((place) => ({value:place.name,label:place.name}));
        if (selectedValue && !options.some((option) => option.value === selectedValue)) {
          options.unshift({value:selectedValue,label:selectedValue});
        }
        municipalitySelect.innerHTML =
          `<option value="">${provinceName ? "Select a municipality or city…" : "Select a province first…"}</option>` +
          options.map((option) => `<option value="${escapeHtml(option.value)}">${escapeHtml(option.label)}</option>`).join("");
        municipalitySelect.disabled = !provinceName && !selectedValue;
        municipalitySelect.value = selectedValue;
      };
      updateMunicipalities(existing?.municipality || "");
      provinceSelect.addEventListener("change", () => updateMunicipalities());
    }
  }

  async function renderActivities() {
    const [rows,sites] = await Promise.all([api("/api/activities"),api("/api/sites")]);
    content.innerHTML = `
      <div class="page-header"><div><h2>Planting Activities</h2><p>Planting events and their associated sites.</p></div><button class="button button-primary" id="add-activity" type="button">+ Add activity</button></div>
      ${tablePanel(["Activity","Site","Planting date","Notes","Actions"], rows.length ? rows.map((row) => `<tr><td><strong>${escapeHtml(row.name)}</strong></td><td>${escapeHtml(row.site_name || sites.find((s) => s.id === row.site_id)?.name || "—")}</td><td>${escapeHtml(formatDate(row.planting_date))}</td><td>${escapeHtml(row.notes || "—")}</td><td><div class="table-actions"><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`).join("") : emptyRow(5,"No planting activities have been recorded."))}
      </div>`;
    bindCrud(rows,"activity");
  }

  async function renderSpecies() {
    const rows = await api("/api/species");
    content.innerHTML = `
      <div class="page-header"><div><h2>Tree Species</h2><p>Species catalog for planting records.</p></div><button class="button button-primary" id="add-species" type="button">+ Add species</button></div>
      ${tablePanel(["Common name","Scientific name","Description","Actions"], rows.length ? rows.map((row) => `<tr><td><strong>${escapeHtml(row.name)}</strong></td><td><em>${escapeHtml(row.scientific_name || "—")}</em></td><td>${escapeHtml(row.description || "—")}</td><td><div class="table-actions"><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`).join("") : emptyRow(4,"No tree species have been recorded."))}
      </div>`;
    bindCrud(rows,"species");
  }

  async function renderSeedlings() {
    const [rows,activities,species] = await Promise.all([api("/api/seedlings"),api("/api/activities"),api("/api/species")]);
    content.innerHTML = `
      <div class="page-header"><div><h2>Seedling Records</h2><p>Quantity planted by activity and species.</p></div><button class="button button-primary" id="add-seedling" type="button">+ Add record</button></div>
      ${tablePanel(["Record","Activity","Species","Quantity planted","Actions"], rows.length ? rows.map((row) => `<tr><td>#${row.id}</td><td>${escapeHtml(activities.find((a) => a.id === row.activity_id)?.name || `Activity ${row.activity_id}`)}</td><td>${escapeHtml(row.species_name || species.find((s) => s.id === row.species_id)?.name || "—")}</td><td><strong>${number(row.quantity_planted)}</strong></td><td><div class="table-actions"><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`).join("") : emptyRow(5,"No seedling records have been created."))}
      </div>`;
    bindCrud(rows,"seedling");
  }

  function paginationControls(pagination) {
    const {page, per_page: perPage, total, total_pages: totalPages} = pagination;
    if (totalPages <= 1) return "";
    const start = total ? (page - 1) * perPage + 1 : 0;
    const end = Math.min(page * perPage, total);
    const pages = [];
    for (let number = 1; number <= totalPages; number += 1) {
      if (number === 1 || number === totalPages || Math.abs(number - page) <= 1) pages.push(number);
      else if (pages[pages.length - 1] !== "…") pages.push("…");
    }
    return `<div class="pagination-bar">
      <p>Showing <strong>${start}-${end}</strong> of <strong>${number(total)}</strong> records</p>
      <nav class="pagination" aria-label="Monitoring history pages">
        <button type="button" data-monitoring-page="${page - 1}" ${page === 1 ? "disabled" : ""} aria-label="Previous page">‹</button>
        ${pages.map((item) => item === "…" ? `<span aria-hidden="true">…</span>` : `<button type="button" data-monitoring-page="${item}" ${item === page ? 'class="active" aria-current="page"' : ""}>${item}</button>`).join("")}
        <button type="button" data-monitoring-page="${page + 1}" ${page === totalPages ? "disabled" : ""} aria-label="Next page">›</button>
      </nav>
    </div>`;
  }

  async function renderMonitoring(page = 1) {
    const [response,seedlings,species] = await Promise.all([
      apiResponse(`/api/monitoring?page=${page}&per_page=10`),
      api("/api/seedlings"),
      api("/api/species")
    ]);
    const rows = response.data;
    const pagination = response.pagination;
    content.innerHTML = `
      <div class="monitor-summary">
        <section class="panel"><span class="summary-icon">◉</span><div><span>Monitoring records</span><strong>${number(pagination.total)}</strong></div></section>
        <section class="panel"><span class="summary-icon">❖</span><div><span>Seedling records</span><strong>${number(seedlings.length)}</strong></div></section>
        <section class="panel"><span class="summary-icon">♧</span><div><span>Species monitored</span><strong>${number(new Set(seedlings.map((row) => row.species_id)).size)}</strong></div></section>
      </div>
      <div class="page-header monitoring-page-header"><div><span class="eyebrow">Field operations</span><h2>Monitoring History</h2><p>Review survival counts and keep historical observations up to date.</p></div><div class="page-header-actions"><a class="button button-secondary" href="/monitoring/import">Import a File</a><button class="button button-primary" id="add-monitoring" type="button">+ Add monitoring</button></div></div>
      ${tablePanel(["Date","Seedling record","Alive","Dead","Missing","Survival","Actions"], rows.length ? rows.map((row) => {
        const seedling = seedlings.find((item) => item.id === row.seedling_record_id);
        const speciesName = seedling?.species_name || species.find((item) => item.id === seedling?.species_id)?.name || "Seedling record";
        return `<tr><td><strong>${escapeHtml(formatDate(row.monitoring_date))}</strong></td><td><strong>#${row.seedling_record_id}</strong><br><span class="table-subtext">${escapeHtml(speciesName)}</span></td><td><span class="count count-alive">${number(row.alive_count)}</span></td><td><span class="count count-dead">${number(row.dead_count)}</span></td><td><span class="count count-missing">${number(row.missing_count)}</span></td><td><span class="badge">${rate(row.survival_rate)}</span></td><td><div class="table-actions"><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`;
      }).join("") : emptyRow(7,"No monitoring records have been created."), paginationControls(pagination))}
      `;
    bindCrud(rows,"monitoring");
    content.querySelectorAll("[data-monitoring-page]").forEach((button) => {
      button.addEventListener("click", () => {
        const nextPage = Number(button.dataset.monitoringPage);
        if (nextPage >= 1 && nextPage <= pagination.total_pages && !button.disabled) renderMonitoring(nextPage);
      });
    });
  }

  async function renderMonitoringImport() {
    content.innerHTML = `
      <div class="page-header monitoring-page-header"><div><span class="eyebrow">Bulk import</span><h2>Import Survival Monitoring</h2><p>Upload a CSV file containing one monitoring observation per row.</p></div><a class="button button-secondary" href="/monitoring">← Back to monitoring</a></div>
      <section class="panel csv-import-panel">
        <div class="csv-import-copy">
          <span class="eyebrow">CSV format</span>
          <h3>Follow this format before uploading</h3>
          <p>Use the exact column headers below. The file must be UTF-8 encoded and contain one monitoring observation per row.</p>
          <code>seedling_record_id,monitoring_date,alive_count,dead_count,missing_count,notes</code>
          <ul>
            <li><strong>seedling_record_id:</strong> an existing record ID from the Seedlings page.</li>
            <li><strong>monitoring_date:</strong> a valid date in <code>YYYY-MM-DD</code> format.</li>
            <li><strong>alive_count, dead_count, missing_count:</strong> whole numbers that cannot be negative.</li>
            <li><strong>notes:</strong> optional text.</li>
          </ul>
          <p>The sum of alive, dead, and missing counts cannot exceed the seedling record's planted quantity.</p>
        </div>
        <form id="monitoring-import-form" class="csv-import-form">
          <label for="monitoring-csv-file">Choose a CSV file</label>
          <input id="monitoring-csv-file" name="file" type="file" accept=".csv,text/csv" required>
          <div class="csv-import-actions">
            <button class="button button-primary" type="submit">Import CSV</button>
            <a class="button button-secondary" href="/static/csv/survival-monitoring-template.csv" download="survival-monitoring-template.csv">Download sample CSV</a>
          </div>
          <div id="monitoring-import-result" class="csv-import-result" aria-live="polite"></div>
        </form>
      </section>`;

    const importForm = document.getElementById("monitoring-import-form");
    importForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const submit = importForm.querySelector('[type="submit"]');
      const result = document.getElementById("monitoring-import-result");
      submit.disabled = true;
      submit.textContent = "Importing…";
      result.innerHTML = "";
      try {
        const payload = await apiResponse("/api/monitoring/import", {
          method:"POST",
          body:new FormData(importForm)
        });
        const rejected = payload.data.rejected || [];
        const summary = `<p class="import-success">${number(payload.data.imported)} record${payload.data.imported === 1 ? "" : "s"} imported${rejected.length ? `; ${rejected.length} rejected` : ""}.</p>${rejected.length ? `<details><summary>View rejected rows</summary><ul>${rejected.map((item) => `<li>Row ${item.row}: ${escapeHtml(item.reason)}</li>`).join("")}</ul></details>` : ""}`;
        result.innerHTML = summary;
      } catch (error) {
        result.innerHTML = `<p class="import-error">${escapeHtml(error.message)}</p>`;
      } finally {
        submit.disabled = false;
        submit.textContent = "Import CSV";
      }
    });
  }

  async function renderAnalytics() {
    const [dashboard,bySite,bySpecies,monitoring] = await Promise.all([
      api("/api/reports/dashboard"),
      api("/api/reports/survival-by-site"),
      api("/api/reports/survival-by-species"),
      api("/api/monitoring")
    ]);
    const trend = [...monitoring].sort((a,b) => String(a.monitoring_date).localeCompare(String(b.monitoring_date)));
    content.innerHTML = `
      <div class="page-header"><div><h2>Analytics & Reports</h2><p>Survival summaries generated from the current database.</p></div><div class="toolbar"><input class="field search-input" id="report-filter" aria-label="Filter reports" placeholder="Filter by name…"></div></div>
      <div class="analytics-grid">
        <section class="panel"><div class="panel-header"><h3>Survival by planting site</h3></div><div id="site-report">${bySite.map((row) => reportRow(row.site_name,row)).join("") || '<p class="empty-state">No site report data.</p>'}</div></section>
        <section class="panel"><div class="panel-header"><h3>Survival by species</h3></div><div id="species-report">${bySpecies.map((row) => reportRow(row.species_name,row)).join("") || '<p class="empty-state">No species report data.</p>'}</div></section>
        <section class="panel"><div class="panel-header"><h3>Monitoring trend</h3></div><div class="bar-chart" style="min-height:200px">${trend.length ? trend.map((row) => {
          const height = Math.max(2, Math.min(100, Number(row.survival_rate || 0)));
          return `<div class="bar-column" title="${escapeHtml(formatDate(row.monitoring_date))}: ${rate(row.survival_rate)}"><span class="bar-value">${Number(row.survival_rate || 0).toFixed(0)}%</span><div class="bar" style="height:${height}%"></div><span class="bar-label">${escapeHtml(formatDate(row.monitoring_date).replace(/, 20\d\d/, ""))}</span></div>`;
        }).join("") : '<p class="empty-state">No monitoring history available.</p>'}</div></section>
        <section class="panel"><div class="panel-header"><h3>Program summary</h3></div>
          ${statCard("Seedlings planted",dashboard.seedlings_planted,"All seedling records","❖")}
          <div style="height:8px"></div>
          ${statCard("Overall survival",rate(dashboard.overall_survival_rate),"Latest monitoring counts","◉")}
        </section>
      </div>`;
    document.getElementById("report-filter").addEventListener("input", (event) => {
      const query = event.target.value.toLowerCase();
      document.querySelectorAll("#site-report .report-row,#species-report .report-row").forEach((row) => {
        row.hidden = !row.textContent.toLowerCase().includes(query);
      });
    });
  }
  function reportRow(name,row) {
    const value = Number(row.survival_rate || 0);
    const color = /^#[0-9a-f]{6}$/i.test(row.color) ? row.color : "#277153";
    return `<div class="report-row"><div><strong style="color:${color}">${escapeHtml(name)}</strong><div class="progress"><span style="width:${Math.max(0,Math.min(100,value))}%;background:${color}"></span></div></div><span>${number(row.seedlings_planted)} planted</span><span>${number(row.alive)} alive</span><strong>${rate(value)}</strong></div>`;
  }

  async function renderMap() {
    const sites = await api("/api/sites");
    content.innerHTML = `<div class="page-header"><div><h2>Interactive Site Map</h2><p>Locations that include latitude and longitude.</p></div></div><div class="map-layout"><div id="site-map"></div><aside class="panel site-list">${sites.map((site) => `<div class="site-item" data-site="${site.id}"><strong>${escapeHtml(site.name)}</strong><span>${escapeHtml([site.address,site.municipality,site.province].filter(Boolean).join(", ") || "Location details not provided")}</span></div>`).join("") || '<p class="empty-state">No planting sites available.</p>'}</aside></div>`;
    const located = sites.map((site) => {
      if (site.latitude == null || site.longitude == null || site.latitude === "" || site.longitude === "") return null;
      const latitude = Number(site.latitude);
      const longitude = Number(site.longitude);
      if (!Number.isFinite(latitude) || !Number.isFinite(longitude) || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) return null;
      return Object.assign({}, site, {latitude, longitude});
    }).filter(Boolean);
    if (typeof L === "undefined") {
      document.getElementById("site-map").innerHTML = `<div class="empty-state">Interactive map library could not be loaded. ${located.length ? `${located.length} planting location${located.length === 1 ? "" : "s"} with coordinates remain available in the site list.` : "No coordinates have been recorded."}</div>`;
      return;
    }
    const map = L.map("site-map");
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:"&copy; OpenStreetMap contributors",maxZoom:19}).addTo(map);
    const markers = new Map();
    located.forEach((site) => {
      const marker = L.marker([site.latitude,site.longitude]).addTo(map);
      marker.bindPopup(`<strong>${escapeHtml(site.name)}</strong><br>${escapeHtml([site.address,site.municipality,site.province].filter(Boolean).join(", ") || "No address details")}`);
      markers.set(site.id, marker);
    });
    const markerGroup = markers.size ? L.featureGroup(Array.from(markers.values())) : null;
    if (!markerGroup) {
      document.querySelector(".site-list").insertAdjacentHTML("afterbegin",'<div class="alert alert-info">No planting sites have valid coordinates yet.</div>');
    }
    requestAnimationFrame(() => {
      map.invalidateSize({pan:false});
      if (!markerGroup) {
        map.setView([12.8797,121.7740],5);
      } else if (markers.size === 1) {
        const site = located[0];
        map.setView([site.latitude,site.longitude],13);
      } else {
        map.fitBounds(markerGroup.getBounds(), {padding:[24,24],maxZoom:13});
      }
    });
    content.querySelectorAll("[data-site]").forEach((item) => item.addEventListener("click", () => {
      const siteId = Number(item.dataset.site);
      const site = located.find((row) => row.id === siteId);
      const marker = markers.get(siteId);
      if (!site || !marker) return;
      map.setView([site.latitude,site.longitude],13);
      marker.openPopup();
    }));
  }

  async function renderUsers() {
    if (user?.role !== "admin") {
      content.innerHTML = `<div class="panel"><div class="alert alert-error">Administrator access is required.</div></div>`;
      return;
    }
    const rows = await api("/api/users");
    content.innerHTML = `
      <div class="page-header"><div><h2>User Management</h2><p>Administrator accounts and roles.</p></div><button class="button button-primary" id="add-user" type="button">+ Add user</button></div>
      ${tablePanel(["Name","Username","Role","Actions"], rows.length ? rows.map((row) => `<tr><td><strong>${escapeHtml(row.name)}</strong></td><td>${escapeHtml(row.username)}</td><td><span class="badge role-${escapeHtml(row.role)}">${escapeHtml(row.role)}</span></td><td><div class="table-actions"><button type="button" data-edit="${row.id}">Edit</button><button type="button" class="delete" data-delete="${row.id}">Delete</button></div></td></tr>`).join("") : emptyRow(4,"No users have been recorded."))}
      </div>`;
    bindCrud(rows,"user");
  }

  async function renderPipeline() {
    content.innerHTML = `
      <div class="page-header"><div><h2>CSV Processing Pipeline</h2><p>Acquire, validate, clean, process, store, and serve monitoring data.</p></div>
      ${user?.role === "admin" ? '<button class="button button-primary" id="run-pipeline" type="button">Run pipeline</button>' : ""}
      </div>
      <section class="panel">
        <div class="panel-header"><h3>Real data flow</h3></div>
        <pre class="mermaid">flowchart LR
  A[Acquire: monitoring CSV] --> B[Validate]
  B -->|valid rows| C[Clean and deduplicate]
  B -->|invalid rows| X[Rejected rows and run log]
  C --> D[Process: survival rate and classification]
  D --> E[(SQLite: processed records and stage logs)]
  E --> F[REST API and reports]
  F --> G[Pipeline page and dashboard]</pre>
      </section>
      <section class="panel" id="pipeline-run-panel"><div class="loading-state"><div class="spinner"></div><p>Loading last pipeline run…</p></div></section>`;

    const mermaid = window.mermaid;
    if (mermaid) {
      mermaid.initialize({startOnLoad:false, theme: document.body.classList.contains("dark") ? "dark" : "default"});
      mermaid.run({nodes:[content.querySelector(".mermaid")]});
    }
    if (user?.role === "admin") {
      document.getElementById("run-pipeline").addEventListener("click", async () => {
        const button = document.getElementById("run-pipeline");
        button.disabled = true;
        button.textContent = "Running…";
        try {
          await api("/api/pipeline/run", {method:"POST"});
          toast("Pipeline run completed.");
          await renderPipeline();
        } catch (error) {
          toast(error.message, "error");
          button.disabled = false;
          button.textContent = "Run pipeline";
        }
      });
    }
    try {
      const runs = await api("/api/pipeline/runs");
      const latest = token ? await api("/api/pipeline/runs/latest") : null;
      document.getElementById("pipeline-run-panel").innerHTML = `
        <div class="panel-header"><h3>Pipeline run history</h3><span class="muted">Most recent 20 runs</span></div>
        ${runs.length ? runs.map((run) => `
          <section class="pipeline-history-run">
            <div class="panel-header"><h4>Run #${number(run.id)} · ${escapeHtml(run.started_at ? new Date(run.started_at).toLocaleString() : "Date unavailable")}</h4><span class="badge ${run.status === "done" ? "status-good" : "status-poor"}">${escapeHtml(run.status || "unknown")}</span></div>
            <p class="muted">${number(run.rejected_count)} rejected rows</p>
            ${run.stages.length ? tablePanel(["Stage","Status","Records in","Records out","Errors","Run time"], run.stages.map((stage) => `<tr><td><strong>${escapeHtml(stage.stage_name)}</strong></td><td><span class="badge">${escapeHtml(stage.status)}</span></td><td>${number(stage.records_in)}</td><td>${number(stage.records_out)}</td><td>${number(stage.error_count)}</td><td>${number(stage.duration_ms)} ms</td></tr>`).join("")) : '<p class="empty-state">No stage details recorded.</p>'}
          </section>`).join("") : '<p class="empty-state">No pipeline runs have been recorded.</p>'}
        ${latest ? `
          <div class="panel-header"><h3>Rejected rows from latest run</h3></div>
          ${latest.rejected.length ? tablePanel(["Row","Reason"], latest.rejected.map((row) => `<tr><td>${number(row.row)}</td><td>${escapeHtml(row.reason)}</td></tr>`).join("")) : '<p class="empty-state">No rejected rows recorded.</p>'}` : ""}`;
    } catch (error) {
      document.getElementById("pipeline-run-panel").innerHTML = `<div class="alert alert-error">${escapeHtml(error.message)}</div>`;
    }
  }

  async function renderArchitecture() {
    content.innerHTML = `
      <section class="panel">
        <div class="panel-header"><h3>System architecture</h3><a href="/docs/architecture.html">Open printable architecture</a></div>
        <iframe title="System architecture" src="/docs/architecture.html" style="width:100%;height:520px;border:1px solid var(--border);border-radius:12px"></iframe>
      </section>`;
  }

  async function renderContributors() {
    const contributors = [
      {
        name:"HEART CABREZA LAROYA",
        handle:"@23ln5400ms-cmd",
        initials:"HL",
        role:"Frontend & Documentation",
        participation:"Contributed to frontend implementation, UI/UX, responsive design, frontend testing, and documentation."
      },
      {
        name:"ESTIFANIE FERNANDO",
        handle:"@httpaniii",
        initials:"EF",
        role:"Frontend Participation",
        participation:"Participation in the frontend work and project contributor record."
      },
      {
        name:"IAN GEOFREY SANGALANG",
        handle:"@Geo-1818",
        initials:"G",
        role:"Backend Development",
        participation:"Led most backend work, including API routes, database integration, the processing pipeline, external services, and deployment."
      }
    ];

    content.innerHTML = `
      <div class="page-header">
        <div><h2>Project contributors</h2><p>The team members who contributed to the CS-26 TreeTrack project.</p></div>
      </div>
      <section class="contributors-grid" aria-label="Project contributor list">
        ${contributors.map((contributor) => `
          <article class="contributor-card">
            <div class="contributor-card-head">
              <div class="contributor-avatar" aria-hidden="true">${escapeHtml(contributor.initials)}</div>
              <div>
                <h3>${escapeHtml(contributor.name)}</h3>
                <span class="handle">${escapeHtml(contributor.handle)}</span>
              </div>
            </div>
            <p>${escapeHtml(contributor.participation)}</p>
            <span class="contributor-role">${escapeHtml(contributor.role)}</span>
          </article>
        `).join("")}
      </section>`;
  }

  async function renderCompare() {
    content.innerHTML = `
      <div class="page-header"><div><h2>AI Slop vs. Engineered</h2><p>One deliberately naive monitoring implementation compared with the project design.</p></div></div>
      <section class="panel">
        <div class="panel-header"><h3>Desktop comparison</h3></div>
        <div class="compare-grid">
          <figure><img src="/static/img/compare/before-desktop.png" alt="Before: naive desktop monitoring interface"><figcaption>Before - naive desktop interface</figcaption></figure>
          <figure><img src="/static/img/compare/after-desktop.png" alt="After: engineered desktop dashboard"><figcaption>After - engineered desktop dashboard</figcaption></figure>
        </div>
      </section>
      <section class="panel">
        <div class="panel-header"><h3>Mobile comparison</h3></div>
        <div class="compare-grid">
          <figure><img src="/static/img/compare/before-mobile.png" alt="Before: naive mobile monitoring interface"><figcaption>Before - naive mobile interface</figcaption></figure>
          <figure><img src="/static/img/compare/after-mobile.png" alt="After: engineered mobile dashboard"><figcaption>After - engineered mobile dashboard</figcaption></figure>
        </div>
      </section>
      <section class="panel">
        <div class="panel-header"><h3>Feature workflow comparison</h3></div>
        <div class="compare-grid">
          <figure><img src="/static/img/compare/before-feature-workflow.png" alt="Before: naive monitoring workflow"><figcaption>Before - hard-coded values and no validation</figcaption></figure>
          <figure><img src="/static/img/compare/after-feature-workflow.png" alt="After: engineered monitoring workflow"><figcaption>After - validated Flask monitoring workflow</figcaption></figure>
        </div>
      </section>
      <section class="panel">
        <div class="panel-header"><h3>Test comparison</h3></div>
        <p>The naive implementation accepts negative counts. The engineered implementation rejects negative totals and exercises validation through unittest coverage.</p>
        <p><strong>Actual suite:</strong> run <code>python tests/slop_comparison/run_comparison.py</code>; <code>python -m unittest discover -s tests -v</code> also verifies the engineered implementation.</p>
      </section>
      ${tablePanel(["Area","Slop version","Engineered version"], [
        ["Code structure","One route with mixed concerns","Blueprints, services, models, pipeline stages"],
        ["Readability","Dense and generic","Named functions and clear modules"],
        ["Validation","None","Required fields, ranges, dates, and counts"],
        ["Error handling","Absent","Custom exceptions and consistent JSON errors"],
        ["Security","Hard-coded secret","Environment secrets and hashed passwords"],
        ["Accessibility","No labels or keyboard review","Labels, semantic HTML, keyboard controls"],
        ["Responsiveness","Fixed layout","Responsive navigation and tables"],
        ["Performance","Unbounded queries","Filtered SQLAlchemy queries and API cache"],
        ["Tests","None","unittest test suite"],
        ["Documentation","None","README, architecture, API and pipeline docs"]
      ].map((row) => `<tr><td><strong>${escapeHtml(row[0])}</strong></td><td>${escapeHtml(row[1])}</td><td>${escapeHtml(row[2])}</td></tr>`).join(""))}`;
  }

  render();
})();
