const $ = (id) => document.getElementById(id);

let currentMessage = null;
let previousScreen = "inbox";
let activeScreen = "inbox";

// API communication
async function api(path, method = "GET", body = null) {
    const options = {
        method,
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (body !== null) {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(path, options);

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));

        const detail = typeof error.detail === "string"
            ? error.detail
            : `Request failed (${response.status})`;

        throw new Error(detail);
    }

    return response.json();
}

// Status messages
function notify(message, error = false) {
    $("status").textContent = message;
    $("status").classList.toggle("error", error);
}

// Risk classification
function riskClass(level) {
    const value = String(level).toLowerCase();

    return ["high", "medium", "low"].includes(value)
        ? `risk-${value}`
        : "";
}

// Screen navigation
async function showScreen(name) {
    activeScreen = name;

    document.querySelectorAll(".screen").forEach(screen => {
        screen.classList.toggle("active", screen.id === name);
    });

    document.querySelectorAll(".bottom-nav button")
        .forEach(button => {
            button.classList.toggle(
                "selected",
                button.dataset.screen === name
            );
        });

    notify("");
    window.scrollTo(0, 0);

    try {
        if (name === "inbox") {
            await Promise.all([
                loadMessages("inbox"),
                loadStatistics(),
                loadProtectionStatus()
            ]);
        }

        if (name === "spam") {
            await loadMessages("spam");
        }

        if (name === "reports") {
            await loadReports();
        }

        if (name === "settings") {
            await loadSettings();
        }

    } catch (error) {
        notify(error.message, true);
    }
}

document.querySelectorAll("[data-screen]")
    .forEach(button => {
        button.addEventListener("click", () => {
            showScreen(button.dataset.screen);
        });
    });

// Load messages
async function loadMessages(folder) {
    const messages = await api(
        `/api/messages?folder=${folder}`
    );

    const container = $(`${folder}-list`);
    container.replaceChildren();

    if (messages.length === 0) {
        const empty = document.createElement("p");

        empty.className = "muted";
        empty.textContent = folder === "spam"
            ? "No flagged messages."
            : "Your inbox is empty.";

        container.appendChild(empty);
        return;
    }

    messages.forEach(message => {
        const card = document.createElement("button");
        card.className = "message-card";

        const sender = document.createElement("strong");
        sender.textContent = message.sender || "Unknown sender";

        const preview = document.createElement("p");
        preview.className = "message-preview";
        preview.textContent =
            String(message.message || "").slice(0, 100);

        const risk = document.createElement("span");
        risk.className = riskClass(message.risk_level);
        risk.textContent =
            `${message.risk_level} RISK · Score ${message.risk_score}`;

        card.append(sender, preview, risk);

        card.addEventListener("click", () => {
            openMessage(message.id, folder);
        });

        container.appendChild(card);
    });
}

// Dashboard statistics
async function loadStatistics() {
    const stats = await api("/api/statistics");

    $("total-count").textContent = stats.total;
    $("high-count").textContent = stats.high;
}

// Protection status
async function loadProtectionStatus() {
    const settings = await api("/api/settings");
    const enabled = settings.filtering !== "off";

    $("protection-status").textContent =
        enabled ? "● Protection: ON" : "● Protection: OFF";

    $("protection-status").style.color =
        enabled ? "#278447" : "#d93636";

    document.body.classList.toggle(
        "large-text",
        settings.large_text === "true"
    );
}

// Analyze a message
$("analyze-form").addEventListener("submit", async (event) => {
    event.preventDefault();

    const sender = $("sender").value.trim();
    const message = $("message").value.trim();
    const button = event.target.querySelector(
        'button[type="submit"]'
    );

    if (!sender || !message) {
        notify("Please enter a sender and message.", true);
        return;
    }

    button.disabled = true;
    notify("Analyzing message...");

    try {
        await api("/api/analyze", "POST", {
            sender,
            message
        });

        event.target.reset();

        await showScreen("inbox");

        notify(
            "Analysis completed. Check your inbox or spam folder."
        );

    } catch (error) {
        notify(error.message, true);

    } finally {
        button.disabled = false;
    }
});

