const API = "https://taskflow-1-vnjk.onrender.com/api";

const messageBox = document.getElementById("message");

function showMessage(message, isError = true) {
  messageBox.textContent = message;
  messageBox.className = isError ? "message error" : "message success";
}

const registerForm = document.getElementById("registerForm");
if (registerForm) {
  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      username: document.getElementById("username").value.trim(),
      email: document.getElementById("email").value.trim(),
      password: document.getElementById("password").value
    };

    try {
      const response = await fetch(`${API}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) return showMessage(result.error || "Registration failed");
      showMessage("Registration successful! Redirecting to login...", false);
      setTimeout(() => window.location.href = "login.html", 900);
    } catch {
      showMessage("Cannot connect to server. Start the backend first.");
    }
  });
}

const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      email: document.getElementById("email").value.trim(),
      password: document.getElementById("password").value
    };

    try {
      const response = await fetch(`${API}/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) return showMessage(result.error || "Login failed");
      showMessage("Login successful! Opening dashboard...", false);
      setTimeout(() => window.location.href = "index.html", 500);
    } catch {
      showMessage("Cannot connect to server. Start the backend first.");
    }
  });
}
