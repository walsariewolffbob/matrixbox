import json
from __main__ import ampule
import skinstore as store
import functions
from css import page_css
from web_interface import navbar, _html_cls, tab_title

def _esc(value):
    text = str(value if value is not None else "")
    return (text.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))

def _url_decode(value):
    text = str(value or "").replace("+", " ")
    out = ""
    i = 0
    while i < len(text):
        if text[i] == "%" and i + 2 < len(text):
            try:
                out += chr(int(text[i + 1:i + 3], 16))
                i += 3
                continue
            except Exception:
                pass
        out += text[i]
        i += 1
    return out

def _repository_controls():
    return """
<details class="card"><summary>Repository</summary><div class="fold-body">
  <form action="/skinstore/repository-save" method="get">
    <label for="repository">GitHub repository / raw repository URL</label>
    <input type="text" class="path-input" id="repository" name="repository"
           value="{repository}"
           placeholder="https://github.com/owner/repository">
    <button class="btn btn-full" type="submit">Save repository</button>
  </form>
</div></details>""".format(
        repository=_esc(store.STATE.get("repository", ""))
    )

def _status_label(status):
    labels = {
        "installed": "Installed",
        "update": "Update available",
        "available": "Available",
        "newer": "Local newer",
        "incompatible": "Incompatible",
        "local": "Local only",
    }
    return labels.get(status, status)

def _skin_cards():
    rows = []
    for skin in store.STATE.get("skins", []):
        status = skin.get("status", "unknown")
        local = skin.get("installed_version") or "—"
        remote = skin.get("remote_version") or "—"
        req = skin.get("requires_departurebox") or "—"
        badge = _status_label(status)
        protected = bool(skin.get("protected"))
        lock = " <span class='protected'>Protected</span>" if protected else ""

        primary_action = ""
        primary_label = ""
        primary_class = ""
        if status == "available":
            primary_action, primary_label, primary_class = "install", "Install", "install"
        elif status == "update":
            primary_action, primary_label, primary_class = "update", "Update", "update"
        elif status == "installed":
            primary_action, primary_label, primary_class = "reinstall", "Reinstall", "reinstall"

        buttons = []
        if local != "—" and not protected:
            buttons.append(
                "<a class='btn btn-sm skin-action uninstall' href='/skinstore/skin-action?skin={sid}&action=uninstall'>Uninstall</a>".format(
                    sid=_esc(skin.get("id"))
                )
            )
        if primary_action:
            buttons.append(
                "<a class='btn btn-sm skin-action {cls}' href='/skinstore/skin-action?skin={sid}&action={action}'>{label}</a>".format(
                    sid=_esc(skin.get("id")), action=_esc(primary_action),
                    cls=_esc(primary_class), label=_esc(primary_label)
                )
            )

        button_html = "<div class='skin-actions'>{}</div>".format("".join(buttons)) if buttons else ""

        rows.append("""
<div class="card skin-card status-{status}">
  <div class="skin-head"><div><b>{name}</b><div class="skin-id">{sid}</div></div><span class="badge">{badge}</span></div>
  <div class="grid"><span>Installed</span><b>{local}</b><span>Repository</span><b>{remote}</b><span>Requires Departures app</span><b>{req}</b></div>
  {lock}
  {buttons}
</div>""".format(
            status=_esc(status), name=_esc(skin.get("name")), sid=_esc(skin.get("id")),
            badge=_esc(badge), local=_esc(local), remote=_esc(remote), req=_esc(req),
            lock=lock, buttons=button_html
        ))
    if not rows:
        return "<div class='empty'>No skins found in the catalog.</div>"
    return "".join(rows)

