"use strict";

const state = {
  conversations: [],
  activeConversationId: null,
  isBusy: false,
  quota: null,
};

const conversationListEl = document.getElementById("conversation-list");
const conversationListEmptyEl = document.getElementById("conversation-list-empty");
const newConversationBtn = document.getElementById("new-conversation-btn");
const messagesEl = document.getElementById("messages");
const messagesEmptyEl = document.getElementById("messages-empty");
const messagesLoadingEl = document.getElementById("messages-loading");
const generatingIndicatorEl = document.getElementById("generating-indicator");
const messageFormEl = document.getElementById("message-form");
const messageInputEl = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const errorEl = document.getElementById("chat-error");
const logoutBtn = document.getElementById("logout-btn");
const quotaPercentEl = document.getElementById("quota-percent");
const quotaAbsoluteEl = document.getElementById("quota-absolute");
const quotaResetEl = document.getElementById("quota-reset");
const documentFileInputEl = document.getElementById("document-file-input");
const uploadDocumentBtn = document.getElementById("upload-document-btn");
const documentUploadMessageEl = document.getElementById("document-upload-message");

let quotaCountdownTimer = null;

const dateLabelFormatter = new Intl.DateTimeFormat("ru-RU", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

const GENERIC_NETWORK_ERROR = "Не удалось связаться с сервером. Проверьте соединение и попробуйте снова.";

async function apiRequest(path, options) {
    const response = await fetch(path, options).catch(() => {
        throw new Error(GENERIC_NETWORK_ERROR);
    });

    const body = await response.json().catch(() => null);

    if (!response.ok) {
        const err = new Error(typeof body?.detail === "string" ? body.detail : GENERIC_NETWORK_ERROR);
        err.status = response.status;
        throw err;
    }

    return body;
}

function formatConversationLabel(createdAtIso) {
  const date = new Date(createdAtIso);
  return `Диалог от ${dateLabelFormatter.format(date)}`;
}

function showError(message) {
  errorEl.textContent = message;
  errorEl.hidden = false;
}

function hideError() {
  errorEl.hidden = true;
  errorEl.textContent = "";
}

function setBusy(busy) {
  state.isBusy = busy;
  newConversationBtn.disabled = busy;
  sendBtn.disabled = busy;
  messageInputEl.disabled = busy;
  for (const button of conversationListEl.querySelectorAll(".conversation-item")) {
    button.disabled = busy;
  }
}

function renderConversationList() {
  const items = state.conversations.map((conversation) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "conversation-item";
    if (conversation.id === state.activeConversationId) {
      button.classList.add("is-active");
    }
    button.textContent = formatConversationLabel(conversation.created_at);
    button.disabled = state.isBusy;
    button.addEventListener("click", () => {
      if (state.isBusy || conversation.id === state.activeConversationId) {
        return;
      }
      selectConversation(conversation.id);
    });
    return button;
  });

  conversationListEmptyEl.hidden = state.conversations.length > 0;
  conversationListEl.replaceChildren(conversationListEmptyEl, ...items);
}

function createMessageElement(role, content) {
    const message = document.createElement("div");
    message.className = `message message--${role}`;
    message.textContent = content;
    return message;
}

function renderMessages(messages) {
  const items = messages.map((message) => createMessageElement(message.role, message.content));
  messagesEmptyEl.hidden = messages.length > 0;
  messagesEl.replaceChildren(messagesEmptyEl, ...items);
  scrollMessagesToBottom();
}

function appendMessage(role, content) {
  messagesEmptyEl.hidden = true;
  messagesEl.appendChild(createMessageElement(role, content));
  scrollMessagesToBottom();
}

function scrollMessagesToBottom() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

async function fetchTokenUsage() {
  try {
    const quota = await apiRequest("/api/token-usage");
    state.quota = quota;
    renderQuota();
    scheduleQuotaCountdown();
  } catch (err) {
  }
}

function renderQuota() {
  if (!state.quota) {
    return;
  }
  const { limit, remaining, remaining_percent: remainingPercent } = state.quota;
  quotaPercentEl.textContent = `Токены: ${Math.round(remainingPercent)}% осталось`;
  quotaAbsoluteEl.textContent = `${remaining} из ${limit}`;
  renderQuotaCountdown(quotaRemainingMs());
}

function quotaRemainingMs() {
  const resetAt = new Date(state.quota.reset_at).getTime();
  return Math.max(resetAt - Date.now(), 0);
}

function renderQuotaCountdown(remainingMs) {
  const totalSeconds = Math.floor(remainingMs / 1000);
  const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, "0");
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  quotaResetEl.textContent = `Сброс через ${minutes}:${seconds}`;
}

