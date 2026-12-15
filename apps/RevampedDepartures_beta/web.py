import json
from css import page_css, _html_cls, tab_title
from web_interface import navbar
from dicts import language, flag as _flag_img, country_name
try:
    from skinloader import renderer_view_options, renderer_ui_profiles
except Exception:
    renderer_view_options = None
    renderer_ui_profiles = None

country_and_operators = {'se': [['sweden', 'Sweden regional'], ['sl', 'SL (Stockholm)'], ['vt', 'VT (Västtrafik)'], ['fe', 'Trafikverkets färjor'], ['sj', 'SJ (Trafikverket)'], ['otraf', 'Östgötatrafiken'], ['vastmanland', 'VL (Västmanlands län)'], ['dt', 'DT (Dalatrafik)'], ['jlt', 'JLT (Jönköpings län)'], ['krono', 'KRONO (Kronobergs länstrafik)'], ['ul', 'UL (Uppsala län)'], ['klt', 'KLT (Kalmar länstrafik)'], ['orebro', 'Länstrafiken Örebro'], ['xt', 'X-Trafik (Gävleborg)'], ['varm', 'Värmlandstrafik - Karlstadsbuss'], ['skane', 'Skånetrafiken'], ['norrbotten', 'Norrbotten'], ['dintur', 'DinTur (Västernorrland)'], ['sormland', 'Sörmland (Endast tidtabell)']], 'dk': [['kb', 'Scheduled'], ['dk_rt', 'Real-time (experimental)']], 'lu': [['all', 'All of Luxembourg']], 'no': [['no', 'Entur (entire Norway)']], 'fi': [['all', 'All of Finland'], ['hsl', 'HSL']], 'cr': [['za', 'ZET (Zagreb)']], 'bg': [['so', 'Sofia']], 'jp': [['tokyo', 'Tokyo']], 'nl': [['all', 'Countrywide'], ['ns', 'Nederlandse Spoorwegen']], 'ch': [['ch', 'Switzerland'], ['sbb', 'SBB']], 'fr': [['sncf', 'SNCF'], ['idfm', 'IDFM (Paris)'], ['ilevia', 'Ilévia'], ['met', 'Le MET']], 'lt': [['vil', 'Vilnius']], 'be': [['sncb', 'SNCB'], ['stib', 'STIB'], ['delijn', 'De Lijn']], 'uk': [['lo', 'Tfl (London)'], ['nr', 'National Rail']], 'hu': [['bu', 'Budapest']], 'us': [['nyc_subway', 'NYC Subway'], ['nyc_lirr', 'Long Island Rail Road'], ['nyc_mnr', 'Metro-North Railroad'], ['nyc_bus_bx', 'MTA Bus - Bronx'], ['nyc_bus_b', 'MTA Bus - Brooklyn'], ['nyc_bus_m', 'MTA Bus - Manhattan'], ['nyc_bus_q', 'MTA Bus - Queens'], ['nyc_bus_si', 'MTA Bus - Staten Island'], ['nyc_bus_co', 'MTA Bus Company'], ['boston', 'Boston (MBTA)'], ['minneapolis', 'Minneapolis-St Paul (Metro Transit)'], ['denver', 'Denver (RTD)']], 'au': [['brisbane', 'Brisbane / South East Queensland (Translink)'], ['adelaide', 'Adelaide Metro']], 'cz': [['pr', 'Prague (PID)']], 'it': [['ro', 'Rome']], 'pt': [['carris', 'Carris']], 'pl': [['wa', 'Warsaw'], ['kr', 'Krakow'], ['kr_bus', 'Krakow buses'], ['kr_tram', 'Krakow trams'], ['wa_tram', 'Warszawa Tram'], ['plk', 'PLK']], 'ro': [['bu', 'Bucharest']], 'at': [['wl', 'Vienna']], 'es': [['barcelona', 'Barcelona (AMB)'], ['renfe', 'Renfe Cercanías (commuter trains, all of Spain)']], 'ie': [['all', 'All real-time operators']], 'de': [['local', 'Germany (gtfs.de)'], ['db_trains', 'DB-trains (Deutsche Bahn)'], ['db', 'DB (all of Germany, trains and buses)'], ['be', 'Berlin (Unofficial API)'], ['vbb', 'VBB/BVG (Berlin-Brandenburg)'], ['vrr', 'VRR (Rhein-Ruhr)'], ['kvv', 'KVV (Karlsruhe)'], ['rmv', 'RMV (Frankfurt)'], ['hochbahn', 'HVV (Hamburg etc.)'], ['vrn', 'VRN (Rhein-Neckar)'], ['vbn', 'VBN (Bremen-Niedersachsen)'], ['vvo', 'VVO (Dresden)'], ['bsvg', 'BSVG (Braunschweig)'], ['gvh', 'ÜSTRA-GVH (Hannover)'], ['vag', 'VAG/VGN (Bayern)']]}
# Keep the bundled catalogue as a minimum, even if an older data file is present.
try:
    with open("operators.json", "rb") as _operators_file:
        _catalogue = json.loads(_operators_file.read().decode("utf-8"))["operators"]
    for _country, _entries in _catalogue.items():
        if not isinstance(_country, str) or not isinstance(_entries, list):
            continue
        _target = country_and_operators.setdefault(_country, [])
        for _entry in _entries:
            if not isinstance(_entry, (list, tuple)) or len(_entry) != 2 or not isinstance(_entry[0], str) or not isinstance(_entry[1], str):
                continue
            for _index, _existing in enumerate(_target):
                if _existing[0] == _entry[0]:
                    _target[_index] = list(_entry)
                    break
            else:
                _target.append(list(_entry))
    del _catalogue
    print("RevampedDepartures operator catalogue: merged operators.json")
except Exception as _error:
    print("RevampedDepartures operator catalogue: using bundled entries:", _error)
print("RevampedDepartures operators:", len(country_and_operators), "countries,", sum(len(_entries) for _entries in country_and_operators.values()), "operators")

def _opt(val, cur, label):
    s = " selected" if str(val) == str(cur) else ""
    return "<option value='" + str(val) + "'" + s + ">" + label + "</option>"

def _chk(name, val, url, label):
    c = " checked" if int(val) else ""
    return ('<div class="toggle-row"><label for="' + name + '" class="toggle-label">' + label + '</label>'
            '<label class="switch"><input type="checkbox" id="' + name + '" data-u="' + url + '"' + c + '><span class="slider"></span></label></div>')

def _traffic_chip(name, val, url, label):
    c = ' checked' if int(val) else ''
    return ('<input type="checkbox" class="btn-check traffic-check" id="' + name + '" data-u="' + url + '"' + c + '>'
            '<label class="traffic-chip" for="' + name + '">' + label + '</label>')

