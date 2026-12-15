// web/dashboard.js - Live Mission Control Client
const API_BASE = "/api";
let pollIntervalId = null;
let autoScroll = true;
let previousTraceIds = new Set();
let currentRunningState = false;

document.addEventListener("DOMContentLoaded", () => {
  initUI();
  fetchInitialData();
  startPolling(1500);
});

function initUI() {
  // Start / Stop / Step / Reset Buttons
  document.getElementById("btn-start").addEventListener("click", () => {
    fetch(`${API_BASE}/loop/start`, { method: "POST" })
      .then(res => res.json())
      .then(data => updateLoopState(true));
  });

  document.getElementById("btn-stop").addEventListener("click", () => {
    fetch(`${API_BASE}/loop/stop`, { method: "POST" })
      .then(res => res.json())
      .then(data => updateLoopState(false));
  });

  document.getElementById("btn-step").addEventListener("click", () => {
    fetch(`${API_BASE}/loop/step`, { method: "POST" })
      .then(res => res.json())
      .then(() => fetchStatus());
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    if (confirm("Reset current reasoning cycle and start fresh with Teacher?")) {
      fetch(`${API_BASE}/loop/reset`, { method: "POST" })
        .then(res => res.json())
        .then(() => fetchStatus());
    }
  });

  document.getElementById("btn-reset-metrics").addEventListener("click", () => {
    if (confirm("Are you sure you want to reset all performance metrics and attempts to a clean baseline (0%)?\n\nThis will clear dev history so new runs show true baseline accuracy.\n(A backup of your dev attempts will be archived automatically in the database)")) {
      fetch(`${API_BASE}/metrics/reset`, { method: "POST" })
        .then(res => res.json())
        .then(data => {
          fetchStatus();
        })
        .catch(err => {
          console.error("Error resetting metrics:", err);
          alert("Error resetting metrics. Check server console.");
        });
    }
  });

  // Tweak Modal
  const modal = document.getElementById("tweak-modal");
  document.getElementById("btn-tweak").addEventListener("click", () => {
    modal.classList.remove("hidden");
  });
  document.getElementById("btn-close-modal").addEventListener("click", () => {
    modal.classList.add("hidden");
  });

  // Interval slider live label
  const intervalSlider = document.getElementById("param-interval");
  const intervalLabel = document.getElementById("val-interval");
  intervalSlider.addEventListener("input", (e) => {
    intervalLabel.innerText = `${parseFloat(e.target.value).toFixed(1)}s`;
  });

  // Save Tweaks
  document.getElementById("btn-save-params").addEventListener("click", () => {
    const activeDomains = Array.from(document.querySelectorAll("#domains-checkboxes input:checked")).map(cb => cb.value);
    const payload = {
      interval: parseFloat(intervalSlider.value),
      solver_mode: document.getElementById("param-solver-mode").value,
      max_retries: parseInt(document.getElementById("param-retries").value),
      min_complexity: parseInt(document.getElementById("param-min-cx").value),
      max_complexity: parseInt(document.getElementById("param-max-cx").value),
      distillation_threshold: parseInt(document.getElementById("param-threshold").value),
      active_domains: activeDomains
    };

    fetch(`${API_BASE}/params`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    })
      .then(res => res.json())
      .then(data => {
        modal.classList.add("hidden");
        fetchStatus();
      });
  });

  // Autoscroll toggle
  const scrollToggle = document.getElementById("autoscroll-toggle");
  scrollToggle.addEventListener("change", (e) => {
    autoScroll = e.target.checked;
  });

  // Clear log
  document.getElementById("btn-clear-logs").addEventListener("click", () => {
    document.getElementById("agent-dialogue-stream").innerHTML = "";
    previousTraceIds.clear();
  });

  // Initialize LLM Selection & Setup Controls
  initLLMControls();

  // Initialize Model Export Modal Controls
  initExportControls();
}

