_css = """
body{font-size:14px;line-height:1.5}
.form-row{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end}
.col{flex:1;min-width:110px}
:where(.page) label,:where(.page) .control-label{display:block;font-size:.67rem;color:var(--muted);text-transform:uppercase;letter-spacing:.9px;margin:0 0 5px;font-weight:600}
.page input[type=text],.page select,.page .form-control{width:100%;height:38px;padding:0 12px;background-color:var(--surface2);border:1.5px solid var(--border);border-radius:var(--r);color:var(--text);font-size:.85rem;outline:none;transition:border-color .15s,box-shadow .15s;-webkit-appearance:none}
input[type=text]:focus,select:focus,.form-control:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(255,138,31,.15)}
.page input:disabled,.page select:disabled{opacity:.35}
button:disabled,.btn:disabled{opacity:.3;cursor:not-allowed;transform:none;box-shadow:none}
.btn-outline-secondary{background:transparent;border:1px solid var(--border);color:var(--muted);box-shadow:none}
.btn-outline-secondary:hover{border-color:var(--accent);color:var(--text);background:var(--surface3)}
.dropdown{position:relative;display:inline-block}
.dropbtn{height:38px;min-width:120px;background:var(--surface2);border:1.5px solid var(--border);color:var(--text);padding:0 12px;border-radius:var(--r);cursor:pointer;font-size:.85rem;transition:border-color .15s;display:inline-flex;align-items:center;gap:4px}
.dropbtn:hover{border-color:var(--accent)}
.dropdown-content{display:none;position:absolute;left:0;top:calc(100% + 4px);background:var(--surface2);border:1px solid var(--border);border-radius:var(--r);z-index:10;box-shadow:var(--shadow);padding:10px;min-width:170px}
.dropdown.open .dropdown-content{display:block}
.dd-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.dd-grid img{cursor:pointer;border-radius:5px;border:2px solid transparent;transition:border-color .15s;display:block}
.dd-grid img:hover,.dd-grid img.dd-sel{border-color:var(--accent)}
.dd-ops{margin-top:8px;border-top:1px solid var(--border);padding-top:8px}
.page .dropdown .dd-ops a{display:block;padding:6px 8px;color:var(--text);text-decoration:none;font-size:.85rem;border-radius:7px;white-space:nowrap;transition:background .15s}
.page .dropdown .dd-ops a:hover{background:var(--surface3);color:var(--accent2)}
.btn-check{display:none}
.btn-check+label.btn{display:inline-flex;opacity:.3;transition:opacity .15s}
.btn-check:checked+label.btn{opacity:1}
.color-swatch-btn{width:34px;height:34px;border-radius:9px;border:2px solid var(--border);cursor:pointer;transition:transform .1s,border-color .1s;flex-shrink:0;padding:0}
.color-swatch-btn:hover{transform:scale(1.08)}
.color-swatch-btn.active{border-color:var(--text);box-shadow:0 0 0 2px rgba(255,255,255,.15)}
.line-chip{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px 0 8px;border-radius:20px;border:2px solid var(--border);background:var(--surface2);color:var(--muted);cursor:pointer;font-size:.78rem;font-weight:600;transition:all .15s}
.line-chip .dot{width:12px;height:12px;border-radius:50%;flex-shrink:0}
.btn-check:checked+.line-chip{color:var(--text);border-color:var(--text)}
.form-check{padding:2px 0 2px 24px;position:relative}
.form-check-input{position:absolute;left:0;top:3px;accent-color:var(--accent)}
.form-check-label{font-size:.83rem;color:var(--text)}
table{width:100%;border-collapse:collapse;table-layout:fixed}
td{padding:9px 6px;border-bottom:1px solid var(--border);color:var(--text);font-size:.8rem;vertical-align:middle}
td:first-child{width:44%;color:var(--muted);font-size:.72rem;text-transform:uppercase;letter-spacing:.5px}
tr:last-child td{border-bottom:none}
.grp{margin-bottom:14px}
.grp:last-child{margin-bottom:0}
.grp-title{font-size:.65rem;text-transform:uppercase;letter-spacing:.9px;color:var(--muted);margin-bottom:8px;font-weight:700}
.traffic-chips{display:flex;gap:8px;flex-wrap:wrap}
.traffic-chip{display:inline-flex;align-items:center;justify-content:center;min-height:34px;padding:0 13px;border-radius:18px;border:1px solid var(--border);background:var(--surface2);color:var(--muted);cursor:pointer;font-size:.8rem;font-weight:600;transition:all .15s}
.btn-check:checked+.traffic-chip{background:var(--text);border-color:transparent;color:var(--surface)}
.tt-grid{display:grid;grid-template-columns:1fr 1fr;column-gap:16px}
.tt-grid .toggle-label{text-transform:capitalize}
small{font-size:.8rem;color:var(--muted)}
.scr-btn{height:30px;padding:0 12px;background:var(--surface2);color:var(--muted);border:1px solid var(--border);border-radius:8px;font-size:.8rem;font-weight:700;cursor:pointer;transition:all .15s}
.scr-btn.act{background:var(--text);color:var(--surface);border-color:transparent}
.spin{display:inline-block;width:.8rem;height:.8rem;border:2px solid rgba(255,255,255,.35);border-top-color:#111;border-radius:50%;animation:sp .6s linear infinite}
.error-msg{color:#ff7070;font-size:.82rem;margin-top:10px;text-align:center}
@keyframes sp{to{transform:rotate(360deg)}}
@keyframes guide-pulse{0%,100%{box-shadow:0 0 0 0 rgba(255,138,31,0)}60%{box-shadow:0 0 0 5px rgba(255,138,31,.3)}}
.page .btn{min-height:38px}.page .btn-sm{min-height:30px}.page .btn-full{min-height:44px}
.page .seg button{min-height:28px;padding:4px 8px}
.page .switch{margin:0}.page .toggle-row label{margin:0}
.page .form-control[type=time]{min-width:0;padding:0 6px}
.page .btn-check:checked+.traffic-chip{color:var(--surface)}
html.dark .page .btn-check:checked+.traffic-chip{color:#000!important}
.page .dd-ops a{font-weight:500}
.page .traffic-chip{margin:0;text-transform:none;letter-spacing:0;font-size:.8rem}
 .page .card>details>summary:after{content:" ▾"}
.page .card>details[open]>summary:after{content:" ▴"}
.page .advanced-group>summary:after{margin-left:auto}
.tm-row{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.tm-day{flex:0 0 84px;min-width:0;text-transform:capitalize;font-size:.85rem}
.page .tm-row input[type=time]{flex:1 1 0;min-width:0;width:auto;padding:0 8px}
@media (max-width:400px){.tm-day{flex-basis:74px;font-size:.8rem}.tm-row{gap:6px}}
"""

