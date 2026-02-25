/* =============================================================
   script.js – Frontend Logic for AI Autocorrect Tool
   ============================================================= */

// Cache DOM elements for fast access
const inputText       = document.getElementById("inputText");
const charCount       = document.getElementById("charCount");
const loader          = document.getElementById("loader");
const errorMsg        = document.getElementById("errorMsg");
const resultsSection  = document.getElementById("resultsSection");
const correctedText   = document.getElementById("correctedText");
const diffView        = document.getElementById("diffView");
const numCorrections  = document.getElementById("numCorrections");
const timeTaken       = document.getElementById("timeTaken");
const changesTableWrap= document.getElementById("changesTableWrap");
const changesBody     = document.getElementById("changesBody");

const btnCorrect  = document.getElementById("btnCorrect");
const btnCopy     = document.getElementById("btnCopy");
const btnDownload = document.getElementById("btnDownload");
const btnSpeak    = document.getElementById("btnSpeak");

// Last corrected result (used by copy/download/speak)
let lastResult = null;

// ------------------------------------------------------------------ //
//  Character Counter                                                   //
// ------------------------------------------------------------------ //
inputText.addEventListener("input", () => {
    charCount.textContent = inputText.value.length;
});

// ------------------------------------------------------------------ //
//  Spawn Background Particles                                          //
// ------------------------------------------------------------------ //
(function createParticles() {
    const container = document.getElementById("particles");
    const count = 35;
    for (let i = 0; i < count; i++) {
        const p = document.createElement("div");
        p.classList.add("particle");
        p.style.left     = Math.random() * 100 + "%";
        p.style.width    = (Math.random() * 4 + 2) + "px";
        p.style.height   = p.style.width;
        p.style.animationDuration = (Math.random() * 12 + 8) + "s";
        p.style.animationDelay    = (Math.random() * 10) + "s";
        // Random accent colour
        const colours = [
            "rgba(168,85,247,0.45)",
            "rgba(59,130,246,0.4)",
            "rgba(6,182,212,0.35)",
            "rgba(236,72,153,0.35)"
        ];
        p.style.background = colours[Math.floor(Math.random() * colours.length)];
        container.appendChild(p);
    }
})();

// ------------------------------------------------------------------ //
//  Core: Correct Text (AJAX)                                           //
// ------------------------------------------------------------------ //
async function correctText() {
    const text = inputText.value.trim();

    // Validate
    if (!text) {
        showError("⚠️ Please enter some text before correcting.");
        return;
    }

    // UI → loading state
    hideError();
    hideResults();
    loader.classList.remove("d-none");
    btnCorrect.disabled = true;

    const startTime = performance.now();

    try {
        const response = await fetch("/correct", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text }),
        });

        const data = await response.json();

        if (!response.ok) {
            showError(data.error || "Something went wrong.");
            return;
        }

        const elapsed = ((performance.now() - startTime) / 1000).toFixed(2);
        lastResult = data;

        // Populate results
        correctedText.textContent = data.corrected_text;
        diffView.innerHTML        = data.html_diff || "No changes detected.";
        numCorrections.textContent = data.num_corrections;
        timeTaken.textContent      = elapsed;

        // Changes table
        populateChangesTable(data.changes);

        // Show results & enable buttons
        showResults();
        btnCopy.disabled     = false;
        btnDownload.disabled = false;
        btnSpeak.disabled    = false;

    } catch (err) {
        showError("❌ Network error – is the Flask server running?");
        console.error(err);
    } finally {
        loader.classList.add("d-none");
        btnCorrect.disabled = false;
    }
}

// ------------------------------------------------------------------ //
//  Populate Changes Table                                              //
// ------------------------------------------------------------------ //
function populateChangesTable(changes) {
    changesBody.innerHTML = "";

    if (!changes || changes.length === 0) {
        changesTableWrap.classList.add("d-none");
        return;
    }

    changesTableWrap.classList.remove("d-none");

    changes.forEach((c, idx) => {
        const row = document.createElement("tr");

        // Badge class
        const badgeClass = `badge-${c.type}`;
        const typeLabel  = c.type.charAt(0).toUpperCase() + c.type.slice(1);

        row.innerHTML = `
            <td>${idx + 1}</td>
            <td class="text-danger"><s>${escapeHtml(c.original) || "—"}</s></td>
            <td class="text-success fw-semibold">${escapeHtml(c.corrected) || "—"}</td>
            <td><span class="${badgeClass}">${typeLabel}</span></td>
        `;
        changesBody.appendChild(row);
    });
}

// ------------------------------------------------------------------ //
//  Copy to Clipboard                                                   //
// ------------------------------------------------------------------ //
function copyText() {
    if (!lastResult) return;
    navigator.clipboard.writeText(lastResult.corrected_text).then(() => {
        showToast("✅ Copied to clipboard!");
    });
}

// ------------------------------------------------------------------ //
//  Download as TXT                                                     //
// ------------------------------------------------------------------ //
function downloadText() {
    if (!lastResult) return;
    const blob = new Blob([lastResult.corrected_text], { type: "text/plain" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = "corrected_text.txt";
    a.click();
    URL.revokeObjectURL(url);
    showToast("📥 Download started!");
}

// ------------------------------------------------------------------ //
//  Text-to-Speech                                                      //
// ------------------------------------------------------------------ //
function speakText() {
    if (!lastResult) return;
    // Stop any ongoing speech
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(lastResult.corrected_text);
    utterance.rate  = 1;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
    showToast("🔊 Speaking…");
}

// ------------------------------------------------------------------ //
//  Clear Everything                                                    //
// ------------------------------------------------------------------ //
function clearAll() {
    inputText.value = "";
    charCount.textContent = "0";
    hideError();
    hideResults();
    lastResult = null;
    btnCopy.disabled     = true;
    btnDownload.disabled = true;
    btnSpeak.disabled    = true;
    window.speechSynthesis.cancel();
    inputText.focus();
}

// ------------------------------------------------------------------ //
//  UI Helpers                                                          //
// ------------------------------------------------------------------ //
function showError(msg) {
    errorMsg.textContent = msg;
    errorMsg.classList.remove("d-none");
}

function hideError() {
    errorMsg.classList.add("d-none");
}

function showResults() {
    resultsSection.classList.remove("d-none");
}

function hideResults() {
    resultsSection.classList.add("d-none");
    changesTableWrap.classList.add("d-none");
}

function showToast(message) {
    // Remove existing toasts
    document.querySelectorAll(".toast-popup").forEach(t => t.remove());
    const toast = document.createElement("div");
    toast.className = "toast-popup";
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2200);
}

function escapeHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// Allow Ctrl+Enter to trigger correction
inputText.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.key === "Enter") {
        correctText();
    }
});
