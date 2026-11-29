import api from "./api";

const SEND_TIMEOUT_MS = 120000;

export const sendChatMessage = async ({ content, conversationId }) => {
  const response = await api.post(
    "/chat/",
    { content, conversation_id: conversationId ?? null },
    { timeout: SEND_TIMEOUT_MS }
  );

  return response.data;
};

export const getConversations = async ({ limit = 20, offset = 0 } = {}) => {
  const response = await api.get("/chat/conversations/", {
    params: { limit, offset },
  });

  return response.data;
};

export const getConversationMessages = async (
  conversationId,
  { limit = 100, offset = 0 } = {}
) => {
  const response = await api.get(
    `/chat/conversations/${conversationId}/messages/`,
    { params: { limit, offset } }
  );

  return response.data;
};

export const deleteConversation = async (conversationId) => {
  const response = await api.delete(`/chat/conversations/${conversationId}/`);
  return response.data;
};