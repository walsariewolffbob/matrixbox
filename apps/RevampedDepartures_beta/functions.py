from __main__ import wifi, pool
import varinit, createhtml, microcontroller, json, ipaddress
from varinit import *
import random
try:
    import bitmaptools as _bitmaptools
except ImportError:
    _bitmaptools = None

_fetch_animation = None
_stepped_failures = 0
_stepped_disabled = False
_idle_next = 0
_in_fetch_animation = False

mac = [hex(i) for i in wifi.radio.mac_address]
id = "".join(mac)

ap_name = "matrixbox-" + "".join(mac).replace("0x","")[:3]

def pwd_gen(): return id.replace("0x","")[:8]
def cls(__screen, _refresh=False):
    global _fetch_animation
    # Once a visible frame is cleared, no old animation may paint over it.
    if not _in_fetch_animation and (__screen is top or __screen is bottom or __screen is topbottom):
        _fetch_animation = None
    __screen.fill(0)
    if _refresh: refresh()
def reset():
    displayio.release_displays()
    microcontroller.reset()
def strlen(_string):
    font = fonts[varinit.currentfont]
    total = 0
    for c in _string:
        if isinstance(_string, str) and c != LOGO_CHAR: c = c.lower()
        if c == LOGO_CHAR and c not in font: c = "%"
        if c not in font: c = "_"
        total += font[c][0]
    return total

def parse_data_server(value):
    value = str(value).strip()
    if value.lower() == "default": return "", 90
    if value.startswith("http://"): value = value[7:]
    value = value.rstrip("/")
    host, sep, port = value.partition(":")
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
    if not host or len(host) > 253 or any(c not in allowed for c in host):
        raise ValueError("Invalid server hostname")
    if sep and (not port or not port.isdigit()):
        raise ValueError("Invalid server port")
    port = int(port) if sep else 90
    if not 1 <= port <= 65535: raise ValueError("Invalid server port")
    return host, port

def data_server():
    try:
        host = varinit.settings.get("data_host") or "data.t-skylt.se"
        return parse_data_server(str(host) + ":" + str(varinit.settings.get("data_port", 90)))
    except (ValueError, TypeError):
        return "data.t-skylt.se", 90

_latest_errors = {}
_ERROR_PREFIX = 'RevampedDepartures: '

def _clean_error(text):
    text = str(text).replace('\r', ' ').replace('\n', ' ')
    if text.startswith(_ERROR_PREFIX): text = text[len(_ERROR_PREFIX):]
    # Avoid exposing credentials in the diagnostic window or system log.
    for key in ('password', 'dk_api_key'):
        secret = str(varinit.settings.get(key, '') or '')
        if secret and secret != 'none': text = text.replace(secret, '[redacted]')
    return text[:1024]

def remember_error(text):
    text = _clean_error(text)
    _latest_errors['app'] = text
    if text.startswith('SkinStore: '): _latest_errors['store'] = text
    return text

def latest_error(scope='app'):
    if scope not in _latest_errors:
        last = ''
        try:
            import load_settings
            with open(load_settings.ERROR_LOG, 'rb') as f:
                lines = f.read().decode('utf-8').split('\n')
            prefix = _ERROR_PREFIX + ('SkinStore: ' if scope == 'store' else '')
            for line in reversed(lines):
                if prefix in line:
                    last = line.split(_ERROR_PREFIX, 1)[1]
                    break
                if scope == 'app' and 'RevampedDepartures could not start:' in line:
                    last = line
                    break
        except Exception:
            pass
        _latest_errors[scope] = _clean_error(last)
    return _latest_errors[scope] or 'No errors recorded.'

def gui_notify(text, kind='info', detail=None):
    if kind == 'error':
        error = remember_error(text if detail is None else detail)
        text = error if detail is None else _clean_error(text)
    try:
        import load_settings
        load_settings.notify(str(text), kind)
        if kind == 'error': load_settings.log_error(_ERROR_PREFIX + error)
    except Exception:
        pass

def _status_label(key, fallback):
    return dicts.language[varinit.settings["language"]]["display"].get(key, fallback)

def status_text(msg):
    return str(msg).strip().lstrip("^").strip().rstrip(":. ") + "..."

def prompt_text(msg):
    return str(msg).strip().rstrip(":. ") + " >"

def _status(msg):
    varinit.active_message = True
    return [["1", status_text(msg), "", "", ""]]

def _prompt(msg):
    varinit.active_message = True
    return [["1", prompt_text(msg), "", "", ""]]

def wifi_error_text(exc):
    msg = str(exc).lower()
    if "no network with" in msg: return "Network not found"
    if "authentication" in msg: return "Wrong password"
    return "Connect failed"

def hide_scroll_layers(clear_state=True):
    # List scrolling is composited into topbottom; discard its animation when
    # a splash/status takes over. Legacy TileGrids remain for external skins.
    if clear_state:
        varinit.dest_scroll_state = {}
        if "_list_ticker" in globals(): _list_ticker["active"] = False
    for layer in getattr(varinit, "dest_tgs", []): layer.hidden = True
    layer = getattr(varinit, "overlay_tg", None)
    if layer is not None: layer.hidden = True