PAGE_TPL = """<!DOCTYPE html>
<html{HTML_CLASS}><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}</title><style>{CSS}.advanced-table{border-collapse:collapse}.advanced-table td{border-bottom:1px solid var(--border)}.advanced-table tr:last-child td{border-bottom:1px solid var(--border)}.advanced-button-row{padding:10px 0;border-bottom:1px solid var(--border)}.advanced-toggle-row.toggle-row{border-bottom:1px solid var(--border)}.advanced-toggle-row.toggle-row:last-child{border-bottom:1px solid var(--border)}.advanced-group{margin-top:10px;padding:10px 12px;border:1px solid var(--border);border-radius:var(--r);background:var(--surface2)}.advanced-group>summary{display:flex;align-items:center;justify-content:space-between}.advanced-group>summary::after{content:"▾"}.advanced-group[open]>summary::after{content:"▴"}.advanced-group[open]>summary{padding-bottom:10px;border-bottom:1px solid var(--border);margin-bottom:0}.advanced-group .advanced-table:last-child tr:last-child td{border-bottom:none}.advanced-group .toggle-row:last-child{border-bottom:none}.advanced-scroll-label{margin:0;font-size:.85rem;color:var(--text);text-transform:none;letter-spacing:0;font-weight:500}</style></head><body>
{NAVBAR}
<div class="page">
<div class="card">
<div class="section-title">Station selection</div>
{STATION_SELECTION_MODE}
<div class="form-row" style="margin-top:12px">
<div class="dropdown" id="opdd"><button type="button" class="dropbtn" id="opbtn" {OPBTN_PULSE} onclick="toggleDropdown(event)">{COUNTRY_FLAG} {OPERATOR} &#9660;</button>
<div class="dropdown-content" style="max-height:65vh;overflow-y:auto;max-width:85vw">{COMBINED_LIST}</div></div>
<div id="screenbtns" style="{SCREEN_BTN_DISP}display:flex;align-items:center;gap:6px">
<span style="font-size:.68rem;color:var(--muted);text-transform:uppercase;letter-spacing:.5px">Editing</span>
{SCREEN_BUTTONS}
</div>
<div class="col" style="min-width:150px">
<select id="newstation" class="form-control" name="newstation" data-p="newstation" data-e="change" {RESULT_DIS} {RESULT_STYLE} onchange="this.style.animation=''">{RESULTS}</select>
</div>
</div>
<div class="form-row" style="margin-top:10px">
<div class="col">
<input type="text" id="sstring" class="form-control" name="sstring" placeholder="{STATION_PH}" {SEARCH_DIS} {SSTRING_PULSE} onkeydown="if(event.key==='Enter'){event.preventDefault();doSearch()}">
</div>
<button type="button" class="btn" id="searchbtn" onclick="doSearch()" {SEARCH_DIS}>{T_SEARCH}</button>
</div>
</div>
<div class="card">
<div class="section-title">Departures</div>
<label class="control-label" style="margin-bottom:6px">Traffic</label>
<div class="traffic-chips">
{METRO_SECTION}
{TRAIN_CHK}
{TRAM_SECTION}
{BUS_SECTION}
{SHIP_SECTION}
</div>
<div style="border-top:1px solid var(--border);margin:12px 0"></div>
<div class="form-row">
<div class="col">
<label for="show_lines">Specific lines</label>
<input type="text" id="show_lines" class="form-control" placeholder="{SHOW_LINES_VAL}" data-p="show_lines" data-e="blur">
</div>
<div class="col">{DIRECTION_SECTION}</div>
</div>
<div class="toggle-row" style="border-bottom:none"><label for="offset" class="toggle-label">{T_HIDE_DEPARTURES}</label>
<div style="display:flex;align-items:center;gap:7px"><input type="number" id="offset" name="offset" class="form-control" min="0" max="30" step="1" value="{OFFSET_VALUE}" data-p="offset" data-e="change" style="width:82px"><span style="color:var(--muted)">mins</span></div></div>
{SL_SECTION}
</div>
<div class="card">
{SKIN_CHK}
<div id="view-size-warning" style="display:none;margin:8px 0 0;color:#d99;font-size:.78rem"></div>
{SCROLL_SECTION}
{DEVIATIONS_SECTION}
{CUSTOM_SCROLL_HTML}
{CLOCK_INLINE_HTML}
{VIEW_COLOR_TOGGLES}
{LIST_ICONS_CARD}
{PORTED_SKIN_OPTIONS}
</div>
<div class="card"><details>
<summary>{T_ADVANCED}</summary>
{BUTTON_MODE_CHK}
<details class="advanced-group"><summary>Screen</summary>
<table class="advanced-table">
<tr><td><b>{T_TONE}</b></td><td><div style="display:flex;gap:10px">{TONE_SWATCHES}</div></td></tr>
</table>
{SHOW_STATION_CHK}
{RT_INDICATOR_CHK}
{SLEEP_CHK}
{SCREEN_ACTIONS}
<table class="advanced-table">
<tr><td><b>{T_NO_MORE_DEP}</b></td><td><input type="text" id="no_more_departures" class="form-control" style="width:160px;display:inline" placeholder="{NO_MORE_DEP_VAL}" data-p="no_more_departures" data-e="blur" data-enc="1"></td></tr>
</table>
</details>
<details class="advanced-group"><summary>Formatting</summary>
<div class="grp" style="padding-top:10px">
<div class="form-row">{CLOCKTIME_CHK}<div class="col">
<label for="maxdest">{T_NO_DEPARTURES}</label>
<select id="maxdest" name="maxdest" class="form-control" data-p="maxdest" data-e="change"{MAXDEST_DISABLED}>{MAXDEST_OPTIONS}</select>
</div></div></div>
<table class="advanced-table">
<tr><td><b>{T_LINE_LENGTH}</b></td><td><input type="text" id="line_length" class="form-control" style="width:80px;display:inline" placeholder="{LINE_LENGTH_VAL}" data-p="line_length" data-e="blur"><br><small>{T_LINE_LENGTH_HELP}</small></td></tr>
</table>
<table class="advanced-table">
<tr><td><b>Strip from destination</b></td><td><input type="text" id="strip_dest" class="form-control" style="width:160px;display:inline" placeholder="{STRIP_DEST_VAL}" data-p="strip_dest" data-e="blur" data-enc="1"></td></tr>
<tr><td><b>Dest. abbreviations</b></td><td><input type="text" id="dest_abbrev" class="form-control" style="width:160px;display:inline" value="{DEST_ABBREV_VAL}" data-p="dest_abbrev" data-e="blur" data-enc="1"></td></tr>
<tr><td><b>{T_MINS}</b></td><td><input type="text" id="mins" class="form-control" style="width:160px;display:inline" value="{MINS_VAL}" data-p="mins" data-e="blur" data-enc="1"></td></tr>
<tr><td><b>Now text</b></td><td>{NOW_STYLE_SEG}<br><input type="text" id="now_text" class="form-control" style="width:160px;display:inline;margin-top:5px" value="{NOW_TEXT_VAL}" data-p="now_text" data-e="blur" data-enc="1"{NOW_DISABLED}></td></tr>
</table>
{XS_LINE_ID_CHK}
</details>
<details class="advanced-group"><summary>Connections</summary>
{CONNECTION_OPTIONS}
{DNS_SECTION}
</details>
<details class="advanced-group" id="developer-settings"><summary>Developer</summary>
{DEVELOPER_OPTIONS}
<div class="toggle-row" style="display:block"><label class="toggle-label" for="latest-error">Latest error code</label><pre id="latest-error" style="white-space:pre-wrap;overflow-wrap:anywhere;max-height:160px;overflow:auto;font-size:.78rem;margin:6px 0 0">{LATEST_ERROR}</pre></div>
</details>
<div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border);display:flex;justify-content:center"><a href="/skinstore" class="btn btn-ghost btn-sm" style="text-align:center;text-decoration:none">Download skins</a></div>
</details></div>
<button type="button" class="btn btn-full" data-u="/?save=true">{T_SAVE}</button>
<div style="text-align:center;margin-top:14px"><small>For support, visit <a href="https://shop.t-skylt.se/">T-Skylt.se</a><br>Unofficial app by B.WW. See <a href="https://github.com/walsariewolffbob/matrixbox">GitHub</a></small></div>
<div id="opsdata" style="display:none">{OPS_JSON}</div>
<div id="stndata" style="display:none">{STN_JSON}</div>
<script>
var OPS=JSON.parse(document.getElementById('opsdata').textContent);var STN=JSON.parse(document.getElementById('stndata').textContent);
var selectedStation=String({SELECTED_STATION});
var nightBusPreference={NIGHT_BUS_PREFERENCE};
function updatePortedControls(){
var st=STN[selectedStation],swiss=!!(st&&(String(st.co).toLowerCase()==='ch'||String(st.op).toLowerCase()==='sl'));
var vb=document.getElementById('vbz_color');
if(vb){vb.style.opacity=swiss?'1':'.35';vb.querySelectorAll('button').forEach(function(b){b.disabled=!swiss;b.classList.toggle('on',b.dataset.v===(swiss?vb.dataset.preference:'0'));});}
var skin=document.getElementById('skin'),mode=skin?String(skin.value):{ACTIVE_SKIN};
document.querySelectorAll('.dest-scroll-option').forEach(function(row){var c=(VIEW_PROFILES[mode]||{}).controls||{};row.style.display=c.long_destinations&&((row.dataset.placement==='card')===!!c.line_minute_colour)?'':'none';var sc=row.querySelector('.seg');sc.querySelectorAll('button').forEach(function(b){b.disabled=false;b.classList.toggle('on',b.dataset.v===sc.dataset.preference);});});
}
function setPortedOption(el){
if(el.disabled)return;var p=el.parentNode,v=el.dataset.v;
fetch('/?'+p.id+'='+encodeURIComponent(v)).then(function(r){if(!r.ok)return;p.dataset.preference=v;p.querySelectorAll('button').forEach(function(b){b.classList.toggle('on',b.dataset.v===v);});updatePortedControls();});
}
function updateNightBusHighlight(){
updatePortedControls();
var nh=document.getElementById('night-bus-highlight');if(!nh)return;
var st=STN[selectedStation],enabled=!!(st&&String(st.op).toLowerCase()==='sl');
nh.style.opacity=enabled?'1':'.35';
nh.querySelectorAll('button').forEach(function(b){b.disabled=!enabled;b.classList.toggle('on',b.dataset.v===String(enabled?nightBusPreference:0));});
}
function toggleDropdown(e){e.stopPropagation();var dd=document.getElementById('opdd');dd.classList.toggle('open');if(dd.classList.contains('open')){var st=STN[selectedStation];if(st&&st.co)pickC(st.co.toLowerCase());}}
document.addEventListener('click',function(e){var dd=document.getElementById('opdd');if(dd&&!dd.contains(e.target))dd.classList.remove('open');});
function pickScr(n){fetch('/?screen='+n);var d=STN[n];if(!d)return;selectedStation=String(n);updateNightBusHighlight();document.querySelectorAll('.scr-btn').forEach(function(b){b.classList.toggle('act',b.textContent==String(n));});var co=d.co,op=d.op.toLowerCase();var el=document.querySelector('.dd-grid [data-c="'+co+'"]');var f=el?(el.tagName==='IMG'?el.outerHTML.replace(/dd-sel/g,''):el.dataset.c.toUpperCase())+' ':'';var nm=d.op?d.op.toUpperCase():'OPERATOR';var ops=OPS[co]||[];for(var i=0;i<ops.length;i++){if(ops[i][0]===op){nm=ops[i][1];break;}}document.getElementById('opbtn').innerHTML=f;document.getElementById('opbtn').appendChild(document.createTextNode(nm+' ▼'));document.getElementById('sstring').placeholder=d.ms||'';var cb={METRO:d.M,BUS:d.B,TRAIN:d.T,TRAM:d.R,SHIP:d.S,r:d.r,g:d.g,b:d.b};for(var k in cb){var e=document.getElementById(k);if(e)e.checked=!!cb[k];}var sl=document.getElementById('slsection');if(sl)sl.style.display=op==='sl'?'':'none';var nb=document.getElementById('night_buses');if(nb)nb.checked=!!d.bo;var nbr=document.getElementById('night-buses-row');if(nbr)nbr.style.display=d.B?'':'none';var nbs=document.getElementById('night-buses-separator');if(nbs)nbs.style.display=d.B?'':'none';var mfr=document.getElementById('metro-filter-row');if(mfr)mfr.style.display=d.M?'':'none';var mfs=document.getElementById('metro-filter-separator');if(mfs)mfs.style.display=d.M?'':'none';var of2=document.getElementById('offset');if(of2)of2.value=d.of;var di=document.getElementById('direction');if(di)di.value=d.di;}
function pickC(c){var d=document.getElementById('ddops');d.innerHTML='';var ops=OPS[c]||[];for(var i=0;i<ops.length;i++){var a=document.createElement('a');a.href='#';a.textContent=ops[i][1];a.style.whiteSpace="normal";(function(cc,code,name){a.onclick=function(e){e.preventDefault();chCO(cc,code,name);return false;};})(c,ops[i][0],ops[i][1]);d.appendChild(a);}document.querySelectorAll('.dd-grid [data-c]').forEach(function(im){im.classList.toggle('dd-sel',im.dataset.c===c);});}
function chCO(c,o,n){fetch('/?country='+c+'&operator='+o);if(STN[selectedStation]){STN[selectedStation].op=o;STN[selectedStation].co=c;}updateNightBusHighlight();var el=document.querySelector('.dd-grid [data-c="'+c+'"');var f='';if(el)f=(el.tagName==='IMG'?el.outerHTML.replace(/dd-sel/g,''):el.dataset.c.toUpperCase())+' ';document.getElementById('opbtn').innerHTML=f;document.getElementById('opbtn').appendChild(document.createTextNode(n+' ▼'));document.getElementById('opbtn').style.animation='';document.getElementById('sstring').style.animation='guide-pulse 2.5s ease-in-out infinite';var sl=document.getElementById('slsection');if(sl)sl.style.display=o==='sl'?'':'none';document.getElementById('opdd').classList.remove('open');}
function doSearch(){var s=document.getElementById('sstring').value;if(!s)return;var b=document.getElementById('searchbtn');b.disabled=true;b.innerHTML='<span class="spin"></span>';fetch('/search?sstring='+encodeURIComponent(s)).then(function(r){return r.text();}).then(function(h){var sel=document.getElementById('newstation');sel.innerHTML=h;sel.disabled=false;sel.style.borderColor='#ff6060';sel.style.animation='guide-pulse 2.5s ease-in-out infinite';document.getElementById('sstring').style.animation='';b.disabled=false;b.textContent='{T_SEARCH}';}).catch(function(){b.disabled=false;b.textContent='{T_SEARCH}';});}

function setStationSelectionMode(v,el){
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');
fetch('/?station_selection_mode='+encodeURIComponent(v)).then(function(){location.reload();});
}
function setLongDestinations(v,el){if(el.disabled)return;var controls=document.querySelectorAll('.dest-scroll-option .seg');controls.forEach(function(p){p.querySelectorAll('button').forEach(function(b){b.disabled=true;});});fetch('/?dest_scroll='+v).then(function(r){if(r.ok)controls.forEach(function(p){p.dataset.preference=String(v);});}).catch(function(){}).then(updatePortedControls);}
function setFont(v,el){fetch('/?font_size='+v).then(function(){location.reload();});var bs=el.parentNode.querySelectorAll('button');bs.forEach(function(b){b.classList.remove('on');});el.classList.add('on');}
function setColor(v,el){fetch('/?color='+v);el.parentNode.querySelectorAll('.color-swatch-btn').forEach(function(b){b.classList.remove('active');});el.classList.add('active');}
function updateScrollPositionOptions(c){
var sel=document.getElementById('custom_scroll_position');if(!sel)return;
var opts=c.scroll_position_options||[[0,'After departures'],[1,'Before departures'],[2,'After first departure']];
var current=String(sel.value),found=false;sel.innerHTML='';
opts.forEach(function(item){var o=document.createElement('option');o.value=String(item[0]);o.textContent=String(item[1]);if(o.value===current){o.selected=true;found=true;}sel.appendChild(o);});
if(!found&&sel.options.length)sel.selectedIndex=0;
}
function updateScrollControls(){
var lm=document.getElementById('skin'),mode=lm?String(lm.value):'',p=VIEW_PROFILES[mode]||{},c=p.controls||{};
var seg=document.getElementById('dlr-scroll-mode'),active=seg?seg.querySelector('button.on'):null,isCustom=!!(active&&active.textContent==='Custom'),isDisruptions=!!(active&&active.textContent==='Disruptions');
var supported=!!c.scroll_text,selector=!!c.scroll_selector,position=!!c.scroll_position;
var positionModes=c.scroll_position_modes||['custom'];
var positionEnabled=(isCustom&&positionModes.indexOf('custom')>=0)||(isDisruptions&&positionModes.indexOf('disruptions')>=0);
var delayEnabled=isDisruptions||(!!c.message_interval_custom&&isCustom);
var tr=document.getElementById('custom-scroll-text-row'),ti=document.getElementById('custom_scroll_text');
var dr=document.getElementById('dlr-scroll-delay-row'),di=document.getElementById('dlr_scroll_delay');
var pr=document.getElementById('custom-scroll-position-row'),pi=document.getElementById('custom_scroll_position');
var sr=document.getElementById('custom-scroll-show-row');
if(seg)seg.parentNode.style.display=(supported&&selector)?'':'none';
if(sr)sr.style.display='none';
if(tr)tr.style.opacity=(!c.custom_text_requires_custom_mode||isCustom)?'1':'.35';
if(dr){dr.style.display=c.message_interval?'':'none';dr.style.opacity=delayEnabled?'1':'.35';}
if(pr){pr.style.display=position?'':'none';pr.style.opacity=positionEnabled?'1':'.35';}
if(ti)ti.disabled=!!c.custom_text_requires_custom_mode&&!isCustom;
if(di)di.disabled=!!c.message_interval&&!delayEnabled;
if(pi)pi.disabled=position&&!positionEnabled;
}
function updateListScrollControls(){
var seg=document.getElementById('list-scroll-mode'),active=seg?seg.querySelector('button.on'):null;
var custom=!!(active&&active.getAttribute('data-mode')==='custom');
var tr=document.getElementById('list-scroll-text-row'),ti=document.getElementById('list_custom_scroll_text');
if(tr)tr.style.opacity=custom?'1':'.35';if(ti)ti.disabled=!custom;
}
function setListScrollMode(v,el){
fetch('/?list_scroll_content='+encodeURIComponent(v)).then(function(r){
if(!r.ok)return;
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');updateListScrollControls();
});
}
function setDlrScrollMode(v,el){
fetch('/?dlr_scroll_content='+encodeURIComponent(v));
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');updateScrollControls();
}
function setListLineDisplay(v,el){
fetch('/?list_line_display='+encodeURIComponent(v));
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');
}
function setNightBusHighlight(v,el){
if(el.disabled)return;
fetch('/?night_bus_highlight='+encodeURIComponent(v)).then(function(r){
if(r.ok){nightBusPreference=Number(v);updateNightBusHighlight();}
});
}
function applyButtonViewLock(v){
var lm=document.getElementById('skin');
if(lm){
var combined=document.getElementById('station-selection-mode');
var cb=combined&&combined.querySelector('button.on');
var combinedLocked=!!(cb&&cb.textContent==='Combined list');
var locked=combinedLocked;
lm.disabled=locked;
lm.style.opacity=locked?'.35':'1';
}
}
function setButtonMode(v,el){
fetch('/?button_mode='+encodeURIComponent(v)).then(function(r){
if(!r.ok)return;
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');
applyButtonViewLock(v);
});
}
function setLongButtonMode(v,el){
fetch('/?long_button_mode='+encodeURIComponent(v)).then(function(r){
if(!r.ok)return;
var p=el.parentNode;if(p)p.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});
el.classList.add('on');
});
}
var VIEW_PROFILES={VIEW_PROFILES_JSON};
var MINUTE_DEFAULTS={MINUTE_DEFAULTS_JSON};
function setNowStyle(v,el){
var p=el.parentNode,bs=p.querySelectorAll('button');
if(el.disabled||el.classList.contains('on'))return;
bs.forEach(function(b){b.disabled=true;});
fetch('/?now_style='+v).then(function(r){if(r.ok){bs.forEach(function(b){b.classList.toggle('on',b===el);});document.getElementById('now_text').disabled=v==='blank';}}).catch(function(){}).then(function(){bs.forEach(function(b){b.disabled=false;});});
}
function applyMinuteDefault(mode){
var m=document.getElementById('mins');if(m)m.value=MINUTE_DEFAULTS[mode]||' min';
}
var DISPLAY_SIZE='{DISPLAY_SIZE}';
function applyViewProfile(mode){
var p=VIEW_PROFILES[String(mode)]||{},c=p.controls||{},d=p.defaults||{};
applyMinuteDefault(String(mode));
var setDisplay=function(id,on){var e=document.getElementById(id);if(e)e.style.display=on?'':'none';};
setDisplay('custom-scroll-section',!!c.scroll_text);
setDisplay('list-scroll-section',String(mode)==='list');
setDisplay('list-font-section',String(mode)==='list');
setDisplay('list-icons-section',!!c.icons);
setDisplay('custom-scroll-position-row',!!c.scroll_position);
setDisplay('custom-scroll-position-separator',!!c.scroll_position);
setDisplay('dlr-scroll-delay-row',!!c.message_interval);
setDisplay('classic-scroll-speed-section',!!c.scroll_speed);
setDisplay('clock-list-section',!!c.clock);
setDisplay('clock-list-extra',!!c.clock_extra);
setDisplay('clock-list-color-separator',!!c.clock_extra);
setDisplay('view-colour-section',!!c.line_minute_colour);
['ubahn_now_behaviour','ubahn_countdown_style','ubahn_layout','vbz_color','dsa_layout'].forEach(function(k){setDisplay('skin-option-'+k,!!c[k]&&(k!=='ubahn_layout'||DISPLAY_SIZE.split('x')[1]==='32'));});
var wz=document.getElementById('view-size-warning'),sz=DISPLAY_SIZE,opt=p.optimized_display_sizes||[];if(wz){var ok=!opt.length||opt.indexOf(sz)>=0;wz.style.display=ok?'none':'';wz.textContent=ok?'':('Warning: '+p.name+' is not optimized for '+sz+'. Optimized for: '+opt.join(', '));}
var md=document.getElementById('maxdest');if(md&&p.departure_count){md.value=String(p.departure_count);md.disabled=false;}
var di=document.getElementById('dlr_scroll_delay');if(di&&d.dlr_scroll_delay!==undefined)di.value=String(d.dlr_scroll_delay);
var lc=document.getElementById('LISTCOLOR');if(lc&&d.listcolor!==undefined)lc.checked=!!Number(d.listcolor);
var lt=document.getElementById('LISTCOLOR_TIME');if(lt&&d.listcolor_time!==undefined)lt.checked=!!Number(d.listcolor_time);
var ct=document.getElementById('clocktime');if(ct&&d.clocktime!==undefined)ct.value=String(d.clocktime);
if(d.night_bus_highlight!==undefined)nightBusPreference=Number(d.night_bus_highlight);
updateNightBusHighlight();
var lds=document.getElementById('list-line-display');if(lds&&d.list_line_display!==undefined){lds.querySelectorAll('button').forEach(function(b){b.classList.remove('on');});var lb=lds.querySelector('button[data-v="'+String(d.list_line_display)+'"]');if(lb)lb.classList.add('on');}
updateScrollPositionOptions(c);
updateScrollControls();
}
document.querySelectorAll('[data-u],[data-p]').forEach(function(el){
el.addEventListener(el.dataset.e||'click',function(ev){
var u=el.dataset.u;
if(u&&el.type==='checkbox'&&['show_station','show_msgs','sleep','rt_indicator','list_icons','crowd_icons','platform'].indexOf(u.split('?').pop().split('=')[0])>=0){u+='&on='+(el.checked?'1':'0');}
if(!u){var v=ev.target.value.replace(/#/g,'%23');if(el.dataset.enc)v=encodeURIComponent(v);u='/?'+el.dataset.p+'='+v;}
fetch(u,{method:'GET'}).then(function(r){if(el.id==='dk_api_key'){if(!r.ok){el.setCustomValidity('Invalid API key');el.reportValidity();}else{el.setCustomValidity('');}}if(el.id==='data_server'){if(!r.ok){el.setCustomValidity('Invalid data server');el.reportValidity();}else{el.setCustomValidity('');if(el.value.trim().toLowerCase()==='default')el.value='data.t-skylt.se:90';}}}).catch(function(){if(el.id==='data_server'){el.setCustomValidity('Could not update data server');el.reportValidity();}});
if(el.id==='BUS'){var show=ev.target.checked;var nbr=document.getElementById('night-buses-row');if(nbr)nbr.style.display=show?'':'none';var nbs=document.getElementById('night-buses-separator');if(nbs)nbs.style.display=show?'':'none';}
if(el.id==='METRO'){var show=ev.target.checked;var mfr=document.getElementById('metro-filter-row');if(mfr)mfr.style.display=show?'':'none';var mfs=document.getElementById('metro-filter-separator');if(mfs)mfs.style.display=show?'':'none';}
if(el.id==='skin'){applyViewProfile(String(ev.target.value));}
});});
updateScrollControls();
updateListScrollControls();
updateNightBusHighlight();
applyButtonViewLock({BUTTON_MODE_VALUE});
var developer=document.getElementById('developer-settings'),errorPoll;
function updateLatestError(){fetch('/latest-error',{cache:'no-store'}).then(function(r){if(r.ok)return r.text();}).then(function(t){if(typeof t==='string')document.getElementById('latest-error').textContent=t;}).catch(function(){});}
developer.addEventListener('toggle',function(){clearInterval(errorPoll);if(developer.open){updateLatestError();errorPoll=setInterval(updateLatestError,3000);}});
</script>
</div></body></html>"""

