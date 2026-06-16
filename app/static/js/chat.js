const token = localStorage.getItem("access_token");

const userName = document.getElementById("userName");
const userEmail = document.getElementById("userEmail");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const chatMessages = document.getElementById("chatMessages");
const historyList = document.getElementById("historyList");
const historyCount = document.getElementById("historyCount");
const refreshHistoryBtn = document.getElementById("refreshHistoryBtn");
const newChatBtn = document.getElementById("newChatBtn");
const streamBtn = document.getElementById("streamBtn");

if (!token) {
    window.location.href = "/login";
}

function authHeaders() {
    return {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
    };
}

async function parseError(response) {
    try {
        const data = await response.json();

        if (Array.isArray(data.detail)) {
            return data.detail.map((item) => item.msg).join(", ");
        }

        return data.detail || "Something went wrong.";
    } catch {
        return "Something went wrong.";
    }
}

function clearEmptyState() {
    const emptyState = document.querySelector(".empty-state");

    if (emptyState) {
        emptyState.remove();
    }
}

function addMessage(role, text) {
    clearEmptyState();

    const message = document.createElement("div");
    message.className = `message-bubble ${role}`;

    const label = document.createElement("span");
    label.className = "bubble-label";
    label.textContent = role === "user" ? "You" : "AI";

    const content = document.createElement("p");
    content.textContent = text;

    message.appendChild(label);
    message.appendChild(content);

    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return content;
}

function addSystemMessage(text) {
    clearEmptyState();

    const message = document.createElement("div");
    message.className = "system-message";
    message.textContent = text;

    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function loadCurrentUser() {
    try {
        const response = await fetch("/auth/me", {
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });

        if (!response.ok) {
            localStorage.removeItem("access_token");
            window.location.href = "/login";
            return;
        }

        const user = await response.json();

        userName.textContent = `${user.first_name} ${user.last_name}`;
        userEmail.textContent = user.email;
    } catch {
        userName.textContent = "Session error";
        userEmail.textContent = "Please login again";
    }
}

async function loadHistory() {
    historyList.innerHTML = `<p class="muted">Loading history...</p>`;

    try {
        const response = await fetch("/chat/history?limit=50", {
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });

        if (!response.ok) {
            historyList.innerHTML = `<p class="muted">Could not load history.</p>`;
            return;
        }

        const chats = await response.json();

        historyCount.textContent = chats.length;

        if (chats.length === 0) {
            historyList.innerHTML = `<p class="muted">No chats yet.</p>`;
            return;
        }

        historyList.innerHTML = "";

        chats.forEach((chat) => {
            const item = document.createElement("div");
            item.className = "history-item";

            const title = document.createElement("p");
            title.className = "history-title";
            title.textContent = chat.user_message.slice(0, 70);

            const date = document.createElement("span");
            date.className = "history-date";
            date.textContent = new Date(chat.created_at).toLocaleString();

            const actions = document.createElement("div");
            actions.className = "history-actions";

            const openBtn = document.createElement("button");
            openBtn.textContent = "Open";
            openBtn.className = "tiny-btn";
            openBtn.addEventListener("click", () => {
                chatMessages.innerHTML = "";
                addMessage("user", chat.user_message);
                addMessage("ai", chat.ai_response);
            });

            const deleteBtn = document.createElement("button");
            deleteBtn.textContent = "Delete";
            deleteBtn.className = "tiny-btn danger";
            deleteBtn.addEventListener("click", () => deleteChat(chat.id));

            actions.appendChild(openBtn);
            actions.appendChild(deleteBtn);

            item.appendChild(title);
            item.appendChild(date);
            item.appendChild(actions);

            historyList.appendChild(item);
        });
    } catch {
        historyList.innerHTML = `<p class="muted">Network error.</p>`;
    }
}

async function deleteChat(chatId) {
    const confirmed = confirm("Delete this chat?");

    if (!confirmed) return;

    try {
        const response = await fetch(`/chat/${chatId}`, {
            method: "DELETE",
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });

        if (!response.ok) {
            alert("Could not delete chat.");
            return;
        }

        await loadHistory();
    } catch {
        alert("Network error.");
    }
}

async function sendNormalMessage(message) {
    addMessage("user", message);
    const aiBubble = addMessage("ai", "Thinking...");

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ message }),
        });

        if (!response.ok) {
            const error = await parseError(response);
            aiBubble.textContent = error;
            return;
        }

        const data = await response.json();

        aiBubble.textContent = data.ai_response;

        await loadHistory();
    } catch {
        aiBubble.textContent = "Network error. Please try again.";
    }
}

async function sendStreamingMessage(message) {
    addMessage("user", message);
    const aiBubble = addMessage("ai", "");

    try {
        const response = await fetch("/chat/stream", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ message }),
        });

        if (!response.ok || !response.body) {
            const error = await parseError(response);
            aiBubble.textContent = error;
            return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        let buffer = "";

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const events = buffer.split("\n\n");
            buffer = events.pop();

            for (const eventBlock of events) {
                const lines = eventBlock.split("\n");

                for (const line of lines) {
                    if (!line.startsWith("data: ")) continue;

                    const jsonText = line.replace("data: ", "").trim();

                    try {
                        const data = JSON.parse(jsonText);

                        if (data.delta) {
                            aiBubble.textContent += data.delta;
                            chatMessages.scrollTop = chatMessages.scrollHeight;
                        }

                        if (data.error) {
                            aiBubble.textContent = data.error;
                        }
                    } catch {
                        // Ignore malformed stream chunks.
                    }
                }
            }
        }

        await loadHistory();
    } catch {
        aiBubble.textContent = "Streaming failed. Please try again.";
    }
}

if (chatForm) {
    chatForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const message = messageInput.value.trim();

        if (!message) return;

        messageInput.value = "";

        await sendNormalMessage(message);
    });
}

if (streamBtn) {
    streamBtn.addEventListener("click", async () => {
        const message = messageInput.value.trim();

        if (!message) return;

        messageInput.value = "";

        await sendStreamingMessage(message);
    });
}

if (refreshHistoryBtn) {
    refreshHistoryBtn.addEventListener("click", loadHistory);
}

if (newChatBtn) {
    newChatBtn.addEventListener("click", () => {
        chatMessages.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">✨</div>
                <h2>Ask anything</h2>
                <p>Your AI assistant is ready for a new conversation.</p>
            </div>
        `;
    });
}

loadCurrentUser();
loadHistory();