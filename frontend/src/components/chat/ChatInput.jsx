import { useEffect, useRef } from "react";
import { ArrowUp } from "lucide-react";

import { MAX_MESSAGE_LENGTH } from "../../utils/chat";

function ChatInput({
  value,
  onChange,
  onSubmit,
  sending,
  disabled,
  cooldownSeconds = 0,
}) {
  const textareaRef = useRef(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;

    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [value]);

  const length = value.length;
  const tooLong = length > MAX_MESSAGE_LENGTH;
  const empty = value.trim().length === 0;
  const canSend = !empty && !tooLong && !sending && !disabled;

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      if (canSend) onSubmit();
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (canSend) onSubmit();
  };

  return (
    <div className="border-t border-white/10 bg-zinc-950 px-4 py-4 md:px-6">
      <form onSubmit={handleSubmit} className="mx-auto w-full max-w-3xl">
        <div
          className={`flex items-end gap-2 rounded-md border bg-zinc-900 p-2 transition focus-within:border-white/40 ${
            tooLong ? "border-red-500/50" : "border-white/10"
          }`}
        >
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            rows={1}
            placeholder={
              cooldownSeconds > 0
                ? `Please wait ${cooldownSeconds}s before sending`
                : "Ask about agencies, jobs or migration rules"
            }
            aria-label="Your question"
            className="max-h-50 min-h-10 flex-1 resize-none bg-transparent px-2 py-2 text-sm leading-6 text-white outline-none placeholder:text-zinc-500 disabled:cursor-not-allowed disabled:opacity-50"
          />

          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send question"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-white text-zinc-950 transition hover:bg-zinc-200 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ArrowUp size={18} />
          </button>
        </div>

        <div className="mt-2 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-xs text-zinc-500">
          <span>
            {cooldownSeconds > 0
              ? `Rate limit reached. Try again in ${cooldownSeconds}s.`
              : sending
                ? "Waiting for the answer. You can keep typing."
                : "Enter to send · Shift+Enter for a new line"}
          </span>

          {length >= 1500 && (
            <span className={tooLong ? "text-red-400" : ""}>
              {length}/{MAX_MESSAGE_LENGTH}
            </span>
          )}
        </div>

        <p className="mt-2 text-xs text-zinc-600">
          Jatri AI gives general information, not legal advice.
        </p>
      </form>
    </div>
  );
}

export default ChatInput;
