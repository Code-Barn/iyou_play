def ecosystem_context(request):
    return {
        "geographic_scope": getattr(request, "geographic_scope", None),
        "theme_mode": request.COOKIES.get("play_theme", "stealth"),
    }
