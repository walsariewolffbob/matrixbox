"""tfl_dlr presentation; shared data and messages come from functions.py."""
import time
import random
import functions
import varinit
_state = {}

def _font_width(text, font_index):
    f = functions.fonts[font_index]
    total = 0
    for c in str(text):
        if c not in f:
            c = '_'
        total += f[c][0] if isinstance(f[c][1], int) else len(f[c][1])
    return total

def _dlr_upper(text):
    text = str(text).upper()
    return text.replace('å', 'Å').replace('ä', 'Ä').replace('ö', 'Ö')

def _dlr_abbreviate_dest(text, max_px, font_index, uppercase=False):
    raw_text = str(text)
    text = raw_text

    def _fits(candidate):
        rendered = _dlr_upper(candidate) if uppercase else str(candidate)
        return _font_width(rendered, font_index) <= max_px
    if _fits(text):
        return text
    for pair in functions.varinit.settings.get('dest_abbrev', []):
        if not isinstance(pair, list) or len(pair) != 2:
            continue
        long, short = pair
        if long and long in text:
            text = text.replace(long, short)
            if _fits(text):
                return text
    for pair in functions.dicts.replace_list_destinations:
        try:
            long, short = pair
        except:
            continue
        if long and long in text:
            text = text.replace(long, short)
            if _fits(text):
                return text
    try:
        mapped = functions.station_names_dict.get(raw_text)
    except:
        mapped = None
    if mapped and _fits(mapped):
        return mapped
    if mapped:
        return mapped
    return text

def _dlr_clock_string():
    t = time.localtime(functions.varinit.currenttime)

    def _z(n):
        s = str(n)
        return '0' + s if len(s) == 1 else s
    return _z(t[3]) + ':' + _z(t[4])

def _dlr_scroll_delay_seconds():
    return functions._scroll_delay_seconds()

def _bottom_y():
    return max(16, int(functions.varinit.if_tall) - 16)

def _reset_message_cycle():
    functions.varinit.dlr_message_state = {'phase': 'normal', 'normal_since': time.monotonic(), 'last_step': 0, 'message': '', 'message_width': 0}
    try:
        functions.varinit.tg2.x = 0
        functions.varinit.tg2.y = _bottom_y()
    except:
        pass

def _message_active():
    try:
        return functions.varinit.dlr_message_state.get('phase', 'normal') != 'normal'
    except:
        return False

def _animation_tick():
    try:
        state = functions.varinit.dlr_message_state
        if not isinstance(state, dict):
            raise TypeError
    except:
        _reset_message_cycle()
        state = functions.varinit.dlr_message_state
    now = time.monotonic()
    phase = state.get('phase', 'normal')
    if phase != 'normal' and functions._dlr_scroll_content_mode() == 'none':
        _reset_message_cycle()
        return 'message_cancelled'
    if phase == 'normal':
        if now < float(state.get('normal_since', now)) + _dlr_scroll_delay_seconds():
            return False
        msg = functions.next_scroll_message()
        state['normal_since'] = now
        if not msg:
            return False
        state['phase'] = 'slide_down'
        state['message'] = msg
        state['last_step'] = 0
        return True
    _step_delay = 0.015 if phase == 'scroll_message' else 0.03
    if now < float(state.get('last_step', 0)) + _step_delay:
        return False
    state['last_step'] = now
    if phase == 'slide_down':
        try:
            functions.varinit.tg2.y += 1
            if False:
                functions.refresh(1)
        except:
            pass
        if functions.varinit.tg2.y >= _bottom_y() + 16:
            functions.varinit.tg2.y = _bottom_y()
            functions.varinit.tg2.x = functions.varinit.if_long
            functions.cls(functions.bottom)
            state['message_width'] = functions.renderstring(state.get('message', ''), large=True, _cls=functions.bottom)
            state['phase'] = 'scroll_message'
            if False:
                functions.refresh(1)
        return 'refresh'
    if phase == 'scroll_message':
        try:
            functions.varinit.tg2.x -= 1
            if False:
                functions.refresh(1)
        except:
            pass
        if functions.varinit.tg2.x < -int(state.get('message_width', 0)):
            functions.varinit.tg2.x = 0
            functions.varinit.tg2.y = _bottom_y()
            state['phase'] = 'normal'
            state['normal_since'] = now
            state['message'] = ''
            state['message_width'] = 0
            return 'message_complete'
        return 'refresh'
    _reset_message_cycle()
    return False

