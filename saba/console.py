import shlex
from pathlib import Path

from saba.test import Test
from saba.project import Project

from rich.console import Console as RichConsole
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree


class CLI:
    def __init__(self):
        self.console = RichConsole()

    def _error(self, message: str):
        self.console.print(
            Panel(f"[bold red]{message}[/bold red]", title="Ошибка", border_style="red")
        )

    def _badge_bool(self, value: bool) -> str:
        return "[green]да[/green]" if value else "[dim]нет[/dim]"

    def output(self, response: dict):
        action = response.get("action")
        command = response.get("command")

        # Если вдруг вернулся не словарь (например bool или строка из методов синхронизации)
        if not isinstance(command, dict):
            style = "green" if command else "yellow"
            self.console.print(Panel(f"[{style}]{command}[/{style}]", title=action or "Result", border_style=style))
            return

        if command.get("ok") is False:
            self._error(command.get("error", "Неизвестная ошибка"))
            return

        if action == "status":
            self._render_status(command.get("status", command))
        elif action == "test":
            self._render_test_result(command)
        elif action == "node.add":
            self._render_node_add(command)
        elif action == "role.assign":
            self._render_role_assign(command)
        elif action == "node.delete":
            self._render_node_delete(command)
        elif action == "snapshot.create":
            self._render_snapshot_create(command)
        elif action == "snapshot.compare":
            self._render_snapshot_compare(command)
        elif action == "sync":
            self._render_sync(command)
        else:
            self.console.print_json(data=response)

    def _render_status(self, st: dict):
        summary = (
            f"[bold white]{st.get('project')}[/bold white]  |  "
            f"node: [cyan]{st.get('nodes_count', 0)}[/cyan]  |  "
            f"main: {self._badge_bool(bool(st.get('has_main')))}  |  "
            f"child: {self._badge_bool(bool(st.get('has_child')))}  |  "
            f"snapshots: [magenta]{st.get('has_snapshot', 0)}[/magenta]  |  "
            f"план: {self._badge_bool(bool(st.get('has_plan')))}  |  "
            f"синхронизировано: {self._badge_bool(bool(st.get('is_synced')))}"
        )
        self.console.print(Panel(summary, title="Статус проекта", border_style="bright_blue"))

        nodes = st.get("nodes") or {}
        if nodes:
            table = Table(header_style="bold magenta", border_style="dim")
            table.add_column("Имя", style="bold cyan")
            table.add_column("Роль", justify="center")
            table.add_column("Путь", style="dim")
            for name, info in nodes.items():
                role = info.get("role", "")
                role_fmt = f"[yellow]{role}[/yellow]" if role == "main" else f"[green]{role}[/green]"
                table.add_row(str(name), role_fmt, str(info.get("path", "")))
            self.console.print(table)

    def _render_test_result(self, command: dict) -> None:
        if not command.get("ok"):
            error_msg = command.get("error", "Неизвестная ошибка теста")
            completed = command.get("steps_completed")
            detail = f"[bold red]Ошибка:[/bold red] {error_msg}"
            if completed is not None:
                detail += f"\n[dim]Выполнено шагов: {completed}[/dim]"
            self.console.print(Panel(detail, title="Smoke Test", border_style="red"))
            return

        results = command.get("results")

        # Случай 1: уже пройденный тест
        if isinstance(results, str):
            self.console.print(
                Panel(f"[bold green]{results}[/bold green]", title="Test", border_style="green")
            )
            return

        # Случай 2: полный отчёт по шагам
        if isinstance(results, list):
            table = Table(title=f"Test — проект '{command.get('project', '')}'")
            table.add_column("#", style="dim", width=4)
            table.add_column("Action", style="cyan")
            table.add_column("Status", style="green")

            for idx, item in enumerate(results, start=1):
                action_name = item.get("action", "unknown")
                res = item.get("result")
                ok = res.get("ok", True) if isinstance(res, dict) else bool(res)
                status_text = "[green]OK[/green]" if ok else "[red]FAIL[/red]"
                table.add_row(str(idx), action_name, status_text)

            self.console.print(table)
            self.console.print(
                f"[bold green]Готово:[/bold green] шагов выполнено — {command.get('steps_completed', len(results))}"
            )
            return

        # Запасной вариант для любого другого значения results
        self.console.print(Panel(str(results), title="Test", border_style="green"))

    def _render_node_add(self, cmd: dict):
        table = Table(title="Нода добавлена", show_header=False, border_style="green", padding=(0, 1))
        table.add_column("Параметр", style="bold dim")
        table.add_column("Значение", style="cyan")
        table.add_row("name", str(cmd.get("name", "")))
        table.add_row("role", f"[yellow]{cmd.get('role', '')}[/yellow]")
        table.add_row("path", str(cmd.get("path", "")))
        self.console.print(table)

    def _render_role_assign(self, cmd: dict):
        self.console.print(
            Panel(
                f"Нода [bold cyan]{cmd.get('node')}[/bold cyan] → роль [bold yellow]{cmd.get('role')}[/bold yellow]",
                title="Роль назначена",
                border_style="green",
            )
        )

    def _render_node_delete(self, cmd: dict):
        self.console.print(
            Panel(
                f"Удалена нода: [bold cyan]{cmd.get('deleted')}[/bold cyan]",
                title="Нода удалена",
                border_style="yellow",
            )
        )

    def _render_snapshot_create(self, cmd: dict):
        extra = {k: v for k, v in cmd.items() if k != "ok"}
        text = "\n".join(f"[bold]{k}:[/bold] {v}" for k, v in extra.items()) or "Snapshots созданы"
        self.console.print(Panel(f"[green]{text}[/green]", title="Snapshot", border_style="green"))

    def _render_snapshot_compare(self, cmd: dict):
        tree = Tree("[bold cyan]Snapshot Compare / Sync Plan[/bold cyan]")
        for k, v in cmd.items():
            if k == "ok":
                continue
            if isinstance(v, (list, dict)):
                branch = tree.add(f"[bold yellow]{k}[/bold yellow]")
                if isinstance(v, list):
                    for item in v:
                        branch.add(str(item))
                else:
                    for sub_k, sub_v in v.items():
                        branch.add(f"{sub_k}: {sub_v}")
            else:
                tree.add(f"[bold]{k}[/bold]: {v}")
        self.console.print(tree)

    def _render_sync(self, cmd: dict):
        extra = {k: v for k, v in cmd.items() if k != "ok"}
        text = "\n".join(f"[bold]{k}:[/bold] {v}" for k, v in extra.items()) or "Синхронизация завершена"
        self.console.print(Panel(f"[green]{text}[/green]", title="Sync", border_style="green"))


