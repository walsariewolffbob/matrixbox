import json
import os

DEFAULT_REPOSITORY = "https://github.com/walsariewolffbob/matrixboxSkins"
DEFAULT_BRANCH = "main"
import skinloader
_APP_ROOT = skinloader._ROOT
LOCAL_CATALOG = _APP_ROOT + "/skinstore-catalog.json"
REPOSITORY_SETTINGS = _APP_ROOT + "/skinstore-settings.json"

STATE = {
    "catalog": None,
    "catalog_source": "none",
    "catalog_error": "",
    "departurebox_root": None,
    "departurebox_version": None,
    "skins": [],
    "action_message": "",
    "action_error": "",
    "repository": DEFAULT_REPOSITORY,
    "repository_error": "",
}

def _join(a, b):
    if not a or a == ".":
        return b
    if a.endswith("/"):
        return a + b
    return a + "/" + b

def _display_path(path):
    """Best-effort absolute path for simulator diagnostics."""
    try:
        return os.path.abspath(path)
    except Exception:
        try:
            return str(os.getcwd()) + "/" + str(path)
        except Exception:
            return str(path)

def _read_json(path):
    with open(path, "r") as f:
        return json.loads(f.read())

def _exists(path):
    try:
        os.stat(path)
        return True
    except Exception:
        return False

def _is_dir(path):
    try:
        os.listdir(path)
        return True
    except Exception:
        return False

def _normalize_repository(value):
    text = str(value or "").strip()
    if len(text) >= 2 and (
        (text[0] == '"' and text[-1] == '"')
        or (text[0] == "'" and text[-1] == "'")
    ):
        text = text[1:-1].strip()
    while text.endswith("/"):
        text = text[:-1]
    return text

def repository_urls(value=None):
    """Return catalog URL and raw repository base for GitHub repository input."""
    repo = _normalize_repository(
        value if value is not None else STATE.get("repository", DEFAULT_REPOSITORY)
    )
    if not repo:
        repo = DEFAULT_REPOSITORY

    github_prefix = "https://github.com/"
    raw_prefix = "https://raw.githubusercontent.com/"

    if repo.startswith(github_prefix):
        tail = repo[len(github_prefix):].strip("/")
        parts = tail.split("/")
        if len(parts) < 2:
            raise ValueError("Repository URL must include owner and repository")
        owner, name = parts[0], parts[1]
        raw_base = raw_prefix + owner + "/" + name + "/" + DEFAULT_BRANCH
        return raw_base + "/catalog.json", raw_base

    if repo.startswith(raw_prefix):
        if repo.endswith("/catalog.json"):
            return repo, repo[:-len("/catalog.json")]
        return repo + "/catalog.json", repo

    raise ValueError("Repository must use github.com or raw.githubusercontent.com")

def current_catalog_url():
    try:
        return repository_urls()[0]
    except Exception:
        return ""

def _version_tuple(value):
    try:
        text = str(value).strip()
        if text.startswith("v"):
            text = text[1:]
        parts = text.split(".")
        if not 1 <= len(parts) <= 4:
            return None
        nums = []
        for part in parts:
            if not part or not part.isdigit():
                return None
            nums.append(int(part))
        while len(nums) < 4:
            nums.append(0)
        return tuple(nums)
    except Exception:
        return None

def compare_versions(a, b):
    av = _version_tuple(a)
    bv = _version_tuple(b)
    if av is None or bv is None:
        raise ValueError("Invalid version")
    if av < bv:
        return -1
    if av > bv:
        return 1
    return 0

def installed_skin(root, skin_id):
    if not root:
        return None
    path = _join(_join(_join(root, "skins"), skin_id), "manifest.json")
    try:
        data = _read_json(path)
        if not isinstance(data, dict):
            return None
        if str(data.get("id", "")) != str(skin_id):
            return None
        version = str(data.get("version", "")).strip()
        if _version_tuple(version) is None:
            return None
        return data
    except Exception:
        return None

def _load_local_catalog():
    try:
        return _read_json(LOCAL_CATALOG)
    except Exception:
        return None

def _remove_tree(path):
    if not _exists(path):
        return
    try:
        names = os.listdir(path)
    except Exception:
        try:
            os.remove(path)
        except Exception:
            pass
        return

    for name in names:
        child = _join(path, name)
        if _is_dir(child):
            _remove_tree(child)
        else:
            try:
                os.remove(child)
            except Exception:
                pass
    try:
        os.rmdir(path)
    except Exception:
        pass

