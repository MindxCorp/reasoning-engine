// premise_factory/premise_factory.js

const PF_STORAGE_KEY = "premise_factory_state_v1";

let activeInputTab = "text";
let activeSymbolicView = "combined";
let activeWorkspaceTab = "truthtable";
let selectedFile = null;
let selectedFileInfo = null; // { name, size } persisted for display across navigation
let lastAnalysis = null;

const PRESETS = {
  socrates: `As far as we know, every human is mortal.
We know that Socrates is a human.
And so, Socrates is definitely mortal.`,

  chained: `# System Failover Audit
If the primary database loses quorum, then the cluster enters read-only mode.
In fact, the primary database loses quorum.
Therefore, the cluster enters read-only mode.

# Escalation Policy
If the cluster enters read-only mode, then the failover coordinator promotes the replica.
If the failover coordinator promotes the replica, then client writes resume safely.
Consequently, the failover coordinator promotes the replica.
In conclusion, client writes resume safely.`,

  copi_rules: `Premise 1: If the encryption key is rotated, then the session token expires.
Premise 2: The session token does not expire.
Premise 3: Either the encryption key is rotated or the audit alarm triggers.
Therefore, the audit alarm triggers.`,

  fallacy: `As far as we know, if it rains heavily, then the street gets wet.
We know that the street gets wet.
Therefore, it rains heavily.`
};

// =============================================================================
// Initialization & Drag-and-Drop
// =============================================================================

document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("pf-dropzone");
  const fileInput = document.getElementById("pf-file-input");

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files.length > 0) {
      setSelectedFile(e.target.files[0]);
    }
  });

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      setSelectedFile(e.dataTransfer.files[0]);
    }
  });

  // Persist edits & inputs automatically across page navigation
  const autoSaveIds = [
    "pf-text-input",
    "pf-url-input",
    "pf-extraction-mode",
    "pf-output-premises",
    "pf-output-symbolic",
    "pf-custom-premises",
    "pf-custom-conclusion",
    "sb-inf-lines",
    "sb-inf-goal",
    "sb-rep-formula",
    "sb-rep-rule",
  ];
  autoSaveIds.forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    const evt = el.tagName === "SELECT" ? "change" : "input";
    el.addEventListener(evt, () => {
      if (id === "pf-output-premises") updateSendButtons();
      savePremiseFactoryState();
    });
  });

  // Ctrl+Enter in text input triggers extraction
  document.getElementById("pf-text-input").addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      runAnalysis();
    }
  });

  window.addEventListener("beforeunload", () => savePremiseFactoryState(true));
  window.addEventListener("pagehide", () => savePremiseFactoryState(true));
  window.addEventListener("pageshow", (e) => {
    if (e.persisted) hydratePremiseFactoryState();
  });

  hydratePremiseFactoryState();
  loadReferenceCatalog();
});

let pfSaveTimer = null;

function setSelectedFile(file) {
  selectedFile = file;
  selectedFileInfo = { name: file.name, size: file.size };
  const meta = document.getElementById("pf-file-meta");
  const kb = (file.size / 1024).toFixed(1);
  meta.textContent = `✅ Selected: ${file.name} (${kb} KB)`;
  meta.classList.remove("hidden");
  savePremiseFactoryState(true);
}

function buildPremiseFactorySnapshot() {
  return {
    activeInputTab,
    activeSymbolicView,
    activeWorkspaceTab,
    textInput: document.getElementById("pf-text-input")?.value || "",
    urlInput: document.getElementById("pf-url-input")?.value || "",
    extractionMode: document.getElementById("pf-extraction-mode")?.value || "auto",
    selectedFileInfo,
    outputPremises: document.getElementById("pf-output-premises")?.value || "",
    outputSymbolic: document.getElementById("pf-output-symbolic")?.value || "",
    customPremises: document.getElementById("pf-custom-premises")?.value || "",
    customConclusion: document.getElementById("pf-custom-conclusion")?.value || "",
    sbInfLines: document.getElementById("sb-inf-lines")?.value || "",
    sbInfGoal: document.getElementById("sb-inf-goal")?.value || "",
    sbRepFormula: document.getElementById("sb-rep-formula")?.value || "",
    sbRepRule: document.getElementById("sb-rep-rule")?.value || "",
    lastAnalysis,
    savedAt: Date.now(),
  };
}

function pushPremiseFactoryStateToServer(snapshot) {
  try {
    fetch("/api/ui-state/premise_factory", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(snapshot),
      keepalive: true,
    }).catch(() => {});
  } catch (_) {}
}

