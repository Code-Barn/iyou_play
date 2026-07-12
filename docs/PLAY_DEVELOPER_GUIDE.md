# iyou play — Developer Guide

> **Version:** 0.1.0 · **Django 5.2** · **Python 3.12** · **24 tests green**

---

## 1. Architectural Mandates & System Overview

### 1.1 Core Objective

`iyou_play` is a **zero-intermediary, sovereign coordination networking engine** for sports matchups, pickup games, and venue coordinate allocation. It is one node in the broader `iyou.me` ecosystem alongside `wun` (identity), `talk` (messaging), and `clar` (transparency). The Django instance serves purely as a geographic discovery index and roster coordination surface — it never processes payments, holds user deposits, or intermediates booking contracts.

### 1.2 Defensive Legal Alignment: 0% Take-Rate Compliance Design

The platform is architecturally incapable of collecting processing fees. This is enforced at three layers:

**Model Layer** — `SportVenue.fiat_coordination_url` is documented as a "defensive 0% take-rate front-channel direct rental redirect link" (`apps/core/models.py:21-30`). The field exists solely as a URL pointer to external booking surfaces.

**View Layer** — `venue_redirect` (`apps/core/views.py:39-48`) performs an `HttpResponseRedirect` directly to the venue's `fiat_coordination_url`. The log message explicitly records `processing_fee=$0.00`:

```python
logger.info(
    "VENUE_REDIRECT: 0%% take-rate pass-through | venue=%s | "
    "scope=%s | target=%s | processing_fee=$0.00",
    venue.venue_slug,
    venue.geographic_scope,
    venue.fiat_coordination_url,
)
return HttpResponseRedirect(venue.fiat_coordination_url)
```

**Database Layer** — No payment, ledger, escrow, or transaction table exists anywhere in the schema. The `SportVenue` model contains no commission, fee, or pricing fields. The system is structurally incapable of holding custody.

**Implication:** Users who choose to coordinate bookings do so entirely out-of-band. The platform takes zero percent of any transaction and logs no financial telemetry.

### 1.3 Geographic Horizontal Sharding

The `GeographicRoutingMiddleware` (`apps/core/middleware.py:68-90`) implements right-to-left subdomain parsing to determine the geographic scope for every request.

**Parsing Algorithm:**

1. Extract `request.get_host()` and strip the port suffix.
2. Strip `www.` prefix if present.
3. Compare against base domains: `play.iyou.me`, `localhost`.
4. Extract the remaining subdomain string (e.g., `dkc.il.us` from `dkc.il.us.play.iyou.me`).
5. Split by `.` into tokens and evaluate the **rightmost** token first.

**Decision Tree:**

| Rightmost Token | Action |
|---|---|
| Matches `SYSTEM_KEYWORDS` (`admin`, `api`, `mods`, `devs`) | Bypass geographic extraction → `request.geographic_scope = None` |
| Matches `VALID_ISO_CODES` (56 two-letter codes) | Parse full hierarchy → validate tiers → bind scope |
| Anything else | Raise `Http404("Unrecognized subdomain structure")` |

**Tier Validation (`_validate_tiers`, `apps/core/middleware.py:47-65`):**

| Token Count | Tiers Checked | Validation |
|---|---|---|
| ≥ 3 | `[county].[state].[country]` | County in `VALID_COUNTIES` (20 IL counties), state in `VALID_US_STATES` (56 US states/territories), country in `VALID_ISO_CODES` |
| 2 | `[state].[country]` | State + country validated |
| 1 | `[country]` | ISO code validated |

Any invalid tier raises `Http404` immediately, preventing enumeration of unprovisioned geographic scopes.

**Scope Binding:** The verified subdomain string is attached to `request.geographic_scope` (e.g., `dkc.il.us`). Bare domains (`play.iyou.me`) set `geographic_scope = None`, indicating global context.

### 1.4 Session & Cookie Isolation

To prevent collision with sibling `iyou.me` applications, cookies are namespaced (`config/settings.py:74-83`):

