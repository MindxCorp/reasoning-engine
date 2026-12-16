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
    const targetInput = document.getElementById("loop-target-input");
    const targetVal = targetInput ? Math.max(0, parseInt(targetInput.value, 10) || 0) : 0;
    fetch(`${API_BASE}/loop/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_interactions: targetVal })
    })
      .then(res => res.json())
      .then(data => {
        updateLoopState(true, data.completed_interactions, data.target_interactions);
        fetchStatus();
      });
  });

  // Keep toolbar Target Cycles input synced when changed directly while paused/running
  const loopTargetInput = document.getElementById("loop-target-input");
  if (loopTargetInput) {
    loopTargetInput.addEventListener("change", () => {
      const targetVal = Math.max(0, parseInt(loopTargetInput.value, 10) || 0);
      loopTargetInput.value = targetVal;
      const modalTarget = document.getElementById("param-target-interactions");
      if (modalTarget) modalTarget.value = targetVal;
      fetch(`${API_BASE}/params`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ target_interactions: targetVal })
      }).then(() => fetchStatus());
    });
  }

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
      target_interactions: Math.max(0, parseInt(document.getElementById("param-target-interactions")?.value || "0", 10) || 0),
      active_domains: activeDomains
    };

    const toolbarTarget = document.getElementById("loop-target-input");
    if (toolbarTarget) toolbarTarget.value = payload.target_interactions;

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

  // Initialize Full Data & LoRA Wipe Modal Controls
  initPurgeControls();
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

function updateLoopState(isRunning, completedInteractions = 0, targetInteractions = 0) {
  currentRunningState = isRunning;
  const pill = document.getElementById("loop-status-pill");
  const text = document.getElementById("loop-status-text");
  const suffix = targetInteractions > 0
    ? ` (${completedInteractions}/${targetInteractions})`
    : (completedInteractions > 0 ? ` (${completedInteractions})` : "");

  if (isRunning) {
    pill.className = "loop-status-pill running";
    text.innerText = `RUNNING${suffix}`;
  } else {
    pill.className = "loop-status-pill paused";
    const doneTag = (targetInteractions > 0 && completedInteractions >= targetInteractions) ? " ✓" : "";
    text.innerText = `PAUSED${suffix}${doneTag}`;
  }
}

function renderStatus(data) {
  // Update running badge & target cycles progress
  const completedCycles = data.loop.completed_interactions || 0;
  const targetCycles = data.loop.target_interactions || 0;
  updateLoopState(data.loop.is_running, completedCycles, targetCycles);

  const toolbarTarget = document.getElementById("loop-target-input");
  if (toolbarTarget && document.activeElement !== toolbarTarget) {
    toolbarTarget.value = targetCycles;
  }
  const modalTarget = document.getElementById("param-target-interactions");
  if (modalTarget && document.activeElement !== modalTarget) {
    modalTarget.value = targetCycles;
  }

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
let setupPollTimer = null;
let activeSetupJobId = null;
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
    reconnectActiveSetupJob();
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

  // Conditional credential & tag pre-flight listeners (quiet until checked)
  const preflightTriggers = [
    ["export-ollama-push", "change"],
    ["export-ollama-create", "change"],
    ["export-push-hf", "change"],
    ["export-hf-private", "change"],
    ["export-ollama-tag", "input"],
    ["export-hf-repo", "input"],
    ["export-hf-token", "input"],
  ];
  preflightTriggers.forEach(([id, evt]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener(evt, () => updatePublishPreflightUI(true));
  });

  const btnSaveHf = document.getElementById("btn-save-hf-token");
  if (btnSaveHf) btnSaveHf.addEventListener("click", saveExportHfToken);

  const btnVerifyCreds = document.getElementById("btn-verify-export-creds");
  if (btnVerifyCreds) btnVerifyCreds.addEventListener("click", verifyExportCredentials);

  // Quick Setup & LoRA Training Shortcut buttons
  const btnSetupMl = document.getElementById("btn-setup-ml");
  if (btnSetupMl) btnSetupMl.addEventListener("click", () => startEvolutionSetup("install_ml"));

  const btnSetupLlama = document.getElementById("btn-setup-llama");
  if (btnSetupLlama) btnSetupLlama.addEventListener("click", () => startEvolutionSetup("install_llama_cpp"));

  const btnSetupTrain = document.getElementById("btn-setup-train-lora");
  if (btnSetupTrain) btnSetupTrain.addEventListener("click", () => startEvolutionSetup("train_lora"));

  const btnCancelSetup = document.getElementById("btn-cancel-setup");
  if (btnCancelSetup) btnCancelSetup.addEventListener("click", cancelEvolutionSetup);

  ["export-lora-max-samples", "export-lora-epochs", "export-lora-save-steps"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("input", updateLoraEstimateHint);
  });

  updateExportModeUI();
  updatePublishPreflightUI(true);
  updateLoraEstimateHint();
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
      renderSetupShortcuts(info);
      updateLoraEstimateHint();
      syncHfTokenPlaceholder(info);
      updatePublishPreflightUI(false);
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
    t.training_stack_ready
      ? `<span class="export-pill ok">✅ PyTorch/PEFT/TRL${t.cuda_available ? " (" + escapeHtml(t.gpu_name) + ")" : " (CPU)"}</span>`
      : `<span class="export-pill warn">⚠️ PyTorch/PEFT Stack Incomplete</span>`,
    t.gguf_tools_ready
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

function renderSetupShortcuts(info) {
  const bar = document.getElementById("export-setup-bar");
  const btnMl = document.getElementById("btn-setup-ml");
  const btnLlama = document.getElementById("btn-setup-llama");
  const btnTrain = document.getElementById("btn-setup-train-lora");
  const cudaLabel = document.getElementById("export-cuda-label");
  if (!bar || !info) return;

  const t = info.tools || {};
  const needsMl = !t.training_stack_ready || !t.gguf;
  const needsCuda = !t.cuda_available;
  const needsLlama = !t.gguf_tools_ready;
  const hasSamples = (info.cot_dataset_samples || 0) > 0;
  const showBar = needsMl || needsCuda || needsLlama || !info.has_trained_adapter || hasSamples;

  bar.classList.toggle("hidden", !showBar);

  if (btnMl) {
    btnMl.classList.toggle("hidden", !(needsMl || needsCuda));
    btnMl.innerText = !t.training_stack_ready
      ? "⬇️ Install ML / PEFT Packages"
      : "⬆️ Upgrade PyTorch CUDA / ML Stack";
  }
  if (cudaLabel) {
    cudaLabel.classList.toggle("hidden", !(needsMl || needsCuda));
  }
  if (btnLlama) {
    btnLlama.classList.toggle("hidden", !needsLlama);
  }
  if (btnTrain) {
    const canTrain = Boolean(t.training_stack_ready && hasSamples);
    btnTrain.disabled = !canTrain || Boolean(activeSetupJobId);
    btnTrain.innerText = info.has_trained_adapter ? "🏋️ Retrain LoRA Adapter" : "🏋️ Train LoRA Adapter";
    btnTrain.title = !hasSamples
      ? "Run cognitive cycles first to populate datasets/fine_tune_cot.jsonl"
      : !t.training_stack_ready
      ? "Install ML / PEFT packages first before training LoRA"
      : "Launch QLoRA fine-tuning (evolution/train_lora.py) for the selected profile";
  }
}

function updateLoraEstimateHint() {
  const hint = document.getElementById("export-lora-eta-hint");
  if (!hint) return;
  const totalAvailable = (exportEnvInfo && exportEnvInfo.cot_dataset_samples) || 4000;
  const maxRaw = parseInt(document.getElementById("export-lora-max-samples")?.value || "4000", 10);
  const epochs = Math.max(0.1, parseFloat(document.getElementById("export-lora-epochs")?.value || "1"));
  const saveSteps = Math.max(10, parseInt(document.getElementById("export-lora-save-steps")?.value || "100", 10));
  const usedSamples = maxRaw > 0 ? Math.min(maxRaw, totalAvailable || maxRaw) : totalAvailable;
  const estSteps = Math.max(1, Math.ceil((usedSamples * epochs) / 8));
  const estMins = Math.max(1, Math.round((estSteps * 7.5) / 60));
  const timeStr = estMins >= 120 ? `${(estMins / 60).toFixed(1)} hrs` : `${estMins} min`;
  hint.innerText = `Est: ~${estSteps.toLocaleString()} steps • ~${timeStr} (24GB GPU) • save/${saveSteps} steps`;
}

function reconnectActiveSetupJob() {
  fetch(`${API_BASE}/evolution/setup/status`, { cache: "no-store" })
    .then(res => res.json())
    .then(job => {
      if (job && (job.status === "running" || job.status === "stopping") && job.job_id) {
        activeSetupJobId = job.job_id;
        setSetupButtonsDisabled(true);
        const prog = document.getElementById("export-setup-progress");
        const cancelBtn = document.getElementById("btn-cancel-setup");
        if (prog) prog.classList.remove("hidden");
        if (cancelBtn) cancelBtn.classList.remove("hidden");
        pollSetupJob(job.job_id);
      }
    })
    .catch(() => {});
}

function setSetupButtonsDisabled(disabled) {
  ["btn-setup-ml", "btn-setup-llama", "btn-setup-train-lora"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.disabled = disabled;
  });
}

function startEvolutionSetup(action) {
  const prog = document.getElementById("export-setup-progress");
  const stageEl = document.getElementById("export-setup-stage");
  const pctEl = document.getElementById("export-setup-pct");
  const fillEl = document.getElementById("export-setup-bar-fill");
  const logEl = document.getElementById("export-setup-log");
  const cancelBtn = document.getElementById("btn-cancel-setup");

  const payload = { action };
  if (action === "install_ml") {
    payload.install_cuda_torch = Boolean(document.getElementById("export-install-cuda")?.checked);
    payload.cuda_index = "cu124";
  } else if (action === "train_lora") {
    payload.profile = document.getElementById("export-profile-select")?.value || "reasoning";
    payload.base_model_hf = (document.getElementById("export-base-hf")?.value || "").trim();
    payload.use_4bit = true;
    payload.max_samples = Math.max(0, parseInt(document.getElementById("export-lora-max-samples")?.value || "4000", 10) || 0);
    payload.epochs = Math.max(0.1, parseFloat(document.getElementById("export-lora-epochs")?.value || "1") || 1);
    payload.save_steps = Math.max(10, parseInt(document.getElementById("export-lora-save-steps")?.value || "100", 10) || 100);
    payload.dedup = Boolean(document.getElementById("export-lora-dedup")?.checked);
  }

  setSetupButtonsDisabled(true);
  if (prog) prog.classList.remove("hidden");
  if (cancelBtn) {
    cancelBtn.classList.remove("hidden");
    cancelBtn.innerText = action === "train_lora" ? "💾 Save & Stop" : "⏹️ Cancel";
  }
  if (stageEl) stageEl.innerText = `⏳ Starting ${action}...`;
  if (pctEl) pctEl.innerText = "2%";
  if (fillEl) fillEl.style.width = "2%";
  if (logEl) logEl.textContent = `Queued ${action}...\n`;

  fetch(`${API_BASE}/evolution/setup/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  })
    .then(res => res.json())
    .then(data => {
      if (data.status === "error" || !data.job_id) {
        setSetupButtonsDisabled(false);
        if (cancelBtn) cancelBtn.classList.add("hidden");
        if (stageEl) stageEl.innerText = `❌ Failed: ${data.error || "Unknown error"}`;
        return;
      }
      activeSetupJobId = data.job_id;
      pollSetupJob(data.job_id);
    })
    .catch(err => {
      setSetupButtonsDisabled(false);
      if (cancelBtn) cancelBtn.classList.add("hidden");
      if (stageEl) stageEl.innerText = `❌ Request error: ${err.message}`;
    });
}

