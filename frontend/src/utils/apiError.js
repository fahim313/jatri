export function readApiError(err, fallback) {
  const detail = err?.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc)
          ? item.loc[item.loc.length - 1]
          : "";

        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join(" · ");
  }

  return fallback;
}

export function getRetryAfterSeconds(err) {
  const retryAfter = err?.response?.headers?.["retry-after"];

  if (!retryAfter) return null;

  const seconds = Number(retryAfter);

  return Number.isFinite(seconds) && seconds > 0
    ? Math.ceil(seconds)
    : null;
}