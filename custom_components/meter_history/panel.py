"""Sidebar panel registration for the Meter History integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_MODULE_FILE,
    PANEL_STATIC_URL,
    PANEL_TITLE,
    PANEL_URL_PATH,
    VERSION,
)

_STATIC_REGISTERED = f"{DOMAIN}_static_registered"
_VERSIONED_STATIC_URL = f"{PANEL_STATIC_URL}/{VERSION}"


async def async_register_panel(hass: HomeAssistant) -> None:
    """
    Serve the panel files and add the admin-only sidebar entry.
    """
    await _async_register_static_path(hass)
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name=PANEL_ELEMENT,
        frontend_url_path=PANEL_URL_PATH,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{_VERSIONED_STATIC_URL}/{PANEL_MODULE_FILE}",
        require_admin=True,
        config={},
    )


def async_unregister_panel(hass: HomeAssistant) -> None:
    """
    Remove the sidebar entry.
    """
    frontend.async_remove_panel(hass, PANEL_URL_PATH)


async def _async_register_static_path(hass: HomeAssistant) -> None:
    """
    Register the static file route once under a versioned path, so updated modules bypass the browser cache.
    """
    if hass.data.get(_STATIC_REGISTERED):
        return

    frontend_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(_VERSIONED_STATIC_URL, str(frontend_dir), cache_headers=False)]
    )
    hass.data[_STATIC_REGISTERED] = True
