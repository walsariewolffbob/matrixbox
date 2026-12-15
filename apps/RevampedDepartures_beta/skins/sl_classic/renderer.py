"""sl_classic presentation; shared data and messages come from functions.py."""
import time
import random
import functions
import varinit
_state = {}

def _custom_scroll_available():
    if not int(functions.varinit.settings.get('custom_scroll_show', 0)):
        return False
    return bool(str(functions.varinit.settings.get('custom_scroll_text', '')).strip())

def _reset_scroll_pacing(reset_baseline=False):
    functions.varinit.shared['classic_scroll_last_step'] = time.monotonic()
    if reset_baseline:
        functions.varinit.shared['classic_scroll_interval'] = 0
    functions.varinit.shared['classic_scroll_setting'] = int(functions.varinit.settings.get('scroll', 0))

def _draw_departures(departures):
    _departure_text = functions.reformat_data(departures)
    if _custom_scroll_available():
        _custom_text = str(functions.varinit.settings.get('custom_scroll_text', '')).strip()
        _position = int(functions.varinit.settings.get('custom_scroll_position', 0))
        _third_gap = max(1, functions.varinit.if_long // 3)
        if _position == 1:
            _custom_end = functions.renderstring(_custom_text, large=True)
            _departure_start = _custom_end + _third_gap
            _ticker_end = functions.renderstring(_departure_text, large=True, start_x=_departure_start)
            print('CUSTOM SCROLL prepended:', _custom_text)
        elif _position == 2:
            _parts = _departure_text.split('         ', 1)
            _first_departure = _parts[0]
            _remaining_departures = _parts[1] if len(_parts) > 1 else ''
            _first_end = functions.renderstring(_first_departure, large=True)
            _custom_start = _first_end + _third_gap
            _custom_end = functions.renderstring(_custom_text, large=True, start_x=_custom_start)
            if _remaining_departures:
                _remaining_start = _custom_end + _third_gap
                _ticker_end = functions.renderstring(_remaining_departures, large=True, start_x=_remaining_start)
            else:
                _ticker_end = _custom_end
            print('CUSTOM SCROLL after first:', _custom_text)
        else:
            _departure_end = functions.renderstring(_departure_text, large=True)
            _custom_start = _departure_end + functions.varinit.if_long
            _ticker_end = functions.renderstring(_custom_text, large=True, start_x=_custom_start)
            print('CUSTOM SCROLL appended:', _custom_text)
        return _ticker_end + functions.varinit.if_long
    return functions.renderstring(_departure_text, large=True)

def _scroll_step(refresh_times):
    now = time.monotonic()
    scroll_setting = int(functions.varinit.settings.get('scroll', 0))
    if int(functions.varinit.shared.get('classic_scroll_setting', scroll_setting)) != scroll_setting:
        _reset_scroll_pacing(reset_baseline=True)
        now = time.monotonic()
    last = float(functions.varinit.shared.get('classic_scroll_last_step', 0) or 0)
    message_active = _custom_scroll_available() or bool(bool(functions.varinit.active_message))
    baseline = float(functions.varinit.shared.get('classic_scroll_interval', 0) or 0)
    if not last:
        functions.varinit.shared['classic_scroll_last_step'] = now
        last = now
    elapsed = max(0, now - last)
    if message_active and baseline > 0:
        if elapsed < baseline:
            return False
        steps = max(1, min(3, int(elapsed / baseline)))
        functions.varinit.tg2.x -= steps
        functions.refresh(refresh_times)
        functions.varinit.shared['classic_scroll_last_step'] = last + steps * baseline
        return True
    functions.varinit.tg2.x -= 1
    _refresh_started = time.monotonic()
    functions.refresh(refresh_times)
    _refresh_finished = time.monotonic()
    measured = max(0.001, _refresh_finished - _refresh_started)
    old = baseline
    if old <= 0:
        functions.varinit.shared['classic_scroll_interval'] = measured
    else:
        functions.varinit.shared['classic_scroll_interval'] = old * 0.85 + measured * 0.15
    functions.varinit.shared['classic_scroll_last_step'] = _refresh_finished
    return True

def _reset_state():
    _state['scroll_position'] = 0
    _state['scroll_width'] = 0
    _state['message_active'] = False
    _state['built'] = False

def _enter():
    _state['scroll_position'] = 0
    _state['scroll_width'] = 0
    _state['message_active'] = False
    _state['built'] = False

def _copy_departures(departures):
    if not isinstance(departures, list):
        return departures
    copied = []
    for row in departures:
        copied.append(list(row) if isinstance(row, list) else row)
    return copied

def _build(departures):
    data = _copy_departures(departures)
    _message_frame = bool(bool(functions.varinit.active_message))
    if not _message_frame:
        functions.cls(functions.top)
    functions.cls(functions.bottom)
    setattr(varinit, 'currentfont', 0)
    functions.varinit.tg1.y = 0
    functions.varinit.tg2.y = 16
    functions.varinit.tg3.y = 32
    functions.varinit.tg1.x = 0
    functions.varinit.tg3.x = 0
    functions.varinit.tg2.x = functions.varinit.if_long
    _state['scroll_width'] = _draw_departures(data)
    _state['scroll_position'] = functions.varinit.if_long
    _state['message_active'] = bool(bool(functions.varinit.active_message))
    _state['built'] = True
    _reset_scroll_pacing()
    return {'scroll_width': _state['scroll_width'], 'scroll_position': _state['scroll_position']}

def _after_build():
    setattr(varinit, 'scrollsum', _state['scroll_width'])
    functions.varinit.shared['scroll_timer'] = time.monotonic() + random.randint(0, 10)
    return True

def _tick(now):
    if not _state['built']:
        return False
    refresh_times = functions.classic_refresh_times
    _scroll_step(refresh_times)
    _state['scroll_position'] = functions.varinit.tg2.x
    if functions.varinit.tg2.x < -_state['scroll_width']:
        if bool(bool(functions.varinit.active_message)):
            return 'rebuild'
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
        functions.varinit.tg2.x = functions.varinit.if_long
        _state['scroll_position'] = functions.varinit.if_long
        _reset_scroll_pacing()
        return True
    if not _custom_scroll_available() and (not bool(bool(functions.varinit.active_message))) and (now > float(functions.varinit.shared.get('scroll_timer', 0) or 0) + float(functions.updatedelay)) and (functions.varinit.shared['loop_counter'] >= 0):
        return 'rebuild'
    return True

def _exit():
    _state['built'] = False
    _state['scroll_position'] = 0
    _state['scroll_width'] = 0
    _state['message_active'] = False
_reset_state()

def on_enter():
    _enter()
    return time.monotonic()

def render():
    _build(functions.prepare_scroll_data(allow_messages=functions.skin_allow_messages))
    _after_build()

def animate_tick():
    return _tick(time.monotonic())

def on_exit():
    _exit()

def refresh_settings():
    pass

def message_active():
    return bool(varinit.active_message)


def fetch_idle():
    # Animation-only: never call _tick(), which may request a rebuild.
    if not _state['built']:
        return
    if functions.varinit.tg2.x < -_state['scroll_width']:
        functions.varinit.tg2.x = functions.varinit.if_long
        _reset_scroll_pacing()
    _scroll_step(functions.classic_refresh_times)
    _state['scroll_position'] = functions.varinit.tg2.x
