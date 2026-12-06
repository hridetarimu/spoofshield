const $ = id => document.getElementById(id);

const indicatorNames = {
    known_spam_sender: "Known spam sender",
    suspicious_url: "Suspicious URL",
    urgent_language: "Urgent language",
    sensitive_information: "Sensitive information request",
    organization_impersonation: "Possible organization impersonation"
};

function escapeHTML(value) {
    return String(value ?? "").replace(
        /[&<>"']/g,
        char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[char]
    );
}

async function api(path, method = "GET", data) {
    const options = { method };

    if (data !== undefined) {
        options.headers = {
            "Content-Type": "application/json"
        };
        options.body = JSON.stringify(data);
    }

    const response = await fetch(path, options);
    const result = await response.json();

    if (!response.ok) {
        const detail = typeof result.detail === "string"
            ? result.detail
            : "Request failed. Check your input.";

        throw new Error(detail);
    }

    return result;
}

function notify(message, error = false) {
    const notice = $("notice");

    notice.textContent = message;
    notice.className = error ? "error" : "";
    notice.hidden = false;
}

function showError(error) {
    notify(error.message, true);
}

async function loadStatistics() {
    const stats = await api("/api/statistics");

    $("total-count").textContent = stats.total;
    $("high-count").textContent = stats.high;
    $("medium-count").textContent = stats.medium;
    $("low-count").textContent = stats.low;
}

function renderMessage(message, analysis = false) {
    const level = ["HIGH", "MEDIUM", "LOW"]
        .includes(message.risk_level)
        ? message.risk_level
        : "LOW";

    const riskClass = level.toLowerCase();
    const id = Number(message.id);

    const indicators = message.indicators.length
        ? message.indicators.map(indicator =>
            `<li>${escapeHTML(
                indicatorNames[indicator] || indicator
            )}</li>`
        ).join("")
        : "<li>No significant indicators detected.</li>";

    return `
        <article class="${analysis
            ? "result-card"
            : "message-card"} ${riskClass}">

            <h3 class="risk-label">
                ${level} RISK
            </h3>

            <p class="meta">
                Risk score: ${Number(message.risk_score)}
                | Folder: ${escapeHTML(message.folder)}
            </p>

            <p><strong>Sender:</strong>
                ${escapeHTML(message.sender)}
            </p>

            <p>${escapeHTML(message.message)}</p>

            <h4>Detected Indicators</h4>
            <ul>${indicators}</ul>

            <h4>Recommended Action</h4>
            <p>${escapeHTML(message.recommendation)}</p>

            <p class="meta">
                Flagged: ${message.flagged ? "Yes" : "No"}
            </p>

            <div class="actions">

                <button class="danger"
                        data-action="report"
                        data-id="${id}">
                    Report Message
                </button>

                ${message.flagged ? `
                    <button class="secondary"
                            data-action="unflag"
                            data-id="${id}">
                        Unflag Message
                    </button>
                ` : ""}

            </div>

        </article>
    `;
}

async function loadMessages(folder) {
    const messages = await api(
        `/api/messages?folder=${folder}`
    );

    $(folder + "-list").innerHTML = messages.length
        ? messages.map(message =>
            renderMessage(message)
        ).join("")
        : '<div class="panel">No messages found.</div>';
}

async function loadReports() {
    const reports = await api("/api/reports");

    $("reports-list").innerHTML = reports.length
        ? reports.map(report => `
            <article class="message-card">
                <h3>Report #${Number(report.id)}</h3>
                <p>Sender: ${escapeHTML(report.sender)}</p>
                <p>Reason: ${escapeHTML(report.reason)}</p>
                <p>Status: ${escapeHTML(report.status)}</p>
                <p class="meta">
                    ${escapeHTML(report.created_at)}
                </p>
            </article>
        `).join("")
        : '<div class="panel">No reports submitted.</div>';
}

async function loadSettings() {
    const settings = await api("/api/settings");

    $("filtering").value = settings.filtering;
    $("notifications").checked =
        settings.notifications === "true";

    $("large_text").checked =
        settings.large_text === "true";

    document.body.classList.toggle(
        "large-text",
        $("large_text").checked
    );
}

async function navigate(page) {
    document.querySelectorAll(".page").forEach(section => {
        section.hidden = section.id !== page;
    });

    document.querySelectorAll(".nav-btn").forEach(button => {
        const active = button.dataset.page === page;
        button.classList.toggle("active", active);
        button.setAttribute("aria-pressed", String(active));
    });

    if (page === "dashboard") {
        await loadStatistics();
    } else if (page === "inbox" || page === "spam") {
        await loadMessages(page);
    } else if (page === "reports") {
        await loadReports();
    } else if (page === "settings") {
        await loadSettings();
    }
}

document.querySelectorAll(".nav-btn").forEach(button => {
    button.addEventListener("click", () => {
        navigate(button.dataset.page).catch(showError);
    });
});

$("analyze-form").addEventListener("submit", async event => {
    event.preventDefault();

    const button = event.target.querySelector(
        'button[type="submit"]'
    );

    button.disabled = true;

    try {
        const result = await api("/api/analyze", "POST", {
            sender: $("sender").value.trim(),
            message: $("message").value.trim()
        });

        $("analysis-result").innerHTML =
            renderMessage(result, true);

        if (result.show_notification) {
            notify(`Warning: ${result.risk_level} risk message detected.`);
        } else {
            notify("Message analysis completed.");
        }

        await loadStatistics();

    } catch (error) {
        showError(error);
    } finally {
        button.disabled = false;
    }
});

$("sample-btn").addEventListener("click", () => {
    $("sender").value = "2025550199";

    $("message").value =
        "Amazon: Your account is suspended. " +
        "Act now at https://account-verify.example";
});

document.addEventListener("click", async event => {
    const button = event.target.closest("[data-action]");

    if (!button) return;

    const id = Number(button.dataset.id);
    const action = button.dataset.action;

    button.disabled = true;

    try {
        if (action === "report") {
            const reason = prompt(
                "Why are you reporting this message?",
                "Suspicious message"
            );

            if (reason === null) return;

            await api(
                `/api/messages/${id}/report`,
                "POST",
                { reason: reason.trim() || "Suspicious message" }
            );

            notify("Report submitted for review.");
        }

        if (action === "unflag") {
            if (!confirm("Restore this message to the inbox?")) {
                return;
            }

            const result = await api(
                `/api/messages/${id}/unflag`,
                "POST"
            );

            const analysis = $("analysis-result");

            if (analysis.querySelector(
                `[data-id="${id}"]`
            )) {
                analysis.innerHTML =
                    renderMessage(result.data, true);
            }

            notify("Message restored to inbox.");
        }

        const active = document.querySelector(
            ".nav-btn.active"
        );

        await navigate(active.dataset.page);

    } catch (error) {
        showError(error);
    } finally {
        button.disabled = false;
    }
});

$("save-settings").addEventListener("click", async () => {
    try {
        const settings = {
            filtering: $("filtering").value,
            notifications: String($("notifications").checked),
            large_text: String($("large_text").checked)
        };

        for (const [key, value] of Object.entries(settings)) {
            await api(
                `/api/settings/${key}`,
                "PUT",
                { value }
            );
        }

        await loadSettings();
        notify("Settings saved successfully.");

    } catch (error) {
        showError(error);
    }
});

async function initialize() {
    await loadSettings();
    await navigate("dashboard");
}

initialize().catch(showError);
