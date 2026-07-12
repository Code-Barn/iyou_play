import re
import uuid

from django.conf import settings
from django.db import models

VISIBILITY_CHOICES = [
    ("PUBLIC", "Public Discovery"),
    ("AUTHENTICATED", "Authenticated Grid Only"),
    ("YOUTH_RESTRICTED", "Youth/Minor Enclave Gate"),
]

_YOUTH_PATTERN = re.compile(r"_u\d+|youth", re.IGNORECASE)


class SportVenue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    geographic_scope = models.CharField(max_length=64, db_index=True)
    venue_slug = models.SlugField(max_length=100)
    venue_type = models.CharField(max_length=50)
    fiat_coordination_url = models.URLField(
        blank=True,
        help_text=(
            "Defensive 0% take-rate front-channel direct rental redirect link. "
            "This URL is a pass-through to an external fiat payment or booking "
            "surface. The platform takes no commission and holds no custody of "
            "funds -- it exists solely as a convenience pointer for users who "
            "choose to coordinate outside the mesh."
        ),
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["geographic_scope", "venue_slug"],
                name="unique_venue_per_scope",
            ),
        ]

    def __str__(self):
        return f"{self.venue_slug} ({self.geographic_scope})"


class PlayMatchEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey(
        SportVenue,
        on_delete=models.CASCADE,
        related_name="matches",
    )
    organizer_did = models.CharField(max_length=255, db_index=True)
    activity_tag = models.CharField(max_length=50, db_index=True)
    starts_at_unix = models.PositiveBigIntegerField()
    max_players = models.PositiveIntegerField(default=10)
    is_active = models.BooleanField(default=True)
    visibility_tier = models.CharField(
        max_length=20,
        choices=VISIBILITY_CHOICES,
        default="PUBLIC",
    )

    def save(self, *args, **kwargs):
        if _YOUTH_PATTERN.search(self.activity_tag):
            self.visibility_tier = "YOUTH_RESTRICTED"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Match {self.id} @ {self.venue}"


class DependentTokenSlot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="dependents",
    )
    dependent_index = models.PositiveIntegerField()
    age_bracket_credential = models.TextField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["parent_user", "dependent_index"],
                name="unique_dependent_index_per_parent",
            ),
        ]

    def __str__(self):
        return f"Dependent {self.dependent_index} of {self.parent_user_id}"


class RosterRendezvous(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    match = models.ForeignKey(
        PlayMatchEvent,
        on_delete=models.CASCADE,
        related_name="roster",
    )
    participant_did = models.CharField(max_length=255, db_index=True)
    dependent_slot = models.ForeignKey(
        DependentTokenSlot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    cryptographic_signature = models.CharField(max_length=256)
    parent_delegation_proof = models.TextField(
        blank=True,
        null=True,
        help_text=(
            "Parent-signed cryptographic delegation statement for temporary "
            "caretakers/coaches."
        ),
    )

    def __str__(self):
        return f"Roster {self.participant_did} -> Match {self.match_id}"
