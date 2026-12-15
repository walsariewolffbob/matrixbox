from  varinit import *
from functions import *
import web
import settings_registry

def timer():
    html = web.timer(varinit.settings["language"], varinit.settings["timer"])
    return html

def mkhtml(checknet=0, version_message=False, reset_message=0):
    num = varinit.screen_selector
    varinit.reset_timer = time.monotonic()
    checknet = 1 if not functions.wifi.radio.connected else checknet
    varinit.checknet = checknet
    if version_message:
        varinit.version_msg = version_message

    if reset_message:
        functions.sysprint(dicts.language[varinit.settings["language"]]["display"]["reboot"], 10, cls=topbottom)
        varinit.shared["loop_counter"] = -7

    if varinit.newstation:
        s = varinit.datadict[varinit.newstation]
        varinit.settings["stations"][num]["siteid"] = varinit.newstation
        varinit.settings["stations"][num]["mystation"] = s[0:15]

    h = web.html()
    varinit.html_cache = h
    return h

@ampule.route("/favicon.ico")
def favicon(request):
    return (404, {}, "")

@ampule.route("/", method="POST")
def huvudsidan(request):
    import ipaddress
    functions.reset_scroll()
    print("Posted")
    pairs = request.body.split('&')
    parsed_data = {}
    for pair in pairs:
        key, value = pair.split('=')
        parsed_data[key] = value
    request.params = parsed_data
    print({k:v for k,v in parsed_data.items() if k not in ("dk_api_key", "password")})

    functions.nightcheck(force = True)
    settings_output_one = ""
    settings_output_two = ""
    data = ""
    varinit.results = ""

    if not request.params: varinit.saving_state = False
    else:
        settings_output_one = dicts.language[varinit.settings["language"]]["display"]["saving"]
        num = varinit.screen_selector
        try: varinit.settings["stations"][num]["buses_option"] = "1" if "option2" in request.params["buses_option"] else "0"
        except: varinit.settings["stations"][num]["buses_option"] = varinit.settings["stations"][num]["buses_option"]

        varinit.shared["startup"] = 2

        try:
            if request.params["sstring"] == "":
                varinit.settings["stations"][num]["mystation"] = varinit.settings["stations"][num]["mystation"].split('(')[0]
                varinit.shared["loop_counter"] = -3
            else:

                varinit.shared["startup"] = 0
                settings_output_one = dicts.language[varinit.settings["language"]]["display"]["searching"]
                settings_output_two = str(request.params["sstring"].replace("+"," "))
                for a in varinit.html_decode:
                    settings_output_two = settings_output_two.replace(a, varinit.html_decode[a])
                settings_output_two = settings_output_two[:20]
                datalist = []

                datastr = """<option value=""" + "\"" + "0" +  "\"" + """>""" + varinit.dicts.language[varinit.settings["language"]]["display"]["select_station"] + """</option>"""

                data = functions.search_stop(num, request.params["sstring"])
                try:
                    for stations in data:
                        datalist.append((stations, data[stations]))
                    datalist = sorted(datalist, key=lambda x: x[0])
                    for a in datalist:
                        name = str(a[0])
                        siteid = str(a[1])
                        varinit.datadict[siteid] = name
                        datastr += """<option value=""" + "\"" + siteid +  "\"" + """>""" + name + """</option>"""
                    try:
                        varinit.settings["siteid"] = "000"
                        print({k:v for k,v in varinit.settings.items() if k not in ("dk_api_key", "password")})
                    except Exception as e:
                        print(e)

                except:
                    print("Error")
                    return (200, {}, mkhtml(0))

                varinit.currentfont = 1
                functions.sysprint(settings_output_one,10, cls=topbottom)
                functions.sysprint(settings_output_two,11)
                functions.refresh()
                time.sleep(0.1)
            varinit.results = datastr
        except: pass

    print("Generating HTML:")
    __html = mkhtml(0)
    varinit.html_cache = __html
    functions.reset_scroll()
    varinit.saving_state = False
    return (200, {"Content-Type":"text/html; charset=utf-8"}, __html)