function savePremiseFactoryState(immediateServerSync = false) {
  const snapshot = buildPremiseFactorySnapshot();

  let persistedSnapshot = snapshot;
  try {
    localStorage.setItem(PF_STORAGE_KEY, JSON.stringify(snapshot));
  } catch (e) {
    // If payload exceeds localStorage quota (e.g. very large document), save slimmed copy
    try {
      persistedSnapshot = {
        ...snapshot,
        lastAnalysis: lastAnalysis
          ? {
              ...lastAnalysis,
              document: lastAnalysis.document
                ? { ...lastAnalysis.document, full_text: "", blocks: (lastAnalysis.document.blocks || []).slice(0, 20) }
                : null,
            }
          : null,
      };
      localStorage.setItem(PF_STORAGE_KEY, JSON.stringify(persistedSnapshot));
    } catch (_) {
      // Ignore if storage is disabled
    }
  }

  if (immediateServerSync) {
    if (pfSaveTimer) {
      clearTimeout(pfSaveTimer);
      pfSaveTimer = null;
    }
    pushPremiseFactoryStateToServer(persistedSnapshot);
  } else {
    if (pfSaveTimer) clearTimeout(pfSaveTimer);
    pfSaveTimer = setTimeout(() => {
      pushPremiseFactoryStateToServer(persistedSnapshot);
      pfSaveTimer = null;
    }, 250);
  }
}

function applyPremiseFactorySnapshot(saved) {
  if (!saved || typeof saved !== "object") return;

  if (saved.activeInputTab) switchInputTab(saved.activeInputTab, true);
  if (saved.activeWorkspaceTab) switchWorkspaceTab(saved.activeWorkspaceTab, true);
  if (saved.activeSymbolicView) {
    activeSymbolicView = saved.activeSymbolicView;
    document.querySelectorAll("[data-sym-view]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.symView === activeSymbolicView);
    });
  }

  if (typeof saved.textInput === "string") document.getElementById("pf-text-input").value = saved.textInput;
  if (typeof saved.urlInput === "string") document.getElementById("pf-url-input").value = saved.urlInput;
  if (saved.extractionMode) document.getElementById("pf-extraction-mode").value = saved.extractionMode;

  if (saved.selectedFileInfo && saved.selectedFileInfo.name) {
    selectedFileInfo = saved.selectedFileInfo;
    const meta = document.getElementById("pf-file-meta");
    const kb = ((saved.selectedFileInfo.size || 0) / 1024).toFixed(1);
    meta.textContent = `📄 Last analyzed file: ${saved.selectedFileInfo.name} (${kb} KB) — re-select file to re-extract`;
    meta.classList.remove("hidden");
  }

  if (saved.lastAnalysis) {
    lastAnalysis = saved.lastAnalysis;
    renderAnalysisResults(saved.lastAnalysis, true);
  }

  // Restore any manual edits the user made to outputs or sandbox inputs
  if (typeof saved.outputPremises === "string" && saved.outputPremises) {
    document.getElementById("pf-output-premises").value = saved.outputPremises;
  }
  if (typeof saved.outputSymbolic === "string" && saved.outputSymbolic) {
    document.getElementById("pf-output-symbolic").value = saved.outputSymbolic;
  }
  if (typeof saved.customPremises === "string" && saved.customPremises) {
    document.getElementById("pf-custom-premises").value = saved.customPremises;
  }
  if (typeof saved.customConclusion === "string" && saved.customConclusion) {
    document.getElementById("pf-custom-conclusion").value = saved.customConclusion;
  }
  if (typeof saved.sbInfLines === "string" && saved.sbInfLines) {
    document.getElementById("sb-inf-lines").value = saved.sbInfLines;
  }
  if (typeof saved.sbInfGoal === "string") {
    document.getElementById("sb-inf-goal").value = saved.sbInfGoal;
  }
  if (typeof saved.sbRepFormula === "string" && saved.sbRepFormula) {
    document.getElementById("sb-rep-formula").value = saved.sbRepFormula;
  }
  if (typeof saved.sbRepRule === "string") {
    document.getElementById("sb-rep-rule").value = saved.sbRepRule;
  }

  updateSendButtons();
}

async function hydratePremiseFactoryState() {
  let localSaved = null;
  try {
    const raw = localStorage.getItem(PF_STORAGE_KEY);
    if (raw) localSaved = JSON.parse(raw);
  } catch (_) {}

  if (localSaved) {
    applyPremiseFactorySnapshot(localSaved);
  }

  try {
    const resp = await fetch("/api/ui-state/premise_factory", { cache: "no-store" });
    if (resp.ok) {
      const payload = await resp.json();
      const serverSaved = payload && payload.state;
      if (serverSaved && typeof serverSaved === "object") {
        const localTs = (localSaved && localSaved.savedAt) || 0;
        const serverTs = serverSaved.savedAt || 0;
        const localEmpty = !localSaved || (!localSaved.lastAnalysis && !localSaved.textInput && !localSaved.outputPremises);
        if (localEmpty || serverTs > localTs) {
          applyPremiseFactorySnapshot(serverSaved);
          try {
            localStorage.setItem(PF_STORAGE_KEY, JSON.stringify(serverSaved));
          } catch (_) {}
        }
      }
    }
  } catch (_) {}
}