// Message details
async function openMessage(id, source) {
    try {
        const message = await api(`/api/messages/${id}`);

        currentMessage = message;
        previousScreen = source;

        $("detail-sender").textContent =
            `Sender: ${message.sender}`;

        $("detail-risk").textContent =
            `Risk score: ${message.risk_score} (${message.risk_level} risk)`;

        $("detail-risk").className =
            riskClass(message.risk_level);

        $("detail-message").textContent = message.message;

        const indicators = $("detail-indicators");
        indicators.replaceChildren();

        const values = message.indicators || [];

        if (values.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No threat indicators detected.";
            indicators.appendChild(item);
        }

        values.forEach(indicator => {
            const item = document.createElement("li");

            item.textContent = String(indicator)
                .replace(/_/g, " ");

            indicators.appendChild(item);
        });

        $("detail-recommendation").textContent =
            message.recommendation || "Remain cautious.";

        $("unflag-button").hidden = !message.flagged;

        await showScreen("details");

    } catch (error) {
        notify(error.message, true);
    }
}

$("details-back").addEventListener("click", () => {
    showScreen(previousScreen);
});

// Report sender
$("report-button").addEventListener("click", async () => {
    if (!currentMessage) return;

    const confirmed = window.confirm(
        `Are you sure you want to report sender ${currentMessage.sender}?`
    );

    if (!confirmed) return;

    const button = $("report-button");
    button.disabled = true;

    try {
        await api(
            `/api/messages/${currentMessage.id}/report`,
            "POST",
            { reason: "Suspicious message" }
        );

        await openMessage(currentMessage.id, previousScreen);

        notify("Message successfully reported.");

    } catch (error) {
        notify(error.message, true);

    } finally {
        button.disabled = false;
    }
});

// Unflag message
$("unflag-button").addEventListener("click", async () => {
    if (!currentMessage) return;

    const confirmed = window.confirm(
        "Move this message out of the spam folder?"
    );

    if (!confirmed) return;

    const button = $("unflag-button");
    button.disabled = true;

    try {
        await api(
            `/api/messages/${currentMessage.id}/unflag`,
            "POST"
        );

        await showScreen("inbox");
        notify("Message successfully unflagged.");

    } catch (error) {
        notify(error.message, true);

    } finally {
        button.disabled = false;
    }
});

// Reports
async function loadReports() {
    const reports = await api("/api/reports");

    const container = $("reports-list");
    container.replaceChildren();

    if (!Array.isArray(reports)) {
        throw new Error("Unexpected reports response format.");
    }

    if (reports.length === 0) {
        container.textContent = "No reports submitted.";
        return;
    }

    reports.forEach(report => {
        const card = document.createElement("div");
        card.className = "panel message-list";

        const title = document.createElement("strong");
        title.textContent = report.sender
            ? `Reported sender: ${report.sender}`
            : `Report #${report.id || ""}`;

        const reason = document.createElement("p");
        reason.textContent =
            report.reason || "Suspicious message";

        card.append(title, reason);
        container.appendChild(card);
    });
}

// Load settings
async function loadSettings() {
    const settings = await api("/api/settings");

    document.querySelectorAll('input[name="filtering"]')
        .forEach(input => {
            input.checked = input.value === settings.filtering;
        });

    $("notifications").checked =
        settings.notifications === "true";

    $("large-text").checked =
        settings.large_text === "true";

    document.body.classList.toggle(
        "large-text",
        $("large-text").checked
    );
}

// Save settings
$("save-settings").addEventListener("click", async () => {
    const selected = document.querySelector(
        'input[name="filtering"]:checked'
    );

    if (!selected) {
        notify("Select a filtering option.", true);
        return;
    }

    const button = $("save-settings");
    button.disabled = true;

    try {
        const settings = {
            filtering: selected.value,
            notifications: String($("notifications").checked),
            large_text: String($("large-text").checked)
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
        notify(
            `Settings update incomplete: ${error.message}`,
            true
        );

    } finally {
        button.disabled = false;
    }
});

// Preview accessibility preference
$("large-text").addEventListener("change", () => {
    document.body.classList.toggle(
        "large-text",
        $("large-text").checked
    );
});

// Application initialization
showScreen("inbox");