```python
SESSION_COOKIE_NAME = "play_sessionid"
SESSION_COOKIE_DOMAIN = ".play.iyou.me"
CSRF_COOKIE_NAME = "play_csrftoken"
CSRF_COOKIE_DOMAIN = ".play.iyou.me"
```

Session storage uses signed cookies (`SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"`) — no server-side session table is required.

### 1.5 Authentication Architecture

- **Backend:** `mozilla_django_oidc.auth.OIDCAuthenticationBackend` (sole authentication backend)
- **Password Validators:** Completely removed (`AUTH_PASSWORD_VALIDATORS = []`)
- **OIDC Provider:** Configured via `OIDC_OP_BASE_URL` (default: `https://accounts.iyou.me`)
- **Sign Algorithm:** RS256 with JWKS endpoint verification

---

## 2. Standardized Multi-Tier Include UI Matrix

The template system uses a three-layer inclusion architecture that ensures visual consistency across all `iyou.me` sister repositories.

### 2.1 Layer 0: Ecosystem Bar (`includes/_ecosystem_bar.html`)

**Purpose:** Floating onyx tracker bar providing cross-ecosystem navigation and mesh bridge health monitoring.

**Navigation Links:**

| Label | Target | State |
|---|---|---|
| `wun` | `https://wun.iyou.me` | Inactive (gray) |
| `talk` | `https://talk.iyou.me` | Inactive (gray) |
| `clar` | `https://clar.iyou.me` | Inactive (gray) |
| `play` | `https://play.iyou.me` | **Active** (ecosystem green `#10B981`) |

**Bridge Probe Sequence:**

The embedded JavaScript executes a loopback fetch against `http://127.0.0.1:9001/` with a strict **300ms timeout** using `AbortController`:

```javascript
var ctrl = new AbortController();
var timer = setTimeout(function() { ctrl.abort(); }, 300);
fetch('http://127.0.0.1:9001/', { mode: 'no-cors', signal: ctrl.signal })
```

- **Online:** Badge text changes to `bridge: online`, CSS class `.mesh-active` applied, badge colored `bg-[#10B981]/20 text-[#10B981]`
- **Offline:** Badge text remains `bridge: offline`, neutral `bg-white/5 text-gray-500` styling
- **Polling Interval:** `setInterval(probe, 15000)` — re-probes every 15 seconds

### 2.2 Layer 1: Standard Header (`includes/_standard_header.html`)

**Purpose:** Sovereign key status panel, authentication controls, and theme mode toggle.

**Key Status Indicator:**

```html
<div class="key-dot w-2 h-2 rounded-full
  {% if user.is_authenticated %}bg-[#10B981]{% else %}bg-gray-600{% endif %}">
</div>
```

- Authenticated: Green dot + `sovereign: active`
- Unauthenticated: Gray dot + `sovereign: unsigned`

**Authentication Controls:**

- Authenticated users see a `sign out` link targeting `{% url 'admin:logout' %}`
- Unauthenticated users see a `sovereign login` link targeting `{% url 'oidc:oidc_authentication_init' %}`

**Theme Toggle Switch:**

The button executes a client-side cookie rewrite:

```javascript
document.cookie = 'play_theme=' + mode + ';path=/;max-age=31536000;SameSite=Lax';
```

And immediately swaps `<body>` classes:

| Mode | Body Classes |
|---|---|
| `stealth` | `bg-[#0B0F19] text-white` |
| `auditor` | `bg-[#F9FAFB] text-[#111827]` |

The button label shows the **opposite** mode name (clicking `auditor` switches to auditor mode).

### 2.3 Layer 2: Workspace Canvas Frame (`base.html`)

**Purpose:** Shell document that wires the theme classes reactively and defines the block content structure.

**Theme Resolution:**

The `<body>` class is resolved server-side from the `theme_mode` context variable (injected by `ecosystem_context` processor reading the `play_theme` cookie):

```html
<body class="{% if theme_mode == 'auditor' %}
  bg-[#F9FAFB] text-[#111827]
{% else %}
  bg-[#0B0F19] text-white
{% endif %} min-h-screen font-sans antialiased">
```

