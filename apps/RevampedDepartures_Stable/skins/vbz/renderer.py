"""Zurich-style departure board with native 12px font and optional RGB line badges. Uses the selected host station. Line colors and delays are optional shared departure metadata."""
import time, json
import displayio
import varinit
import functions
import dicts
from functions import cls, get_departure

with open("skins/vbz/vbz_font.json") as f:
    _LOCAL_FONT = json.load(f)

_last_render = 0

_BADGE_X = 1   # badge TileGrid's own x offset
_BADGE_W = 23  # 21px for a 3-digit ID, plus a 1px margin on both sides.
               # with this font (all digits except "1" are 7px wide) - 20px left zero/negative
               # room for the intended 1px right margin, making wide IDs look flush/overflowing
               # while short ones (e.g. "S2") had visibly more space; 22px fits the real worst case
_BADGE_H = 11  # line IDs are digits/letters, whose glyphs all end at row 9 (yOffset=1,
               # height=9 in the source font); the reference VBZ display's own box extends
               # 1px past that floor (row 10), so this matches rather than cropping flush to it
_BADGE_GAP = 2  # vertical px between one row's badge/destination text and the next row's
_ROW_PITCH = _BADGE_H + _BADGE_GAP  # 13: gives a 2px gap between color boxes (was 3px at 14)
_DEST_GAP = 4  # px between the badge's right edge and the destination text

_badges = []  # one dedicated TileGrid per row slot, created lazily (needs if_tall)


def _max_rows():
    # Rows only need a gap *between* them, not a trailing one after the last
    # row, so "+ _BADGE_GAP" before the floor division (rather than a plain
    # if_tall // _ROW_PITCH) correctly counts a row that fits using the space
    # that would otherwise be reserved for a gap past the final row - e.g. a
    # 64px-tall panel fits 5 rows (5*11 + 4*2 = 63px) this way, not 4.
    return max(1, (varinit.if_tall + _BADGE_GAP) // _ROW_PITCH)


def _ensure_badges():
    if _badges:
        return
    for i in range(_max_rows()):
        palette = displayio.Palette(2)
        palette[0] = (40, 40, 40)
        palette[1] = (255, 255, 255)
        bmp = displayio.Bitmap(_BADGE_W, _BADGE_H, 2)
        tg = displayio.TileGrid(bmp, pixel_shader=palette, x=_BADGE_X, y=i * _ROW_PITCH)
        tg.hidden = True
        varinit.group.append(tg)
        _badges.append(tg)


def _hex_to_rgb(h):
    h = str(h).strip().lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    if len(h) != 6: return None
    try: return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception: return None


def _luminance(rgb):
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _host_white():
    # match the dimmed "white" used by the departures/minutes font (varinit.palette[2]),
    # not a maxed-out (255,255,255), so badge text brightness matches the rest of the display
    try:
        v = varinit.palette[2]
        if isinstance(v, (tuple, list)): return tuple(v)
        return ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)
    except Exception:
        return (25, 25, 25)


def _accent_rgb():
    # the same global LED tone (amber/yellow/white, per settings["color"]) that
    # list/scroll/DSA/TfL DLR draw their text in by default - read live so a
    # brightness/color-theme change takes effect on this skin's next redraw too
    try:
        v = varinit.palette[1]
        if isinstance(v, (tuple, list)): return tuple(v)
        return ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)
    except Exception:
        return (90, 45, 0)
_FLOOR = 15   # min output for non-zero channels
_CEIL  = 90   # max output (what a full 255 becomes)


def _finish_color(bg, fg):
    bg = bg or (25, 25, 25)
    orig = bg
    r, g, b = orig
    is_red = r > 140 and g < 100 and b < 100

    span = _CEIL - _FLOOR

    def _dim_channel(c):
        if c == 0:
            return 0
        return _FLOOR + int((c / 255.0) * span)

    bg = (_dim_channel(bg[0]), _dim_channel(bg[1]), _dim_channel(bg[2]))

    if is_red:
        fg = (0, 0, 0)
    else:
        fg = fg or (255, 255, 255)
        if fg == (255, 255, 255):
            fg = _host_white()
        else:
            fg = (_dim_channel(fg[0]), _dim_channel(fg[1]), _dim_channel(fg[2]))
    return bg, fg

def _parse_color(raw):
    # search.ch format: "bgHex~fgHex~flag" (flag seen but unused here)
    parts = str(raw).split("~")
    bg = _hex_to_rgb(parts[0]) if len(parts) > 0 else None
    fg = _hex_to_rgb(parts[1]) if len(parts) > 1 else None
    if bg is None:
        # Missing/invalid line color: black badge with host-brightness white text.
        return (0, 0, 0), _host_white()
    return _finish_color(bg, fg)


WHITE = 'white'

BLACK = 'black'