@ampule.route("/", method="GET")
def huvudsidan(request):
    if not any(k in request.params for k in ("dk_api_key", "password")): print(request.params)
    num = varinit.screen_selector

    try:
        if "Dalvik" in request.headers["user-agent"]: return (204, {}, "")
    except: pass
    try:
        if "prefetch" in request.headers["purpose"]: return (204, {}, "")
    except: pass

    html_decode = dicts.html_decode
    if any(key in request.params for key in settings_registry.BY_QUERY):
        try:
            changes = settings_registry.web_changes(request.params, varinit.settings)
            settings_registry.apply(varinit.settings, changes, functions)
        except (ValueError, TypeError) as exc:
            return (400, {}, str(exc))
        return (200, {}, "")

    if "set_timer" in request.params:

        _split = request.params["start"].split("to%3D")
        start = _split[0].replace("%3A", ":")
        end = _split[1].replace("%3A", ":")

        varinit.settings["timer"][request.params["set_timer"]] = [start, end]

        return (200, {}, "")

    elif "cleartimer" in request.params:
        for i in varinit.settings["timer"]:
            varinit.settings["timer"][i] = ["00:00", "00:00"]

        print("Timer reset!")
        return (200, {}, mkhtml())

    elif "timer" in request.params:
        varinit.currentfont = 1
        return (200, {}, timer())
    elif "width" in request.params:

        if request.params["width"] == "xs": varinit.settings["long"] = -1
        elif request.params["width"] == "x": varinit.settings["long"] = 0
        elif request.params["width"] == "xl": varinit.settings["long"] = 1
        else: return (200, {}, mkhtml())
        functions.savesettings()
        functions.reset()
        return (200, {}, mkhtml())

    elif "checknet" in request.params:
        varinit.currentfont = 1
        return (200, {}, mkhtml(1))
    elif "language" in request.params:
        varinit.settings["language"] = request.params["language"]
        varinit.text = functions.load_text()
        varinit.html_cache = mkhtml(0)
        return (200, {"Content-Type":"text/html; charset=utf-8"}, varinit.html_cache)
    elif "operator" in request.params:
        varinit.results = ""
        stn = varinit.settings["stations"][num]
        stn["siteid"] = "0"
        stn["operator"] = request.params["operator"].lower()
        if "country" in request.params:
            varinit.deviations_list = []
            stn["country"] = request.params["country"].lower()
        return (200, {}, "")
    elif "change_screen" in request.params:
        print(request.params["change_screen"])
        varinit.screen_selector = request.params["change_screen"]
        return (200, {}, "")

    elif "country" in request.params:
        varinit.results = ""
        varinit.settings["stations"][num]["siteid"] = "0"
        varinit.settings["stations"][num]["operator"] = ""

        if request.params["country"].lower() == "no":
            varinit.settings["stations"][num]["operator"] = "no"
            varinit.settings["stations"][num]["siteid"] = "0"
        if request.params["country"].lower() == "dk":
            varinit.settings["stations"][num]["operator"] = "dk"
            varinit.settings["stations"][num]["siteid"] = "0"

        varinit.settings["stations"][num]["country"] = request.params["country"].lower()
        return (200, {}, "")
    elif "full_page" in request.params:

        return (200, {}, json.dumps("<b>XUZ</b>"))

    elif "newstation" in request.params:
        try:
            station_decoded = str(request.params["newstation"])
            for a in varinit.html_decode:
                station_decoded = station_decoded.replace(a, varinit.html_decode[a])
            varinit.settings["stations"][num]["mystation"] = str(varinit.datadict[station_decoded]).split(",")[0].split("(")[0]
        except: pass
        print("New: ------ ", request.params["newstation"])
        try: varinit.settings["stations"][num]["siteid"] = request.params["newstation"]
        except: pass
        functions.station_loading_splash(num)
        functions.request_view_rebuild(reset_timing=True)
        return (200, {}, "")

    elif "dk_api_key" in request.params:
        key = str(request.params['dk_api_key']).strip()
        if len(key)>128 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~' for c in key):
            return (400, {}, 'Invalid API key')
        varinit.settings['dk_api_key'] = key
        varinit.cached_departure_data.clear()
        varinit.use_cached_data = False
        functions.request_view_rebuild()
        return (200, {}, '')
    elif "list_scroll_content" in request.params:
        mode = str(request.params.get("list_scroll_content", "none"))
        if mode not in ("none", "disruptions", "custom"):
            return (400, {}, "Invalid scroll mode")
        varinit.settings["list_custom_scroll_show"] = int(mode == "custom")
        varinit.settings["list_disruption_ticker"] = int(mode == "disruptions")
        if functions.get_skin() == "list": functions.request_view_rebuild()
        return (200, {}, "")
    elif "list_custom_scroll_text" in request.params:
        v = str(request.params["list_custom_scroll_text"])
        for a in html_decode: v = v.replace(a, html_decode[a])
        varinit.settings["list_custom_scroll_text"] = v
        if functions.get_skin() == "list": functions.request_view_rebuild()
        return (200, {}, "")
    elif "list_disruption_ticker" in request.params or "stagger_fetch" in request.params:
        key = 'list_disruption_ticker' if 'list_disruption_ticker' in request.params else 'stagger_fetch'
        varinit.settings[key] = 1-int(varinit.settings.get(key,0))
        if key == 'list_disruption_ticker' and varinit.settings[key]: varinit.settings['list_custom_scroll_show'] = 0
        functions.request_view_rebuild()
        return (200, {}, '')
    elif "keep_departures_on_timeout" in request.params:
        varinit.settings['keep_departures_on_timeout'] = 1-int(varinit.settings.get('keep_departures_on_timeout',0))
        if not varinit.settings['keep_departures_on_timeout']: functions.clear_connection_warning()
        functions.request_view_rebuild()
        return (200, {}, '')
    elif "data_server" in request.params:
        value = request.params["data_server"]
        for a in html_decode: value = value.replace(a, html_decode[a])
        # ampule versions differ in whether query values are URL-decoded.
        value = value.replace("%3A", ":").replace("%3a", ":").replace("%2F", "/").replace("%2f", "/").replace("%20", " ")
        try:
            host, port = functions.parse_data_server(value)
        except ValueError:
            functions.gui_notify("Invalid data server. Use host or host:port.", "error")
            return (400, {}, "Invalid data server")
        varinit.settings["data_host"], varinit.settings["data_port"] = host, port
        varinit.cached_departure_data.clear()
        varinit.deviations_list = []
        varinit.use_cached_data = False
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "ssid" in request.params:
        varinit.settings["ssid"] = request.params["ssid"]
        for a in html_decode:
            varinit.settings["ssid"] = varinit.settings["ssid"].replace(a, html_decode[a])
        return (200, {}, "")
    elif "user" in request.params:
        varinit.settings["user"] = request.params["user"]
        for a in html_decode:
            varinit.settings["user"] = varinit.settings["user"].replace(a, html_decode[a])
        return (200, {}, "")
    elif "password" in request.params:
        varinit.settings["password"] = request.params["password"]
        for a in html_decode:
            varinit.settings["password"] = varinit.settings["password"].replace(a, html_decode[a])

        return (200, {}, "")
    elif "connect_wifi" in request.params:
        functions.sysprint(str(dicts.language[varinit.settings["language"]]["display"]["connecting"]),10,cls=topbottom)
        functions.sysprint(str(varinit.settings["ssid"]),11, _refresh=True, _delay=1)
        functions.wifiattempt(use_system=False)
        if functions.wifi.radio.connected:
            import __main__
            for key in ("ssid", "password"):
                __main__.settings[key] = varinit.settings[key]
            hidden = varinit.group.hidden
            try:
                if not __main__.savesettings(__main__.settings):
                    functions.gui_notify("WiFi settings could not be saved", "error")
            finally:
                varinit.group.hidden = hidden
                functions.refresh()
            functions.savesettings()
        x = json.dumps(functions.wifi.radio.connected)
        return (200, {}, x)
    elif "save" in request.params:
        if functions.savesettings(): functions.gui_notify("Settings saved")
        x = json.dumps(functions.wifi.radio.connected)
        return (200, {}, x)
    elif "button_mode" in request.params:
        try:
            _button_mode = int(request.params["button_mode"])
            if _button_mode not in (0, 1):
                raise ValueError
            if int(varinit.settings.get("station_selection_mode", 0)) == 2:
                return (409, {}, "")
            varinit.settings["button_mode"] = _button_mode
        except:
            return (400, {}, "")
        functions.savesettings()
        return (200, {}, "")
    elif "long_button_mode" in request.params:
        try:
            _long_button_mode = int(request.params["long_button_mode"])
            if _long_button_mode not in (0, 1, 2):
                raise ValueError

            _station_mode = int(varinit.settings.get("station_selection_mode", 0))
            if _station_mode == 2 and _long_button_mode == 1:
                _long_button_mode = 0

            varinit.settings["long_button_mode"] = _long_button_mode
        except:
            return (400, {}, "")
        functions.savesettings()
        return (200, {}, "")
    elif "buses_option" in request.params:
        varinit.settings["stations"][num]["buses_option"] = 1 - int(varinit.settings["stations"][num].get("buses_option", 0))

        varinit.use_cached_data = True
        varinit.shared["scroll_timer"] = 0
        varinit.shared["loop_counter"] = 0

        functions.request_view_rebuild()
        return (200, {}, "")
    elif "type" in request.params:
        varinit.settings["stations"][num][request.params["type"].upper()] = 1 - int(varinit.settings["stations"][num][request.params["type"].upper()])
        varinit.use_cached_data = True
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "line" in request.params:
        varinit.settings["stations"][num][request.params["line"]] = 1 - int(varinit.settings["stations"][num][request.params["line"]])
        varinit.use_cached_data = True
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "multi_station_columns" in request.params:
        if varinit.if_long <= 128:
            varinit.settings["multi_station_columns"] = 2
        else:
            try:
                varinit.settings["multi_station_columns"] = max(2, min(3, int(request.params["multi_station_columns"])))
            except:
                return (400, {}, "")
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "maxdest" in request.params:
        _combined = int(varinit.settings.get("station_selection_mode", 1 if int(varinit.settings.get("multiple", 0)) else 0)) == 1
        if _combined:
            varinit.settings["maxdest"] = 5
        else:
            try:
                varinit.settings["maxdest"] = max(1, min(20, int(request.params["maxdest"])))
            except:
                pass
            functions.request_view_rebuild()
        return (200, {}, "")
    elif "direction" in request.params:
        varinit.settings["stations"][num]["direction"] = int(request.params["direction"])
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "station_selection_mode" in request.params:
        try:
            _station_mode = int(request.params["station_selection_mode"])
        except:
            _station_mode = 0
        if _station_mode not in (0, 1):
            _station_mode = 0
        varinit.settings["station_selection_mode"] = _station_mode

        varinit.settings["multiple"] = 1 if _station_mode == 1 else 0

        if _station_mode == 2:
            varinit.settings["long_button_mode"] = 0
        if _station_mode == 1:

            _old_view = functions.get_skin()
            _list_view = "list"
            if _list_view is not None:
                functions.set_skin("list")
            varinit.settings["maxdest"] = 5
            if varinit.if_long <= 128:
                varinit.settings["multi_station_columns"] = 2
            else:
                try:
                    varinit.settings["multi_station_columns"] = max(2, min(3, int(varinit.settings.get("multi_station_columns", 3))))
                except:
                    varinit.settings["multi_station_columns"] = 3
            if _old_view != _list_view:
                varinit.shared["force_view_rebuild"] = 2
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "multiple" in request.params:

        varinit.settings["multiple"] = 1 - varinit.settings["multiple"]
        varinit.settings["station_selection_mode"] = 1 if int(varinit.settings["multiple"]) else 0
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "screen" in request.params:
        varinit.screen_selector = request.params["screen"]
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "offset" in request.params:
        try:
            varinit.settings["stations"][num]["offset"] = max(0, min(30, int(request.params["offset"])))
        except:
            pass
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "brightness" in request.params:
        varinit.settings["brightness"] = int(request.params["brightness"])
        functions.colors()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "scroll" in request.params:
        varinit.settings["scroll"] = int(request.params["scroll"])

        varinit.shared["classic_scroll_interval"] = 0
        varinit.shared["classic_scroll_last_step"] = 0
        varinit.shared["classic_scroll_setting"] = int(varinit.settings["scroll"])
        return (200, {}, "")
    elif "startTime" in request.params:
        print(request.params)
        print(varinit.settings["timer"])
        varinit.settings["timer"][request.params["weekday"]] = {"start":request.params["startTime"], "end":request.params["endTime"]}
        print(varinit.settings["timer"])
        return (200, {}, mkhtml())
    elif "onoff" in request.params:
        _state = functions.toggle_screen()
        return (200, {"Content-Type": "application/json"}, json.dumps({
            "screen": "on" if _state else "off",
            "on": bool(_state)
        }))
    elif "screen_power" in request.params:
        _command = str(request.params["screen_power"]).strip().lower()
        if _command == "on":
            _state = functions.set_screen_state(True)
        elif _command == "off":
            _state = functions.set_screen_state(False)
        elif _command == "toggle":
            _state = functions.toggle_screen()
        else:
            return (400, {"Content-Type": "application/json"}, json.dumps({
                "error": "screen_power must be on, off or toggle"
            }))

        return (200, {"Content-Type": "application/json"}, json.dumps({
            "screen": "on" if _state else "off",
            "on": bool(_state)
        }))
    elif "screen_state" in request.params:
        _state = functions.get_screen_state()
        return (200, {"Content-Type": "application/json"}, json.dumps({
            "screen": "on" if _state else "off",
            "on": bool(_state)
        }))
    elif "color" in request.params:
        varinit.settings["color"] = int(request.params["color"])
        functions.colors()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "skin" in request.params:
        try:
            # The rendered View selector is already filtered to compatible
            # registered skins. Do not re-impose legacy physical-size gates
            # here: they prevented valid 128x64 (2X) skins from ever starting.
            functions.request_view_change(request.params["skin"])
        except Exception as e:
            print("VIEW selection error:", e)
        return (200, {}, "")
    elif any(key in request.params for key in ('ubahn_now_behaviour', 'ubahn_countdown_style', 'ubahn_layout', 'vbz_color', 'dsa_layout')):
        controls = functions.active_skin_manifest().get('web_controls', {}) or {}
        for key, allowed in (('ubahn_now_behaviour', (0, 1)), ('ubahn_countdown_style', (0, 1)), ('ubahn_layout', (2, 3)), ('vbz_color', (0, 1)), ('dsa_layout', (1, 2))):
            if key not in request.params:
                continue
            try:
                value = int(request.params[key])
                if not controls.get(key) or value not in allowed or (key == "ubahn_layout" and varinit.if_tall != 32):
                    return (400, {}, '')
                if key == "vbz_color" and value == 1 and str(varinit.settings["stations"][num].get("country", "")).lower() != "ch" and str(varinit.settings["stations"][num].get("operator", "")).lower() != "sl":
                    return (400, {}, "Color mode is available for Switzerland and SL only")
                varinit.settings[key] = value
            except (TypeError, ValueError):
                return (400, {}, '')
        functions.request_view_rebuild()
        return (200, {}, '')
    elif "dlr_scroll_content" in request.params:
        mode = str(request.params.get("dlr_scroll_content", "none")).lower()
        if mode not in ("none", "disruptions", "custom"):
            mode = "none"

        if mode == "custom":
            varinit.settings["custom_scroll_show"] = 1
            varinit.settings["show_msgs"] = 0
        elif mode == "disruptions":
            varinit.settings["custom_scroll_show"] = 0
            varinit.settings["show_msgs"] = 1

            varinit.shared["disruption_timer"] = time.monotonic()
        else:
            varinit.settings["custom_scroll_show"] = 0
            varinit.settings["show_msgs"] = 0
        if functions.active_skin_capability("custom_scroll"):
            if functions.active_skin_is_classic_ticker():
                varinit.shared["force_view_rebuild"] = 1
            else:
                functions.request_view_rebuild()
        return (200, {}, "")
    elif "custom_scroll_show" in request.params:
        varinit.settings["custom_scroll_show"] = 1 - int(varinit.settings.get("custom_scroll_show", 0))
        if functions.active_skin_capability("custom_scroll"):
            if functions.active_skin_is_classic_ticker():
                varinit.shared["force_view_rebuild"] = 1
            else:
                functions.request_view_rebuild()
        return (200, {}, "")
    elif "custom_scroll_text" in request.params:
        try:
            v = str(request.params["custom_scroll_text"])
            for a in html_decode:
                v = v.replace(a, html_decode[a])
            varinit.settings["custom_scroll_text"] = v
            print("CUSTOM SCROLL text saved:", v)
            if functions.active_skin_capability("custom_scroll"):
                if functions.active_skin_is_classic_ticker():
                    varinit.shared["force_view_rebuild"] = 1
                else:
                    functions.request_view_rebuild()
        except Exception as e:
            print(e)
        return (200, {}, "")
    elif "dlr_scroll_delay" in request.params:
        try:
            delay = int(request.params["dlr_scroll_delay"])
        except:
            delay = 15
        varinit.settings["dlr_scroll_delay"] = max(1, min(300, delay))
        if int(varinit.settings.get("show_msgs", 0)):
            varinit.shared["disruption_timer"] = time.monotonic()
        if functions.active_skin_capability("message_interval"):
            functions.request_view_rebuild()
        return (200, {}, "")
    elif "custom_scroll_position" in request.params:
        try:
            mode = int(request.params["custom_scroll_position"])
            if mode in (0, 1, 2):
                varinit.settings["custom_scroll_position"] = mode
            if functions.active_skin_capability("custom_scroll_position"):
                if functions.active_skin_is_classic_ticker():
                    varinit.shared["force_view_rebuild"] = 1
                else:
                    functions.request_view_rebuild()
        except Exception as e:
            print(e)
        return (200, {}, "")
    elif "list_line_display" in request.params:
        try:
            mode = int(request.params.get("list_line_display", 0))
        except:
            mode = 0
        if mode in (0, 1):
            varinit.settings["list_line_display"] = mode
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "listcolor_time" in request.params:
        varinit.settings["listcolor_time"] = 1 - int(varinit.settings.get("listcolor_time", 0))
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "night_bus_highlight" in request.params:
        # A disabled control must also be enforced on the server.
        if str(varinit.settings["stations"][num].get("operator", "")).lower() != "sl":
            return (400, {}, "Night bus highlighting is available for SL only")
        try:
            _night_mode = int(request.params["night_bus_highlight"])
        except:
            _night_mode = int(varinit.settings.get("night_bus_highlight", 0))
        if _night_mode not in (0, 1, 2):
            _night_mode = 0
        varinit.settings["night_bus_highlight"] = _night_mode
        varinit.use_cached_data = True
        varinit.shared["scroll_timer"] = 0
        varinit.shared["loop_counter"] = 0

        functions.request_view_rebuild(reset_timing=False)
        return (200, {}, "")
    elif "listcolor" in request.params:
        varinit.settings["listcolor"] = 1 - int(varinit.settings["listcolor"])
        functions.colors()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "font_size" in request.params:
        fs = request.params.get("font_size", "small")
        if varinit.if_long <= 64 or functions.get_skin() != "list" or int(varinit.settings.get("station_selection_mode", varinit.settings.get("multiple", 0))) == 1:
            return (400, {}, "Font size is not configurable in this view")
        if fs not in ("mini", "small", "large"):
            return (400, {}, "Invalid font size")
        varinit.settings["mini"] = 1 if fs == "mini" else 0
        varinit.settings["large_list"] = 1 if fs == "large" else 0
        functions.colors()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "xs_line_id" in request.params:
        varinit.settings["xs_line_id"] = 1 - int(varinit.settings.get("xs_line_id", 0))
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "show_clock_row" in request.params:
        varinit.settings["show_clock_row"] = 1 - int(varinit.settings.get("show_clock_row", 0))
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "clock_row_date" in request.params:
        varinit.settings["clock_row_date"] = 1 - int(varinit.settings.get("clock_row_date", 0))
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "clock_row_position" in request.params:
        v = request.params["clock_row_position"]
        varinit.settings["clock_row_position"] = v if v in ("top", "bottom") else "bottom"
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "clock_row_align" in request.params:
        v = request.params["clock_row_align"]
        varinit.settings["clock_row_align"] = v if v in ("left", "center", "right") else "left"
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "clock_row_color" in request.params:
        v = request.params["clock_row_color"]
        varinit.settings["clock_row_color"] = v if v in ("white", "yellow", "red", "green", "blue") else "white"
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "dest_scroll" in request.params:
        if not functions.supports_long_destinations():
            return (400, {}, "Destination scrolling is not supported by this skin")
        value = request.params.get("dest_scroll", "switch")
        if value == "switch":
            value = str(1 - int(varinit.settings.get("dest_scroll", 0)))
        if value not in ("0", "1"):
            return (400, {}, "Invalid long destination setting")
        varinit.settings["dest_scroll"] = int(value)
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "invert" in request.params:
        varinit.settings["invert"] = 1 - int(varinit.settings["invert"])
        functions.colors()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "strip_dest" in request.params:
        try:
            strip_dest = []
            parts = request.params["strip_dest"]
            for a in html_decode: parts = parts.replace(a, html_decode[a])
            for part in parts.split(","):
                part = part.strip()
                if part: strip_dest.append(part)
            varinit.settings["strip_dest"] = strip_dest
            functions.request_view_rebuild()
        except Exception as e:
            print(e)
        return (200, {}, "")
    elif "dest_abbrev" in request.params:
        try:
            dest_abbrev = []
            parts = request.params["dest_abbrev"]
            for a in html_decode: parts = parts.replace(a, html_decode[a])
            for part in parts.split(","):
                part = part.strip()
                if "=" in part:
                    long, short = part.split("=", 1)
                    long = long.strip()
                    if long: dest_abbrev.append([long, short.strip()])
            varinit.settings["dest_abbrev"] = dest_abbrev
            functions.request_view_rebuild()
        except Exception as e:
            print(e)
        return (200, {}, "")
    elif "show_lines" in request.params:
        try:
            show_lines = []
            lines = request.params["show_lines"].replace("%20", "")
            for line in lines.split(","):
                show_lines.append(line)
            varinit.settings["show_lines"] = show_lines
            functions.request_view_rebuild()
        except Exception as e:
            print(e)
        return (200, {}, "")
    elif "no_more_departures" in request.params:
        if request.params["no_more_departures"] == "": varinit.settings["no_more_departures"] = dicts.language[settings["language"]]["display"]["no_more_departures"]
        else: varinit.settings["no_more_departures"] = str(request.params["no_more_departures"])
        for a in html_decode:
            varinit.settings["no_more_departures"] = varinit.settings["no_more_departures"].replace(a, html_decode[a])
        varinit.text = functions.load_text()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "mins" in request.params:
        varinit.settings["mins"] = str(request.params["mins"])
        for a in html_decode:
            varinit.settings["mins"] = varinit.settings["mins"].replace(a, html_decode[a])
        if not varinit.settings["mins"]:
            varinit.settings["mins"] = functions.default_minute_suffix()
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "now_text" in request.params:
        varinit.settings["now_text"] = str(request.params["now_text"]) or "Nu"
        for a in html_decode:
            varinit.settings["now_text"] = varinit.settings["now_text"].replace(a, html_decode[a])
        functions.request_view_rebuild()
        return (200, {}, "")
    elif "rotate" in request.params:
        current = varinit.display.rotation
        new_r = (current + 90) % 360
        varinit.display.rotation = new_r
        varinit.settings["rotation"] = new_r
        varinit.if_long = varinit.display.width
        varinit.if_tall = varinit.display.height
        varinit.rotated = new_r in (90, 270)
        if varinit.rotated:
            _list_view = "list"
            if _list_view is not None:
                functions.set_skin("list")
        functions.colors()
        functions.switch(force=True)
        return (200, {}, "")
    if functions.wifi.radio.connected == True: functions.reset_scroll()
    print("mkhtml 0")

    if varinit.html_cache and functions.wifi.radio.connected == False:
        print("Using cached HTML")
        # Rebuild from existing scan results so the native theme and navbar stay current.
        varinit.html_cache = web.html()
        return (200, {"Content-Type":"text/html; charset=utf-8"}, varinit.html_cache)
    else:
        print("Generating new HTML")
        varinit.html_cache = mkhtml(0)
        return (200, {"Content-Type":"text/html; charset=utf-8"}, varinit.html_cache)