**Layout Order:**

```html
{% include "includes/_ecosystem_bar.html" %}
{% include "includes/_standard_header.html" %}
<main class="container mx-auto px-4 py-6">
    {% block content %}{% endblock %}
</main>
```

**Context Processor** (`apps/core/context_processors.py`):

```python
def ecosystem_context(request):
    return {
        "geographic_scope": getattr(request, "geographic_scope", None),
        "theme_mode": request.COOKIES.get("play_theme", "stealth"),
    }
```

Registered in `TEMPLATES[0]['OPTIONS']['context_processors']` in `config/settings.py:56`.

---

## 3. Zero-Knowledge Dependent Identity & Capability Delegation

### 3.1 PII Cloud Stripping Strategy

The cloud database tier is **architecturally incapable** of storing minor PII. The `DependentTokenSlot` model (`apps/core/models.py:71-90`) contains exactly three data fields:

| Field | Type | Purpose |
|---|---|---|
| `parent_user` | ForeignKey → User | Links to the parental root account |
| `dependent_index` | PositiveIntegerField | Local key vector (0, 1, 2...) managed by parent's vault |
| `age_bracket_credential` | TextField | Cryptographic attestation of age eligibility |

**Fields that do NOT exist on the model:**

- `first_name`
- `last_name`
- `date_of_birth`
- `email`
- `phone`
- `address`
- `school`
- Any telemetry or tracking field

This eliminates COPPA risk at the schema level — there is no column to breach.

### 3.2 Data Modeling Primitives

Dependents are mapped as **relationally blind slot indicators**:

```python
class DependentTokenSlot(models.Model):
    id = UUIDField(primary_key=True)
    parent_user = ForeignKey(AUTH_USER_MODEL, on_delete=CASCADE, related_name='dependents')
    dependent_index = PositiveIntegerField()
    age_bracket_credential = TextField()

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=["parent_user", "dependent_index"],
                name="unique_dependent_index_per_parent",
            ),
        ]
```

The `UniqueConstraint` on `(parent_user, dependent_index)` prevents slot overlap — each parent can only claim each index once.

**Sample credential strings:**

```
credential:age_bracket:minor_under_13:v1::a1b2c3d4e5f6
credential:age_bracket:minor_13_15:v1::f6e5d4c3b2a1
```

These are opaque attestation tokens — the server never parses, validates, or interprets their contents. They exist purely for client-side verification.

### 3.3 Sovereign Caretaker Delegation Capabilities

The `RosterRendezvous` model (`apps/core/models.py:93-118`) supports chaperone delegation through `parent_delegation_proof`:

```python
parent_delegation_proof = models.TextField(
    blank=True,
    null=True,
    help_text="Parent-signed cryptographic delegation statement for temporary caretakers/coaches.",
)
```

**Delegation Flow:**

1. **Parent signs** a delegation statement encoding: parent DID, coach DID, child slot index, geographic scope, and a cryptographic signature.
2. **Coach submits** a POST to `/matches/<uuid>/join/` with:
   - `participant_did`: Coach's DID
   - `dependent_slot_id`: The child's slot UUID
   - `cryptographic_signature`: Coach's BIP-340 Schnorr signature
   - `parent_delegation_proof`: The parent-signed delegation string
3. **Server validates** (`apps/core/views.py:72-83`):
   - If `dependent_slot.parent_user_id == request.user.pk` → slot belongs to the requesting user → no delegation needed
   - If slot belongs to a **different** user → `parent_delegation_proof` must be a non-empty string → `Http404` raised if missing

**Sample delegation string:**

```
delegation:v1:parent=did:pl:parent_carol:coach=did:pl:coach_dave:child_slot=0:scope=dkc.il.us:sig_parent_ed25519_abc123
```

The parent retains top-level data control — the delegation is revocable by the parent deleting the `DependentTokenSlot` row, which cascades to `SET_NULL` on `RosterRendezvous.dependent_slot`.