function initLLMControls() {
  const llmModal = document.getElementById("llm-modal");
  const btnLlm = document.getElementById("btn-llm");
  const btnCloseLlm = document.getElementById("btn-close-llm-modal");
  const providerSelect = document.getElementById("llm-provider-select");
  const tempSlider = document.getElementById("llm-temperature");
  const tempVal = document.getElementById("val-temperature");
  const btnFetchOllama = document.getElementById("btn-fetch-ollama");
  const ollamaSelect = document.getElementById("ollama-model-select");
  const ollamaCustom = document.getElementById("ollama-custom-model");
  const btnSaveLlm = document.getElementById("btn-save-llm-config");

  if (btnLlm) {
    btnLlm.addEventListener("click", () => {
      fetchLlmConfig();
      llmModal.classList.remove("hidden");
    });
  }

  if (btnCloseLlm) {
    btnCloseLlm.addEventListener("click", () => {
      llmModal.classList.add("hidden");
    });
  }

  if (providerSelect) {
    providerSelect.addEventListener("change", (e) => {
      switchProviderPanel(e.target.value);
    });
  }

  if (tempSlider) {
    tempSlider.addEventListener("input", (e) => {
      tempVal.innerText = parseFloat(e.target.value).toFixed(2);
    });
  }

  if (ollamaSelect) {
    ollamaSelect.addEventListener("change", (e) => {
      if (e.target.value === "__custom__") {
        ollamaCustom.classList.remove("hidden");
      } else {
        ollamaCustom.classList.add("hidden");
      }
    });
  }

  if (btnFetchOllama) {
    btnFetchOllama.addEventListener("click", () => {
      const host = document.getElementById("ollama-host").value.trim();
      fetchOllamaModels(host);
    });
  }

  if (btnSaveLlm) {
    btnSaveLlm.addEventListener("click", saveLlmConfig);
  }

  const trainingProviderSelect = document.getElementById("training-provider-select");
  if (trainingProviderSelect) {
    trainingProviderSelect.addEventListener("change", (e) => {
      const defaults = {
        ollama: "deepseek-r1:14b",
        openai: "gpt-4o",
        anthropic: "claude-3-7-sonnet-20250219",
        custom: "deepseek-reasoner",
        simulated: "simulated-sat"
      };
      const input = document.getElementById("training-model-input");
      if (input && defaults[e.target.value]) {
        input.value = defaults[e.target.value];
      }
    });
  }
}

function switchProviderPanel(provider) {
  document.getElementById("section-ollama").classList.add("hidden");
  document.getElementById("section-openai").classList.add("hidden");
  const anthropicSec = document.getElementById("section-anthropic");
  if (anthropicSec) anthropicSec.classList.add("hidden");
  document.getElementById("section-custom").classList.add("hidden");

  if (provider === "ollama") {
    document.getElementById("section-ollama").classList.remove("hidden");
  } else if (provider === "openai") {
    document.getElementById("section-openai").classList.remove("hidden");
  } else if (provider === "anthropic" && anthropicSec) {
    anthropicSec.classList.remove("hidden");
  } else if (provider === "custom") {
    document.getElementById("section-custom").classList.remove("hidden");
  }
}

function fetchLlmConfig() {
  fetch(`${API_BASE}/llm/config`)
    .then(res => res.json())
    .then(cfg => {
      const provider = cfg.provider || "ollama";
      const providerSelect = document.getElementById("llm-provider-select");
      if (providerSelect) providerSelect.value = provider;
      switchProviderPanel(provider);

      if (cfg.ollama_base_url) {
        document.getElementById("ollama-host").value = cfg.ollama_base_url;
      }
      if (cfg.model && provider === "ollama") {
        const sel = document.getElementById("ollama-model-select");
        let exists = false;
        for (let opt of sel.options) {
          if (opt.value === cfg.model) {
            exists = true;
            sel.value = cfg.model;
            break;
          }
        }
        if (!exists) {
          sel.value = "__custom__";
          const cust = document.getElementById("ollama-custom-model");
          cust.value = cfg.model;
          cust.classList.remove("hidden");
        }
      }
      if (cfg.model && provider === "openai") {
        const osel = document.getElementById("openai-model-select");
        if (osel) osel.value = cfg.model;
      }
      if (cfg.model && provider === "anthropic") {
        const asel = document.getElementById("anthropic-model-select");
        if (asel) asel.value = cfg.model;
      }
      if (cfg.openai_api_key_masked) {
        const okey = document.getElementById("openai-api-key");
        if (okey && !okey.value) okey.placeholder = `Saved: ${cfg.openai_api_key_masked}`;
      }
      if (cfg.anthropic_api_key_masked) {
        const akey = document.getElementById("anthropic-api-key");
        if (akey && !akey.value) akey.placeholder = `Saved: ${cfg.anthropic_api_key_masked}`;
      }
      if (cfg.custom_api_key_masked) {
        const ckey = document.getElementById("custom-api-key");
        if (ckey && !ckey.value) ckey.placeholder = `Saved: ${cfg.custom_api_key_masked}`;
      }
      if (cfg.custom_base_url) {
        document.getElementById("custom-base-url").value = cfg.custom_base_url;
      }
      if (cfg.custom_model) {
        document.getElementById("custom-model-name").value = cfg.custom_model;
      }
      if (cfg.temperature !== undefined) {
        document.getElementById("llm-temperature").value = cfg.temperature;
        document.getElementById("val-temperature").innerText = cfg.temperature;
      }

      // Training AI LLM fields
      const tProv = document.getElementById("training-provider-select");
      const tMod = document.getElementById("training-model-input");
      const tProf = document.getElementById("training-profile-select");
      const tQMode = document.getElementById("training-question-mode");
      const tHint = document.getElementById("training-fallback-hint");

      if (tProv && cfg.training_provider) tProv.value = cfg.training_provider;
      if (tMod && cfg.training_model) tMod.value = cfg.training_model;
      if (tProf && cfg.training_profile) tProf.value = cfg.training_profile;
      if (tQMode && cfg.training_question_mode) tQMode.value = cfg.training_question_mode;

      if (tHint && cfg.resolved && cfg.resolved.training) {
        const tr = cfg.resolved.training;
        if (tr.fell_back_to_default) {
          tHint.innerHTML = `<span style="color: var(--accent-amber);">⚠️ ${tr.fallback_reason}</span>`;
        } else {
          tHint.innerHTML = `✅ Active Training AI: <code>${tr.provider}:${tr.model}</code> (defaults to Ollama <code>deepseek-r1:14b</code> if cloud credentials are missing).`;
        }
      }
    })
    .catch(err => console.error("Failed to load LLM config:", err));
}