@ampule.route("/checknet")
def checknet_route(request):
    varinit.checknet = 1
    netlist = functions.scan()
    varinit.netlist = netlist
    opts = "<option value='" + str(varinit.settings["ssid"]) + "' selected>" + str(varinit.settings["ssid"]) + "</option>"
    for n in netlist:
        ns = str(n)
        opts += "<option value='" + ns + "'>" + ns + "</option>"
    return (200, {}, opts)

def _escape_html(value):
    return str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

@ampule.route('/latest-error', method='GET')
def _latest_error_route(request):
    return (200, {'Content-Type':'text/plain; charset=utf-8', 'Cache-Control':'no-store'}, functions.latest_error())

@ampule.route("/search")
def search_station(request):
    num = varinit.screen_selector
    sstring = request.params.get("sstring", "") if hasattr(request.params, 'get') else ""
    if not sstring:
        try: sstring = request.params["sstring"]
        except: return (200, {}, "")
    datastr = '<option value="0">' + varinit.dicts.language[varinit.settings["language"]]["display"]["select_station"] + '</option>'
    try:
        data = functions.search_stop(num, sstring)
        datalist = []
        for stations in data:
            datalist.append((stations, data[stations]))
        datalist = sorted(datalist, key=lambda x: x[0])
        for a in datalist:
            name = str(a[0])
            siteid = str(a[1])
            varinit.datadict[siteid] = name
            datastr += '<option value="' + _escape_html(siteid) + '">' + _escape_html(name) + '</option>'
    except Exception as e:
        print("Search error:", e)
    varinit.results = datastr
    return (200, {"Content-Type":"text/html; charset=utf-8"}, datastr)

