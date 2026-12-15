const form = document.getElementById("analyzeForm");
const fileInput = document.getElementById("resumeFile");
const uploadZone = document.getElementById("uploadZone");
const uploadPrompt = document.getElementById("uploadPrompt");
const fileSelectedInfo = document.getElementById("fileSelectedInfo");
const selectedFileName = document.getElementById("selectedFileName");
const selectedFileSize = document.getElementById("selectedFileSize");

const submitBtn = document.getElementById("submitBtn");
const btnSpinner = document.getElementById("btnSpinner");
const btnText = document.getElementById("btnText");

const loadingDiv = document.getElementById("loading");
const progressFill = document.getElementById("progressFill");
const resultsDiv = document.getElementById("results");
const copyBtn = document.getElementById("copyBtn");

let loadingTimers = [];
let latestQAList = [];

// 1. Update custom upload zone when a PDF file is chosen
function handleFileSelection(file) {
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        alert("Please select a valid PDF file.");
        fileInput.value = "";
        return;
    }

    const sizeKB = Math.max(1, Math.round(file.size / 1024));
    uploadZone.classList.add("has-file");
    uploadPrompt.style.display = "none";
    fileSelectedInfo.style.display = "flex";
    selectedFileName.innerText = file.name;
    selectedFileSize.innerText = `${sizeKB} KB • PDF Ready (Tap to change)`;
}

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        handleFileSelection(fileInput.files[0]);
    }
});

// Desktop drag & drop support
uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("dragover");
});

uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("dragover");
});

uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
        fileInput.files = e.dataTransfer.files;
        handleFileSelection(e.dataTransfer.files[0]);
    }
});

// 2. Multi-stage pipeline progress animation
function startLoadingAnimation() {
    clearLoadingTimers();
    loadingDiv.style.display = "block";
    progressFill.style.width = "15%";

    const steps = ["step1", "step2", "step3"];
    steps.forEach((id, idx) => {
        const el = document.getElementById(id);
        el.className = "step-item";
        el.querySelector(".step-indicator").innerText = idx + 1;
    });

    document.getElementById("step1").classList.add("active");

    loadingTimers.push(setTimeout(() => {
        markStepDone("step1");
        document.getElementById("step2").classList.add("active");
        progressFill.style.width = "52%";
    }, 1100));

    loadingTimers.push(setTimeout(() => {
        markStepDone("step2");
        document.getElementById("step3").classList.add("active");
        progressFill.style.width = "84%";
    }, 2400));
}

function markStepDone(stepId) {
    const el = document.getElementById(stepId);
    el.classList.remove("active");
    el.classList.add("done");
    el.querySelector(".step-indicator").innerText = "✓";
}

function clearLoadingTimers() {
    loadingTimers.forEach(t => clearTimeout(t));
    loadingTimers = [];
}

// 3. Circular ATS Score Ring Animation (Portfolio Light-Grid Contrast)
function renderScoreGauge(score) {
    const clampedScore = Math.max(0, Math.min(100, Number(score) || 0));
    const scoreText = document.getElementById("matchScore");
    const scoreRing = document.getElementById("scoreRing");
    const scoreVerdict = document.getElementById("scoreVerdict");

    const circumference = 226.2;
    const offset = circumference - (clampedScore / 100) * circumference;

    let strokeColor = "#0284c7";
    let verdictText = "Moderate Match";
    let badgeBg = "rgba(2, 132, 199, 0.12)";

    if (clampedScore >= 75) {
        strokeColor = "#059669";
        verdictText = "Strong Match";
        badgeBg = "rgba(16, 185, 129, 0.12)";
    } else if (clampedScore < 50) {
        strokeColor = "#d97706";
        verdictText = "Needs Tailoring";
        badgeBg = "rgba(217, 119, 6, 0.12)";
    }

    scoreText.innerText = `${clampedScore}%`;
    scoreRing.style.stroke = strokeColor;
    scoreRing.style.strokeDashoffset = offset;

    scoreVerdict.innerText = verdictText;
    scoreVerdict.style.color = strokeColor;
    scoreVerdict.style.background = badgeBg;
}

