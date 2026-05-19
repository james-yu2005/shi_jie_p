const sourceText = document.getElementById("sourceText");
const statusText = document.getElementById("statusText");
const selectionChip = document.getElementById("selectionChip");
const exactTitle = document.getElementById("exactTitle");
const exactBody = document.getElementById("exactBody");
const characterGrid = document.getElementById("characterGrid");
const aiSearchButton = document.getElementById("aiSearchButton");

let pronunciationButton = null;
let currentAudio = null;

let activeSelection = "";
let requestSequence = 0;

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  if (Array.isArray(value)) {
    return value.map((item) => formatValue(item)).join(" | ");
  }

  if (typeof value === "object") {
    if (Object.keys(value).length === 0) {
      return "—";
    }

    return Object.entries(value)
      .map(([key, item]) => `${key}: ${formatValue(item)}`)
      .join("; ");
  }

  return String(value);
}

function renderDefinitionCard(definition) {
  const preferredFields = ["traditional", "simplified", "pinyin", "definition"];
  const extraFields = Object.keys(definition || {}).filter((field) => !preferredFields.includes(field));
  const fields = [...preferredFields.filter((field) => definition && definition[field]), ...extraFields];

  return `
    <div class="result-block">
      <div class="result-block-head">
        <h4>Definition</h4>
        <button class="ghost-button audio-button" id="pronunciationButton" type="button" disabled>
          Play audio
        </button>
      </div>
      <div class="definition-grid">
        ${fields
          .map(
            (field) => `
              <div class="definition-item">
                <span>${escapeHtml(field)}</span>
                <strong>${escapeHtml(formatValue(definition[field]))}</strong>
              </div>
            `,
          )
          .join("")}
      </div>
    </div>
  `;
}

function renderExamples(examples) {
  if (!Array.isArray(examples) || examples.length === 0) {
    return `
      <div class="result-block">
        <h4>High-frequency examples</h4>
        <div class="muted-body">No high-frequency examples were returned.</div>
      </div>
    `;
  }

  return `
    <div class="result-block">
      <h4>High-frequency examples</h4>
      <ol class="example-list">
        ${examples
          .map((entry) => {
            if (entry && typeof entry === "object") {
              const parts = [entry.traditional, entry.simplified, entry.pinyin, entry.definition]
                .filter(Boolean)
                .map(formatValue);
              return `<li>${escapeHtml(parts.join(" · "))}</li>`;
            }

            return `<li>${escapeHtml(formatValue(entry))}</li>`;
          })
          .join("")}
      </ol>
    </div>
  `;
}

function renderDecomposition(decomposition) {
  return `
    <div class="result-block">
      <h4>Character decomposition</h4>
      <div class="muted-body"><pre>${escapeHtml(JSON.stringify(decomposition, null, 2) || "{}")} </pre></div>
    </div>
  `;
}

function renderExactBody(data) {
  if (!data || !data.exists) {
    pronunciationButton = null;
    const message = data?.message || data?.ai_search_hint || "This character is not in the dictionary yet.";
    exactTitle.textContent = "No exact dictionary entry";
    return `
      <div class="result-block">
        <h4>Missing entry</h4>
        <div class="muted-body">${escapeHtml(message)}</div>
        <div class="small-note">${escapeHtml(data?.ai_search_hint || "AI search can be added later.")}</div>
      </div>
    `;
  }

  exactTitle.textContent = data.text;
  queueMicrotask(() => {
    pronunciationButton = document.getElementById("pronunciationButton");
    if (pronunciationButton) {
      pronunciationButton.disabled = false;
      pronunciationButton.textContent = "Play audio";
      pronunciationButton.onclick = () => playPronunciation(data.text);
    }
  });
  return [
    renderDefinitionCard(data.definition),
    renderExamples(data.high_frequency_examples),
    renderDecomposition(data.decomposition),
  ].join("");
}

