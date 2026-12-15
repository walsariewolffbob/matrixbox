import microcontroller
try:
    import load_settings
    load_settings.log_error('RevampedDepartures: safety reset')
except Exception:
    pass
microcontroller.reset()
