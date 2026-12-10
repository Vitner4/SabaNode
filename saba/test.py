from pathlib import Path
from saba.project import Project


class Test():
    def __init__(self):
        self.tested = False

    def run(self, project: Project) -> dict:
        root_dir = Path(__file__).resolve().parent.parent   # ! Исправить Баг записи в /tmp
        test_dir = ".test-saba"
        pc_path = root_dir / test_dir / "PC"
        phone_path = root_dir / test_dir / "Phone"

        if not pc_path.is_dir() or not phone_path.is_dir():
            return {
                "ok": False,
                "error": f"Не найдены тестовые каталоги: {pc_path} или {phone_path}",
            }
        
        if self.tested:
            return {"ok": True, "results": "Тест пройден!"}
          
        steps = [
            {"action": "status", "params": {}},
            {"action": "node.add", "params": {"name": "test_PC", "role": "main", "path": str(pc_path)}},
            {"action": "node.add", "params": {"name": "test_Phone", "role": "child", "path": str(phone_path)}},
            {"action": "status", "params": {}},
            {"action": "snapshot.create", "params": {}},
            {"action": "snapshot.compare", "params": {}},
            {"action": "sync", "params": {}},
            {"action": "status", "params": {}},
        ]

        results = []
        for req in steps:
            res = project.command(request=req)
            results.append({"action": req["action"], "result": res})
            if isinstance(res, dict) and res.get("ok") is False:
                return {
                    "ok": False,
                    "error": f"Сбой на шаге '{req['action']}': {res.get('error')}",
                    "steps_completed": len(results) - 1,
                    "results": results,
                }

        self.tested = True
        return {
            "ok": True,
            "steps_completed": len(results),
            "project": project.name,
            "results": results,
        }