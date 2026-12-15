"""Local official-style skin loader. SkinStore owns downloads.

Only render() is required. Other hooks: on_enter, animate_tick,
message_active, refresh_settings, on_exit. List is part of functions.py.
"""
import os
import json
import time

_ROOT = __file__.replace('\\', '/').rsplit('/', 1)[0] if '/' in __file__.replace('\\', '/') else '.'
_MANIFESTS = {}
_REJECTED = {}
_active = None
_active_id = None
_last_render = 0
_recovering = False
_display_group = None
_display_children = ()
_LIST_MANIFEST = {'id': 'list', 'name': 'List', 'manifest_version': 1, 'requires_departurebox': '0.3.0', 'optimized_display_sizes': ['64x32', '128x32', '128x64', '192x32', '256x32'], 'departure_count': 4, 'departure_count_by_size': {'128x64': 8}, 'supports_tick': True, 'supported_display_sizes': [], 'defaults': {'mins': ' min', 'maxdest': 4, 'listcolor': 1, 'listcolor_time': 1, 'night_bus_highlight': 0, 'list_line_display': 1, 'clocktime': 0}, 'combined_defaults': {'maxdest': 5}, 'capabilities': {'line_metadata': True, 'departure_details': True, 'custom_scroll': False, 'custom_scroll_position': False, 'scroll_speed': False, 'clock': True, 'line_minute_colour': True, 'clock_extra': True, 'message_interval': False}, 'web_controls': {'icons': True, 'long_destinations': True, 'scroll_text': False, 'scroll_selector': False, 'custom_text_requires_custom_mode': False, 'message_interval': False, 'message_interval_custom': False, 'scroll_position': False, 'scroll_speed': False, 'clock': True, 'clock_extra': True, 'line_minute_colour': True, 'line_display_default': 1}, 'show_in_view_menu': True, 'label': 'List', 'version': 'builtin', 'files': ['renderer.py']}

def parse_version(value):
    parts = str(value).lstrip('v').split('.')
    if not 1 <= len(parts) <= 4 or any(not p.isdigit() for p in parts):
        raise ValueError('Invalid version: ' + str(value))
    return tuple([int(p) for p in parts] + [0] * max(0, 4 - len(parts)))

def find_version_marker(directory):
    found = []
    for name in os.listdir(directory):
        if not name.startswith('v'):
            continue
        try:
            version = parse_version(name)
            with open(directory.rstrip('/') + '/' + name) as handle:
                json.load(handle)
            found.append((version, name))
        except (ValueError, OSError):
            pass
    if not found:
        return None, None
    name = sorted(found)[-1][1]
    return name[1:], name

def canonical_id(value):
    return 'list' if str(value) == 'sl_list' else str(value)

def _valid_id(value):
    return bool(value) and all(c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in value)

def resync_skins(reload_modules=True):
    _MANIFESTS.clear()
    _REJECTED.clear()
    _MANIFESTS['list'] = _LIST_MANIFEST
    try:
        names = sorted(os.listdir(_ROOT + '/skins'))
    except OSError:
        names = []
    app_version, unused = find_version_marker(_ROOT)
    for skin_id in names:
        if skin_id == 'list' or not _valid_id(skin_id):
            continue
        try:
            with open(_ROOT + '/skins/' + skin_id + '/manifest.json', 'rb') as handle:
                manifest = json.loads(handle.read().decode('utf-8'))
            if not isinstance(manifest, dict) or manifest.get('id', skin_id) != skin_id:
                raise ValueError('Manifest id must match folder')
            if int(manifest.get('manifest_version', 1)) != 1:
                raise ValueError('Unsupported manifest version')
            required = manifest.get('min_app_version', manifest.get('requires_departurebox', '0'))
            if parse_version(app_version or '0') < parse_version(required):
                raise ValueError('Requires app ' + str(required))
            if 'renderer.py' not in os.listdir(_ROOT + '/skins/' + skin_id):
                raise ValueError('Missing renderer.py')
            for field in ('defaults', 'combined_defaults', 'web_controls', 'capabilities'):
                if not isinstance(manifest.get(field, {}), dict):
                    raise ValueError('Invalid ' + field)
            if int(manifest.get('departure_count', 4)) < 1:
                raise ValueError('Invalid departure_count')
            manifest['id'] = skin_id
            manifest.setdefault('name', manifest.get('label', skin_id))
            _MANIFESTS[skin_id] = manifest
        except Exception as exc:
            _REJECTED[skin_id] = str(exc)
    return tuple(_MANIFESTS)

