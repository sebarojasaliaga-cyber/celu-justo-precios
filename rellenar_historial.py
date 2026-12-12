"""Arma historial.json con los precios antiguos guardados en el historial de git de prices.json.
Se corre una vez a mano (python rellenar_historial.py); después lo mantiene actualizar_precios.py."""
import json, subprocess
from actualizar_precios import HISTORIAL, cargar, guardar, minimos

commits = subprocess.run(["git", "log", "--format=%H", "--reverse", "--", "prices.json"],
                         capture_output=True, text=True, check=True).stdout.split()
historial = cargar(HISTORIAL, {"phones": {}})
historial.setdefault("phones", {})
for c in commits:
    try:
        datos = json.loads(subprocess.run(["git", "show", f"{c}:prices.json"],
                                          capture_output=True, text=True, check=True).stdout)
    except Exception:
        continue
    dia = datos.get("actualizado")
    for pid, e in (datos.get("phones") or {}).items():
        m = minimos(e.get("offers", []), dia) if dia else None
        if m:
            historial["phones"].setdefault(pid, {})[dia] = m
for serie in historial["phones"].values():
    for f in list(serie):
        serie[f] = serie.pop(f)
historial["phones"] = {k: dict(sorted(v.items())) for k, v in historial["phones"].items()}
guardar(HISTORIAL, historial)
print({k: len(v) for k, v in historial["phones"].items()})
