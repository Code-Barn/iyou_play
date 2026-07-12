from django.contrib import admin

from apps.core.models import (
    DependentTokenSlot,
    PlayMatchEvent,
    RosterRendezvous,
    SportVenue,
)


@admin.register(SportVenue)
class SportVenueAdmin(admin.ModelAdmin):
    list_display = ("id", "geographic_scope", "venue_slug", "venue_type")
    list_filter = ("geographic_scope", "venue_type")
    search_fields = ("venue_slug", "geographic_scope")


@admin.register(PlayMatchEvent)
class PlayMatchEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "venue",
        "activity_tag",
        "starts_at_unix",
        "visibility_tier",
        "is_active",
    )
    list_filter = (
        "venue__geographic_scope",
        "visibility_tier",
        "is_active",
    )
    search_fields = ("organizer_did", "activity_tag")
    readonly_fields = ("organizer_did",)


@admin.register(DependentTokenSlot)
class DependentTokenSlotAdmin(admin.ModelAdmin):
    list_display = ("id", "parent_user", "dependent_index")
    search_fields = ("parent_user__username",)
    readonly_fields = ("age_bracket_credential",)


@admin.register(RosterRendezvous)
class RosterRendezvousAdmin(admin.ModelAdmin):
    list_display = ("id", "match", "participant_did", "dependent_slot")
    search_fields = ("participant_did",)
    readonly_fields = ("cryptographic_signature", "parent_delegation_proof")
