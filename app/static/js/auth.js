const registerForm = document.getElementById("registerForm");
const loginForm = document.getElementById("loginForm");
const messageBox = document.getElementById("message");

function showMessage(text, type = "error") {
    if (!messageBox) return;

    messageBox.textContent = text;
    messageBox.className = `message ${type}`;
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

if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        showMessage("Creating your account...", "info");

        const payload = {
            first_name: document.getElementById("first_name").value.trim(),
            last_name: document.getElementById("last_name").value.trim(),
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
        };

        try {
            const response = await fetch("/auth/register", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                const error = await parseError(response);
                showMessage(error, "error");
                return;
            }

            showMessage("Account created successfully. Redirecting to login...", "success");

            setTimeout(() => {
                window.location.href = "/login";
            }, 800);
        } catch (error) {
            showMessage("Network error. Please try again.", "error");
        }
    });
}

if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        showMessage("Logging in...", "info");

        const payload = {
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
        };

        try {
            const response = await fetch("/auth/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                const error = await parseError(response);
                showMessage(error, "error");
                return;
            }

            const data = await response.json();

            localStorage.setItem("access_token", data.access_token);

            showMessage("Login successful. Opening dashboard...", "success");

            setTimeout(() => {
                window.location.href = "/dashboard";
            }, 500);
        } catch (error) {
            showMessage("Network error. Please try again.", "error");
        }
    });
}