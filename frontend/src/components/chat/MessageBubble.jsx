import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ReactMarkdown from "react-markdown";

import LicenseBadge from "../agencies/LicenseBadge";
import { getLicenseState } from "../../utils/agency";

const markdownComponents = {
  p: ({ children }) => <p className="mt-3 first:mt-0">{children}</p>,
  ul: ({ children }) => (
    <ul className="mt-3 list-disc space-y-1.5 pl-5 first:mt-0">{children}</ul>
  ),
  ol: ({ children }) => (
    <ol className="mt-3 list-decimal space-y-1.5 pl-5 first:mt-0">{children}</ol>
  ),
  li: ({ children }) => <li className="pl-1">{children}</li>,
  strong: ({ children }) => (
    <strong className="font-semibold text-white">{children}</strong>
  ),
  em: ({ children }) => <em className="italic">{children}</em>,
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-white underline underline-offset-4 hover:text-zinc-300"
    >
      {children}
    </a>
  ),
  h1: ({ children }) => (
    <p className="mt-4 font-semibold text-white first:mt-0">{children}</p>
  ),
  h2: ({ children }) => (
    <p className="mt-4 font-semibold text-white first:mt-0">{children}</p>
  ),
  h3: ({ children }) => (
    <p className="mt-4 font-semibold text-white first:mt-0">{children}</p>
  ),
  blockquote: ({ children }) => (
    <blockquote className="mt-3 border-l-2 border-white/20 pl-4 text-zinc-400">
      {children}
    </blockquote>
  ),
  hr: () => <hr className="my-4 border-white/10" />,
  pre: ({ children }) => (
    <pre className="mt-3 overflow-x-auto rounded-md bg-black/40 p-3 text-xs [&_code]:bg-transparent [&_code]:p-0">
      {children}
    </pre>
  ),
  code: ({ children }) => (
    <code className="rounded bg-white/10 px-1 py-0.5 text-[0.85em]">
      {children}
    </code>
  ),
};

function SourceList({ sources }) {
  if (!sources?.length) return null;

  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <p className="text-xs font-medium text-zinc-500">Sources</p>

      <ul className="mt-2 flex flex-wrap gap-2">
        {sources.map((source) => (
          <li
            key={source}
            className="rounded border border-white/10 bg-zinc-950 px-2.5 py-1 text-xs text-zinc-300"
          >
            {source}
          </li>
        ))}
      </ul>
    </div>
  );
}

function JobCards({ jobs }) {
  if (!jobs?.length) return null;

  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <p className="text-xs font-medium text-zinc-500">Jobs mentioned</p>

      <ul className="mt-2 space-y-2">
        {jobs.map((job) => (
          <li key={job.id}>
            <Link
              to={`/jobs/${job.id}`}
              target="_blank"
              rel="noopener noreferrer"
              className="block rounded-md border border-white/10 bg-zinc-950 px-3.5 py-2.5 transition hover:border-white/25"
            >
              <p className="text-sm font-medium text-white">
                {job.job_title || job.title}
              </p>
              {job.country && (
                <p className="mt-0.5 text-xs text-zinc-400">{job.country}</p>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function AgencyCards({ agencies }) {
  if (!agencies?.length) return null;

  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <p className="text-xs font-medium text-zinc-500">Agencies mentioned</p>

      <ul className="mt-2 space-y-2">
        {agencies.map((agency) => (
          <li key={agency.id}>
            <Link
              to={`/agencies/${agency.id}`}
              target="_blank"
              rel="noopener noreferrer"
              className="block rounded-md border border-white/10 bg-zinc-950 px-3.5 py-2.5 transition hover:border-white/25"
            >
              <div className="flex flex-wrap items-center gap-2.5">
                <p className="text-sm font-medium text-white">{agency.name}</p>
                {agency.license_status && (
                  <LicenseBadge license={getLicenseState(agency)} />
                )}
              </div>

              {agency.rl_number && (
                <p className="mt-0.5 text-xs text-zinc-400">
                  License {agency.rl_number}
                </p>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function MessageBubble({ message, onRetry }) {
  if (message.role === "user") {
    return (
      <div className="flex flex-col items-end">
        <div
          className={`max-w-[85%] whitespace-pre-wrap wrap-break-word rounded-md bg-white px-4 py-2.5 text-sm leading-6 text-zinc-950 ${
            message.failed ? "opacity-60" : ""
          }`}
        >
          {message.content}
        </div>

        {message.failed && (
          <div className="mt-2 flex flex-wrap items-center justify-end gap-3 text-xs">
            <span className="text-red-400">{message.error}</span>
            <button
              type="button"
              onClick={() => onRetry(message)}
              className="font-medium text-white underline underline-offset-4"
            >
              Try again
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[92%] wrap-break-word rounded-md border border-white/10 bg-zinc-900 px-4 py-3">
        <div className="text-sm leading-7 text-zinc-200">
          <ReactMarkdown components={markdownComponents}>
            {message.content}
          </ReactMarkdown>
        </div>

        <JobCards jobs={message.jobs} />
        <AgencyCards agencies={message.agencies} />
        <SourceList sources={message.sources} />
      </div>
    </div>
  );
}

export function ThinkingBubble() {
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 8000);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="flex justify-start">
      <div
        role="status"
        aria-live="polite"
        className="rounded-md border border-white/10 bg-zinc-900 px-4 py-3"
      >
        <div className="flex items-center gap-3 text-sm text-zinc-400">
          <span className="flex items-center gap-1" aria-hidden="true">
            {[0, 150, 300].map((delay) => (
              <span
                key={delay}
                className="h-1.5 w-1.5 animate-pulse rounded-full bg-zinc-500"
                style={{ animationDelay: `${delay}ms` }}
              />
            ))}
          </span>
          Searching the approved documents…
        </div>

        {slow && (
          <p className="mt-2 text-xs text-zinc-500">
            This is taking longer than usual. Please wait.
          </p>
        )}
      </div>
    </div>
  );
}

export default MessageBubble;