"""Constants for the Meter History integration."""

DOMAIN = "meter_history"
VERSION = "0.5.0"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

PANEL_URL_PATH = "meter-history"
PANEL_TITLE = "Meter History"
PANEL_ICON = "mdi:counter"
PANEL_ELEMENT = "meter-history-panel"
PANEL_STATIC_URL = "/meter_history_static"
PANEL_MODULE_FILE = "meter-history-panel.js"

SIGNAL_METERS_UPDATED = f"{DOMAIN}_meters_updated"
