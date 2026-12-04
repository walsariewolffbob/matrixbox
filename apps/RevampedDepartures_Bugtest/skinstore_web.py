import json
from __main__ import ampule, wifi
import skinstore as store
import functions
from css import _css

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

def _catalog_diagnostics():
    catalog = store.STATE.get("catalog")
    if not isinstance(catalog, dict):
        return """
<details class="card diag-fold">
  <summary>Catalog diagnostics</summary>
  <div class="fold-body"><div class="diag-grid"><span>Source</span><code>{source}</code><span>URL</span><code>{url}</code><span>Catalog</span><code>not loaded</code></div></div>
</details>""".format(
            source=_esc(store.STATE.get("catalog_source", "none")),
            url=_esc(store.current_catalog_url() or "unknown"),
        )

    rows = [
        ("Source", store.STATE.get("catalog_source", "none")),
        ("URL", store.current_catalog_url() or "unknown"),
        ("Schema", catalog.get("schema", "missing")),
        ("raw_base", catalog.get("raw_base", "missing")),
    ]

    for skin in catalog.get("skins", []):
        if not isinstance(skin, dict):
            continue
        sid = str(skin.get("id", "unknown"))
        files = skin.get("files", "MISSING")
        if isinstance(files, list):
            files = ", ".join(str(x) for x in files)
        rows.append((sid + " files", files))

    body = "".join(
        "<span>{}</span><code>{}</code>".format(_esc(k), _esc(v))
        for k, v in rows
    )
    return "<details class='card diag-fold'><summary>Catalog diagnostics</summary><div class='fold-body'><div class='diag-grid'>{}</div></div></details>".format(body)

def _installer_diagnostics():
    body = ''.join('<span>{}</span><code>{}</code>'.format(_esc(k), _esc(v)) for k, v in store.installer_diagnostics())
    return '<details class="card"><summary>Installer diagnostics</summary><div class="fold-body diag-grid">' + body + '</div></details>'

def _html():
    state = store.STATE
    ip = ""
    try:
        ip = str(wifi.radio.ipv4_address)
    except Exception:
        pass
    error = state.get("catalog_error", "")
    error_html = ""
    action_message = state.get("action_message", "")
    action_error = state.get("action_error", "")
    repository_error = state.get("repository_error", "")
    if action_message:
        error_html += "<div class='card notice good'><b>{}</b></div>".format(_esc(action_message))
    if action_error:
        error_html += "<div class='card notice bad'><b>Skin action failed.</b><br><small>{}</small></div>".format(_esc(action_error))
    if repository_error:
        error_html += "<div class='card notice bad'><b>Repository error.</b><br><small>{}</small></div>".format(_esc(repository_error))
    if error:
        error_html += "<div class='card notice warn'><b>Remote catalog unavailable.</b><br>Local catalog and installed skins are shown where available.<br><small>{}</small></div>".format(_esc(error))
    return """<!doctype html>
<html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8">
<title>DepartureBox Skin Store</title>
<style>
{shared_css}
.skin-head{{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:12px}}.skin-id{{color:var(--muted);font-size:.72rem}}.meta-grid,.grid,.diag-grid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:7px 12px;font-size:.8rem}}.meta-grid span,.grid span,.diag-grid span{{color:var(--muted)}}.meta-grid b,.grid b{{text-align:right;overflow-wrap:anywhere}}.diag-grid code{{overflow-wrap:anywhere;font-size:.72rem}}.badge{{font-size:.7rem;border:1px solid var(--border);border-radius:var(--r);padding:3px 8px;white-space:nowrap;color:var(--muted)}}.status-installed .badge{{color:#00e676}}.status-update .badge{{color:#ffb84d}}.status-incompatible .badge{{color:#ff7070}}.protected{{font-size:.7rem;color:var(--muted);display:block;margin-top:8px}}.skin-actions{{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:8px;margin-top:12px}}.skin-action{{min-width:88px;box-shadow:none}}.skin-action:hover{{text-decoration:none}}.install{{background:linear-gradient(135deg,#00b050,#00e676);color:#111}}.reinstall{{background:#356ac3;color:#fff}}.update{{background:#d97706;color:#fff}}.uninstall{{background:#c92a2a;color:#fff}}.notice{{overflow-wrap:anywhere}}.notice.good{{border-color:#285f38}}.notice.warn{{border-color:#6b5327}}.notice.bad{{border-color:#6b2c2c}}.fold-body{{padding-top:10px}}.path-input{{margin-top:5px}}.empty{{color:var(--muted);padding:16px;text-align:center}}.store-refresh{{margin-top:12px;width:100%}}
</style></head>
<body><nav class="navbar"><a class="nav-x" href="/" title="Back to Departures">&#8592;</a><span class="nav-title">SkinStore</span><div class="nav-info">{ip}</div><a class="nav-x" href="/" title="Close">&#2715;</a></nav>
<main class="page">
<div class="card"><div class="section-title">SkinStore</div><div class="meta-grid"><span>Catalog</span><b>{source}</b><span>Departures app version</span><b>{appver}</b></div><a class="btn btn-ghost store-refresh" href="/skinstore?refresh=1">Refresh catalog</a></div>
{error}

{cards}
{repository_controls}
{diagnostics}
{installer}
</main></body></html>""".format(
        shared_css=_css, installer=_installer_diagnostics(),
        ip=_esc(ip), source=_esc(state.get("catalog_source", "none")),
        appver=_esc(state.get("departurebox_version") or "Not found"),
        root=_esc(state.get("departurebox_root") or "Not found"),
        repository_controls=_repository_controls(),
        diagnostics=_catalog_diagnostics(),
        error=error_html,
        cards=_skin_cards()
    )

@ampule.route("/skinstore", method="GET")
def index(request):
    if not store.STATE.get("catalog") or "refresh" in request.params:
        store.refresh(use_remote=True)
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
        functions.gui_notify("Skin repository could not be updated", "error")
    return (200, {"Content-Type": "text/html; charset=utf-8"},
            '<meta http-equiv="refresh" content="0; url=/skinstore" />')

@ampule.route("/skinstore/skin-action", method="GET")
def skin_action(request):
    if not store.STATE.get("catalog"):
        store.refresh(use_remote=True)
    skin_id = request.params.get("skin", "")
    action = request.params.get("action", "")
    if action == "uninstall":
        success = store.uninstall_skin(skin_id)
    else:
        success = store.install_skin(skin_id, action)
    if success:
        try:
            store.reconcile_installed_skins(skin_id)
        except Exception as exc:
            store.STATE["cleanup_warning"] = "Files committed; skin reload failed: " + str(exc)
        functions.gui_notify("Skin " + action + " completed: " + skin_id)
    else:
        functions.gui_notify("Skin " + action + " failed: " + skin_id, "error")
    return (200, {"Content-Type": "text/html; charset=utf-8"},
            '<meta http-equiv="refresh" content="0; url=/skinstore" />')

