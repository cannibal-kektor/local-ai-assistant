"use strict";

const loginFormEl = document.getElementById("login-form");
const usernameInputEl = document.getElementById("username-input");
const passwordInputEl = document.getElementById("password-input");
const loginBtn = document.getElementById("login-btn");
const errorEl = document.getElementById("login-error");

const GENERIC_NETWORK_ERROR = "Не удалось связаться с сервером. Проверьте соединение и попробуйте снова.";

function showError(message) {
  errorEl.textContent = message;
  errorEl.hidden = false;
}

function hideError() {
  errorEl.hidden = true;
  errorEl.textContent = "";
}

async function login(username, password) {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  }).catch(() => {
    throw new Error(GENERIC_NETWORK_ERROR);
  });

  const body = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(typeof body?.detail === "string" ? body.detail : GENERIC_NETWORK_ERROR);
  }
}

loginFormEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError();
  loginBtn.disabled = true;
  try {
    await login(usernameInputEl.value, passwordInputEl.value);
    window.location.href = "/";
  } catch (err) {
    showError(err.message);
  } finally {
    loginBtn.disabled = false;
  }
});