def _draw_departures(_departure_data):
    try:
        _dlr_phase = functions.varinit.dlr_message_state.get('phase', 'normal')
    except:
        _reset_message_cycle()
        _dlr_phase = 'normal'
    setattr(varinit, 'currentfont', 0)
    functions.varinit.tg1.y, functions.varinit.tg2.y, functions.varinit.tg3.y = (0, _bottom_y(), int(functions.varinit.if_tall))
    functions.varinit.tg1.x, functions.varinit.tg2.x, functions.varinit.tg3.x = (0, 0, 0)
    if functions.varinit.shared['loop_counter'] == -7:
        functions.reset()
    functions.varinit.tg1.y, functions.varinit.tg2.y, functions.varinit.tg3.y = (0, _bottom_y(), int(functions.varinit.if_tall))
    _wide_height = _bottom_y() > 16
    _row_capacity = 1 + _bottom_y() // 8
    # End the stationary bitmap exactly where the animated strip begins.
    # This avoids covering the strip with the opaque splash TileGrid.
    _static_bmp = functions.topbottom if _wide_height else functions.top
    _static_offs = _static_bmp.height - _bottom_y() if _wide_height else 0
    if _wide_height:
        functions.varinit.tg3.y = -_static_offs
    functions.cls(functions.topbottom)
    trainlist = functions.reformat_data(_departure_data)
    if not isinstance(trainlist, list) or not trainlist:
        functions.cls(functions.top)
        functions.cls(functions.bottom)
        _msg = str(trainlist).strip() if trainlist is not None else ''
        _no_more = str(functions.varinit.settings.get('no_more_departures', '')).strip()
        if not _no_more:
            _no_more = functions.dicts.language[functions.varinit.settings['language']]['display']['no_more_departures']
        if _no_more and (_no_more in _msg or not _msg):
            setattr(varinit, 'currentfont', 0)
            functions.renderstring(_no_more, 1, large=True, target_bmp=_static_bmp, target_offs=_static_offs + 2) if _wide_height else functions.renderstring(_no_more, 1, large=True, _cls=functions.top)
        elif _msg:
            setattr(varinit, 'currentfont', 0)
            functions.renderstring(_msg, 1, large=True, target_bmp=_static_bmp, target_offs=_static_offs + 2) if _wide_height else functions.renderstring(_msg, 1, large=True, _cls=functions.top)
        return time.monotonic()
    _row_limit = min(_row_capacity, max(1, int(functions.varinit.settings.get('maxdest', 3))))
    rows = [row[:] for row in trainlist[:_row_limit] if isinstance(row, list) and len(row) >= 4]
    _visible_departures = [row for row in rows if len(row) > 4]
    _all_visible_are_night = bool(_visible_departures)
    for _row in _visible_departures:
        if not functions._is_night_bus_line(_row[1]):
            _all_visible_are_night = False
            break
    _night_highlight_mode = functions.night_bus_highlight_mode('1')
    _night_highlight_enabled = _night_highlight_mode == 2 or (_night_highlight_mode == 1 and (not _all_visible_are_night))
    functions.cls(functions.top)
    functions.cls(functions.bottom)
    _show_dlr_clock = int(functions.varinit.settings.get('show_clock_row', 0))
    _dlr_clock = _dlr_clock_string() if _show_dlr_clock else ''
    _dlr_clock_x = max(0, functions.varinit.if_long - _font_width(_dlr_clock, 0)) if _show_dlr_clock else functions.varinit.if_long
    _lower_value_right = max(0, _dlr_clock_x - 2) if _show_dlr_clock else functions.varinit.if_long

    def _draw_row(row, number, bmp, y, font_index):
        _line_mode = int(functions.varinit.settings.get('list_line_display', 0))
        _line_label = str(row[1]).strip() if _line_mode else str(number)
        prefix = _line_label + ' '
        raw_dest = str(row[2]).split('(')[0].split(' via')[0].strip()
        dest = raw_dest
        value = str(row[3])
        value = functions.format_departure_value(value)
        if number != 1:
            value = _dlr_upper(value)
        _row_clock = bool(_show_dlr_clock and number > _row_capacity - 2)
        value_right = _lower_value_right if _row_clock else functions.varinit.if_long
        if number != 1 and (not _row_clock):
            value_right = max(0, value_right - 1)
        actual_value_width = _font_width(value, font_index)
        is_now = value.strip().lower() == functions._now_text().lower()
        if number != 1:
            try:
                _slots = functions.varinit.dlr_lower_value_slots
            except:
                _slots = {}
                functions.varinit.dlr_lower_value_slots = _slots
            _slot_key = str(number)
            _slot = _slots.get(_slot_key, {})
            _clock_key = 1 if _row_clock else 0
            if _slot.get('raw') != raw_dest or _slot.get('clock') != _clock_key:
                _slot = {'raw': raw_dest, 'clock': _clock_key, 'width': actual_value_width}
            elif not is_now:
                _slot['width'] = max(int(_slot.get('width', 0)), actual_value_width)
            reserved_value_width = max(actual_value_width, int(_slot.get('width', actual_value_width)))
            _slot['width'] = reserved_value_width
            _slots[_slot_key] = _slot
            slot_x = max(0, value_right - reserved_value_width)
            value_x = max(0, value_right - actual_value_width)
        else:
            reserved_value_width = actual_value_width
            slot_x = max(0, value_right - actual_value_width)
            value_x = slot_x
        if is_now and number == 1:
            value_x = max(0, value_x - 1)
        left_gap = 3 if number == 1 and is_now else 1
        max_left = max(0, slot_x - left_gap)
        max_dest = max(0, max_left - _font_width(prefix, font_index))
        if number == 1:
            try:
                _cache = functions.varinit.dlr_top_abbrev_cache
            except:
                _cache = {}
                functions.varinit.dlr_top_abbrev_cache = _cache
            if _cache.get('raw') == raw_dest and _cache.get('abbr'):
                dest = _cache['abbr']
            else:
                dest = _dlr_abbreviate_dest(raw_dest, max_dest, font_index)
                if dest != raw_dest:
                    functions.varinit.dlr_top_abbrev_cache = {'raw': raw_dest, 'abbr': dest}
                else:
                    functions.varinit.dlr_top_abbrev_cache = {'raw': raw_dest, 'abbr': ''}
        else:
            try:
                _abbrs = functions.varinit.dlr_lower_abbrev_cache
            except:
                _abbrs = {}
                functions.varinit.dlr_lower_abbrev_cache = _abbrs
            _abbr_key = str(number)
            _cached = _abbrs.get(_abbr_key, {})
            _clock_key = 1 if _row_clock else 0
            if _cached.get('raw') == raw_dest and _cached.get('clock') == _clock_key and _cached.get('abbr'):
                dest = _cached['abbr']
            else:
                dest = _dlr_abbreviate_dest(raw_dest, max_dest, font_index, uppercase=True)
                _abbrs[_abbr_key] = {'raw': raw_dest, 'clock': _clock_key, 'abbr': dest if dest != raw_dest else ''}
            dest = _dlr_upper(dest)
        left = prefix + dest
        while dest and _font_width(left, font_index) > max_left:
            dest = dest[:-1]
            left = prefix + dest
        _night_highlight = _night_highlight_enabled and functions._is_night_bus_line(row[1])
        line_colour = 'red' if _night_highlight else 'white' if int(functions.varinit.settings.get('listcolor', 0)) else 'yellow'
        time_colour = 'red' if _night_highlight else 'white' if int(functions.varinit.settings.get('listcolor_time', 0)) else 'yellow'
        prefix_width = _font_width(prefix, font_index)
        functions.renderstring(prefix, 0, large=font_index == 0, smallfont=font_index != 0, target_bmp=bmp, target_offs=y, start_x=0, sys_msg=line_colour)
        functions.renderstring(dest, 0, large=font_index == 0, smallfont=font_index != 0, target_bmp=bmp, target_offs=y, start_x=prefix_width)
        functions.renderstring(value, 0, large=font_index == 0, smallfont=font_index != 0, target_bmp=bmp, target_offs=y, start_x=value_x, sys_msg=time_colour)
    for i, row in enumerate(rows):
        if i == 0:
            _draw_row(row, 1, _static_bmp, _static_offs + 2, 0)
        else:
            y = 16 + (i - 1) * 8
            if y >= _bottom_y():
                _draw_row(row, i + 1, functions.bottom, y - _bottom_y(), 1)
            else:
                _draw_row(row, i + 1, _static_bmp, _static_offs + y, 1)
    if _show_dlr_clock:
        functions.renderstring(_dlr_clock, 0, large=True, target_bmp=functions.bottom, target_offs=3, start_x=_dlr_clock_x, sys_msg=functions.varinit.settings.get('clock_row_color', 'white'))
    return time.monotonic()

