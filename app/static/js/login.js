(function () {
  const token = localStorage.getItem("cs26_token");
  const form = document.getElementById("login-form");
  const errorBox = document.getElementById("login-error");
  const submit = document.getElementById("login-submit");
  const modeButton = document.getElementById("auth-mode");
  const nameField = document.getElementById("name-field");
  let registering = false;

  if (token) {
    fetch("/api/auth/me", {
      headers: {Authorization: `Bearer ${token}`}
    }).then((response) => {
      if (response.ok) {
        window.location.replace("/dashboard");
        return;
      }
      if ([401, 404, 422].includes(response.status)) {
        localStorage.removeItem("cs26_token");
        localStorage.removeItem("cs26_user");
        return;
      }
      throw new Error("Unable to verify your saved session. Please try signing in.");
    }).catch((error) => {
      errorBox.textContent = error.message || "Unable to verify your saved session. Please try signing in.";
      errorBox.hidden = false;
    });
  }

  modeButton.addEventListener("click", () => {
    registering = !registering;
    nameField.hidden = !registering;
    submit.textContent = registering ? "Create account" : "Sign in";
    modeButton.textContent = registering ? "Use an existing account" : "Create a member account";
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    document.querySelectorAll(".field-error").forEach((node) => node.textContent = "");
    errorBox.hidden = true;

    const username = form.username.value.trim();
    const password = form.password.value;
    const name = form.name.value.trim();
    let invalid = false;
    if (registering && !name) {
      document.querySelector('[data-error-for="name"]').textContent = "Enter your full name.";
      invalid = true;
    }
    if (!username) {
      document.querySelector('[data-error-for="username"]').textContent = "Enter your username.";
      invalid = true;
    }
    if (!password) {
      document.querySelector('[data-error-for="password"]').textContent = "Enter your password.";
      invalid = true;
    }
    if (invalid) return;

    submit.disabled = true;
    submit.textContent = "Signing in…";
    try {
      const endpoint = registering ? "/api/auth/register" : "/api/auth/login";
      const body = registering ? {name, username, password} : {username, password};
      const response = await fetch(endpoint, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error?.message || "Unable to sign in.");
      localStorage.setItem("cs26_token", payload.data.access_token);
      localStorage.setItem("cs26_user", JSON.stringify(payload.data.user));
      window.location.replace("/dashboard");
    } catch (error) {
      errorBox.textContent = error.message || "The server is unavailable. Please try again.";
      errorBox.hidden = false;
    } finally {
      submit.disabled = false;
      submit.textContent = registering ? "Create account" : "Sign in";
    }
  });
})();