@ampule.route("/setdns")
def _dns(request):
    print("================== DNS ==================")
    print(request.params)
    try:
        if request.params["clear"] == "true":
            import os
            os.remove("no_dhcp")
            print("Flushed manual DHCP settings")
    except Exception as e:
        print("FLUSHING IP: Read only!! + ", e)

    functions.reset()
    return (200, {}, mkhtml())

@ampule.route("/dns")
def enable_dns(request):
    varinit.dns = True
    return (200, {}, mkhtml())

@ampule.route("/setdns", method="POST")
def _dns_save(request):
    print("================== DNS / POST ==================")
    import ipaddress
    pairs = request.body.split('&')
    parsed_data = {}
    for pair in pairs:
        key, value = pair.split('=')
        parsed_data[key] = value
    request.params = parsed_data
    print(request.params)

    functions.cls(topbottom)
    functions.refresh()
    try:
        with open("no_dhcp", "w") as f:
            f.write(json.dumps(request.params))
    except Exception as e:
        print("SETTINGS IP: Read only + ", e)
    functions.wifiattempt()
    return (200, {}, mkhtml())

@ampule.route('/settings')
def _settings(request):
    return (200, {}, str({k:v for k,v in varinit.settings.items() if k not in ("dk_api_key", "password")}))

@ampule.route('/generate_204')
def _android(request):
    print({k:v for k,v in varinit.settings.items() if k not in ("dk_api_key", "password")})
    return (204, {}, "")

