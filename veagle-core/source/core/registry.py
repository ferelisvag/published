"""Φορτώνει τα εργαλεία: κάθε φάκελος στο tools/ με tool.json εμφανίζεται μόνος του στο μενού."""
import importlib.util
import json
import os

from .lang import T, deep


def load(root):
    tools = {}
    for name in sorted(os.listdir(root)):
        manifest = os.path.join(root, name, "tool.json")
        if not os.path.isfile(manifest):
            continue
        with open(manifest, encoding="utf-8") as fp:
            info = json.load(fp)
        spec = importlib.util.spec_from_file_location(f"nexus_tool_{name}", os.path.join(root, name, "backend.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        info["id"] = name
        tools[name] = {"info": info, "module": module}
    return dict(sorted(tools.items(), key=lambda t: t[1]["info"].get("order", 99)))


def clean_options(info, given):
    """Κρατά μόνο γνωστές ρυθμίσεις με επιτρεπτές τιμές. Ό,τι λείπει παίρνει την προεπιλογή."""
    out, info = {}, deep(info)
    for setting in info["settings"]:
        value = (given or {}).get(setting["id"], setting["default"])
        if setting["type"] == "choice":
            if value not in [o["value"] for o in setting["options"]]:
                raise ValueError(T(t"Μη έγκυρη επιλογή: {setting['label']}"))
        elif setting["type"] == "text":
            value = str(value)
            if len(value) > setting["max"]:
                raise ValueError(T(t"{setting['label']}: έως {setting['max']} χαρακτήρες"))
        elif setting["type"] == "files":  # το εργαλείο ελέγχει ότι τα ονόματα υπάρχουν στον φάκελο
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value) or len(set(value)) != len(value):
                raise ValueError(T("Μη έγκυρη λίστα αρχείων"))
        else:
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise ValueError(T(t"Γράψε έναν αριθμό: {setting['label']}"))
            if not setting["min"] <= value <= setting["max"]:
                raise ValueError(T(t"{setting['label']}: από {setting['min']} έως {setting['max']}"))
        out[setting["id"]] = value
    return out