function resetPremiseFactory() {
  if (pfSaveTimer) {
    clearTimeout(pfSaveTimer);
    pfSaveTimer = null;
  }
  try {
    localStorage.removeItem(PF_STORAGE_KEY);
  } catch (e) {
    // Ignore storage errors
  }
  fetch("/api/ui-state/premise_factory", { method: "DELETE", keepalive: true }).catch(() => {});

  selectedFile = null;
  selectedFileInfo = null;
  lastAnalysis = null;
  activeSymbolicView = "combined";

  switchInputTab("text", true);
  switchWorkspaceTab("truthtable", true);
  document.querySelectorAll("[data-sym-view]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.symView === "combined");
  });

  document.getElementById("pf-text-input").value = "";
  document.getElementById("pf-url-input").value = "";
  document.getElementById("pf-file-input").value = "";
  document.getElementById("pf-file-meta").classList.add("hidden");
  document.getElementById("pf-file-meta").textContent = "";
  document.getElementById("pf-extraction-mode").value = "auto";

  document.getElementById("pf-output-premises").value = "";
  document.getElementById("pf-output-symbolic").value = "";
  document.getElementById("pf-arg-count-badge").textContent = "0 Arguments";
  document.getElementById("pf-engine-badge").textContent = "Ready";
  document.getElementById("pf-entity-chips").innerHTML =
    `<span style="font-size: 0.78rem; color: var(--text-dim);">Entity symbol registry will appear after extraction.</span>`;

  document.getElementById("pf-truthtable-container").innerHTML =
    `<p style="color: var(--text-muted); font-size: 0.88rem;">Extract premises above (or load one of the example arguments) to generate Irving Copi-style <strong>2<sup>n</sup></strong> truth tables with highlighted critical (all-premises-true) rows and validity verdicts.</p>`;
  document.getElementById("pf-proofs-container").innerHTML =
    `<p style="color: var(--text-muted); font-size: 0.88rem;">Automated step-by-step Irving Copi derivations (using Part A Rules of Inference &amp; Part B Rules of Replacement) will appear here after extraction.</p>`;
  document.getElementById("pf-layers-container").innerHTML =
    `<p style="color: var(--text-muted); font-size: 0.88rem;">Run an extraction to inspect Layer 1 (Context-Preserving Document Blocks), Layer 2 (Raw-to-Simplified Statement Normalization &amp; Consistent Entity Mapping), and Layer 3 (Multi-Argument Chaining).</p>`;

  document.getElementById("pf-custom-premises").value = "";
  document.getElementById("pf-custom-conclusion").value = "";
  document.getElementById("pf-custom-eval-result").innerHTML = "";
  document.getElementById("sb-inf-lines").value = "(IMP P Q)\n(IMP Q R)\nP";
  document.getElementById("sb-inf-goal").value = "";
  document.getElementById("sb-inf-output").innerHTML = "";
  document.getElementById("sb-rep-formula").value = "(NOT (AND P Q))";
  document.getElementById("sb-rep-rule").value = "";
  document.getElementById("sb-rep-output").innerHTML = "";

  updateSendButtons();
  showBanner("info", "🔄 Premise Factory cleared. Ready for new input.");
}

function switchInputTab(tab, skipSave = false) {
  activeInputTab = tab;
  document.querySelectorAll("[data-input-tab]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.inputTab === tab);
  });
  document.querySelectorAll(".pf-input-pane").forEach((pane) => {
    pane.classList.toggle("active", pane.id === `input-pane-${tab}`);
  });
  if (!skipSave) savePremiseFactoryState();
}

function switchWorkspaceTab(tab, skipSave = false) {
  activeWorkspaceTab = tab;
  document.querySelectorAll("[data-ws-tab]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.wsTab === tab);
  });
  document.querySelectorAll(".pf-workspace-pane").forEach((pane) => {
    pane.classList.toggle("active", pane.id === `ws-pane-${tab}`);
  });
  if (!skipSave) savePremiseFactoryState();
}

function switchSymbolicView(view, skipSave = false) {
  activeSymbolicView = view;
  document.querySelectorAll("[data-sym-view]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.symView === view);
  });
  if (lastAnalysis && lastAnalysis.symbolic_output) {
    document.getElementById("pf-output-symbolic").value =
      lastAnalysis.symbolic_output[view] || lastAnalysis.symbolic_output.combined || "";
  }
  if (!skipSave) savePremiseFactoryState();
}

function loadPreset(key) {
  if (!PRESETS[key]) return;
  switchInputTab("text");
  document.getElementById("pf-text-input").value = PRESETS[key];
  runAnalysis();
}

function showBanner(type, message) {
  const banner = document.getElementById("pf-status-banner");
  banner.className = `pf-status-banner ${type}`;
  banner.innerHTML = message;
  banner.classList.remove("hidden");
}

function hideBanner() {
  document.getElementById("pf-status-banner").classList.add("hidden");
}

function updateSendButtons() {
  const hasPremises = document.getElementById("pf-output-premises").value.trim().length > 0;
  document.getElementById("pf-btn-send-chat").disabled = !hasPremises;
  document.getElementById("pf-btn-send-chat-full").disabled = !hasPremises;
}

// =============================================================================
// Run Multi-Layer Analysis (Text / File / URL)
// =============================================================================