def _html():
    state = store.STATE
    return """<!doctype html>
<html{html_class}><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8">
<title>{title}</title>
<style>
{shared_css}
.skin-head{{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:12px}}.skin-id{{color:var(--muted);font-size:.72rem}}.meta-grid,.grid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:7px 12px;font-size:.8rem}}.meta-grid span,.grid span{{color:var(--muted)}}.meta-grid b,.grid b{{text-align:right;overflow-wrap:anywhere}}.badge{{font-size:.7rem;border:1px solid var(--border);border-radius:var(--r);padding:3px 8px;white-space:nowrap;color:var(--muted)}}.status-installed .badge{{color:#00e676}}.status-update .badge{{color:#ffb84d}}.status-incompatible .badge{{color:#ff7070}}.protected{{font-size:.7rem;color:var(--muted);display:block;margin-top:8px}}.skin-actions{{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:8px;margin-top:12px}}.skin-action{{min-width:88px;box-shadow:none}}.skin-action:hover{{text-decoration:none}}.install{{background:linear-gradient(135deg,#00b050,#00e676);color:#111}}.reinstall{{background:#356ac3;color:#fff}}.update{{background:#d97706;color:#fff}}.uninstall{{background:#c92a2a;color:#fff}}.fold-body{{padding-top:10px}}.latest-error{{white-space:pre-wrap;overflow-wrap:anywhere;max-height:180px;overflow:auto;font-size:.78rem}}.path-input{{margin-top:5px}}.empty{{color:var(--muted);padding:16px;text-align:center}}.store-refresh{{margin-top:12px;width:100%}}
html.dark .page a.btn.btn-sm.skin-action.install{{background:#00b050!important;color:#111!important}}html.dark .page a.btn.btn-sm.skin-action.reinstall{{background:#356ac3!important;color:#fff!important}}html.dark .page a.btn.btn-sm.skin-action.update{{background:#d97706!important;color:#fff!important}}html.dark .page a.btn.btn-sm.skin-action.uninstall{{background:#c92a2a!important;color:#fff!important}}.status-installed .badge{{color:#16803c}}.status-update .badge{{color:#a45a00}}.status-incompatible .badge{{color:#b42323}}html.dark .status-installed .badge{{color:#00e676!important}}html.dark .status-update .badge{{color:#ffb84d!important}}html.dark .status-incompatible .badge{{color:#ff7070!important}}
</style></head>
<body>{navbar}
<main class="page">
<div class="card"><div class="section-title">SkinStore</div><div class="meta-grid"><span>Catalog</span><b>{source}</b><span>Departures app version</span><b>{appver}</b></div><a class="btn btn-ghost store-refresh" href="/skinstore?refresh=1">Refresh catalog</a></div>
{cards}
{repository_controls}
<details class="card"><summary>Latest error</summary><pre class="fold-body latest-error">{latest_error}</pre></details>
</main></body></html>""".format(
        shared_css=page_css(), html_class=_html_cls(), title=tab_title(), navbar=navbar("SkinStore", page=True),
        source=_esc(state.get("catalog_source", "none")),
        appver=_esc(state.get("departurebox_version") or "Not found"),
        repository_controls=_repository_controls(),
        latest_error=_esc(functions.latest_error("store")),
        cards=_skin_cards()
    )

def _report_error(context, detail):
    text = 'SkinStore: ' + context + (': ' + str(detail) if detail else '')
    functions.gui_notify(text, 'error')

def _refresh():
    previous = store.STATE.get('catalog_error')
    store.refresh(use_remote=True)
    error = store.STATE.get('catalog_error')
    if error and error != previous:
        _report_error('Remote catalog unavailable (local fallback)', error)

@ampule.route("/skinstore", method="GET")
def index(request):
    if not store.STATE.get("catalog") or "refresh" in request.params:
        _refresh()
    return (200, {"Content-Type": "text/html; charset=utf-8"}, _html())

@ampule.route("/skinstore/status", method="GET")
def api_status(request):
    return (200, {"Content-Type": "application/json"}, json.dumps(store.STATE))

@ampule.route("/skinstore/repository-save", method="GET")
def repository_save(request):
    if not store.STATE.get("_repository_loaded"):
        store.refresh(use_remote=False)
    repository = _url_decode(request.params.get("repository", ""))
    if store.set_repository(repository):
        functions.gui_notify("Skin repository updated")
    else:
        _report_error("Repository error", store.STATE.get("repository_error"))
    return (200, {"Content-Type": "text/html; charset=utf-8"},
            '<meta http-equiv="refresh" content="0; url=/skinstore" />')

@ampule.route("/skinstore/skin-action", method="GET")
def skin_action(request):
    if not store.STATE.get("catalog"):
        _refresh()
    skin_id = request.params.get("skin", "")
    action = request.params.get("action", "")
    store.STATE.pop("cleanup_warning", None)
    if action == "uninstall":
        success = store.uninstall_skin(skin_id)
    else:
        success = store.install_skin(skin_id, action)
    if success:
        try:
            store.reconcile_installed_skins(skin_id)
        except Exception as exc:
            store.STATE["cleanup_warning"] = "Files committed; skin reload failed: " + str(exc)
        warning = store.STATE.get('cleanup_warning')
        if warning:
            _report_error('Skin ' + action + ' completed with warning: ' + skin_id, warning)
        else:
            functions.gui_notify("Skin " + action + " completed: " + skin_id)
    else:
        _report_error("Skin " + action + " failed: " + skin_id, store.STATE.get("action_error"))
    return (200, {"Content-Type": "text/html; charset=utf-8"},
            '<meta http-equiv="refresh" content="0; url=/skinstore" />')