def _mkdir(path):
    if _is_dir(path):
        return
    os.mkdir(path)

def _catalog_skin(skin_id):
    catalog = STATE.get("catalog")
    if not isinstance(catalog, dict):
        return None
    for skin in catalog.get("skins", []):
        if isinstance(skin, dict) and str(skin.get("id", "")) == str(skin_id):
            return skin
    return None

def _skin_state(skin_id):
    for skin in STATE.get("skins", []):
        if str(skin.get("id", "")) == str(skin_id):
            return skin
    return None

def _validate_downloaded_skin(path, remote):
    meta_path = _join(path, "manifest.json")
    meta = _read_json(meta_path)
    if not isinstance(meta, dict):
        raise ValueError("Downloaded manifest.json is not an object")

    skin_id = str(remote.get("id", ""))
    version = str(remote.get("version", ""))
    if str(meta.get("id", "")) != skin_id:
        raise ValueError("Downloaded skin id does not match catalog")
    if str(meta.get("version", "")).strip() != version:
        raise ValueError("Downloaded skin version does not match catalog")

    required = str(meta.get("requires_departurebox", "")).strip()
    app_version = STATE.get("departurebox_version")
    if required and app_version and compare_versions(app_version, required) < 0:
        raise ValueError(
            "Requires Departures app " + required + " or newer"
        )

    files = remote.get("files", [])
    if not isinstance(files, list) or not files:
        raise ValueError("Catalog entry has no files list")
    for filename in files:
        if not _exists(_join(path, str(filename))):
            raise ValueError("Missing downloaded file: " + str(filename))
    return meta

def _restore_stale_backup(target, backup):
    # Recover a previous interrupted promotion before starting another action.
    if _is_dir(backup) and not _is_dir(target):
        os.rename(backup, target)
        return

    # If the real skin is present, the old backup is stale. Remove it when
    # possible, but do not let a locked Windows/simulator path block a new
    # transaction; install_skin() will choose a free suffixed backup instead.
    if _exists(backup) and _is_dir(target):
        _remove_tree(backup)

def _free_transaction_path(base):
    """Return base if unused, otherwise base_1, base_2, ..."""
    if not _exists(base):
        return base
    for index in range(1, 100):
        candidate = base + "_" + str(index)
        if not _exists(candidate):
            return candidate
    raise RuntimeError("No free transaction path for " + str(base))

def _file_fingerprint(path):
    """Small streaming fingerprint that works on CircuitPython and desktop."""
    size = 0
    checksum = 2166136261
    with open(path, "rb") as f:
        while True:
            chunk = f.read(512)
            if not chunk:
                break
            size += len(chunk)
            for byte in chunk:
                if not isinstance(byte, int):
                    byte = ord(byte)
                checksum ^= byte
                checksum = (checksum * 16777619) & 0xffffffff
    return str(size) + ":" + str(checksum)

def _package_fingerprints(root, files):
    result = {}
    for filename in files:
        filename = str(filename)
        result[filename] = _file_fingerprint(_join(root, filename))
    return result

def _staged_name(filename):
    return ".new_" + str(filename)

def _backup_name(filename):
    return ".bak_" + str(filename)

def _cleanup_file_transaction(target, files):
    for filename in files:
        for helper_name in (_staged_name(filename), _backup_name(filename)):
            path = _join(target, helper_name)
            if _exists(path):
                try:
                    os.remove(path)
                except Exception:
                    pass

def _staged_fingerprints(target, files):
    result = {}
    for filename in files:
        result[str(filename)] = _file_fingerprint(
            _join(target, _staged_name(filename))
        )
    return result

