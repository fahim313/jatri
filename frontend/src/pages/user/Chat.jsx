import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { History, Plus } from "lucide-react";

import ChatInput from "../../components/chat/ChatInput";
import ConversationList from "../../components/chat/ConversationList";
import MessageBubble, {
  ThinkingBubble,
} from "../../components/chat/MessageBubble";
import ConfirmDialog from "../../components/admin/ConfirmDialog";
import {
  sendChatMessage,
  getConversations,
  getConversationMessages,
  deleteConversation,
} from "../../services/chatService";
import {
  MAX_MESSAGE_LENGTH,
  SUGGESTED_QUESTIONS,
  buildDraft,
  buildQuestion,
  conversationLabel,
  describeSendError,
  readExtras,
  readServerMessage,
} from "../../utils/chat";
import {
  readApiError,
  getRetryAfterSeconds,
} from "../../utils/apiError";

const LIST_PAGE = 20;
const MESSAGE_PAGE = 100;

async function fetchRecentMessages(conversationId) {
  const first = await getConversationMessages(conversationId, {
    limit: MESSAGE_PAGE,
    offset: 0,
  });

  const total = first.total ?? first.items.length;

  if (total <= MESSAGE_PAGE) {
    return { items: first.items, hidden: 0 };
  }

  const offset = total - MESSAGE_PAGE;
  const last = await getConversationMessages(conversationId, {
    limit: MESSAGE_PAGE,
    offset,
  });

  return { items: last.items, hidden: offset };
}

