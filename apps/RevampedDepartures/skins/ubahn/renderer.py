"""Berlin-style amber U-Bahn departure board. Uses the selected host station and shared departure formatting; Two-row native 12px and three-row compact layouts."""
import time, json
import varinit
import functions
from functions import cls, get_departure

with open("skins/ubahn/ubahn_font.json") as f:
    _LOCAL_FONT = json.load(f)

with open("skins/ubahn/ubahn_compact_font.json") as f:
    _COMPACT_FONT = json.load(f)

_last_render = 0
_blink_destinations = []
_blink_visible = True
_blink_changed = 0
_BLINK_INTERVAL = 1.0

# --- layout constants -----------------------------------------------------
_LINE_X = 1              # line-ID column start
_DEST_GAP = 5
_TAIL_GAP = 2
_ROW_GAP = 1


def _layout():
    # Fixed slots: the selected departure count limits data, not geometry.
    if varinit.if_tall >= 64:
        return [(i * 16, 16, _LOCAL_FONT, _LOCAL_FONT, "legacy")
                for i in range(4)]
    if int(varinit.settings.get("ubahn_layout", 2)) == 3:
        return [(0, 16, _LOCAL_FONT, _COMPACT_FONT, "first"),
                (16, 8, _COMPACT_FONT, _COMPACT_FONT, "native"),
                (24, 8, _COMPACT_FONT, _COMPACT_FONT, "native")]
    return [(0, 16, _LOCAL_FONT, _LOCAL_FONT, "two"),
            (16, 16, _LOCAL_FONT, _LOCAL_FONT, "two")]


def _normalize(text):
    # Some feeds use combining marks or the original German glyph aliases.
    text = str(text)
    for plain, composed in (("a", "ä"), ("o", "ö"), ("u", "ü"),
                            ("A", "Ä"), ("O", "Ö"), ("U", "Ü")):
        text = text.replace(plain + "\u0308", composed)
    for plain, mark, composed in (("a", "\u030a", "å"), ("A", "\u030a", "Å"),
                                  ("e", "\u0301", "é"), ("E", "\u0301", "É"),
                                  ("e", "\u0300", "è"), ("E", "\u0300", "È")):
        text = text.replace(plain + mark, composed)
    return text


def _glyph_key(character, font):
    # Prefer the original ASCII aliases for lowercase German umlauts.
    alias = {"ä": "{", "ö": "|", "ü": "}"}.get(character, character)
    if alias in font:
        return alias
    return character if character in font else "_"


def _width(text, font=None):
    # always the font's native (unscaled) glyph widths - only height is
    # ever stretched (see _draw()), so column count/stroke width never
    # changes and layout math stays simple.
    f = _LOCAL_FONT if font is None else font
    total = 0
    for c in _normalize(text):
        glyph = f[_glyph_key(c, f)]
        total += glyph[0] if isinstance(glyph[1], int) else len(glyph[1])
    return total


