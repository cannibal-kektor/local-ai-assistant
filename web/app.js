"use strict";

import { fetchEventSource, EventStreamContentType } from "@microsoft/fetch-event-source";

const state = {
  conversations: [],
  activeConversationId: null,
  isBusy: false,
  isStreaming: false,
  quota: null,
};

// Активная потоковая генерация: заполняются в начале sendMessage() и очищаются по её завершении.
let activeAbortController = null;
let activeGenerationId = null;

const CANCELLED_SUFFIX = "\n\n[Ответ остановлен.]";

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
const stopBtn = document.getElementById("stop-btn");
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

function isNavigationBlocked() {
  return state.isBusy || state.isStreaming;
}

function refreshControls() {
  const blocked = isNavigationBlocked();
  newConversationBtn.disabled = blocked;
  messageInputEl.disabled = blocked;
  for (const button of conversationListEl.querySelectorAll(".conversation-item")) {
    button.disabled = blocked;
  }
  sendBtn.hidden = state.isStreaming;
  sendBtn.disabled = state.isBusy;
  stopBtn.hidden = !state.isStreaming;
}

function setBusy(busy) {
  state.isBusy = busy;
  refreshControls();
}

function setStreaming(streaming) {
  state.isStreaming = streaming;
  refreshControls();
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
    button.disabled = isNavigationBlocked();
    button.addEventListener("click", () => {
      if (isNavigationBlocked() || conversation.id === state.activeConversationId) {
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

// Открывает POST SSE-поток ответа ассистента и передаёт именованные события в onEvent. Разбор
// протокола SSE полностью делегирован fetchEventSource.
// openWhenHidden отключает авто-обрыв при уходе со вкладки.
function requestMessageStream(conversationId, text, onEvent, signal) {
  return fetchEventSource(`/api/conversations/${conversationId}/messages/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content: text }),
    signal,
    openWhenHidden: true,
    async onopen(response) {
      if (response.ok && response.headers.get("content-type")?.startsWith(EventStreamContentType)) {
        return;
      }
      const body = await response.json().catch(() => null);
      const err = new Error(typeof body?.detail === "string" ? body.detail : GENERIC_NETWORK_ERROR);
      err.status = response.status;
      throw err;
    },
    onmessage(message) {
      let data = null;
      if (message.data) {
        try {
          data = JSON.parse(message.data);
        } catch {
          data = null;
        }
      }
      onEvent(message.event, data);
    },
    onerror(err) {
      throw err;
    },
  });
}

// Обрабатывает семантические события активной генерации и обновляет временный ответ ассистента.
async function consumeMessageStream(conversationId, text, assistantEl, signal) {
  let outcome = null;
  let errorMessage = GENERIC_NETWORK_ERROR;
  let assistantText = "";

  function onEvent(eventName, data) {
    if (eventName === "started") {
      activeGenerationId = data?.generation_id ?? null;
      stopBtn.disabled = !activeGenerationId;
    } else if (eventName === "delta") {
      generatingIndicatorEl.hidden = true;
      assistantText += data?.text ?? "";
      assistantEl.textContent = assistantText;
      scrollMessagesToBottom();
    } else if (eventName === "completed") {
      outcome = "completed";
    } else if (eventName === "cancelled") {
      outcome = "cancelled";
    } else if (eventName === "error") {
      outcome = "error";
      errorMessage = data?.message || GENERIC_NETWORK_ERROR;
    }
  }

  try {
    await requestMessageStream(conversationId, text, onEvent, signal);
  } catch (err) {
    if (signal.aborted || err.name === "AbortError") {
      return { outcome: "cancelled", errorMessage };
    }
    return { outcome: "error", errorMessage: err.message || GENERIC_NETWORK_ERROR, status: err.status };
  }

  if (outcome === null) {
    outcome = signal.aborted ? "cancelled" : "error";
  }
  return { outcome, errorMessage };
}


async function applyStreamResult(outcome, errorMessage, userEl, assistantEl) {
  if (outcome === "cancelled") {
    assistantEl.textContent = assistantEl.textContent
      ? `${assistantEl.textContent}${CANCELLED_SUFFIX}`
      : "Ответ остановлен.";
  } else if (outcome === "error") {
    userEl.remove();
    assistantEl.remove();
    if (messagesEl.querySelectorAll(".message").length === 0) {
      messagesEmptyEl.hidden = false;
    }
    showError(errorMessage);
  }

  if (outcome === "completed") {
    await loadConversations();
  }
  await fetchTokenUsage();
}

function cleanupStreamingState() {
  generatingIndicatorEl.hidden = true;
  activeAbortController = null;
  activeGenerationId = null;
  setStreaming(false);
}

async function sendMessage(text) {
  const conversationId = state.activeConversationId;
  hideError();
  hideDocumentUploadMessage();
  setStreaming(true);
  activeGenerationId = null;
  stopBtn.disabled = true; // до события started отменять на backend ещё нечего

  messagesEmptyEl.hidden = true;
  const userEl = createMessageElement("user", text);
  messagesEl.appendChild(userEl);
  const assistantEl = createMessageElement("assistant", "");
  messagesEl.appendChild(assistantEl);
  scrollMessagesToBottom();
  generatingIndicatorEl.hidden = false;

  messageInputEl.value = "";
  resizeMessageInput();

  const controller = new AbortController();
  activeAbortController = controller;

  const { outcome, errorMessage, status } = await consumeMessageStream(conversationId, text, assistantEl, controller.signal);
  if (status === 429) {
    await fetchTokenUsage();
  }
  cleanupStreamingState();

  await applyStreamResult(outcome, errorMessage, userEl, assistantEl);
  messageInputEl.focus();
}

// Останавливает активную генерацию после подтверждения отмены backend: локальный SSE-клиент
// обрывается только после подтверждённой (204) отмены — иначе (404/сетевая ошибка/иной статус)
// поток не трогаем и даём кнопке снова стать доступной для повтора, чтобы не выдать незавершённую
// отмену за успешную. Пока generation_id не получен от сервера (событие started), отменять на
// backend нечего
async function stopGeneration() {
  if (!state.isStreaming || !activeGenerationId) {
    return;
  }
  stopBtn.disabled = true;
  try {
    let cancelStatus = null;
    try {
      const cancelResp = await fetch(`/api/generations/${activeGenerationId}/cancel`, { method: "POST" });
      cancelStatus = cancelResp.status;
    } catch {
      cancelStatus = null;
    }
    if (cancelStatus === 204 && activeAbortController) {
      activeAbortController.abort();
    }
  } finally {
    stopBtn.disabled = false;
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
  if (isNavigationBlocked()) {
    return;
  }
  createConversation();
});

logoutBtn.addEventListener("click", () => {
  if (isNavigationBlocked()) {
    return;
  }
  logout();
});

stopBtn.addEventListener("click", () => {
  stopGeneration();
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
  if (isNavigationBlocked()) {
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