### 3.4 Edge Layer Reconstruction Loop

The `family_enclave.html` template (`templates/core/family_enclave.html:40-67`) embeds a client-side JavaScript loop that resolves human-readable names from the local vault:

**HTML Structure:**

```html
<tr data-dependent-index="{{ dep.dependent_index }}">
  <td>{{ dep.id }}</td>
  <td>{{ dep.dependent_index }}</td>
  <td>{{ dep.age_bracket_credential }}</td>
  <td data-dependent-label></td>  <!-- Populated by JS -->
</tr>
```

**Resolution Script:**

```javascript
var rows = document.querySelectorAll('tr[data-dependent-index]');
rows.forEach(function(row) {
    var idx = row.getAttribute('data-dependent-index');
    var label = row.querySelector('[data-dependent-label]');
    var ctrl = new AbortController();
    var timer = setTimeout(function() { ctrl.abort(); }, 300);
    fetch('http://127.0.0.1:9001/vault/resolve/?index=' + encodeURIComponent(idx), {
        signal: ctrl.signal
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data && data.name) {
            label.textContent = data.name;
        } else {
            label.textContent = '\u2014';
        }
    })
    .catch(function() { label.textContent = '\u2014'; });
});
```

**Security Properties:**

- The fetch targets `127.0.0.1:9001` — the user's **local** mesh vault, not the cloud server
- If the vault is offline (300ms timeout), labels show `—` (em dash)
- The server never sees cleartext minor names — resolution happens entirely in the browser ring
- No PII transits the network boundary

---

## 4. Relational Database Primitives & Component Inventory

### 4.1 SportVenue

| Property | Value |
|---|---|
| **PK** | `UUIDField` (auto-generated, `uuid.uuid4`) |
| **Table** | `core_sportvenue` |
| **Constraints** | `UniqueConstraint(geographic_scope, venue_slug)` → `unique_venue_per_scope` |

| Field | Type | Indexed | Description |
|---|---|---|---|
| `geographic_scope` | `CharField(64)` | Yes | Geographic hierarchy string (e.g., `dkc.il.us`) |
| `venue_slug` | `SlugField(100)` | No | URL-safe venue identifier |
| `venue_type` | `CharField(50)` | No | Classification (e.g., `basketball_court`, `soccer_field`) |
| `fiat_coordination_url` | `URLField(blank=True)` | No | External booking redirect URL (0% take-rate) |

### 4.2 PlayMatchEvent

| Property | Value |
|---|---|
| **PK** | `UUIDField` (auto-generated, `uuid.uuid4`) |
| **Table** | `core_playmatchevent` |
| **Relations** | `venue` → `SportVenue` (CASCADE), related_name=`matches` |

| Field | Type | Indexed | Description |
|---|---|---|---|
| `organizer_did` | `CharField(255)` | Yes | Ed25519 public text pointer of event organizer |
| `activity_tag` | `CharField(50)` | Yes | Event classification (e.g., `soccer_u10`, `mens_pickup`) |
| `starts_at_unix` | `PositiveBigIntegerField` | No | Unix timestamp for event start |
| `max_players` | `PositiveIntegerField` | No | Capacity limit (default: 10) |
| `is_active` | `BooleanField` | No | Soft-delete flag (default: True) |
| `visibility_tier` | `CharField(20)` | No | Access tier: `PUBLIC`, `AUTHENTICATED`, `YOUTH_RESTRICTED` |

**Save Override** — `PlayMatchEvent.save()` applies regex `r"_u\d+|youth"` (case-insensitive) against `activity_tag`. Any match forces `visibility_tier = "YOUTH_RESTRICTED"` regardless of the caller-supplied value.

### 4.3 DependentTokenSlot

| Property | Value |
|---|---|
| **PK** | `UUIDField` (auto-generated, `uuid.uuid4`) |
| **Table** | `core_dependenttokenslot` |
| **Constraints** | `UniqueConstraint(parent_user, dependent_index)` → `unique_dependent_index_per_parent` |
| **Relations** | `parent_user` → `User` (CASCADE), related_name=`dependents` |

