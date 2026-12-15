"""Westfrankenbahn-style DSA departure board. Uses only host departures and host time formatting, with optional platform and delay fields. Long destinations scroll in a bounded viewport."""
import json
import time

import varinit
import functions
from functions import cls, get_departure


_LOCAL_FONTS = []
for filename in ('custom_font.json', 'font_large.json', 'font_small.json'):
    with open('skins/dsa/' + filename) as source:
        _LOCAL_FONTS.append(json.load(source))
_LINE_FONT, _LARGE_FONT, _SMALL_FONT = 0, 1, 2
_last_render = 0
_state = {'status': '', 'offset': 0, 'last_tick': 0.0, 'active': False,
          'rows': [], 'scroll': {}, 'scroll_widths': {}, 'last_scroll_tick': 0.0,
          'last_rows_key': None}


def _font(index):
    return _LOCAL_FONTS[index]


def _width(value, index):
    f = _font(index)
    result = 0
    for char in str(value):
        glyph = f.get(char, f.get('_'))
        if glyph is None:
            continue
        try:
            result += int(glyph[0])
        except (TypeError, ValueError, IndexError):
            pass
    return result


def _fit(value, font_index, max_width):
    value = str(value or '')
    if max_width <= 0:
        return ''
    if _width(value, font_index) <= max_width:
        return value
    # Prefer a visible ellipsis when the font supports it.
    suffix = '.' if '.' in _font(font_index) else ''
    while value and _width(value + suffix, font_index) > max_width:
        value = value[:-1]
    return value + suffix if value else ''


def _draw(value, x, y, font_index, left=0, right=None):
    f = _font(font_index)
    right = varinit.if_long if right is None else min(right, varinit.if_long)
    for char in str(value):
        g = f.get(char, f.get('_'))
        for col in range(g[0]):
            xx = x + col
            if left <= xx < right:
                for yy in range(f['fontheight']):
                    if 0 <= y + yy < varinit.if_tall:
                        varinit.topbottom[xx,y+yy] = int(g[yy+1][col])
        x += g[0]
    return x


def _now_text():
    # Use the same host clock as the departure parser, without any extra request.
    try:
        t = time.localtime(int(varinit.currenttime))
        return '%02d:%02d' % (t[3], t[4])
    except (ValueError, TypeError, OverflowError):
        host = str(getattr(varinit, '_currenttime', '') or '')
        return host[:5] if len(host) >= 5 and host[2] == ':' else '--:--'


def _departure_time(value):
    return functions.format_departure_value(str(value or '').strip())


def _abbreviate_destination(value, max_width, font_index):
    value = str(value)
    if _width(value, font_index) <= max_width:
        return value
    original = value
    for pairs in (varinit.settings.get('dest_abbrev', []),):
        for pair in pairs:
            if isinstance(pair, (list, tuple)) and len(pair) == 2 and pair[0]:
                value = value.replace(pair[0], pair[1])
                if _width(value, font_index) <= max_width:
                    return value
    value = functions.dicts.station_names_dict.get(value, functions.dicts.station_names_dict.get(original, value))
    for long_name, short_name in functions.dicts.replace_list_destinations:
        if _width(value, font_index) <= max_width:
            break
        value = value.replace(long_name, short_name)
    return value


