import { readApiError } from "./apiError";

export const MAX_MESSAGE_LENGTH = 2000;

export const SUGGESTED_QUESTIONS = [
  "What documents do I need before I travel abroad for work?",
  "How can I check whether a recruitment agency is legitimate?",
  "What should I check before paying an agent?",
  "What can I do if an agent cheats me?",
];

export function parseServerDate(value) {
  if (!value) return null;

  let text = String(value);

  if (/^\d{4}-\d{2}-\d{2}T/.test(text) && !/(Z|[+-]\d{2}:?\d{2})$/.test(text)) {
    text += "Z";
  }

  const date = new Date(text);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatConversationDate(value) {
  const date = parseServerDate(value);
  if (!date) return "";

  return date.toLocaleString("en-GB", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function conversationLabel(item) {
  const title = item.title ? String(item.title).trim() : "";
  if (title) return title;

  const date = formatConversationDate(item.created_at);
  return date ? `Chat · ${date}` : `Chat #${item.id}`;
}

export function readServerMessage(message) {
  const role = message.role === "user" ? "user" : "assistant";

  return {
    id: `srv-${message.id}`,
    role,
    content: message.content ?? "",
    ...(role === "assistant" ? readExtras(message.extras) : {}),
  };
}

const asList = (value) => (Array.isArray(value) ? value : []);

function readSource(item) {
  if (typeof item === "string") return item.trim() || null;

  if (item && typeof item === "object") {
    const label =
      item.title || item.document_title || item.name || item.filename;
    return label ? String(label) : null;
  }

  return null;
}

export function readExtras(data) {
  const sources = asList(data?.sources).map(readSource).filter(Boolean);

  return {
    sources: [...new Set(sources)],
    jobs: asList(data?.jobs).filter((job) => job && job.id != null),
    agencies: asList(data?.agencies).filter((a) => a && a.id != null),
  };
}

export function buildQuestion({ initialQuestion, jobTitle, agencyName } = {}) {
  const question = String(initialQuestion || "").trim();
  if (!question) return "";

  let text = question;

  if (jobTitle) {
    text = `About the job "${jobTitle}": ${question}`;
  } else if (agencyName) {
    text = `About the recruitment agency "${agencyName}": ${question}`;
  }

  return text.slice(0, MAX_MESSAGE_LENGTH);
}

export function buildDraft({ initialQuestion, jobTitle, agencyName } = {}) {
  if (initialQuestion) return "";
  if (jobTitle) return `About the job "${jobTitle}": `;
  if (agencyName) return `About the recruitment agency "${agencyName}": `;
  return "";
}

export function describeSendError(err) {
  if (err?.response?.status === 404) {
    return "This conversation no longer exists. Start a new chat.";
  }

  if (!err?.response) {
    return err?.code === "ECONNABORTED"
      ? "The answer took too long. Please try again."
      : "Cannot reach the server. Check your connection and try again.";
  }

  return readApiError(err, "Jatri AI could not answer. Please try again.");
}