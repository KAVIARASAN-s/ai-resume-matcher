const form = document.getElementById("analyzeForm");
const submitBtn = document.getElementById("submitBtn");
const loadingDiv = document.getElementById("loading");
const resultsDiv = document.getElementById("results");

form.addEventListener("submit", async (e) => {
    e.preventDefault(); // Page reload aaguradha stop panrom

    const fileInput = document.getElementById("resumeFile");
    const jdInput = document.getElementById("jobDescription");

    if (!fileInput.files.length) {
        alert("Please select a PDF resume first.");
        return;
    }

    // 1. Backend FastAPI expect panra exact field names-la FormData ready panrom
    const formData = new FormData();
    formData.append("resume_file", fileInput.files[0]);
    formData.append("job_description", jdInput.value);

    // 2. UI-ai Loading state-ku maathurom
    submitBtn.disabled = true;
    submitBtn.innerText = "Analyzing...";
    loadingDiv.style.display = "block";
    resultsDiv.style.display = "none";

    try {
       // 3. FastAPI Backend endpoint-ku POST request anuppurom
        const response = await fetch("/analyze-resume", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong on the server.");
        }

        // 4. Match Score update panrom
        document.getElementById("matchScore").innerText = `${data.match_score}%`;

        // 5. Missing Skills tags render panrom
        const skillsContainer = document.getElementById("missingSkills");
        skillsContainer.innerHTML = "";
        if (data.missing_skills.length === 0) {
            skillsContainer.innerHTML = "<span class='tag' style='background:#065f46;color:#a7f3d0;'>None! Great match.</span>";
        } else {
            data.missing_skills.forEach(skill => {
                const span = document.createElement("span");
                span.className = "tag";
                span.innerText = skill;
                skillsContainer.appendChild(span);
            });
        }

        // 6. Interview Questions list render panrom
        const questionsList = document.getElementById("interviewQuestions");
        questionsList.innerHTML = "";
        data.interview_questions.forEach(question => {
            const li = document.createElement("li");
            li.innerText = question;
            questionsList.appendChild(li);
        });

        resultsDiv.style.display = "block";

    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerText = "Analyze Resume Match";
        loadingDiv.style.display = "none";
    }
});