def _reset_state():
    _state['built'] = False
    _state['last_departures'] = None

def _copy_departures(departures):
    if not isinstance(departures, list):
        return departures
    copied = []
    for row in departures:
        copied.append(list(row) if isinstance(row, list) else row)
    return copied

def _enter():
    _state['built'] = False
    _state['last_departures'] = None
    _reset_message_cycle()

def _prepare_data(allow_messages=True):
    functions.nightcheck()
    return functions.get_departure()

def _build(departures):
    if functions._dlr_scroll_content_mode() == 'none':
        _reset_message_cycle()
    _state['last_departures'] = _copy_departures(departures)
    _draw_departures(_copy_departures(_state['last_departures']))
    _state['built'] = True
    return True

def _tick(now):
    if not _state['built']:
        return False
    action = _animation_tick()
    if action == 'rebuild':
        return 'rebuild'
    if action == 'message_cancelled':
        if _state['last_departures'] is not None:
            _draw_departures(_copy_departures(_state['last_departures']))
            return 'refresh'
        return 'rebuild'
    if action == 'message_complete':
        try:
            _update_delay = float(functions.updatedelay)
        except (TypeError, ValueError):
            _update_delay = 20.0
        try:
            _scroll_timer = float(functions.varinit.shared.get('scroll_timer', 0) or 0)
        except (TypeError, ValueError):
            _scroll_timer = 0.0
        if now > _scroll_timer + _update_delay:
            return 'rebuild'
        if _state['last_departures'] is not None:
            _draw_departures(_copy_departures(_state['last_departures']))
            return 'refresh'
        return 'rebuild'
    if action == 'refresh':
        return 'refresh'
    try:
        _update_delay = float(functions.updatedelay)
    except (TypeError, ValueError):
        _update_delay = 20.0
    if not _message_active() and now > float(functions.varinit.shared.get('scroll_timer', 0) or 0) + _update_delay:
        return 'rebuild'
    return True

def _exit():
    _state['built'] = False
    try:
        _reset_message_cycle()
        functions.varinit.tg2.x = 0
        functions.varinit.tg2.y = 16
        functions.varinit.tg3.y = 32
    except Exception:
        pass
    _state['last_departures'] = None
_reset_state()

def on_enter():
    _enter()
    return time.monotonic()

def render():
    _build(_prepare_data(allow_messages=functions.skin_allow_messages))
    varinit.shared['scroll_timer'] = time.monotonic()

def animate_tick():
    return _tick(time.monotonic())

def on_exit():
    _exit()

def refresh_settings():
    pass

def message_active():
    return _message_active()
