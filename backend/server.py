"""
LYERCiP - Server
FastAPI backend serving the UI and processing layer commands.
Port: 8002
"""
import sys
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import webbrowser
import threading
import time
import webview

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

# Ensure backend dir is in path for imports
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from parser import CommandParser, COLOR_MAP
from engine import LayerEngine

app = FastAPI(title="LYERCHiP", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

parser = CommandParser()
engine = LayerEngine()

# Reverse color map for display
COLOR_NAMES = {v: k for k, v in COLOR_MAP.items()}

STRUCTURAL_STANDARDS = {
    "S-FTG": {"color": 1, "desc": "Footing/Foundations"},
    "S-COL": {"color": 2, "desc": "Columns"},
    "S-BM": {"color": 3, "desc": "Beams"},
    "S-SLAB": {"color": 4, "desc": "Slabs"},
    "S-REBAR": {"color": 6, "desc": "Reinforcement"},
    "S-WALL": {"color": 30, "desc": "Structural Walls"},
    "S-TEXT": {"color": 7, "desc": "Annotations/Text"},
}


class Prompt(BaseModel):
    message: str


@app.get("/status")
async def status():
    return engine.get_status()


@app.get("/layers")
async def layers():
    try:
        layer_list = engine.list_layers()
        return {"layers": layer_list}
    except Exception as e:
        return {"layers": [], "error": str(e)}


@app.post("/command")
async def command(prompt: Prompt):
    try:
        cmd = parser.parse(prompt.message)
        action = cmd.get("action")
        
        if action == "unknown":
            return {
                "status": "error",
                "message": f"I didn't understand '{prompt.message}'. Try something like 'isolate layer 0' or 'show all layers'."
            }

        # LIST
        if action == "list":
            layer_list = engine.list_layers()
            summary = f"Found {len(layer_list)} layers."
            return {"status": "success", "message": summary, "results": None}

        # CREATE
        elif action == "create":
            ok, msg = engine.create_layer(
                cmd["layer"],
                color=cmd.get("color", 7),
                linetype=cmd.get("linetype")
            )
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # MODIFY
        elif action == "modify":
            color = cmd.get("color")
            linetype = cmd.get("linetype")
            ok, msg = engine.modify_layer(cmd["layer"], color=color, linetype=linetype)
            return {"status": "success" if ok else "error", "message": "Layer updated." if ok else msg, "results": msg}

        # BULK MODIFY
        elif action == "bulk_modify":
            ok, msg = engine.bulk_modify(cmd["keyword"], color=cmd.get("color"))
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # DELETE
        elif action == "delete":
            ok, msg = engine.delete_layer(cmd["layer"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # RENAME
        elif action == "rename":
            ok, msg = engine.rename_layer(cmd["layer"], cmd["new_name"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # PROPERTIES
        elif action in ("freeze", "lock"):
            ok, msg = engine.set_property(cmd["layer"], action, True)
            return {"status": "success" if ok else "error", "message": msg, "results": msg}
        elif action in ("thaw", "unlock"):
            prop = "freeze" if action == "thaw" else "lock"
            ok, msg = engine.set_property(cmd["layer"], prop, False)
            return {"status": "success" if ok else "error", "message": msg, "results": msg}
        elif action in ("on", "off"):
            ok, msg = engine.set_property(cmd["layer"], "on", action == "on")
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # ISOLATE
        elif action == "isolate":
            ok, msg = engine.isolate_layer(cmd["layer"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # GLOBAL ACTIONS
        elif action == "on_all":
            ok, msg = engine.set_all_layers("on", True)
            return {"status": "success" if ok else "error", "message": "All layers turned on.", "results": msg}
        elif action == "thaw_all":
            ok, msg = engine.set_all_layers("freeze", False)
            return {"status": "success" if ok else "error", "message": "All layers thawed.", "results": msg}
        elif action == "unlock_all":
            ok, msg = engine.set_all_layers("lock", False)
            return {"status": "success" if ok else "error", "message": "All layers unlocked.", "results": msg}

        # STANDARDS
        elif action == "standards":
            results = []
            for name, props in STRUCTURAL_STANDARDS.items():
                ok, msg = engine.create_layer(name, color=props["color"])
                results.append(msg)
            return {"status": "success", "message": "Structural standards applied.", "results": "\n".join(results)}

        # PURGE
        elif action == "purge":
            ok, msg = engine.purge_layers()
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # MOVE
        elif action == "move":
            ok, msg = engine.move_entities(cmd["source"], cmd["target"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # MERGE
        elif action == "merge":
            ok, msg = engine.merge_layers(cmd["source"], cmd["target"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # BULK RENAME
        elif action == "bulk_rename":
            ok, msg = engine.bulk_rename(cmd["old_prefix"], cmd["new_prefix"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # TRANSPARENCY
        elif action == "transparency":
            ok, msg = engine.set_transparency(cmd["layer"], cmd["value"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # PLOTTABLE
        elif action == "plottable":
            ok, msg = engine.set_property(cmd["layer"], "plottable", cmd["value"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        # STATS
        elif action == "stats":
            stats = engine.get_layer_stats()
            if not stats: return {"status": "error", "message": "No stats found."}
            top = stats[0]
            msg = f"Top layer: '{top['name']}' ({top['count']} objects)."
            res_str = "\n".join([f"{s['name']}: {s['count']}" for s in stats[:10]])
            return {"status": "success", "message": msg, "results": res_str}

        # FIND EMPTY
        elif action == "find_empty":
            stats = engine.get_layer_stats()
            empty = [s['name'] for s in stats if s['count'] == 0]
            if not empty: return {"status": "success", "message": "No empty layers."}
            return {"status": "success", "message": f"Found {len(empty)} empty layers.", "results": ", ".join(empty[:20])}

        # DIMENSION TEXT SIZE
        elif action == "dim_text_size":
            ok, msg = engine.set_dimension_text_size(cmd["size"])
            return {"status": "success" if ok else "error", "message": msg, "results": msg}

        return {"status": "error", "message": f"Action '{action}' not implemented."}

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return {"status": "error", "message": f"Internal Error: {str(e)}"}


# Serve Frontend
UI_DIR = resource_path("frontend")
if os.path.exists(UI_DIR):
    app.mount("/", StaticFiles(directory=UI_DIR, html=True), name="frontend")

def run_server():
    # log_config=None prevents uvicorn from trying to configure logging with a TTY
    uvicorn.run(app, host="127.0.0.1", port=8002, log_config=None)

if __name__ == "__main__":
    import uvicorn
    
    # Start FastAPI in a background thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Wait a moment for server to warm up
    time.sleep(1)
    
    # Create and launch the native desktop window
    webview.create_window(
        "LYERCHiP - Layer Intelligence", 
        "http://127.0.0.1:8002",
        width=1200,
        height=800,
        resizable=True,
        min_size=(800, 600)
    )
    webview.start()