async function runAnalysis() {
  const btn = document.getElementById("pf-btn-analyze");
  const mode = document.getElementById("pf-extraction-mode").value;
  hideBanner();

  btn.disabled = true;
  btn.innerHTML = `<span>⏳</span> Extracting...`;

  try {
    let resp;
    if (activeInputTab === "file") {
      if (!selectedFile) {
        showBanner("error", "Please select or drop a file to analyze.");
        return;
      }
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("extraction_mode", mode);
      formData.append("include_truth_table", "true");
      formData.append("include_proof", "true");

      resp = await fetch("/api/premise-factory/analyze-file", {
        method: "POST",
        body: formData,
      });
    } else if (activeInputTab === "url") {
      const url = document.getElementById("pf-url-input").value.trim();
      if (!url) {
        showBanner("error", "Please enter an http:// or https:// URL to fetch.");
        return;
      }
      resp = await fetch("/api/premise-factory/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url,
          extraction_mode: mode,
          include_truth_table: true,
          include_proof: true,
        }),
      });
    } else {
      const text = document.getElementById("pf-text-input").value.trim();
      if (!text) {
        showBanner("error", "Please enter or paste text in the input box (or click an Example above).");
        return;
      }
      resp = await fetch("/api/premise-factory/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          extraction_mode: mode,
          include_truth_table: true,
          include_proof: true,
        }),
      });
    }

    const data = await resp.json();
    if (!resp.ok || data.status === "error") {
      const warnText = (data.warnings || []).length ? `<br><small>${escapeHtml(data.warnings.join(" | "))}</small>` : "";
      showBanner("error", `❌ ${escapeHtml(data.error || "Extraction failed.")}${warnText}`);
      return;
    }

    lastAnalysis = data;
    renderAnalysisResults(data);
  } catch (err) {
    showBanner("error", `❌ Request failed: ${escapeHtml(err.message)}`);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>⚙️</span> Extract Premises &amp; Symbols`;
  }
}

function renderAnalysisResults(data, skipSave = false) {
  // 1. Output Box 1: Simplified Logical Premises in Text
  document.getElementById("pf-output-premises").value = data.premises_text || "";
  updateSendButtons();

  // 2. Output Box 2: Algebraic / Copi Symbolic & AST
  const symOut = data.symbolic_output || {};
  document.getElementById("pf-output-symbolic").value = symOut[activeSymbolicView] || symOut.combined || "";

  // Badges
  const argCount = (data.arguments || []).length;
  document.getElementById("pf-arg-count-badge").textContent = `${argCount} Argument${argCount === 1 ? "" : "s"}`;
  document.getElementById("pf-engine-badge").textContent = `Engine: ${data.engine || "copi"}`;

  // Warnings or info summary banner
  const warnings = data.warnings || [];
  const docInfo = data.document || {};
  const summaryMsg = `✅ Extracted <strong>${data.layers?.layer1_block_count || 0}</strong> context block(s) via <code>${escapeHtml(docInfo.extractor_used || "text")}</code> → <strong>${data.layers?.layer2_statement_count || 0}</strong> normalized statement(s) → <strong>${argCount}</strong> argument(s) with <strong>${(data.entity_registry || []).length}</strong> consistent document symbol(s).`;
  if (warnings.length > 0) {
    showBanner("warn", `${summaryMsg}<div style="margin-top:4px;font-size:0.78rem;">⚠️ ${escapeHtml(warnings.join(" • "))}</div>`);
  } else {
    showBanner("info", summaryMsg);
  }

  // Entity chips
  renderEntityChips(data.entity_registry || []);

  // Truth Tables tab
  renderTruthTables(data.arguments || [], data.chained_summary);

  // Proofs tab + preload sandbox with first argument
  renderProofs(data.arguments || [], data.chained_summary);
  if (data.arguments && data.arguments.length > 0) {
    const first = data.arguments[0];
    if (first.premises && first.premises.length > 0) {
      document.getElementById("pf-custom-premises").value = first.premises.map((p) => p.ast).join("\n");
      document.getElementById("sb-inf-lines").value = first.premises.map((p) => p.ast).join("\n");
      document.getElementById("sb-rep-formula").value = first.premises[0].ast;
    }
    if (first.conclusion) {
      document.getElementById("pf-custom-conclusion").value = first.conclusion.ast;
      document.getElementById("sb-inf-goal").value = first.conclusion.ast;
    }
  }

  // Multi-Layer Inspector tab
  renderLayersInspector(data);

  if (!skipSave) {
    savePremiseFactoryState(true);
  }
}

function renderEntityChips(registry) {
  const container = document.getElementById("pf-entity-chips");
  if (!registry.length) {
    container.innerHTML = `<span style="font-size: 0.78rem; color: var(--text-dim);">No symbols registered.</span>`;
    return;
  }
  container.innerHTML = registry
    .map(
      (e) => `
      <span class="pf-entity-chip" title="${escapeHtml(e.kind)}: ${escapeHtml(e.meaning)}">
        <span class="pf-entity-sym">${escapeHtml(e.symbol)}</span>
        <span class="pf-entity-kind">${escapeHtml(e.kind)}</span>
        <span style="color: var(--text-muted);">${escapeHtml(e.meaning)}</span>
      </span>`
    )
    .join("");
}

// =============================================================================
// Send Premises to Cognitive Chat (/chat)
// =============================================================================

async function sendToChat(includeSymbols = false) {
  const premisesText = document.getElementById("pf-output-premises").value.trim();
  if (!premisesText) return;

  // Ensure Premise Factory's current state & results are preserved both locally & server-side
  savePremiseFactoryState(true);

  let payloadText = premisesText;
  if (includeSymbols) {
    const symText = document.getElementById("pf-output-symbolic").value.trim();
    if (symText) {
      payloadText =
        `${premisesText}\n\nSymbolic Form (Irving Copi & AST):\n${symText}\n\n` +
        `Evaluate the formal validity of this argument using truth tables and Irving Copi's 19 Rules of Inference and Replacement.`;
    }
  } else {
    payloadText = `${premisesText}\n\nEvaluate whether this argument is VALID or INVALID using Irving Copi's Symbolic Logic.`;
  }

  const handoffObj = {
    text: payloadText,
    modality: "symbolic_logic",
    domain: "logic",
    timestamp: Date.now(),
  };

  try {
    localStorage.setItem("premise_factory_pending_prompt", JSON.stringify(handoffObj));
  } catch (e) {
    // Fallback handled by server handoff & query param
  }

  try {
    await fetch("/api/ui-state/chat_handoff", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(handoffObj),
      keepalive: true,
    });
  } catch (_) {}

  window.location.href = "/chat?from=premise_factory";
}

