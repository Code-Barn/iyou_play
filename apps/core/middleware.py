import re

from django.http import Http404

BASE_DOMAINS = ("play.iyou.me", "localhost")

SYSTEM_KEYWORDS = frozenset({"admin", "api", "mods", "devs"})

VALID_ISO_CODES = frozenset({
    "us", "uk", "ca", "mx", "br", "de", "fr", "es", "it", "jp",
    "cn", "in", "au", "ru", "za", "kr", "se", "no", "fi", "dk",
    "nl", "be", "at", "ch", "pt", "ie", "nz", "sg", "il", "ae",
    "sa", "eg", "ng", "ke", "gh", "tz", "ar", "cl", "co", "pe",
    "ve", "ec", "bo", "py", "uy", "cr", "pa", "cu", "jm", "tt",
    "ht", "do", "hn", "sv", "ni", "gt", "bz", "pr", "gl",
})

VALID_US_STATES = frozenset({
    "al", "ak", "az", "ar", "ca", "co", "ct", "de", "fl", "ga",
    "hi", "id", "il", "in", "ia", "ks", "ky", "la", "me", "md",
    "ma", "mi", "mn", "ms", "mo", "mt", "ne", "nv", "nh", "nj",
    "nm", "ny", "nc", "nd", "oh", "ok", "or", "pa", "ri", "sc",
    "sd", "tn", "tx", "ut", "vt", "va", "wa", "wv", "wi", "wy",
    "dc", "pr", "vi", "gu", "as", "mp",
})

VALID_COUNTIES = frozenset({
    "dkc", "cook", "lake", "dupage", "will", "kane", "mchenry",
    "stclair", "madison", "kendall", "champaign", "sangamon",
    "peoria", "rockisland", "vermilion", "macon", "logan",
    "cass", "morgan", "scott",
})


def _extract_subdomain(host):
    host = host.split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    for domain in BASE_DOMAINS:
        if host == domain:
            return ""
        if host.endswith("." + domain):
            return host[: -(len(domain) + 1)]
    return ""


def _validate_tiers(tokens):
    n = len(tokens)
    if n >= 3:
        county, state, country = tokens[-3], tokens[-2], tokens[-1]
        if country not in VALID_ISO_CODES:
            raise Http404("Invalid country code in geographic scope")
        if state not in VALID_US_STATES:
            raise Http404("Invalid state code in geographic scope")
        if county not in VALID_COUNTIES:
            raise Http404("Invalid county code in geographic scope")
    elif n == 2:
        state, country = tokens[-2], tokens[-1]
        if country not in VALID_ISO_CODES:
            raise Http404("Invalid country code in geographic scope")
        if state not in VALID_US_STATES:
            raise Http404("Invalid state code in geographic scope")
    elif n == 1:
        if tokens[0] not in VALID_ISO_CODES:
            raise Http404("Invalid geographic indicator")


class GeographicRoutingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host()
        subdomain = _extract_subdomain(host)

        if subdomain:
            tokens = subdomain.split(".")
            rightmost = tokens[-1]

            if rightmost in SYSTEM_KEYWORDS:
                request.geographic_scope = None
            elif rightmost in VALID_ISO_CODES:
                _validate_tiers(tokens)
                request.geographic_scope = subdomain
            else:
                raise Http404("Unrecognized subdomain structure")
        else:
            request.geographic_scope = None

        return self.get_response(request)
