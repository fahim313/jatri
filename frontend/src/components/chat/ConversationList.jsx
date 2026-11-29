import { Plus, Trash2, X } from "lucide-react";

import {
  conversationLabel,
  formatConversationDate,
} from "../../utils/chat";

function ConversationList({
  items,
  total,
  activeId,
  loading,
  error,
  loadingMore,
  disabled,
  onSelect,
  onNew,
  onDelete,
  onLoadMore,
  onRetry,
  onClose,
}) {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center gap-2 border-b border-white/10 p-3">
        <button
          type="button"
          onClick={onNew}
          disabled={disabled}
          className="flex flex-1 items-center justify-center gap-2 rounded-md bg-white px-3 py-2.5 text-sm font-medium text-zinc-950 transition hover:bg-zinc-200 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Plus size={16} />
          New chat
        </button>

        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close history"
            className="rounded-md p-2 text-zinc-400 transition hover:bg-white/10 hover:text-white md:hidden"
          >
            <X size={18} />
          </button>
        )}
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-2">
        <p className="px-3 pb-2 pt-1 text-xs font-medium uppercase tracking-wider text-zinc-500">
          Conversations
        </p>

        {loading ? (
          <p className="px-3 py-8 text-center text-sm text-zinc-500">
            Loading…
          </p>
        ) : error ? (
          <div className="px-3 py-8 text-center">
            <p className="text-sm text-red-400">{error}</p>
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 text-sm text-white underline underline-offset-4"
            >
              Try again
            </button>
          </div>
        ) : items.length === 0 ? (
          <p className="px-3 py-8 text-center text-sm leading-6 text-zinc-500">
            No conversations yet. Ask your first question.
          </p>
        ) : (
          <>
            <ul className="space-y-0.5">
              {items.map((item) => {
                const active = item.id === activeId;
                const hasTitle = Boolean(item.title);

                return (
                  <li
                    key={item.id}
                    className={`flex items-center gap-1 rounded-md transition ${
                      active ? "bg-white/10" : "hover:bg-white/5"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => onSelect(item.id)}
                      disabled={disabled}
                      aria-current={active ? "true" : undefined}
                      className="min-w-0 flex-1 px-3 py-2.5 text-left disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      <p
                        className={`truncate text-sm ${
                          active ? "font-medium text-white" : "text-zinc-300"
                        }`}
                      >
                        {conversationLabel(item)}
                      </p>

                      {hasTitle && (
                        <p className="mt-0.5 text-xs text-zinc-500">
                          {formatConversationDate(item.created_at)}
                        </p>
                      )}
                    </button>

                    <button
                      type="button"
                      onClick={() => onDelete(item)}
                      disabled={disabled}
                      aria-label="Delete conversation"
                      title="Delete conversation"
                      className="mr-1 shrink-0 rounded p-2 text-zinc-500 transition hover:bg-red-500/10 hover:text-red-400 disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      <Trash2 size={15} />
                    </button>
                  </li>
                );
              })}
            </ul>

            {items.length < total && (
              <button
                type="button"
                onClick={onLoadMore}
                disabled={loadingMore}
                className="mt-3 w-full rounded-md border border-white/10 px-3 py-2 text-sm text-zinc-300 transition hover:bg-white/5 disabled:opacity-50"
              >
                {loadingMore ? "Loading…" : "Show more"}
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default ConversationList;