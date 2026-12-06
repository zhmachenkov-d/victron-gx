"""Support for Victron GX text entities."""

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from victron_mqtt import (
    Device as VictronVenusDevice,
    Metric as VictronVenusMetric,
    MetricKind,
    WritableMetric as VictronVenusWritableMetric,
)

from .entity import VictronBaseEntity
from .hub import VictronGxConfigEntry

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0  # There is no I/O in the entity itself.


async def async_setup_entry(
    _hass: HomeAssistant,
    config_entry: VictronGxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Victron GX text entities from a config entry."""
    hub = config_entry.runtime_data
    seen_unique_ids: set[str] = set()

    def on_new_metric(
        device: VictronVenusDevice,
        metric: VictronVenusMetric,
        device_info: DeviceInfo,
        installation_id: str,
    ) -> None:
        """Handle new text metric discovery."""
        if not isinstance(metric, VictronVenusWritableMetric):
            _LOGGER.warning("Skipping non-writable text metric: %s", metric)
            return
        unique_id = f"{installation_id}_{metric.unique_id}"
        if unique_id in seen_unique_ids:
            _LOGGER.debug("Skipping duplicate text metric: %s", unique_id)
            return
        seen_unique_ids.add(unique_id)

        async_add_entities([VictronText(device, metric, device_info, installation_id)])

    hub.register_new_metric_callback(MetricKind.TEXT, on_new_metric)


class VictronText(VictronBaseEntity, TextEntity):
    """Implementation of a Victron GX text entity."""

    def __init__(
        self,
        device: VictronVenusDevice,
        metric: VictronVenusWritableMetric,
        device_info: DeviceInfo,
        installation_id: str,
    ) -> None:
        """Initialize the text entity."""
        super().__init__(device, metric, device_info, installation_id)
        self._attr_native_value = VictronText._to_native_value(metric.value)

    @callback
    def _on_update_cb(self, value: Any) -> None:
        self._attr_native_value = VictronText._to_native_value(value)
        self.async_write_ha_state()

    async def async_set_value(self, value: str) -> None:
        """Set a new text value."""
        if TYPE_CHECKING:
            assert isinstance(self._metric, VictronVenusWritableMetric)
        await self.hass.async_add_executor_job(self._metric.set, value)

    @staticmethod
    def _to_native_value(value: Any) -> str | None:
        """Convert a Victron metric value to a Home Assistant text value."""
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return str(value)
