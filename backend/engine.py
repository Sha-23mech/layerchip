"""
LYERCiP - AutoCAD Layer Engine
Direct COM interface for layer CRUD operations.
"""
import time
from pyautocad import Autocad
import pythoncom
from contextlib import contextmanager

@contextmanager
def com_context():
    pythoncom.CoInitialize()
    try:
        yield
    finally:
        pythoncom.CoUninitialize()

class LayerEngine:
    """Executes parsed layer commands on AutoCAD."""

    def __init__(self):
        self.acad = None
        self.doc = None
        self._connect()

    def _connect(self):
        try:
            import pythoncom
            pythoncom.CoInitialize()
            self.acad = Autocad(create_if_not_exists=False)
            self.doc = self.acad.doc
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            self.acad = None
            self.doc = None
            return False

    def _retry(self, func, *args, retries=5):
        for i in range(retries):
            try:
                return func(*args)
            except Exception as e:
                if "rejected" in str(e).lower() or "busy" in str(e).lower():
                    time.sleep(0.2)
                    continue
                raise
        return None

    # ===== STATUS =====

    def get_status(self):
        with com_context():
            try:
                if not self.doc:
                    self._connect()
                return {"connected": True, "drawing": self.doc.Name}
            except:
                self._connect()
                if self.doc:
                    return {"connected": True, "drawing": self.doc.Name}
                return {"connected": False, "drawing": None}

    # ===== LIST =====

    def list_layers(self):
        with com_context():
            if not self.doc:
                self._connect()
            layers = self.doc.Layers
            result = []
            for i in range(layers.Count):
                try:
                    layer = layers.Item(i)
                    result.append({
                        "name": layer.Name,
                        "color": layer.color,
                        "on": layer.LayerOn,
                        "frozen": layer.Freeze,
                        "locked": layer.Lock,
                    })
                except:
                    continue
            return result

    # ===== CREATE =====

    def create_layer(self, name, color=7, linetype=None):
        with com_context():
            if not self.doc:
                self._connect()
            layers = self.doc.Layers
            try:
                layer = self._retry(layers.Add, name)
                layer.color = color
                if linetype:
                    self._load_linetype(linetype)
                    layer.Linetype = linetype
                return True, f"Layer '{name}' created (color={color})"
            except Exception as e:
                return False, f"Failed to create '{name}': {e}"

    # ===== MODIFY =====

    def modify_layer(self, name, color=None, linetype=None):
        with com_context():
            if not self.doc:
                self._connect()
            layers = self.doc.Layers
            try:
                layer = layers.Item(name)
                changes = []
                if color is not None:
                    old = layer.color
                    layer.color = color
                    changes.append(f"color {old} -> {color}")
                if linetype:
                    self._load_linetype(linetype)
                    layer.Linetype = linetype
                    changes.append(f"linetype -> {linetype}")
                return True, f"'{name}': {', '.join(changes)}"
            except Exception as e:
                return False, f"Layer '{name}' not found"

    # ===== BULK MODIFY =====

    def bulk_modify(self, keyword, color=None, linetype=None):
        if not self.doc:
            self._connect()
        all_layers = self.list_layers()
        matched = [l for l in all_layers if keyword in l["name"].upper()]
        if not matched:
            return False, f"No layers matching '{keyword}'"
        
        results = []
        for l in matched:
            ok, msg = self.modify_layer(l["name"], color=color, linetype=linetype)
            results.append(msg)
        return True, "\n".join(results)

    # ===== DELETE =====

    def delete_layer(self, name):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layer = self.doc.Layers.Item(name)
                layer.Delete()
                return True, f"Layer '{name}' deleted"
            except Exception as e:
                return False, f"Cannot delete '{name}': {e}"

    # ===== RENAME =====

    def rename_layer(self, old_name, new_name):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layer = self.doc.Layers.Item(old_name)
                layer.Name = new_name
                return True, f"Renamed '{old_name}' -> '{new_name}'"
            except Exception as e:
                return False, f"Cannot rename '{old_name}': {e}"

    # ===== FREEZE / THAW / LOCK / UNLOCK / ON / OFF =====

    def set_property(self, name, prop, value):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layer = self.doc.Layers.Item(name)
                if prop == "freeze":
                    layer.Freeze = value
                elif prop == "lock":
                    layer.Lock = value
                elif prop == "on":
                    layer.LayerOn = value
                elif prop == "plottable":
                    layer.Plottable = value
                
                action = prop if value else f"un{prop}" if prop != "on" else "off"
                return True, f"Layer '{name}' {action}"
            except Exception as e:
                return False, f"Cannot modify '{name}': {e}"

    # ===== ISOLATE =====

    def isolate_layer(self, name):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                # Ensure the target layer is ON and THAWED
                target = self.doc.Layers.Item(name)
                target.LayerOn = True
                target.Freeze = False
                
                # Turn off everything else
                layers = self.doc.Layers
                for i in range(layers.Count):
                    layer = layers.Item(i)
                    if layer.Name != name:
                        try:
                            layer.LayerOn = False
                        except:
                            pass # Might be current layer
                return True, f"Layer '{name}' isolated"
            except Exception as e:
                return False, f"Cannot isolate '{name}': {e}"

    # ===== GLOBAL SET =====

    def set_all_layers(self, prop, value):
        with com_context():
            if not self.doc:
                self._connect()
            layers = self.doc.Layers
            count = 0
            for i in range(layers.Count):
                layer = layers.Item(i)
                try:
                    if prop == "on":
                        layer.LayerOn = value
                    elif prop == "freeze":
                        layer.Freeze = value
                    elif prop == "lock":
                        layer.Lock = value
                    count += 1
                except:
                    continue
            action = "updated"
            return True, f"{count} layers {action}"

    # ===== MOVE ENTITIES =====

    def move_entities(self, source_name, target_name):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                # Ensure target exists
                try:
                    self.doc.Layers.Item(target_name)
                except:
                    self.create_layer(target_name)
                
                # Select all on source layer
                try:
                    ss = self.doc.SelectionSets.Add("LYERCIP_MOVE")
                except:
                    ss = self.doc.SelectionSets.Item("LYERCIP_MOVE")
                    ss.Clear()
                
                # Filter for the source layer
                import pythoncom
                from win32com.client import VARIANT
                
                filter_type = [8]
                filter_data = [source_name]
                
                f_type = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_I2, filter_type)
                f_data = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_VARIANT, filter_data)
                
                ss.Select(5, None, None, f_type, f_data)
                
                count = ss.Count
                if count > 0:
                    for i in range(count):
                        obj = ss.Item(i)
                        obj.Layer = target_name
                    ss.Delete()
                    return True, f"Moved {count} objects from '{source_name}' to '{target_name}'"
                else:
                    ss.Delete()
                    return False, f"No objects found on layer '{source_name}'"
            except Exception as e:
                return False, f"Move failed: {e}"

    # ===== PURGE =====

    def purge_layers(self):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layers = self.doc.Layers
                purged = []
                for i in range(layers.Count - 1, -1, -1):
                    layer = layers.Item(i)
                    name = layer.Name
                    if name in ["0", "Defpoints"]: continue
                    try:
                        layer.Delete()
                        purged.append(name)
                    except:
                        continue
                return True, f"Purged {len(purged)} unused layers"
            except Exception as e:
                return False, f"Purge failed: {e}"

    # ===== MERGE =====

    def merge_layers(self, source_name, target_name):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                # Move entities first
                ok, msg = self.move_entities(source_name, target_name)
                if not ok and "No objects found" not in msg:
                    return False, msg
                
                # Delete source layer
                try:
                    layer = self.doc.Layers.Item(source_name)
                    layer.Delete()
                    return True, f"Merged '{source_name}' into '{target_name}'"
                except Exception as e:
                    return True, f"Moved objects, but couldn't delete '{source_name}' (it might be the current layer): {e}"
            except Exception as e:
                return False, f"Merge failed: {e}"

    # ===== BULK RENAME =====

    def bulk_rename(self, old_prefix, new_prefix):
        with com_context():
            if not self.doc:
                self._connect()
            layers = self.doc.Layers
            renamed = []
            for i in range(layers.Count):
                layer = layers.Item(i)
                name = layer.Name
                if name.upper().startswith(old_prefix.upper()):
                    new_name = name.replace(old_prefix, new_prefix, 1)
                    try:
                        layer.Name = new_name
                        renamed.append(f"{name} -> {new_name}")
                    except:
                        continue
            if renamed:
                return True, f"Renamed {len(renamed)} layers: " + ", ".join(renamed[:3]) + ("..." if len(renamed) > 3 else "")
            return False, f"No layers found starting with '{old_prefix}'"

    # ===== TRANSPARENCY =====

    def set_transparency(self, name, value):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layer = self.doc.Layers.Item(name)
                try:
                    layer.Description = f"Transparency: {value}%"
                    return True, f"Transparency for '{name}' noted"
                except:
                    return False, "Transparency property not accessible"
            except Exception as e:
                return False, f"Error: {e}"

    # ===== DIMENSION TEXT SIZE =====

    def set_dimension_text_size(self, size: float):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                updated = 0
                # Iterate through ModelSpace and PaperSpace to find dimensions
                spaces = []
                try:
                    spaces.append(self.doc.ModelSpace)
                    spaces.append(self.doc.PaperSpace)
                except:
                    pass

                for space in spaces:
                    try:
                        for i in range(space.Count):
                            try:
                                obj = space.Item(i)
                                # AutoCAD dimension objects usually have 'Dimension' in their ObjectName
                                # e.g. AcDbAlignedDimension, AcDbRotatedDimension
                                if "Dimension" in obj.ObjectName:
                                    try:
                                        obj.TextHeight = size
                                        updated += 1
                                    except:
                                        pass
                            except:
                                continue
                    except:
                        continue

                return True, f"Updated text size to {size} on {updated} dimensions."
            except Exception as e:
                return False, f"Failed to update dimension text size: {e}"


    # ===== STATS =====

    def get_layer_stats(self):
        with com_context():
            if not self.doc:
                self._connect()
            try:
                layers = self.doc.Layers
                stats = []
                for i in range(layers.Count):
                    layer = layers.Item(i)
                    name = layer.Name
                    try:
                        count = self._count_entities_on_layer(name)
                        stats.append({"name": name, "count": count})
                    except:
                        stats.append({"name": name, "count": "Error"})
                
                stats.sort(key=lambda x: x["count"] if isinstance(x["count"], int) else -1, reverse=True)
                return stats
            except Exception as e:
                return []

    def _count_entities_on_layer(self, layer_name):
        import pythoncom
        from win32com.client import VARIANT
        try:
            ss_name = f"STAT_COUNT_{time.time()}"
            ss = self.doc.SelectionSets.Add(ss_name)
            filter_type = [8]
            filter_data = [layer_name]
            f_type = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_I2, filter_type)
            f_data = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_VARIANT, filter_data)
            ss.Select(5, None, None, f_type, f_data)
            count = ss.Count
            ss.Delete()
            return count
        except:
            return 0

    # ===== LINETYPE LOADER =====

    def _load_linetype(self, lt_name):
        """Load linetype from acad.lin if not already loaded."""
        try:
            self.doc.Linetypes.Item(lt_name)
        except:
            try:
                self.doc.Linetypes.Load(lt_name, "acad.lin")
            except:
                pass  # May already be loaded or not found