class Console:
    def __init__(self, project: Project):
        self.input = ""
        self.userLine = "saba@user: "

        self.interpreter = Interpreter()
        self.cli = CLI()
        self.project = project
        self.test = Test()

    def start(self):
        while self.input != "exit":
            self.input = input(self.userLine).strip()
            
            if not self.input:
                continue

            if self.input == "test":
                test = self.test.run(project=self.project)
                response = {"action": "test", "command": test}
                self.cli.output(response=response)
                continue

            if self.input == "exit":
                break

            interpret = self.interpreter.interpret(raw_input=self.input)
            
            if interpret["ok"] is True:
                command = self.project.command(request=interpret["request"])
                response = {"action": interpret["request"]["action"], "command": command}
                self.cli.output(response=response)
            else:
                response = {"action": None, "command": interpret}
                self.cli.output(response=response)
            

class Interpreter:
    SPECS = {
        # Общее
        "status": ("status", []),
        "test": ("test.run", []),
        # Нода
        "node": ("node.add", ["name", "role", "path"]),
        "role": ("role.assign", ["node", "role"]),
        "del": ("node.delete", ["name"]),
        # Синхронизация
        "snapshot": ("snapshot.create", []),
        "compare": ("snapshot.compare", []),
        "sync": ("sync", []),
    }

    def interpret(self, raw_input: str):
        try:
            tokens = shlex.split(raw_input)
        except ValueError as e:
            return {"ok": False, "error": f"Ошибка синтаксического анализа: {e}"}

        cmd = tokens[0]
        args = tokens[1:]

        spec = self.SPECS.get(cmd)
        if not spec:
            return {"ok": False, "error": f"Неизвестная команда: {cmd}"}

        action, fields = spec
        if len(args) != len(fields):
            return {
                "ok": False,
                "error": f"{cmd} ожидает {len(fields)} аргументы ({', '.join(fields)}), получил {len(args)}",
            }

        params = dict(zip(fields, args))
        if "path" in params:
            params["path"] = str(Path(params["path"]).expanduser())

        request = {"ok": True, "request": {"action": action, "params": params}}
        return request

