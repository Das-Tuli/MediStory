"""Small UI helpers: icons, Tailwind class presets, badges, stars, active nav links."""
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

# --- icons (Lucide-style paths, drawn inline so there is nothing to download) ----------
ICONS = {
    "home": '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "sparkles": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3z"/>',
    "bookmark": '<path d="m19 21-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    "plus": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>',
    "chat": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "grid": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18M9 21V9"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    "menu": '<line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "eye": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/>',
    "paperclip": '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
}


@register.simple_tag
def icon(name, size=20):
    size = int(size)
    inner = ICONS.get(name, "")
    return mark_safe(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true" class="shrink-0">{inner}</svg>'
    )


# --- buttons ---------------------------------------------------------------------------
BTN_BASE = (
    "inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition "
    "focus:outline-none focus:ring-2 focus:ring-offset-1 disabled:cursor-not-allowed disabled:opacity-50"
)
BTN_SIZES = {
    "sm": "px-3 py-1.5 text-xs",
    "md": "px-4 py-2.5 text-sm",
    "lg": "px-6 py-3 text-base",
}
BTN_VARIANTS = {
    "primary": "bg-accent-500 text-white shadow-sm hover:bg-accent-600 focus:ring-accent-200",
    "secondary": "bg-amber-700 text-white shadow-sm hover:bg-amber-800 focus:ring-amber-300",
    "outline": "border border-slate-200 bg-white text-slate-700 hover:border-accent-400 hover:text-accent-600 focus:ring-accent-200",
    "soft": "bg-accent-50 text-accent-600 hover:bg-accent-100 focus:ring-accent-200",
    "danger": "bg-red-600 text-white shadow-sm hover:bg-red-700 focus:ring-red-200",
    "danger-soft": "bg-red-50 text-red-600 hover:bg-red-100 focus:ring-red-200",
    "success": "bg-emerald-700 text-white shadow-sm hover:bg-emerald-800 focus:ring-emerald-300",
}


@register.simple_tag
def btn(variant="primary", size="md"):
    return f"{BTN_BASE} {BTN_SIZES.get(size, BTN_SIZES['md'])} {BTN_VARIANTS.get(variant, BTN_VARIANTS['primary'])}"


# --- badges ----------------------------------------------------------------------------
BADGE_BASE = "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset"
BADGE_KINDS = {
    "neutral": "bg-slate-50 text-slate-600 ring-slate-200",
    "accent": "bg-accent-50 text-accent-600 ring-accent-200",
    "success": "bg-emerald-50 text-emerald-700 ring-emerald-200",
    "warning": "bg-amber-50 text-amber-700 ring-amber-200",
    "info": "bg-sky-50 text-sky-700 ring-sky-200",
    "danger": "bg-red-50 text-red-700 ring-red-200",
}
CATEGORY_KINDS = {
    "Cardiovascular": "bg-rose-50 text-rose-700 ring-rose-200",
    "Endocrine": "bg-amber-50 text-amber-700 ring-amber-200",
    "Respiratory": "bg-sky-50 text-sky-700 ring-sky-200",
    "Neurological": "bg-violet-50 text-violet-700 ring-violet-200",
    "Infectious": "bg-emerald-50 text-emerald-700 ring-emerald-200",
    "Digestive": "bg-orange-50 text-orange-700 ring-orange-200",
    "Mental Health": "bg-indigo-50 text-indigo-700 ring-indigo-200",
}
STATUS_KINDS = {
    "Requested": "info",
    "In Progress": "warning",
    "Added": "success",
    "Rejected": "danger",
    "Pending": "warning",
    "Answered": "success",
}


@register.simple_tag
def badge(kind="neutral"):
    return f"{BADGE_BASE} {BADGE_KINDS.get(kind, BADGE_KINDS['neutral'])}"


@register.filter
def category_badge(category):
    return f"{BADGE_BASE} {CATEGORY_KINDS.get(category, BADGE_KINDS['neutral'])}"


@register.filter
def status_badge(status):
    return f"{BADGE_BASE} {BADGE_KINDS[STATUS_KINDS.get(status, 'neutral')]}"


# --- misc -------------------------------------------------------------------------------
@register.filter
def stars(rating):
    try:
        rating = max(0, min(5, int(rating)))
    except (TypeError, ValueError):
        rating = 0
    return "★" * rating + "☆" * (5 - rating)


@register.filter
def one_decimal(value):
    try:
        return f"{float(value):.1f}"
    except (TypeError, ValueError):
        return "0.0"


@register.simple_tag(takes_context=True)
def nav_classes(context, names):
    """Highlight a sidebar link when the current URL name is one of `names` (comma separated)."""
    request = context.get("request")
    current = getattr(getattr(request, "resolver_match", None), "url_name", "") or ""
    active = current in [n.strip() for n in names.split(",")]
    base = "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition"
    if active:
        return f"{base} bg-accent-50 text-accent-600"
    return f"{base} text-slate-600 hover:bg-slate-100 hover:text-slate-900"