@ampule.route('/check_network_status')
def _check_network_status(request):
    x = json.dumps(functions.wifi.radio.connected)
    print(x)
    return (200, {}, x)

@ampule.route('/invert')
def _invert(request):
    varinit.settings["invert"] = 1 - int(varinit.settings["invert"])
    functions.colors()
    functions.request_view_rebuild()
    return (200, {}, "")

@ampule.route('/debug')
def _debug(request):
    try: varinit.settings["debug"] = 1 - varinit.settings["debug"]
    except: varinit.settings["debug"] = 1
    return (200, {}, "Debugmode: " + str(varinit.settings["debug"]))

@ampule.route('/ping')
def _ping_graph(request):
    varinit.ping = 1 - varinit.ping
    if not varinit.ping: return  (200, {}, mkhtml())

    while varinit.ping:
        if functions.ping_screen(): break
    return (200, {}, mkhtml())

@ampule.route("/exit", method="GET")
def webinterface(request):
    varinit.exit = True

    return (200, {}, """<meta http-equiv="refresh" content="0; url=../" />""")

# Register embedded store routes once; network access waits for the store page.
import skinstore_web

# MatrixBox owns pairing/authentication and calls these hooks only for the running app.
_PHONE_STATION_KEYS = ("country", "operator", "siteid", "mystation", "METRO", "BUS", "TRAIN", "TRAM", "SHIP", "red", "green", "blue", "offset", "direction")
_PHONE_TRAFFIC_KEYS = ("METRO", "BUS", "TRAIN", "TRAM", "SHIP", "red", "green", "blue")