def show_status(text, width=None, start_x=0, max_lines=None):
    if width is None:
        hide_scroll_layers()
        cls(topbottom)
    # Keep the no-departures sleep counter driven by one complete status.
    mini = varinit.settings["long"] == -1 or varinit.rotated or varinit.display.width <= 64 or (width is not None and varinit.currentfont == 2)
    font = fonts[2] if mini and len(fonts) > 2 else fonts[1]
    width = width if width is not None else varinit.display.width
    def measure(value):
        return sum(font.get(c, font["_"])[0] for c in (value.lower() if mini else value))
    lines, current = [], ""
    for word in str(text).split():
        trial = (current + " " + word).strip()
        if current and measure(trial) > width:
            lines.append(current)
            current = word
        else: current = trial
        while current and measure(current) > width:
            end = 1
            while end < len(current) and measure(current[:end+1]) <= width: end += 1
            lines.append(current[:end]); current = current[end:]
    if current: lines.append(current)
    lines = lines[:max(1, varinit.display.height // (6 if mini else 8))] or [""]
    if max_lines is not None: lines = lines[:max_lines]
    # Count the original status once, not each wrapped fragment.
    _update_nightcount(str(text))
    for i, line in enumerate(lines):
        renderstring(line, 100+i, smallfont=not mini, mini=mini, sys_msg=True, start_x=start_x,
                     clip_x=start_x+width, track_night=False)
    refresh()

_frame_departure_states = None

def begin_departure_frame():
    global _frame_departure_states
    _frame_departure_states = []

def _note_departure_result(rows):
    if _frame_departure_states is None: return rows
    if not rows:
        state = 'empty'
    elif isinstance(rows, list) and str(rows[0][0]) != '1':
        state = 'departures'
    elif isinstance(rows, list) and len(rows[0]) > 1 and str(rows[0][1]).strip().rstrip('.: ') == _status_label('no_more_departures', 'No departures').strip().rstrip('.: '):
        state = 'empty'
    else:
        state = 'unknown'
    _frame_departure_states.append(state)
    return rows

def end_departure_frame(success=True):
    global _frame_departure_states
    states = _frame_departure_states
    _frame_departure_states = None
    if not success: return
    if states:
        if states.count('empty') == len(states):
            varinit.shared['nightcount'] += 1
        elif 'departures' in states or 'unknown' in states:
            # Errors and unconfigured stations are not evidence of no service.
            varinit.shared['nightcount'] = 0
    nightcheck()

def _update_nightcount(text):
    if _frame_departure_states is not None: return
    text = str(text).strip()
    no_more = dicts.language[varinit.settings["language"]]["display"]["no_more_departures"]
    if no_more in text: varinit.shared["nightcount"] += 1
    elif text in ("-", "*", "**", "***", status_text(_status_label("no_connection", "No connection")), status_text(_status_label("data_error", "Data error"))): pass
    else:
        varinit.shared["nightcount"] = 0
    nightcheck()

LOGO_CHAR = "Ⓜ"

def temperature_check():
    if round(microcontroller.cpu.temperature) > varinit.temperature_threshold:
        print("Temp-warning: ", round(microcontroller.cpu.temperature))
        if not varinit.temperature_timer: varinit.temperature_timer = time.monotonic()
        elif time.monotonic() > varinit.temperature_timer + 60*2:
            print("Temperature fail! Restarting...")
            import safemode
    else: varinit.temperature_timer = False

def ping_screen():
    while varinit.ping:
        start_time = time.monotonic()
        _data = fetch_data(*data_server(), args="/get_departures?country=se&operator=sl&station=9001", )
        end_time = time.monotonic()
        varinit.ping_list.append(int(end_time - start_time))
        print("temp: ", str(round(microcontroller.cpu.temperature)))
        if len(varinit.ping_list) > 5: varinit.ping_list.pop(0)
        sysprint(str(varinit.ping_list), 0, color="red", shading=True, _refresh=True, ontop=True)
    return True

def ad_message():
    varinit.ad_timer = time.monotonic()
    data = fetch_data(host="data.t-skylt.se", port=89, args="/settings?ad")
    ad = json.loads(data)
    return str(ad[1]) if ad[0] else False

def handle_button_event(event):
    event = int(event)

    if event == 1:
        if int(varinit.settings.get("button_mode", 0)):
            _combined = int(varinit.settings.get(
                "station_selection_mode",
                1 if int(varinit.settings.get("multiple", 0)) else 0
            )) == 1

            try:
                from skinloader import renderer_view_options
                if _combined:
                    _next_mode = "list"
                    if _next_mode is None:
                        return
                else:
                    _modes = [item["id"] for item in renderer_view_options()]
                    if not _modes:
                        return
                    _current = get_skin()
                    try:
                        _index = _modes.index(_current)
                    except ValueError:
                        _index = -1
                    _next_mode = _modes[(_index + 1) % len(_modes)]

                request_view_change(_next_mode)
            except Exception as e:
                print("VIEW button cycle error:", e)

        else:
            toggle_screen()

    elif event == 2:
        _long_mode = int(varinit.settings.get("long_button_mode", 2))

        if _long_mode == 0:
            toggle_screen()

        elif _long_mode == 1:

            _saved_short_mode = int(varinit.settings.get("button_mode", 0))
            varinit.settings["button_mode"] = 1
            try:
                handle_button_event(1)
            finally:
                varinit.settings["button_mode"] = _saved_short_mode

        else:
            varinit.exit = True

def check_button():
    if varinit.last_button_state:
        if not varinit.button.value:
            varinit.time.sleep(varinit.debounce_delay)
            if not varinit.button.value:
                varinit.shared["nightcount"] = 0
                x = 0
                while not varinit.button.value and x < varinit.button_delay * 2:
                    x += 1
                if x > varinit.button_delay and not varinit.group.hidden:
                    handle_button_event(2)
                else:
                    handle_button_event(1)
    varinit.last_button_state = varinit.button.value

def check_timer():
    try:
        _advance_departure_clock()
        if _clock_epoch is None: return True
        now = compare_time(varinit._currenttime)
        timers = varinit.settings['timer']
        weekday = dicts.weekday.index(varinit.today)
        previous = dicts.weekday[(weekday-1) % 7]
        current = None
        for day, period in timers.items():
            if not period: continue
            if isinstance(period, dict):
                start, end = compare_time(period['start']), compare_time(period['end'])
            else:
                start, end = compare_time(period[0]), compare_time(period[1])
            if day[:3] == previous and end != 0 and end < start and now < end:
                return True
            if day[:3] == varinit.today:
                current = (start, end)
        if current is None: return True
        start, end = current
        if start == end: return True
        if end == 0: end = 1440
        return start <= now < end if start < end else now >= start
    except Exception as exc:
        print('Timer:', exc)
        return True

def compare_time(time1):
    hour, minute = time1.split(":")
    return int(hour)*60 + int(minute)

def _hand_over_wifi_power():
    # Transfer a non-default legacy choice once; system owns power thereafter.
    if varinit.settings.get("tx_power_moved"): return
    try:
        import __main__
        power = float(varinit.settings.get("power", 20))
        if 7 <= power < 20:
            __main__.settings["wifi_power"] = power
            wifi.radio.tx_power = power
            hidden = varinit.group.hidden
            try:
                if not __main__.savesettings(__main__.settings): return
            finally:
                varinit.group.hidden = hidden
                refresh()
        varinit.settings["tx_power_moved"] = 1
        try:
            with open("settings.txt", "wb") as f:
                f.write(json.dumps(varinit.settings).encode("utf-8"))
        except Exception as exc:
            print("WiFi migration save:", exc)
    except Exception as exc:
        print("WiFi power migration:", exc)

def version_delay(slowdown=False):
    try:
        if slowdown:
            if slowdown == 1:
                if varinit.cpver == 9 and varinit.if_long > 128: microcontroller.cpu.frequency = 80000000
            elif slowdown == 2:
                if varinit.cpver == 9 and varinit.if_long > 128: microcontroller.cpu.frequency = 160000000
            return
    except: pass
    varinit.button_delay = 20000
    try: microcontroller.cpu.frequency = 160000000
    except: pass
    return 100

def reset_scroll(_delay=0):
    varinit.deviations_timer = time.monotonic()
    varinit.shared["scroll_timer"] = 0
    time.sleep(_delay)
    if varinit.first_start: return
    varinit.shared["loop_counter"] = 0

def sysprint(_string, line, color=True, cls=False, shading=False, _refresh=True, ontop=False, _delay=0):
    _invertcolor = 2 if shading else 0
    renderstring(_string + " ", line, smallfont=True, sys_msg=color, shading=shading, shade=False, invertcolor=_invertcolor, _cls=cls, ontop=ontop)
    refresh() if _refresh else None
    time.sleep(_delay)

def switch(_screen=True, _cls=False, force=False, wifi_screen=False):
    if wifi_screen:
        update_screen()
        reset_scroll()
        return
    if _cls:
        cls(_cls)

    if _screen:
        direction = -1 if force and not varinit.tg3.y == 0 or not varinit.tg3.y == 0 else 1

        if direction == -1:
            cls(topbottom)

            if not force:
                list_splash(_settings=varinit.shared["startup"])

            if wifi_screen:
                update_screen()

            varinit.tg1.y = 0
            varinit.tg2.y = 16
            varinit.tg3.y = 32

        else:
            renderstring(
                varinit.text[4] + varinit.settings["stations"]["1"]["mystation"][:16],
                1, 0, large=True, _cls=top
            )

            varinit.tg1.y = -32
            varinit.tg2.y = -16
            varinit.tg3.y = 0

        refresh()

    cls(bottom, _refresh=True)
    reset_scroll()

def view_switch_loading(_delay=2.0):
    clear_connection_warning()
    # Skin renderers may temporarily reuse palette slots 3-5 for dynamic
    # colours. Restore the standard UI/logo palette before drawing the
    # changeover splash so the multicolour MatrixBOX M is deterministic.
    try:
        _ui_palette = {
            3: 0x000765,
            4: (100, 0, 0),
            5: (20, 20, 20),
        }
        for _index, _colour in _ui_palette.items():
            varinit.palette[_index] = _colour
            try:
                varinit.overlay_palette[_index] = _colour
            except Exception:
                pass
    except Exception as e:
        print("Splash palette restore warning:", e)

    try:
        varinit.tg1.x = 0
        varinit.tg2.x = 0
        varinit.tg3.x = 0
    except: pass
    cls(topbottom)
    varinit.tg1.y, varinit.tg2.y, varinit.tg3.y = -32, -16, 0
    list_splash(_settings=False)
    refresh()
    if _delay:
        time.sleep(_delay)

def active_skin_manifest():
    try:
        from skinloader import renderer_manifest
        return renderer_manifest(get_skin()) or {}
    except Exception:
        return {}

def active_skin_capability(name, default=False):
    manifest = active_skin_manifest()
    return bool((manifest.get("capabilities", {}) or {}).get(name, default))

def supports_long_destinations():
    return bool(active_skin_manifest().get('web_controls', {}).get('long_destinations', False))

def destination_scroll_enabled():
    return supports_long_destinations() and bool(int(varinit.settings.get('dest_scroll', 0)))

def active_skin_data_format():
    return str(active_skin_manifest().get("data_format", "rows"))

def active_skin_departure_count():
    manifest = active_skin_manifest()
    try:
        limit = int(manifest.get("departure_count", varinit.settings.get("maxdest", 1)))
    except Exception:
        limit = max(1, int(varinit.settings.get("maxdest", 1)))

    # Skins may expose a larger/smaller row capacity for a specific logical
    # display size without changing their normal-size behaviour.
    try:
        size = str(int(varinit.if_long)) + "x" + str(int(varinit.if_tall))
        by_size = manifest.get("departure_count_by_size", {}) or {}
        if size in by_size:
            limit = int(by_size[size])
    except Exception:
        pass

    combined = int(varinit.settings.get(
        "station_selection_mode",
        1 if int(varinit.settings.get("multiple", 0)) else 0
    )) == 1
    if combined:
        try:
            limit = int((manifest.get("combined_defaults", {}) or {}).get("maxdest", limit))
        except Exception:
            pass
    return max(1, limit)

def active_skin_is_classic_ticker():
    return active_skin_data_format() == "classic_ticker"

def get_skin():
    return str(varinit.settings.get('skin', 'list'))

def set_skin(skin_id):
    from skinloader import canonical_id
    skin_id = canonical_id(skin_id)
    if skin_id != get_skin():
        varinit.settings['mins'] = default_minute_suffix(skin_id)
    varinit.settings['skin'] = skin_id

def request_view_rebuild(splash=False, reset_timing=True):
    if reset_timing:
        varinit.shared["scroll_timer"] = 0
        varinit.shared["loop_counter"] = 0
    varinit.shared["force_view_rebuild"] = 2 if splash else 1

def request_view_change(skin_id):
    """Request a registered View through the standard changeover path."""
    from skinloader import canonical_id, renderer_manifest

    requested = canonical_id(skin_id)
    combined = int(varinit.settings.get(
        "station_selection_mode",
        1 if int(varinit.settings.get("multiple", 0)) else 0
    )) == 1

    if combined:
        requested = "list"
        if requested is None:
            return False

    if renderer_manifest(requested) is None:
        return False

    current = get_skin()
    if requested == current:
        return False

    set_skin(requested)
    request_view_rebuild(splash=True, reset_timing=True)
    return True

def rebuild_current_view():

    try:
        varinit.tg1.x = 0
        varinit.tg2.x = 0
        varinit.tg3.x = 0
    except: pass
    varinit.shared["scroll_timer"] = 0
    varinit.shared["loop_counter"] = 0

    try: varinit.currentfont = 0
    except: pass
    try: cls(top)
    except: pass
    try: cls(bottom)
    except: pass
    try: cls(topbottom)
    except: pass

    request_view_rebuild()
    return

def load_text():

    http = "" if int(varinit.settings["long"]) == -1 else "http://"
    if not varinit.settings["no_more_departures"]: varinit.settings["no_more_departures"] = dicts.language[settings["language"]]["display"]["no_more_departures"]
    _logo = "((" + LOGO_CHAR + " "
    return [_logo+dicts.language[settings["language"]]["display"]["sign"],
            "WIFI: " + settings["ssid"] + "      ",
            dicts.language[settings["language"]]["display"]["your_settings"],
            http,
            _logo,
            "",
            varinit.settings["no_more_departures"] + " "*200,
            dicts.language[settings["language"]]["display"]["check_connection"] + ": http://",
            "Besök t-skylt.se för driftstatus",
            dicts.language[settings["language"]]["display"]["_north_south"],
            dicts.language[settings["language"]]["display"]["_north"],
            dicts.language[settings["language"]]["display"]["_south"]]

def colors():
    factor = int(varinit.settings["brightness"])+1
    if not varinit.settings["color"]: _color = (factor*50,factor*20,0)
    elif varinit.settings["color"] == 1: _color = (factor*40,factor*20,0)
    elif varinit.settings["color"] == 2: _color = (factor*20,factor*20,factor*20)
    varinit.palette[1] = _color
    if get_skin() == "list" and _list_original_palette is not None:
        _list_icon_palette()
    try: varinit.dest_palette[1] = _color
    except: pass
    try:
        varinit.overlay_palette[1] = _color
        varinit.overlay_palette[2] = varinit.palette[2]
    except: pass

def get_deviations():
    country = varinit.settings["stations"]["1"]["country"]
    operator = varinit.settings["stations"]["1"]["operator"]
    siteid = varinit.settings["stations"]["1"]["siteid"]
    if not len(varinit.deviations_list):
        data = fetch_data(*data_server(), args="/get_deviations?country=" + country + "&operator=" + operator + "&station=" + siteid)
        data = json.loads(data)
        varinit.deviations_list = data
    print(*varinit.deviations_list, sep='\n')
    return varinit.deviations_list.pop(0)

# Shared departure clock. Absolute timestamps must remain integers on CircuitPython.
_clock_epoch = None
_clock_monotonic = None

def _sync_departure_clock(epoch):
    global _clock_epoch, _clock_monotonic
    _clock_epoch = int(epoch)
    _clock_monotonic = time.monotonic()
    return _advance_departure_clock()

def _advance_departure_clock():
    if _clock_epoch is None:
        return varinit.currenttime
    elapsed = int(max(0, time.monotonic() - _clock_monotonic))
    varinit.currenttime = _clock_epoch + elapsed
    local = time.localtime(varinit.currenttime)
    varinit._currenttime = "%02d:%02d" % (local[3], local[4])
    varinit.today = dicts.weekday[local[6]]
    return varinit.currenttime

def convert_date(dt):
    if_gmt = 60 * (60*2) if "GMT" in dt else 0
    print("■ RFC1123: ", dt)
    try: varinit.today = dt.split(",")[0].replace(" ", "")
    except: pass
    for x in dicts.weekday:
        try: dt = dt.split(x)[1][2:]
        except: continue
    _date = dt.split()[0][:2]
    __month = dt.split(_date + " ")[1][:3]
    _month = dicts.month[__month]
    _year = dt.split(__month + " ")[1][:4]
    _hour = dt.split(_year + " ")[1][:2]
    _minute = dt.split(_hour + ":")[1][:2]
    _second = dt.split(_minute + ":")[1][:2]

    if not varinit.first_start: varinit._currenttime = (_hour + ":" + _minute)
    _newtime = time.mktime(time.struct_time((int(_year), int(_month), int(_date), int(_hour), int(_minute), int(_second), 0, 0, -1)))
    return _newtime + if_gmt

def manual_dns():
    try:
        print("Attempting manual DNS settings:")
        with open("no_dhcp") as f: no_dhcp = json.loads(f.read())
        for lines in no_dhcp: print(lines, no_dhcp[lines])
        print("---------------------------------------")
        wifi.radio.stop_dhcp()
        new_ip = no_dhcp["ip"]
        new_netmask = no_dhcp["netmask"]
        new_gateway = no_dhcp["gateway"]
        new_dns = no_dhcp["dns"] if len(no_dhcp["dns"]) > 5 else "8.8.8.8"
        wifi.radio.set_ipv4_address(ipv4=ipaddress.IPv4Address(new_ip), netmask=ipaddress.IPv4Address(new_netmask), gateway=ipaddress.IPv4Address(new_gateway), ipv4_dns=ipaddress.IPv4Address(new_dns))
        print("Setting new IP: ", new_ip)
    except: pass

def wifiattempt(errmsg=True, _timeout=None, skipversion=False, use_system=True):
    if _timeout is None: _timeout = 5
    if "no_dhcp" in os.listdir(): manual_dns()

    if wifi.radio.connected == True: return
    if use_system:
        import __main__
        varinit.settings["ssid"] = __main__.settings.get("ssid", varinit.settings["ssid"])
        varinit.settings["password"] = __main__.settings.get("password", varinit.settings["password"])
    try:
        wifi.radio.enabled = True
        wifi.radio.connect(ssid=varinit.settings["ssid"], password=varinit.settings["password"].replace("%23","#"), timeout=_timeout)
        print("Connected to ", varinit.settings["ssid"])
        if not varinit.first_start: screen_message(varinit.settings["ssid"], color1=True)
    except Exception as e:
        print("WIFI fail for " + varinit.settings["ssid"] + ": ", e)
        varinit.network_delay = 20 if "authentication" in str(e).lower() else 5
        if errmsg:
            if not varinit.first_start:
                hide_scroll_layers()
                cls(topbottom)
                show_status(wifi_error_text(e))
                time.sleep(1)

def check_version():
    try:
        try:
            ver_txt = json.loads(fetch_data(host="t-skylt.se", port=80, args="/update/ver.txt",filetype="text"))
            varinit.new_ver = ver_txt["ver"]
            print(varinit.new_ver)
        except: print("Failed to download ver.txt")

        if float(varinit.new_ver) > float(varinit.settings["version"]): varinit.new_version_available = 1
        else: print("No new version available")

        try: varinit.ad_delay = ver_txt["ad_delay"]
        except: print("Failed to set advertisement-delay, using default: ", varinit.ad_delay)
        try: varinit.temperature_threshold = ver_txt["temperature_threshold"]
        except: print("Failed to set temperature_threshold, using default: ", varinit.temperature_threshold)
        try: varinit.socket_timeout = ver_txt["socket_timeout"]
        except: print("Failed to set socket_timeout, using default: ", varinit.socket_timeout)
    except:
        varinit.new_version_available = 0
        print("Failed to verify latest version")

def start_ap():
    try:

        ap_name = "matrixbox-" + "".join([hex(i) for i in wifi.radio.mac_address]).replace("0x","")[:3]
        ap_name = str(ap_name)
        wifi.radio.start_ap(ssid=ap_name)

        print("Started AP: ", varinit.ap_name)
    except Exception as e: print("Failed to start AP: ", e)

def scan():
    netlist = []
    for networks in wifi.radio.start_scanning_networks(start_channel=1, stop_channel=14):
        if not networks.ssid == varinit.settings["ssid"]: netlist.append(networks.ssid)
        print(networks.ssid)
    wifi.radio.stop_scanning_networks()
    return(netlist)

def disp_init():
    varinit.tg1, varinit.tg2 = displayio.TileGrid(top, pixel_shader=palette), displayio.TileGrid(bottom, pixel_shader=palette)
    varinit.tg3 = displayio.TileGrid(topbottom, pixel_shader=palette)
    varinit.group = displayio.Group()
    tg1group, tg2group = displayio.Group(), displayio.Group()
    tg1group.append(varinit.tg1); tg2group.append(varinit.tg2)
    varinit.group.append(tg1group); varinit.group.append(tg2group)
    tg3group = displayio.Group()
    tg3group.append(varinit.tg3)
    varinit.group.append(tg3group)
    varinit.tg1.x = 0; varinit.tg1.y = 0
    varinit.tg2.x = varinit.if_long; varinit.tg2.y = 16
    varinit.tg3.y = 32
    varinit.palette[2] = (50,50,50)
    varinit.palette[3] = 0x000765
    varinit.palette[4] = (100,0,0)
    varinit.palette[5] = (20,20,20)
    varinit.palette[6] = (20,20,20)
    varinit.palette[7] = (0,20,0)
    varinit.display.root_group = varinit.group
    varinit.text = load_text()

    _max_rows = max(8, varinit.if_tall // 6)
    _dest_bmp_w = max(400, varinit.if_long * 3)
    _dest_palette = displayio.Palette(2)
    _dest_palette[0] = 0x000000
    _dest_palette.make_transparent(0)
    _dest_palette[1] = 0xFF6600
    varinit.dest_palette = _dest_palette
    varinit.dest_bmps = [displayio.Bitmap(_dest_bmp_w, 13, 2) for _ in range(_max_rows)]
    varinit.dest_tgs = [displayio.TileGrid(varinit.dest_bmps[i], pixel_shader=_dest_palette, x=0, y=0) for i in range(_max_rows)]
    _dest_tg_group = displayio.Group()
    for _dtg in varinit.dest_tgs:
        _dtg.hidden = True
        _dest_tg_group.append(_dtg)
    varinit.group.append(_dest_tg_group)

    varinit.overlay_palette = displayio.Palette(10)
    for _i in range(10): varinit.overlay_palette[_i] = varinit.palette[_i]
    varinit.overlay_palette.make_transparent(0)
    varinit.overlay_bmp = displayio.Bitmap(topbottom.width, topbottom.height, 10)
    varinit.overlay_tg = displayio.TileGrid(varinit.overlay_bmp, pixel_shader=varinit.overlay_palette, x=0, y=0)
    varinit.overlay_tg.hidden = True
    _overlay_group = displayio.Group()
    _overlay_group.append(varinit.overlay_tg)
    varinit.group.append(_overlay_group)
    varinit.dest_scroll_state = {}
    warning_palette = displayio.Palette(2)
    warning_palette[0] = 0
    warning_palette[1] = 0xff0000
    warning_palette.make_transparent(0)
    warning_bitmap = displayio.Bitmap(3, 1, 2)
    warning_bitmap[0, 0] = warning_bitmap[2, 0] = 1
    varinit.connection_warning = displayio.TileGrid(warning_bitmap, pixel_shader=warning_palette,
        x=max(0, varinit.if_long-3), y=max(0, varinit.if_tall-1))
    varinit.connection_warning.hidden = True
    varinit.group.append(varinit.connection_warning)

def refresh(times = 2):
    _sync_connection_warning()
    if cpver == 9 and microcontroller.cpu.frequency == 160000000:
        if varinit.if_long > 128: return display.refresh(minimum_frames_per_second=0)
        if varinit.tg2.x > 64:
            time.sleep(0.001)
        display.refresh(minimum_frames_per_second=0)
        delay = 0.002
        if not int(varinit.settings["scroll"]): return
        if varinit.tg2.x > 64:
            time.sleep(0.001)
        for i in range(2 + int(varinit.settings["scroll"])):
            if varinit.cpver == 9: time.sleep(delay)
            display.refresh(minimum_frames_per_second=0)
    else:
        for i in range(times): display.refresh(minimum_frames_per_second=0)

def lights(switch):
    varinit.group.hidden = not bool(switch)
    if switch: colors()
    try:
        import load_settings
        load_settings.led_off = not bool(switch)
    except Exception: pass

def get_screen_state():
    return not bool(varinit.group.hidden)

def set_screen_state(on):
    global _timer_next
    _timer_next = 0
    _on = bool(on)
    # System actions (e.g. saving the theme) use led_off when restoring the display.
    try:
        import load_settings
        load_settings.led_off = not _on
    except Exception:
        pass

    was_manual_off = not bool(varinit.on_off_counter)
    was_hidden = not get_screen_state()
    varinit.on_off_counter = int(_on)
    if _on and (was_manual_off or was_hidden):
        varinit.shared['nightcount'] = 0
        varinit.use_cached_data = False
        request_view_rebuild()
    nightcheck()
    refresh()
    return get_screen_state()

def toggle_screen():
    # A short press wakes a no-departures sleep; the weekly timer remains authoritative.
    if varinit.on_off_counter and varinit.shared['nightcount'] > 1 and not get_screen_state():
        return set_screen_state(True)
    return set_screen_state(not bool(varinit.on_off_counter))

def nightcheck(force=False, _switch=False, turnon=False):
    if not check_timer():
        lights(False)
        return

    if _switch: varinit.on_off_counter = 1 - varinit.on_off_counter
    if turnon:
        varinit.group.hidden = 1 - varinit.group.hidden
        varinit.shared["nightcount"] = 0
        return

    if varinit.on_off_counter == 0 or int(varinit.settings["sleep"]) == 1 and varinit.shared["nightcount"] > 1:
        if not varinit.group.hidden: return lights(False)
    else: lights(True)

LOW_FETCH_INTERVAL = 300
_low_state = ''
_low_next = 0
_timer_next = 0
_timer_dark = False

def low_fetch_state():
    global _low_state, _low_next, _timer_next, _timer_dark
    now = time.monotonic()
    if now >= _timer_next:
        _timer_next = now + 5
        _timer_dark = not check_timer()
    reason = ('off' if not varinit.on_off_counter else 'timer' if _timer_dark else
              'sleep' if int(varinit.settings.get('sleep', 0)) and varinit.shared['nightcount'] > 1 else '')
    if reason != _low_state:
        print('Low fetch state:', reason or 'ended')
        if reason:
            _low_next = now + LOW_FETCH_INTERVAL
        elif _low_state in ('off', 'timer'):
            varinit.use_cached_data = False
            if not varinit.shared.get('force_view_rebuild'):
                request_view_rebuild()
        _low_state = reason
    if reason:
        if not varinit.group.hidden:
            lights(False)
            refresh()
        if reason == 'sleep' and (now >= _low_next or varinit.shared.get('force_view_rebuild')):
            _low_next = now + LOW_FETCH_INTERVAL
            varinit.use_cached_data = False
            return 'probe'
        return 'skip'
    if varinit.group.hidden:
        nightcheck()
        refresh()
    return 'run'

def _dk_quote(value):
    return ''.join(chr(b) if (65 <= b <= 90 or 97 <= b <= 122 or 48 <= b <= 57 or b in (45,46,95,126)) else '%%%02X' % b for b in str(value).encode('utf-8'))

def _dk_unquote(value):
    raw = value.replace('+', ' ').encode('utf-8')
    out = bytearray()
    i = 0
    while i < len(raw):
        if raw[i] == 37 and i+2 < len(raw):
            try:
                out.append(int(bytes(raw[i+1:i+3]).decode(), 16))
                i += 3
                continue
            except ValueError: pass
        out.append(raw[i]); i += 1
    return out.decode('utf-8')

def _dk_set_clock(date):
    # HTTP Date is UTC. Danish local time follows EU summer-time rules.
    fields = date.split()
    year, month, day = int(fields[3]), dicts.month[fields[2]], int(fields[1])
    month = int(month)
    h,m,sec = [int(x) for x in fields[4].split(':')]
    utc = time.mktime(time.struct_time((year,month,day,h,m,sec,0,0,-1)))
    def last_sunday(month):
        t = time.localtime(time.mktime(time.struct_time((year,month,31,0,0,0,0,0,-1))))
        return 31 - ((t[6]+1) % 7)
    summer = (month,day,h) >= (3,last_sunday(3),1) and (month,day,h) < (10,last_sunday(10),1)
    _sync_departure_clock(utc + (7200 if summer else 3600))

def _dk_key(stn):
    if str(stn.get('country','')).lower() == 'dk' and str(stn.get('operator','')).lower() == 'dk_rt':
        return str(varinit.settings.get('dk_api_key','')).strip()
    return ''

def search_stop(num, query):
    stn = varinit.settings['stations'][num]
    key = _dk_key(stn)
    if key:
        try: return dk_search_stop(query, key)
        except Exception: raise ValueError('Danish API search failed')
    return json.loads(fetch_data(*data_server(), args='/search_stop?country=' + stn['country'] + '&operator=' + stn['operator'] + '&station=' + query))

_DK_API = "https://www.rejseplanen.dk/api/"

_DK_TYPE_MAP = {
    "m": "metro", "metro": "metro",
    "regional": "train", "re": "train", "express": "train", "lyn": "train",
    "reg": "train", "ic": "train", "s-tog": "train", "tog": "train",
    "exb": "bus", "nb": "bus", "tb": "bus", "hv-bus": "bus",
    "f": "ship", "let": "tram",
}

def _dk_map_type(t):
    if t in _DK_TYPE_MAP: return _DK_TYPE_MAP[t]
    if "bus" in t: return "bus"
    if "ic" in t: return "train"
    if "letbane" in t: return "tram"
    return t

def _dk_get_json(path):
    from __main__ import requests
    r = requests.get(_DK_API + path, timeout=10)
    try:
        if getattr(r, "status_code", 200) != 200: raise ValueError("Danish API HTTP error")
        body = r.text
        date = r.headers.get("Date", r.headers.get("date", ""))
        if not date: raise ValueError("Danish API missing clock")
        _dk_set_clock(date)
    finally:
        try: r.close()
        except Exception: pass
    data = json.loads(body)
    if not isinstance(data, dict) or data.get("errorCode"): raise ValueError("Danish API response error")
    return data

def dk_load_departures(stop_id, api_key):
    x = _dk_get_json("departureBoard?accessId=" + _dk_quote(api_key) + "&line=True&format=json&id=" + _dk_quote(str(stop_id)))
    results = []
    for dep in x.get("Departure", []):
        try:
            pas = dep["ProductAtStop"]
            kind = _dk_map_type(pas["catOutL"].lower())
            try: line = pas["line"]
            except Exception: line = pas["operatorInfo"]["name"]
            if str(dep.get("cancelled", False)).lower() in ("true", "1"): continue
            time_str = dep.get("rtTime") or dep["time"]
            date_str = dep.get("rtDate") or dep["date"]
            results.append({
                "destination": dep["direction"].replace("via ", ""),
                "direction_code": "0",
                "expected": (date_str + "T" + time_str + ":00")[:19],
                "line": {"id": str(line).replace("-", "."), "transport_mode": kind.upper()},
                "deviations": [],
                "id": line,
            })
        except Exception as e:
            print("DK departure skipped")
    print("DK departures:", len(results))
    return {"departures": results}

def dk_search_stop(name, api_key):
    # Returns {stop name: stop id}, same shape as the server's /search_stop.
    q = _dk_quote(_dk_unquote(str(name).strip()))
    x = _dk_get_json("location.name?format=json&accessId=" + _dk_quote(api_key) + "&input=" + q)

    if isinstance(x, dict) and "errorCode" in x:
        print("DK API error:", x.get("errorCode"), x.get("errorText"))
    out = {}
    for item in x.get("stopLocationOrCoordLocation", []):
        st = item.get("StopLocation")
        if st and st.get("name") and st.get("extId"):
            out[st["name"]] = st["extId"]
    print("DK stops found:", len(out))
    return out

def _fetch_idle():
    global _idle_next, _fetch_animation, _in_fetch_animation
    now = time.monotonic()
    if _fetch_animation is None or now < _idle_next:
        return
    _idle_next = now + 0.01
    try:
        if get_screen_state() and low_fetch_state() == 'run':
            _in_fetch_animation = True
            _fetch_animation()
    except Exception as exc:
        print('Fetch animation stopped:', exc)
        remember_error('Fetch animation: ' + repr(exc))
        _fetch_animation = None
    finally:
        _in_fetch_animation = False

def _read_http(host, port, request, stepped=False):
    pieces = []
    with pool.socket() as sock:
        sock.settimeout(varinit.socket_timeout)
        sock.connect((host, port))
        if stepped: _fetch_idle()
        sock.sendall(request)
        buff = bytearray(512)
        if stepped: sock.settimeout(0.01)
        deadline = time.monotonic() + varinit.socket_timeout
        while True:
            if stepped and time.monotonic() >= deadline:
                raise OSError('Stepped read deadline')
            try:
                count = sock.recv_into(buff)
            except OSError as exc:
                # CircuitPython EAGAIN/ETIMEDOUT; desktop simulator variants.
                code = exc.args[0] if exc.args else None
                if stepped and (code in (11, 35, 110, 116, 10035, 10060) or type(exc).__name__ == 'TimeoutError'):
                    _fetch_idle()
                    continue
                raise
            if not count: break
            pieces.append(bytes(memoryview(buff)[:count]))
            if stepped: _fetch_idle()
    return b''.join(pieces)

def _complete_http(data):
    split = data.find(b'\r\n\r\n')
    if split < 0: return False
    try:
        for line in data[:split].split(b'\r\n')[1:]:
            name, sep, value = line.partition(b':')
            if sep and name.lower() == b'content-length' and len(data)-split-4 != int(value.strip()):
                return False
        return True
    except (ValueError, TypeError): return False

def _read_http_with_fallback(host, port, request, args):
    global _stepped_failures, _stepped_disabled
    eligible = (_fetch_animation is not None and not _stepped_disabled and
                args.startswith(('/get_departures?', '/get_deviations?')))
    if eligible:
        try:
            data = _read_http(host, port, request, True)
            if not _complete_http(data): raise ValueError('Incomplete stepped HTTP response')
            _stepped_failures = 0
            return data
        except Exception as exc:
            # A fully exhausted read deadline indicates a genuine slow/missing
            # response. Do not spend another full timeout on the same request.
            if str(exc) == 'Stepped read deadline': raise
            print('Stepped read failed, plain read:', exc)
        data = _read_http(host, port, request)
        status = data.split(b'\r\n', 1)[0].split()
        if _complete_http(data) and len(status) >= 2 and status[1].startswith(b'2'):
            _stepped_failures += 1
            if _stepped_failures >= 3:
                _stepped_disabled = True
                print('Stepped reads disabled until restart')
        return data
    return _read_http(host, port, request)

def fetch_data(host, port=80, args="", headers = "", filetype="text"):
    if _in_fetch_animation:
        raise RuntimeError('Network request inside fetch animation')
    slowed = varinit.if_long > 128 and active_skin_is_classic_ticker()
    try:
        if slowed: version_delay(slowdown=1)

        data = ""
        cache = b""
        _from = binascii.hexlify(str(varinit.settings["stations"]["1"]["mystation"]).encode("utf-8")).decode("utf-8")
        headers = "User-Agent: " + str(id) + "\r\n"
        headers += "Accept: application/json\r\n" + "Content-Type: application/json\r\n" + "Host: " + host + "\r\n" + "Version: " + str(varinit.settings["version"]) + "\r\n"
        headers += "Uptime: " + str(round((time.monotonic() - varinit.starttime)/60)) + "\r\n"
        headers += "OS-Version: " + str(varinit.cpver) + "\r\n"
        headers += "Country: " + str(varinit.settings["stations"]["1"]["country"]) + "\r\n"
        headers += "Operator: " + str(varinit.settings["stations"]["1"]["operator"]) + "\r\n"
        headers += "Siteid: " + str(varinit.settings["stations"]["1"]["siteid"]) + "\r\n"
        headers += "From: " + str(_from) + "\r\n"
        headers += "Version: " + "d" + str(varinit.version) + "\r\n"
        headers += "User: " + str(varinit.settings["user"]) + "\r\n"
        headers += "Temperature: " + str(round(microcontroller.cpu.temperature))
        print("-Fetching------------------------------------------------ ")
        print("■ HOST: ", host)
        print("■ ARGS: ", args)
        print("■ PORT: ", port)
        print("■ FILETYPE: ", filetype)
        request = ("GET " + args + " HTTP/1.0\r\n" + headers + "\r\n\r\n").encode("utf-8")
        try:
            cache = _read_http_with_fallback(host, port, request, args)
            separator = cache.find(b'\r\n\r\n')
            if separator < 0:
                raise ValueError("Missing HTTP header separator")
            header = cache[:separator].decode('utf-8')
            status = header.split('\r\n', 1)[0].split()
            if len(status) < 2 or not status[1].startswith('2'):
                raise ValueError("HTTP response: " + header.split('\r\n', 1)[0])
            body = cache[separator+4:]
            date = None
            for line in header.split('\r\n')[1:]:
                name, sep, value = line.partition(':')
                if sep and name.lower() == 'date':
                    date = value.strip()
                elif sep and name.lower() == 'content-length':
                    if len(body) != int(value.strip()):
                        raise ValueError('Incomplete HTTP body')
            if date:
                try: _sync_departure_clock(convert_date(date))
                except Exception as exc: print('HTTP Date:', exc)
            data = body if filetype == 'binary' else body.decode('utf-8')
        except Exception as exc:
            print('HTTP fetch error:', exc)
            remember_error('HTTP fetch: ' + repr(exc))
            return b'' if filetype == 'binary' else ''
        _advance_departure_clock()
        print("--------------------------------------------------------- ")

        return data
    finally:
        if slowed: version_delay(slowdown=2)

def _json_quote_end(raw, start):
    pos = start + 1
    while True:
        pos = raw.find('"', pos)
        if pos < 0: raise ValueError('Unclosed JSON string')
        prev = pos - 1
        while prev > start and raw[prev] == '\\': prev -= 1
        if (pos - prev - 1) % 2 == 0: return pos
        pos += 1

def _json_departure_end(raw, start):
    # Use native string searches to skip nonstructural text efficiently.
    depth = 0
    pos = start
    while True:
        quote = raw.find('"', pos)
        op = raw.find('{', pos)
        close = raw.find('}', pos)
        if close < 0: raise ValueError('Unclosed departure object')
        if 0 <= quote < close and (op < 0 or quote < op):
            pos = _json_quote_end(raw, quote) + 1
        elif 0 <= op < close:
            depth += 1; pos = op + 1
        else:
            depth -= 1; pos = close + 1
            if depth == 0: return pos

def _loads_departures(raw):
    if _fetch_animation is None:
        return json.loads(raw)
    # Locate a top-level departures member, not a quoted or nested lookalike.
    # Unrecognised or ambiguous shapes use the normal parser.
    try:
        key = raw.find('"departures"')
        if key < 0: return json.loads(raw)
        prefix = raw[:key].rstrip()
        if not prefix or prefix[-1] not in '{,': return json.loads(raw)
        # Verify the prefix is a valid object containing only preceding members.
        prefix_obj = json.loads(prefix[:-1] + '}' if prefix[-1] == ',' else prefix + '}')
        if not isinstance(prefix_obj, dict) or 'departures' in prefix_obj:
            return json.loads(raw)
        pos = key + len('"departures"')
        n = len(raw)
        while pos < n and raw[pos] in ' \t\r\n': pos += 1
        if pos >= n or raw[pos] != ':': return json.loads(raw)
        pos += 1
        while pos < n and raw[pos] in ' \t\r\n': pos += 1
        if pos >= n or raw[pos] != '[': return json.loads(raw)
        start = pos
        items = []
        pos += 1
        while pos < n and raw[pos] in ' \t\r\n': pos += 1
        if pos < n and raw[pos] != ']':
            while True:
                if pos >= n or raw[pos] != '{': raise ValueError('Expected departure object')
                begin = pos
                pos = _json_departure_end(raw, begin)
                items.append(json.loads(raw[begin:pos]))
                _fetch_idle()
                while pos < n and raw[pos] in ' \t\r\n': pos += 1
                if pos < n and raw[pos] == ']': break
                if pos >= n or raw[pos] != ',': raise ValueError('Missing departure separator')
                pos += 1
                while pos < n and raw[pos] in ' \t\r\n': pos += 1
        if pos >= n or raw[pos] != ']': raise ValueError('Unclosed departures array')
        marker = '__matrixbox_stepwise_departures__'
        if marker in raw or '\\' in raw[pos+1:]: return json.loads(raw)
        result = json.loads(raw[:start] + '"' + marker + '"' + raw[pos+1:])
        # Duplicate keys must have ordinary JSON semantics.
        if result.get('departures') != marker: return json.loads(raw)
        result['departures'] = items
        return result
    except Exception:
        return json.loads(raw)

def default_minute_suffix(skin_id=None):
    skin_id = get_skin() if skin_id is None else str(skin_id)
    from skinloader import renderer_manifest
    manifest = renderer_manifest(skin_id) or {}
    return str(manifest.get('defaults', {}).get('mins', ' min'))

def minute_suffix():
    return str(varinit.settings.get('mins', default_minute_suffix()))

def format_departure_value(value):
    value = str(value)
    if int(varinit.settings.get('clocktime', 0)) != 1 and value.strip().isdigit():
        return value + minute_suffix()
    return value

def _now_text():
    if varinit.settings.get('now_style', 'text') == 'blank':
        return ''
    try:
        return str(varinit.settings.get("now_text", "Nu")).strip() or "Nu"
    except:
        return "Nu"

def night_bus_highlight_mode(num="1"):
    # Keep the saved preference, but never apply SL line-number rules to
    # another operator's departures.
    station = varinit.settings["stations"].get(str(num), {})
    if str(station.get("operator", "")).lower() != "sl":
        return 0
    return int(varinit.settings.get("night_bus_highlight", 0))

def _list_night_bus_highlight_mode(record):
    # Merged XS rows have no station provenance. Only highlight when all
    # configured contributing stations use SL.
    if (int(varinit.settings.get("multiple", 0)) and
            varinit.display.width <= 64 and not varinit.rotated):
        stations = varinit.settings["stations"]
        active = [stations.get(n, {}) for n in ("1", "2", "3")]
        active = [s for s in active if str(s.get("siteid", "0")) not in
                  ("00", "0", "000", "") and s.get("operator")]
        if not active or any(str(s.get("operator", "")).lower() != "sl" for s in active):
            return 0
        return int(varinit.settings.get("night_bus_highlight", 0))
    return night_bus_highlight_mode(record)

def _is_night_bus_line(line_id):
    try:
        return str(line_id)[-2:-1] == "9"
    except:
        return False

def sort_by_minutes(lst):
    def get_minutes(sub_lst):
        value = str(sub_lst[3]).strip().lower()

        if value == _now_text().lower():
            return 0

        if ":" in value:
            try:
                hour, minute = value.split(":")[:2]
                departure_minutes = int(hour) * 60 + int(minute)

                now = time.localtime(varinit.currenttime)
                current_minutes = now.tm_hour * 60 + now.tm_min

                difference = departure_minutes - current_minutes
                if difference < -720:
                    difference += 1440
                return difference
            except:
                return 9999

        try:
            return int(value.split()[0])
        except:
            return 9999

    lst.sort(key=get_minutes)
    return lst

def sort_by_hours(lst):
    def __sort(lst):
        return sorted(lst, key=lambda x: x[3])

    if "23:" in str(lst):
        lst = json.dumps(lst)
        lst = json.loads(lst.replace("00:", "24:"))
        lst = __sort(lst)
        lst = json.dumps(lst)
        lst = json.loads(lst.replace("24:", "00:"))
        return lst
    return __sort(lst)

def _converttime(ts, age = 0): return time.mktime(time.struct_time((int(ts[:4]),int(ts[5:7]),int(ts[8:10]),int(ts[11:13]),int(ts[14:16]),int(ts[17:19]) + int(age),0,-1,-1)))

def traffic_parser(data, traffic_type, num="1"):
    _advance_departure_clock()

    stn = varinit.settings["stations"][num]
    direction = int(stn["direction"])
    night_buses_only = int(stn["buses_option"])
    if traffic_type in ("TRAIN", "BUS", "TRAM") and direction:
        direction = 3 - direction

    print(" >>", traffic_type)
    dataout = []
    _maxdest = min(
        max(1, int(varinit.settings.get("maxdest", 1))),
        active_skin_departure_count(),
    )

    clocktime = varinit.settings["clocktime"]
    rt_indicator = varinit.settings["rt_indicator"]
    offset = int(stn["offset"])
    try:
        if not data["departures"] and "msg" in data:
            return [["1", data["msg"], "***","",""]]
    except: pass
    for all in data["departures"]:
        if len(dataout) >= _maxdest:
            break
        line = dict(all["line"])
        if traffic_type != line["transport_mode"]: continue
        if traffic_type == "BUS" and stn["operator"] == "sl" and night_buses_only:
            if str(line["id"])[-2:-1] != "9":
                continue
        if len(str(varinit.settings["show_lines"])) > 4:
            print(str(varinit.settings["show_lines"]))
            if not all["line"]["id"].lower() in varinit.settings["show_lines"]: continue
        # currenttime normally comes from the HTTP Date header. On a fast
        # startup/reload that header can occasionally fail to initialize it
        # before the first departures payload is parsed, leaving the original
        # empty-string value and causing ``float - str`` here. The API payload
        # itself carries an authoritative timestamp, so use that as the
        # fallback clock for this response.
        try:
            _now_epoch = int(varinit.currenttime)
        except (TypeError, ValueError):
            try:
                _now_epoch = int(_converttime(str(data.get("timestamp", ""))))
                _sync_departure_clock(_now_epoch)
            except Exception:
                try:
                    _now_epoch = int(time.mktime(time.localtime()))
                    _sync_departure_clock(_now_epoch)
                except Exception:
                    _now_epoch = 0
        # CircuitPython floats cannot represent current epoch seconds precisely.
        # Subtract integer timestamps before any floating-point arithmetic.
        difference = int(_converttime(all["expected"])) - _now_epoch
        if difference < 0: continue
        minsleft = str(round(difference / 60))
        if int(minsleft[:2]) > offset:
            if line["transport_mode"] == "ZET":
                if int(line["id"]) < 18:
                    line["transport_mode"] = "TRAM"
                else: line["transport_mode"] = "BUS"

            if not int(all["direction_code"]) or not int(direction) or int(direction) == int(all["direction_code"]):
                departure_time = str(all["expected"].split("T")[1][:5])

                if int(clocktime) == 1:
                    _minsleft = departure_time
                elif difference < 60:
                    _minsleft = _now_text()
                elif int(clocktime) == 2:
                    _minsleft = minsleft
                elif difference > 30 * 60:
                    _minsleft = departure_time
                else:
                    _minsleft = minsleft
                if line["id"] == "0": line["id"] = ""
                try:
                    delay = all["deviations"][0] if rt_indicator else ""
                except: delay = ""
                dep = ["0", str(line["id"]), delay + all["destination"], _minsleft, str(all["direction_code"])]
                if active_skin_capability("line_metadata", False):
                    dep.append({
                        "transport_mode": str(line.get("transport_mode", "")),
                        "group_of_lines": line.get("group_of_lines", ""),
                        "designation": str(line.get("designation", line.get("id", ""))),
                    })
                if active_skin_capability("departure_details", False):
                    details = dep[5] if len(dep) > 5 and isinstance(dep[5], dict) else {}
                    for field in ("platform", "delay", "color", "crowding"):
                        value = all.get(field)
                        if value is None and field == "color":
                            value = line.get(field)
                        if value is not None:
                            details[field] = value
                    if len(dep) == 5:
                        dep.append(details)
                _strip_dest = varinit.settings.get("strip_dest", [])
                if isinstance(_strip_dest, list):
                    for _sd in _strip_dest:
                        if _sd: dep[2] = dep[2].replace(_sd, "").strip()
                if traffic_type != "METRO":
                    if line["transport_mode"] == traffic_type:
                        dep[2] = dep[2].split('(')[0]
                        dataout.append(dep)
                elif line["transport_mode"] == traffic_type:
                    if stn["operator"] != "sl":
                        dataout.append(dep)
                    else:
                        line_id = int(line["id"])
                        if (int(stn["green"]) and line_id in (17, 18, 19)) or \
                           (int(stn["red"]) and line_id in (13, 14)) or \
                           (int(stn["blue"]) and line_id in (10, 11)):
                            dataout.append(dep)
    return dataout

# Last successfully parsed departure rows, separate from the staggered raw cache.
# Retain the last displayed countdown, not an extrapolation from stale data.
_last_good_rows = {}
_raw_received = {}
_raw_identity = {}
STALE_MAX_AGE = 300
_stale_stations = set()

def _departure_identity(num):
    stn = varinit.settings['stations'][num]
    return (data_server(), str(varinit.settings.get('dk_api_key','')), str(stn),
            int(varinit.settings.get('clocktime',0)), int(varinit.settings.get('maxdest',5)),
            str(varinit.settings.get('now_text','')), str(varinit.settings.get('mins','')),
            varinit.settings.get('now_style', 'text'),
            str(varinit.settings.get('strip_dest',[])), int(varinit.settings.get('rt_indicator',0)),
            get_skin())

def _copy_departure_rows(rows):
    return [[dict(v) if isinstance(v,dict) else v for v in row] for row in rows]

def _connection_failure(num):
    varinit.active_message = True
    entry = _last_good_rows.get(num)
    # Never recalculate from raw data after a failed request, even after a splash.
    varinit.cached_departure_data.pop(num, None)
    _raw_received.pop(num, None)
    _raw_identity.pop(num, None)
    if (int(varinit.settings.get('keep_departures_on_timeout',0)) and entry
            and entry[0] == _departure_identity(num) and entry[1]
            and time.monotonic() - entry[2] < STALE_MAX_AGE):
        _stale_stations.add(num)
        varinit.active_message = False
        return _copy_departure_rows(entry[1])
    _last_good_rows.pop(num, None)
    # Keep the failed station marked until a real successful response.
    # Otherwise staggered reuse can resurrect expired raw data.
    _stale_stations.add(num)
    return _status(_status_label('no_connection','No connection'))

def clear_connection_warning():
    _stale_stations.clear()
    warning = getattr(varinit,'connection_warning',None)
    if warning is not None: warning.hidden = True

def _sync_connection_warning():
    warning = getattr(varinit,'connection_warning',None)
    if warning is None: return
    active = ('1',)
    if int(varinit.settings.get('multiple',0)):
        count = 3 if varinit.display.width <= 64 else _list_column_count()
        active = tuple(str(i+1) for i in range(count))
    visible = bool(int(varinit.settings.get('keep_departures_on_timeout',0)) and any(
        n in _stale_stations and n in _last_good_rows and
        _last_good_rows[n][0] == _departure_identity(n) for n in active))
    warning.hidden = not visible
    if visible:
        group = varinit.group
        # Custom skin layers may have been appended since display initialisation.
        if len(group) and group[-1] is not warning:
            for i in range(len(group)):
                if group[i] is warning:
                    group.pop(i)
                    group.append(warning)
                    break

def get_departure(num="1", dataout=None, reuse_raw=False):
    rows = _get_departure(num, dataout, reuse_raw)
    stn = varinit.settings["stations"][num]
    if stn.get("siteid") in ("", "0", "00", "000") or not stn.get("operator"):
        return rows
    return _note_departure_result(rows)

def _get_departure(num = "1", dataout = None, reuse_raw=False):
    varinit.active_message = False
    ident = _departure_identity(num)
    if num in _last_good_rows and _last_good_rows[num][0] != ident:
        _last_good_rows.pop(num,None)
    if (reuse_raw or varinit.use_cached_data) and num in _stale_stations:
        varinit.use_cached_data = False
        return _connection_failure(num)
    from_cache = False
    stn = varinit.settings['stations'][num]
    raw_identity = (data_server(), str(varinit.settings.get('dk_api_key','')),
                    stn.get('country'), stn.get('operator'), str(stn.get('siteid')))
    if _raw_identity.get(num) != raw_identity:
        varinit.cached_departure_data.pop(num, None)
    if varinit.settings["stations"][num]["siteid"] == "00" or not varinit.settings["stations"][num]["operator"]: return _prompt(dicts.language[varinit.settings["language"]]["settings"]["select_operator"])
    if varinit.settings["stations"][num]["siteid"] == "0": return _prompt(_status_label("search_station", "Search station"))
    if varinit.settings["stations"][num]["siteid"] == "000": return _prompt(_status_label("select_station", "Select station"))
    if (get_skin() != "list" or "demo" in os.listdir()) and time.monotonic() > varinit.show_station_timer + varinit.show_station_interval and not varinit.shared["nightcount"]:
        if "demo" in os.listdir() or int(settings["show_my_station"]):
            _out = varinit.text[4]+ settings["stations"][num]["mystation"]
            if "demo" in os.listdir(): _out = "%-Skylt.se"
            if active_skin_is_classic_ticker(): renderstring(_out, 1,0,1, _cls=top)
            else: renderstring(_out, 100, 0, 1)
        varinit.show_station_timer = time.monotonic()
    if (reuse_raw or (varinit.use_cached_data and not _dk_key(varinit.settings["stations"][num]))) and num in varinit.cached_departure_data:
        from_cache = True
        data = varinit.cached_departure_data[num]
        varinit.use_cached_data = False
        print("■ Using cached data for station", num)
    else:
      try:
        temperature_check()
        key = _dk_key(varinit.settings['stations'][num])
        if key:
            try: data = dk_load_departures(str(varinit.settings['stations'][num]['siteid']), key)
            except Exception as exc:
                print('Danish API request failed:', _clean_error(exc))
                remember_error('Danish API: ' + repr(exc))
                return _connection_failure(num)
        else:
            _data = fetch_data(*data_server(), args='/get_departures?country=' + varinit.settings["stations"][num]["country"] + '&operator=' + varinit.settings["stations"][num]["operator"] + "&station=" + str(varinit.settings["stations"][num]["siteid"]))
            if _data: data = _loads_departures(_data)
            else:
                varinit.active_message = True
                if str(wifi.radio.ipv4_address) == "0.0.0.0":
                    pass
                return _connection_failure(num)
      except Exception as e:
        _stale_stations.discard(num)
        _last_good_rows.pop(num,None)
        cls(topbottom)
        print(e)
        varinit.active_message = True
        errno = type(e).__name__
        try:
            if varinit.settings["debug"]: return [["1", str(errno) + " " + str(e),"","",""]]
        except: pass
        print("Avkodningsfel: ", errno)
        return _status(_status_label("data_error", "Data error"))
      except:
        _stale_stations.discard(num)
        _last_good_rows.pop(num,None)
        cls(topbottom)
        varinit.active_message = True
        print("Avkodningsfel.")
        return _status(_status_label("data_error", "Data error"))
      varinit.cached_departure_data[num] = data
      _raw_received[num] = time.monotonic()
      _raw_identity[num] = raw_identity
    try:
        _advance_departure_clock()
        dataout = []
        print("■", varinit.settings["stations"][num]["mystation"], varinit.settings["stations"][num]["siteid"])
        if not any(int(varinit.settings["stations"][num].get(t, 0)) for t in varinit.traffic_dict):
            return _prompt(_status_label("select_traffic", "Select traffic type"))
        for t_types in varinit.traffic_dict:
            if varinit.settings["stations"][num][t_types]: dataout.extend(traffic_parser(data, t_types, num))
        if int(varinit.settings.get("clocktime", 0)) == 1: dataout = sort_by_hours(dataout)[slice(varinit.settings["maxdest"])]
        else: dataout = sort_by_minutes(dataout)[slice(varinit.settings["maxdest"])]
        if get_skin() == "list" and stn.get("country") in ("bg", "jp"):
            try:
                import international_fonts
                international_fonts.prepare(stn["country"], stn.get("mystation", "") + " ".join(str(row[2]) for row in dataout if len(row) > 2),
                                            (dicts.font_large, dicts.font_small, dicts.font_mini))
            except Exception as exc:
                remember_error('International font preparation: ' + repr(exc))
                print("International font preparation:", exc)
        print(*dataout, sep='\n')
    except Exception as e:
        _stale_stations.discard(num)
        _last_good_rows.pop(num,None)
        print(e)
        cls(topbottom)
        try:
            if not data["departures"] and "msg" in data: return [["1", str(data["msg"]), "","",""]]
        except: pass
        return _status(_status_label("data_error", "Data error"))
    if not from_cache:
        _stale_stations.discard(num)
    # Normal staggered recalculation is still valid until an actual failure.
    if dataout and str(dataout[0][0]) != '1' and num in _raw_received:
        _last_good_rows[num] = (ident, _copy_departure_rows(dataout), _raw_received[num])
    else:
        _last_good_rows.pop(num,None)
    return dataout

def merge_departures(nums):

    combined = []
    fallback_msg = None
    for num in nums:
        stn = varinit.settings["stations"].get(num)
        if not stn: continue
        if stn["siteid"] in ("00", "0", "000", "") or not stn["operator"]: continue
        rows = get_departure(num=num)
        if rows and rows[0][0] == "1":
            fallback_msg = rows
            continue
        combined.extend(rows)
    if not combined:
        if fallback_msg: return fallback_msg
        return [["1", dicts.language[varinit.settings["language"]]["display"]["no_more_departures"], "***", "", ""]]
    if int(varinit.settings.get("clocktime", 0)) == 1: combined = sort_by_hours(combined)
    else: combined = sort_by_minutes(combined)
    return combined[slice(varinit.settings["maxdest"])]

def abbreviate_dest(text, max_px):

    if strlen(text) <= max_px: return text
    for pair in varinit.settings.get("dest_abbrev", []):
        if not isinstance(pair, list) or len(pair) != 2: continue
        long, short = pair
        if long and long in text:
            text = text.replace(long, short)
            if strlen(text) <= max_px: return text
    return text

def reformat_data(trainlist):
    def top_screen_filter(tlist):
        try: tlist[1] = tlist[1][:varinit.settings["line_length"]]
        except: pass
        tlist[3] = format_departure_value(tlist[3])
        gap_units = 9
        if varinit.if_long == 128:
            gap_units = 3
            if tlist[2] in station_names_dict:
                tlist[2] = station_names_dict[tlist[2]]
            else:
                for items in dicts.replace_list_destinations:
                    if strlen(tlist[2]) > 75: tlist[2] = tlist[2].replace(items[0], items[1])

        def _strlen_top(s):
            f = fonts[0]
            total = 0
            for c in s:
                if c in f:
                    total += f[c][0]
                else:
                    total += f["_"][0]
            return total

        time_x = max(0, varinit.if_long - _strlen_top(tlist[3]))
        if str(tlist[3]).strip().lower() == _now_text().lower():
            time_x = max(0, time_x - 1)
        line_width = _strlen_top(tlist[1])
        gap_width = _strlen_top("(")
        while gap_units > 1 and line_width + gap_units * gap_width + _strlen_top(tlist[2]) > time_x:
            gap_units -= 1
        dest_x = min(time_x, line_width + gap_units * gap_width)
        max_dest_w = time_x - dest_x
        if max_dest_w < 0:
            max_dest_w = 0

        if _strlen_top(tlist[2]) > max_dest_w:
            if max_dest_w <= 0:
                tlist[2] = ""
            else:
                trimmed = tlist[2]
                while trimmed and _strlen_top(trimmed + ".") > max_dest_w:
                    trimmed = trimmed[:-1]
                tlist[2] = trimmed + ("." if trimmed and trimmed != tlist[2] else "")

        if int(trainlist[0][0]): return trainlist

        renderstring(tlist[3], 1, start_x=time_x)
        renderstring(tlist[1], 1, clip_x=time_x)
        renderstring(tlist[2], 1, start_x=dest_x, clip_x=time_x)

        return trainlist[1:]
    spacing = "" if varinit.if_long == 128 else "(("
    long_buffer = "("*120 if varinit.if_long > 128 else ""
    if not len(trainlist):
        cls(top)
        cls(bottom)
        return varinit.text[6]
    if trainlist[0][0] == "1": return (trainlist[0][1] + "  " + trainlist[0][2] + "  " + trainlist[0][3]).strip()
    elif not active_skin_is_classic_ticker(): return trainlist
    else: return long_buffer + "         ".join(["  ".join([a[1][:varinit.settings["line_length"]] + (spacing * 2), a[2] + (6 * spacing), format_departure_value(a[3]) + (spacing * 10)]) for a in top_screen_filter(trainlist[0])])

_glyph_cache = {}
_GLYPH_LIMIT = 96

def _cached_glyph_blit(font, character, color_map, invert, bmp, x, y, clip):
    if _bitmaptools is None: return False
    if bmp is not top and bmp is not bottom and bmp is not topbottom: return False
    g = font[character]
    w, h = g[0], font['fontheight']
    # Leave clipping and nonstandard glyph dimensions to the old renderer.
    if w <= 0 or x < 0 or y < 0 or x+w > bmp.width or y+h > bmp.height or (clip is not None and x+w > clip): return False
    if len(g) < h+1: return False
    if not isinstance(g[1], int) and any(len(row) < w for row in g[1:h+1]): return False
    fno = id_font(font)
    if fno < 0: return False
    key = (fno, character, color_map, invert, varinit.settings['long'] == 1)
    try:
        glyph = _glyph_cache.get(key)
        if glyph is None:
            if len(_glyph_cache) >= _GLYPH_LIMIT: _glyph_cache.clear()
            glyph = displayio.Bitmap(w,h,10)
            for px in range(w):
                for py in range(h):
                    if isinstance(g[1],int):
                        c = (g[py+1] >> (w-px)) & 1
                        if invert == 2: c = 1-c
                        if color_map: c = color_map[1] if c else color_map[0]
                    else:
                        c = int(g[py+1][px])
                        if varinit.settings['long'] == 1 and c == 5: c = 1
                    glyph[px,py] = c
            _glyph_cache[key] = glyph
        _bitmaptools.blit(bmp,glyph,x,y)
        return True
    except Exception:
        _glyph_cache.clear()
        return False

_last_pressure_gc = -60

def collect_after_render():
    global _last_pressure_gc
    try:
        import gc
        now = time.monotonic()
        if hasattr(gc, 'mem_free') and gc.mem_free() < 65536 and now - _last_pressure_gc >= 30:
            _last_pressure_gc = now
            _glyph_cache.clear()
            _list_ticker.pop('spare', None)
            gc.collect()
    except Exception as exc:
        print('Memory maintenance:', exc)

def id_font(font):
    # `id` is a module-level device identifier, not the Python builtin here.
    for i, candidate in enumerate(fonts):
        if candidate is font: return i
    return -1

def renderstring(_string, screen_partition = 0, min = 0, slow = 0, invertcolor = 0, shading=False, smallfont=False, sys_msg=False, shade=False, large=False, _cls=False, _refresh=False, ontop=False, block=False, logo=False, mini=False, start_x=0, clip_x=None, target_bmp=None, target_offs=None, track_night=True):

    if varinit.settings["long"] == -1:
        mini = True
    if varinit.rotated:
        mini = True
    if varinit.display.width <= 64:
        mini = True

    if sys_msg: font_before = varinit.currentfont
    cls(_cls) if _cls else None

    if track_night: _update_nightcount(_string)
    _color = False
    offs = 2
    pixwidth = start_x

    if not ontop and active_skin_is_classic_ticker() and sys_msg:
        varinit.currentfont = 1
        varinit.tg3.y = 0

    if ontop:
        screen_partition = 1
        if not active_skin_is_classic_ticker(): offs = 0
    elif smallfont: varinit.currentfont = 1
    elif large: varinit.currentfont = 0

    if varinit.currentfont or screen_partition > 2: screen_location = [topbottom, topbottom, topbottom, topbottom]
    else: screen_location = [bottom, top, top, bottom]

    if screen_partition > 2:
        _row_step = 6 if mini else (13 if varinit.currentfont == 0 else 8)
        offs = int(str(screen_partition)[1:]) * _row_step
        screen_partition = 0

    if sys_msg == "red": _color = (0,4)
    elif sys_msg == "blue": _color = (0,3)
    elif sys_msg == "green": _color = (0,7)
    elif sys_msg == "white": _color = (0,2)
    elif sys_msg == "yellow": _color = (0,1)

    font = fonts[varinit.currentfont]
    if smallfont == True: font = fonts[1]
    shade = False
    shading_width = 15
    _write_bmp = target_bmp if target_bmp is not None else screen_location[screen_partition]
    _write_offs = target_offs if target_offs is not None else offs

    if not sys_msg and int(varinit.settings["listcolor"]): shade = True
    if not sys_msg and wifi.radio.connected == False:
        shade = True
        shading_width = 8

    for character in _string:
        if mini:
            character = character.lower()
            varinit.currentfont = 2
            font = fonts[varinit.currentfont]

        if character == LOGO_CHAR and LOGO_CHAR not in font: character = "%"
        if not character in font: character = "_"

        if not slow and _cached_glyph_blit(font, character, _color, invertcolor, _write_bmp, pixwidth, _write_offs, clip_x):
            pixwidth += font[character][0] if isinstance(font[character][1], int) else len(font[character][1])
            continue
        for width in range(font[character][0]):
            for height in range(font["fontheight"]):
                invertedwidth = font[character][0] - width
                if isinstance(font[character][1],int):
                    try: color = (font[character][height+1] >> invertedwidth) & 1
                    except: color = color

                    if invertcolor == 2: color = 1 - color
                    if _color:
                        if not int(color): color = _color[0]
                        else: color = _color[1]
                    if clip_x is None or width + pixwidth < clip_x:
                        try: _write_bmp[width+pixwidth,(height)+_write_offs] = color
                        except: pass
                else:
                    __color = int(font[character][height+1][width])
                    if varinit.settings["long"] == 1:
                        if __color == 5: __color = 1

                    if clip_x is None or width + pixwidth < clip_x:
                        try: _write_bmp[width+pixwidth,(height)+_write_offs] = __color
                        except: pass
            if slow: varinit.display.refresh(minimum_frames_per_second=0)
        if isinstance(font[character][1],int):
            pixwidth += font[character][0]
        else: pixwidth += len(font[character][1])
    if _refresh: refresh()
    if sys_msg: varinit.currentfont = font_before
    return(pixwidth)

def custom_scroll_available():

    if not active_skin_capability("custom_scroll", False):
        return False
    if not int(varinit.settings.get("custom_scroll_show", 0)):
        return False
    return bool(str(varinit.settings.get("custom_scroll_text", "")).strip())

def reset_classic_scroll_pacing(reset_baseline=False):

    varinit.shared["classic_scroll_last_step"] = time.monotonic()
    if reset_baseline:
        varinit.shared["classic_scroll_interval"] = 0
    varinit.shared["classic_scroll_setting"] = int(varinit.settings.get("scroll", 0))

def clock_string():
    _advance_departure_clock()
    t = time.localtime(varinit.currenttime)
    def _z(n):
        s = str(n)
        return "0" + s if len(s) == 1 else s
    hhmm = _z(t[3]) + ":" + _z(t[4])
    if int(varinit.settings.get("clock_row_date", 0)):
        datepart = _z(t[2]) + "." + _z(t[1]) + "." + _z(t[0] % 100)
        return datepart + " * " + hhmm
    return hhmm

def apply_clock_row(trainlist, is_clock_station=True, capacity=None):
    if not int(varinit.settings.get("show_clock_row", 0)):
        return trainlist
    if isinstance(trainlist, str):
        if not int(varinit.settings.get("multiple", 0)) or varinit.display.width <= 64:
            return trainlist
        trainlist = [["", "", trainlist.strip(), "", MSG_ROW_MARK]]
    if not isinstance(trainlist, list) or not trainlist:
        return trainlist
    if not isinstance(trainlist[0], list):
        return trainlist
    n = max(1, int(varinit.settings.get("maxdest", 1)))
    if capacity is not None: n = min(n,capacity)
    kept = trainlist[:max(0, n - 1)]
    clock_row = ["0", "", clock_string() if is_clock_station else "", "", CLOCK_ROW_MARK]
    if varinit.settings.get("clock_row_position", "bottom") == "top":
        kept.insert(0, clock_row)
    else:
        kept.append(clock_row)
    return kept

def refresh_clock_settings_now():
    request_view_rebuild()

def refresh_dlr_settings_now():
    request_view_rebuild()

def _scroll_delay_seconds():
    try:
        delay = int(varinit.settings.get("dlr_scroll_delay", 15))
    except:
        delay = 15
    return max(1, min(300, delay))

def _disruption_timer():
    try:
        return float(varinit.shared.get("disruption_timer", 0))
    except:
        return 0

def _mark_disruption_cycle(now=None):
    if now is None:
        now = time.monotonic()
    varinit.shared["disruption_timer"] = now

def _dlr_custom_message():
    if not int(varinit.settings.get("custom_scroll_show", 0)):
        return ""
    return str(varinit.settings.get("custom_scroll_text", "")).strip()

def _dlr_scroll_content_mode():
    if int(varinit.settings.get("custom_scroll_show", 0)):
        return "custom"
    if int(varinit.settings.get("show_msgs", 0)):
        return "disruptions"
    return "none"

def refresh_dlr_message_settings_now():
    request_view_rebuild()

CLOCK_ROW_MARK = "__clock__"
MSG_ROW_MARK = "__msg__"

# List ticker uses the bounded main bitmap, not an overlapping display layer.
_list_ticker = {'identity': None, 'messages': [], 'fetched': -100000, 'index': 0, 'bitmap': None, 'x': 0, 'next': 0, 'active': False}
_list_fetch = {'identity': None, 'cursor': 0}

def _list_layout_rows():
    mini = bool(varinit.settings['mini'] or varinit.rotated or varinit.display.width <= 64 or varinit.settings['multiple'] or varinit.settings['long'] == -1)
    large = not mini and int(varinit.settings.get('large_list', 0))
    step = 6 if mini else (13 if large else 8)
    rows = min(8 if varinit.if_tall >= 64 and not varinit.settings['multiple'] and not varinit.rotated else (5 if mini else 4), max(1, (varinit.if_tall - int(mini)) // step), max(1,int(varinit.settings.get('maxdest',4))))
    return rows, step, 2 if mini else (0 if large else 1)

def _list_ticker_segments(text):
    text = " ".join(text.split())
    msgs = []
    while len(text) > 240:
        cut = text.rfind(" ", 0, 240)
        if cut < 1: cut = 240
        msgs.append(text[:cut]); text = text[cut:].lstrip()
    if text: msgs.append(text)
    return msgs

def _list_ticker_prepare(prepared, allow_messages):
    t = _list_ticker
    t['active'] = False
    stn = varinit.settings['stations']['1']
    custom = bool(int(varinit.settings.get('list_custom_scroll_show', 0)))
    text = str(varinit.settings.get('list_custom_scroll_text', '')).strip()
    mode = 'custom' if custom else ('disruptions' if int(varinit.settings.get('list_disruption_ticker', 0)) else 'none')
    ident = (mode, text) if custom else (mode, data_server(), stn['country'], stn['operator'], stn['siteid'])
    if ident != t['identity']:
        t.update(identity=ident, messages=[], fetched=-100000, index=0, bitmap=None, spare=None)
    rows, step, fi = _list_layout_rows()
    if (not allow_messages or mode == 'none' or varinit.rotated or varinit.shared['nightcount'] >= 2 or rows <= 1 + int(bool(varinit.settings.get('show_clock_row',0))) or not isinstance(prepared.get(1),list) or not prepared[1]):
        return False
    if custom:
        if not text: return False
        if not t['messages']: t['messages'] = _list_ticker_segments(text)
    else:
        if stn['operator'].lower() not in ('sl','vt') or stn['siteid'] in ('','0','00','000'): return False
        now = time.monotonic()
        if now >= t['fetched'] + 600:
            t['fetched'] = now
            try:
                data = json.loads(fetch_data(*data_server(),args='/get_deviations?country='+stn['country']+'&operator='+stn['operator']+'&station='+str(stn['siteid'])))
                if isinstance(data,list):
                    msgs = []
                    for m in data:
                        if isinstance(m,str): msgs.extend(_list_ticker_segments(m))
                    if msgs != t['messages']: t.update(messages=msgs,index=0,bitmap=None)
            except Exception: print('List ticker fetch failed')
    if not t['messages']: return False
    if t.get('layout') != (rows,step,fi,varinit.if_long):
        t['layout'] = (rows,step,fi,varinit.if_long); t['bitmap'] = None
    t['active'] = True
    return True

def _list_ticker_load():
    t = _list_ticker
    rows,step,fi,width = t['layout']
    old = varinit.currentfont
    try:
        varinit.currentfont = fi
        text = t['messages'][t['index'] % len(t['messages'])]
        w = _list_text_width(text)
        if w < 1: return False
        bmp = t.pop('spare', None)
        if bmp is None or bmp.width != w or bmp.height != step:
            bmp = None
            bmp = displayio.Bitmap(w,step,10)
        else:
            bmp.fill(0)
        renderstring(text,100,mini=(fi==2),sys_msg='yellow',target_bmp=bmp,target_offs=0,track_night=False)
        t.update(bitmap=bmp,x=width,w=w,index=(t['index']+1)%len(t['messages']))
        return True
    except MemoryError:
        t['active'] = False; t['bitmap'] = None
        return False
    finally: varinit.currentfont = old

def _list_ticker_paint():
    t = _list_ticker
    if not t['active']: return False
    if t['bitmap'] is None and not _list_ticker_load(): return False
    rows,step,fi,width = t['layout']; y = (rows-1)*step
    height = min(step,topbottom.height-y)
    width = min(width,topbottom.width)
    left = max(0,min(width,t['x'])); right = max(left,min(width,t['x']+t['w']))
    blit = getattr(topbottom,'blit',None)
    if blit is not None and right>left:
        try:
            blit(left,y,t['bitmap'],x1=left-t['x'],y1=0,x2=right-t['x'],y2=height)
            for py in range(height):
                for px in range(left): topbottom[px,y+py] = 0
                for px in range(right,width): topbottom[px,y+py] = 0
            return True
        except (AttributeError,TypeError,NotImplementedError): pass
    for py in range(height):
        for px in range(width):
            sx = px-t['x']
            topbottom[px,y+py] = t['bitmap'][sx,py] if 0 <= sx < t['w'] else 0
    return True

def _list_ticker_tick(now):
    t = _list_ticker
    if not t['active'] or now < t['next']: return False
    t['next'] = now + 0.03
    t['x'] -= 1
    if t['bitmap'] is not None and t['x'] <= -t['w']:
        t['spare'] = t['bitmap']; t['bitmap'] = None
    return _list_ticker_paint()

def prepare_list_data(mini=False, half=False, allow_messages=True):
    mini = varinit.settings["mini"]
    if varinit.rotated:
        mini = True
        half = False
    elif varinit.display.width <= 64:
        mini = True
        half = False
    elif varinit.settings["multiple"]:
        half = True
        mini = True
    if varinit.settings["long"] == -1 and not varinit.rotated:
        mini = True
        half = True

    _r = 1
    if int(varinit.settings.get("multiple", 0)):
        if varinit.if_long > 128:
            try:
                _r = max(2, min(3, int(varinit.settings.get("multi_station_columns", 3))))
            except (TypeError, ValueError):
                _r = 3
        elif varinit.display.width > 64:
            _r = 2

    prepared = {}
    merge_list_mode = int(varinit.settings['multiple']) and varinit.display.width <= 64 and not varinit.rotated
    nums = ('1','2','3') if merge_list_mode else tuple(str(i+1) for i in range(_r if half else 1))
    if (time.monotonic() > varinit.show_station_timer + varinit.show_station_interval
            and not varinit.shared['nightcount'] and 'demo' not in os.listdir()):
        varinit.show_station_timer = time.monotonic()
        if int(varinit.settings.get('show_my_station',0)):
            names = []
            for num in nums:
                stn = varinit.settings['stations'][num]
                names.append(stn.get('mystation','') if stn.get('operator') and str(stn.get('siteid','')) not in ('','0','00','000') else '')
            if any(names): _list_station_splash(names, half and not merge_list_mode)
    stagger = bool(int(varinit.settings.get('stagger_fetch',0)) and len(nums)>1 and not merge_list_mode)
    identity = (data_server(), str(varinit.settings.get('dk_api_key','')), tuple((n,str(varinit.settings['stations'][n])) for n in nums), stagger)
    fresh = identity != _list_fetch['identity'] or bool(varinit.shared.get('force_view_rebuild',0)) or not _list_state.get('built',False)
    if fresh:
        _list_fetch.update(identity=identity,cursor=0)
        if stagger:
            for num in nums: varinit.cached_departure_data.pop(num,None)
            varinit.use_cached_data = False
    if merge_list_mode:
        prepared[1] = reformat_data(merge_departures(nums))
    elif not stagger:
        for i,num in enumerate(nums):
            prepared[i+1] = reformat_data(get_departure(num=num))
    else:
        target = _list_fetch['cursor'] % len(nums)
        order = list(range(len(nums))) if fresh else [target] + [i for i in range(len(nums)) if i != target]
        for i in order:
            num = nums[i]
            reuse = not fresh and i != target
            varinit.use_cached_data = False
            if not reuse:
                varinit.cached_departure_data.pop(num,None)
            if reuse and num not in varinit.cached_departure_data:
                stn = varinit.settings['stations'][num]
                # A failed station is retried on its own turn, not every turn.
                if stn.get('siteid') not in ('00','0','000','') and stn.get('operator'):
                    prepared[i+1] = reformat_data(_note_departure_result(_connection_failure(num)))
                    continue
            prepared[i+1] = reformat_data(get_departure(num=num,reuse_raw=reuse))
        _list_fetch['cursor'] = 0 if fresh else (target+1)%len(nums)
        print('List stagger: initial fetch' if fresh else 'List stagger: refreshed station ' + nums[target])
    prepared = {i:prepared[i] for i in sorted(prepared)}
    ticker = _list_ticker_prepare(prepared,allow_messages)
    capacity = _list_layout_rows()[0]-1 if ticker else None
    for i in prepared:
        rows = prepared[i]
        if ticker and isinstance(rows,list): rows = rows[:capacity]
        prepared[i] = apply_clock_row(rows,is_clock_station=(i==1),capacity=capacity)
    return prepared

def _splash_line(text, y, colour=True):
    # Use the host font and clipping; status screens do not alter nightcount.
    renderstring(str(text), 100, smallfont=True, sys_msg=colour, target_bmp=topbottom,
                 target_offs=y, start_x=0, clip_x=varinit.if_long, track_night=False)

def screen_message(line1, line2=None, color1="white", color2=True):
    clear_connection_warning()
    hide_scroll_layers()
    cls(top); cls(bottom); cls(topbottom)
    varinit.tg1.y = varinit.tg2.y = varinit.if_tall
    varinit.tg3.x = varinit.tg3.y = 0
    step = 6 if varinit.if_long <= 64 or varinit.rotated else 8
    _splash_line(line1,0,color1)
    if line2 is not None: _splash_line(line2,step,color2)
    refresh()

def list_splash(_settings=False):
    clear_connection_warning()
    hide_scroll_layers()
    direction = varinit.text[9]
    if varinit.settings["direction"] == 1: direction = varinit.text[10]
    if varinit.settings["direction"] == 2: direction = varinit.text[11]
    varinit.text[5] = direction
    step = 6 if varinit.if_long <= 64 or varinit.rotated else 8
    _splash_line(varinit.settings['stations']['1']['mystation'],0)
    _splash_line(direction,step,'white')
    if varinit.shared['startup'] == 1 or _settings:
        y = 3*step if varinit.if_long <= 64 else 2*step
        _splash_line(_status_label('settings','Settings:').strip(),y,'white')
        _splash_line('IP: '+str(wifi.radio.ipv4_address),y+step,'white')
    elif int(varinit.settings['stations']['1']['offset']):
        _splash_line(_status_label('hiding','Hiding ')+str(varinit.settings['stations']['1']['offset'])+minute_suffix(),2*step,'white')
    refresh()

def station_loading_splash(num='1', startup=False):
    name = varinit.settings['stations'][num]['mystation']
    if startup:
        screen_message(name or _status_label('loading_departures','Loading departures...'),
                       _status_label('loading_departures','Loading departures...') if name else None, color1=True, color2='white')
    else:
        # Official selection splash: station name only, in the main text colour.
        screen_message(name, color1=True)

def update_screen():
    if wifi.radio.connected: return
    clear_connection_warning()
    hide_scroll_layers()
    cls(top); cls(bottom); cls(topbottom)
    varinit.tg1.y = varinit.tg2.y = varinit.if_tall
    varinit.tg3.x = varinit.tg3.y = 0
    step = 6 if varinit.if_long <= 64 or varinit.rotated else 8
    last = 3*step if varinit.if_long <= 64 else 2*step
    macid = "matrixbox-" + "".join([hex(i) for i in wifi.radio.mac_address]).replace("0x","")[:3]
    _splash_line(_status_label('wifi_step1','1. Connect to WiFi'),0,'white')
    _splash_line('  '+macid,step)
    _splash_line(_status_label('wifi_step2','2. Browse to'),last,'white')
    _splash_line('  IP: '+str(wifi.radio.ipv4_address_ap),last+step)
    refresh()

_saved_settings_text = None
try:
    with open("settings.txt", "rb") as _settings_file:
        _saved_settings_text = json.dumps(json.loads(_settings_file.read().decode("utf-8")))
except Exception:
    pass

def savesettings(_settings=varinit.settings, saved=dicts.language[varinit.settings["language"]]["display"]["saving"]):
    global _saved_settings_text
    try:
        text = json.dumps(_settings)
    except Exception as exc:
        print("Settings serialization failed:", exc)
        gui_notify("Settings could not be saved", "error", detail="Settings save: " + repr(exc))
        return False
    if text == _saved_settings_text:
        return True
    was_hidden = varinit.group.hidden
    varinit.group.hidden = True; refresh()
    success = False
    try:
        with open("settings.txt", "wb") as f:
            f.write(text.encode("utf-8"))
        _saved_settings_text = text
        print("Saved!")
        success = True
    except Exception as exc:
        saved = "Read only"
        print("Save failed:", exc)
        gui_notify("Settings could not be saved", "error", detail="Settings save: " + repr(exc))
    varinit.group.hidden = was_hidden; refresh()
    if was_hidden:
        varinit.shared["force_view_rebuild"] = 1
        return success

    if active_skin_capability("save_feedback_top_row"):

        cls(top)
        renderstring(saved + " ", 0, smallfont=True, sys_msg="red",
                     shading=True, invertcolor=2, target_bmp=top, target_offs=0)
        refresh()
        time.sleep(0.5)
        varinit.shared["force_view_rebuild"] = 1
        varinit.shared["scroll_timer"] = time.monotonic()
    else:
        sysprint(saved, 0, color="red", shading=True, _refresh=True, ontop=True)
        time.sleep(0.5)

        varinit.shared["force_view_rebuild"] = 1
        varinit.shared["scroll_timer"] = time.monotonic()
    return success

try:
    import font_mini
    dicts.font_mini = font_mini.font_mini
    varinit.fonts.append(font_mini.font_mini)

except:
    print("Not imported: font_mini")
    print("Attempting download...")

# Built-in List: independent of installed skins.
import time
import random
_list_state = {}

def _list_column_count():
    if not int(varinit.settings.get('multiple', 0)):
        return 1
    if varinit.if_long > 128:
        try:
            return max(2, min(3, int(varinit.settings.get('multi_station_columns', 3))))
        except (TypeError, ValueError):
            return 3
    if varinit.display.width > 64:
        return 2
    return 1

def _list_glyph_width(char, font, mini):
    if mini: char = char.lower()
    if char == LOGO_CHAR and char not in font: char = "%"
    if char not in font: char = "_"
    glyph = font[char]
    return glyph[0] if isinstance(glyph[1], int) else len(glyph[1])

def _list_text_width(text):
    font = fonts[varinit.currentfont]
    mini = varinit.currentfont == 2
    total = 0
    for char in str(text):
        total += _list_glyph_width(char, font, mini)
    return total

def _list_abbreviate_with_icons(text, limit):
    # Use the actual destination viewport and honour custom replacements first.
    if _list_text_width(text) <= limit: return text
    for pair in varinit.settings.get("dest_abbrev", []):
        if isinstance(pair, list) and len(pair) == 2 and pair[0]:
            text = text.replace(pair[0], pair[1])
            if _list_text_width(text) <= limit: return text
    text = dicts.station_names_dict.get(text, text)
    if _list_text_width(text) <= limit: return text
    for source, replacement in dicts.replace_list_destinations:
        text = text.replace(source, replacement)
        if _list_text_width(text) <= limit: break
    return text

def _list_fit_text(text, limit):
    # Same whole-glyph prefix as repeatedly trimming the last character,
    # but scan at most once and stop at the viewport/buffer boundary.
    font = fonts[varinit.currentfont]
    mini = varinit.currentfont == 2
    total = 0
    for i, char in enumerate(text):
        width = _list_glyph_width(char, font, mini)
        if total + width > limit:
            return text[:i], total
        total += width
    return text, total

def _list_paint_scroll(state):
    # Copy only the destination viewport. Unlike a moving transparent TileGrid,
    # no pixel can escape into another column, line number or time field.
    bmp = state['bitmap']
    x, y = state['start_x'], state['y']
    width, height, pos = state['width'], state['height'], state['pos']
    if _bitmaptools is not None:
        try:
            _bitmaptools.blit(topbottom, bmp, x, y, x1=pos, y1=0, x2=pos+width, y2=height)
            return
        except Exception: pass
    blit = getattr(topbottom, 'blit', None)
    if blit is not None:
        try:
            blit(x, y, bmp, x1=pos, y1=0, x2=pos+width, y2=height)
            return
        except (AttributeError, TypeError, NotImplementedError):
            pass
    for py in range(height):
        for px in range(width):
            topbottom[x+px, y+py] = bmp[pos+px, py]

def _list_scroll_destination(key, dest, dest_x, clip_r, row, row_step,
                             mini, old_scroll, now):
    width = clip_r - dest_x
    font = fonts[varinit.currentfont]
    y = row * row_step
    height = min(font['fontheight'], row_step, topbottom.height-y)
    if width <= 0 or height <= 0:
        return False
    # Bound allocation on constrained hardware. Use whole glyphs only.
    limit = max(400, varinit.if_long * 3)
    dest, text_width = _list_fit_text(dest, limit)
    if text_width <= width:
        return False
    previous = old_scroll.pop(key, None)
    identity = (dest, varinit.currentfont, dest_x, y, height)
    if previous and previous.get('identity') == identity:
        state = previous
        state['width'] = width
        state['overflow'] = text_width - width
        state['pos'] = min(state['pos'], state['overflow'])
        if state['pos'] == state['overflow'] and state['dir'] > 0:
            state['dir'] = -1
            state['pause_end'] = now + 1.5
    else:
        previous = None  # release obsolete bitmap before allocating its replacement
        try:
            bmp = displayio.Bitmap(text_width, height, 10)
        except MemoryError:
            # Keep departures visible even if a long-name buffer cannot fit.
            return False
        renderstring(dest, 100+row, mini=mini, target_bmp=bmp,
                     target_offs=0, track_night=False)
        state = {'identity': identity, 'bitmap': bmp, 'start_x': dest_x,
                 'y': y, 'width': width, 'height': height,
                 'overflow': text_width-width, 'pos': 0, 'dir': 1,
                 'pause_end': now + 2.0 + row*0.15}
    varinit.dest_scroll_state[key] = state
    _list_paint_scroll(state)
    return True

# List icon geometry is shared by the renderer and settings UI.
LIST_ICON_COLORS = ("orange", "amber", "white", "gray")

def list_icon_availability():
    s = varinit.settings
    rotated = bool(varinit.rotated)
    xs = varinit.display.width <= 64
    half = not rotated and ((not xs and bool(s.get("multiple", 0))) or s.get("long") == -1)
    mini = rotated or xs or half or bool(s.get("mini", 0))
    large = not mini and bool(s.get("large_list", 0))
    return {"list_icons": not rotated, "crowd_icons": not rotated and not half,
            "platform": not (rotated or mini or large or half)}

_list_original_palette = None

def _list_restore_icon_palette():
    global _list_original_palette
    if _list_original_palette is not None:
        for slot, value in _list_original_palette:
            varinit.palette[slot] = value
        _list_original_palette = None

def _list_icon_palette():
    global _list_original_palette
    if _list_original_palette is None:
        _list_original_palette = [(slot, varinit.palette[slot]) for slot in (8,9,6)]
    factor = int(varinit.settings.get("brightness", 0)) + 1
    for slot, key in ((8, "list_icon_color"), (9, "crowd_color"), (6, "platform_color")):
        rgb = {"orange": (50,20,0), "amber": (40,20,0), "white": (20,20,20), "gray": (10,10,10)}.get(varinit.settings.get(key), (50,20,0))
        varinit.palette[slot] = tuple(min(255, v * factor) for v in rgb)

def _list_row_icons(row, availability):
    if len(row) <= 5 or row[4] in (CLOCK_ROW_MARK, MSG_ROW_MARK) or not isinstance(row[5], dict): return (None, None, None)
    meta = row[5]
    mode = str(meta.get("transport_mode", "")).upper()
    level = str(meta.get("crowding", ""))
    platform = dicts.plat_text(meta.get("platform"))
    return (mode if availability["list_icons"] and mode in ("TRAIN","METRO","TRAM","BUS","SHIP") else None,
            level if availability["crowd_icons"] and level in ("1","2","3") else None,
            platform if availability["platform"] and platform else None)

def _list_icon_art(mode, font_index):
    for index, rows, width, art in dicts._LIST_ICON_ART:
        if index == font_index: return width + 2, art.get(mode, ())
    return 0, ()

def _list_icon_pixels(pic, x, y, slot, clip):
    for dy, line in enumerate(pic):
        for dx, pixel in enumerate(line):
            if pixel == "#" and 0 <= x+dx < clip and 0 <= y+dy < topbottom.height:
                topbottom[x+dx,y+dy] = slot

def _list_crowd_width(font_index):
    return 7 if font_index == 2 else 13

def _list_draw_crowd(level, x, y, font_index, clip):
    if not level: return
    fig = ("#", ".", "#", "#", "#") if font_index == 2 else (".#.", ".#.", "###", ".#.", ".#.", "#.#", "#.#")
    for i in range(int(level)):
        _list_icon_pixels(fig, x+1+i*(len(fig[0])+1), y+(3 if font_index==0 else 0), 9, clip)

def _list_draw_platform(text, x, y, clip):
    if not text: return
    glyph = dicts.make_plat_sign(text, 6)
    for dy, line in enumerate(glyph[1:]):
        for dx, pixel in enumerate(line):
            if 0 <= x+dx < clip and 0 <= y+dy < topbottom.height:
                topbottom[x+dx,y+dy] = int(pixel)

def _list_draw_departures(prepared_data):
    mini = varinit.settings['mini']
    half = False
    if bool(varinit.rotated):
        mini = True
    elif varinit.display.width <= 64:
        mini = True
    elif varinit.settings['multiple']:
        mini = True
        half = True
    if varinit.settings['long'] == -1 and (not bool(varinit.rotated)):
        mini = True
        half = True
    if varinit.if_long > 128:
        version_delay(slowdown=1)
    large_list = not mini and (not half) and (not bool(varinit.rotated)) and int(varinit.settings.get('large_list', 0))
    xs_line_id = varinit.display.width <= 64 and (not bool(varinit.rotated)) and int(varinit.settings.get('xs_line_id', 0))
    multi_line = half and (not bool(varinit.rotated)) and (varinit.display.width > 64) and int(varinit.settings.get('line_length', 0))
    show_line = not bool(varinit.rotated) and (varinit.display.width > 64 or xs_line_id) and (not half or multi_line)
    setattr(varinit, 'currentfont', 2 if mini else 0 if large_list else 1)
    icon_font = varinit.currentfont
    icon_available = {k: v and bool(varinit.settings.get(k, 0)) for k,v in list_icon_availability().items()}
    icons_on = any(icon_available.values())
    if icons_on: _list_icon_palette()
    else: _list_restore_icon_palette()
    extrarow = 1 if mini else 0
    varinit.tg1.y = extrarow - 32
    varinit.tg2.y = extrarow - 16
    varinit.tg3.y = extrarow
    dest_scroll = destination_scroll_enabled() and not bool(varinit.rotated)
    now = time.monotonic()
    cls(topbottom)
    old_scroll = getattr(varinit, 'dest_scroll_state', {})
    varinit.dest_scroll_state = {}
    hide_scroll_layers(clear_state=False)
    varinit.overlay_bmp.fill(0)
    row_step = 6 if mini else (13 if large_list else 8)
    column_count = _list_column_count()
    col_w = varinit.if_long // column_count if half else varinit.if_long
    col_margin = 2
    prepared_copy = {}
    if isinstance(prepared_data, dict):
        for key, value in prepared_data.items():
            if isinstance(value, list):
                prepared_copy[key] = [list(row) if isinstance(row, list) else row for row in value]
            else:
                prepared_copy[key] = value
    varinit.traindata = prepared_copy
    # The first column owns the shared clock row. Align other columns even
    # when one station has fewer departures than another.
    if half:
        first = prepared_copy.get(1, prepared_copy.get('1', []))
        if isinstance(first, list):
            clock_index = next((i for i, row in enumerate(first)
                                if isinstance(row, list) and len(row) > 4 and row[4] == CLOCK_ROW_MARK), None)
            if clock_index is not None:
                for record, rows in prepared_copy.items():
                    if int(record) == 1 or not isinstance(rows, list):
                        continue
                    rows = [row for row in rows if not (isinstance(row, list) and len(row) > 4 and row[4] == CLOCK_ROW_MARK)]
                    rows.insert(clock_index, ['', '', '', '', CLOCK_ROW_MARK])
                    prepared_copy[record] = rows
    try:
        for record in varinit.traindata:
            if int(record) > column_count:
                continue
            trainlist = varinit.traindata[record]
            if isinstance(trainlist, list):
                trainlist = [row[:] for row in trainlist if isinstance(row, list)]
            if not half and isinstance(trainlist, str):
                show_status(trainlist)
                if dicts.language[varinit.settings['language']]['display']['no_more_departures'] in trainlist:
                    return time.monotonic()
                try:
                    update_delay = float(updatedelay)
                except (TypeError, ValueError):
                    update_delay = 20.0
                return time.monotonic() - update_delay + 2
            if isinstance(trainlist, str):
                show_status(trainlist, max(1, col_w - col_margin * 2), (int(record)-1)*col_w+col_margin, max_lines=(_list_layout_rows()[0]-1 if _list_ticker["active"] else None))
                continue
            night_mode = _list_night_bus_highlight_mode(record)
            visible_departures = [row for row in trainlist[:max(1, int(varinit.settings.get('maxdest', 4)))] if isinstance(row, list) and len(row) > 4 and (row[4] not in (CLOCK_ROW_MARK, MSG_ROW_MARK))]
            has_night = any((_is_night_bus_line(row[1]) for row in visible_departures))
            has_day = any((not _is_night_bus_line(row[1]) for row in visible_departures))
            night_enabled = night_mode == 2 or (night_mode == 1 and has_night and has_day)
            line_col = 0
            if (large_list or multi_line) and isinstance(trainlist, list):
                max_line_w = 0
                use_real_lines = int(varinit.settings.get('list_line_display', 1))
                for idx, row in enumerate(trainlist):
                    if not isinstance(row, list) or len(row) < 2:
                        continue
                    marker = row[4] if len(row) > 4 else ''
                    if marker in (CLOCK_ROW_MARK, MSG_ROW_MARK):
                        continue
                    value = row[1] if use_real_lines else str(idx + 1)
                    width = _list_text_width(str(value)[:varinit.settings['line_length']])
                    if width > max_line_w:
                        max_line_w = width
                if large_list:
                    line_col = max_line_w + 6
                elif max_line_w:
                    line_col = max_line_w + 2
            xs_max_line_w = 0
            if xs_line_id and isinstance(trainlist, list):
                for row in trainlist:
                    if isinstance(row, list) and len(row) > 1:
                        width = _list_text_width(str(row[1])[:varinit.settings['line_length']])
                        if width > xs_max_line_w:
                            xs_max_line_w = width
            try:
                _display_height = int(varinit.if_tall)
            except Exception:
                _display_height = 32
            if _display_height >= 64 and (not half) and (not bool(varinit.rotated)):
                max_rows = min(8, max(1, int(varinit.settings.get('maxdest', 8))))
            else:
                max_rows = 5 if mini else 4
            max_rows = min(max_rows, max(1, (varinit.if_tall - extrarow) // row_step))
            if _list_ticker["active"]: max_rows = min(max_rows, _list_layout_rows()[0]-1)
            icon_rows = [_list_row_icons(row, icon_available) for row in trainlist[:max_rows]] if icons_on else ()
            vehicle_w = _list_icon_art(None, icon_font)[0] if any(v[0] for v in icon_rows) else 0
            crowd_w = _list_crowd_width(icon_font) if any(v[1] for v in icon_rows) else 0
            platform_w = max([dicts.plat_width(v[2])+1 for v in icon_rows if v[2]] or [0])
            for x, row in enumerate(trainlist):
                if x >= max_rows:
                    continue
                is_clock_row = len(row) > 4 and row[4] == CLOCK_ROW_MARK
                is_msg_row = len(row) > 4 and row[4] == MSG_ROW_MARK
                if is_clock_row and int(record) != 1:
                    continue
                real_line = row[1] if len(row) > 1 else ''
                if not (is_clock_row or is_msg_row) and (not int(varinit.settings.get('list_line_display', 1))):
                    row[1] = str(x + 1)
                row[2] = row[2].split('(')[0].split(' via')[0]
                strip_dest = varinit.settings.get('strip_dest', [])
                if isinstance(strip_dest, list):
                    for value in strip_dest:
                        if value:
                            row[2] = row[2].replace(value, '').strip()
                scrollable = dest_scroll and not (is_clock_row or is_msg_row)
                time_text = str(row[3])
                is_countdown = time_text.strip().isdigit()
                if int(varinit.settings.get('clocktime', 0)) != 1 and (not (is_clock_row or is_msg_row)) and is_countdown:
                    time_text = format_departure_value(time_text)
                line = str(row[1])[:varinit.settings['line_length']]
                dest = str(row[2])
                line_col_w = 0
                if not (mini and (half or varinit.display.width <= 64 or varinit.rotated)) and not large_list:
                    line_col_w = 0 if is_clock_row or is_msg_row else varinit.settings['line_length'] * (4 if mini else 6)
                multiple_offset = (int(record) - 1) * col_w if half else 0
                if bool(varinit.rotated):
                    time_x = max(0, varinit.if_long - _list_text_width(time_text))
                elif varinit.display.width <= 64:
                    time_x = max(0, varinit.display.width - _list_text_width(time_text))
                elif half:
                    time_x = max(multiple_offset, multiple_offset + col_w - col_margin - _list_text_width(time_text))
                else:
                    time_x = max(0, varinit.if_long - _list_text_width(time_text))
                night_row = not (is_clock_row or is_msg_row) and night_enabled and _is_night_bus_line(real_line)
                min_color = 'red' if night_row else 'white' if varinit.settings.get('listcolor_time', 0) or bool(varinit.rotated) else 'yellow'
                lin_color = 'red' if night_row else 'yellow' if not varinit.settings['listcolor'] else 'white'
                clock_color = varinit.settings.get('clock_row_color', 'white')
                if bool(varinit.rotated) or varinit.display.width <= 64:
                    dest_x = 0
                    if not bool(varinit.rotated) and xs_line_id and (not (is_clock_row or is_msg_row)):
                        dest_x = xs_max_line_w + 2
                    else:
                        line = ''
                elif large_list:
                    dest_x = multiple_offset + (0 if is_clock_row or is_msg_row else line_col)
                elif half:
                    dest_x = multiple_offset + col_margin + (line_col if not (is_clock_row or is_msg_row) else 0)
                else:
                    dest_x = line_col_w
                if not varinit.settings['line_length']:
                    line = ''
                    if half and (not (is_clock_row or is_msg_row)):
                        dest_x = multiple_offset + col_margin
                    elif not half:
                        dest_x = 0
                if is_clock_row:
                    clock_align = varinit.settings.get('clock_row_align', 'left')
                    clock_pad = max(0, varinit.if_long - _list_text_width(dest))
                    if clock_align == 'center':
                        clock_pad //= 2
                    elif clock_align == 'left':
                        clock_pad = 0
                    dest_x = clock_pad
                    line = ''
                elif is_msg_row:
                    line = ''
                # Determine the actual destination viewport after line/time layout.
                # A clock row belongs to column 1 and spans the entire display.
                col_right = min(varinit.if_long, multiple_offset + col_w - col_margin) if half else varinit.if_long
                if is_clock_row:
                    col_right = varinit.if_long
                line_clip = dest_x
                if icons_on and not (is_clock_row or is_msg_row):
                    mode, crowd, platform = icon_rows[x]
                    # Reserve columns only when real metadata exists, and protect the destination viewport.
                    room = max(0, time_x - dest_x - 8)
                    use_platform = platform_w if platform_w <= room else 0
                    room -= use_platform
                    use_vehicle = vehicle_w if vehicle_w <= room else 0
                    room -= use_vehicle
                    use_crowd = crowd_w if crowd_w <= room else 0
                    icon_y = x * row_step
                    if use_platform:
                        time_x -= use_platform
                        if platform:
                            _list_draw_platform(platform, col_right-dicts.plat_width(platform), icon_y, col_right)
                    if use_vehicle:
                        if mode:
                            _, art = _list_icon_art(mode, icon_font)
                            _list_icon_pixels(art, dest_x+1, icon_y, 8, time_x)
                        dest_x += use_vehicle
                    icon_right = time_x - (2 if time_text else 0)
                    if use_crowd:
                        icon_right -= use_crowd
                        _list_draw_crowd(crowd, icon_right, icon_y, icon_font, time_x)
                else:
                    use_vehicle = use_crowd = use_platform = 0
                gap = (2 if time_text else 0) + use_crowd
                clip_r = min(col_right, time_x - gap) if gap or use_platform else col_right
                clip_r = max(dest_x, clip_r)
                if is_clock_row:
                    clip_r = varinit.if_long
                available = max(0, clip_r - dest_x)
                part = 100 + x
                use_scroll = False
                if scrollable and _list_text_width(dest) > available:
                    use_scroll = _list_scroll_destination((int(record), x), dest,
                        dest_x, clip_r, x, row_step, mini, old_scroll, now)
                if not use_scroll:
                    if not (is_clock_row or is_msg_row):
                        if use_vehicle or use_crowd or use_platform:
                            dest = _list_abbreviate_with_icons(dest, available)
                        else:
                            if not scrollable and _list_text_width(dest) > 82 and varinit.if_long == 128:
                                for source, replacement in dicts.replace_list_destinations:
                                    dest = dest.replace(source, replacement)
                                dest = station_names_dict.get(dest, dest)
                            dest = abbreviate_dest(dest, available)
                    dest, _ = _list_fit_text(dest, available)
                    renderstring(dest, part, mini=mini,
                        sys_msg=clock_color if is_clock_row else False,
                        start_x=dest_x, clip_x=clip_r)
                else:
                    _update_nightcount(dest)
                renderstring(time_text, part, mini=mini, sys_msg=min_color,
                             start_x=time_x, clip_x=col_right-use_platform)
                if show_line and line and not (is_clock_row or is_msg_row):
                    line_x = multiple_offset + col_margin if half else multiple_offset
                    renderstring(line, part, mini=mini, sys_msg=lin_color,
                                 start_x=line_x, clip_x=min(line_clip, time_x))
    except Exception:
        hide_scroll_layers()
        raise
    return time.monotonic()

def _list_reset_state():
    _list_state['built'] = False

def _list_enter():
    _list_state['built'] = False

def _list_prepare_data(allow_messages=True):
    return prepare_list_data(allow_messages=allow_messages)

_list_station_until = 0

def _list_station_splash(names, half=False):
    global _list_station_until
    previous_font = varinit.currentfont
    mini = varinit.display.width <= 64 or bool(varinit.rotated) or half
    try:
        varinit.currentfont = 2 if mini else 1
        hide_scroll_layers()
        cls(topbottom)
        varinit.tg1.y = varinit.tg2.y = varinit.if_tall
        varinit.tg3.x = varinit.tg3.y = 0
        font_height = fonts[varinit.currentfont]['fontheight']
        step = 6 if mini else 8
        if not half: names = [name for name in names if name]
        if not names: return
        col_width = varinit.if_long // len(names) if half else varinit.if_long
        total_height = font_height if half else font_height+(len(names)-1)*step
        start_y = max(0,(varinit.if_tall-total_height)//2)
        for i, name in enumerate(names):
            if not name: continue
            name, width = _list_fit_text(str(name), col_width)
            col_x = i*col_width if half else 0
            y = start_y if half else start_y+i*step
            renderstring(name, 100, mini=mini, sys_msg="yellow", start_x=col_x+max(0,(col_width-width)//2),
                         target_bmp=topbottom, target_offs=y, clip_x=col_x+col_width, track_night=False)
        refresh()
        _list_station_until = time.monotonic()+3
    finally:
        varinit.currentfont = previous_font

def _list_build(departures):
    global _list_station_until
    wait = _list_station_until - time.monotonic()
    _list_station_until = 0
    if wait > 0 and not varinit.active_message: time.sleep(min(wait, 3))
    cls(top)
    cls(bottom)
    cls(topbottom)
    _list_draw_departures(departures)
    _list_ticker_paint()
    _list_state['built'] = True
    return True

def _list_tick(now):
    if not _list_state['built']:
        return False
    due = varinit.shared['scroll_timer'] + float(updatedelay)
    ticker = _list_ticker
    ticker_moving = (ticker['active'] and ticker['bitmap'] is not None
                     and ticker['x'] < ticker['layout'][3]
                     and ticker['x'] + ticker['w'] > 0)
    names_moving = destination_scroll_enabled() and any(
        now >= state['pause_end'] for state in varinit.dest_scroll_state.values())
    if ticker['active'] and not ticker_moving and not names_moving and now >= due - min(6, max(0, float(updatedelay)/2)):
        return 'rebuild'
    if now >= due:
        if (now >= due + 25 or
                (not ticker_moving and (not names_moving or now >= due + 10))):
            return 'rebuild'
    return _list_animation_step(now)

def _list_animation_step(now):
    changed = False
    if destination_scroll_enabled() and now >= _list_state.get('next_scroll_step', 0):
        # Cap at 25 steps/s, independent of main loop speed. Pause at both ends.
        for state in varinit.dest_scroll_state.values():
            if now < state['pause_end']:
                continue
            pos = max(0, min(state['overflow'], state['pos'] + state['dir']))
            state['pos'] = pos
            if pos == 0 or pos == state['overflow']:
                state['dir'] = -state['dir']
                state['pause_end'] = now + 1.5
            _list_paint_scroll(state)
            changed = True
        _list_state['next_scroll_step'] = now + 0.04
    changed = _list_ticker_tick(now) or changed
    return 'refresh' if changed else True

def list_fetch_idle():
    if _list_state['built'] and _list_animation_step(time.monotonic()) == 'refresh':
        refresh(1)

def _list_exit():
    global _list_station_until
    _list_station_until = 0
    _list_restore_icon_palette()
    _list_ticker.update(active=False,bitmap=None,identity=None,messages=[],index=0,spare=None)
    _list_fetch['identity'] = None
    _list_state['built'] = False
    hide_scroll_layers()

_list_reset_state()

def list_on_enter():
    _list_enter()
    return time.monotonic()

def list_render(allow_messages=True):
    _list_build(_list_prepare_data(allow_messages=allow_messages))
    varinit.shared['scroll_timer'] = time.monotonic()

def list_animate_tick():
    return _list_tick(time.monotonic())

def list_on_exit():
    _list_exit()

def list_refresh_settings():
    _list_fetch["identity"] = None

def list_message_active():
    return bool(_list_ticker['active'])
classic_refresh_times = 2
skin_allow_messages = True

def set_palette_color(index, color):
    varinit.palette[int(index)] = color
    varinit.overlay_palette[int(index)] = color

def get_line_metadata(departure):
    """Return API metadata plus a transport category, without rendering style.

    Accept a formatted row (metadata at index 5) or raw line metadata.
    """
    if isinstance(departure, dict):
        meta = dict(departure)
    elif isinstance(departure, (list, tuple)) and len(departure) > 5 and isinstance(departure[5], dict):
        meta = dict(departure[5])
    else:
        meta = {}
    group = meta.get('group_of_lines', '')
    groups = group if isinstance(group, (list, tuple)) else (str(group or '').strip(),)
    categories = (
        ('Tunnelbanans blå linje', 'metro_blue'),
        ('Tunnelbanans gröna linje', 'metro_green'),
        ('Tunnelbanans röda linje', 'metro_red'),
        ('Pendeltåg', 'commuter_train'),
        ('Ersättningsbuss', 'replacement_bus'),
        ('Pendelbåt', 'commuter_boat'),
        ('Waxholmsbolaget', 'archipelago_boat'),
        ('Närtrafiken', 'local_bus'),
        ('Roslagsbanan', 'roslagsbanan'),
        ('Saltsjöbanan', 'saltsjobanan'),
        ('Nockebybanan', 'nockebybanan'),
        ('Tvärbanan', 'tvarbanan'),
        ('Spårväg City', 'sparvag_city'),
        ('Lidingöbanan', 'lidingobanan'),
        ('Blåbuss', 'blue_bus'),
    )
    meta['category'] = 'bus' if str(meta.get('transport_mode', '')).strip().upper() == 'BUS' else 'unknown'
    for name, category in categories:
        if name in groups:
            meta['category'] = category
            break
    return meta

def prepare_scroll_data(allow_messages=True):
    if allow_messages and varinit.shared['nightcount'] < 2:
        now = time.monotonic()
        if now > varinit.ad_timer + varinit.ad_delay * 60:
            try:
                ad = ad_message()
                if ad:
                    varinit.active_message = True
                    return [['1', ad, '***', '', '']]
            except Exception as exc:
                print('VIEW Classic ad skipped:', exc)
        try:
            disruption_due = now > _disruption_timer() + _scroll_delay_seconds()
            show_msgs = int(varinit.settings.get('show_msgs', 0))
            operator = varinit.settings['stations']['1']['operator']
            if disruption_due and show_msgs and (operator in ('sl', 'vt')):
                try:
                    message = get_deviations()
                except Exception:
                    message = ' '
                _mark_disruption_cycle(now)
                setattr(varinit, 'deviations_timer', now)
                varinit.active_message = True
                return [['1', message, '***', '', '']]
        except Exception:
            pass
    varinit.active_message = False
    return get_departure()

def next_scroll_message():
    _content_mode = _dlr_scroll_content_mode()
    if _content_mode == 'none':
        return ''
    if _content_mode == 'custom':
        return _dlr_custom_message()
    now = time.monotonic()
    try:
        _operator = varinit.settings['stations']['1']['operator']
    except:
        _operator = ''
    if varinit.shared.get('nightcount', 0) < 2 and _operator in ('sl', 'vt') and (now > _disruption_timer() + _scroll_delay_seconds()):
        try:
            msg = str(get_deviations()).strip()
            _mark_disruption_cycle(now)
            setattr(varinit, 'deviations_timer', now)
            if msg:
                return msg
        except Exception as e:
            print('DLR disruption message error:', repr(e))
            _mark_disruption_cycle(now)
            setattr(varinit, 'deviations_timer', now)
    return ''