def _draw(text, x, y, dst_h=None, font=None, crop=False, symmetric=False):
    # always the host's accent LED tone (palette index 1) - this skin has no
    # per-line colors, matching the real board's single-color LED matrix.
    # dst_h stretches the glyph vertically to that many pixels tall via
    # nearest-neighbor row mapping (duplicates only some source rows, not
    # every one, so non-integer ratios like 1.25x are possible, not just
    # 2x). Width is always drawn at the font's native pixel widths - also
    # stretching columns made some glyph strokes end up a different pixel
    # width than others (e.g. "M"'s two legs), which looked uneven/wrong.
    font = _LOCAL_FONT if font is None else font
    start = 1 if crop else 0
    src_h = 9 if crop else font["fontheight"]
    dst_h = src_h if dst_h is None else dst_h
    pixwidth = x
    for character in _normalize(text):
        glyph = font[_glyph_key(character, font)]
        src_w = glyph[0]
        for col in range(src_w):
            for row in range(dst_h):
                # Center-sampled scaling preserves mirror symmetry for the
                # odd-height first-departure badge (9 -> 11 pixels).
                if symmetric:
                    src_row = min(src_h - 1, ((2 * row + 1) * src_h) // (2 * dst_h))
                else:
                    src_row = min(src_h - 1, (row * src_h) // dst_h)
                bit = 1 if glyph[src_row + start + 1][col] == "1" else 0
                try:
                    if 0 <= pixwidth + col < varinit.if_long and 0 <= y + row < varinit.if_tall:
                        varinit.topbottom[pixwidth + col, y + row] = bit
                except Exception:
                    pass
        pixwidth += src_w
    return pixwidth


def _abbreviate_destination(value, max_width, font):
    value = _normalize(value)
    if _width(value, font) <= max_width:
        return value
    original = value
    for pairs in (varinit.settings.get('dest_abbrev', []),):
        for pair in pairs:
            if isinstance(pair, (list, tuple)) and len(pair) == 2 and pair[0]:
                value = value.replace(pair[0], pair[1])
                if _width(value, font) <= max_width:
                    return value
    value = functions.dicts.station_names_dict.get(value, functions.dicts.station_names_dict.get(original, value))
    for long_name, short_name in functions.dicts.replace_list_destinations:
        if _width(value, font) <= max_width:
            break
        value = value.replace(long_name, short_name)
    return value


def _truncate(text, max_w, font=None):
    text = _normalize(text)
    while text and _width(text, font) > max_w:
        text = text[:-1]
    return text


def _format_countdown(value):
    value = str(value).strip()
    if (varinit.settings.get("ubahn_countdown_style", 0) == 1
            and int(varinit.settings.get("clocktime", 0)) != 1
            and value.isdigit()):
        return "in " + value + " min"
    return functions.format_departure_value(value)


# --- row drawing ------------------------------------------------------------
def _draw_row(row, spec, dest_x):
    y, h, line_font, text_font, mode = spec
    line = str(row[1]).strip().upper()
    dest = str(row[2])
    mins = str(row[3]).strip()
    meta = row[5] if len(row) > 5 and isinstance(row[5], dict) else {}
    raw_delay = _delay_text(meta.get("delay"))
    blink = (int(varinit.settings.get("ubahn_now_behaviour", 0)) == 1
             and int(varinit.settings.get("clocktime", 0)) != 1
             and mins.lower() == functions._now_text().strip().lower())
    tail = "" if blink else _format_countdown(mins)
    if tail and raw_delay and raw_delay[0] in ("+", "-") and raw_delay != "+0":
        tail += raw_delay
    tail_w = _width(tail, text_font)
    tail_x = max(0, varinit.if_long - tail_w - 1)
    max_dest_w = max(0, tail_x - _TAIL_GAP - dest_x)
    dest = _truncate(_abbreviate_destination(dest, max_dest_w, text_font), max_dest_w, text_font)
    line = _truncate(line, max(0, min(dest_x - _DEST_GAP, tail_x - _TAIL_GAP) - _LINE_X), line_font)
    if mode == "legacy":
        # Fixed 16-pixel pitch; extend the old visible rows 2..11
        # by one pixel at each edge, to rows 1..12.
        _draw(line, _LINE_X, y + 1, 12, line_font, crop=True)
        # Native capital ink is rows 1..9. Its center is at row 6
        # here, within half a pixel of the enlarged line's center (6.5).
        text_y = y + 1
    elif mode == "two":
        # 13 visible pixels, inset one pixel from the previous 15px badge.
        _draw(line, _LINE_X, y + 1, 13, line_font, crop=True)
        # Native capital ink occupies rows 1..9; center against badge 1..13.
        text_y = y + 2
    elif mode == "first":
        # Original 9 visible pixels enlarged by one at each edge.
        _draw(line, _LINE_X, y + 2, 11, line_font, crop=True, symmetric=True)
        text_y = y + 4
    else:
        _draw(line, _LINE_X, y, font=line_font)
        text_y = y
    _draw(dest, dest_x, text_y, font=text_font)
    _draw(tail, tail_x, text_y, font=text_font)
    if blink and dest:
        _blink_destinations.append((dest, dest_x, text_y, text_font))


# --- contract ---------------------------------------------------------------
def render():
    global _last_render, _blink_visible, _blink_changed
    _blink_destinations.clear()
    _blink_visible = True
    varinit.tg1.y = varinit.tg2.y = varinit.if_tall
    varinit.tg3.x = varinit.tg3.y = 0
    rows = get_departure(num="1")
    cls(varinit.topbottom)
    status = _status_text(rows)
    functions._update_nightcount(status if status is not None else "departures")
    if status is not None:
        _draw(_truncate(status, varinit.if_long), 0, 0)
    else:
        layout = _layout()
        visible = rows[:min(len(layout), max(1, int(varinit.settings.get("maxdest", len(layout)))))]
        col = max(_width("S41", spec[2]) for spec in layout)
        for row, spec in zip(visible, layout):
            col = max(col, _width(str(row[1]).strip().upper(), spec[2]))
        dest_x = min(col + _DEST_GAP + _LINE_X, varinit.if_long // 3)
        for row, spec in zip(visible, layout):
            if spec[4] == "legacy":
                legacy_x = min(max(_width("S41") + _DEST_GAP,
                                   _width(str(row[1]).strip().upper()) + _DEST_GAP + _LINE_X),
                               varinit.if_long // 3)
                _draw_row(row, spec, legacy_x)
            else:
                _draw_row(row, spec, dest_x)
    _last_render = time.monotonic()
    _blink_changed = _last_render


def animate_tick():
    global _blink_visible, _blink_changed
    now = time.monotonic()
    if now >= _last_render + float(functions.updatedelay):
        return "rebuild"
    if _blink_destinations and now - _blink_changed >= _BLINK_INTERVAL:
        steps = int((now - _blink_changed) / _BLINK_INTERVAL)
        _blink_changed += steps * _BLINK_INTERVAL
        if steps % 2 == 0:
            return False
        _blink_visible = not _blink_visible
        for dest, x, y, font in _blink_destinations:
            if _blink_visible:
                _draw(dest, x, y, font=font)
            else:
                for col in range(x, min(varinit.if_long, x + _width(dest, font))):
                    for row in range(y, min(varinit.if_tall, y + font["fontheight"])):
                        varinit.topbottom[col, row] = 0
        return "refresh"
    return False


def message_active():
    return False


def refresh_settings():
    pass


def on_enter():
    pass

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


def on_exit():
    _blink_destinations.clear()