def renderer_manifest(skin_id):
    manifest = _MANIFESTS.get(canonical_id(skin_id))
    return dict(manifest) if manifest is not None else None

def migrate_settings(settings):
    """One-time conversion; legacy numbers never enter runtime or UI."""
    changed = 'listmode' in settings or 'skin' not in settings or settings.get('skin') == 'sl_list'
    if 'skin' not in settings:
        try:
            old = int(settings.get('listmode', 0))
        except (ValueError, TypeError):
            old = None
        settings['skin'] = {0: 'sl_classic', 1: 'list', 2: 'tfl_dlr', 4: 'sl_modern'}.get(old, 'list')
    settings['skin'] = canonical_id(settings['skin'])
    settings.pop('listmode', None)
    return changed

def renderer_view_options():
    return tuple({'id': sid, 'renderer_id': sid,
                  'name': m.get('name', sid), 'manifest': dict(m)}
                 for sid, m in _MANIFESTS.items() if m.get('show_in_view_menu', True))

def _size_defaults(manifest):
    import varinit
    defaults = dict(manifest.get('defaults', {}) or {})
    size = str(varinit.display.width) + 'x' + str(varinit.display.height)
    defaults.update((manifest.get('defaults_by_size', {}) or {}).get(size, {}) or {})
    return defaults

def renderer_ui_profiles():
    return {sid: {
        'id': sid, 'name': m.get('name', sid),
        'departure_count': (_size_defaults(m).get('maxdest', m.get('departure_count', 4))
                            if m.get('defaults_by_size') else m.get('departure_count', 4)),
        'defaults': _size_defaults(m), 'controls': m.get('web_controls', {}),
        'optimized_display_sizes': m.get('optimized_display_sizes', []),
        'requires_departurebox': m.get('requires_departurebox', '0'),
        'skin_version': m.get('version', '')}
        for sid, m in _MANIFESTS.items()}

def load(skin_id):
    skin_id = canonical_id(skin_id)
    if skin_id == 'list':
        import functions
        return {name: getattr(functions, 'list_' + name) for name in
                ('on_enter', 'render', 'animate_tick', 'message_active', 'refresh_settings', 'on_exit')}
    if skin_id not in _MANIFESTS or not _valid_id(skin_id):
        raise ValueError('Skin unavailable: ' + skin_id)
    path = _ROOT + '/skins/' + skin_id + '/renderer.py'
    with open(path, 'rb') as handle:
        source = handle.read().decode('utf-8')
    namespace = {'__name__': 'skin_' + skin_id, '__file__': path}
    exec(compile(source, path, 'exec'), namespace)
    if not callable(namespace.get('render')):
        raise ValueError('Skin requires render()')
    for hook in ('on_enter', 'animate_tick', 'message_active', 'refresh_settings', 'on_exit', 'fetch_idle'):
        if hook in namespace and not callable(namespace[hook]):
            raise ValueError('Invalid hook: ' + hook)
    return namespace

_last_fault = None
_last_fault_at = -60

def _log_fault(phase, exc, recovering=False):
    global _last_fault, _last_fault_at
    skin = _active_id or (phase[9:] if phase.startswith('activate ') else 'unknown')
    text = 'RevampedDepartures: ' + str(skin) + ' / ' + phase + ': ' + repr(exc)
    print('SKIN FAULT:', text)
    now = time.monotonic()
    if text == _last_fault and now - _last_fault_at < 20:
        return
    _last_fault, _last_fault_at = text, now
    try:
        import functions
        prefix = 'Attempting List fallback. ' if recovering else ''
        functions.gui_notify(prefix + text, 'error', detail=text)
    except Exception as notify_exc:
        print('Skin fault reporting:', notify_exc)

def _exit():
    global _active, _active_id
    if _active and callable(_active.get('on_exit')):
        try:
            _active['on_exit']()
        except Exception as exc:
            _log_fault('on_exit', exc)
    _active = None
    _active_id = None