# All pages inherit the live firmware stylesheet and theme.
def page_css():
    from web_interface import css
    return css() + _css

# Firmware releases differ in which private web helpers they export.
def _html_cls():
    import web_interface
    native = getattr(web_interface, "_html_cls", None)
    if callable(native):
        return native()
    enabled = getattr(web_interface, "_dark_enabled", None)
    if callable(enabled):
        return ' class="dark"' if enabled() else ""
    import __main__
    try:
        value = int(getattr(__main__, "settings", {}).get("dark_mode", -1))
    except (ValueError, TypeError, AttributeError):
        value = -1
    if value != -1:
        return ' class="dark"' if value else ""
    try:
        with open("/dark_mode.txt", "rb"):
            pass
        return ' class="dark"'
    except OSError:
        return ""

def tab_title():
    import web_interface
    native = getattr(web_interface, "tab_title", None)
    return native() if callable(native) else "MatrixBOX"


def app_navbar(title, app=False, page=False, notify_once=False):
    from web_interface import navbar
    try:
        result = navbar(title, app=app, page=page)
    except TypeError:
        result = navbar(title, app=app)
        if page:
            result += '<div class="page"><a href="/" class="btn btn-ghost">Return</a></div>'
    # No new repeated browser requests on the original rendering loop.
    result = result.replace('_pf();setInterval(_pf,3000);', '_pf();' if notify_once else '')
    result = result.replace('_rs();setInterval(_rs,30000);', '')
    # Keep the original application screen-state handler, not a new LED hook.
    old = "fetch('/system/led',{method:'POST'})"
    new = "fetch('/?onoff=active').then(function(r){return r.json()}).then(function(s){return {json:function(){return Promise.resolve({off:!s.on})}}})"
    if old in result:
        result = result.replace(old, new)
        try:
            import functions
            if functions.get_screen_state():
                result = result.replace('class="nav-menu-item led-off" id="ledbtn"', 'class="nav-menu-item" id="ledbtn"')
            else:
                result = result.replace('class="nav-menu-item" id="ledbtn"', 'class="nav-menu-item led-off" id="ledbtn"')
        except Exception:
            pass
    return result