def _validate_staged_skin(target, remote, files):
    meta_path = _join(target, _staged_name("manifest.json"))
    meta = _read_json(meta_path)
    if not isinstance(meta, dict):
        raise ValueError("Downloaded manifest.json is not an object")

    skin_id = str(remote.get("id", ""))
    version = str(remote.get("version", ""))
    if str(meta.get("id", "")) != skin_id:
        raise ValueError("Downloaded skin id does not match catalog")
    if str(meta.get("version", "")).strip() != version:
        raise ValueError("Downloaded skin version does not match catalog")

    required = str(meta.get("requires_departurebox", "")).strip()
    app_version = STATE.get("departurebox_version")
    if required and app_version and compare_versions(app_version, required) < 0:
        raise ValueError("Requires Departures app " + required + " or newer")

    if int(meta.get('manifest_version', 1)) != 1:
        raise ValueError('Unsupported manifest version')
    minimum = meta.get('min_app_version', required or '0')
    if not app_version or compare_versions(app_version, minimum) < 0:
        raise ValueError('Requires app ' + str(minimum))
    for field in ('defaults', 'combined_defaults', 'web_controls', 'capabilities'):
        if not isinstance(meta.get(field, {}), dict):
            raise ValueError('Invalid manifest ' + field)
    if int(meta.get('departure_count', 4)) < 1:
        raise ValueError('Invalid departure count')
    for filename in files:
        if filename.endswith('.json'):
            _read_json(_join(target, _staged_name(filename)))
        if not _exists(_join(target, _staged_name(filename))):
            raise ValueError("Missing downloaded file: " + str(filename))
    return meta

def _rollback_file_transaction(target, files, had_existing):
    # Remove promoted/new live files first, then restore any backups.
    for filename in files:
        live = _join(target, str(filename))
        backup = _join(target, _backup_name(filename))
        staged = _join(target, _staged_name(filename))

        if _exists(staged):
            try:
                os.remove(staged)
            except Exception:
                pass

        if _exists(backup):
            if _exists(live):
                try:
                    os.remove(live)
                except Exception:
                    pass
            try:
                os.rename(backup, live)
            except Exception:
                pass
        elif not had_existing and _exists(live):
            try:
                os.remove(live)
            except Exception:
                pass

