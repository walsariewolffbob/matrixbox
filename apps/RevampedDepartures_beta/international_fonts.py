"""Optional international List fonts. Remote replies are parsed as data, never executed."""
import time

_CYRILLIC_URL = "https://raw.githubusercontent.com/MatrixBOX-dev/matrixbox-fonts/main/font_cyrillic.py"
_JAPANESE_URL = "http://data.t-skylt.se:8100/glyphs"
_CYRILLIC_CACHE = "/fonts/revamped_cyrillic.txt"
_MAX_REPLY = 32768
_cyrillic = False
_attempt = {}
_last_ja = None
_last_bg = None
_MAX_TRACKED = 256
_MAX_JAPANESE = 256
_ja_added = 0


def _valid(glyph, height):
    if not isinstance(glyph, (list, tuple)) or not 2 <= len(glyph) <= height + 2: return False
    w = glyph[0]
    if type(w) is not int or not 1 <= w <= 24: return False
    return all(type(row) is int and 0 <= row < (1 << w) for row in glyph[1:])


def _merge(font, chars, src, japanese=False):
    global _ja_added
    height = font["fontheight"]
    for ch in chars:
        if japanese and _ja_added >= _MAX_JAPANESE: break
        glyph = src.get(ch)
        if ch not in font and _valid(glyph, height):
            rows = list(glyph[1:height+1])
            font[ch] = [glyph[0]] + rows + [0] * (height-len(rows))
            if japanese: _ja_added += 1


def _is_japanese(ch):
    cp = ord(ch)
    return 0x3000 <= cp <= 0x30ff or 0x3400 <= cp <= 0x9fff or 0xff00 <= cp <= 0xffef or cp == 0xb7


def _parse_japanese(text, chars, size):
    if len(text) > _MAX_REPLY: raise ValueError("Oversized glyph reply")
    if int(text.split('"fontheight":')[1].split(',')[0]) != size: raise ValueError("Wrong glyph height")
    got = {}
    for line in text.split("\n"):
        line = line.strip()
        if not line.startswith("'\\u"): continue
        try:
            ch = chr(int(line[3:line.index("'", 3)], 16))
            if ch not in chars: continue
            glyph = [int(v) for v in line[line.index("[")+1:line.rindex("]")].split(",")]
            if len(glyph) == size+1 and _valid(glyph, size): got[ch] = glyph
        except (ValueError, IndexError): continue
    return got


def _parse_cyrillic(text, heights):
    # Upstream format: three named dictionaries, one quoted letter and decimal bitmap per line.
    # Reject unexpected constructs, not just ignore them. No exec/eval/import of the reply.
    if len(text) > _MAX_REPLY: raise ValueError("Oversized Cyrillic font")
    maps = {name: {} for name in ("large", "small", "mini")}
    active = None
    seen = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        if active is None:
            if line not in ("large = {", "small = {", "mini = {"): raise ValueError("Invalid font section")
            active = line.split(" ")[0]
            if active in seen: raise ValueError("Duplicate font section")
            seen.append(active)
            continue
        if line == "}":
            active = None
            continue
        if not line.startswith("'") or len(line) < 8 or line[2] != "'": raise ValueError("Invalid glyph key")
        ch = line[1]
        if not 0x400 <= ord(ch) <= 0x52f: raise ValueError("Invalid Cyrillic character")
        body = line[3:].strip()
        if not body.startswith(":") or not body.endswith("],"): raise ValueError("Invalid glyph entry")
        body = body[1:].strip()
        if not body.startswith("["): raise ValueError("Invalid glyph list")
        parts = body[1:-2].split(",")
        if any(not v.strip().isdigit() for v in parts): raise ValueError("Non-numeric glyph")
        glyph = [int(v.strip()) for v in parts]
        # The official mini glyphs include a sixth row; the board's mini font uses five.
        height = heights[active]
        if not _valid(glyph, height): raise ValueError("Invalid glyph dimensions")
        if ch in maps[active] or len(maps[active]) >= 128: raise ValueError("Invalid glyph count")
        maps[active][ch] = glyph
    if active is not None or len(seen) != 3 or any(len(maps[n]) < 50 for n in maps): raise ValueError("Incomplete Cyrillic font")
    return maps


def _read_remote(url):
    from __main__ import requests
    response = requests.get(url, timeout=5)
    try:
        if response.status_code != 200: raise OSError("HTTP " + str(response.status_code))
        chunks = []
        total = 0
        for chunk in response.iter_content(chunk_size=512):
            total += len(chunk)
            if total > _MAX_REPLY: raise ValueError("Oversized font reply")
            chunks.append(chunk)
        return b"".join(chunks).decode("utf-8")
    finally:
        response.close()


def _load_cyrillic(fonts):
    names = ("large", "small", "mini")
    heights = {name: font["fontheight"] for name, font in zip(names, fonts)}
    maps = None
    # Reuse the official shared file when present, as data, not Python code.
    for path in ("/fonts/font_cyrillic.py", _CYRILLIC_CACHE):
        try:
            with open(path, "rb") as f: raw = f.read(_MAX_REPLY+1)
            if len(raw) > _MAX_REPLY: raise ValueError("Oversized Cyrillic font")
            text = raw.decode("utf-8")
            maps = _parse_cyrillic(text, heights)
            break
        except (OSError, ValueError): pass
    if maps is None:
        text = _read_remote(_CYRILLIC_URL)
        maps = _parse_cyrillic(text, heights)
        try:
            import os
            try: os.stat("/fonts")
            except OSError: os.mkdir("/fonts")
            # Persist only validated text with a non-executable extension.
            with open(_CYRILLIC_CACHE, "wb") as f: f.write(text.encode("utf-8"))
        except Exception as exc: print("Cyrillic font cache not saved:", exc)
    for name, font in zip(names, fonts): _merge(font, maps[name], maps[name])


def prepare(country, text, fonts):
    global _cyrillic, _last_ja, _last_bg
    now = time.monotonic()
    if country == "bg" and not _cyrillic:
        if _last_bg is not None and now - _last_bg < 600: return
        _last_bg = now
        try:
            _load_cyrillic(fonts)
            _cyrillic = True
        except Exception as exc: print("Cyrillic font unavailable:", exc)
    if country != "jp" or _ja_added >= _MAX_JAPANESE: return
    if _last_ja is not None and now - _last_ja < 20: return
    for font, size in zip(fonts[:2], (12, 8)):
        chars = []
        for ch in text:
            if ch in font or ch in chars or not _is_japanese(ch): continue
            when = _attempt.get((ch, size))
            if when is not None and now - when < 600: continue
            chars.append(ch)
            if len(chars) >= 32: break
        if not chars: continue
        _last_ja = now
        if len(_attempt) + len(chars) > _MAX_TRACKED: _attempt.clear()
        for ch in chars: _attempt[(ch, size)] = now
        try:
            query = "".join("%%%02X" % b for ch in chars for b in ch.encode("utf-8"))
            got = _parse_japanese(_read_remote(_JAPANESE_URL + "?chars=" + query + "&size=%d" % size), chars, size)
            _merge(font, chars, got, japanese=True)
        except Exception as exc: print("Japanese glyphs unavailable:", exc)
        # At most one extra request per refresh, per board.
        break