_PARTS = []
_tpl_pos = 0
_tpl_last = 0
while _tpl_pos < len(PAGE_TPL):
    _i = PAGE_TPL.find('{', _tpl_pos)
    if _i < 0: break
    _j = PAGE_TPL.find('}', _i + 1)
    if _j < 0: break
    _k = PAGE_TPL[_i+1:_j]
    _ok = len(_k) > 0
    if _ok:
        for _c in _k:
            if _c != '_' and not ('A' <= _c <= 'Z'):
                _ok = False
                break
    if _ok:
        _PARTS.append((PAGE_TPL[_tpl_last:_i], _k))
        _tpl_last = _j + 1
        _tpl_pos = _j + 1
    else:
        _tpl_pos = _i + 1
_PARTS.append((PAGE_TPL[_tpl_last:], ""))

def html():
    import varinit, functions
    num = varinit.screen_selector
    s = varinit.settings
    stn = s["stations"][num]
    lg = s["language"]
    T = language[lg]["settings"]
    D = language[lg]["display"]
    connected = functions.wifi.radio.connected
    co = stn["country"].lower()
    op_code = stn["operator"].upper()
    op = op_code
    for _op_code, _op_label in country_and_operators.get(co, []):
        if _op_code == stn["operator"].lower():
            op = _op_label
            break
    if not op: op = T["operator"]
    if_long = varinit.if_long

    dns_html = ""
    if getattr(varinit, "dns", False):
        dns_html = ''.join([
            '<div class="section-title" style="margin-top:12px">DNS</div>',
            '<form action="/setdns" method="POST"><table>',
            '<tr><td><label>IP</label></td><td><input type="text" id="ip" class="form-control" name="ip" required></td></tr>',
            '<tr><td><label>Netmask</label></td><td><input type="text" id="netmask" class="form-control" name="netmask" required></td></tr>',
            '<tr><td><label>Gateway</label></td><td><input type="text" id="gateway" class="form-control" name="gateway" required></td></tr>',
            '<tr><td><label>DNS (', T["not_required"], ')</label></td><td><input type="text" id="dns_input" class="form-control" name="dns"></td></tr>',
            '</table>',
            '<div class="action-row" style="margin-top:8px">',
            '<button type="submit" class="btn btn-sm">', T["save"], '</button>',
            '<button type="button" class="btn btn-sm btn-danger" onclick="location.href=\'/setdns?clear=true\'">', T["clear"], '</button>',
            '</div></form>'])

    country_flag = _flag_img(co)
    if not country_flag.startswith("<img "): country_flag = co.upper()

    _p = ["<div class='dd-grid' style='grid-template-columns:repeat(5, 29px);max-height:30vh;overflow-y:auto;padding:3px;box-sizing:content-box'>"]
    for c in country_and_operators:
        flag_html = _flag_img(c)
        label = country_name(c).replace("&", "&amp;").replace("'", "&#39;").replace('"', "&quot;").replace("<", "&lt;")
        if flag_html.startswith("<img "):
            _p.append(flag_html.replace("<img ", "<img title='" + label + "' alt='" + label + "' onclick=\"pickC('" + c + "')\" data-c='" + c + "' "))
        else:
            _p.append("<button type='button' title='" + label + "' data-c='" + c + "' onclick=\"pickC('" + c + "')\">" + c.upper() + "</button>")
    _p.append("</div><div class='dd-ops' id='ddops' style='max-height:35vh;overflow-y:auto'></div>")
    combined_list = "".join(_p)

    import json
    ops_json = "".join(c if ord(c) < 128 else "\\u{:04x}".format(ord(c)) for c in json.dumps(country_and_operators))

    _stn_data = {}
    _ns = 2 if if_long == 128 else 3
    for _i in range(1, _ns + 1):
        _si = str(_i)
        _st = s["stations"][_si]
        _stn_data[_si] = {"op": _st["operator"], "co": _st["country"],
            "ms": _st["mystation"],
            "M": int(_st["METRO"]), "B": int(_st["BUS"]),
            "T": int(_st["TRAIN"]), "R": int(_st["TRAM"]),
            "S": int(_st["SHIP"]),
            "r": int(_st["red"]), "g": int(_st["green"]), "b": int(_st["blue"]),
            "bo": int(_st["buses_option"]),
            "of": int(_st["offset"]), "di": int(_st["direction"])}
    stn_json = json.dumps(_stn_data)

    _station_selection_mode = int(s.get("station_selection_mode", 1 if int(s.get("multiple", 0)) else 0))
    if _station_selection_mode not in (0, 1):
        _station_selection_mode = 1 if int(s.get("multiple", 0)) else 0
    _combined_station_mode = _station_selection_mode == 1
    station_selection_html = ''.join([
        '<div style="margin-top:10px">',
        '<span class="seg" id="station-selection-mode" style="width:100%">',
        '<button type="button" onclick="setStationSelectionMode(0,this)" class="', ("on" if _station_selection_mode == 0 else ""), '">Single</button>',
        '<button type="button" onclick="setStationSelectionMode(1,this)" class="', ("on" if _station_selection_mode == 1 else ""), '">Combined list</button>',
        '</span></div>'
    ])
    if if_long > 128:
        try:
            _multi_cols = max(2, min(3, int(s.get("multi_station_columns", 3))))
        except:
            _multi_cols = 3
        station_selection_html += ''.join([
            '<div class="toggle-row" id="multi-station-columns-row" style="', ('' if _combined_station_mode else 'display:none;'), '">',
            '<label for="multi_station_columns" class="toggle-label">Columns</label>',
            '<select id="multi_station_columns" class="form-control" style="width:130px;display:inline" data-p="multi_station_columns" data-e="change">',
            _opt(2, _multi_cols, '2 stations'), _opt(3, _multi_cols, '3 stations'),
            '</select></div>'
        ])

    screen_btns = ""
    screen_btn_disp = ""
    if _station_selection_mode != 1:
        screen_btn_disp = "visibility:hidden;"
    ns = 2 if if_long == 128 else 3
    _p = []
    for i in range(1, ns + 1):
        _si = str(i)
        _cls = "scr-btn act" if _si == str(num) else "scr-btn"
        _p.append("<button class='" + _cls + "' type='button' title='Edit station " + _si + "' onclick=\"pickScr(" + _si + ")\">"+_si+"</button>")
    screen_btns = "".join(_p)

    search_dis = "" if connected else "disabled"
    station_ph = T["not_connected"] if not connected else stn["mystation"]

    result_dis = "disabled"
    result_style = ""
    if varinit.results:
        result_dis = ""
        result_style = "style='border-color:#ff6060;animation:guide-pulse 2.5s ease-in-out infinite'"

    _maxdest_value = 5 if _combined_station_mode else s["maxdest"]
    _p = []
    for i in range(1, 21):
        _p.append(_opt(i, _maxdest_value, str(i)))
    maxdest_opt = "".join(_p)
    maxdest_disabled = " disabled" if _combined_station_mode else ""

    metro_html = _traffic_chip('METRO', stn['METRO'], '/?type=metro', 'Metro')

    rc = " checked" if int(stn["red"]) else ""
    gc = " checked" if int(stn["green"]) else ""
    bc = " checked" if int(stn["blue"]) else ""
    sl_disp = "" if op_code == "SL" else "display:none;"
    _night_bus_show = "" if int(stn["BUS"]) else "display:none;"
    night_bus_html = ''.join([
        '<div id="night-buses-separator" style="border-top:1px solid var(--border);margin:12px 0;', _night_bus_show, '"></div>',
        '<div id="night-buses-row" style="', _night_bus_show, '">',
        _chk('night_buses', stn['buses_option'], '/?buses_option=1', T['only_nightbuses']),
        '</div>'
    ])
    devs_html = _chk("show_msgs", s["show_msgs"], "/?show_msgs=1", T["t_info"])
    _devs_show = "display:none;"
    devs_html = '<div id="disruption-msg-section" style="' + _devs_show + '"><div style="border-top:1px solid var(--border);margin:0"></div>' + devs_html + '</div>'
    _metro_filter_show = '' if int(stn['METRO']) else 'display:none;'
    sl_section = ''.join(['<div id="slsection" style="', sl_disp, '">',
        '<div id="metro-filter-separator" style="border-top:1px solid var(--border);margin:12px 0;', _metro_filter_show, '"></div>',
        '<div id="metro-filter-row" style="', _metro_filter_show, '">',
        '<label class="control-label" style="margin-bottom:6px">Metro lines</label>',
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px">',
        '<input type="checkbox" class="btn-check" id="r" name="red" data-u="/?line=red"', rc, '>',
        '<label class="line-chip" for="r"><span class="dot" style="background:#dc2626"></span>Red</label>',
        '<input type="checkbox" class="btn-check" id="g" name="green" data-u="/?line=green"', gc, '>',
        '<label class="line-chip" for="g"><span class="dot" style="background:#16a34a"></span>Green</label>',
        '<input type="checkbox" class="btn-check" id="b" name="blue" data-u="/?line=blue"', bc, '>',
        '<label class="line-chip" for="b"><span class="dot" style="background:#2563eb"></span>Blue</label>',
        '</div></div>', night_bus_html, '</div>',])

    bus_html = ""
    if op_code != "SJ":
        bus_html = _traffic_chip('BUS', stn['BUS'], '/?type=bus', 'Busses')

    train_html = _traffic_chip('TRAIN', stn['TRAIN'], '/?type=train', 'Trains')

    tram_html = ""
    if op_code != "SJ":
        tram_html = _traffic_chip('TRAM', stn['TRAM'], '/?type=tram', 'Light rail')

    ship_html = ""
    if op_code != "SJ":
        ship_html = _traffic_chip('SHIP', stn['SHIP'], '/?type=ship', 'Ferries')

    offset_value = max(0, min(30, int(stn.get('offset', 0))))

    dirs = [D["north_south"], D["north"], D["south"]]
    _p = ['<label class="control-label" for="direction">', T["direction"], '</label><select id="direction" name="direction" class="form-control" data-p="direction" data-e="change">']
    for i in range(3):
        _p.append(_opt(i, stn["direction"], dirs[i]))
    _p.append("</select>")
    dir_html = "".join(_p)

    scroll_html = ""
    if if_long == 128:
        _scroll_profile = {}
        try:
            if renderer_ui_profiles is not None:
                _scroll_profile = renderer_ui_profiles().get(str(s.get('skin', 'list')), {})
        except Exception:
            _scroll_profile = {}
        _scroll_show = "" if bool((_scroll_profile.get('controls', {}) or {}).get('scroll_speed', False)) else "display:none;"
        scroll_html = ''.join([
            '<div id="classic-scroll-speed-section" style="', _scroll_show, '">',
            '<div style="border-top:1px solid var(--border);margin:10px 0 0"></div>',
            '<div class="toggle-row"><label for="scroll" class="toggle-label">', T["scroll"], '</label>',
            '<select id="scroll" name="scroll" class="form-control" ',
            'style="width:auto;min-width:165px;margin-left:12px;display:inline-block" data-p="scroll" data-e="change">',
            _opt(0, s["scroll"], "Normal"), _opt(1, s["scroll"], T["low"]),
            '</select></div></div>'
        ])

    skin_html = '<div class="col"><label>View</label></div>' if if_long <= 64 else ""
    if if_long > 64:
        _view_options = ()
        _view_registry_ok = False
        try:
            if renderer_view_options is not None:
                _view_options = renderer_view_options()
                _view_registry_ok = True
        except Exception:
            _view_options = ()

        if _view_registry_ok:
            _display_size = str(int(varinit.display.width)) + "x" + str(int(varinit.display.height))
            _compatible_views = []
            for _view in _view_options:
                _manifest = _view.get('manifest', {}) or {}
                _supported = tuple(_manifest.get('supported_display_sizes') or ())
                if not _supported or _display_size in _supported:
                    _compatible_views.append(_view)
            _view_options = tuple(_compatible_views)
        else:
            _view_options = (
                {'id': 'list', 'name': 'List'},
            )

        if _view_options:
            _view_option_html = ''.join([
                _opt(_view['id'], s['skin'], _view['name']) for _view in _view_options
            ])
            skin_html = ''.join([
                '<div class="col"><label for="skin">View</label>',
                '<select id="skin" name="skin" class="form-control" data-p="skin" data-e="change"' + (" disabled style=\"opacity:.35\"" if _combined_station_mode else "") + '>',
                _view_option_html,
                '</select></div>'
            ])

    _view_mode_now = str(s.get('skin', 'list'))
    _view_profiles = {}
    try:
        if renderer_ui_profiles is not None:
            _view_profiles = renderer_ui_profiles()
    except Exception:
        _view_profiles = {}
    _active_profile = _view_profiles.get(str(_view_mode_now), {})
    _active_controls = _active_profile.get('controls', {}) or {}
    _active_defaults = _active_profile.get('defaults', {}) or {}
    _ported_option_html = []
    for key, label, default, choices in (
        ('ubahn_layout', 'Layout', 2, ((2, 'Classic (2 lines)'), (3, 'Updated (3 lines)'))),
        ('ubahn_now_behaviour', 'Now-behaviour', 0, ((0, 'Standard'), (1, 'Blink destination'))),
        ('ubahn_countdown_style', 'Minute marker', 0, ((0, 'Standard'), (1, 'in XX min'))),
        ('vbz_color', 'Line colors', 1, ((0, 'Classic'), (1, 'Color'))),
        ('dsa_layout', 'Layout', 1, ((1, 'Standard'), (2, 'Compact'))),
    ):
        if not any((profile.get('controls', {}) or {}).get(key) for profile in _view_profiles.values()):
            continue
        visible = '' if _active_controls.get(key) and (key != 'ubahn_layout' or int(varinit.display.height) == 32) else 'display:none;'
        preference = int(s.get(key, default))
        locked = key == 'vbz_color' and co != 'ch' and op_code != 'SL'
        effective = 0 if locked else preference
        _ported_option_html.append(''.join([
            '<div id="skin-option-', key, '" style="', visible, '">',
            '<div style="border-top:1px solid var(--border);margin:10px 0 0"></div>',
            '<div style="margin-top:10px"><label class="control-label" style="margin-bottom:6px">', label, '</label>',
            '<span class="seg" id="', key, '" data-preference="', str(preference), '" style="width:100%;opacity:', ('.35' if locked else '1'), '">',
            ''.join('<button type="button" data-v="' + str(value) + '" onclick="setPortedOption(this)" class="' + ('on' if value == effective else '') + '"' + (' disabled' if locked else '') + '>' + text + '</button>' for value, text in choices),
            '</span></div></div>'
        ]))

    _cs_show = "" if bool(_active_controls.get('scroll_text', False)) else "display:none;"
    _cs_pos_show = "" if bool(_active_controls.get('scroll_position', False)) else "display:none;"
    _cs_position_options = _active_controls.get('scroll_position_options') or (
        (0, 'After departures'),
        (1, 'Before departures'),
        (2, 'After first departure'),
    )
    _cs_position_option_html = ''.join([
        _opt(value, s.get('custom_scroll_position', 0), label)
        for value, label in _cs_position_options
    ])
    _cs_checked = " checked" if int(s.get("custom_scroll_show", 0)) else ""
    _cs_text = str(s.get("custom_scroll_text", ""))
    _cs_text = _cs_text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
    _scroll_content = "custom" if int(s.get("custom_scroll_show", 0)) else ("disruptions" if int(s.get("show_msgs", 0)) else "none")
    _scroll_custom_disabled = "" if (not bool(_active_controls.get('custom_text_requires_custom_mode', False)) or _scroll_content == "custom") else " disabled"
    _scroll_custom_opacity = "1" if (not bool(_active_controls.get('custom_text_requires_custom_mode', False)) or _scroll_content == "custom") else ".35"
    _scroll_position_modes = _active_controls.get('scroll_position_modes') or ('custom',)
    _scroll_position_enabled = _scroll_content in _scroll_position_modes
    _scroll_position_disabled = "" if _scroll_position_enabled else " disabled"
    _scroll_position_opacity = "1" if _scroll_position_enabled else ".35"
    _scroll_delay_enabled = (_scroll_content == "disruptions" or
                             (bool(_active_controls.get('message_interval_custom', False)) and _scroll_content == "custom"))
    _scroll_delay_disabled = "" if _scroll_delay_enabled else " disabled"
    _scroll_delay_opacity = "1" if _scroll_delay_enabled else ".35"
    custom_scroll_html = ''.join([
        '<div id="custom-scroll-section" style="', _cs_show, '">',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
        '<details><summary>&#9998; Scroll Text</summary>',

        '<div id="dlr-scroll-mode-row" style="', ("" if bool(_active_controls.get('scroll_text', False)) else "display:none;"), 'margin-bottom:10px">',
        '<span class="seg" id="dlr-scroll-mode" style="width:100%">',
        '<button type="button" onclick="setDlrScrollMode(\'none\',this)" class="', ("on" if _scroll_content == "none" else ""), '">None</button>',
        '<button type="button" onclick="setDlrScrollMode(\'disruptions\',this)" class="', ("on" if _scroll_content == "disruptions" else ""), '">Disruptions</button>',
        '<button type="button" onclick="setDlrScrollMode(\'custom\',this)" class="', ("on" if _scroll_content == "custom" else ""), '">Custom</button>',
        '</span></div>',

        '<div id="custom-scroll-text-row" style="opacity:', (_scroll_custom_opacity if bool(_active_controls.get('scroll_text', False)) else "1"), '">',
        '<label for="custom_scroll_text"><b>Text</b></label>',
        '<input type="text" id="custom_scroll_text" class="form-control" style="margin-top:5px" value="', _cs_text, '" ',
        'placeholder="Enter custom message" data-p="custom_scroll_text" data-e="blur" data-enc="1"',
        (_scroll_custom_disabled if bool(_active_controls.get('scroll_text', False)) else ""), '></div>',

        '<div style="border-top:1px solid var(--border);margin:10px 0 0"></div>',
        '<div id="dlr-scroll-delay-row" class="toggle-row" style="border-bottom:none;', ("" if bool(_active_controls.get('message_interval', False)) else "display:none;"), ';opacity:', _scroll_delay_opacity, '">',
        '<label for="dlr_scroll_delay" class="toggle-label">Message interval</label>',
        '<div style="display:flex;align-items:center;gap:7px"><input type="number" id="dlr_scroll_delay" class="form-control" min="1" max="300" step="1" value="', str(s.get("dlr_scroll_delay", 15)), '" data-p="dlr_scroll_delay" data-e="change" style="width:82px"',
        _scroll_delay_disabled, '><span style="color:var(--muted)">sec</span></div></div>',

        '<div id="custom-scroll-position-separator" style="border-top:1px solid var(--border);margin:0;', _cs_pos_show, '"></div>',
        '<div id="custom-scroll-position-row" class="toggle-row" style="border-bottom:none;', _cs_pos_show, ';opacity:', (_scroll_position_opacity if bool(_active_controls.get('scroll_position', False)) else "1"), '"><label for="custom_scroll_position" class="toggle-label">Position</label>',
        '<select id="custom_scroll_position" name="custom_scroll_position" class="form-control" ',
        'style="width:auto;min-width:165px;margin-left:12px;display:inline-block" data-p="custom_scroll_position" data-e="change"',
        (_scroll_position_disabled if bool(_active_controls.get('scroll_position', False)) else ""), '>',
        _cs_position_option_html,
        '</select></div>',
        '<div id="custom-scroll-show-row" style="display:none;">',
        '<div style="border-top:1px solid var(--border);margin:0"></div>',
        '<div class="toggle-row" style="border-bottom:none"><label for="CUSTOM_SCROLL_SHOW" class="toggle-label">Show custom scroll text</label>',
        '<label class="switch"><input type="checkbox" id="CUSTOM_SCROLL_SHOW" data-u="/?custom_scroll_show=switch"', _cs_checked, '><span class="slider"></span></label></div>',
        '</div>',
        '</details></div>'
    ])

    _list_scroll_content = "custom" if int(s.get("list_custom_scroll_show", 0)) else ("disruptions" if int(s.get("list_disruption_ticker", 0)) else "none")
    _list_text = str(s.get("list_custom_scroll_text", "")).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
    custom_scroll_html += ''.join([
        '<div id="list-scroll-section" style="', ("" if _view_mode_now == "list" else "display:none;"), '">',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
        '<details><summary>&#9998; Scroll Text</summary>',
        '<div style="margin-bottom:10px"><span class="seg" id="list-scroll-mode" style="width:100%">',
        ''.join(['<button type="button" data-mode="'+mode+'" onclick="setListScrollMode(\''+mode+'\',this)" class="'+('on' if _list_scroll_content == mode else '')+'">'+label+'</button>' for mode,label in (("none","None"),("disruptions","Disruptions"),("custom","Custom"))]),
        '</span></div>',
        '<div id="list-scroll-text-row" style="opacity:', ("1" if _list_scroll_content == "custom" else ".35"), '">',
        '<label for="list_custom_scroll_text"><b>Text</b></label>',
        '<input type="text" id="list_custom_scroll_text" class="form-control" style="margin-top:5px" value="', _list_text, '" ',
        'placeholder="Enter custom message" data-p="list_custom_scroll_text" data-e="blur" data-enc="1"',
        ('' if _list_scroll_content == "custom" else ' disabled'), '></div>',
        '</details></div>'
    ])

    clock_html = ''.join([
        '<div class="col">',
        '<label for="clocktime">', T["time_display_type"], '</label>',
        '<select id="clocktime" name="clocktime" class="form-control" data-p="clocktime" data-e="change">',
        _opt(0, s.get("clocktime", 0), T["time_display_dynamic"]),
        _opt(1, s.get("clocktime", 0), T["time_display_time"]),
        _opt(2, s.get("clocktime", 0), T["time_display_countdown"]),
        '</select></div>'
    ])

    sleep_html = _chk("sleep", s["sleep"], "/?sleep=1", T["turn_off"])

    _button_mode = int(s.get("button_mode", 0))
    _long_button_mode = int(s.get("long_button_mode", 2))
    if _long_button_mode not in (0, 1, 2):
        _long_button_mode = 2

    _short_locked = _station_selection_mode == 2

    if _station_selection_mode == 2:
        _long_button_mode = 0

    button_mode_html = ''.join([
        '<div class="advanced-button-row" style="margin:2px 0 0 0">',
        '<label class="control-label" style="margin-bottom:6px">Short button press</label>',
        '<span class="seg" id="button-behaviour" style="width:100%;', ("opacity:.35;pointer-events:none;" if _short_locked else ""), '">',
        '<button type="button" data-v="0" onclick="setButtonMode(0,this)" class="', ("on" if _button_mode == 0 else ""), '">Toggle screen</button>',
        '<button type="button" data-v="1" onclick="setButtonMode(1,this)" class="', ("on" if _button_mode == 1 else ""), '">Switch view</button>',
        '</span>',
        '</div>',
        '<div class="advanced-button-row" style="margin:0">',
        '<label class="control-label" style="margin-bottom:6px">Long button press</label>',
        '<span class="seg" id="long-button-behaviour" style="width:100%">',
        '<button type="button" data-v="0" onclick="setLongButtonMode(0,this)" class="', ("on" if _long_button_mode == 0 else ""), '">Toggle screen</button>',
        '<button type="button" data-v="1" onclick="setLongButtonMode(1,this)"',
        (" disabled style=\"opacity:.35;cursor:not-allowed\"" if _station_selection_mode == 2 else ""),
        ' class="', ("on" if _long_button_mode == 1 else ""), '">Switch view</button>',
        '<button type="button" data-v="2" onclick="setLongButtonMode(2,this)" class="', ("on" if _long_button_mode == 2 else ""), '">Exit app</button>',
        '</span>',
        '</div>',
    ])

    show_stn_html = _chk("show_my_station", s["show_my_station"], "/?show_station=1", T["show_station"]).replace('<div class="toggle-row">', '<div class="toggle-row advanced-toggle-row">', 1)

    _color_cur = s.get("color", 1)
    def _swatch(value, color, title):
        active = " active" if int(_color_cur) == value else ""
        return ('<button type="button" class="color-swatch-btn' + active + '" style="background:' + color
                + '" title="' + title + '" onclick="setColor(' + str(value) + ',this)"></button>')
    tone_html = _swatch(0, "#e09d00", "Orange") + _swatch(1, "#f5d105", "Yellow")
    if if_long == 128:
        tone_html += _swatch(2, "#ffffff", "White")

    _fs = "mini" if _combined_station_mode or s["mini"] else ("large" if s.get("large_list", 0) else "small")
    _font_dis = ' disabled' if _combined_station_mode else ''
    font_size_html = (
        '<span class="seg" style="width:100%;' + ('opacity:.35;' if _combined_station_mode else '') + '">'
        '<button type="button" onclick="setFont(\'mini\',this)"' + _font_dis + ' class="' + ("on" if _fs == "mini" else "") + '">mini</button>'
        '<button type="button" onclick="setFont(\'small\',this)"' + _font_dis + ' class="' + ("on" if _fs == "small" else "") + '">small</button>'
        '<button type="button" onclick="setFont(\'large\',this)"' + _font_dis + ' class="' + ("on" if _fs == "large" else "") + '">large</button>'
        '</span>'
    )
    list_font_section = '' if if_long <= 64 else ''.join([
        '<div id="list-font-section" style="', ('' if _view_mode_now == 'list' or _combined_station_mode else 'display:none;'), '">',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
        '<label class="control-label" style="margin-bottom:6px">Font size</label>', font_size_html, '</div>'
    ])
    xs_line_id_chk = _chk("XS_LINE_ID", s.get("xs_line_id", 0), "/?xs_line_id=switch", "Show line ID") if if_long <= 64 else ""
    _clock_list_extra_show = "" if bool(_active_controls.get("clock_extra", False)) else "display:none;"
    clock_row_html = (
        _chk("SHOW_CLOCK_ROW", s.get("show_clock_row", 0), "/?show_clock_row=switch", "Show clock row")
        + '<div id="clock-list-extra" style="' + _clock_list_extra_show + '">'
        + _chk("CLOCK_ROW_DATE", s.get("clock_row_date", 0), "/?clock_row_date=switch", "Include date")
        + '<table>'
        '<tr><td><b>Clock: position</b></td><td><select id="clock_row_position" class="form-control" style="width:130px;display:inline" data-p="clock_row_position" data-e="change">'
        + _opt("bottom", s.get("clock_row_position", "bottom"), "Bottom row")
        + _opt("top", s.get("clock_row_position", "bottom"), "Top row")
        + '</select></td></tr>'
        '<tr><td><b>Clock: align</b></td><td><select id="clock_row_align" class="form-control" style="width:130px;display:inline" data-p="clock_row_align" data-e="change">'
        + _opt("left", s.get("clock_row_align", "left"), "Left")
        + _opt("center", s.get("clock_row_align", "left"), "Center")
        + _opt("right", s.get("clock_row_align", "left"), "Right")
        + '</select></td></tr>'
        + '</table></div>'
        + '<div id="clock-list-color-separator" style="border-top:1px solid var(--border);margin:10px 0;' + ("" if bool(_active_controls.get('clock_extra', False)) else "display:none;") + '"></div>'
        + '<table><tr><td><b>Clock: color</b></td><td><select id="clock_row_color" class="form-control" style="width:130px;display:inline" data-p="clock_row_color" data-e="change">'
        + _opt("white", s.get("clock_row_color", "white"), "White")
        + _opt("yellow", s.get("clock_row_color", "white"), "Yellow / amber")
        + _opt("red", s.get("clock_row_color", "white"), "Red")
        + _opt("green", s.get("clock_row_color", "white"), "Green")
        + _opt("blue", s.get("clock_row_color", "white"), "Blue")
        + '</select></td></tr></table>'
    )

    _clock_show = "" if bool(_active_controls.get('clock', False)) else "display:none;"
    clock_inline_html = ''.join([
        '<div id="clock-list-section" style="', _clock_show, '">',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
        '<details><summary>&#128336; ', T["clock"], '</summary>',
        clock_row_html,
        '</details></div>'
    ])

    _scroll_preference = int(bool(int(s.get("dest_scroll", 0))))
    def _dest_scroll_option(in_card):
        if not any((p.get("controls", {}) or {}).get("long_destinations") and bool((p.get("controls", {}) or {}).get("line_minute_colour")) == in_card for p in _view_profiles.values()):
            return ""
        visible = bool(_active_controls.get("long_destinations")) and bool(_active_controls.get("line_minute_colour")) == in_card
        return ''.join([
            '<div class="dest-scroll-option" data-placement="', ('card' if in_card else 'inline'), '" style="', ('' if visible else 'display:none;'), '">',
            '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
            '<label class="control-label" style="margin-bottom:6px">Long destinations</label>',
            '<span class="seg" data-preference="', str(_scroll_preference), '" style="width:100%">',
            ''.join('<button type="button" data-v="' + str(v) + '" onclick="setLongDestinations(' + str(v) + ',this)" class="' + ('on' if v == _scroll_preference else '') + '">' + label + '</button>' for v,label in ((1,'Scroll'),(0,'Abbreviate'))),
            '</span></div>'
        ])
    _ported_option_html.append(_dest_scroll_option(False))
    rt_indicator_html = _chk("RT_INDICATOR", s.get("rt_indicator", 0), "/?rt_indicator=switch", "Real-time indicator").replace('<div class="toggle-row">', '<div class="toggle-row advanced-toggle-row">', 1)

    _listcolor_value = s["listcolor"]
    _listcolor_time_value = s.get("listcolor_time", 0)
    listcolor_html = _chk("LISTCOLOR", _listcolor_value, "/?listcolor=switch", T["list_colors_line"])
    listcolor_html = listcolor_html.replace('<div class="toggle-row">', '<div class="toggle-row" id="listcolor-row">', 1)
    listcolor_time_html = _chk("LISTCOLOR_TIME", _listcolor_time_value, "/?listcolor_time=switch", T["list_colors_time"])
    listcolor_time_html = listcolor_time_html.replace('<div class="toggle-row">', '<div class="toggle-row" id="listcolor-time-row">', 1)
    _line_display_default = int(_active_controls.get("line_display_default", _active_defaults.get("list_line_display", 1)))
    _line_display = int(s.get("list_line_display", _line_display_default))
    line_display_html = ''.join([
        '<div style="margin-bottom:10px"><label class="control-label" style="margin-bottom:6px">Line display</label>',
        '<span class="seg" id="list-line-display" style="width:100%">',
        '<button type="button" data-v="0" onclick="setListLineDisplay(0,this)" class="', ("on" if _line_display == 0 else ""), '">Departure order</button>',
        '<button type="button" data-v="1" onclick="setListLineDisplay(1,this)" class="', ("on" if _line_display == 1 else ""), '">Line number</button>',
        '</span></div>',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
    ])

    if if_long <= 64:
        line_display_html = ""
        listcolor_html = ""

    _night_bus_available = stn["operator"].lower() == "sl"
    _night_bus_highlight_mode = int(s.get("night_bus_highlight", 0)) if _night_bus_available else 0
    _night_bus_disabled = '' if _night_bus_available else ' disabled'
    night_bus_highlight_html = ''.join([
        '<div style="margin-top:10px"><label class="control-label" style="margin-bottom:6px">Night bus highlighting</label>',
        '<span class="seg" id="night-bus-highlight" style="width:100%;opacity:', ('1' if _night_bus_available else '.35'), '">',
        '<button type="button" data-v="0" onclick="setNightBusHighlight(0,this)" class="', ("on" if _night_bus_highlight_mode == 0 else ""), '"', _night_bus_disabled, '>Off</button>',
        '<button type="button" data-v="2" onclick="setNightBusHighlight(2,this)" class="', ("on" if _night_bus_highlight_mode == 2 else ""), '"', _night_bus_disabled, '>On</button>',
        '<button type="button" data-v="1" onclick="setNightBusHighlight(1,this)" class="', ("on" if _night_bus_highlight_mode == 1 else ""), '"', _night_bus_disabled, '>Mixed Traffic</button>',
        '</span></div>'
    ])

    _view_colour_show = "" if bool(_active_controls.get('line_minute_colour', False)) else "display:none;"
    view_color_toggles = ''.join([
        '<div id="view-colour-section" style="', _view_colour_show, '">',
        '<div style="border-top:1px solid var(--border);margin:10px 0"></div>',
        '<details><summary>🎨 Display settings</summary>',
        line_display_html, listcolor_html, listcolor_time_html, night_bus_highlight_html, list_font_section, _dest_scroll_option(True),
        '</details></div>'
    ])

    _icons_available = functions.list_icon_availability()
    _icon_parts = ['<div id="list-icons-section" style="', ('' if _active_controls.get('icons') or _combined_station_mode else 'display:none;'), '"><div style="border-top:1px solid var(--border);margin:10px 0"></div><details><summary>ℹ️ Icons</summary>']
    for _key, _color, _label, _help in (
        ('list_icons','list_icon_color','Transport icons','Vehicle type beside the line number.'),
        ('crowd_icons','crowd_color','Crowding icons','Shown when occupancy data is provided; not available in side-by-side layouts.'),
        ('platform','platform_color','Platform indicators','Small font, single-column List only. Requires platform data.')):
        _enabled = _icons_available[_key]
        _switch = _chk(_key, s.get(_key,0) if _enabled else 0, '/?'+_key+'=switch', _label)
        if not _enabled: _switch = _switch.replace('type="checkbox"','type="checkbox" disabled')
        _icon_parts.extend(['<div style="', '' if _enabled else 'opacity:.4;', '">', _switch, '<small>', _help, '</small>',
            '<div class="toggle-row"><label class="toggle-label" for="',_color,'">Colour</label><select class="form-control" style="width:100px;max-width:100px;flex:0 0 100px" id="',_color,'" data-p="',_color,'" data-e="change"', '' if _enabled else ' disabled', '>',
            ''.join(_opt(v,s.get(_color,'orange'),v[:1].upper()+v[1:]) for v in functions.LIST_ICON_COLORS), '</select></div></div>'])
    if not any(_icons_available.values()): _icon_parts.append('<small>Icons unavailable in this layout.</small>')
    _icon_parts.append('</details></div>')
    list_icons_card = ''.join(_icon_parts)
    dk_key_html = str(s.get('dk_api_key','')).replace('&','&amp;').replace('"','&quot;').replace('<','&lt;').replace('>','&gt;')
    developer_options = ''.join([
        '<div class="toggle-row"><label for="data_server" class="toggle-label">Data server<br><small>Host or host:port. Enter default to restore the original server.</small></label>',
        '<input type="text" id="data_server" class="form-control" style="width:160px" value="', '%s:%d' % functions.data_server(), '" data-p="data_server" data-e="blur" data-enc="1"></div>',
        '<div class="toggle-row"><label for="dk_api_key" class="toggle-label">Danish Rejseplanen API key<br><small>Optional; applies to Danish real-time stations.</small></label>',
        '<input type="password" id="dk_api_key" class="form-control" style="width:160px" value="', dk_key_html, '" data-p="dk_api_key" data-e="blur" data-enc="1" autocomplete="off"></div>'
    ])
    connection_options = (
        _chk('keep_departures_on_timeout', s.get('keep_departures_on_timeout',0), '/?keep_departures_on_timeout=1', 'Keep last departures on connection error')
        + _chk('stagger_fetch', s.get('stagger_fetch',0), '/?stagger_fetch=1', 'Stagger combined List station fetching')
    )
    screen_actions = ''.join([
        '<div class="toggle-row"><span class="toggle-label">', T["timer_title"].split(' - ')[0], '</span>',
        "<button type='button' class='btn btn-sm' onclick=\"location.href='/?timer=true'\">Open</button></div>",
        '<div class="toggle-row"><span class="toggle-label">Rotate display</span>',
        '<button type="button" class="btn btn-sm" data-u="/?rotate=true">', T["rotation"], '</button></div>'
    ])

    _dest_abbrev_val = ", ".join([str(x[0]) + "=" + str(x[1]) for x in s.get("dest_abbrev", []) if isinstance(x, (list, tuple)) and len(x) >= 2])
    def _format_attr(value):
        return str(value).replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')
    _now_text_val = _format_attr(s.get("now_text", "Nu"))
    _now_style = s.get('now_style', 'text')
    _minute_defaults = {key: functions.default_minute_suffix(key) for key in _view_profiles}
    _minute_defaults[_view_mode_now] = functions.default_minute_suffix(_view_mode_now)
    _now_style_seg = '<span class="seg" style="width:100%">' + ''.join(
        '<button type="button" data-v="' + v + '" onclick="setNowStyle(\'' + v + '\',this)" class="' + ('on' if v == _now_style else '') + '">' + label + '</button>'
        for v, label in (('text', 'Custom text'), ('blank', 'Blank'))
    ) + '</span>'

    _v = {
        "CSS": page_css(), "TITLE": tab_title(),
        "HTML_CLASS": _html_cls(), "NAVBAR": navbar("RevampedDepartures", app=True),
        "SCREEN_ACTIONS": screen_actions, "CONNECTION_OPTIONS": connection_options,
        "DEVELOPER_OPTIONS": developer_options, "LATEST_ERROR": _format_attr(functions.latest_error()),
        "DNS_SECTION": dns_html,
        "STATION_SELECTION_MODE": station_selection_html,
        "COUNTRY_FLAG": country_flag,
        "OPERATOR": _format_attr(op), "COMBINED_LIST": combined_list,
        "SCREEN_BUTTONS": screen_btns, "SCREEN_BTN_DISP": screen_btn_disp,
        "STATION_PH": _format_attr(station_ph), "SEARCH_DIS": search_dis,
        "T_SEARCH": T["_search"],
        "OPBTN_PULSE": 'style="animation:guide-pulse 2.5s ease-in-out infinite"' if (not co or not stn["operator"]) else "",
        "SSTRING_PULSE": 'style="animation:guide-pulse 2.5s ease-in-out infinite"' if (co and stn["operator"] and connected and not stn["mystation"]) else "",
        "RESULTS": varinit.results, "RESULT_DIS": result_dis,
        "RESULT_STYLE": result_style,
        "T_NO_DEPARTURES": T["no_departures"],
        "MAXDEST_OPTIONS": maxdest_opt, "MAXDEST_DISABLED": maxdest_disabled,
        "METRO_SECTION": metro_html, "SL_SECTION": sl_section,
        "BUS_SECTION": bus_html,
        "TRAIN_CHK": train_html, "TRAM_SECTION": tram_html,
        "SHIP_SECTION": ship_html,
        "T_HIDE_DEPARTURES": T["hide_departures"],
        "OFFSET_VALUE": str(offset_value),
        "DIRECTION_SECTION": dir_html,
        "SCROLL_SECTION": scroll_html,
        "T_TRAFFIC_TYPES": T["traffic_types"],
        "SKIN_CHK": skin_html, "VIEW_COLOR_TOGGLES": view_color_toggles, "LIST_ICONS_CARD": list_icons_card, "CUSTOM_SCROLL_HTML": custom_scroll_html, "CLOCKTIME_CHK": clock_html,
        "CLOCK_INLINE_HTML": clock_inline_html,
        "DEVIATIONS_SECTION": devs_html,
        "SLEEP_CHK": sleep_html, "BUTTON_MODE_CHK": button_mode_html, "BUTTON_MODE_VALUE": str(_button_mode), "SHOW_STATION_CHK": show_stn_html,
        "T_SAVE": T["save"],
        "T_ADVANCED": T["advanced"],
        "T_CLOCK": T["clock"],
        "T_TONE": T["tone"], "TONE_SWATCHES": tone_html,
        "XS_LINE_ID_CHK": xs_line_id_chk,
        "ACTIVE_SKIN": json.dumps(_view_mode_now), "RT_INDICATOR_CHK": rt_indicator_html,
        "LISTCOLOR_CHK": listcolor_html,
        "LISTCOLOR_TIME_CHK": listcolor_time_html,
        "T_LINE_LENGTH": T["line_length"],
        "T_LINE_LENGTH_HELP": "Most line numbers are 1-2 characters, so this often looks the same until a line uses a longer code.",
        "LINE_LENGTH_VAL": str(s["line_length"]),
        "T_SHOW_LINES": T["show_lines"],
        "SHOW_LINES_VAL": ",".join(s["show_lines"]) if isinstance(s["show_lines"], list) else str(s["show_lines"]),
        "STRIP_DEST_VAL": ",".join(s.get("strip_dest", [])) if isinstance(s.get("strip_dest"), list) else str(s.get("strip_dest", "")),
        "DEST_ABBREV_VAL": _format_attr(_dest_abbrev_val),
        "T_NO_MORE_DEP": T["no_more_departures_label"],
        "NO_MORE_DEP_VAL": _format_attr(s["no_more_departures"]),
        "T_MINS": T["mins_label"],
        "MINS_VAL": _format_attr(s["mins"]),
        "NOW_STYLE_SEG": _now_style_seg,
        "NOW_DISABLED": ' disabled' if _now_style == 'blank' else '',
        "MINUTE_DEFAULTS_JSON": json.dumps(_minute_defaults, separators=(',', ':')),
        "NOW_TEXT_VAL": _now_text_val,
        "OPS_JSON": _format_attr(ops_json), "STN_JSON": _format_attr(stn_json),
        "SELECTED_STATION": str(num), "NIGHT_BUS_PREFERENCE": str(int(s.get("night_bus_highlight", 0))),
        "PORTED_SKIN_OPTIONS": "".join(_ported_option_html),
        "VIEW_PROFILES_JSON": json.dumps(_view_profiles, separators=(',', ':')),
        "DISPLAY_SIZE": str(int(varinit.display.width)) + "x" + str(int(varinit.display.height)),

    }
    _out = []
    for _frag, _key in _PARTS:
        _out.append(_frag)
        if _key: _out.append(_v.get(_key, ""))
    return "".join(_out)