function copyBox(elementId, btnEl) {
  const val = document.getElementById(elementId).value;
  if (!val) return;
  navigator.clipboard.writeText(val).then(() => {
    const orig = btnEl.innerHTML;
    btnEl.innerHTML = "✅ Copied";
    setTimeout(() => {
      btnEl.innerHTML = orig;
    }, 1500);
  });
}

// =============================================================================
// Render Irving Copi Truth Tables
// =============================================================================

function renderSingleTruthTableHtml(title, tt, subtitleHtml = "") {
  if (!tt) {
    return `<div class="pf-arg-section"><strong>${escapeHtml(title)}</strong><p style="color:var(--text-dim);margin-top:6px;">No conclusion detected for truth-table testing.</p></div>`;
  }
  const badgeClass = tt.verdict === "VALID" ? "valid" : tt.verdict === "INVALID" ? "invalid" : "amber";
  const instNotes = (tt.instantiation_notes || []).length
    ? `<div style="font-size:0.78rem;color:var(--accent-cyan);margin-bottom:6px;">🔎 ${escapeHtml(tt.instantiation_notes.join(" "))}</div>`
    : "";

  let tableHtml = "";
  if (tt.truncated) {
    tableHtml = `<div style="font-size:0.84rem;color:var(--text-muted);padding:10px;background:#0d1424;border-radius:6px;">
      Full table has <strong>2<sup>${tt.variable_count}</sup></strong> rows (display capped at 2<sup>7</sup> = 128 rows). Exact validity was verified via SymPy SAT solver.
    </div>`;
  } else if (tt.rows && tt.rows.length > 0) {
    const varHeaders = (tt.variables || []).map((v) => `<th>${escapeHtml(v)}</th>`).join("");
    const premHeaders = (tt.premises_headers || [])
      .map((p, i) => `<th class="col-prem" title="${escapeHtml((tt.premises_ast || [])[i] || '')}">P${i + 1}: ${escapeHtml(p)}</th>`)
      .join("");
    const concHeader = `<th class="col-conc" title="${escapeHtml(tt.conclusion_ast || '')}">∴ ${escapeHtml(tt.conclusion_header || "")}</th>`;

    const rowsHtml = tt.rows
      .map((r) => {
        const cls = r.is_counterexample ? "row-counterexample" : r.is_critical ? "row-critical" : "";
        const statusCell = r.is_counterexample
          ? `<span style="color:#f87171;font-weight:700;">❌ Counterexample</span>`
          : r.is_critical
          ? `<span style="color:#34d399;font-weight:700;">★ Critical Row (Valid)</span>`
          : `<span style="color:var(--text-dim);">—</span>`;
        const varCells = r.vars
          .map((v) => `<td class="${v ? "tv-true" : "tv-false"}">${v ? "T" : "F"}</td>`)
          .join("");
        const premCells = r.premises
          .map((v) => `<td class="${v ? "tv-true" : "tv-false"}">${v ? "T" : "F"}</td>`)
          .join("");
        const concCell = `<td class="${r.conclusion ? "tv-true" : "tv-false"}">${r.conclusion ? "T" : "F"}</td>`;
        return `<tr class="${cls}"><td style="color:var(--text-dim);">${r.row}</td>${varCells}${premCells}${concCell}<td>${statusCell}</td></tr>`;
      })
      .join("");

    tableHtml = `
      <div class="pf-table-wrap">
        <table class="pf-truth-table">
          <thead>
            <tr>
              <th>#</th>
              ${varHeaders}
              ${premHeaders}
              ${concHeader}
              <th>Row Status</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  }

  return `
    <div class="pf-arg-section">
      <div class="pf-arg-header">
        <div>
          <strong style="color:#fff;font-size:0.96rem;">${escapeHtml(title)}</strong>
          ${subtitleHtml}
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          <span class="pf-badge">${tt.variable_count || 0} vars • ${tt.total_rows > 0 ? tt.total_rows : "2^" + tt.variable_count} rows • ${tt.critical_row_count || 0} critical</span>
          <span class="pf-badge ${badgeClass}">${escapeHtml(tt.verdict || "N/A")}</span>
        </div>
      </div>
      ${instNotes}
      <div style="font-size:0.84rem;color:var(--text-main);margin-bottom:8px;">${escapeHtml(tt.explanation || "")}</div>
      ${tableHtml}
    </div>
  `;
}

function renderTruthTables(args, chainedSummary) {
  const container = document.getElementById("pf-truthtable-container");
  if (!args.length) {
    container.innerHTML = `<p style="color:var(--text-muted);">No arguments extracted yet.</p>`;
    return;
  }

  let html = "";
  if (chainedSummary && chainedSummary.truth_table) {
    const interList = (chainedSummary.intermediate_conclusions || [])
      .map((c) => `<code>${escapeHtml(c.copi)}</code>`)
      .join(" → ");
    html += renderSingleTruthTableHtml(
      "🔗 End-to-End Chained Document Argument (Base Premises → Final Conclusion)",
      chainedSummary.truth_table,
      `<div style="font-size:0.78rem;color:var(--text-muted);margin-top:2px;">Intermediate conclusions: ${interList || "none"} → Final: <code>${escapeHtml(chainedSummary.final_conclusion?.copi || "")}</code></div>`
    );
  }

  for (const arg of args) {
    const chainTag = (arg.chained_from_arguments || []).length
      ? `<span class="pf-badge amber" style="margin-left:8px;">Chains from Arg ${arg.chained_from_arguments.join(", ")}</span>`
      : "";
    const finalTag = arg.is_final_conclusion
      ? `<span class="pf-badge valid" style="margin-left:6px;">FINAL CONCLUSION</span>`
      : "";
    html += renderSingleTruthTableHtml(arg.title, arg.truth_table, `${chainTag}${finalTag}`);
  }

  container.innerHTML = html;
}

// =============================================================================
// Render Automated Copi 19-Rule Proofs & Sandboxes
// =============================================================================

function renderSingleProofHtml(title, proof) {
  if (!proof) return "";
  const badge = proof.proved
    ? `<span class="pf-badge valid">✅ PROVED</span>`
    : `<span class="pf-badge amber">⚠️ NO DIRECT PROOF</span>`;

  const rows = (proof.steps || [])
    .map(
      (s) => `
      <tr>
        <td style="color:var(--text-dim);width:48px;">${s.line}.</td>
        <td style="color:#fff;font-weight:600;">${escapeHtml(s.copi)}</td>
        <td style="color:#93c5fd;">${escapeHtml(s.ast)}</td>
        <td style="color:var(--accent-cyan);">${escapeHtml(s.justification || s.rule)}</td>
      </tr>`
    )
    .join("");

  return `
    <div class="pf-arg-section">
      <div class="pf-arg-header">
        <strong style="color:#fff;">${escapeHtml(title)} — Formal Copi Proof</strong>
        ${badge}
      </div>
      <div style="font-size:0.82rem;color:var(--text-muted);margin-bottom:6px;">${escapeHtml(proof.message || "")}</div>
      <div class="pf-table-wrap">
        <table class="pf-proof-table">
          <thead>
            <tr>
              <th>Line</th>
              <th>Copi Symbolic Form</th>
              <th>AST Node Format</th>
              <th>Rule / Justification</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>
  `;
}

function renderProofs(args, chainedSummary) {
  const container = document.getElementById("pf-proofs-container");
  let html = "";
  if (chainedSummary && chainedSummary.proof) {
    html += renderSingleProofHtml("🔗 End-to-End Chained Document Argument", chainedSummary.proof);
  }
  for (const arg of args) {
    if (arg.proof) {
      html += renderSingleProofHtml(arg.title, arg.proof);
    }
  }
  container.innerHTML = html || `<p style="color:var(--text-muted);">No formal proof generated yet.</p>`;
}

async function evaluateCustomSymbolic() {
  const premLines = document
    .getElementById("pf-custom-premises")
    .value.split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  const conc = document.getElementById("pf-custom-conclusion").value.trim();
  const out = document.getElementById("pf-custom-eval-result");
  out.innerHTML = `<span style="color:var(--text-muted);">Evaluating...</span>`;

  try {
    const resp = await fetch("/api/premise-factory/evaluate-symbolic", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ premises: premLines, conclusion: conc }),
    });
    const data = await resp.json();
    if (!resp.ok || data.status === "error") {
      out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(data.error)}</div>`;
      return;
    }
    out.innerHTML =
      renderSingleTruthTableHtml("Custom Symbolic Argument", data.truth_table) +
      renderSingleProofHtml("Custom Symbolic Argument", data.proof);
  } catch (err) {
    out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(err.message)}</div>`;
  }
}

async function runInferenceSandbox() {
  const lines = document
    .getElementById("sb-inf-lines")
    .value.split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  const goal = document.getElementById("sb-inf-goal").value.trim();
  const out = document.getElementById("sb-inf-output");
  out.innerHTML = `<span style="color:var(--text-muted);font-size:0.82rem;">Running forward-chaining rules...</span>`;

  try {
    const resp = await fetch("/api/premise-factory/apply-rule", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: "inference", lines, goal }),
    });
    const data = await resp.json();
    if (!resp.ok || data.status === "error") {
      out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(data.error)}</div>`;
      return;
    }
    if (!data.results.length) {
      out.innerHTML = `<div style="font-size:0.82rem;color:var(--text-dim);">No new top-level lines emitted from the current proof state.</div>`;
      return;
    }
    out.innerHTML = data.results
      .map(
        (r) => `
        <div class="pf-layer-item">
          <div class="pf-layer-meta">
            <span>Rule: <strong>${escapeHtml(r.rule)}</strong> (Lines ${r.citations.join(", ")})</span>
            <span>ASCII: ${escapeHtml(r.ascii)}</span>
          </div>
          <div style="font-family:var(--font-mono);color:#fff;">
            ${escapeHtml(r.copi)} &nbsp; <span style="color:#93c5fd;">| AST: ${escapeHtml(r.ast)}</span>
          </div>
        </div>`
      )
      .join("");
  } catch (err) {
    out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(err.message)}</div>`;
  }
}

async function runReplacementSandbox() {
  const formula = document.getElementById("sb-rep-formula").value.trim();
  const rule_code = document.getElementById("sb-rep-rule").value || null;
  const out = document.getElementById("sb-rep-output");
  out.innerHTML = `<span style="color:var(--text-muted);font-size:0.82rem;">Applying bidirectional AST rewrites...</span>`;

  try {
    const resp = await fetch("/api/premise-factory/apply-rule", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: "replacement", formula, rule_code }),
    });
    const data = await resp.json();
    if (!resp.ok || data.status === "error") {
      out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(data.error)}</div>`;
      return;
    }
    if (!data.results.length) {
      out.innerHTML = `<div style="font-size:0.82rem;color:var(--text-dim);">No matching sub-tree rewrites for this formula/rule.</div>`;
      return;
    }
    out.innerHTML = data.results
      .map(
        (r) => `
        <div class="pf-layer-item">
          <div class="pf-layer-meta">
            <span>Replacement Rule: <strong>${escapeHtml(r.rule)}</strong></span>
            <span>ASCII: ${escapeHtml(r.ascii)}</span>
          </div>
          <div style="font-family:var(--font-mono);color:#fff;">
            ${escapeHtml(r.copi)} &nbsp; <span style="color:#93c5fd;">| AST: ${escapeHtml(r.ast)}</span>
          </div>
        </div>`
      )
      .join("");
  } catch (err) {
    out.innerHTML = `<div class="pf-status-banner error">❌ ${escapeHtml(err.message)}</div>`;
  }
}