def _reset_display():
    global _display_group, _display_children
    import functions
    import varinit
    if _display_group is None:
        _display_group = varinit.group
        _display_children = tuple(varinit.group)
    varinit.group = _display_group
    varinit.display.root_group = _display_group
    for index in range(len(_display_group) - 1, -1, -1):
        if not any(_display_group[index] is child for child in _display_children):
            _display_group.pop(index)
    for child in _display_children:
        if not any(item is child for item in _display_group):
            _display_group.append(child)
        child.hidden = False
    for index, color in ((3, 0x000765), (4, (100, 0, 0)), (5, (20, 20, 20))):
        functions.set_palette_color(index, color)
    functions.clear_connection_warning()
    varinit.active_message = False
    varinit.dest_scroll_state = {}
    for group in varinit.dest_tgs:
        group.hidden = True
    varinit.overlay_tg.hidden = True
    varinit.overlay_bmp.fill(0)
    for group, y in ((varinit.tg1, -32), (varinit.tg2, -16), (varinit.tg3, 0)):
        group.x = 0
        group.y = y
    for bitmap in (functions.top, functions.bottom, functions.topbottom):
        functions.cls(bitmap)

def _recover(phase, exc):
    global _recovering
    _log_fault(phase, exc, recovering=not _recovering)
    if _recovering:
        return False
    _recovering = True
    try:
        return activate('list', splash=False, apply_defaults=True)
    except Exception as fallback_exc:
        _log_fault('built-in List', fallback_exc)
        return False
    finally:
        _recovering = False

def activate(skin_id, splash=False, apply_defaults=False):
    global _active, _active_id
    import functions
    import varinit
    skin_id = canonical_id(skin_id)
    combined = int(varinit.settings.get('station_selection_mode', int(bool(varinit.settings.get('multiple', 0))))) == 1
    if combined or varinit.display.width <= 64 or varinit.rotated:
        skin_id = 'list'
    try:
        _exit()
        _reset_display()
        # Reclaim detached skin objects before allocating the next renderer.
        # Do not collect on every animation tick.
        import gc
        functions._glyph_cache.clear()
        gc.collect()
        if splash:
            functions.view_switch_loading(2.0)
        # Set identity before hooks/data parsing; host helpers consult the manifest.
        varinit.settings['skin'] = skin_id
        manifest = renderer_manifest(skin_id)
        if manifest is None:
            raise ValueError('Skin unavailable: ' + skin_id)
        if skin_id != 'list':
            size = str(varinit.display.width) + 'x' + str(varinit.display.height)
            supported = manifest.get('supported_display_sizes', [])
            if supported and size not in supported:
                raise ValueError('Unsupported display: ' + size)
        if apply_defaults:
            varinit.settings.update(_size_defaults(manifest))
        if combined:
            varinit.settings.update(manifest.get('combined_defaults', {}))
        varinit.settings['mins'] = functions.default_minute_suffix(skin_id)
        if manifest.get('reset_disruption_timer_on_enter'):
            varinit.shared['disruption_timer'] = time.monotonic()
        _active_id = skin_id
        _active = load(skin_id)
        if callable(_active.get('on_enter')):
            _active['on_enter']()
        return render(allow_messages=False)
    except Exception as exc:
        return _recover('activate ' + skin_id, exc)

def render(allow_messages=True):
    global _last_render
    import functions
    if not _active:
        return False
    try:
        # Official third-party render() takes no arguments. Our built-in/shared
        # message preparation observes this flag without changing that contract.
        functions.skin_allow_messages = allow_messages
        functions.begin_departure_frame()
        # Only a normal refresh can animate the previously completed frame.
        functions._fetch_animation = None
        if allow_messages and _last_render and functions.get_screen_state():
            if _active_id == 'list':
                functions._fetch_animation = functions.list_fetch_idle
            else:
                functions._fetch_animation = _active.get('fetch_idle')
        try:
            _active['render']()
        except Exception:
            functions.end_departure_frame(False)
            raise
        finally:
            functions._fetch_animation = None
        functions.end_departure_frame()
        _last_render = time.monotonic()
        functions.refresh()
        functions.collect_after_render()
        return True
    except Exception as exc:
        return _recover('render', exc)

def animate_tick():
    import functions
    if not _active or not functions.get_screen_state():
        return False
    try:
        hook = _active.get('animate_tick')
        if hook is None and time.monotonic() > _last_render + float(functions.updatedelay):
            return render()
        action = hook() if hook else False
        if action == 'rebuild':
            return render()
        if action == 'refresh':
            functions.refresh()
        return bool(action)
    except Exception as exc:
        return _recover('animate_tick', exc)

def refresh_settings():
    if _active and callable(_active.get('refresh_settings')):
        try:
            _active['refresh_settings']()
        except Exception as exc:
            return _recover('refresh_settings', exc)
    return render(allow_messages=False)
