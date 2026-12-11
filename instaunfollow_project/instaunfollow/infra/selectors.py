"""Todo lo que depende del HTML/idioma de Instagram vive aquí.

Cuando Instagram cambie un texto o selector, solo se edita este archivo.
"""

DIALOG = 'div[role="dialog"]'

FOLLOWING_BUTTON_LABELS = ("Siguiendo", "Following")
UNFOLLOW_CONFIRM_LABELS = ("Dejar de seguir", "Unfollow")
LOGIN_LINK_LABELS = ("Iniciar sesión", "Log in")
PROFILE_LINK_TEXTS = {"perfil", "profile"}

LIST_KEYWORDS = {
    "following": ("seguidos", "following"),
    "followers": ("seguidores", "followers"),
}

BLOCK_PHRASES = (
    "inténtalo de nuevo más tarde",
    "try again later",
    "restringimos cierta actividad",
    "we restrict certain activity",
    "acción bloqueada",
    "action blocked",
)

RESERVED_PATHS = {
    "", "explore", "reels", "direct", "accounts", "about", "legal",
    "privacy", "terms", "help", "api", "stories",
}

# Hace scroll en todos los contenedores desplazables del modal.
SCROLL_DIALOG_JS = """(dlg) => {
    let moved = false;
    for (const d of Array.from(dlg.querySelectorAll('div'))) {
        const oy = window.getComputedStyle(d).overflowY;
        if ((oy === 'auto' || oy === 'scroll') && d.scrollHeight > d.clientHeight + 5) {
            const before = d.scrollTop;
            d.scrollTop = d.scrollHeight;
            if (d.scrollTop > before) moved = true;
        }
    }
    const links = dlg.querySelectorAll('a[href^="/"]');
    if (links.length > 0) {
        links[links.length - 1].scrollIntoView({ block: 'end' });
        moved = true;
    }
    return moved;
}"""

COLLECT_HREFS_JS = (
    "(dlg) => Array.from(dlg.querySelectorAll('a[href^=\"/\"]')).map(a => a.getAttribute('href'))"
)