function pollSetupJob(jobId) {
  if (setupPollTimer) clearInterval(setupPollTimer);
  const stageEl = document.getElementById("export-setup-stage");
  const pctEl = document.getElementById("export-setup-pct");
  const fillEl = document.getElementById("export-setup-bar-fill");
  const logEl = document.getElementById("export-setup-log");
  const cancelBtn = document.getElementById("btn-cancel-setup");

  const tick = () => {
    fetch(`${API_BASE}/evolution/setup/status/${jobId}`, { cache: "no-store" })
      .then(res => res.json())
      .then(job => {
        const pct = job.progress || 0;
        if (pctEl) pctEl.innerText = `${pct}%`;
        if (fillEl) fillEl.style.width = `${pct}%`;
        if (logEl && Array.isArray(job.logs)) {
          logEl.textContent = job.logs.join("\n");
          logEl.scrollTop = logEl.scrollHeight;
        }

        if (job.status === "completed" || job.status === "failed" || job.status === "cancelled") {
          clearInterval(setupPollTimer);
          setupPollTimer = null;
          activeSetupJobId = null;
          setSetupButtonsDisabled(false);
          if (cancelBtn) cancelBtn.classList.add("hidden");

          if (job.status === "completed") {
            if (stageEl) stageEl.innerText = `✅ Completed (${job.action})`;
          } else if (job.status === "cancelled") {
            if (stageEl) stageEl.innerText = `⏹️ Stopped (${job.action})`;
          } else {
            if (stageEl) stageEl.innerText = `❌ Failed: ${job.error || "See logs"}`;
          }

          // Refresh readiness pills & detected checkpoints automatically
          fetchExportInfo();
        } else if (job.status === "stopping") {
          if (stageEl) stageEl.innerText = `💾 Finishing current step & saving final_adapter...`;
          if (cancelBtn) cancelBtn.innerText = "⏹️ Force Kill";
        } else {
          if (stageEl) {
            stageEl.innerText =
              job.action === "train_lora"
                ? `🏋️ ${job.stage || "Training..."}`
                : `⏳ Running ${job.action} (${job.stage || "working"})...`;
          }
          if (cancelBtn) {
            cancelBtn.innerText = job.action === "train_lora" ? "💾 Save & Stop" : "⏹️ Cancel";
          }
        }
      })
      .catch(() => {});
  };

  tick();
  setupPollTimer = setInterval(tick, 1000);
}

