#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "agents" / "estado-fase0.json"
ALLOWED_STATES = {"pendiente", "activo", "implementado", "validado", "bloqueado"}


def main() -> int:
    try:
        data = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error: no se pudo leer {STATE}: {exc}", file=sys.stderr)
        return 2

    agents = data.get("agentes")
    handoffs = data.get("handoffs")
    if not isinstance(agents, list) or not isinstance(handoffs, list):
        print("Error: 'agentes' y 'handoffs' deben ser listas", file=sys.stderr)
        return 2

    agent_ids = [agent.get("id") for agent in agents if isinstance(agent, dict)]
    if len(agent_ids) != len(set(agent_ids)) or any(not agent_id for agent_id in agent_ids):
        print("Error: los IDs de agentes deben existir y ser únicos", file=sys.stderr)
        return 2

    errors = []
    for agent in agents:
        if agent.get("estado") not in ALLOWED_STATES:
            errors.append(f"{agent.get('id')}: estado no permitido")
        handoff_id = agent.get("ultimo_handoff")
        if handoff_id is not None and handoff_id not in {handoff.get("id") for handoff in handoffs if isinstance(handoff, dict)}:
            errors.append(f"{agent.get('id')}: último handoff inexistente")

    for handoff in handoffs:
        handoff_id = handoff.get("id")
        if not handoff_id or not handoff.get("de") or not handoff.get("para"):
            errors.append("handoff: id, 'de' y 'para' son requeridos")
        if handoff.get("de") not in agent_ids:
            errors.append(f"{handoff_id}: origen no registrado")
        for target in handoff.get("para") or []:
            if target not in agent_ids:
                errors.append(f"{handoff_id}: destino no registrado: {target}")

    if errors:
        print("Estado inválido:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 2

    print(f"Estado válido: {len(agents)} agentes, {len(handoffs)} handoffs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