BLUE = 36048

GREEN = 46170

RED = 14884643

PINK = 15753120

REPLACEMENT_ORANGE = 16686160

GREY = 8357501

TEAL = 44453

NOCKEBY_BLUE = 7376808

TVARBANA_ORANGE = 14909215

LIDINGO_BROWN = 11692340

ROSLAGSBANAN_PURPLE = 10770602

def _boxed(background, foreground=WHITE, cut_corners=False, shape='box'):
    return {'box': True, 'background': background, 'foreground': foreground, 'cut_corners': bool(cut_corners), 'shape': str(shape or 'box')}

def _plain(foreground=WHITE):
    return {'box': False, 'background': BLACK, 'foreground': foreground, 'cut_corners': False}

def resolve_line_badge(line_id, metadata=None, is_night_bus=False):
    """Return SL Modern badge styling for one departure.

    metadata is the generic line metadata preserved by DepartureBox:
    transport_mode, group_of_lines and designation.
    """
    metadata = metadata if isinstance(metadata, dict) else {}
    mode = str(metadata.get('transport_mode', '') or '').strip().upper()
    category = metadata.get('category', 'unknown')
    if mode == 'BUS' and is_night_bus:
        return _boxed(BLACK, RED)
    if category == 'metro_blue':
        return _boxed(BLUE)
    if category == 'metro_green':
        return _boxed(GREEN)
    if category == 'metro_red':
        return _boxed(RED)
    if category == 'commuter_train':
        return _boxed(PINK)
    if category == 'replacement_bus':
        return _boxed(REPLACEMENT_ORANGE, BLACK)
    if category == 'commuter_boat':
        return _boxed(BLUE)
    if category == 'archipelago_boat':
        return _boxed(BLUE, shape='flag')
    if category == 'local_bus':
        return _boxed(RED, BLACK)
    if category == 'roslagsbanan':
        return _boxed(ROSLAGSBANAN_PURPLE, cut_corners=True)
    if category == 'saltsjobanan':
        return _boxed(TEAL, cut_corners=True)
    if category == 'nockebybanan':
        return _boxed(NOCKEBY_BLUE, cut_corners=True)
    if category == 'tvarbanan':
        return _boxed(TVARBANA_ORANGE, cut_corners=True)
    if category == 'sparvag_city':
        return _boxed(GREY, cut_corners=True)
    if category == 'lidingobanan':
        return _boxed(LIDINGO_BROWN, cut_corners=True)
    if category == 'blue_bus':
        return _plain(BLUE)
    if category == 'bus':
        return _plain(WHITE)
    return _boxed(WHITE, BLACK)

def _sl_rgb(value):
    if value == WHITE:
        return _host_white()
    if value == BLACK:
        return (0, 0, 0)
    rgb = ((value >> 16) & 255, (value >> 8) & 255, value & 255)
    return tuple(0 if c == 0 else _FLOOR + int(c * (_CEIL - _FLOOR) / 255) for c in rgb)


def _sl_colors(row):
    style = resolve_line_badge(row[1], functions.get_line_metadata(row),
                               functions._is_night_bus_line(row[1]))
    return _sl_rgb(style['background']), _sl_rgb(style['foreground'])


def _width(text, font_index):
    f = _LOCAL_FONT
    total = 0
    for c in str(text):
        if c not in f: c = "_"
        total += f[c][0] if isinstance(f[c][1], int) else len(f[c][1])
    return total


def _abbreviate_destination(destination, max_width):
    """Use the shared DLR abbreviation sources before pixel truncation."""
    original = str(destination)
    candidate = original
    if _width(candidate, 0) <= max_width:
        return candidate

    for pairs in (varinit.settings.get("dest_abbrev", []),
                  dicts.replace_list_destinations):
        for pair in pairs:
            try:
                long_name, short_name = pair
            except (TypeError, ValueError):
                continue
            if long_name and long_name in candidate:
                candidate = candidate.replace(long_name, short_name)
                if _width(candidate, 0) <= max_width:
                    return candidate

    mapped = varinit.station_names_dict.get(original)
    if mapped:
        candidate = str(mapped)
    return candidate