function Chat() {
  const location = useLocation();
  const navigate = useNavigate();

  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [hiddenCount, setHiddenCount] = useState(0);
  const [threadLoading, setThreadLoading] = useState(false);
  const [threadError, setThreadError] = useState("");
  const [sending, setSending] = useState(false);
  const [draft, setDraft] = useState(() => buildDraft(location.state || {}));

  const [historyOpen, setHistoryOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [notice, setNotice] = useState(null);
  const [retryAfter, setRetryAfter] = useState(0);

  const [listReload, setListReload] = useState(0);
  const [list, setList] = useState({ key: null, items: [], total: 0, error: "" });
  const [loadingMore, setLoadingMore] = useState(false);

  const sendingRef = useRef(false);
  const openRequestRef = useRef(0);
  const localCounterRef = useRef(0);
  const bottomRef = useRef(null);

  const loadingList = list.key !== listReload;

  useEffect(() => {
    if (retryAfter <= 0) return undefined;

    const timer = setTimeout(() => {
      setRetryAfter((current) => Math.max(0, current - 1));
    }, 1000);

    return () => clearTimeout(timer);
  }, [retryAfter]);

  useEffect(() => {
    let ignore = false;

    const load = async () => {
      try {
        const data = await getConversations({ limit: LIST_PAGE, offset: 0 });

        if (!ignore) {
          setList({
            key: listReload,
            items: data.items ?? [],
            total: data.total ?? 0,
            error: "",
          });
        }
      } catch (err) {
        console.error("Failed to load conversations:", err);

        if (!ignore) {
          setList({
            key: listReload,
            items: [],
            total: 0,
            error: readApiError(err, "Unable to load conversations."),
          });
        }
      }
    };

    load();

    return () => {
      ignore = true;
    };
  }, [listReload]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  const nextLocalId = () => {
    localCounterRef.current += 1;
    return `local-${localCounterRef.current}`;
  };

  const refreshListSilently = async () => {
    try {
      const data = await getConversations({ limit: LIST_PAGE, offset: 0 });

      setList((prev) => ({
        ...prev,
        items: data.items ?? [],
        total: data.total ?? 0,
        error: "",
      }));
    } catch (err) {
      console.error("Failed to refresh conversations:", err);
    }
  };

  const loadThread = async (conversationId) => {
    const token = ++openRequestRef.current;

    setActiveId(conversationId);
    setMessages([]);
    setHiddenCount(0);
    setThreadError("");
    setThreadLoading(true);

    try {
      const { items, hidden } = await fetchRecentMessages(conversationId);

      if (token !== openRequestRef.current) return;

      setMessages(items.map(readServerMessage));
      setHiddenCount(hidden);
    } catch (err) {
      if (token !== openRequestRef.current) return;

      console.error("Failed to load conversation:", err);
      setThreadError(readApiError(err, "Unable to load this conversation."));
    } finally {
      if (token === openRequestRef.current) setThreadLoading(false);
    }
  };

  const openConversation = (conversationId) => {
    setHistoryOpen(false);

    if (sendingRef.current || conversationId === activeId) return;

    loadThread(conversationId);
  };

  const startNewChat = () => {
    setHistoryOpen(false);

    if (sendingRef.current) return;

    openRequestRef.current += 1;
    setActiveId(null);
    setMessages([]);
    setHiddenCount(0);
    setThreadError("");
    setThreadLoading(false);
    setDraft("");
  };

  const send = async (rawText, { fromDraft = false } = {}) => {
    const content = String(rawText ?? "").trim();

    if (
      !content ||
      content.length > MAX_MESSAGE_LENGTH ||
      sendingRef.current ||
      threadLoading ||
      retryAfter > 0
    ) {
      return;
    }

    sendingRef.current = true;
    setSending(true);
    setNotice(null);

    if (fromDraft) setDraft("");

    const localId = nextLocalId();

    setMessages((prev) => [
      ...prev.filter((m) => !m.failed),
      { id: localId, role: "user", content },
    ]);

    try {
      const data = await sendChatMessage({
        content,
        conversationId: activeId,
      });

      const isNewConversation = activeId === null;

      setActiveId(data.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: nextLocalId(),
          role: "assistant",
          content: data.reply ?? "",
          ...readExtras(data),
        },
      ]);

      if (isNewConversation) refreshListSilently();
    } catch (err) {
      console.error("Failed to send message:", err);

      if (err?.response?.status === 429) {
        const seconds = getRetryAfterSeconds(err);

        if (seconds !== null) {
          setRetryAfter(seconds);
        }

        setNotice({
          type: "error",
          text: "Too many chat requests. Please wait before sending another message.",
        });
      }

      setMessages((prev) =>
        prev.map((m) =>
          m.id === localId
            ? { ...m, failed: true, error: describeSendError(err) }
            : m
        )
      );
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  };

  const initialSentRef = useRef(false);

  useEffect(() => {
    const intent = location.state;
    if (!intent?.initialQuestion) return undefined;

    const timer = setTimeout(() => {
      if (initialSentRef.current) return;
      initialSentRef.current = true;

      navigate(location.pathname, { replace: true, state: null });
      send(buildQuestion(intent));
    }, 0);

    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.state]);

  const retryMessage = (message) => {
    send(message.content);
  };

  const runDelete = async () => {
    const target = confirmDelete;
    if (!target) return;

    setConfirmDelete(null);

    try {
      await deleteConversation(target.id);

      setList((prev) => ({
        ...prev,
        items: prev.items.filter((item) => item.id !== target.id),
        total: Math.max(0, prev.total - 1),
      }));

      if (target.id === activeId) startNewChat();

      setNotice({ type: "success", text: "Conversation deleted." });
    } catch (err) {
      console.error("Failed to delete conversation:", err);

      setNotice({
        type: "error",
        text: readApiError(err, "Unable to delete this conversation."),
      });
    }
  };

  const loadMore = async () => {
    setLoadingMore(true);

    try {
      const data = await getConversations({
        limit: LIST_PAGE,
        offset: list.items.length,
      });

      setList((prev) => {
        const seen = new Set(prev.items.map((item) => item.id));
        const fresh = (data.items ?? []).filter((item) => !seen.has(item.id));

        return {
          ...prev,
          items: [...prev.items, ...fresh],
          total: data.total ?? prev.total,
        };
      });
    } catch (err) {
      console.error("Failed to load more conversations:", err);

      setNotice({
        type: "error",
        text: readApiError(err, "Unable to load more conversations."),
      });
    } finally {
      setLoadingMore(false);
    }
  };

  const listProps = {
    items: list.items,
    total: list.total,
    activeId,
    loading: loadingList,
    error: list.error,
    loadingMore,
    disabled: sending,
    onSelect: openConversation,
    onNew: startNewChat,
    onDelete: setConfirmDelete,
    onLoadMore: loadMore,
    onRetry: () => setListReload((k) => k + 1),
  };

  const showEmpty =
    !threadLoading && !threadError && messages.length === 0 && !sending;

  return (
    <div className="flex min-h-0 flex-1">
      {historyOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden"
          onClick={() => setHistoryOpen(false)}
          aria-hidden="true"
        />
      )}

      <aside
        className={`${
          historyOpen ? "fixed inset-y-0 left-0 z-50 flex" : "hidden"
        } w-72 flex-col border-r border-white/10 bg-zinc-950 md:static md:z-auto md:flex md:shrink-0`}
      >
        <ConversationList
          {...listProps}
          onClose={() => setHistoryOpen(false)}
        />
      </aside>

      <section className="flex min-h-0 min-w-0 flex-1 flex-col">
        <div className="flex items-center justify-between gap-3 border-b border-white/10 px-4 py-2.5 md:hidden">
          <button
            type="button"
            onClick={() => setHistoryOpen(true)}
            className="inline-flex items-center gap-2 rounded-md px-2 py-1.5 text-sm text-zinc-300 transition hover:bg-white/10 hover:text-white"
          >
            <History size={17} />
            History
          </button>

          <button
            type="button"
            onClick={startNewChat}
            disabled={sending}
            className="inline-flex items-center gap-1.5 rounded-md px-2 py-1.5 text-sm text-zinc-300 transition hover:bg-white/10 hover:text-white disabled:opacity-50"
          >
            <Plus size={17} />
            New chat
          </button>
        </div>

        {notice && (
          <div
            role={notice.type === "error" ? "alert" : "status"}
            className={`mx-4 mt-3 flex items-start justify-between gap-4 rounded-md border px-4 py-2.5 text-sm md:mx-6 ${
              notice.type === "error"
                ? "border-red-500/30 bg-red-500/10 text-red-300"
                : "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
            }`}
          >
            <span>
              {notice.text}
              {retryAfter > 0 && (
                <span className="ml-1">
                  You can send another message in {retryAfter}s.
                </span>
              )}
            </span>
            <button
              type="button"
              onClick={() => setNotice(null)}
              className="shrink-0 text-xs font-medium underline underline-offset-4"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-3xl px-4 py-6 md:px-6">
            {threadLoading ? (
              <p className="py-20 text-center text-sm text-zinc-500">
                Loading conversation…
              </p>
            ) : threadError ? (
              <div className="py-20 text-center">
                <p className="text-sm text-red-400">{threadError}</p>
                <button
                  type="button"
                  onClick={() => loadThread(activeId)}
                  className="mt-4 text-sm text-white underline underline-offset-4"
                >
                  Try again
                </button>
              </div>
            ) : showEmpty ? (
              <div className="flex min-h-[50vh] flex-col justify-center">
                <h1 className="text-2xl font-semibold text-white">
                  Ask Jatri AI
                </h1>
                <p className="mt-2 max-w-xl text-sm leading-6 text-zinc-400">
                  Ask about migration rules, documents, recruitment agencies
                  and costs. Write your question in your own words.
                </p>

                <ul className="mt-8 space-y-2">
                  {SUGGESTED_QUESTIONS.map((question) => (
                    <li key={question}>
                      <button
                        type="button"
                        onClick={() => send(question)}
                        disabled={retryAfter > 0}
                        className="w-full rounded-md border border-white/10 bg-zinc-900 px-4 py-3 text-left text-sm text-zinc-300 transition hover:border-white/25 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {question}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="space-y-5">
                {hiddenCount > 0 && (
                  <p className="text-center text-xs text-zinc-500">
                    {hiddenCount} earlier message
                    {hiddenCount === 1 ? " is" : "s are"} not shown.
                  </p>
                )}

                {messages.map((message) => (
                  <MessageBubble
                    key={message.id}
                    message={message}
                    onRetry={retryMessage}
                  />
                ))}

                {sending && <ThinkingBubble />}

                <div ref={bottomRef} />
              </div>
            )}
          </div>
        </div>

        <ChatInput
          value={draft}
          onChange={setDraft}
          onSubmit={() => send(draft, { fromDraft: true })}
          sending={sending}
          disabled={threadLoading || retryAfter > 0}
          cooldownSeconds={retryAfter}
        />
      </section>

      {confirmDelete && (
        <ConfirmDialog
          title="Delete this conversation?"
          confirmLabel="Delete"
          danger
          onConfirm={runDelete}
          onCancel={() => setConfirmDelete(null)}
        >
          <p>
            <span className="font-medium text-zinc-200">
              {conversationLabel(confirmDelete)}
            </span>{" "}
            and all its messages will be permanently deleted.
          </p>
        </ConfirmDialog>
      )}
    </div>
  );
}

export default Chat;