function cancelEvolutionSetup() {
  if (!activeSetupJobId) return;
  fetch(`${API_BASE}/evolution/setup/cancel/${activeSetupJobId}`, { method: "POST" }).catch(() => {});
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

function syncHfTokenPlaceholder(info) {
  const tokInput = document.getElementById("export-hf-token");
  const tokStatus = document.getElementById("export-hf-token-status");
  const t = (info && info.tools) || {};
  if (tokInput) {
    if (t.has_hf_token && t.hf_token_masked) {
      tokInput.placeholder = `Saved (${t.hf_token_source}): ${t.hf_token_masked} — leave blank to keep`;
    } else {
      tokInput.placeholder = "hf_... (Write permission required for upload)";
    }
  }
  if (tokStatus) {
    if (t.has_hf_token) {
      tokStatus.innerHTML = `✅ Token detected via <code>${escapeHtml(t.hf_token_source || "env")}</code> (<code>${escapeHtml(t.hf_token_masked || "***")}</code>).`;
    } else {
      tokStatus.innerHTML = `Paste a Hugging Face <strong>Write</strong> token and click <strong>Save to .env</strong> (stored only in local gitignored <code>.env</code>).`;
    }
  }
}

function updatePublishPreflightUI(clearVerifyBox = false) {
  const pushOllama = document.getElementById("export-ollama-push")?.checked || false;
  const createOllama = document.getElementById("export-ollama-create")?.checked || false;
  const pushHf = document.getElementById("export-push-hf")?.checked || false;
  const hfPrivate = document.getElementById("export-hf-private")?.checked || false;

  const panel = document.getElementById("export-cred-panel");
  const hfSec = document.getElementById("export-hf-cred-section");
  const olSec = document.getElementById("export-ollama-cred-section");
  const verifyBox = document.getElementById("export-verify-result");

  if (!panel) return;

  const showHf = pushHf || hfPrivate;
  const showOllama = pushOllama;

  // Stay completely hidden until one of the publishing checkboxes is checked
  if (!showHf && !showOllama) {
    panel.classList.add("hidden");
    if (verifyBox) {
      verifyBox.classList.add("hidden");
      verifyBox.innerHTML = "";
    }
    return;
  }

  panel.classList.remove("hidden");
  if (clearVerifyBox && verifyBox) {
    verifyBox.classList.add("hidden");
    verifyBox.innerHTML = "";
  }

  const t = (exportEnvInfo && exportEnvInfo.tools) || {};

  // --- Hugging Face live pre-flight checks ---
  if (hfSec) {
    hfSec.classList.toggle("hidden", !showHf);
    if (showHf) {
      const hfItems = [];
      const inlineToken = (document.getElementById("export-hf-token")?.value || "").trim();
      const hasToken = Boolean(inlineToken || t.has_hf_token);
      const repoId = (document.getElementById("export-hf-repo")?.value || "").trim();
      const repoValid = /^[A-Za-z0-9][A-Za-z0-9._-]*\/[A-Za-z0-9][A-Za-z0-9._-]*$/.test(repoId);

      if (hfPrivate && !pushHf) {
        hfItems.push({
          level: "info",
          text: "ℹ️ 'Create as Private' sets PRIVATE=True in push_to_hub.py. Check 'Upload bundle to Hugging Face Hub' to upload automatically.",
        });
      }
      if (pushHf) {
        if (hasToken) {
          hfItems.push({
            level: "ok",
            text: inlineToken
              ? "✅ Inline Hugging Face token entered (will be saved to .env)."
              : `✅ HF token found (${t.hf_token_source || ".env"}: ${t.hf_token_masked || "***"}) — click Verify Credentials to test Write access.`,
          });
        } else {
          hfItems.push({
            level: "error",
            text: "❌ Missing HF_API_TOKEN in .env (and no HF CLI cache). Paste a Hugging Face Write token above and save it.",
          });
        }

        if (!repoId) {
          hfItems.push({
            level: "warn",
            text: "⚠️ Target Hugging Face Repo ID is empty (expected 'username-or-org/repo-name').",
          });
        } else if (!repoValid) {
          hfItems.push({
            level: "error",
            text: `❌ Invalid Hugging Face Repo ID '${repoId}' (expected 'username-or-org/repo-name').`,
          });
        } else {
          hfItems.push({
            level: "ok",
            text: `✅ Hugging Face Repo ID format valid: ${repoId}`,
          });
        }

        if (t.huggingface_hub === false) {
          hfItems.push({
            level: "error",
            text: "❌ `huggingface_hub` is not installed (`pip install huggingface_hub`).",
          });
        }
      }

      const hfChecksEl = document.getElementById("export-hf-checks");
      if (hfChecksEl) {
        hfChecksEl.innerHTML = hfItems
          .map(it => `<div class="export-check-item ${it.level}">${escapeHtml(it.text)}</div>`)
          .join("");
      }
    }
  }

  // --- Ollama Registry live pre-flight checks ---
  if (olSec) {
    olSec.classList.toggle("hidden", !showOllama);
    if (showOllama) {
      const olItems = [];
      const tag = (document.getElementById("export-ollama-tag")?.value || "").trim();
      const hasNamespace = tag.includes("/") && !tag.includes(" ") && tag.split("/")[0].length > 0 && tag.split("/")[1].length > 0;

      if (t.ollama_cli === false) {
        olItems.push({ level: "error", text: "❌ `ollama` CLI not found on PATH." });
      } else {
        olItems.push({ level: "ok", text: "✅ `ollama` CLI available (uses ~/.ollama/id_ed25519 keypair, no .env API key needed)." });
      }

      if (t.ollama_key_exists === false) {
        olItems.push({
          level: "warn",
          text: `⚠️ Local Ollama Ed25519 keypair not found (${t.ollama_pub_key_path || "~/.ollama/id_ed25519.pub"}). Run 'ollama signin' first.`,
        });
      } else if (t.ollama_key_exists) {
        olItems.push({
          level: "ok",
          text: `✅ Local Ollama Ed25519 keypair found — ensure id_ed25519.pub is registered on ollama.com/settings/keys.`,
        });
      }

      if (!hasNamespace) {
        olItems.push({
          level: "warn",
          text: `⚠️ Ollama Registry push requires a namespaced tag: '<ollama-username>/<model>:<tag>' (current: '${tag || "empty"}').`,
        });
      } else {
        olItems.push({
          level: "ok",
          text: `✅ Namespaced Ollama tag format valid: ${tag}`,
        });
      }

      if (!createOllama) {
        olItems.push({
          level: "info",
          text: "ℹ️ Tip: Check 'Run ollama create locally' too unless this tag already exists in your local Ollama store.",
        });
      }

      const olChecksEl = document.getElementById("export-ollama-checks");
      if (olChecksEl) {
        olChecksEl.innerHTML = olItems
          .map(it => `<div class="export-check-item ${it.level}">${escapeHtml(it.text)}</div>`)
          .join("");
      }
    }
  }
}

function saveExportHfToken() {
  const input = document.getElementById("export-hf-token");
  const btn = document.getElementById("btn-save-hf-token");
  const token = (input?.value || "").trim();
  if (!token) {
    alert("Please enter a Hugging Face token (hf_...) first.");
    return;
  }

  btn.disabled = true;
  btn.innerText = "⏳ Saving...";
  fetch(`${API_BASE}/evolution/export/save-hf-token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ hf_api_token: token }),
  })
    .then(res => res.json())
    .then(data => {
      if (data.status === "error") {
        alert(`Failed to save HF token: ${data.error}`);
        return;
      }
      if (!exportEnvInfo) exportEnvInfo = { tools: {} };
      if (!exportEnvInfo.tools) exportEnvInfo.tools = {};
      exportEnvInfo.tools.has_hf_token = true;
      exportEnvInfo.tools.hf_token_masked = data.hf_token_masked;
      exportEnvInfo.tools.hf_token_source = data.hf_token_source;
      input.value = "";
      syncHfTokenPlaceholder(exportEnvInfo);
      renderExportReadiness(exportEnvInfo);
      updatePublishPreflightUI(false);
    })
    .catch(err => alert(`Error saving HF token: ${err.message}`))
    .finally(() => {
      btn.disabled = false;
      btn.innerText = "💾 Save to .env";
    });
}

function verifyExportCredentials() {
  const checkHf = Boolean(
    document.getElementById("export-push-hf")?.checked ||
    document.getElementById("export-hf-private")?.checked
  );
  const checkOllama = Boolean(document.getElementById("export-ollama-push")?.checked);
  if (!checkHf && !checkOllama) return;

  const btn = document.getElementById("btn-verify-export-creds");
  const box = document.getElementById("export-verify-result");
  const inlineToken = (document.getElementById("export-hf-token")?.value || "").trim();

  btn.disabled = true;
  btn.innerText = "⏳ Verifying...";
  box.classList.remove("hidden");
  box.innerHTML = `<div class="export-check-item info">⏳ Running live credential &amp; target verification...</div>`;

  fetch(`${API_BASE}/evolution/export/verify-credentials`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      check_hf: checkHf,
      check_ollama: checkOllama,
      hf_repo_id: (document.getElementById("export-hf-repo")?.value || "").trim(),
      ollama_tag: (document.getElementById("export-ollama-tag")?.value || "").trim(),
      hf_api_token: inlineToken,
      save_hf_token: Boolean(inlineToken),
    }),
  })
    .then(res => res.json())
    .then(data => {
      const items = [];
      if (data.hf && Array.isArray(data.hf.checks)) {
        data.hf.checks.forEach(c => items.push({ prefix: "[HF] ", level: c.level, msg: c.message }));
        if (data.hf.has_token && exportEnvInfo && exportEnvInfo.tools) {
          exportEnvInfo.tools.has_hf_token = true;
          exportEnvInfo.tools.hf_token_masked = data.hf.token_masked;
          exportEnvInfo.tools.hf_token_source = data.hf.token_source;
          if (inlineToken) {
            document.getElementById("export-hf-token").value = "";
            syncHfTokenPlaceholder(exportEnvInfo);
            renderExportReadiness(exportEnvInfo);
          }
        }
      }
      if (data.ollama && Array.isArray(data.ollama.checks)) {
        data.ollama.checks.forEach(c => items.push({ prefix: "[Ollama] ", level: c.level, msg: c.message }));
      }
      if (items.length === 0) {
        items.push({ prefix: "", level: "error", msg: data.error || "No verification checks returned." });
      }
      box.innerHTML = items
        .map(it => {
          const icon = it.level === "ok" ? "✅ " : it.level === "warn" ? "⚠️ " : "❌ ";
          return `<div class="export-check-item ${it.level}">${icon}${escapeHtml(it.prefix + it.msg)}</div>`;
        })
        .join("");
    })
    .catch(err => {
      box.innerHTML = `<div class="export-check-item error">❌ Verification request failed: ${escapeHtml(err.message)}</div>`;
    })
    .finally(() => {
      btn.disabled = false;
      btn.innerText = "🔍 Verify Credentials";
    });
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
    hf_api_token: (document.getElementById("export-hf-token")?.value || "").trim(),
    save_hf_token: true,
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

// =============================================================================
// Full Data & LoRA Wipe (Factory Purge) Modal
// =============================================================================

function initPurgeControls() {
  const btnOpen = document.getElementById("btn-purge-all");
  const modal = document.getElementById("purge-modal");
  const btnClose = document.getElementById("btn-close-purge-modal");
  const btnCancel = document.getElementById("btn-cancel-purge");
  const btnConfirm = document.getElementById("btn-confirm-purge");
  const ackBox = document.getElementById("purge-ack-checkbox");
  const confirmInput = document.getElementById("purge-confirm-input");

  if (!btnOpen || !modal) return;

  const updateUnlockState = () => {
    const ready = Boolean(ackBox && ackBox.checked && confirmInput && confirmInput.value.trim() === "PURGE");
    if (btnConfirm) btnConfirm.disabled = !ready;
  };

  const resetModalState = () => {
    if (ackBox) ackBox.checked = false;
    if (confirmInput) confirmInput.value = "";
    const resBox = document.getElementById("purge-result-box");
    if (resBox) {
      resBox.classList.add("hidden");
      resBox.innerHTML = "";
    }
    if (btnConfirm) {
      btnConfirm.disabled = true;
      btnConfirm.innerText = "🧨 Permanently Wipe All Data & LoRAs";
    }
  };

  btnOpen.addEventListener("click", () => {
    resetModalState();
    modal.classList.remove("hidden");
    fetchPurgePreview();
  });

  const closeModal = () => modal.classList.add("hidden");
  if (btnClose) btnClose.addEventListener("click", closeModal);
  if (btnCancel) btnCancel.addEventListener("click", closeModal);
  if (ackBox) ackBox.addEventListener("change", updateUnlockState);
  if (confirmInput) confirmInput.addEventListener("input", updateUnlockState);

  if (btnConfirm) {
    btnConfirm.addEventListener("click", executeFullPurge);
  }
}

function fetchPurgePreview() {
  const box = document.getElementById("purge-preview-box");
  if (!box) return;
  box.innerHTML = `<span style="color: var(--text-muted);">⏳ Scanning database, datasets, and LoRA checkpoints...</span>`;

  fetch(`${API_BASE}/system/purge-preview`, { cache: "no-store" })
    .then(res => res.json())
    .then(info => {
      const dbTables = Object.entries(info.db_tables || {})
        .map(([k, v]) => `${k}: ${v}`)
        .join(", ");
      const dsList = (info.dataset_files || []).join(", ") || "none";
      const cp = info.checkpoints || { entries: 0, files: 0, size_mb: 0 };
      const exp = info.exports || { entries: 0, files: 0, size_mb: 0 };
      const evoList = (info.evolution_artifacts || []).join(", ") || "none";

      box.innerHTML = `
        <div class="purge-preview-row">
          <span><strong>Database Records</strong> (${escapeHtml(dbTables || "empty")})</span>
          <strong style="color:#fca5a5;">${info.total_db_rows || 0} rows</strong>
        </div>
        <div class="purge-preview-row">
          <span><strong>Distilled Datasets</strong> (<code>${escapeHtml(dsList)}</code>)</span>
          <strong style="color:#fca5a5;">${info.dataset_size_mb || 0} MB</strong>
        </div>
        <div class="purge-preview-row">
          <span><strong>Trained LoRA Checkpoints</strong> (<code>evolution/checkpoints/</code>)</span>
          <strong style="color:#fca5a5;">${cp.entries || 0} dir(s) · ${cp.size_mb || 0} MB</strong>
        </div>
        <div class="purge-preview-row">
          <span><strong>Exported Bundles</strong> (<code>evolution/exports/</code>)</span>
          <strong style="color:#fbbf24;">${exp.entries || 0} bundle(s) · ${exp.size_mb || 0} MB</strong>
        </div>
        <div class="purge-preview-row">
          <span><strong>Evolution State &amp; Artifacts</strong> (<code>${escapeHtml(evoList)}</code>)</span>
          <strong style="color:#fca5a5;">${escapeHtml(info.current_generation || "Mind-Gen-0")} → Mind-Gen-0</strong>
        </div>
      `;
    })
    .catch(err => {
      box.innerHTML = `<span style="color:#fca5a5;">Failed to load preview: ${escapeHtml(err.message)}</span>`;
    });
}

function executeFullPurge() {
  const btnConfirm = document.getElementById("btn-confirm-purge");
  const resBox = document.getElementById("purge-result-box");
  const includeExports = Boolean(document.getElementById("purge-include-exports")?.checked);

  if (btnConfirm) {
    btnConfirm.disabled = true;
    btnConfirm.innerText = "⏳ Wiping data & LoRAs...";
  }

  fetch(`${API_BASE}/system/purge-all`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ confirm: "PURGE", include_exports: includeExports })
  })
    .then(res => res.json().then(body => ({ ok: res.ok, body })))
    .then(({ ok, body }) => {
      if (!ok) {
        throw new Error(body.error || "Purge failed");
      }
      const s = body.summary || {};
      // Clear local UI dialogue view & history immediately
      const stream = document.getElementById("agent-dialogue-stream");
      if (stream) stream.innerHTML = "";
      previousTraceIds.clear();
      const hist = document.getElementById("generation-history-list");
      if (hist) hist.innerHTML = "";

      if (resBox) {
        resBox.className = "export-check-item ok";
        resBox.classList.remove("hidden");
        resBox.innerHTML = `✅ <strong>Factory Wipe Complete (Mind-Gen-0):</strong> Deleted ${s.db_rows_deleted || 0} DB rows, ${(s.dataset_files_removed || []).length} dataset file(s), ${s.checkpoints_removed || 0} LoRA checkpoint(s), and ${s.exports_removed || 0} export bundle(s). Ready for a clean run!`;
      }
      if (btnConfirm) btnConfirm.innerText = "✅ Wipe Complete";

      // Refresh live dashboard state & preview
      fetchStatus();
      fetchTraces();
      fetchPerformance();
      fetchPurgePreview();
    })
    .catch(err => {
      if (resBox) {
        resBox.className = "export-check-item error";
        resBox.classList.remove("hidden");
        resBox.innerHTML = `❌ Purge Error: ${escapeHtml(err.message)}`;
      }
      if (btnConfirm) {
        btnConfirm.disabled = false;
        btnConfirm.innerText = "🧨 Permanently Wipe All Data & LoRAs";
      }
    });
}
