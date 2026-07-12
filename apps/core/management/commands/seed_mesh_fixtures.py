from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from apps.core.models import (
    DependentTokenSlot,
    PlayMatchEvent,
    SportVenue,
)

PARENT_DIDS = [
    "did:key:z6MknA51zaT8CpPx3qvAoqHDiXpSZnp4EqpQnw8FKbnbR5YV",
    "did:key:z6Mkuw8Y4pYg6X5fTh8MvPnS7ZpQ2wK9mX5bT7nR3mW4vX",
    "did:key:z6Mkx8Y2pWg4X5fTh9MvPnS8ZpQ3wK0mX6bT8nR4mW5vY",
]

DEPENDENT_SLOTS = [
    {"parent_index": 0, "slots": [
        {"index": 0, "credential": "credential:age_bracket:minor_under_13:v1::a1b2c3d4e5f6"},
        {"index": 1, "credential": "credential:age_bracket:minor_13_15:v1::f6e5d4c3b2a1"},
    ]},
    {"parent_index": 1, "slots": [
        {"index": 0, "credential": "credential:age_bracket:minor_under_13:v1::9a8b7c6d5e4f"},
    ]},
]

VENUES = [
    {
        "geographic_scope": "dkc.il.us",
        "venue_slug": "dekalb-fieldhouse",
        "venue_type": "basketball_court",
        "fiat_coordination_url": "https://rentals.dekalb.gov/fieldhouse/",
    },
    {
        "geographic_scope": "dkc.il.us",
        "venue_slug": "niu-rec-turf",
        "venue_type": "soccer_field",
        "fiat_coordination_url": "https://niu.edu/recsports/venues/",
    },
    {
        "geographic_scope": "cook.il.us",
        "venue_slug": "lincoln-park-courts",
        "venue_type": "tennis_court",
        "fiat_coordination_url": "https://chicagoparkdistrict.com/venues/",
    },
]

MATCH_EVENTS = [
    {"venue_slug": "dekalb-fieldhouse", "tag": "mens_pickup", "visibility": "PUBLIC"},
    {"venue_slug": "niu-rec-turf", "tag": "youth_soccer_u10", "visibility": "PUBLIC"},
    {"venue_slug": "lincoln-park-courts", "tag": "adult_league_b", "visibility": "AUTHENTICATED"},
]


class Command(BaseCommand):
    help = "Seed the mesh fixture data for development and demonstration."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Clearing existing fixture data..."))
        RosterRendezvous = PlayMatchEvent._meta.get_field("roster").related_model
        RosterRendezvous.objects.all().delete()
        PlayMatchEvent.objects.all().delete()
        DependentTokenSlot.objects.all().delete()
        SportVenue.objects.all().delete()
        User.objects.filter(username__startswith="did:key:").delete()

        self.stdout.write(self.style.NOTICE("Creating parent user profiles..."))
        users = []
        for did in PARENT_DIDS:
            user = User.objects.create_user(username=did, email=None)
            user.set_unusable_password()
            user.save()
            users.append(user)
        self.stdout.write(self.style.SUCCESS(f"  Created {len(users)} parent users."))

        self.stdout.write(self.style.NOTICE("Creating anonymized minor token slots..."))
        slot_count = 0
        for entry in DEPENDENT_SLOTS:
            user = users[entry["parent_index"]]
            for slot_data in entry["slots"]:
                DependentTokenSlot.objects.create(
                    parent_user=user,
                    dependent_index=slot_data["index"],
                    age_bracket_credential=slot_data["credential"],
                )
                slot_count += 1
        self.stdout.write(self.style.SUCCESS(f"  Created {slot_count} dependent token slots."))

        self.stdout.write(self.style.NOTICE("Seeding sports venues..."))
        venues = {}
        for v in VENUES:
            venue = SportVenue.objects.create(**v)
            venues[v["venue_slug"]] = venue
        self.stdout.write(self.style.SUCCESS(f"  Created {len(venues)} venues."))

        self.stdout.write(self.style.NOTICE("Seeding match events..."))
        event_count = 0
        for ev in MATCH_EVENTS:
            venue = venues[ev["venue_slug"]]
            match = PlayMatchEvent(
                venue=venue,
                organizer_did=f"did:pl:seed_organizer_{ev['tag']}",
                activity_tag=ev["tag"],
                starts_at_unix=1752000000,
                visibility_tier=ev["visibility"],
            )
            match.save()
            event_count += 1
        self.stdout.write(self.style.SUCCESS(f"  Created {event_count} match events."))

        youth_count = PlayMatchEvent.objects.filter(
            visibility_tier="YOUTH_RESTRICTED"
        ).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"  Youth enforcement check: {youth_count} events auto-coerced to "
                f"YOUTH_RESTRICTED."
            )
        )
        self.stdout.write(self.style.SUCCESS("Mesh fixture seeding complete."))
