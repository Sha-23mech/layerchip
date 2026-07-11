import sys
import os
import pythoncom

# Add current dir to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from engine import LayerEngine
    from parser import CommandParser
except ImportError as e:
    print(f"Import Error: {e}")
    sys.exit(1)

def test_connection():
    print("Testing AutoCAD connection...")
    engine = LayerEngine()
    status = engine.get_status()
    print(f"Status: {status}")
    return engine

def test_parser():
    print("\nTesting Parser...")
    parser = CommandParser()
    test_cmds = [
        "list layers",
        "create layer TEST-REBAR color red",
        "isolate layer 0",
        "show all layers",
        "move everything from 0 to TEST-REBAR",
        "get layer stats",
        "\"set dimension text size to 5.5\""
    ]
    for cmd in test_cmds:
        res = parser.parse(cmd)
        print(f"Input: '{cmd}' -> Action: {res.get('action')}")

def test_engine_operations(engine):
    print("\nTesting Engine Operations...")
    print("Listing layers...")
    layers = engine.list_layers()
    print(f"Found {len(layers)} layers.")
    
    print("Creating TEST-DIAG layer...")
    ok, msg = engine.create_layer("TEST-DIAG", color=1)
    print(f"Result: {ok}, {msg}")
    
    print("Testing stats...")
    stats = engine.get_layer_stats()
    print(f"Stats sample: {stats[:2] if stats else 'None'}")

    print("Testing dimension size...")
    ok, msg = engine.set_dimension_text_size(5.5)
    print(f"Result: {ok}, {msg}")

if __name__ == "__main__":
    # COM Initialization for current thread
    pythoncom.CoInitialize()
    try:
        engine = test_connection()
        test_parser()
        if engine.doc:
            test_engine_operations(engine)
        else:
            print("AutoCAD not found, skipping engine tests.")
    finally:
        pythoncom.CoUninitialize()