def timer(_language, timer):
    for i in timer:
        try: timer[i][1]
        except: timer[i] = ["00:00", "00:00"]
    T = language[_language]["settings"]
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    rows = ""
    for day in days:
        label = T[day.lower()]
        did = day.lower()
        rows += ('<div class="tm-row">'
                 '<div class="tm-day">' + label + '</div>'
                 '<input type="time" id="' + did + 'S" class="form-control" value="' + timer[day][0] + '">'
                 '<input type="time" id="' + did + 'E" class="form-control" value="' + timer[day][1] + '">'
                 '</div>'
                 '<script>(function(){var s=document.getElementById("' + did + 'S"),e=document.getElementById("' + did + 'E");'
                 'function send(){if(s.value&&e.value)fetch("/?set_timer=' + day + '&start="+encodeURIComponent(s.value+"to="+e.value),{method:"GET"})}'
                 's.addEventListener("change",send);e.addEventListener("change",send);})()</script>')
    body = ('<div class="card"><div class="section-title">' + T["timer_title"] + '</div>' + rows
            + '<button type="button" class="btn btn-full btn-ghost" onclick="location.href=\'/\'">' + T["return"] + '</button>'
            + '<button type="button" class="btn btn-full btn-danger" onclick="location.href=\'/?cleartimer=true\'">' + T["clear"] + '</button></div>')
    return ('<!DOCTYPE html><html' + _html_cls() + '><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + tab_title() + '</title><style>' + page_css() + '</style></head>'
            '<body>' + navbar(T["timer_title"], page=True) + '<div class="page">' + body + '</div></body></html>')
