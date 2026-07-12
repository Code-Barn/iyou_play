# iyou play

Sovereign, zero-custody coordinate discovery and sports matchup network.

## Objective

`iyou play` is a decentralized recreation mesh that enables geographic-local sports match discovery, venue coordination, and roster management without custody of user funds or personally identifiable information. The platform operates as part of the broader `iyou.me` ecosystem alongside `wun`, `talk`, and `clar`.

## Technical Architecture

### Right-to-Left Subdomain Routing

The `GeographicRoutingMiddleware` inspects `request.get_host()`, strips `www.` and the base domain (`play.iyou.me` or `localhost`), then evaluates remaining subdomain tokens right-to-left:

- **Protected keywords** (`admin`, `api`, `mods`, `devs`) bypass geographic extraction
- **Valid ISO country codes** (e.g., `us`, `uk`) trigger geographic hierarchy validation
- Tiers are validated: `[county].[state].[country]` against hardcoded US state/county/ISO dictionaries
- Invalid structures raise `Http404` immediately
- The verified scope is bound to `request.geographic_scope` (e.g., `dkc.il.us`)

Browse from `dkc.il.us.play.iyou.me` to see DeKalb County matches. Bare `play.iyou.me` shows a global informational state.

### Zero-PII Child Data Safety

Minor participants are protected through a `DependentTokenSlot` system:

- Parents hold `dependent_index` vectors (0, 1, 2...) in their vault
- The database stores only blind token references: a user FK, an integer index, and a cryptographic `age_bracket_credential` attestation
- No names, dates of birth, or contact information are ever written to the server
- Client-side mesh bridge loops (`http://127.0.0.1:9001/vault/resolve/`) resolve human-readable labels from the local `vault.json`

### Parent Cryptographic Delegation

The `RosterRendezvous` model supports chaperone capability through `parent_delegation_proof`:

- A parent signs a delegation statement granting a coach/guardian temporary roster access
- The coach submits the delegation proof alongside their BIP-340 Schnorr signature
- The system validates that the `dependent_slot` belongs to the claiming parent before accepting the delegation

### Polymorphic Visibility Gating

Match events are automatically classified by a `save()` override:

- Activity tags containing `_u\d+` (e.g., `_u10`, `_u14`) or `youth` are forced to `YOUTH_RESTRICTED`
- Unauthenticated users see only `PUBLIC` matches
- Authenticated users see all tiers for their region
- Youth-restricted cards render with amber security borders and capability gate badges

## Layout Layers

The template system uses a modular include architecture:

| Layer | File | Purpose |
|---|---|---|
| 0 | `templates/includes/_ecosystem_bar.html` | Ecosystem navigation bar (wun, talk, clar, play) with signature bridge probe |
| 1 | `templates/includes/_standard_header.html` | Sovereign key status, auth controls, theme toggle |
| 2 | `templates/base.html` | Shell frame with stealth/auditor theme classes, block content slot |

## Environment Interactions

### Local Signature Bridge

The ecosystem bar and family enclave templates probe `http://127.0.0.1:9001/` with a 300ms timeout to detect if the local signature bridge is active. This enables:

- Online/offline badge toggling in the ecosystem bar
- Cleartext name resolution from the local vault for dependent token slots

### Theme Modes

- **Stealth** (default): Deep dark mode (`bg-[#0B0F19] text-white`)
- **Auditor**: Ink-on-paper layout (`bg-[#F9FAFB] text-[#111827]`)

Toggle via the header switch; persisted in the `play_theme` cookie.

## Management Commands

```bash
# Seed development fixture data
uv run python manage.py seed_mesh_fixtures
```

## Running Tests

```bash
uv run pytest -v
```

## Project Structure

```
iyou_play/
├── apps/
│   └── core/
│       ├── admin.py              # Hardened ModelAdmin registrations
│       ├── context_processors.py  # Geographic scope + theme injection
│       ├── management/
│       │   └── commands/
│       │       └── seed_mesh_fixtures.py
│       ├── middleware.py          # GeographicRoutingMiddleware
│       ├── models.py             # SportVenue, PlayMatchEvent, DependentTokenSlot, RosterRendezvous
│       ├── urls.py               # Core view routing
│       └── views.py              # match_board, venue_redirect, family_enclave, roster_join
├── config/
│   ├── settings.py               # OIDC-only auth, session isolation
│   ├── urls.py                   # Root URL configuration
│   ├── asgi.py
│   └── wsgi.py
├── templates/
│   ├── base.html
│   ├── includes/
│   │   ├── _ecosystem_bar.html
│   │   └── _standard_header.html
│   └── core/
│       ├── match_board.html
│       ├── family_enclave.html
│       └── roster_confirm.html
├── tests/
│   ├── test_admin.py
│   ├── test_middleware.py
│   ├── test_models.py
│   ├── test_views.py
│   └── test_visibility.py
├── pyproject.toml
├── ruff.toml
└── manage.py
```