def _draw_clipped_destination(value, x, y, font_index, limit, key):
    box_w = max(0, limit-x)
    if not box_w:
        return
    if not functions.destination_scroll_enabled():
        _state["scroll"].pop(key, None)
        value = _abbreviate_destination(value, box_w, font_index)
        _draw(_fit(value, font_index, box_w), x, y, font_index, x, limit)
        return
    text_w = _width(value, font_index)
    if text_w > box_w:
        _state['scroll_widths'][key] = (text_w, box_w)
        offset = _state['scroll'].get(key, 0)
        gap = max(8, min(16, box_w//3))
        if offset > text_w + gap:
            offset -= text_w + gap + box_w
    else:
        offset = 0
    _draw(value, x-offset, y, font_index, x, limit)


def _status(message):
    _state['status'] = str(message or '')
    _state['offset'] = 0
    _state['active'] = bool(message)
    _state['last_tick'] = time.monotonic()


def _clock_y():
    return varinit.if_tall - 8


def _draw_footer():
    y = _clock_y()
    clock = _now_text()
    prefix = '\u00b0' if '\u00b0' in _font(_SMALL_FONT) else ''
    clock = prefix + clock
    width = _width(clock, _SMALL_FONT)
    x = max(0, varinit.if_long - width - 1)
    if _state['status']:
        # Show host errors but leave the clock unobstructed.
        available = max(0, x - 2)
        message = _state['status']
        if _width(message, _SMALL_FONT) > available:
            # Basic wraparound ticker, advanced one pixel per animation tick.
            message = message[_state['offset']:] + '   ' + message[:_state['offset']]
        _draw(_fit(message, _SMALL_FONT, available), 0, y, _SMALL_FONT)
    _draw(clock, x, y, _SMALL_FONT)


def _optional_meta(row):
    """Only read explicitly named optional data; never confuse direction with platform."""
    meta = row[-1] if len(row) > 5 and isinstance(row[-1], dict) else {}
    platform = str(meta.get('platform') or '')
    delay = meta.get('delay')
    if delay is None:
        delay_text = ''
    else:
        try:
            number = int(delay)
            delay_text = ('+' if number >= 0 else '') + str(number) if number else ''
        except (TypeError, ValueError):
            delay_text = ''
    return platform, delay_text


def _draw_row(row, index, pitch):
    y = index * pitch
    try:
        layout = int(varinit.settings.get('dsa_layout', 1))
    except (TypeError, ValueError):
        layout = 1
    line = str(row[1] or '').upper()
    try:
        maximum = int(varinit.settings.get('line_length', 8))
        if maximum > 0:
            line = line[:maximum]
    except (ValueError, TypeError):
        pass
    destination = str(row[2] or '')
    departure = _departure_time(row[3])
    platform, delay = _optional_meta(row)
    time_w = _width(departure, _LARGE_FONT)
    platform = _fit(platform, _LARGE_FONT, max(0, varinit.if_long - time_w - 16))
    right_w = _width(platform, _LARGE_FONT)
    right_x = max(0, varinit.if_long - right_w)
    if delay and time_w + 1 + _width(delay, _SMALL_FONT) + 10 >= right_x:
        delay = '' 
    if layout == 1:
        # Never shorten HH:MM. Reserve the full measured width, then keep
        # separate destination/line columns to its right.
        _draw(departure, 0, y, _LARGE_FONT)
        delay_x = time_w + 1
        if delay:
            _draw(delay, delay_x, y + 2, _SMALL_FONT)
        line_x = max(42, time_w + 2 + (_width(delay, _SMALL_FONT) + 1 if delay else 0))
        line = _fit(line, _LINE_FONT, max(0, right_x - line_x - 8))
        _draw(line, line_x, y + 3, _LINE_FONT)
        dest_x = line_x + _width(line, _LINE_FONT) + (2 if line else 0)
        _draw_clipped_destination(destination, dest_x, y, _LARGE_FONT,
                                  right_x - (2 if platform else 1), index)
    else:
        _draw(departure, 0, y, _LARGE_FONT)
        dest_x = time_w + 2
        if delay:
            _draw(delay, dest_x, y + 2, _SMALL_FONT)
            dest_x += _width(delay, _SMALL_FONT) + 2
        _draw_clipped_destination(destination, dest_x, y + 2, _SMALL_FONT,
                                  right_x - (2 if platform else 1), index)
    if platform and right_w <= varinit.if_long:
        _draw(platform, right_x, y, _LARGE_FONT)


def _draw_frame():
    varinit.tg1.y = varinit.if_tall
    varinit.tg2.y = varinit.if_tall
    varinit.tg3.x = 0
    varinit.tg3.y = 0
    cls(varinit.topbottom)
    _state['scroll_widths'] = {}
    pitch = 12 if varinit.if_tall <= 32 else 14
    max_rows = 2 if varinit.if_tall <= 32 else min(4, max(1, (_clock_y() - _font(_LARGE_FONT)["fontheight"]) // pitch + 1))
    for index, row in enumerate(_state['rows'][:max_rows]):
        if isinstance(row, (list, tuple)) and len(row) >= 4 and str(row[0]) != '1':
            _draw_row(row, index, pitch)
    _draw_footer()


def render():
    global _last_render
    rows = get_departure(num='1')
    if isinstance(rows, str):
        _status(rows)
        rows = []
    elif not rows:
        _status(functions.dicts.language[varinit.settings['language']]['display']['no_more_departures'])
        rows = []
    elif str(rows[0][0]) == '1':
        _status(str(rows[0][1]))
        rows = []
    else:
        _status('')
    functions._update_nightcount(_state['status'] or 'departures')
    key = tuple((str(r[1]), str(r[2])) for r in rows)
    if key != _state['last_rows_key']:
        _state['scroll'] = {}
        _state['last_rows_key'] = key
    _state['rows'] = rows
    _draw_frame()
    _last_render = time.monotonic()


def animate_tick():
    now = time.monotonic()
    if now >= _last_render + float(functions.updatedelay):
        return "rebuild"
    active = (bool(functions.destination_scroll_enabled()) and bool(_state['scroll_widths'])) or bool(_state['status'])
    if not active:
        return False
    if now - _state['last_scroll_tick'] < 0.12:
        return False
    _state['last_scroll_tick'] = now
    for key, widths in _state['scroll_widths'].items():
        text_w, box_w = widths
        gap = max(8, min(16, box_w // 3))
        _state['scroll'][key] = (_state['scroll'].get(key, 0) + 1) % (text_w + box_w + gap)
    if _state['status']:
        _state['offset'] = (_state['offset'] + 1) % max(1, len(_state['status']))
    _draw_frame()  # cached rows: never triggers another API request
    return "refresh"


def message_active():
    return bool(_state['status']) or bool(_state['scroll_widths'])


def refresh_settings():
    pass


def on_enter():
    pass


def on_exit():
    _status('')
    _state['rows'] = []
    _state['scroll'] = {}
    _state['scroll_widths'] = {}