function fetchOllamaModels(host) {
  const badge = document.getElementById("ollama-status-badge");
  badge.className = "connection-status-pill";
  badge.classList.remove("hidden");
  badge.innerText = `Connecting to ${host}...`;

  fetch(`${API_BASE}/llm/ollama/models?base_url=${encodeURIComponent(host)}`)
    .then(res => res.json())
    .then(data => {
      if (data.connected && data.models && data.models.length > 0) {
        badge.className = "connection-status-pill success";
        badge.innerText = `Connected! Found ${data.count} models on ${data.url}`;
        const select = document.getElementById("ollama-model-select");
        select.innerHTML = data.models.map(m => `<option value="${m}">${m}</option>`).join("") +
          `<option value="__custom__">Custom / Enter Tag manually...</option>`;
      } else if (data.connected) {
        badge.className = "connection-status-pill success";
        badge.innerText = `Connected to ${data.url}, but no models currently pulled. Run 'ollama pull <model>'.`;
      } else {
        badge.className = "connection-status-pill error";
        badge.innerText = `Connection Failed: ${data.error || 'Server unreachable'}`;
      }
    })
    .catch(err => {
      badge.className = "connection-status-pill error";
      badge.innerText = `Fetch Error: ${err.message}`;
    });
}

function saveLlmConfig() {
  const provider = document.getElementById("llm-provider-select").value;
  let model = "";

  if (provider === "ollama") {
    const sel = document.getElementById("ollama-model-select").value;
    model = (sel === "__custom__") ? document.getElementById("ollama-custom-model").value.trim() : sel;
  } else if (provider === "openai") {
    model = document.getElementById("openai-model-select").value;
  } else if (provider === "anthropic") {
    model = document.getElementById("anthropic-model-select").value;
  } else if (provider === "custom") {
    model = document.getElementById("custom-model-name").value.trim();
  } else {
    model = "simulated-sat";
  }

  const payload = {
    provider: provider,
    model: model,
    training_provider: document.getElementById("training-provider-select").value,
    training_model: document.getElementById("training-model-input").value.trim() || "deepseek-r1:14b",
    training_profile: document.getElementById("training-profile-select").value,
    training_question_mode: document.getElementById("training-question-mode").value,
    ollama_base_url: document.getElementById("ollama-host").value.trim(),
    temperature: parseFloat(document.getElementById("llm-temperature").value),
    persist: document.getElementById("llm-persist-env").checked
  };

  const openAiKey = document.getElementById("openai-api-key").value.trim();
  if (openAiKey) payload.openai_api_key = openAiKey;

  const anthropicKey = document.getElementById("anthropic-api-key").value.trim();
  if (anthropicKey) payload.anthropic_api_key = anthropicKey;

  const customUrl = document.getElementById("custom-base-url").value.trim();
  if (customUrl) payload.custom_base_url = customUrl;

  const customKey = document.getElementById("custom-api-key").value.trim();
  if (customKey) payload.custom_api_key = customKey;

  fetch(`${API_BASE}/llm/config`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(data => {
      document.getElementById("llm-modal").classList.add("hidden");
      fetchStatus();
    })
    .catch(err => alert(`Failed to save LLM config: ${err.message}`));
}

function startPolling(ms = 1500) {
  if (pollIntervalId) clearInterval(pollIntervalId);
  pollIntervalId = setInterval(() => {
    fetchStatus();
    fetchTraces();
    fetchPerformance();
  }, ms);
}

function fetchInitialData() {
  fetchStatus();
  fetchTraces();
  fetchPerformance();
}

function fetchStatus() {
  fetch(`${API_BASE}/status`)
    .then(res => res.json())
    .then(data => renderStatus(data))
    .catch(err => console.error("Status fetch failed:", err));
}

function fetchTraces() {
  fetch(`${API_BASE}/traces?limit=40`)
    .then(res => res.json())
    .then(traces => renderTraces(traces))
    .catch(err => console.error("Trace fetch failed:", err));
}

function fetchPerformance() {
  fetch(`${API_BASE}/performance`)
    .then(res => res.json())
    .then(perf => renderPerformance(perf))
    .catch(err => console.error("Performance fetch failed:", err));
}

function updateLoopState(isRunning) {
  currentRunningState = isRunning;
  const pill = document.getElementById("loop-status-pill");
  const text = document.getElementById("loop-status-text");

  if (isRunning) {
    pill.className = "loop-status-pill running";
    text.innerText = "RUNNING";
  } else {
    pill.className = "loop-status-pill paused";
    text.innerText = "PAUSED";
  }
}

function renderStatus(data) {
  // Update running badge
  updateLoopState(data.loop.is_running);

  // Update LLM badge in Header (shows effective Student & Training AI)
  if (data.llm) {
    const resStudent = (data.llm.resolved && data.llm.resolved.student) || { provider: data.llm.provider || "ollama", model: data.llm.model || "deepseek-r1:14b" };
    const resTrain = (data.llm.resolved && data.llm.resolved.training) || resStudent;
    const fmt = (r) => {
      if (r.provider === "ollama") return `🦙 ${r.model}`;
      if (r.provider === "openai") return `⚡ ${r.model}`;
      if (r.provider === "anthropic") return `🟠 ${r.model}`;
      if (r.provider === "custom") return `🌐 ${r.model}`;
      return "🧪 Simulated";
    };
    const sameModel = resStudent.provider === resTrain.provider && resStudent.model === resTrain.model;
    const label = sameModel ? fmt(resStudent) : `S: ${fmt(resStudent)} | T: ${fmt(resTrain)}`;
    const headerLabel = document.getElementById("header-llm-label");
    if (headerLabel) headerLabel.innerText = label;
  }

  // Update Active Agent Node in Pipeline
  const activeAgent = data.system_state ? data.system_state.next_agent : null;
  document.querySelectorAll(".agent-node").forEach(node => node.classList.remove("active"));
  if (activeAgent) {
    const nodeEl = document.getElementById(`node-${activeAgent}`);
    if (nodeEl) nodeEl.classList.add("active");
  }

  // Update Model Evolution Card
  const modelGen = data.model_generation || {};
  document.getElementById("gen-pill").innerText = modelGen.active || "Mind-Gen-0";

  const scorecard = data.scorecard || {};
  document.getElementById("stat-verified-traces").innerText = scorecard.verified_traces || 0;
  document.getElementById("stat-evolved-exemplars").innerText = scorecard.evolved_exemplars || 0;

  const threshold = data.loop.params ? data.loop.params.distillation_threshold : 3;
  document.getElementById("stat-threshold").innerText = `${threshold} traces`;

  const progressPercent = Math.min(100, ((scorecard.verified_traces % threshold) / threshold) * 100);
  document.getElementById("evolution-progress-bar").style.width = `${progressPercent}%`;

  // Generation History
  const historyList = document.getElementById("generation-history-list");
  if (modelGen.history && modelGen.history.length > 0) {
    historyList.innerHTML = modelGen.history
      .slice(-3)
      .reverse()
      .map(h => `<div>• <b>${h.generation}</b>: ${h.distilled_samples} traces (${h.status})</div>`)
      .join("");
  }

  // Scorecard
  document.getElementById("score-accuracy").innerText = `${scorecard.accuracy || 0}%`;
  document.getElementById("score-total-attempts").innerText = scorecard.total_attempts || 0;
  document.getElementById("score-successful").innerText = scorecard.successful_attempts || 0;

  // Active Problem Inspector
  renderActiveTask(data.current_task, data.system_state);
}

function renderActiveTask(task, state) {
  const badge = document.getElementById("task-badge");
  const container = document.getElementById("inspector-content");

  if (!task) {
    badge.innerText = "IDLE";
    badge.className = "badge";
    container.innerHTML = `<div class="empty-state">No task currently active. Next Agent: <b>${state.next_agent || 'teacher_agent'}</b></div>`;
    return;
  }

  badge.innerText = `${task.reasoning_type.toUpperCase()} :: ${task.domain.toUpperCase()}`;
  badge.className = "badge running";

  let inputData = task.input;
  if (typeof inputData === "string") {
    try { inputData = JSON.parse(inputData); } catch (e) {}
  }

  let premisesHtml = "";
  if (inputData && inputData.premises) {
    const symList = inputData.premises_symbolic || [];
    premisesHtml = inputData.premises.map((p, i) => {
      const sym = symList[i] ? `[${symList[i]}] ` : "";
      return `<div><b>Premise ${i+1}:</b> ${sym}${p}</div>`;
    }).join("");
  } else {
    premisesHtml = `<div>${JSON.stringify(inputData)}</div>`;
  }

  let conclusionHtml = "";
  if (inputData && inputData.conclusion) {
    const symConc = inputData.conclusion_symbolic ? `[${inputData.conclusion_symbolic}] ` : "";
    conclusionHtml = `<div><b>Candidate Conclusion:</b> ${symConc}${inputData.conclusion}</div>`;
  }

  let studentOutputHtml = task.student_output ? `<div class="code-box">Proposed Verdict: ${task.student_output}\nReasoning:\n${task.student_reasoning || 'No steps'}</div>` : `<div style="color: #64748b;">(Pending student attempt...)</div>`;

  container.innerHTML = `
    <div class="inspector-grid">
      <div class="inspector-section">
        <h4>Task Definition (${task.reasoning_subtype || 'formal_rule'}) | Complexity: ${task.complexity_score || 1}</h4>
        <div class="code-box">
          ${premisesHtml}
          ${conclusionHtml}
        </div>
        <div style="font-size: 0.75rem; color: #94a3b8;">
          Expected Ground Truth: <b style="color: #10b981;">${task.expected_output}</b> | Retries: ${task.retry_count || 0}
        </div>
      </div>
      <div class="inspector-section">
        <h4>Student Derivation & Ground Truth Check</h4>
        ${studentOutputHtml}
      </div>
    </div>
  `;
}

function renderTraces(traces) {
  const container = document.getElementById("agent-dialogue-stream");

  traces.forEach(trace => {
    if (previousTraceIds.has(trace.id)) return;
    previousTraceIds.add(trace.id);

    const time = new Date(trace.created_at).toLocaleTimeString();
    const bubble = document.createElement("div");
    bubble.className = `dialogue-bubble agent-${trace.agent_name}`;
    bubble.innerHTML = `
      <div class="bubble-meta">
        <div>
          <span class="bubble-agent">${getAgentIcon(trace.agent_name)} ${formatAgentName(trace.agent_name)}</span>
          <span class="bubble-phase">[${trace.phase}]</span>
        </div>
        <span class="bubble-time">${time}</span>
      </div>
      <div class="bubble-content">${escapeHtml(trace.message)}</div>
    `;

    container.appendChild(bubble);
  });

  if (autoScroll) {
    container.scrollTop = container.scrollHeight;
  }
}

function renderPerformance(perf) {
  // Reasoning Types breakdown
  const typeContainer = document.getElementById("breakdown-by-type");
  if (perf.by_reasoning_type && perf.by_reasoning_type.length > 0) {
    typeContainer.innerHTML = perf.by_reasoning_type.map(item => `
      <div class="perf-bar-row">
        <span class="perf-label" title="${item.reasoning_type}">${item.reasoning_type}</span>
        <div class="perf-bar-bg">
          <div class="perf-bar-fill" style="width: ${item.accuracy}%"></div>
        </div>
        <span class="perf-val">${item.accuracy}%</span>
      </div>
    `).join("");
  } else {
    typeContainer.innerHTML = "<div style='color: #64748b; font-size: 0.75rem;'>No attempts recorded yet.</div>";
  }

  // Domain breakdown
  const domainContainer = document.getElementById("breakdown-by-domain");
  if (perf.by_domain && perf.by_domain.length > 0) {
    domainContainer.innerHTML = perf.by_domain.map(item => `
      <div class="perf-bar-row">
        <span class="perf-label" title="${item.domain}">${item.domain}</span>
        <div class="perf-bar-bg">
          <div class="perf-bar-fill" style="width: ${item.accuracy}%"></div>
        </div>
        <span class="perf-val">${item.accuracy}%</span>
      </div>
    `).join("");
  } else {
    domainContainer.innerHTML = "<div style='color: #64748b; font-size: 0.75rem;'>No attempts recorded yet.</div>";
  }

  // Active Tools
  const toolsContainer = document.getElementById("tools-list");
  if (perf.tools && perf.tools.length > 0) {
    toolsContainer.innerHTML = perf.tools.map(tool => `
      <div class="tool-chip">
        <div>
          <b>${tool.name}</b>
          <div style="font-size: 0.7rem; color: #64748b;">${tool.description}</div>
        </div>
        <span class="tool-status-dot" style="background-color: ${tool.active ? '#10b981' : '#ef4444'}"></span>
      </div>
    `).join("");
  }
}

function getAgentIcon(name) {
  const map = {
    teacher_agent: "🧑‍🏫",
    student_agent: "👨‍🎓",
    tester_agent: "🧪",
    reflective_agent: "🪞",
    planner_agent: "🧭",
    principal_agent: "🏛️"
  };
  return map[name] || "🤖";
}

function formatAgentName(name) {
  return name.replace("_agent", "").toUpperCase();
}

function escapeHtml(text) {
  if (!text) return "";
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// =============================================================================
// Model Export Modal (Ollama / Hugging Face / GGUF)
// =============================================================================

let exportPollTimer = null;
let exportEnvInfo = null;

function initExportControls() {
  const modal = document.getElementById("export-modal");
  const btnHeader = document.getElementById("btn-export-model");
  const btnCard = document.getElementById("btn-export-model-card");
  const btnClose = document.getElementById("btn-close-export-modal");
  const btnRefresh = document.getElementById("btn-refresh-export-info");
  const btnRun = document.getElementById("btn-run-export");
  const modeSelect = document.getElementById("export-mode-select");
  const profileSelect = document.getElementById("export-profile-select");
  const detectedSelect = document.getElementById("export-adapter-detected");

  const openModal = () => {
    if (!modal) return;
    modal.classList.remove("hidden");
    fetchExportInfo();
  };

  if (btnHeader) btnHeader.addEventListener("click", openModal);
  if (btnCard) btnCard.addEventListener("click", openModal);
  if (btnClose) {
    btnClose.addEventListener("click", () => {
      modal.classList.add("hidden");
    });
  }
  if (btnRefresh) btnRefresh.addEventListener("click", fetchExportInfo);
  if (btnRun) btnRun.addEventListener("click", startModelExport);

  if (modeSelect) {
    modeSelect.addEventListener("change", updateExportModeUI);
  }
  if (profileSelect) {
    profileSelect.addEventListener("change", () => {
      const prof = profileSelect.value;
      const adapterInput = document.getElementById("export-adapter-path");
      if (adapterInput) {
        adapterInput.value = `./evolution/checkpoints/${prof}/final_adapter`;
      }
      if (exportEnvInfo) {
        const nameInput = document.getElementById("export-name-input");
        if (nameInput) {
          nameInput.value = `mind-reasoner-gen-${exportEnvInfo.generation_number || 0}-${prof}`;
        }
      }
    });
  }
  if (detectedSelect) {
    detectedSelect.addEventListener("change", () => {
      if (detectedSelect.value) {
        document.getElementById("export-adapter-path").value = detectedSelect.value;
      }
    });
  }
  updateExportModeUI();
}

function updateExportModeUI() {
  const mode = document.getElementById("export-mode-select")?.value || "bundle";
  const ggufPanel = document.getElementById("export-gguf-panel");
  const hint = document.getElementById("export-mode-hint");
  if (ggufPanel) {
    ggufPanel.classList.toggle("hidden", mode !== "full_gguf");
  }
  if (hint) {
    if (mode === "bundle") {
      hint.innerHTML =
        "Creates a ready-to-push folder in <code>evolution/exports/</code> with aligned <code>Modelfile</code>, Hugging Face Model Card (<code>README.md</code>), LoRA adapter (if present), and push scripts. Works immediately without GPU or llama.cpp.";
    } else if (mode === "merge_only") {
      hint.innerHTML =
        "Merges your trained PEFT LoRA adapter into the Hugging Face base model (<code>merge_and_unload()</code>) and saves standalone safetensors weights + HF/Ollama bundle. Requires <code>torch</code>, <code>transformers</code>, <code>peft</code>, and a trained checkpoint.";
    } else {
      hint.innerHTML =
        "Full end-to-end pipeline: merges LoRA → converts to F16 GGUF via <code>llama.cpp</code> → quantizes (e.g. <code>Q4_K_M</code>) → writes standalone <code>FROM ./model.gguf</code> Modelfile &amp; Hugging Face Model Card.";
    }
  }
}

function fetchExportInfo() {
  const strip = document.getElementById("export-readiness-strip");
  if (strip) strip.innerHTML = `<span class="export-pill">⏳ Inspecting environment...</span>`;

  fetch(`${API_BASE}/evolution/export/info`, { cache: "no-store" })
    .then(res => res.json())
    .then(info => {
      exportEnvInfo = info;
      renderExportReadiness(info);

      const d = info.defaults || {};
      const nameInput = document.getElementById("export-name-input");
      if (nameInput && !nameInput.value) nameInput.value = d.export_name || "mind-reasoner-export";
      const profSel = document.getElementById("export-profile-select");
      if (profSel && d.profile) profSel.value = d.profile;
      const adapterInput = document.getElementById("export-adapter-path");
      if (adapterInput && !adapterInput.value) adapterInput.value = d.adapter_path || "";
      const hfBase = document.getElementById("export-base-hf");
      if (hfBase && d.base_model_hf) hfBase.value = d.base_model_hf;
      const olBase = document.getElementById("export-base-ollama");
      if (olBase && d.base_model_ollama) olBase.value = d.base_model_ollama;
      const olTag = document.getElementById("export-ollama-tag");
      if (olTag && !olTag.value && d.ollama_tag) olTag.value = d.ollama_tag;
      const tempIn = document.getElementById("export-temp");
      if (tempIn && d.temperature !== undefined) tempIn.value = d.temperature;

      // Populate detected adapters dropdown if any checkpoints exist
      const detSel = document.getElementById("export-adapter-detected");
      if (detSel) {
        const adapters = info.adapters || [];
        if (adapters.length > 0) {
          detSel.innerHTML =
            `<option value="">Detected checkpoints (${adapters.length})...</option>` +
            adapters
              .map(a => `<option value="${escapeHtml(a.path)}">${escapeHtml(a.profile)} (${a.size_mb} MB)</option>`)
              .join("");
          detSel.classList.remove("hidden");
        } else {
          detSel.classList.add("hidden");
        }
      }

      renderExportHistory(info.existing_exports || []);
    })
    .catch(err => {
      if (strip) strip.innerHTML = `<span class="export-pill warn">⚠️ Failed to inspect export environment: ${escapeHtml(err.message)}</span>`;
    });
}

function renderExportReadiness(info) {
  const strip = document.getElementById("export-readiness-strip");
  if (!strip) return;
  const t = info.tools || {};
  const pills = [
    `<span class="export-pill ok">🧬 ${escapeHtml(info.generation || "Mind-Gen-0")} (${info.cot_dataset_samples || 0} CoT traces)</span>`,
    info.has_trained_adapter
      ? `<span class="export-pill ok">✅ LoRA Checkpoint Ready (${(info.adapters || []).length})</span>`
      : `<span class="export-pill warn">⚠️ No LoRA Trained Yet (Bundle Mode Ready)</span>`,
    t.torch && t.peft
      ? `<span class="export-pill ok">✅ PyTorch/PEFT${t.cuda_available ? " (" + escapeHtml(t.gpu_name) + ")" : " (CPU)"}</span>`
      : `<span class="export-pill warn">⚠️ PyTorch/PEFT Not Installed</span>`,
    t.convert_hf_to_gguf && t.llama_quantize
      ? `<span class="export-pill ok">✅ llama.cpp GGUF Tools</span>`
      : `<span class="export-pill warn">⚠️ llama.cpp Not Found</span>`,
    t.ollama_cli
      ? `<span class="export-pill ok">✅ Ollama CLI</span>`
      : `<span class="export-pill warn">⚠️ Ollama CLI Not on PATH</span>`,
    t.has_hf_token
      ? `<span class="export-pill ok">✅ HF Token Configured</span>`
      : `<span class="export-pill">🔑 HF Token Optional</span>`,
  ];
  strip.innerHTML = pills.join("");
}

function renderExportHistory(exportsList) {
  const box = document.getElementById("export-history-box");
  const list = document.getElementById("export-history-list");
  if (!box || !list) return;
  if (!exportsList || exportsList.length === 0) {
    box.classList.add("hidden");
    return;
  }
  box.classList.remove("hidden");
  list.innerHTML = exportsList
    .map(ex => {
      const tags = [ex.mode];
      if (ex.quantization) tags.push(ex.quantization);
      if (ex.has_adapter) tags.push("LoRA");
      if (ex.gguf_files && ex.gguf_files.length) tags.push("GGUF");
      return `
        <div class="export-history-item">
          <div>
            <strong style="color:#fff;">${escapeHtml(ex.name)}</strong>
            <span style="color:var(--text-dim);margin-left:6px;">${escapeHtml(ex.path)}</span>
          </div>
          <span style="color:var(--accent-cyan);">${escapeHtml(tags.join(" • "))}</span>
        </div>
      `;
    })
    .join("");
}

function startModelExport() {
  const btnRun = document.getElementById("btn-run-export");
  const progBox = document.getElementById("export-progress-box");
  const cmdBox = document.getElementById("export-commands-box");

  const payload = {
    export_mode: document.getElementById("export-mode-select").value,
    profile: document.getElementById("export-profile-select").value,
    export_name: document.getElementById("export-name-input").value.trim(),
    adapter_path: document.getElementById("export-adapter-path").value.trim(),
    base_model_hf: document.getElementById("export-base-hf").value.trim(),
    base_model_ollama: document.getElementById("export-base-ollama").value.trim(),
    quantization: document.getElementById("export-quant-select").value,
    llama_cpp_dir: document.getElementById("export-llama-cpp-dir").value.trim(),
    keep_f16_gguf: document.getElementById("export-keep-f16").checked,
    temperature: parseFloat(document.getElementById("export-temp").value) || 0.2,
    num_ctx: parseInt(document.getElementById("export-num-ctx").value) || 8192,
    license_id: document.getElementById("export-license").value.trim() || "agpl-3.0",
    ollama_tag: document.getElementById("export-ollama-tag").value.trim() || "mind-reasoner:latest",
    hf_repo_id: document.getElementById("export-hf-repo").value.trim(),
    fix_modelfile_adapter: document.getElementById("export-fix-modelfile").checked,
    include_adapter: document.getElementById("export-include-adapter").checked,
    include_dataset: document.getElementById("export-include-dataset").checked,
    run_ollama_create: document.getElementById("export-ollama-create").checked,
    push_to_ollama: document.getElementById("export-ollama-push").checked,
    push_to_hf: document.getElementById("export-push-hf").checked,
    hf_private: document.getElementById("export-hf-private").checked,
  };

  btnRun.disabled = true;
  btnRun.innerText = "⏳ Exporting...";
  if (progBox) progBox.classList.remove("hidden");
  if (cmdBox) {
    cmdBox.classList.add("hidden");
    cmdBox.innerHTML = "";
  }
  document.getElementById("export-stage-label").innerText = "Starting export job...";
  document.getElementById("export-pct-label").innerText = "5%";
  document.getElementById("export-progress-bar").style.width = "5%";
  document.getElementById("export-log-console").textContent = "Queued export job...\n";

  fetch(`${API_BASE}/evolution/export/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  })
    .then(res => res.json())
    .then(data => {
      if (data.status === "error" || !data.job_id) {
        btnRun.disabled = false;
        btnRun.innerText = "📦 Start Export";
        document.getElementById("export-stage-label").innerText = "❌ Failed to start export";
        document.getElementById("export-log-console").textContent = data.error || "Unknown error";
        return;
      }
      pollExportJob(data.job_id);
    })
    .catch(err => {
      btnRun.disabled = false;
      btnRun.innerText = "📦 Start Export";
      document.getElementById("export-stage-label").innerText = "❌ Request error";
      document.getElementById("export-log-console").textContent = err.message;
    });
}

function pollExportJob(jobId) {
  if (exportPollTimer) clearInterval(exportPollTimer);
  const btnRun = document.getElementById("btn-run-export");

  const checkOnce = () => {
    fetch(`${API_BASE}/evolution/export/status/${jobId}`, { cache: "no-store" })
      .then(res => res.json())
      .then(job => {
        const pct = job.progress || 0;
        document.getElementById("export-pct-label").innerText = `${pct}%`;
        document.getElementById("export-progress-bar").style.width = `${pct}%`;

        const logEl = document.getElementById("export-log-console");
        if (Array.isArray(job.logs)) {
          logEl.textContent = job.logs.join("\n");
          logEl.scrollTop = logEl.scrollHeight;
        }

        if (job.status === "completed") {
          clearInterval(exportPollTimer);
          exportPollTimer = null;
          btnRun.disabled = false;
          btnRun.innerText = "📦 Start Export";
          const res = job.result || {};
          document.getElementById("export-stage-label").innerText = `✅ Export Complete: ${res.bundle_dir || ""}`;
          renderExportCommands(res);
          if (job.existing_exports) renderExportHistory(job.existing_exports);
        } else if (job.status === "failed") {
          clearInterval(exportPollTimer);
          exportPollTimer = null;
          btnRun.disabled = false;
          btnRun.innerText = "📦 Start Export";
          document.getElementById("export-stage-label").innerText = `❌ Export Failed: ${job.error || "See logs"}`;
        } else {
          document.getElementById("export-stage-label").innerText = `⏳ Running (${job.stage || "working"})...`;
        }
      })
      .catch(() => {});
  };

  checkOnce();
  exportPollTimer = setInterval(checkOnce, 800);
}

function renderExportCommands(res) {
  const cmdBox = document.getElementById("export-commands-box");
  if (!cmdBox || !res || !res.commands) return;
  const cmds = res.commands;
  const rows = [
    { label: "Create in Ollama", cmd: cmds.ollama_create },
    { label: "Push to Ollama", cmd: cmds.ollama_push },
    { label: "Upload to Hugging Face", cmd: cmds.hf_upload },
  ];
  if (res.manifest && res.manifest.gguf_file) {
    rows.push({ label: "Run via HF in Ollama", cmd: cmds.ollama_run_hf });
  }

  cmdBox.innerHTML =
    `<div style="font-size:0.76rem;color:var(--accent-green);font-weight:700;margin-bottom:6px;">Ready-to-Run Publish Commands (${escapeHtml(res.bundle_dir || "")}):</div>` +
    rows
      .map(
        (r, i) => `
        <div class="export-cmd-row">
          <span style="font-size:0.72rem;color:var(--text-muted);min-width:135px;">${escapeHtml(r.label)}:</span>
          <code class="export-cmd-code" id="exp-cmd-${i}">${escapeHtml(r.cmd)}</code>
          <button class="btn-xs" onclick="copyExportCmd('exp-cmd-${i}', this)">📋 Copy</button>
        </div>`
      )
      .join("");
  cmdBox.classList.remove("hidden");
}

function copyExportCmd(id, btn) {
  const el = document.getElementById(id);
  if (!el) return;
  navigator.clipboard.writeText(el.textContent).then(() => {
    const orig = btn.innerText;
    btn.innerText = "✅";
    setTimeout(() => {
      btn.innerText = orig;
    }, 1200);
  });
}
