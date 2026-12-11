import sys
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
            return {"ok": False, "error": f"Неизвестная роль: {role}"}
        if node not in self._nodes:
            return {"ok": False, "error": f"Node не найден: {node}"}

        self._nodes[node].role = role
        return {"ok": True, "node": node, "role": role}


class _Node:
    def __init__(self, nodes: dict[str, NodeRecord], roles: set[str]):
        self._nodes = nodes
        self._roles = roles

    def add(self, name: str, role: str, path: Path) -> dict:
        p = Path(path).expanduser().resolve()
        if not p.is_dir():
            return {"ok": False, "error": f"Каталог не найден: {p}"}
        if role not in self._roles:
            return {"ok": False, "error": f"Неизвестная роль: {role}"}
        if name in self._nodes:
            return {"ok": False, "error": f"Node уже существует: {name}"}

        resolved_path = Path(path).expanduser().resolve()
        self._nodes[name] = NodeRecord(name=name, role=role, path=resolved_path)

        return {"ok": True, "name": name, "role": role, "path": str(resolved_path)}

    def get(self, name: str) -> dict:
        if name not in self._nodes:
            return {"ok": False, "error": f"Node не найден: {name}"}

        node = self._nodes[name]
        return {
            "ok": True,
            "node": {
                "name": node.name,
                "role": node.role,
                "path": str(node.path),
            },
        }
    
    def delete(self, name: str) -> dict:
        if name not in self._nodes:
            return {"ok": False, "error": f"Node не найден: {name}"}

        del self._nodes[name]
        return {"ok": True, "deleted": name}


class Project:
    def __init__(self):
        # Общие поля сессии (проекта)
        self.name = "default"
        self.root_dir = self.get_root_dir()
        self.general_dir = self.root_dir / "general" / "projects"
        self.project_dir = self.general_dir / self.name
        self.node_fdr = "node" 
        self.nodes: dict[str, NodeRecord] = {}

        # Экземпляры класса
        self.mode = Mode().mode()
        self.role = _Role(self.nodes)
        self.node = _Node(self.nodes, self.role.roles)
        self.snapshot = Snapshot()
        self.sync = Sync()

        # Флаги прогресса для статуса сессии
        self.snapshots = {}
        self.sync_plan = False
        self.sync_plan_path = None
        self.synced = False

        # Внутренняя прогрессия синхронизации
        self._snapshots_completed = False
        self._compare_completed = False

    def init(self): 
        if self.mode == "session":
            self.name = self.mode
            self.project_dir = self.general_dir/ self.name

        self.init_dir()

    def init_dir(self):
        (self.project_dir / self.node_fdr).mkdir(parents=True, exist_ok=True)

    def get_root_dir(self) -> Path:
        if getattr(sys, 'frozen', False):
            # Если программа запущена как собранный бинарник (PyInstaller, cx_Freeze и т.д.)
            # sys.executable указывает на сам .exe / бинарный файл
            return Path(sys.executable).resolve().parent
        else:
            # Если программа запущена как обычный .py скрипт
            return Path(__file__).resolve().parent.parent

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
            "has_snapshot": len(self.snapshots),
            "has_plan": self.sync_plan,
            "is_synced": self.synced,
        }

    def create_snapshot(self) -> dict:
        roles_present = {n.role for n in self.nodes.values()}

        if not "main" in roles_present:
            return {"ok": False, "error": "main нода не создана. Запустите команду: node \"имя ноды\" \"роль (main)\" \"путь до ноды\""}

        if not "child" in roles_present:
                    return {"ok": False, "error": "child нода не создана. Запустите команду: node \"имя ноды\" \"роль (child)\" \"путь до ноды\""}

        if self.synced:
            self.synced = False

        if self.sync_plan:
            self.sync_plan = False

        for n in self.nodes:
            node = self.node.get(name=n)

            path = self.project_dir / self.node_fdr / f"{node["node"]["name"]}_snapshot.json"
            self.snapshot.create(node=node["node"], path=path)

            if node["node"]["name"] not in self.snapshots:
                self.snapshots[node["node"]["name"]] = str(path)

        self._snapshots_completed = True

        return {"ok": True, "response": "Snapshots созданы"}
            
    def snapshot_compare(self) -> dict:
        if not self.snapshots:
            return {"ok": False, "error": "Snapshots отсутствуют. Запустите команду: snapshot"}

        if not self._snapshots_completed:
            return {"ok": False, "error": "Snapshots устарели. Запустите команду: snapshot"}
        
        snapshots = []

        for n in self.nodes:
            if n in self.snapshots:
                node = self.node.get(name=n)["node"]

                snapshot = {
                    "role": node["role"],
                    "path": self.snapshots[n]
                }

                snapshots.append(snapshot)

        path = str(self.project_dir / "sync_plan.json")
        self.snapshot.compare(snapshots=snapshots, plan_path=path)
                     
        self.sync_plan = True
        self.sync_plan_path = path
        self._compare_completed = True

        return {"ok": True, "response": "Сравнение Snapshots и создание плана синхронизации успешно выполнены"}

    def node_sync(self) -> dict:
        if not self.sync_plan:
            return {"ok": False, "error": "План синхронизации отсутствует. Запустите команду: compare"}

        if not self._compare_completed:
            return {"ok": False, "error": "План устарел. Запустите команду: compare"}

        self.sync.synchronize(plan=self.sync_plan_path)
        self.synced = True

        self._snapshots_completed = False
        self._compare_completed = False

        return {"ok": True, "response": "Синхронизация выполнена успешно!"}
        
    def command(self, request: dict | None) -> dict:
        if not request:
            return {"ok": False, "error": "Пустой запрос"}

        action = request.get("action")
        params = request.get("params", {})

        # Проект
        if action == "status":
            return {"ok": True, "status": self.status()}
        if action == "node.add":
            return self.node.add(**params)
        if action == "node.delete":
            return self.node.delete(**params)
        if action == "role.assign":
            return self.role.assign(**params)
        
        # Синхронизация
        if action == "snapshot.create":
            return self.create_snapshot()
        if action == "snapshot.compare":
            return self.snapshot_compare()
        if action == "sync":
            return self.node_sync()
                        
        return {"ok": False, "error": f"Неизвестная команда: {action}"}
    
    def end(self):
        if self.mode == "session":
            if self.project_dir.name == "session" and self.project_dir.exists():
                shutil.rmtree(self.project_dir, ignore_errors=True)
        
            
