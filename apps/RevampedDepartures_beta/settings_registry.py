"""Shared validation for web and paired-phone settings. No hardware imports."""
REGISTRY = {'show_my_station': {'type': 'switch', 'default': 0, 'options': None, 'query': 'show_station'}, 'show_msgs': {'type': 'switch', 'default': 0, 'options': None, 'query': 'show_msgs'}, 'sleep': {'type': 'switch', 'default': 0, 'options': None, 'query': 'sleep'}, 'rt_indicator': {'type': 'switch', 'default': 0, 'options': None, 'query': 'rt_indicator'}, 'clocktime': {'type': 'choice', 'default': 0, 'options': [[0, 'Automatic'], [1, 'Clock time'], [2, 'Minutes']], 'query': 'clocktime'}, 'now_style': {'type': 'choice', 'default': 'text', 'options': [['text', 'Text'], ['blank', 'Empty']], 'query': 'now_style'}, 'line_length': {'type': 'range', 'default': 3, 'options': [0, 8], 'query': 'line_length'}, 'list_icons': {'type': 'switch', 'default': 0, 'options': None, 'query': 'list_icons'}, 'crowd_icons': {'type': 'switch', 'default': 0, 'options': None, 'query': 'crowd_icons'}, 'platform': {'type': 'switch', 'default': 0, 'options': None, 'query': 'platform'}, 'list_icon_color': {'type': 'choice', 'default': 'orange', 'options': [['orange', 'Orange'], ['amber', 'Amber'], ['white', 'White'], ['gray', 'Gray']], 'query': 'list_icon_color'}, 'crowd_color': {'type': 'choice', 'default': 'orange', 'options': [['orange', 'Orange'], ['amber', 'Amber'], ['white', 'White'], ['gray', 'Gray']], 'query': 'crowd_color'}, 'platform_color': {'type': 'choice', 'default': 'orange', 'options': [['orange', 'Orange'], ['amber', 'Amber'], ['white', 'White'], ['gray', 'Gray']], 'query': 'platform_color'}}
ICON_KEYS = {"list_icons":"list_icons", "crowd_icons":"crowd_icons", "platform":"platform", "list_icon_color":"list_icons", "crowd_color":"crowd_icons", "platform_color":"platform"}
BY_QUERY = {entry["query"]: key for key, entry in REGISTRY.items()}

def validate(key, value):
    entry = REGISTRY[key]
    kind = entry["type"]
    if kind == "switch":
        if value not in (0, 1, True, False): raise ValueError("Expected on or off")
        return int(value)
    if kind == "range":
        if type(value) is not int or not entry["options"][0] <= value <= entry["options"][1]: raise ValueError("Out of range")
    elif value not in [item[0] for item in entry["options"]]: raise ValueError("Invalid choice")
    return value

def available(key, functions):
    if key in ICON_KEYS:
        return functions.get_skin() == "list" and functions.list_icon_availability().get(ICON_KEYS[key], False)
    return True

def apply(settings, changes, functions):
    checked = {}
    for key, value in changes.items():
        if not available(key, functions): raise ValueError("Unavailable in this layout")
        checked[key] = validate(key, value)
    settings.update(checked)
    functions.request_view_rebuild()

def web_changes(params, settings):
    changes = {}
    for query, key in BY_QUERY.items():
        if query not in params: continue
        raw = params[query]
        entry = REGISTRY[key]
        if entry["type"] == "switch":
            explicit = "on" in params or key in ICON_KEYS
            raw = params.get("on", raw)
            if "on" in params and raw not in ("0", "1"): raise ValueError("Invalid explicit switch")
            if explicit and raw in ("0", "1"): value = int(raw)
            elif raw in ("switch", "true", "True", "", "1", "0"): value = 1-int(settings.get(key, entry["default"]))
            else: raise ValueError("Invalid switch")
        elif isinstance(entry["default"], int): value = int(raw)
        else: value = raw
        changes[key] = value
    return changes
