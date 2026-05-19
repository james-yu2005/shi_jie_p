const challengeDataElement = document.getElementById("challengeData");
const challengeImage = document.getElementById("challengeImage");
const challengeTitle = document.getElementById("challengeTitle");
const challengePrompt = document.getElementById("challengePrompt");
const challengeInput = document.getElementById("challengeInput");
const submitChallenge = document.getElementById("submitChallenge");
const challengeHint = document.getElementById("challengeHint");
const scoreTitle = document.getElementById("scoreTitle");
const scoreBody = document.getElementById("scoreBody");
const scoreRing = document.getElementById("scoreRing");
const strengthList = document.getElementById("strengthList");
const recommendationList = document.getElementById("recommendationList");
const challengeKeywords = document.getElementById("challengeKeywords");

const challengeData = challengeDataElement ? JSON.parse(challengeDataElement.textContent) : null;

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderList(items, emptyText) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<li>${escapeHtml(emptyText)}</li>`;
  }

  return items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function renderScore(score) {
  const safeScore = Math.max(0, Math.min(Number(score) || 0, 100));
  scoreRing.textContent = String(safeScore);
  scoreRing.style.setProperty("--score-value", String(safeScore));
  scoreRing.style.background = `conic-gradient(var(--accent) ${safeScore * 3.6}deg, rgba(255, 255, 255, 0.08) 0deg)`;
}

function renderSubmission(result) {
  renderScore(result.score);
  scoreTitle.textContent = `${result.grade || "Review complete"} - ${result.score || 0}/100`;
  scoreBody.textContent = result.feedback || "Your response has been reviewed.";
  strengthList.innerHTML = renderList(result.strengths, "No strengths returned yet.");
  recommendationList.innerHTML = renderList(result.recommendations, "No recommendations returned yet.");
  challengeHint.textContent = result.ai_review_available
    ? "AI review hook is ready for a future model integration."
    : "Review complete.";
}

async function submitForReview() {
  const description = challengeInput.value.trim();

  if (!description) {
    challengeHint.textContent = "Write your Chinese description before submitting.";
    return;
  }

  submitChallenge.disabled = true;
  submitChallenge.textContent = "Reviewing...";

  try {
    const response = await fetch("/api/challenge/submit", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ description }),
    });

    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const result = await response.json();
    renderSubmission(result);
  } catch (error) {
    challengeHint.textContent = `Unable to score the response: ${error.message}`;
  } finally {
    submitChallenge.disabled = false;
    submitChallenge.textContent = "Submit for review";
  }
}

if (challengeData) {
  challengeTitle.textContent = challengeData.title || challengeTitle.textContent;
  challengePrompt.textContent = challengeData.prompt || challengePrompt.textContent;
  challengeKeywords.textContent = Array.isArray(challengeData.keywords)
    ? challengeData.keywords.join(" · ")
    : challengeKeywords.textContent;
  challengeImage.innerHTML = challengeData.image_svg || "";
}

submitChallenge.addEventListener("click", submitForReview);
challengeInput.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
    submitForReview();
  }
});

renderScore(0);