def install_skin(skin_id, action):
    """Install/update/reinstall one skin using per-file transactional replacement."""
    STATE["action_message"] = ""
    STATE["action_error"] = ""

    root = None
    target = None
    files = []
    had_existing = False
    promoted = []
    backed_up = []
    staged_files = []
    committed = False

    try:
        if not skinloader._valid_id(str(skin_id)):
            raise ValueError("Invalid skin id")
        if str(skin_id) in ("list", "sl_list"):
            raise ValueError("List is built into the Departures app")
        root = STATE.get("departurebox_root") or find_departurebox_root()
        if not root:
            raise RuntimeError("RevampedDepartures app not found")

        remote = _catalog_skin(skin_id)
        if not remote:
            raise RuntimeError("Skin not found in catalog")

        current = _skin_state(skin_id)
        if not current:
            raise RuntimeError("Skin status is unavailable")

        status = current.get("status")
        if not bool(current.get("compatible", False)):
            raise RuntimeError(
                "Skin is not compatible with this Departures app version"
            )

        if action == "install" and status != "available":
            raise RuntimeError("Install is only allowed for an available skin")
        if action == "update" and status != "update":
            raise RuntimeError(
                "Update is only allowed when an update is available"
            )
        if action == "reinstall" and status != "installed":
            raise RuntimeError(
                "Reinstall is only allowed for the installed repository version"
            )
        if action not in ("install", "update", "reinstall"):
            raise RuntimeError("Unsupported skin action")

        files = remote.get("files", [])
        if not isinstance(files, list) or not files:
            raise RuntimeError("Catalog entry has no files list")

        clean_files = []
        for filename in files:
            if not isinstance(filename, str) or not filename or filename.startswith('.') or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-' for c in filename):
                raise ValueError("Invalid catalog filename: " + str(filename))
            if filename.lower() in [f.lower() for f in clean_files]:
                raise ValueError("Duplicate catalog filename: " + filename)
            clean_files.append(filename)
        files = clean_files
        if not all(name in files for name in ('manifest.json', 'renderer.py')):
            raise ValueError('Package must include manifest.json and renderer.py')

        skins_root = _join(root, "skins")
        _mkdir(skins_root)
        target = _join(skins_root, str(skin_id))
        had_existing = _is_dir(target)

        if not had_existing:
            _mkdir(target)

        # Remove leftovers from an interrupted previous file transaction.
        for name in os.listdir(target):
            if name.startswith('.bak_'):
                raise RuntimeError('Previous transaction backup exists: ' + name + '; inspect installer diagnostics before retrying')
        for filename in files:
            staged = _join(target, _staged_name(filename))
            if _exists(staged):
                os.remove(staged)

        raw_base = str(
            STATE.get("catalog", {}).get("raw_base", "")
        ).rstrip("/")
        remote_path = str(remote.get("path", skin_id)).strip("/")
        if not raw_base.startswith("https://raw.githubusercontent.com/"):
            raise RuntimeError("Catalog has no raw_base")

        if any(not skinloader._valid_id(part) for part in remote_path.split('/')):
            raise ValueError('Invalid catalog package path')
        # Stage each remote package file beside its live destination.
        for filename in files:
            url = raw_base + "/" + remote_path + "/" + filename
            content = _fetch_https_text(url)
            staged = _join(target, _staged_name(filename))
            staged_files.append(filename)
            with open(staged, "w") as f:
                f.write(content)

        _validate_staged_skin(target, remote, files)
        downloaded_fingerprints = _staged_fingerprints(target, files)

        # Back up existing live package files individually. There is no whole
        # directory rename, which keeps the transaction portable across
        # Windows and CircuitPython filesystems.
        if had_existing:
            for filename in files:
                live = _join(target, filename)
                backup = _join(target, _backup_name(filename))

                if _exists(backup):
                    try:
                        os.remove(backup)
                    except Exception:
                        raise RuntimeError(
                            "Could not remove stale backup: " + backup
                        )

                if _exists(live):
                    os.rename(live, backup)
                    backed_up.append(filename)

        try:
            for filename in files:
                staged = _join(target, _staged_name(filename))
                live = _join(target, filename)

                # Fresh installs can theoretically encounter a stray live file.
                if _exists(live):
                    os.remove(live)

                os.rename(staged, live)
                promoted.append(filename)

            installed = installed_skin(root, skin_id)
            if not installed:
                raise RuntimeError(
                    "Installed skin failed validation after promotion"
                )
            if (
                str(installed.get("version", "")).strip()
                != str(remote.get("version", "")).strip()
            ):
                raise RuntimeError(
                    "Installed skin version is incorrect after promotion"
                )

            installed_fingerprints = _package_fingerprints(target, files)
            for filename in files:
                if (
                    installed_fingerprints.get(filename)
                    != downloaded_fingerprints.get(filename)
                ):
                    raise RuntimeError(
                        "Installed file does not match download: " + filename
                    )

        except Exception:
            raise

        committed = True
        # Commit: all files verified, so backups are no longer needed.
        for filename in files:
            backup = _join(target, _backup_name(filename))
            if _exists(backup):
                try:
                    os.remove(backup)
                except Exception:
                    # A stale backup after a successful verified install is
                    # harmless; do not invalidate the installed skin.
                    pass

        verb = {
            "install": "Installed",
            "update": "Updated",
            "reinstall": "Reinstalled",
        }.get(action, "Completed")

        STATE["action_message"] = (
            verb
            + " "
            + str(remote.get("name", skin_id))
            + " "
            + str(remote.get("version", ""))
            + " | Verified files: "
            + str(len(files))
            + "/"
            + str(len(files))
            + " | Target: "
            + _display_path(target)
        )
        STATE["action_error"] = ""

        STATE["skins"] = _build_status(
            STATE.get("catalog"),
            root,
            STATE.get("departurebox_version"),
        )
        return True

    except Exception as e:
        errors = []
        if target and not committed:
            for filename in reversed(promoted):
                try:
                    os.remove(_join(target, filename))
                except Exception as exc:
                    errors.append(str(exc))
            for filename in reversed(backed_up):
                try:
                    os.rename(_join(target, _backup_name(filename)), _join(target, filename))
                except Exception as exc:
                    errors.append(str(exc))
            for filename in staged_files:
                try:
                    path = _join(target, _staged_name(filename))
                    if _exists(path):
                        os.remove(path)
                except Exception as exc:
                    errors.append(str(exc))
        STATE["action_error"] = str(e) + (' | Rollback incomplete: ' + '; '.join(errors) if errors else '')
        STATE["action_message"] = ""

        try:
            if root:
                STATE["skins"] = _build_status(
                    STATE.get("catalog"),
                    root,
                    STATE.get("departurebox_version"),
                )
        except Exception:
            pass
        return False

def fetch_remote_catalog():
    catalog_url, raw_base = repository_urls()
    text = _fetch_https_text(catalog_url)
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("catalog root is not an object")
    if int(data.get("schema", 0)) != 1:
        raise ValueError("unsupported catalog schema")
    if not isinstance(data.get("skins"), list):
        raise ValueError("catalog skins is not a list")
    data["raw_base"] = raw_base
    return data