def _phone_slots():
    if varinit.display.width <= 64: return ("1", "2", "3")
    if varinit.if_long > 128 and int(varinit.settings.get("multi_station_columns", 3)) == 3: return ("1", "2", "3")
    return ("1", "2")

def _phone_styles():
    from skinloader import renderer_view_options
    if varinit.display.width <= 64 or varinit.rotated or int(varinit.settings.get("multiple", 0)): return [["list", "List"]]
    size = str(varinit.display.width) + "x" + str(varinit.display.height)
    return [[v["id"], v["name"]] for v in renderer_view_options()
            if not v["manifest"].get("supported_display_sizes") or size in v["manifest"]["supported_display_sizes"]]

def _phone_font_available():
    return varinit.if_long > 64 and not varinit.rotated and functions.get_skin() == "list" and not int(varinit.settings.get("station_selection_mode", varinit.settings.get("multiple", 0)))

def _phone_values():
    s = varinit.settings
    values = {key: s.get(key, entry["default"]) for key, entry in settings_registry.REGISTRY.items()}
    values["stations"] = {n: {key: s["stations"][n][key] for key in _PHONE_STATION_KEYS if key in s["stations"][n]} for n in _phone_slots()}
    values["skin"] = functions.get_skin()
    values["font_size"] = "mini" if int(s.get("mini", 0)) else ("large" if int(s.get("large_list", 0)) else "small")
    styles = _phone_styles()
    hidden = [key for key in settings_registry.REGISTRY if not settings_registry.available(key, functions)]
    if len(styles) <= 1: hidden.append("skin")
    if not _phone_font_available(): hidden.append("font_size")
    values["_hidden"] = hidden
    values["_options"] = {"skin": styles}
    return values

