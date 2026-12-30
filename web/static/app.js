(() => {
  const CATEGORY_COLORS = {
    Images: "#0F766E",
    Documents: "#0369A1",
    Audio: "#7C3AED",
    Videos: "#B45309",
    Installers: "#BE123C",
    Code: "#15803D",
    Archives: "#4338CA",
    Others: "#526567",
  };

  const state = {
    activeView: "overview",
    appState: null,
    overview: null,
    scan: null,
    duplicates: null,
    history: null,
    scanCategory: "All",
    scanQuery: "",
    selectedScanPaths: new Set(),
    selectedDupePaths: new Set(),
    historyStatus: "all",
    historyQuery: "",
    activeZipPath: null,
    editedCategories: {},
  };

  const $ = (id) => document.getElementById(id);

  function catColor(name) {
    if (CATEGORY_COLORS[name]) return CATEGORY_COLORS[name];
    let hash = 0;
    for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) | 0;
    const palette = Object.values(CATEGORY_COLORS);
    return palette[Math.abs(hash) % palette.length];
  }

  function formatBytes(bytes) {
    let size = Math.max(0, Number(bytes) || 0);
    const units = ["B", "KB", "MB", "GB", "TB"];
    let i = 0;
    while (size >= 1024 && i < units.length - 1) {
      size /= 1024;
      i++;
    }
    if (i === 0) return `${Math.round(size)} B`;
    return `${size < 100 ? size.toFixed(1) : Math.round(size)} ${units[i]}`;
  }

  function formatTime(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function escapeHtml(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function toast(message, type = "info") {
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    $("toast-container").appendChild(el);
    setTimeout(() => el.remove(), 3600);
  }

  async function api(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || data.message || `Request failed (${res.status})`);
    }
    return data;
  }

  function statusBadge(status) {
    const map = {
      moved: "badge-primary",
      restored: "badge-success",
      trashed: "badge-warning",
      deleted: "badge-danger",
      skipped: "badge-neutral",
      error: "badge-danger",
    };
    const cls = map[status] || "badge-neutral";
    return `<span class="badge ${cls}">${escapeHtml(status)}</span>`;
  }

  function applyTheme(theme) {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }

  function updateChrome() {
    if (!state.appState) return;
    const { version, python_version, settings, target_exists, folder_display, watcher, category_count } = state.appState;
    $("app-version").textContent = `v${version}`;
    $("titlebar-folder").textContent = folder_display;
    $("sidebar-folder-path").textContent = settings.target_folder;
    $("sidebar-runtime-meta").textContent = `Python ${python_version} · ${category_count} categories`;
    $("folder-status-dot").classList.toggle("error", !target_exists);

    const wPill = $("sidebar-watcher-pill");
    const wDot = $("sidebar-watcher-dot");
    const wText = $("sidebar-watcher-text");
    if (watcher.running) {
      wPill.classList.add("running");
      wDot.style.background = "var(--success)";
      wText.textContent = `Auto-Watch: On (${watcher.interval}s)`;
    } else {
      wPill.classList.remove("running");
      wDot.style.background = "var(--outline)";
      wText.textContent = "Auto-Watch: Off";
    }
    $("dupes-mode-hint").textContent =
      settings.duplicate_delete_mode === "permanent"
        ? "Mode: Permanent delete"
        : "Mode: Move to .filely_trash (recoverable)";
    $("last-scan-label").textContent = `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
  }

  async function switchView(viewName) {
    state.activeView = viewName;
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    document.querySelectorAll(".view").forEach((sec) => {
      sec.hidden = sec.id !== `view-${viewName}`;
    });

    if (viewName === "overview") await loadOverview();
    if (viewName === "scan") await loadScan();
    if (viewName === "duplicates") await loadDuplicates(false);
    if (viewName === "history") await loadHistory();
    if (viewName === "settings") {
      await loadState();
      renderSettings();
    }
  }

  async function loadState() {
    state.appState = await api("/api/state");
    applyTheme(state.appState.settings.theme);
    updateChrome();
  }

  async function loadOverview(refreshDupes = false) {
    const data = await api(`/api/overview?refresh=${refreshDupes ? "true" : "false"}`);
    state.overview = data;
    const { stats, recent_activity, duplicates_summary, watcher } = data;
    if (state.appState) state.appState.watcher = watcher;
    updateChrome();

    $("sidebar-total-size").textContent = stats.total_size_formatted;
    $("nav-badge-unsorted").textContent = stats.unsorted_files;
    $("nav-badge-dupes").textContent = duplicates_summary.group_count;

    $("overview-subtitle").textContent = stats.exists
      ? `${stats.total_files.toLocaleString()} total files indexed across ${stats.categories.length} categories in ${data.folder_display}`
      : `Target folder not found: ${stats.folder}`;
    $("btn-overview-dupes").textContent = `Review ${duplicates_summary.group_count} Duplicates`;
    $("btn-overview-scan").textContent = `Scan & Organize (${stats.unsorted_files})`;

    $("kpi-total-size").textContent = stats.total_size_formatted;
    $("kpi-organized-count").textContent = `${stats.organized_files.toLocaleString()} organized`;
    $("kpi-top-summary").textContent = stats.top_summary;

    $("kpi-unsorted-count").textContent = `${stats.unsorted_files} ${stats.unsorted_files === 1 ? "file" : "files"}`;
    $("kpi-unsorted-size").textContent = stats.unsorted_size_formatted;
    $("kpi-unsorted-note").textContent =
      stats.unsorted_files > 0 ? "Ready to route into category subfolders" : "Folder is clean — nothing unsorted";

    $("kpi-dupe-size").textContent = duplicates_summary.reclaimable_formatted;
    $("kpi-dupe-groups").textContent = `${duplicates_summary.group_count} ${duplicates_summary.group_count === 1 ? "group" : "groups"}`;
    $("breakdown-total").textContent = `${stats.total_size_formatted} total`;

    const bar = $("segmented-bar");
    bar.innerHTML = stats.bar_segments
      .filter((c) => c.size_bytes > 0)
      .map(
        (c) =>
          `<div class="bar-segment" style="width:${Math.max(1.5, c.percent)}%;background:${catColor(c.name)}" title="${escapeHtml(c.name)}: ${escapeHtml(c.size_formatted)} (${c.percent}%)"></div>`
      )
      .join("");

    const tiles = $("category-tiles");
    tiles.innerHTML = stats.categories
      .map(
        (c) => `
        <button class="category-tile" type="button" data-filter-cat="${escapeHtml(c.name)}">
          <div class="category-tile-left">
            <span class="cat-dot" style="background:${catColor(c.name)}"></span>
            <div>
              <div class="category-tile-name">${escapeHtml(c.name)}</div>
              <div class="category-tile-count">${c.count} ${c.count === 1 ? "file" : "files"}</div>
            </div>
          </div>
          <span class="category-tile-size">${escapeHtml(c.size_formatted)}</span>
        </button>`
      )
      .join("");

    tiles.querySelectorAll("[data-filter-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scanCategory = btn.dataset.filterCat;
        switchView("scan");
      });
    });

    const tbody = $("overview-activity-body");
    if (!recent_activity.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="muted" style="text-align:center;padding:24px;">No activity yet. Organize files in Scan &amp; Organize to populate this log.</td></tr>`;
    } else {
      tbody.innerHTML = recent_activity
        .slice(0, 8)
        .map(
          (entry) => `
          <tr>
            <td class="mono">${escapeHtml(entry.file_name)}</td>
            <td class="mono muted">${escapeHtml(entry.category ? `${entry.category}/` : entry.destination)}</td>
            <td>${statusBadge(entry.status)}</td>
            <td class="mono muted text-right tabular">${escapeHtml(entry.size_formatted)}</td>
            <td class="mono muted text-right tabular">${escapeHtml(formatTime(entry.timestamp))}</td>
          </tr>`
        )
        .join("");
    }
  }

  async function loadScan() {
    const data = await api("/api/scan");
    state.scan = data;
    state.selectedScanPaths = new Set(data.files.map((f) => f.path));
    $("nav-badge-unsorted").textContent = data.count;
    renderScan();
  }

  function getFilteredScanFiles() {
    if (!state.scan) return [];
    const q = state.scanQuery.trim().toLowerCase();
    return state.scan.files.filter((f) => {
      const catOk = state.scanCategory === "All" || f.category === state.scanCategory;
      const queryOk = !q || f.name.toLowerCase().includes(q) || f.extension.toLowerCase().includes(q);
      return catOk && queryOk;
    });
  }

  function renderScan() {
    const data = state.scan;
    if (!data) return;

    $("scan-subtitle").textContent = data.exists
      ? `${data.count} unsorted ${data.count === 1 ? "file" : "files"} in ${data.folder_display} ready for extension routing`
      : `Target folder not found: ${data.folder}`;

    const pills = $("scan-filter-pills");
    const cats = Object.keys(data.category_counts).sort();
    const pillItems = [
      { label: "All", count: data.count },
      ...cats.map((c) => ({ label: c, count: data.category_counts[c] })),
    ];
    if (state.scanCategory !== "All" && !data.category_counts[state.scanCategory]) {
      state.scanCategory = "All";
    }
    pills.innerHTML = pillItems
      .map(
        (p) =>
          `<button class="pill ${state.scanCategory === p.label ? "active" : ""}" data-cat="${escapeHtml(p.label)}" type="button">${escapeHtml(p.label)} (${p.count})</button>`
      )
      .join("");
    pills.querySelectorAll("[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.scanCategory = btn.dataset.cat;
        renderScan();
      });
    });

    const visible = getFilteredScanFiles();
    const tbody = $("scan-table-body");
    if (!visible.length) {
      tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><h3>${data.count === 0 ? "Your folder is already organized!" : "No matching files"}</h3><p>${data.count === 0 ? "Drop new files into your target folder and click Re-scan Folder." : "Try clearing your search or category filter."}</p></div></td></tr>`;
    } else {
      tbody.innerHTML = visible
        .map((f) => {
          const checked = state.selectedScanPaths.has(f.path);
          return `
            <tr>
              <td><input type="checkbox" class="scan-row-check" data-path="${escapeHtml(f.path)}" ${checked ? "checked" : ""}></td>
              <td class="mono">${escapeHtml(f.name)}</td>
              <td><span class="ext-tag">${escapeHtml(f.extension)}</span></td>
              <td><span class="cat-label"><span class="cat-dot" style="background:${catColor(f.category)}"></span>${escapeHtml(f.category)}</span></td>
              <td class="mono muted">${escapeHtml(data.folder_display)}/${escapeHtml(f.category)}/</td>
              <td>${f.is_zip ? `<button class="btn btn-sm btn-inspect-zip" data-zip="${escapeHtml(f.path)}" type="button">Inspect ZIP</button>` : `<span class="muted">—</span>`}</td>
              <td class="mono muted text-right tabular">${escapeHtml(f.size_formatted)}</td>
            </tr>`;
        })
        .join("");
    }

    tbody.querySelectorAll(".scan-row-check").forEach((cb) => {
      cb.addEventListener("change", () => {
        if (cb.checked) state.selectedScanPaths.add(cb.dataset.path);
        else state.selectedScanPaths.delete(cb.dataset.path);
        updateScanSelectionSummary();
      });
    });

    tbody.querySelectorAll(".btn-inspect-zip").forEach((btn) => {
      btn.addEventListener("click", () => openZipModal(btn.dataset.zip));
    });

    updateScanSelectionSummary();
  }

  function updateScanSelectionSummary() {
    if (!state.scan) return;
    const visible = getFilteredScanFiles();
    const visiblePaths = visible.map((f) => f.path);
    const allChecked = visiblePaths.length > 0 && visiblePaths.every((p) => state.selectedScanPaths.has(p));
    $("scan-select-all").checked = allChecked;

    let selectedBytes = 0;
    let selectedCount = 0;
    for (const f of state.scan.files) {
      if (state.selectedScanPaths.has(f.path)) {
        selectedBytes += f.size_bytes;
        selectedCount++;
      }
    }
    $("scan-selected-size").textContent = `${formatBytes(selectedBytes)} selected`;
    const moveBtn = $("btn-move-selected");
    moveBtn.textContent = `Move ${selectedCount} Selected`;
    moveBtn.disabled = selectedCount === 0;
  }

  async function moveSelectedFiles() {
    const paths = Array.from(state.selectedScanPaths);
    if (!paths.length) return;
    const btn = $("btn-move-selected");
    btn.disabled = true;
    try {
      const res = await api("/api/organize", {
        method: "POST",
        body: JSON.stringify({ paths }),
      });
      toast(`Organized ${res.moved} moved · ${res.skipped} skipped · ${res.errors} errors`, res.errors ? "error" : "success");
      await Promise.all([loadScan(), loadOverview(false)]);
    } catch (err) {
      toast(err.message, "error");
      btn.disabled = false;
    }
  }

  async function openZipModal(zipPath) {
    state.activeZipPath = zipPath;
    $("zip-modal").hidden = false;
    $("zip-modal-title").textContent = "Inspecting archive…";
    $("zip-modal-body").innerHTML = `<div class="muted">Reading ZIP headers…</div>`;
    $("zip-modal-extract").disabled = true;
    try {
      const info = await api("/api/zip/inspect", {
        method: "POST",
        body: JSON.stringify({ path: zipPath }),
      });
      $("zip-modal-title").textContent = info.name;
      $("zip-modal-extract").disabled = false;
      const rows = info.entries
        .map(
          (e) => `
          <tr>
            <td class="mono">${escapeHtml(e.name)}</td>
            <td class="mono muted text-right tabular">${escapeHtml(e.size_formatted)}</td>
            <td class="mono muted text-right tabular">${escapeHtml(e.compressed_formatted)}</td>
          </tr>`
        )
        .join("");
      $("zip-modal-body").innerHTML = `
        <p class="muted" style="margin-top:0;">${info.file_count} files · ${info.total_uncompressed_formatted} uncompressed · ${info.compression_savings_pct}% saved${info.truncated ? " (showing first 200)" : ""}</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Entry</th><th class="text-right">Size</th><th class="text-right">Compressed</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="3" class="muted" style="text-align:center;">Empty archive</td></tr>`}</tbody>
          </table>
        </div>`;
    } catch (err) {
      $("zip-modal-body").innerHTML = `<div style="color:var(--danger);">${escapeHtml(err.message)}</div>`;
    }
  }

  async function loadDuplicates(forceRefresh = true) {
    const includeSub = $("dupes-include-subfolders").checked;
    if (!forceRefresh && state.duplicates) {
      renderDuplicates();
      return;
    }
    $("dupes-subtitle").textContent = "Hashing candidate files with SHA-256…";
    const data = await api(`/api/duplicates?include_subfolders=${includeSub}`);
    state.duplicates = data;
    state.selectedDupePaths.clear();
    $("nav-badge-dupes").textContent = data.group_count;
    renderDuplicates();
  }

  function renderDuplicates() {
    const data = state.duplicates;
    if (!data) return;
    $("dupes-subtitle").textContent = `${data.group_count} exact SHA-256 duplicate ${data.group_count === 1 ? "group" : "groups"} detected · ${data.reclaimable_formatted} reclaimable`;

    const container = $("dupes-container");
    if (!data.groups.length) {
      container.innerHTML = `<div class="card empty-state"><h3>No duplicate files found</h3><p>Every file in your target folder has a unique SHA-256 hash.</p></div>`;
      updateDupeButton();
      return;
    }

    container.innerHTML = data.groups
      .map(
        (g) => `
        <article class="group-card">
          <div class="group-header">
            <div class="group-title-block">
              <span class="group-title mono">${escapeHtml(g.display_name)}</span>
              <span class="badge badge-neutral">${escapeHtml(g.hash_short)}</span>
            </div>
            <span class="badge badge-warning">${escapeHtml(g.reclaimable_formatted)} reclaimable</span>
          </div>
          ${g.copies
            .map((copy) => {
              const checked = state.selectedDupePaths.has(copy.path);
              return `
                <div class="group-row">
                  <div class="group-row-left">
                    <input type="checkbox" class="dupe-check" data-path="${escapeHtml(copy.path)}" data-size="${copy.size_bytes}" ${checked ? "checked" : ""}>
                    <div>
                      <div class="group-row-path">${escapeHtml(copy.relative_path)}</div>
                      <div class="group-row-meta">Modified ${escapeHtml(formatTime(copy.modified_at))} · ${escapeHtml(copy.size_formatted)}</div>
                    </div>
                  </div>
                  ${copy.recommended_keep ? `<span class="badge badge-primary">Keep (Recommended)</span>` : `<span class="badge badge-danger">Duplicate Copy</span>`}
                </div>`;
            })
            .join("")}
        </article>`
      )
      .join("");

    container.querySelectorAll(".dupe-check").forEach((cb) => {
      cb.addEventListener("change", () => {
        if (cb.checked) state.selectedDupePaths.add(cb.dataset.path);
        else state.selectedDupePaths.delete(cb.dataset.path);
        updateDupeButton();
      });
    });

    updateDupeButton();
  }

  function updateDupeButton() {
    let bytes = 0;
    if (state.duplicates) {
      for (const g of state.duplicates.groups) {
        for (const c of g.copies) {
          if (state.selectedDupePaths.has(c.path)) bytes += c.size_bytes;
        }
      }
    }
    const count = state.selectedDupePaths.size;
    const btn = $("btn-dupes-remove");
    btn.textContent = count ? `Remove ${count} Selected (${formatBytes(bytes)})` : "Remove 0 Selected";
    btn.disabled = count === 0;
  }

  async function loadHistory() {
    state.history = await api("/api/history");
    renderHistory();
  }

  function renderHistory() {
    const data = state.history;
    if (!data) return;
    const runs = data.runs || [];

    const latestRestorable = runs.find((r) =>
      r.entries.some((e) => !e.restored && (e.status === "moved" || e.status === "trashed"))
    );
    const undoBtn = $("btn-history-undo-last");
    if (latestRestorable) {
      undoBtn.disabled = false;
      undoBtn.textContent = `Undo Last Run (#${latestRestorable.run_number})`;
      undoBtn.dataset.runNumber = latestRestorable.run_number;
    } else {
      undoBtn.disabled = true;
      undoBtn.textContent = "Undo Last Run";
    }

    const q = state.historyQuery.trim().toLowerCase();
    const container = $("history-container");
    const cards = [];

    for (const run of runs) {
      const filtered = run.entries.filter((e) => {
        const statusOk = state.historyStatus === "all" || e.status === state.historyStatus;
        const qOk = !q || e.file_name.toLowerCase().includes(q) || (e.category || "").toLowerCase().includes(q);
        return statusOk && qOk;
      });
      if (!filtered.length) continue;

      const hasRestorable = run.entries.some(
        (e) => !e.restored && (e.status === "moved" || e.status === "trashed")
      );
      cards.push(`
        <article class="group-card">
          <div class="group-header">
            <div class="group-title-block">
              <span class="group-title">Run #${run.run_number}</span>
              <span class="badge badge-neutral">${escapeHtml(run.action_type)}</span>
              <span class="muted" style="font-size:12px;">${escapeHtml(formatTime(run.created_at))} · ${run.entries.length} items</span>
            </div>
            ${hasRestorable ? `<button class="btn btn-sm btn-restore-run" data-run="${run.run_number}" type="button">Restore Run</button>` : `<span class="badge badge-neutral">Completed</span>`}
          </div>
          ${filtered
            .map((e) => {
              const canRestore = !e.restored && (e.status === "moved" || e.status === "trashed");
              return `
                <div class="group-row">
                  <div class="group-row-left" style="flex-direction:column;align-items:flex-start;gap:2px;">
                    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                      <span class="mono" style="font-weight:500;">${escapeHtml(e.file_name)}</span>
                      ${statusBadge(e.status)}
                      <span class="mono muted">${escapeHtml(e.size_formatted)}</span>
                    </div>
                    <div class="group-row-meta mono">${escapeHtml(e.source)} → ${escapeHtml(e.destination)}</div>
                  </div>
                  ${canRestore ? `<button class="btn btn-sm btn-restore-entry" data-run="${run.run_number}" data-id="${escapeHtml(e.id)}" type="button">Restore</button>` : ""}
                </div>`;
            })
            .join("")}
        </article>`);
    }

    container.innerHTML = cards.length
      ? cards.join("")
      : `<div class="card empty-state"><h3>No matching history entries</h3><p>File operations you perform in Filely will be logged here with one-click restore.</p></div>`;

    container.querySelectorAll(".btn-restore-run").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const res = await api("/api/history/restore-run", {
          method: "POST",
          body: JSON.stringify({ run_number: Number(btn.dataset.run) }),
        });
        toast(`Restored ${res.restored} file(s)${res.errors.length ? ` · ${res.errors.length} error(s)` : ""}`, res.errors.length ? "error" : "success");
        await Promise.all([loadHistory(), loadOverview(false)]);
      });
    });

    container.querySelectorAll(".btn-restore-entry").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const res = await api("/api/history/restore-entry", {
          method: "POST",
          body: JSON.stringify({ run_number: Number(btn.dataset.run), entry_id: btn.dataset.id }),
        });
        toast(res.message || "Entry updated", res.status === "restored" ? "success" : "error");
        await Promise.all([loadHistory(), loadOverview(false)]);
      });
    });
  }

  function renderSettings() {
    if (!state.appState) return;
    const s = state.appState.settings;
    const w = state.appState.watcher;

    $("setting-target-folder").value = s.target_folder;
    $("setting-conflict-policy").value = s.conflict_policy;
    $("setting-delete-mode").value = s.duplicate_delete_mode;
    $("setting-watch-enabled").checked = Boolean(s.auto_watch_enabled);
    $("setting-watch-interval").value = s.auto_watch_interval;
    $("setting-watch-status").textContent = w.running
      ? `Watcher active (every ${w.interval}s)${w.last_check ? ` · Last check: ${formatTime(w.last_check)} (${w.last_moved} moved)` : ""}`
      : "Watcher is currently stopped.";

    state.editedCategories = JSON.parse(JSON.stringify(s.categories));
    renderCategoryRules();
  }

  function renderCategoryRules() {
    const list = $("rules-list");
    list.innerHTML = Object.entries(state.editedCategories)
      .map(
        ([name, exts]) => `
        <div class="rule-row">
          <div class="rule-name">
            <span class="cat-dot" style="background:${catColor(name)}"></span>
            <span>${escapeHtml(name)}</span>
          </div>
          <input class="input input-mono rule-ext-input" data-cat="${escapeHtml(name)}" type="text" value="${escapeHtml(exts.join(", "))}">
          <button class="btn btn-sm btn-remove-cat" data-cat="${escapeHtml(name)}" type="button">Remove</button>
        </div>`
      )
      .join("");

    list.querySelectorAll(".rule-ext-input").forEach((inp) => {
      inp.addEventListener("input", () => {
        state.editedCategories[inp.dataset.cat] = inp.value
          .split(/[,\s]+/)
          .map((x) => x.trim())
          .filter(Boolean);
      });
    });
    list.querySelectorAll(".btn-remove-cat").forEach((btn) => {
      btn.addEventListener("click", () => {
        delete state.editedCategories[btn.dataset.cat];
        renderCategoryRules();
      });
    });
  }

  function bindEvents() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });

    $("btn-overview-dupes").addEventListener("click", () => switchView("duplicates"));
    $("btn-overview-scan").addEventListener("click", () => switchView("scan"));
    $("btn-view-full-history").addEventListener("click", () => switchView("history"));

    $("btn-global-refresh").addEventListener("click", async () => {
      await loadState();
      if (state.activeView === "overview") await loadOverview(true);
      else if (state.activeView === "scan") await loadScan();
      else if (state.activeView === "duplicates") await loadDuplicates(true);
      else if (state.activeView === "history") await loadHistory();
      toast("Refreshed folder data", "success");
    });

    $("btn-theme-toggle").addEventListener("click", async () => {
      const next = document.documentElement.classList.contains("dark") ? "light" : "dark";
      applyTheme(next);
      try {
        const res = await api("/api/settings", { method: "POST", body: JSON.stringify({ theme: next }) });
        state.appState.settings = res.settings;
      } catch (err) {
        toast(err.message, "error");
      }
    });

    // Scan view
    $("btn-rescan").addEventListener("click", loadScan);
    $("scan-search").addEventListener("input", (e) => {
      state.scanQuery = e.target.value;
      renderScan();
    });
    $("scan-select-all").addEventListener("change", (e) => {
      const visible = getFilteredScanFiles();
      for (const f of visible) {
        if (e.target.checked) state.selectedScanPaths.add(f.path);
        else state.selectedScanPaths.delete(f.path);
      }
      renderScan();
    });
    $("btn-move-selected").addEventListener("click", moveSelectedFiles);

    // ZIP modal
    const closeZip = () => {
      $("zip-modal").hidden = true;
      state.activeZipPath = null;
    };
    $("zip-modal-close").addEventListener("click", closeZip);
    $("zip-modal-cancel").addEventListener("click", closeZip);
    $("zip-modal-extract").addEventListener("click", async () => {
      if (!state.activeZipPath) return;
      try {
        const res = await api("/api/zip/extract", {
          method: "POST",
          body: JSON.stringify({ path: state.activeZipPath }),
        });
        toast(res.message, "success");
        closeZip();
        await loadScan();
      } catch (err) {
        toast(err.message, "error");
      }
    });

    // Duplicates view
    $("btn-dupes-rescan").addEventListener("click", () => loadDuplicates(true));
    $("dupes-include-subfolders").addEventListener("change", () => loadDuplicates(true));
    $("btn-dupes-autoselect").addEventListener("click", () => {
      if (!state.duplicates) return;
      state.selectedDupePaths.clear();
      for (const g of state.duplicates.groups) {
        for (const c of g.copies) {
          if (!c.recommended_keep) state.selectedDupePaths.add(c.path);
        }
      }
      renderDuplicates();
    });
    $("btn-dupes-remove").addEventListener("click", async () => {
      const paths = Array.from(state.selectedDupePaths);
      if (!paths.length) return;
      const mode = state.appState?.settings?.duplicate_delete_mode || "trash";
      const label = mode === "permanent" ? "permanently delete" : "move to .filely_trash";
      if (!window.confirm(`Are you sure you want to ${label} ${paths.length} duplicate file(s)?`)) return;
      try {
        const res = await api("/api/duplicates/remove", {
          method: "POST",
          body: JSON.stringify({ paths, mode }),
        });
        toast(`Removed ${res.removed_count} duplicate(s) (${res.removed_formatted})`, res.errors.length ? "error" : "success");
        await Promise.all([loadDuplicates(true), loadOverview(false)]);
      } catch (err) {
        toast(err.message, "error");
      }
    });

    // History view
    $("history-filter-pills").querySelectorAll("[data-status]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.historyStatus = btn.dataset.status;
        $("history-filter-pills").querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        renderHistory();
      });
    });
    $("history-search").addEventListener("input", (e) => {
      state.historyQuery = e.target.value;
      renderHistory();
    });
    $("btn-history-undo-last").addEventListener("click", async () => {
      const runNum = Number($("btn-history-undo-last").dataset.runNumber);
      if (!runNum) return;
      const res = await api("/api/history/restore-run", {
        method: "POST",
        body: JSON.stringify({ run_number: runNum }),
      });
      toast(`Restored ${res.restored} file(s) from Run #${runNum}`, "success");
      await Promise.all([loadHistory(), loadOverview(false)]);
    });
    $("btn-history-clear").addEventListener("click", async () => {
      if (!window.confirm("Clear all history log entries? This does not delete any files.")) return;
      await api("/api/history/clear", { method: "POST" });
      toast("History log cleared", "info");
      await Promise.all([loadHistory(), loadOverview(false)]);
    });

    // Settings view
    $("btn-browse-folder").addEventListener("click", async () => {
      try {
        const res = await api("/api/browse-folder", { method: "POST" });
        if (res.status === "ok" && res.path) {
          $("setting-target-folder").value = res.path;
        }
      } catch (err) {
        toast("Folder picker unavailable — type path manually.", "info");
      }
    });
    $("btn-add-category").addEventListener("click", () => {
      const name = $("new-category-name").value.trim();
      if (!name || name.toLowerCase() === "others") return;
      if (!state.editedCategories[name]) {
        state.editedCategories[name] = [];
        renderCategoryRules();
      }
      $("new-category-name").value = "";
    });
    $("btn-settings-save").addEventListener("click", async () => {
      try {
        const payload = {
          target_folder: $("setting-target-folder").value.trim(),
          conflict_policy: $("setting-conflict-policy").value,
          duplicate_delete_mode: $("setting-delete-mode").value,
          auto_watch_enabled: $("setting-watch-enabled").checked,
          auto_watch_interval: Number($("setting-watch-interval").value) || 10,
          categories: state.editedCategories,
        };
        const res = await api("/api/settings", { method: "POST", body: JSON.stringify(payload) });
        state.appState.settings = res.settings;
        state.appState.watcher = res.watcher;
        await loadState();
        renderSettings();
        toast("Configuration saved", "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });
    $("btn-settings-reset").addEventListener("click", async () => {
      if (!window.confirm("Reset all settings and category rules back to defaults?")) return;
      const res = await api("/api/settings/reset", { method: "POST" });
      state.appState.settings = res.settings;
      state.appState.watcher = res.watcher;
      await loadState();
      renderSettings();
      toast("Settings reset to defaults", "info");
    });
  }

  async function init() {
    bindEvents();
    try {
      await loadState();
      await loadOverview(false);
    } catch (err) {
      toast(`Failed to load Filely: ${err.message}`, "error");
    }
  }

  init();
})();
