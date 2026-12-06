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