| Field | Type | Description |
|---|---|---|
| `dependent_index` | `PositiveIntegerField` | Local key vector managed by parent's vault |
| `age_bracket_credential` | `TextField` | Cryptographic attestation (no PII) |

### 4.4 RosterRendezvous

| Property | Value |
|---|---|
| **PK** | `UUIDField` (auto-generated, `uuid.uuid4`) |
| **Table** | `core_rosterrendezvous` |
| **Relations** | `match` → `PlayMatchEvent` (CASCADE), related_name=`roster`; `dependent_slot` → `DependentTokenSlot` (SET_NULL, nullable) |

| Field | Type | Indexed | Description |
|---|---|---|---|
| `participant_did` | `CharField(255)` | Yes | Participant's Ed25519 DID |
| `cryptographic_signature` | `CharField(256)` | No | BIP-340 Schnorr entry validation signature |
| `parent_delegation_proof` | `TextField(blank=True, null=True)` | No | Parent-signed delegation statement for chaperones |

### 4.5 Migration History

| Migration | Operation |
|---|---|
| `0001_initial` | Create `SportVenue`, `PlayMatchEvent`, `DependentTokenSlot`, `RosterRendezvous` |
| `0002_rosterrendezvous_parent_delegation_proof` | Add `parent_delegation_proof` to `RosterRendezvous` |
| `0003_playmatchevent_visibility_tier` | Add `visibility_tier` to `PlayMatchEvent` |

---

## 5. API Endpoint, Routing Matrix, & Test Validation Ledger

### 5.1 Route Map

| Route | View | Auth | Method | Description |
|---|---|---|---|---|
| `/` | `match_board` | None | GET | Geographic-scoped match board with visibility filtering |
| `/venues/<uuid>/coordinate/` | `venue_redirect` | None | GET | 302 redirect to `fiat_coordination_url` |
| `/family/` | `family_enclave` | `@login_required` | GET | Blind token vector dashboard for dependents |
| `/matches/<uuid>/join/` | `roster_join` | `@login_required` | POST | Rendezvous assertion endpoint with delegation validation |
| `/admin/` | Django admin | Staff | GET/POST | Hardened administrative interface |
| `/oidc/` | `mozilla_django_oidc.urls` | None | GET | OpenID Connect authentication flow |

**URL Configuration:**

```python
# apps/core/urls.py
app_name = "core"
urlpatterns = [
    path("", views.match_board, name="match_board"),
    path("venues/<uuid:venue_id>/coordinate/", views.venue_redirect, name="venue_redirect"),
    path("family/", views.family_enclave, name="family_enclave"),
    path("matches/<uuid:match_id>/join/", views.roster_join, name="roster_join"),
]
```

```python
# config/urls.py
urlpatterns = [
    path("", include("apps.core.urls")),
    path("admin/", admin.site.urls),
    path("oidc/", include(("mozilla_django_oidc.urls", "oidc"))),
]
```

### 5.2 View Controller Details

**`match_board` (`apps/core/views.py:18-36`):**

```python
def match_board(request):
    scope = getattr(request, "geographic_scope", None)
    if scope is None:
        matches = PlayMatchEvent.objects.none()
        scope_label = None
    else:
        qs = PlayMatchEvent.objects.filter(
            venue__geographic_scope=scope, is_active=True,
        ).select_related("venue")
        if not request.user.is_authenticated:
            qs = qs.filter(visibility_tier="PUBLIC")
        matches = qs
        scope_label = scope
    return render(request, "core/match_board.html", {
        "matches": matches, "scope_label": scope_label,
    })
```

- **Guest:** Sees only `visibility_tier="PUBLIC"` matches for the region
- **Authenticated:** Sees all tiers for the region
- **No scope (bare domain):** Empty queryset, informational message displayed

**`venue_redirect` (`apps/core/views.py:39-48`):**

- Resolves `SportVenue` by UUID
- Logs `processing_fee=$0.00` confirmation
- Returns `HttpResponseRedirect` to `fiat_coordination_url`

