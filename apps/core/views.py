import logging

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import (
    DependentTokenSlot,
    PlayMatchEvent,
    RosterRendezvous,
    SportVenue,
)

logger = logging.getLogger(__name__)


def match_board(request):
    scope = getattr(request, "geographic_scope", None)
    if scope is None:
        matches = PlayMatchEvent.objects.none()
        scope_label = None
    else:
        qs = PlayMatchEvent.objects.filter(
            venue__geographic_scope=scope,
            is_active=True,
        ).select_related("venue")
        if not request.user.is_authenticated:
            qs = qs.filter(visibility_tier="PUBLIC")
        matches = qs
        scope_label = scope

    return render(request, "core/match_board.html", {
        "matches": matches,
        "scope_label": scope_label,
    })


def venue_redirect(request, venue_id):
    venue = get_object_or_404(SportVenue, pk=venue_id)
    logger.info(
        "VENUE_REDIRECT: 0%% take-rate pass-through | venue=%s | "
        "scope=%s | target=%s | processing_fee=$0.00",
        venue.venue_slug,
        venue.geographic_scope,
        venue.fiat_coordination_url,
    )
    return HttpResponseRedirect(venue.fiat_coordination_url)


@login_required
def family_enclave(request):
    dependents = request.user.dependents.all()
    return render(request, "core/family_enclave.html", {
        "dependents": dependents,
    })


@login_required
@require_POST
def roster_join(request, match_id):
    match = get_object_or_404(PlayMatchEvent, pk=match_id, is_active=True)

    participant_did = request.POST.get("participant_did", "").strip()
    cryptographic_signature = request.POST.get("cryptographic_signature", "").strip()
    dependent_slot_id = request.POST.get("dependent_slot_id", "").strip() or None

    if not participant_did or not cryptographic_signature:
        raise Http404("participant_did and cryptographic_signature are required")

    dependent_slot = None
    if dependent_slot_id:
        try:
            dependent_slot = DependentTokenSlot.objects.get(pk=dependent_slot_id)
        except DependentTokenSlot.DoesNotExist:
            raise Http404("Dependent slot not found")

        if dependent_slot.parent_user_id != request.user.pk:
            delegation = request.POST.get("parent_delegation_proof", "").strip()
            if not delegation:
                raise Http404(
                    "Delegation proof required for non-owned dependent slot"
                )

    roster = RosterRendezvous.objects.create(
        match=match,
        participant_did=participant_did,
        dependent_slot=dependent_slot,
        cryptographic_signature=cryptographic_signature,
        parent_delegation_proof=request.POST.get("parent_delegation_proof", ""),
    )

    return render(request, "core/roster_confirm.html", {
        "roster": roster,
    })
