from saba.project import Project
from saba.console import Console
from saba.lib.MicroLog.microlog import Logger


class Manager:
    def __init__(self):
        self.log = Logger()
        self.project = Project()
        self.console = Console(project=self.project)

    def run(self):
        try:
            self.log.info("Запуск программы!")

            self.project.init()
            self.console.start()

        except Exception as e:
            self.log.error(e)

        finally:
           self.project.end()

          