def _phone_station_changes(value):
    # Validate the entire request before mutating any station.
    if not isinstance(value, dict) or not value: raise ValueError("Send station fields by slot")
    result = {}
    for n, fields in value.items():
        if n not in _phone_slots() or not isinstance(fields, dict): raise ValueError("Invalid station slot")
        if any(key not in _PHONE_STATION_KEYS for key in fields): raise ValueError("Unsupported station field")
        old = varinit.settings["stations"][n]
        new = dict(old)
        co = fields.get("country", old["country"])
        op = fields.get("operator", old["operator"])
        if not isinstance(co, str) or not isinstance(op, str): raise ValueError("Invalid operator")
        co, op = co.lower(), op.lower()
        if "country" in fields or "operator" in fields or "siteid" in fields:
            if co not in web.country_and_operators or op not in [item[0] for item in web.country_and_operators[co]]: raise ValueError("Unknown operator")
            if (co, op) != (old["country"], old["operator"]) and "siteid" not in fields: raise ValueError("Choose a station for the new operator")
            new["country"], new["operator"] = co, op
        if "siteid" in fields or "mystation" in fields:
            sid, name = fields.get("siteid"), fields.get("mystation")
            if not isinstance(sid, str) or not 1 <= len(sid) <= 96 or any(c in sid for c in "&?#<>\r\n "): raise ValueError("Invalid station id")
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80 or any(c in name for c in "<>\r\n"): raise ValueError("Invalid station name")
            new["siteid"], new["mystation"] = sid, name.split(",")[0].split("(")[0].strip()
            if not new["mystation"]: raise ValueError("Empty station name")
        for key in _PHONE_TRAFFIC_KEYS:
            if key in fields:
                if fields[key] not in (0, 1, True, False): raise ValueError("Invalid traffic filter")
                new[key] = int(fields[key])
        if "offset" in fields:
            if type(fields["offset"]) is not int or not 0 <= fields["offset"] <= 30: raise ValueError("Invalid offset")
            new["offset"] = fields["offset"]
        if "direction" in fields:
            if type(fields["direction"]) is not int or fields["direction"] not in (0, 1, 2): raise ValueError("Invalid direction")
            new["direction"] = fields["direction"]
        result[n] = new
    return result

