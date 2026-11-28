TITLE_MAX = 60


def make_title(text: str, limit: int = TITLE_MAX) -> str | None:
    """প্রথম প্রশ্নের শুরুর অংশ থেকে কথোপকথনের নাম বানায়।"""
    cleaned = " ".join(text.split())

    if not cleaned:
        return None

    if len(cleaned) <= limit:
        return cleaned

    cut = cleaned[:limit]

    # শব্দের মাঝখানে না কেটে শেষ ফাঁকা জায়গায় কাটে
    space = cut.rfind(" ")
    if space >= limit // 2:
        cut = cut[:space]

    return cut.rstrip(" ,.;:-") + "…"