async function playPronunciation(hanzi) {
  if (!hanzi) {
    return;
  }

  if (pronunciationButton) {
    pronunciationButton.disabled = true;
    pronunciationButton.textContent = "Loading...";
  }

  try {
    const response = await fetch(`/api/pronunciation/${encodeURIComponent(hanzi)}`);
    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const data = await response.json();
    if (!data.url) {
      throw new Error(data.message || "No pronunciation URL was returned.");
    }

    if (currentAudio) {
      currentAudio.pause();
      currentAudio.currentTime = 0;
    }

    currentAudio = new Audio(data.url);
    currentAudio.preload = "auto";
    await currentAudio.play();
  } catch (error) {
    window.alert(`Unable to load pronunciation audio: ${error.message}`);
  } finally {
    if (pronunciationButton) {
      pronunciationButton.disabled = false;
      pronunciationButton.textContent = "Play audio";
    }
  }
}

function renderCharacterCard(item) {
  if (!item || !item.text) {
    return "";
  }

  if (!item.exists) {
    return `
      <article class="character-card">
        <div class="character-pill">${escapeHtml(item.text)}</div>
        <h4>Not found yet</h4>
        <div class="muted-body">${escapeHtml(item.message || "This character is not in the dictionary yet.")}</div>
      </article>
    `;
  }

  return `
    <article class="character-card">
      <div class="character-pill">${escapeHtml(item.text)}</div>
      <h4>${escapeHtml(item.text)}</h4>
      <div class="muted-body">${escapeHtml(formatValue(item.definition))}</div>
      <div class="small-note">Examples: ${escapeHtml(formatValue(item.high_frequency_examples))}</div>
    </article>
  `;
}

function renderPayload(data) {
  selectionChip.textContent = data.selected_text || "No selection";
  statusText.textContent = data.message || `Analyzing ${data.selected_text}.`;
  aiSearchButton.hidden = !data.ai_search_available;
  aiSearchButton.disabled = !data.ai_search_available;
  exactBody.innerHTML = renderExactBody(
    data.exact_match || { exists: false, message: data.message, ai_search_hint: data.ai_search_hint },
  );
  characterGrid.innerHTML = Array.isArray(data.characters) && data.characters.length > 0
    ? data.characters.map(renderCharacterCard).join("")
    : '<div class="muted-body">No character breakdown available yet.</div>';
}

async function analyzeSelection(selection) {
  const trimmed = selection.trim();
  activeSelection = trimmed;

  if (!trimmed) {
    selectionChip.textContent = "No selection";
    statusText.textContent = "Highlight a character to inspect it.";
    exactTitle.textContent = "Waiting for selection";
    exactBody.className = "result-body muted-body";
    exactBody.innerHTML = "Select a character to see the dictionary payload.";
    characterGrid.innerHTML = "No selection yet.";
    aiSearchButton.hidden = true;
    return;
  }

  const sequence = ++requestSequence;

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text: trimmed, example_limit: 3 }),
    });

    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const data = await response.json();
    if (sequence === requestSequence) {
      renderPayload(data);
    }
  } catch (error) {
    if (sequence !== requestSequence) {
      return;
    }

    selectionChip.textContent = trimmed;
    statusText.textContent = "The backend request failed.";
    exactTitle.textContent = "Request error";
    exactBody.innerHTML = `<div class="result-block"><h4>Unable to analyze</h4><div class="muted-body">${escapeHtml(error.message)}</div></div>`;
    characterGrid.innerHTML = '<div class="muted-body">No results because the request failed.</div>';
    aiSearchButton.hidden = true;
  }
}

function updateSelectionFromTextarea() {
  const start = sourceText.selectionStart ?? 0;
  const end = sourceText.selectionEnd ?? 0;
  const selection = sourceText.value.slice(start, end);

  if (selection === activeSelection) {
    return;
  }

  analyzeSelection(selection);
}

sourceText.addEventListener("mouseup", updateSelectionFromTextarea);
sourceText.addEventListener("keyup", updateSelectionFromTextarea);
sourceText.addEventListener("select", updateSelectionFromTextarea);
sourceText.addEventListener("touchend", updateSelectionFromTextarea);
sourceText.addEventListener("input", () => {
  if (!sourceText.selectionStart && !sourceText.selectionEnd) {
    analyzeSelection("");
  }
});

aiSearchButton.addEventListener("click", () => {
  window.alert("AI search is a placeholder for now.");
});