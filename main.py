import json, urllib.request, threading
import pystray
from PIL import Image, ImageDraw
import copy

RPC_URL = "http://localhost:6800/jsonrpc"

def rpc(method):
    payload = {"jsonrpc":"2.0","id":"py","method":method,"params":[]}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(RPC_URL, data=data,
                                 headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r)
    except Exception:
        return {"result": []}

def is_connected():
    result = rpc("aria2.tellActive")
    return bool(result.get("result"))

def create_image(connected: bool):
    colour = "green" if connected else "yellow"
    img = Image.new('RGB', (32, 32), colour)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 31, 31], outline='white')
    return img

def build_menu():
    result = rpc("aria2.tellActive")
    items = []
    for dl in result.get("result", []):
        name = dl["files"][0]["path"].split("/")[-1]
        total = int(dl["totalLength"])
        done = int(dl["completedLength"])
        pct = (done / total * 100) if total else 0
        label = f"{name} – {pct:.1f}%"
        items.append(pystray.MenuItem(label,
                                      lambda _, l=label: None,
                                      enabled=True))
    items.append(pystray.MenuItem('Quit', lambda _: icon.stop()))
    return pystray.Menu(*items)

_last_state = {"connected": None, "menu_items": None}

def refresh():
    cur_connected = is_connected()
    result = rpc("aria2.tellActive")
    cur_items = []
    for dl in result.get("result", []):
        name = dl["files"][0]["path"].split("/")[-1]
        total = int(dl["totalLength"])
        done = int(dl["completedLength"])
        pct = (done / total * 100) if total else 0
        label = f"{name} – {pct:.1f}%"
        cur_items.append(label)

    changed = (
        cur_connected != _last_state["connected"] or
        cur_items != _last_state["menu_items"]
    )

    if changed:
        icon.icon = create_image(cur_connected)
        menu_items = [
            pystray.MenuItem(label, lambda _, l=label: None, enabled=True)
            for label in cur_items
        ]
        menu_items.append(pystray.MenuItem('Quit', lambda _: icon.stop()))
        icon.menu = pystray.Menu(*menu_items)
        icon.update_menu()
        _last_state["connected"] = cur_connected
        _last_state["menu_items"] = copy.deepcopy(cur_items)

    threading.Timer(15, refresh).start()

icon = pystray.Icon('aria2',
                    create_image(False),
                    'Aria2',
                    menu=build_menu())

refresh()
icon.run()
