"""Capteur « Prochain cours » : la date du prochain cours réservé, et tous les cours à venir (favoris compris) en attributs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import short_name
from .entity import NutnessEntity

# `pending` : réservation demandée pendant une panne du club, comptée mais jamais « prochain cours ».
ACTIVE = ("booked", "waiting", "planned")


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([NutnessNextClassSensor(entry.runtime_data, "next_class")])


class NutnessNextClassSensor(NutnessEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:dumbbell"
    # Cours des amis : pour la carte seulement, pas dans l'historique.
    _unrecorded_attributes = frozenset({"nutness_friends"})

    def _next(self) -> dict | None:
        return next((b for b in self.bookings if b.get("status") in ACTIVE), None)

    @property
    def native_value(self) -> datetime | None:
        b = self._next()
        return datetime.fromisoformat(b["datetime"]) if b else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        club = self.coordinator.club
        b = self._next()
        return {
            "activity": short_name(b["activities"][0], club) if b and b.get("activities") else None,
            "status": b.get("status") if b else None,
            "club": club,
            "count": sum(1 for x in self.bookings if x.get("status") in (*ACTIVE, "pending")),
            "nutness_bookings": [
                {
                    "date": x["date"],
                    "time": x["time"],
                    "datetime": x["datetime"],
                    "activity": (x.get("activities") or ["?"])[0],
                    "status": x.get("status"),
                    "waiting_position": x.get("waiting_position"),
                    "waiting_count": x.get("waiting_count"),
                    "scheduled_at": x.get("scheduled_at"),
                    "error": x.get("error"),
                    "end_time": x.get("end_time"),
                    "pending_action": x.get("pending_action"),
                    "pending_id": x.get("pending_id"),
                    "pending_error": x.get("pending_error"),
                }
                for x in self.bookings
            ],
            "nutness_friends": [
                {
                    "id": f.get("id"),
                    "first_name": f.get("first_name"),
                    "letters": f.get("letters"),
                    "color": f.get("color"),
                    "bookings": f.get("bookings") or [],
                }
                for f in (self.coordinator.data or {}).get("friends", [])
            ],
        }
