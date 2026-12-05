(function () {
  const token = localStorage.getItem("cs26_token");
  if (token) window.location.replace("/dashboard");

  const form = document.getElementById("login-form");
  const errorBox = document.getElementById("login-error");
  const submit = document.getElementById("login-submit");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    document.querySelectorAll(".field-error").forEach((node) => node.textContent = "");
    errorBox.hidden = true;

    const username = form.username.value.trim();
    const password = form.password.value;
    let invalid = false;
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
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({username, password})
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
      submit.textContent = "Sign in";
    }
  });
})();