// 4. Form Submit & Backend Fetch with Safe Error Handling
form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const jdInput = document.getElementById("jobDescription");

    if (!fileInput.files.length) {
        alert("Please upload your PDF resume first.");
        return;
    }

    const formData = new FormData();
    formData.append("resume_file", fileInput.files[0]);
    formData.append("job_description", jdInput.value);

    submitBtn.disabled = true;
    btnSpinner.style.display = "inline-block";
    btnText.innerText = "Running AI Analysis...";
    resultsDiv.style.display = "none";

    startLoadingAnimation();
    loadingDiv.scrollIntoView({ behavior: "smooth", block: "nearest" });

    try {
        const response = await fetch("/analyze-resume", {
            method: "POST",
            body: formData
        });

        const rawText = await response.text();
        let data;
        try {
            data = JSON.parse(rawText);
        } catch {
            throw new Error("Server is waking up or temporarily busy. Please try again in 10 seconds.");
        }

        if (!response.ok) {
            throw new Error(data.detail || "Server error while analyzing resume.");
        }

        clearLoadingTimers();
        ["step1", "step2", "step3"].forEach(markStepDone);
        progressFill.style.width = "100%";

        await new Promise(r => setTimeout(r, 350));

        // Render ATS Score
        renderScoreGauge(data.match_score);

        // Render Missing Skills
        const skillsContainer = document.getElementById("missingSkills");
        skillsContainer.innerHTML = "";
        if (!data.missing_skills || data.missing_skills.length === 0) {
            skillsContainer.innerHTML = "<span class='tag tag-good'>No major skill gaps detected!</span>";
        } else {
            data.missing_skills.forEach(skill => {
                const span = document.createElement("span");
                span.className = "tag";
                span.innerText = skill;
                skillsContainer.appendChild(span);
            });
        }

        // Render Interview Questions & Sample Answers
        const qaContainer = document.getElementById("interviewQA");
        qaContainer.innerHTML = "";
        latestQAList = data.interview_qa || [];

        latestQAList.forEach((item, index) => {
            const card = document.createElement("div");
            card.className = "qa-card";

            const qRow = document.createElement("div");
            qRow.className = "q-row";

            const qNum = document.createElement("span");
            qNum.className = "q-num";
            qNum.innerText = `Q${index + 1}`;

            const qText = document.createElement("div");
            qText.className = "q-text";
            qText.innerText = item.question;

            qRow.appendChild(qNum);
            qRow.appendChild(qText);

            const aBox = document.createElement("div");
            aBox.className = "a-box";

            const aLabel = document.createElement("span");
            aLabel.className = "a-label";
            aLabel.innerText = "Answer";
            
            const aText = document.createElement("p");
            aText.className = "a-text";
            aText.innerText = item.answer;

            aBox.appendChild(aLabel);
            aBox.appendChild(aText);

            card.appendChild(qRow);
            card.appendChild(aBox);
            qaContainer.appendChild(card);
        });

        loadingDiv.style.display = "none";
        resultsDiv.style.display = "block";
        resultsDiv.scrollIntoView({ behavior: "smooth", block: "start" });

    } catch (error) {
        clearLoadingTimers();
        loadingDiv.style.display = "none";
        alert("Error: " + error.message);
    } finally {
        submitBtn.disabled = false;
        btnSpinner.style.display = "none";
        btnText.innerText = "Analyze Resume Match";
    }
});

// 5. Copy All Questions & Answers to Clipboard
copyBtn.addEventListener("click", async () => {
    if (!latestQAList.length) return;

    const formattedText = latestQAList
        .map((item, i) => `Q${i + 1}: ${item.question}\nAnswer: ${item.answer}`)
        .join("\n\n");

    try {
        await navigator.clipboard.writeText(formattedText);
        copyBtn.innerText = "Copied ✓";
        setTimeout(() => { copyBtn.innerText = "Copy All Q&A"; }, 2000);
    } catch {
        alert("Could not copy text automatically.");
    }
});