def _phone_set(key, value):
    s = varinit.settings
    previous = {}
    try:
        if key == "stations":
            changes = _phone_station_changes(value)
            previous["stations"] = dict(s["stations"])
            s["stations"].update(changes)
            varinit.cached_departure_data.clear()
            varinit.use_cached_data = False
            varinit.deviations_list = []
            functions.request_view_rebuild()
        elif key == "skin":
            if value not in [item[0] for item in _phone_styles()]: return "Unavailable view"
            if value == functions.get_skin(): return None
            previous = {"skin": s.get("skin", "list"), "mins": s.get("mins", " min")}
            functions.request_view_change(value)
        elif key == "font_size":
            if not _phone_font_available() or value not in ("mini", "small", "large"): return "Unavailable font"
            previous = {"mini": s.get("mini", 0), "large_list": s.get("large_list", 0)}
            s["mini"], s["large_list"] = int(value == "mini"), int(value == "large")
            functions.colors()
            functions.request_view_rebuild()
        elif key in settings_registry.REGISTRY:
            previous[key] = s.get(key, settings_registry.REGISTRY[key]["default"])
            settings_registry.apply(s, {key: value}, functions)
        else: return "Not a supported setting"
        if functions.savesettings(): return None
        s.update(previous)
        if key == "font_size": functions.colors()
        functions.request_view_rebuild()
        return "Could not save"
    except (ValueError, TypeError) as exc:
        return str(exc)

try:
    import app_settings
    app_settings.hook = {"get": _phone_values, "set": _phone_set}
except ImportError:
    pass