def _draw(text, x, y, color_index=2, bitmap=None):
    # renderstring()'s sys_msg color override only applies to the host's own
    # int-row-bitmask fonts, not string-row fonts like this one, so sys_msg="white"
    # would silently be ignored here and fall through to the shared topbottom
    # palette's index 1 (the user's global accent color theme) instead. Draw
    # directly, writing "on" pixels to the requested topbottom palette index:
    # 2 (the app's fixed dimmed white) in color mode, to match the per-line
    # badge colors; 1 (the user's chosen accent LED tone) in regular mode, to
    # match list/scroll/DSA/TfL DLR's own default text color.
    bitmap = varinit.topbottom if bitmap is None else bitmap
    max_x = min(bitmap.width, varinit.if_long) if bitmap is varinit.topbottom else bitmap.width
    max_y = min(bitmap.height, varinit.if_tall) if bitmap is varinit.topbottom else bitmap.height
    font = _LOCAL_FONT
    fontheight = font["fontheight"]
    pixwidth = x
    for character in str(text):
        if character not in font: character = "_"
        glyph = font[character]
        for col in range(glyph[0]):
            for row in range(fontheight):
                bit = glyph[row + 1][col]
                try:
                    if 0 <= pixwidth + col < max_x and 0 <= row + y < max_y:
                        bitmap[pixwidth + col, row + y] = color_index if bit == "1" else 0
                except Exception: pass
        pixwidth += glyph[0]
    return pixwidth


def _draw_row(i, row, y):
    line = str(row[1])
    dest = str(row[2])
    mins = str(row[3])
    raw_color = row[5].get("color", "") if len(row) > 5 and isinstance(row[5], dict) else ""
    meta = row[5] if len(row) > 5 and isinstance(row[5], dict) else {}
    raw_delay = _delay_text(meta.get("delay"))

    station = varinit.settings["stations"]["1"]
    is_sl = str(station.get("operator", "")).lower() == "sl"
    color_mode = ((is_sl or str(station.get("country", "")).lower() == "ch")
                  and int(varinit.settings.get("vbz_color", 1)))
    if color_mode:
        bg, fg = _sl_colors(row) if is_sl else _parse_color(raw_color)
        text_color_index = 2  # host dimmed white - matches the per-line badge colors
    else:
        # regular mode: no color badges - a black badge background blends into
        # the shared black canvas, and the line number (like dest/time below)
        # uses the host's own accent LED tone instead of a per-line color.
        bg, fg = (0, 0, 0), _accent_rgb()
        text_color_index = 1  # host accent LED tone, matching list/scroll/DSA/TfL DLR's default

    tg = _badges[i]
    tg.pixel_shader[0] = bg
    tg.pixel_shader[1] = fg
    tg.bitmap.fill(0)
    line_w = _width(line, 0)
    while line and line_w > _BADGE_W - 2:
        line = line[:-1]
        line_w = _width(line, 0)
    _draw(line, max(1, _BADGE_W - line_w - 1), 0, 1, tg.bitmap)
    tg.hidden = False
    # the badge bitmap is filled edge-to-edge with the background color
    # regardless of how wide the line number text actually is, so destination
    # text must start past the badge's real right edge (its own x offset + width), not just past the text.
    dest_x = _BADGE_X + _BADGE_W + _DEST_GAP

    tail = functions.format_departure_value(mins)
    # only append genuine realtime delays ("+2", "-1"); ignore "+0"/null/"X" (no data)
    if tail and raw_delay and _width(tail + raw_delay, 0) <= varinit.if_long - dest_x - 8:
        tail += raw_delay
    tail_w = _width(tail, 0)
    tail_x = max(0, varinit.if_long - tail_w - 1)

    max_dest_w = max(0, tail_x - dest_x)
    dest = _abbreviate_destination(dest, max_dest_w)
    while dest and _width(dest, 0) > max_dest_w:
        dest = dest[:-1]

    _draw(dest, dest_x, y, text_color_index)
    _draw(tail, tail_x, y, text_color_index)

def render():
    global _last_render
    varinit.tg1.y = varinit.tg2.y = varinit.if_tall
    varinit.tg3.x = varinit.tg3.y = 0
    rows = get_departure(num="1")
    cls(varinit.topbottom)
    _ensure_badges()
    for tg in _badges: tg.hidden = True
    status = _status_text(rows)
    functions._update_nightcount(status if status is not None else "departures")
    if status is not None:
        _draw(_fit_status(status), 0, 0)
    else:
        for i, row in enumerate(rows[:_max_rows()]):
            _draw_row(i, row, i * _ROW_PITCH)
    _last_render = time.monotonic()


def animate_tick():
    if time.monotonic() >= _last_render + float(functions.updatedelay):
        return "rebuild"
    return False


def message_active():
    return False


def refresh_settings():
    pass


def on_enter():
    pass


def on_exit():
    for tg in _badges:
        tg.hidden = True
    _badges.clear()


def _delay_text(value):
    try:
        n = int(value)
        return ("+" if n > 0 else "") + str(n) if n else ""
    except (ValueError, TypeError):
        return ""


def _status_text(rows):
    if isinstance(rows, str):
        return rows
    if not rows:
        return functions.dicts.language[varinit.settings["language"]]["display"]["no_more_departures"]
    if str(rows[0][0]) == "1":
        return str(rows[0][1])
    return None


def _fit_status(text):
    while text and _width(text, 0) > varinit.if_long:
        text = text[:-1]
    return text
