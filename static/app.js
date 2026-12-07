const form = document.querySelector("#summarizer");
const source = document.querySelector("#source");
const sourceCount = document.querySelector("#source-count");
const clearButton = document.querySelector("#clear");
const generateButton = document.querySelector("#generate");
const generateLabel = document.querySelector("#generate-label");
const copyButton = document.querySelector("#copy");
const errorMessage = document.querySelector("#error");
const emptyState = document.querySelector("#empty-state");
const output = document.querySelector("#summary-result");
const resultText = document.querySelector("#result-text");
const metrics = document.querySelector("#metrics");
const status = document.querySelector("#status");
const formatButtons = document.querySelectorAll("[data-format]");
const number = new Intl.NumberFormat("en");
const sample = [
  "The city of Brookfield turned a vacant lot beside its public library into a community garden. Volunteers built raised beds and installed a rainwater collection system before opening the garden in April. The library offered free workshops on composting and growing vegetables in small spaces.",
  "The garden gives apartment residents a place to grow food and meet their neighbors. During the first season, volunteers donated 210 pounds of vegetables to the local food pantry. A local school used the garden for lessons on pollinators and soil health.",
  "The city plans to add wheelchair-accessible paths and two more raised beds next spring. The library will continue hosting gardening workshops and lending basic tools to residents."
].join("\n\n");

let activeRequest = null;
let result = null;
let format = "paragraph";

function updateEditor() {
  sourceCount.textContent = `${number.format(source.value.length)} / ${number.format(source.maxLength)} characters`;
  clearButton.disabled = source.value.length === 0;
  source.setCustomValidity("");
}

function setLoading(loading) {
  generateButton.disabled = loading;
  generateLabel.textContent = loading ? "Summarizing…" : "Summarize";
  output.setAttribute("aria-busy", String(loading));
}

function resetResult() {
  activeRequest?.abort();
  activeRequest = null;
  result = null;
  setLoading(false);
  output.hidden = true;
  emptyState.hidden = false;
  resultText.replaceChildren();
  copyButton.disabled = true;
  copyButton.textContent = "Copy";
  errorMessage.hidden = true;
  status.textContent = "";
}

function renderResult() {
  if (format === "bullets") {
    const list = document.createElement("ul");
    for (const sentence of result.sentences) {
      const item = document.createElement("li");
      item.textContent = sentence;
      list.append(item);
    }
    resultText.replaceChildren(list);
  } else {
    const paragraph = document.createElement("p");
    paragraph.textContent = result.summary;
    resultText.replaceChildren(paragraph);
  }
  copyButton.textContent = "Copy";
}

source.addEventListener("input", () => {
  updateEditor();
  resetResult();
});

source.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    if (!activeRequest) form.requestSubmit();
  }
});

document.querySelector("#sample").addEventListener("click", () => {
  source.value = sample;
  updateEditor();
  resetResult();
  source.focus();
  source.setSelectionRange(0, 0);
  source.scrollTop = 0;
});

clearButton.addEventListener("click", () => {
  source.value = "";
  updateEditor();
  resetResult();
  source.focus();
});

form.addEventListener("change", (event) => {
  if (event.target.name === "length") resetResult();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!source.value.trim()) {
    source.setCustomValidity("Enter some text to summarize.");
    source.reportValidity();
    return;
  }
  resetResult();
  const controller = new AbortController();
  activeRequest = controller;
  setLoading(true);
  const fields = new FormData(form);

  try {
    const response = await fetch(form.dataset.endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: fields.get("text"), length: fields.get("length") }),
      signal: controller.signal
    });
    const payload = await response.json();
    if (activeRequest !== controller) return;
    if (!response.ok) {
      errorMessage.textContent = payload.error || "Could not summarize the text. Try again.";
      errorMessage.hidden = false;
      return;
    }
    result = payload;
    renderResult();
    metrics.textContent = `${number.format(result.input_words)} words → ${number.format(result.summary_words)} words · ${result.reduction_percent}% shorter`;
    emptyState.hidden = true;
    output.hidden = false;
    copyButton.disabled = false;
    status.textContent = `Summary ready. ${metrics.textContent}`;
  } catch {
    if (activeRequest !== controller) return;
    errorMessage.textContent = "Could not summarize the text. Try again.";
    errorMessage.hidden = false;
  } finally {
    if (activeRequest === controller) {
      activeRequest = null;
      setLoading(false);
    }
  }
});

for (const button of formatButtons) {
  button.addEventListener("click", () => {
    format = button.dataset.format;
    for (const option of formatButtons) {
      option.setAttribute("aria-pressed", String(option === button));
    }
    renderResult();
  });
}

copyButton.addEventListener("click", async () => {
  const copiedResult = result;
  const copiedFormat = format;
  const content = format === "bullets"
    ? result.sentences.map((sentence) => `- ${sentence}`).join("\n")
    : result.summary;
  try {
    await navigator.clipboard.writeText(content);
    if (result !== copiedResult || format !== copiedFormat) return;
    copyButton.textContent = "Copied";
    status.textContent = "Summary copied to the clipboard.";
  } catch {
    if (result !== copiedResult || format !== copiedFormat) return;
    const range = document.createRange();
    range.selectNodeContents(resultText);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copyButton.textContent = "Text selected";
    status.textContent = "Summary selected. Use your keyboard or browser menu to copy.";
  }
});

document.querySelector(".header-link").addEventListener("click", () => {
  document.querySelector("#how-it-works").open = true;
});

updateEditor();