**`family_enclave` (`apps/core/views.py:51-56`):**

- `@login_required` gate
- Fetches `request.user.dependents.all()`
- Renders blind token table with client-side vault resolution

**`roster_join` (`apps/core/views.py:59-95`):**

- `@login_required` + `@require_POST`
- Validates `participant_did` and `cryptographic_signature` are non-empty
- If `dependent_slot_id` provided:
  - Resolves slot, raises `Http404` if not found
  - If slot belongs to different user → requires `parent_delegation_proof`
- Creates `RosterRendezvous` and renders confirmation

### 5.3 Admin Hardening

| ModelAdmin | readonly_fields | Invariant |
|---|---|---|
| `SportVenueAdmin` | — | — |
| `PlayMatchEventAdmin` | `organizer_did` | Ed25519 identity pointer immutable |
| `DependentTokenSlotAdmin` | `age_bracket_credential` | Cryptographic attestation inspect-only |
| `RosterRendezvousAdmin` | `cryptographic_signature`, `parent_delegation_proof` | BIP-340 validation records immutable |

### 5.4 Test Suite Matrix (24 Tests)

#### `tests/test_middleware.py` — Geographic Routing (13 tests)

| Test | Host Input | Expected Scope |
|---|---|---|
| `test_bare_domain_returns_global_scope` | `play.iyou.me` | `None` |
| `test_single_country_code` | `us.play.iyou.me` | `"us"` |
| `test_state_country_hierarchy` | `il.us.play.iyou.me` | `"il.us"` |
| `test_county_state_country_hierarchy` | `dkc.il.us.play.iyou.me` | `"dkc.il.us"` |
| `test_system_keyword_bypasses_geographic` | `admin.play.iyou.me` | `None` |
| `test_api_keyword_bypasses_geographic` | `api.play.iyou.me` | `None` |
| `test_www_stripped_correctly` | `www.play.iyou.me` | `None` |
| `test_invalid_state_raises_404` | `fake.invalid.us.play.iyou.me` | `Http404` |
| `test_invalid_country_raises_404` | `cook.il.xx.play.iyou.me` | `Http404` |
| `test_invalid_county_raises_404` | `bogus.il.us.play.iyou.me` | `Http404` |
| `test_unknown_subdomain_raises_404` | `foo.play.iyou.me` | `Http404` |
| `test_localhost_bare_returns_global` | `localhost:8008` | `None` |
| `test_localhost_with_geo` | `us.localhost:8008` | `"us"` |

#### `tests/test_models.py` — Data Layer (4 tests)

| Test | Assertion |
|---|---|
| `TestZeroKnowledgeIsolation::test_dependent_slot_stores_no_pii` | Slot saves with only FK, index, credential; `first_name`/`date_of_birth` attributes do not exist |
| `TestIntegrityViolation::test_duplicate_dependent_index_raises` | Duplicate `(parent_user, dependent_index)` raises `IntegrityError` |
| `TestScopeFiltering::test_venue_query_shards_by_geographic_scope` | Two venues in different scopes filter correctly by `geographic_scope` |
| `TestDelegatedRendezvous::test_coach_delegation_saves_cleanly` | Roster entry with coach DID, parent's slot, and delegation proof saves and round-trips |

#### `tests/test_views.py` — View Controllers (3 tests)

| Test | Assertion |
|---|---|
| `TestScopedQueryFiltering::test_match_board_isolates_by_geographic_scope` | Request to `dkc.il.us.play.iyou.me` returns exactly 1 match (DeKalb only) |
| `TestZeroCustodyRedirection::test_venue_coordinate_redirects_to_fiat_url` | `/venues/<uuid>/coordinate/` returns 302 to external booking URL |
| `TestChaperoneRosterEntry::test_coach_joins_with_delegation_proof` | POST with delegation proof writes `RosterRendezvous` with correct fields |

#### `tests/test_visibility.py` — Privacy Boundaries (3 tests)