// =============================================================================
// Render Multi-Layer Pipeline Inspector
// =============================================================================

function renderLayersInspector(data) {
  const container = document.getElementById("pf-layers-container");
  const blocks = data.document?.blocks || [];
  const stmts = data.layers?.layer2_statements || [];
  const args = data.arguments || [];

  const blocksHtml = blocks
    .map(
      (b) => `
      <div class="pf-layer-item">
        <div class="pf-layer-meta">
          <span>Block #${b.index} • Section: ${escapeHtml(b.section)} • Kind: ${escapeHtml(b.kind)}</span>
          <span>${b.page ? "Page " + b.page : ""}</span>
        </div>
        <div style="color:var(--text-main);white-space:pre-wrap;">${escapeHtml(b.text)}</div>
      </div>`
    )
    .join("");

  const stmtsHtml = stmts
    .map(
      (s) => `
      <div class="pf-layer-item ${s.role === "conclusion" ? "conclusion" : ""}">
        <div class="pf-layer-meta">
          <span>Statement #${s.id} • Role: <strong>${escapeHtml(s.role.toUpperCase())}</strong></span>
          <span>Stripped: ${escapeHtml((s.stripped_markers || []).join(", ") || "none")}</span>
        </div>
        <div style="font-size:0.8rem;color:var(--text-dim);margin-bottom:4px;">Raw: "${escapeHtml(s.raw_text)}"</div>
        <div style="color:#fff;font-weight:600;">Simplified: ${escapeHtml(s.simplified_text)}</div>
        <div style="font-family:var(--font-mono);font-size:0.8rem;color:#93c5fd;margin-top:4px;">
          Copi: ${escapeHtml(s.copi)} &nbsp;|&nbsp; AST: ${escapeHtml(s.ast)}
        </div>
      </div>`
    )
    .join("");

  const chainHtml = args
    .map(
      (a) => `
      <div class="pf-layer-item ${a.is_final_conclusion ? "conclusion" : ""}">
        <div class="pf-layer-meta">
          <span><strong>${escapeHtml(a.title)}</strong></span>
          <span>${a.chained_from_arguments?.length ? "Depends on Arg " + a.chained_from_arguments.join(", ") : "Independent Base Argument"}</span>
        </div>
        <div style="font-family:var(--font-mono);font-size:0.8rem;color:var(--text-main);">
          Premises: ${a.premises.map((p) => escapeHtml(p.copi)).join(" , ") || "—"}
          &nbsp; ∴ &nbsp;
          <strong style="color:#c084fc;">${a.conclusion ? escapeHtml(a.conclusion.copi) : "—"}</strong>
        </div>
      </div>`
    )
    .join("");

  container.innerHTML = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
      <div>
        <h3 style="font-size:0.88rem;color:var(--accent-cyan);margin-bottom:8px;">Layer 1: Context-Preserving Document Blocks (${blocks.length})</h3>
        ${blocksHtml || "<p style='color:var(--text-dim);'>None</p>"}
        <h3 style="font-size:0.88rem;color:var(--accent-purple);margin:14px 0 8px;">Layer 3: Argument Graph &amp; Chained Conclusions (${args.length})</h3>
        ${chainHtml || "<p style='color:var(--text-dim);'>None</p>"}
      </div>
      <div>
        <h3 style="font-size:0.88rem;color:var(--accent-green);margin-bottom:8px;">Layer 2: Statement Simplification &amp; Entity Symbol Binding (${stmts.length})</h3>
        ${stmtsHtml || "<p style='color:var(--text-dim);'>None</p>"}
      </div>
    </div>
  `;
}

// =============================================================================
// Load Irving Copi Symbol & 19-Rule Reference Catalog
// =============================================================================

async function loadReferenceCatalog() {
  const container = document.getElementById("pf-reference-container");
  try {
    const resp = await fetch("/api/premise-factory/rules");
    const data = await resp.json();

    const symRows = (data.symbols || [])
      .map(
        (s) => `
        <tr>
          <td style="font-family:var(--font-mono);font-weight:700;color:var(--accent-cyan);font-size:0.95rem;">${escapeHtml(s.copi)}</td>
          <td>${escapeHtml(s.meaning)}</td>
          <td><span class="pf-code-inline">${escapeHtml(s.ascii)}</span></td>
          <td><span class="pf-code-inline">${escapeHtml(s.ast)}</span></td>
        </tr>`
      )
      .join("");

    const infRows = (data.rules_of_inference || [])
      .map(
        (r) => `
        <tr>
          <td style="font-weight:700;color:#fff;">${r.num}. ${escapeHtml(r.name)} (${escapeHtml(r.code)})</td>
          <td style="font-family:var(--font-mono);color:var(--accent-cyan);">${escapeHtml(r.copi)}</td>
          <td><span class="pf-code-inline">${escapeHtml(r.match)}</span></td>
          <td><span class="pf-code-inline">${escapeHtml(r.emit)}</span></td>
        </tr>`
      )
      .join("");

    const repRows = (data.rules_of_replacement || [])
      .map(
        (r) => `
        <tr>
          <td style="font-weight:700;color:#fff;">${r.num}. ${escapeHtml(r.name)} (${escapeHtml(r.code)})</td>
          <td style="font-family:var(--font-mono);color:var(--accent-cyan);">${escapeHtml(r.copi)}</td>
          <td><span class="pf-code-inline">${escapeHtml(r.ast)}</span></td>
        </tr>`
      )
      .join("");

    container.innerHTML = `
      <div class="pf-arg-section">
        <div class="pf-arg-header">
          <strong style="color:#fff;">Irving Copi Symbol Table &amp; AST Node Format</strong>
        </div>
        <div class="pf-table-wrap">
          <table class="pf-rule-table">
            <thead><tr><th>Copi Symbol</th><th>Logical Meaning</th><th>Normalized ASCII Token</th><th>AST Node Format</th></tr></thead>
            <tbody>${symRows}</tbody>
          </table>
        </div>
      </div>

      <div class="pf-arg-section">
        <div class="pf-arg-header">
          <strong style="color:#fff;">Part A: Rules of Inference (Forward-Chaining Top-Level State Transitions)</strong>
        </div>
        <div class="pf-table-wrap">
          <table class="pf-rule-table">
            <thead><tr><th>Rule</th><th>Copi Form</th><th>AST Match</th><th>Emit</th></tr></thead>
            <tbody>${infRows}</tbody>
          </table>
        </div>
      </div>

      <div class="pf-arg-section">
        <div class="pf-arg-header">
          <strong style="color:#fff;">Part B: Rules of Replacement (Bidirectional Context-Free AST Sub-Tree Rewrites)</strong>
        </div>
        <div class="pf-table-wrap">
          <table class="pf-rule-table">
            <thead><tr><th>Rule</th><th>Copi Equivalence</th><th>AST Bidirectional Rewrite (LHS &lt;-&gt; RHS)</th></tr></thead>
            <tbody>${repRows}</tbody>
          </table>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<p style="color:var(--accent-red);">Failed to load Copi reference: ${escapeHtml(err.message)}</p>`;
  }
}

function escapeHtml(text) {
  if (text === null || text === undefined) return "";
  const div = document.createElement("div");
  div.textContent = String(text);
  return div.innerHTML;
}
