from saba.filesystem import *
from saba.project import Project
from saba.lib.MicroLog.microlog import Logger

#** Временные импорты
from pathlib import Path


class Manager:
    def __init__(self):
        self.log = Logger()
        self.project = Project()

        #** Временные поля
        self.snapshot = Snapshot()
        self.file = File()
        self.sync = Sync()

    def run(self):
        try:  
            self.log.info("Запуск программы!")

            self.project.init()

            # Test #


            # ДАННЫЕ #


            # node1 (main)
            # node1 = {
            #     "name": "PC",
            #     "path": str(Path("~/.test-saba/PC").expanduser())
            # }
            # snapshot_path_node1 = "./snapshot_PC.json" # Путь до snapshot от node1

            # node2 (child)
            # node2 = {
            #     "name": "Phone",
            #     "path": str(Path("~/.test-saba/Phone").expanduser())
            # }
            # snapshot_path_node2 = "./snapshot_Phone.json" # Путь до snapshot от node2

            # Данные о nodes, их ролях и путях к снимкам для сравнения (имитация получения данных из project.py)
            # snapshots = [
            #     {
            #         "role": "main",
            #         "path": snapshot_path_node1
            #     },
            #     {
            #         "role": "child",
            #         "path": snapshot_path_node2
            #     }
            # ]

            # Путь сохранения плана синхронизации
            # plan_path = str(Path("~/.test-saba/sync_plan.json").expanduser())

            # ДЕЙСТВИЯ #

            # Создание Snapshots
            # self.snapshot.create(node1, snapshot_path_node1)
            # self.snapshot.create(node2, snapshot_path_node2)

            # Сравнение Snapshots
            # self.snapshot.compare(snapshots, plan_path)

            # Синхронизация
            # self.sync.synchronize(plan_path)

            


            # Project
            # print(f"{self.project.status()} \n")

            add_request1 = {
                 "action": "node.add",
                 "params": {
                     "name": "PC1",
                     "role": "main",
                     "path": str(Path("~/.test-saba/PC").expanduser())
                },
            }

            add_request2 = {
                 "action": "node.add",
                 "params": {
                     "name": "Phone2",
                     "role": "child",
                     "path": str(Path("~/.test-saba/Phone").expanduser())
                },
            }

            # add_request3 = {
            #      "action": "node.add",
            #      "params": {
            #          "name": "PC8",
            #          "role": "child",
            #          "path": str(Path("~/.test-saba/PC").expanduser())
            #     },
            # }

            print(self.project.command(request=add_request1))
            print(self.project.command(request=add_request2))
            # print(self.project.command(request=add_request3))

            # print(f"{self.project.status()} \n")

            # role_request = {
            #      "action": "role.assign",
            #      "params": {
            #          "node": "PC8",
            #          "role": "main",
            #      },
            # }

            # print(self.project.command(request=role_request))

            # print(f"{self.project.status()} \n")

            # del_request = {
            #      "action": "node.delete",
            #      "params": {"name": "PC8"},
            # }

            # print(self.project.command(request=del_request))

            print(self.project.status())

            # Функции синхронизации
            snapshot_create = {
                "action": "snapshot.create"
            }

            print(self.project.command(snapshot_create)) 

            # Функции сравнения
            snapshot_compare = {
                "action": "snapshot.compare"
            }

            print(self.project.command(snapshot_compare))
            print(self.project.status())

            # Функция синхронизация
            node_sync = {
                "action": "sync"
            }

            print(self.project.command(node_sync))
            print(self.project.status())



        except Exception as e:
            self.log.error(e)

        finally:
        #    self.project.end()
            ...
          