def _build_status(catalog, root, departurebox_version):
    result = []
    if not isinstance(catalog, dict):
        catalog = {}

    for remote in catalog.get("skins", []):
        if not isinstance(remote, dict):
            continue
        if str(remote.get("id", "")) in ("list", "sl_list"):
            continue
        skin_id = str(remote.get("id", "")).strip()
        remote_version = str(remote.get("version", "")).strip()
        required = str(remote.get("requires_departurebox", "")).strip()
        if not skinloader._valid_id(skin_id) or _version_tuple(remote_version) is None:
            continue

        local = installed_skin(root, skin_id)
        local_version = str(local.get("version", "")).strip() if local else None
        compatible = True
        if required:
            compatible = bool(_version_tuple(required) and _version_tuple(departurebox_version) and compare_versions(departurebox_version, required) >= 0)

        if not compatible:
            status = "incompatible"
        elif local_version is None:
            status = "available"
        else:
            cmpv = compare_versions(local_version, remote_version)
            if cmpv < 0:
                status = "update"
            elif cmpv > 0:
                status = "newer"
            else:
                status = "installed"

        result.append({
            "id": skin_id,
            "name": str(remote.get("name", skin_id)),
            "remote_version": remote_version,
            "installed_version": local_version,
            "requires_departurebox": required,
            "protected": skin_id == "sl_classic" or bool(remote.get("protected", False)),
            "path": str(remote.get("path", skin_id)),
            "status": status,
            "compatible": compatible,
        })
    # Local-only skins remain visible even if absent from the repository.
    if root:
        try:
            names = os.listdir(_join(root, 'skins'))
        except OSError:
            names = []
        for sid in sorted(names):
            if not skinloader._valid_id(sid) or sid in ('list','sl_list') or any(row['id'] == sid for row in result):
                continue
            local = installed_skin(root, sid)
            if local:
                result.append({'id': sid, 'name': local.get('name', sid), 'installed_version': local.get('version'), 'remote_version': None, 'requires_departurebox': local.get('requires_departurebox'), 'protected': sid == 'sl_classic' or bool(local.get('protected')), 'status': 'local', 'compatible': True})
    return result

def set_repository(value):
    repo = _normalize_repository(value)
    old_repo = STATE.get("repository", DEFAULT_REPOSITORY)

    try:
        catalog_url, raw_base = repository_urls(repo)
        text = _fetch_https_text(catalog_url)
        catalog = json.loads(text)
        if not isinstance(catalog, dict):
            raise ValueError("catalog root is not an object")
        if int(catalog.get("schema", 0)) != 1:
            raise ValueError("unsupported catalog schema")
        if not isinstance(catalog.get("skins"), list):
            raise ValueError("catalog skins is not a list")

        catalog["raw_base"] = raw_base
        STATE["repository"] = repo
        STATE["repository_error"] = ""
        _save_repository_settings()

        root = find_departurebox_root()
        app_version = _revamped_marker(root)[0] if root else None
        STATE["catalog"] = catalog
        STATE["catalog_source"] = "GitHub"
        STATE["catalog_error"] = ""
        STATE["departurebox_root"] = root
        STATE["departurebox_version"] = app_version
        STATE["skins"] = _build_status(catalog, root, app_version)
        return True
    except Exception as e:
        STATE["repository"] = old_repo
        STATE["repository_error"] = str(e)
        return False

def uninstall_skin(skin_id):
    STATE["action_message"] = ""
    STATE["action_error"] = ""

    try:
        if not skinloader._valid_id(str(skin_id)):
            raise ValueError("Invalid skin id")
        if str(skin_id) in ("list", "sl_list"):
            raise ValueError("List is built into the Departures app")
        root = STATE.get("departurebox_root") or find_departurebox_root()
        if not root:
            raise RuntimeError("RevampedDepartures app not found")

        current = _skin_state(skin_id)
        remote = _catalog_skin(skin_id)
        if not current or not current.get("installed_version"):
            raise RuntimeError("Skin is not installed")
        if skin_id == "sl_classic" or current.get("protected") or (remote and remote.get("protected")):
            raise RuntimeError("Protected skins cannot be uninstalled")

        target = _join(_join(root, "skins"), str(skin_id))
        # Remove the complete package, including files no longer in the catalog.
        # Rename first so a partially deleted package cannot be discovered.
        retired = _free_transaction_path(_join(_join(root, 'skins'), '.removed_' + str(skin_id)))
        os.rename(target, retired)
        _remove_tree(retired)
        if _exists(retired):
            STATE['cleanup_warning'] = 'Uninstalled, but residual files remain: ' + retired

        STATE["action_message"] = (
            "Uninstalled " + str(current.get("name") or skin_id)
            + " | Target: " + _display_path(target)
        )
        STATE["skins"] = _build_status(
            STATE.get("catalog"), root, STATE.get("departurebox_version")
        )
        return True
    except Exception as e:
        STATE["action_error"] = str(e)
        return False

