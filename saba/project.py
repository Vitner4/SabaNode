import shutil
from pathlib import Path
from saba.filesystem import *

from dataclasses import dataclass


@dataclass
class NodeRecord:
    name: str
    role: str
    path: Path


class Mode:
    @staticmethod
    def mode(mode:str = "session"):
        return mode


class _Role:
    def __init__(self, nodes: dict[str, NodeRecord]):
        self._nodes = nodes
        self.roles = {"main", "child"}

    def assign(self, node: str, role: str) -> dict:
        if role not in self.roles:
            return {"ok": False, "error": f"Unknown role: {role}"}
        if node not in self._nodes:
            return {"ok": False, "error": f"Node not found: {node}"}

        self._nodes[node].role = role
        return {"ok": True, "node": node, "role": role}


class _Node:
    def __init__(self, nodes: dict[str, NodeRecord], roles: set[str]):
        self._nodes = nodes
        self._roles = roles

    def add(self, name: str, role: str, path: Path) -> dict:
        p = Path(path).expanduser().resolve()
        if not p.is_dir():
            return {"ok": False, "error": f"Dir not found: {p}"}
        if role not in self._roles:
            return {"ok": False, "error": f"Unknown role: {role}"}
        if name in self._nodes:
            return {"ok": False, "error": f"Node already exists: {name}"}

        resolved_path = Path(path).expanduser().resolve()
        self._nodes[name] = NodeRecord(name=name, role=role, path=resolved_path)
        return {"ok": True, "node": name, "role": role, "path": str(resolved_path)}

    def delete(self, name: str) -> dict:
        if name not in self._nodes:
            return {"ok": False, "error": f"Node not found: {name}"}

        del self._nodes[name]
        return {"ok": True, "deleted": name}


class Project:
    def __init__(self):
        self.mode = Mode().mode()
        self.name = "default"
        self.root_dir = Path(__file__).resolve().parent.parent
        self.general_dir = self.root_dir / "general" / "projects"
        self.project_dir = self.general_dir/ self.name
        self.nodes: dict[str, NodeRecord] = {}

        self.role = _Role(self.nodes)
        self.node = _Node(self.nodes, self.role.roles)

        # Поля функций command()...

        # Минимальные флаги прогресса для статуса сессии
        self.has_snapshot = False
        self.has_plan = False
        self.is_synced = False

    def init(self): 
        if self.mode == "session":
            self.name = self.mode
            self.project_dir = self.general_dir/ self.name

        self.init_dir()

    def init_dir(self):
        (self.project_dir / "node").mkdir(parents=True, exist_ok=True)

    def status(self) -> dict:
        roles_present = {n.role for n in self.nodes.values()}
        return {
            "project": self.name,
            "nodes_count": len(self.nodes),
            "nodes": {
                k: {"path": str(v.path), "role": v.role}
                for k, v in self.nodes.items()
            },
            "has_main": "main" in roles_present,
            "has_child": "child" in roles_present,
            "has_snapshot": self.has_snapshot,
            "has_plan": self.has_plan,
            "is_synced": self.is_synced,
        }

    def command(self, request: dict | None) -> dict:
        if not request:
            return {"ok": False, "error": "Empty request"}

        action = request.get("action")
        params = request.get("params", {})

        if action == "status":
            return {"ok": True, "status": self.status()}
        if action == "node.add":
            return self.node.add(**params)
        if action == "node.delete":
            return self.node.delete(**params)
        if action == "role.assign":
            return self.role.assign(**params)
        
        # Добавить и другие команды....

        return {"ok": False, "error": f"Unknown command: {action}"}

    def end(self):
        if self.mode == "session":
            if self.project_dir.name == "session" and self.project_dir.exists():
                shutil.rmtree(self.project_dir, ignore_errors=True)
        
            