| Test | Assertion |
|---|---|
| `TestAnonymousScrapingBlock::test_unauthenticated_sees_only_public_matches` | 3 seeded matches (PUBLIC, AUTHENTICATED, soccer_u10) → unauthenticated client sees exactly 1 (PUBLIC only) |
| `TestAutomatedCoercionGuard::test_youth_tag_forces_visibility_override_on_save` | `activity_tag='basketball_u12'` with explicit `visibility_tier='PUBLIC'` → `save()` overrides to `YOUTH_RESTRICTED` |
| `TestAutomatedCoercionGuard::test_non_youth_tag_preserves_explicit_visibility` | `activity_tag='mens_pickup'` with `visibility_tier='PUBLIC'` → remains `PUBLIC` |

#### `tests/test_admin.py` — Administrative Immutability (1 test)

| Test | Assertion |
|---|---|
| `TestCryptographicFieldUneditability::test_roster_crypto_fields_are_readonly_in_admin` | Admin change form for `RosterRendezvous` contains `cryptographic_signature` and `parent_delegation_proof` as visible text but no editable `<input>` or `<textarea>` elements |

### 5.5 Management Commands

```bash
# Seed development fixture data
uv run python manage.py seed_mesh_fixtures
```

**Seed Data:**

| Entity | Count | Details |
|---|---|---|
| Parent Users | 3 | Ed25519 DID usernames, unusable passwords |
| Dependent Slots | 3 | 2 for user 1 (index 0, 1), 1 for user 2 (index 0) |
| Venues | 3 | `dkc.il.us` × 2, `cook.il.us` × 1 |
| Match Events | 3 | 1 PUBLIC, 1 auto-coerced to YOUTH_RESTRICTED, 1 AUTHENTICATED |

### 5.6 Running Tests

```bash
uv run pytest -v
```

**Expected output:** 24 passed in ~5s

### 5.7 Project File Tree

```
iyou_play/
├── apps/
│   └── core/
│       ├── __init__.py
│       ├── admin.py                  # Hardened ModelAdmin registrations
│       ├── apps.py                   # CoreConfig
│       ├── context_processors.py     # ecosystem_context processor
│       ├── middleware.py              # GeographicRoutingMiddleware
│       ├── models.py                 # SportVenue, PlayMatchEvent, DependentTokenSlot, RosterRendezvous
│       ├── urls.py                   # Core view routing (app_name="core")
│       ├── views.py                  # match_board, venue_redirect, family_enclave, roster_join
│       ├── management/
│       │   └── commands/
│       │       └── seed_mesh_fixtures.py
│       └── migrations/
│           ├── 0001_initial.py
│           ├── 0002_rosterrendezvous_parent_delegation_proof.py
│           └── 0003_playmatchevent_visibility_tier.py
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py                   # OIDC-only auth, session/cookie isolation
│   ├── urls.py                       # Root URL configuration
│   └── wsgi.py                       # WSGI entry point
├── templates/
│   ├── base.html                     # Layer 2: Theme-reactive shell frame
│   ├── includes/
│   │   ├── _ecosystem_bar.html       # Layer 0: Navigation + bridge probe
│   │   └── _standard_header.html     # Layer 1: Key status + theme toggle
│   └── core/
│       ├── family_enclave.html       # Blind token dashboard + vault resolution
│       ├── match_board.html          # Geographic-scoped match listing
│       └── roster_confirm.html       # Roster entry confirmation
├── tests/
│   ├── __init__.py
│   ├── test_admin.py                 # 1 test: cryptographic field immutability
│   ├── test_middleware.py            # 13 tests: geographic routing invariants
│   ├── test_models.py                # 4 tests: zero-KPI, integrity, scoping, delegation
│   ├── test_views.py                 # 3 tests: scoped filtering, redirection, chaperone entry
│   └── test_visibility.py            # 3 tests: scraping block, coercion guard
├── docs/
│   └── PLAY_DEVELOPER_GUIDE.md       # This document
├── .env.example
├── manage.py
├── pyproject.toml
├── ruff.toml
└── README.md
```