def refresh(use_remote=True):
    if not STATE.get("_repository_loaded"):
        _load_repository_settings()
        STATE["_repository_loaded"] = True

    root = find_departurebox_root()
    app_version = _revamped_marker(root)[0] if root else None

    catalog = _load_local_catalog()
    source = "local fallback" if catalog else "none"
    error = ""

    if use_remote:
        try:
            catalog = fetch_remote_catalog()
            source = "GitHub"
        except Exception as e:
            error = str(e)

    STATE["catalog"] = catalog
    STATE["catalog_source"] = source
    STATE["catalog_error"] = error
    STATE["departurebox_root"] = root
    STATE["departurebox_version"] = app_version
    STATE["skins"] = _build_status(catalog, root, app_version)
    return STATE

def find_departurebox_root():
    return _APP_ROOT

def _revamped_marker(root):
    version, marker = skinloader.find_version_marker(root)
    return version, skinloader.parse_version(version) if version else None

def _load_repository_settings():
    try:
        data = _read_json(REPOSITORY_SETTINGS)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    STATE['repository'] = str(data.get('repository', DEFAULT_REPOSITORY)).strip() or DEFAULT_REPOSITORY

def _save_repository_settings():
    with open(REPOSITORY_SETTINGS, 'w') as handle:
        handle.write(json.dumps({'repository': STATE.get('repository', DEFAULT_REPOSITORY)}))

_session = None

def _fetch_https_text(url):
    """Use the host request session, as the official loader does."""
    global _session
    if _session is None:
        try:
            from __main__ import requests
            _session = requests
        except ImportError:
            try:
                import ssl
                import adafruit_requests
                from __main__ import pool
                _session = adafruit_requests.Session(pool, ssl.create_default_context())
            except ImportError:
                # Desktop simulator environments without CircuitPython networking.
                import urllib.request
                response = urllib.request.urlopen(url, timeout=10)
                try:
                    if int(getattr(response, 'status', 200)) != 200:
                        raise RuntimeError('HTTP ' + str(response.status))
                    return response.read().decode('utf-8')
                finally:
                    response.close()
    response = _session.get(url, timeout=10)
    try:
        if int(response.status_code) != 200:
            raise RuntimeError('HTTP ' + str(response.status_code) + ': ' + str(url))
        return response.text
    finally:
        response.close()

def reconcile_installed_skins(changed_id):
    """Publish committed files to the selector and reload the active skin."""
    import functions
    skinloader.resync_skins()
    selected = functions.get_skin()
    if skinloader.renderer_manifest(selected) is None:
        skinloader.activate('list', splash=False, apply_defaults=True)
    elif selected == changed_id:
        skinloader.activate(selected, splash=False)


def installer_diagnostics():
    root = find_departurebox_root()
    rows = [('App root', _display_path(root)), ('App version', _revamped_marker(root)[0] or 'Missing'), ('Last action', STATE.get('action_message') or STATE.get('action_error') or 'None'), ('Cleanup', STATE.get('cleanup_warning') or 'No reported issues')]
    try:
        base = _join(root, 'skins')
        for sid in sorted(os.listdir(base)):
            path = _join(base, sid)
            if not _is_dir(path):
                continue
            leftovers = [name for name in os.listdir(path) if name.startswith(('.bak_', '.new_'))]
            if sid.startswith('.removed_') or leftovers:
                rows.append(('Transaction residue: ' + sid, ', '.join(leftovers) or 'Pending deletion'))
            elif installed_skin(root, sid):
                rows.append((sid, 'Manifest readable; ' + ('renderer present' if _exists(_join(path, 'renderer.py')) else 'renderer missing')))
    except Exception as exc:
        rows.append(('Scan error', str(exc)))
    return rows
