"""All on / All off buttons on each amp device, and opt-in EQ reset per zone."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import device_info_for
from .coordinator import C4AudioCoordinator
from .entity import adopt_zone_area
from .entity_ids import entity_unique_id


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: C4AudioCoordinator = entry.runtime_data
    entities: list[ButtonEntity] = [
        C4AllButton(coordinator, "on"),
        C4AllButton(coordinator, "off"),
    ]
    if coordinator.advanced_eq_enabled:
        entities.extend(C4ResetEqButton(coordinator, zone) for zone in coordinator.enabled_zones)
    async_add_entities(entities)


class C4AllButton(CoordinatorEntity[C4AudioCoordinator], ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: C4AudioCoordinator, action: str) -> None:
        super().__init__(coordinator)
        self._action = action
        self._attr_unique_id = entity_unique_id(coordinator.entry, f"all_{action}")
        self._attr_device_info = device_info_for(coordinator)
        self._attr_translation_key = "all_on" if action == "on" else "all_off"
        self._attr_icon = "mdi:play-circle" if action == "on" else "mdi:stop-circle-outline"

    async def async_press(self) -> None:
        if self._action == "on":
            await self.coordinator.async_turn_on_all()
        else:
            await self.coordinator.async_turn_off_all()


class C4ResetEqButton(CoordinatorEntity[C4AudioCoordinator], ButtonEntity):
    """Composer's Reset to Defaults for one zone: flat EQ and tone, default shelves."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:restore"

    def __init__(self, coordinator: C4AudioCoordinator, zone: int) -> None:
        super().__init__(coordinator)
        self._zone = zone
        self._attr_unique_id = entity_unique_id(coordinator.entry, f"zone_{zone}_eq_reset")
        self._attr_device_info = device_info_for(coordinator)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        adopt_zone_area(self.hass, self.coordinator, self.entity_id, self._zone)

    @property
    def name(self) -> str:
        return f"{self.coordinator.zone_names[self._zone - 1]} reset EQ"

    async def async_press(self) -> None:
        await self.coordinator.async_reset_eq(self._zone)