function scheduleQuotaCountdown() {
  if (quotaCountdownTimer) {
    clearInterval(quotaCountdownTimer);
  }
  quotaCountdownTimer = setInterval(() => {
    const remainingMs = quotaRemainingMs();
    renderQuotaCountdown(remainingMs);
    if (remainingMs <= 0) {
      clearInterval(quotaCountdownTimer);
      quotaCountdownTimer = null;
      fetchTokenUsage();
    }
  }, 1000);
}

async function loadConversations() {
  const conversations = await apiRequest("/api/conversations");
  state.conversations = conversations;
  renderConversationList();
  return conversations;
}

async function selectConversation(conversationId) {
  state.activeConversationId = conversationId;
  renderConversationList();
  messagesEmptyEl.hidden = true;
  messagesLoadingEl.hidden = false;
  messagesEl.replaceChildren(messagesEmptyEl, messagesLoadingEl);
  hideError();
  setBusy(true);
  try {
    const data = await apiRequest(`/api/conversations/${conversationId}/messages`);
    renderMessages(data.messages);
  } catch (err) {
    showError(err.message);
  } finally {
    messagesLoadingEl.hidden = true;
    setBusy(false);
  }
}

async function createConversation() {
  hideError();
  setBusy(true);
  try {
    const conversation = await apiRequest("/api/conversations", { method: "POST" });
    await loadConversations();
    state.activeConversationId = conversation.id;
    renderConversationList();
    renderMessages([]);
  } catch (err) {
    showError(err.message);
  } finally {
    setBusy(false);
    messageInputEl.focus();
  }
}

async function sendMessage(text) {
  const conversationId = state.activeConversationId;
  hideError();
  setBusy(true);
  hideDocumentUploadMessage();
  generatingIndicatorEl.hidden = false;
  try {
    const result = await apiRequest(`/api/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: text }),
    });
    appendMessage(result.user_message.role, result.user_message.content);
    appendMessage(result.assistant_message.role, result.assistant_message.content);
    messageInputEl.value = "";
    resizeMessageInput();

    await loadConversations();
    await fetchTokenUsage();
  } catch (err) {
    showError(err.message);
    if (err.status === 429) {
      await fetchTokenUsage();
    }
  } finally {
    generatingIndicatorEl.hidden = true;
    setBusy(false);
    messageInputEl.focus();
  }
}

function resizeMessageInput() {
  messageInputEl.style.height = "auto";
  messageInputEl.style.height = `${messageInputEl.scrollHeight}px`;
}

function showDocumentUploadMessage(message, variant) {
  documentUploadMessageEl.textContent = message;
  documentUploadMessageEl.className = `banner banner--${variant}`;
  documentUploadMessageEl.hidden = false;
}

function hideDocumentUploadMessage() {
  documentUploadMessageEl.hidden = true;
  documentUploadMessageEl.textContent = "";
}

async function uploadDocument(file) {
  hideDocumentUploadMessage();
  uploadDocumentBtn.disabled = true;
  const originalLabel = uploadDocumentBtn.textContent;
  uploadDocumentBtn.textContent = "Загрузка...";
  try {
    const formData = new FormData();
    formData.append("file", file);
    const result = await apiRequest("/api/documents/upload", { method: "POST", body: formData });
    showDocumentUploadMessage(`Документ загружен. Создано фрагментов: ${result.chunks_count}.`, "success");
  } catch (err) {
    showDocumentUploadMessage(err.message, "error");
  } finally {
    uploadDocumentBtn.disabled = false;
    uploadDocumentBtn.textContent = originalLabel;
    documentFileInputEl.value = "";
  }
}

async function logout() {
  hideError();
  setBusy(true);
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
    window.location.href = "/login";
  } catch (err) {
    showError(err.message);
    setBusy(false);
  }
}

newConversationBtn.addEventListener("click", () => {
  if (state.isBusy) {
    return;
  }
  createConversation();
});

logoutBtn.addEventListener("click", () => {
  if (state.isBusy) {
    return;
  }
  logout();
});

uploadDocumentBtn.addEventListener("click", () => {
  if (uploadDocumentBtn.disabled) {
    return;
  }
  documentFileInputEl.click();
});

documentFileInputEl.addEventListener("change", () => {
  const file = documentFileInputEl.files[0];
  if (!file) {
    return;
  }
  uploadDocument(file);
});

messageFormEl.addEventListener("submit", (event) => {
  event.preventDefault();
  if (state.isBusy) {
    return;
  }
  const text = messageInputEl.value.trim();
  if (!text) {
    return;
  }
  sendMessage(text);
});

messageInputEl.addEventListener("input", resizeMessageInput);

messageInputEl.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    messageFormEl.requestSubmit();
  }
});

async function init() {
  setBusy(true);
  try {
    const conversations = await loadConversations();
    if (conversations.length > 0) {
      await selectConversation(conversations[0].id);
    } else {
      await createConversation();
    }
    await fetchTokenUsage();
  } catch (err) {
    showError(err.message);
    setBusy(false);
  }
}

init();
