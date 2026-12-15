import os
import sys

import skinloader
skinloader.resync_skins()
import functions
from __main__ import *
from functions import *
from check_button import *
varinit.last_button_state = last_button_state
varinit.button = button
varinit.gbutton = gbutton
varinit.debounce_delay = debounce_delay

def check_button():
    b = check_if_button_pressed()
    if b == 1:
        handle_button_event(1)
    elif b == 2:
        handle_button_event(2)

delay = version_delay()

from functions import refresh
disp_init()
functions._hand_over_wifi_power()
# Native navbar expects True when the display is OFF.
import load_settings

def _led_hook(toggle=True):
    if toggle:
        functions.toggle_screen()
    return not bool(varinit.on_off_counter)

load_settings.led_hook = _led_hook
load_settings.led_off = False
# Convert old settings once; all subsequent runtime decisions use skin IDs.
if skinloader.migrate_settings(varinit.settings):
    functions.savesettings()
_active_view_id = functions.get_skin()
functions.classic_refresh_times = int(delay + varinit.settings['scroll']) + delay * 2
if wifi.radio.connected:
    functions.station_loading_splash(startup=True)
skinloader.activate(_active_view_id, splash=False)
_active_view_id = functions.get_skin()
varinit.shared['force_view_rebuild'] = 0
try:
    if wifi.radio.connected == True:
        with open("/settings.txt") as f:
            data = json.loads(f.read())
            for line in data:
                if line == "ssid": varinit.settings["ssid"] = data["ssid"]
                if line == "password": varinit.settings["password"] = data["password"]
except Exception as e:
    print("Error loading underlying WIFI settings:", e)
while not varinit.exit:
    while wifi.radio.connected == False and not varinit.exit:
        try: wifi.radio.stop_ap()
        except: pass

        start_ap()
        if varinit.tg3.y == 32: functions.switch(force=True, wifi_screen=True)
        varinit.reset_timer = time.monotonic()
        while wifi.radio.connected == False and not varinit.exit:
            if time.monotonic() > varinit.reset_timer + varinit.network_delay and not time_button():
                varinit.reset_timer = time.monotonic()
                wifiattempt(errmsg=False, _timeout=10, skipversion=True)
                update_screen()
            ampule.listen(socket)
            if check_if_button_pressed() == 2: varinit.exit = True
    if varinit.exit: break
    if not functions.active_skin_is_classic_ticker() and not varinit.tg3.y == 0: functions.switch(force=False, _cls=bottom)
    varinit.first_start = False
    if not __import__("__main__").settings.get("keep_setup_network", 1):
        try: wifi.radio.stop_ap()
        except Exception as exc: print("stop_ap:", exc)
    x = 1
    while wifi.radio.connected == True and not varinit.exit:
        x = 1 - x
        if x:
            ampule.listen(socket)
            check_button()
        _fetch_mode = functions.low_fetch_state()
        if _fetch_mode == 'skip':
            time.sleep(0.01)
            continue
        if _fetch_mode == 'probe' and not varinit.shared.get('force_view_rebuild'):
            functions.request_view_rebuild()
        _requested_id = functions.get_skin()
        _rebuild_requested = int(varinit.shared.get('force_view_rebuild', 0))
        if _requested_id != _active_view_id or _rebuild_requested:
            _view_changed = _requested_id != _active_view_id
            varinit.shared['force_view_rebuild'] = 0
            functions.classic_refresh_times = int(delay + varinit.settings['scroll']) + delay * 2
            if _view_changed:
                skinloader.activate(_requested_id, splash=True, apply_defaults=True)
            else:
                if _rebuild_requested == 2:
                    view_switch_loading(2.0)
                skinloader.refresh_settings()
            _active_view_id = functions.get_skin()
            varinit.shared['scroll_timer'] = time.monotonic()
            continue
        skinloader.animate_tick()
        _active_view_id = functions.get_skin()
