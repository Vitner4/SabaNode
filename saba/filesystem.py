import os
import json
import shutil
import hashlib

from pathlib import Path
from typing import Iterator
from datetime import datetime

from saba.policy import Policy


class File:
    def __init__(self):
        self._format = _JSON()

    # Сохранение данных
    def save(self, path: str, data: dict) -> bool:
        with open(path, "w", encoding="utf-8") as file:
            self._format.encode(data, file)

        return True

    # Потоковое сохранение снимка
    def save_snapshot(
        self,
        header: dict, # метаданные (записываются один раз)
        path: str | Path, # путь к файлу
        entries: Iterator[dict] # поток данных через yield
    ) -> bool:
        
        target = Path(path)
        temporary = target.with_name(target.name + ".tmp")

        try:
            with open(temporary, "w", encoding="utf-8") as file:
                self._format.encode_snapshot(file, header, entries)

            # Заменяем целевой файл только после успешной записи
            temporary.replace(target)
            return True

        except Exception:
            # Удаляем незавершённый временный файл
            temporary.unlink(missing_ok=True)
            raise

    # Потоковое сохранение плана
    def save_plan(
        self,
        path: str | Path, # путь к файлу
        entries: Iterator[dict], # поток задач через yield
    ) -> bool:
          
        target = Path(path)

        temporary = target.with_name(target.name + ".tmp")

        try:
            with open(temporary, "w", encoding="utf-8") as file:
                self._format.encode_plan(file, entries)

            # Заменяем целевой файл только после успешной записи всего потока
            temporary.replace(target)
            return True

        except Exception:
            # Удаляем незавершённый временный файл при сбое
            temporary.unlink(missing_ok=True)
            raise

    # Загрузка данных
    def load(self, path: str) -> dict:
        with open(path, "r", encoding="utf-8") as file:
            return self._format.decode(file)

    # Копирование или замена файла
    def copy(self, source: Path | str, destination: Path | str) -> bool:
        src = Path(source).expanduser()
        dst = Path(destination).expanduser()

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True

    # Удаление файла или директории
    def remove(self, path: str) -> bool:
        target = Path(path)

        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        else:
            target.unlink()

        return True

    # Перемещение файла или директории
    def move(self, source: str, destination: str) -> bool:
        src = Path(source).expanduser()
        dest = Path(destination).expanduser()

        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(src, dest)
        return True

       
class _JSON:
    # Обычная JSON-сериализация
    def encode(self, data: dict, file) -> None:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Десериализация JSON
    def decode(self, file) -> dict:
        return json.load(file)

    # Сериализация снимка
    def encode_snapshot(
        self,
        file,
        header: dict,
        entries: Iterator[dict]
    ) -> None:
        
        file.write('{\n    "node": ')
        json.dump(header["name"], file, ensure_ascii=False)

        file.write(',\n    "path": ')
        json.dump(header["path"], file, ensure_ascii=False)

        file.write(',\n    "structure": [\n')

        first = True

        for entry in entries:
            if not first:
                file.write(',\n')

            file.write('        ')

            json.dump(
                entry,
                file,
                ensure_ascii=False
            )

            first = False

        file.write('\n    ]\n}')

    # Сериализация плана
    def encode_plan(
        self,
        file,
        entries: Iterator[dict]
    ) -> None:

        file.write('[\n')
        first = True
        
        for entry in entries:
            if not first:
                file.write(',\n')

            json.dump(
                entry,
                file,
                ensure_ascii=False
            )

            first = False

        file.write('\n]')

           
class FileIdentity:
    # Генерация Hash
    @staticmethod
    def get_hash(path: str) -> str:
            sha256 = hashlib.sha256()

            with open(path, "rb") as file:
                for chunk in iter(lambda: file.read(65536), b""):
                    sha256.update(chunk)

            return sha256.hexdigest()


class Snapshot:
    def __init__(self):
        # Экземпляры классов
        self.round = _Round()
        self.file = File()
        self.policy = Policy().policy
        # Политика
        self._source = self.policy["sync"]["source"]
        self._destination = self.policy["sync"]["destination"]
        self._priority = self.policy["sync"]["priority"]
        self._backup = self.policy["sync"]["backup"]
        self._actions = set(self.policy["actions"])
        
    # Создание снимка файловой структуры
    def create(self, node: dict, path: str) -> bool: 
        root = Path(node["path"])

        if not root.is_dir():
            raise NotADirectoryError(node)

        # Scanner передаёт записи постепенно
        entries = self.round.scan(root)

        # File записывает их непосредственно на диск
        self.file.save_snapshot(
            path=path,
            header=node,
            entries=entries
        )
        return True

    # Сравнение снимков и подготовка к синхронизации
    def compare(self, snapshots: list, plan_path: str) -> bool:     
        # Списки snapshots
        source_snapshots = []
        destination_snapshots = []

        # Получаем и распределяем snapshots
        for snapshot in snapshots:

            if snapshot["role"] == self._source:
                source_snapshots.append(snapshot)

            elif snapshot["role"] == self._destination:
                destination_snapshots.append(snapshot)

        # Добавляем задачу в план синхронизации
        self.file.save_plan( 
            path=plan_path, 
            entries=self._make_plan(
                source_snapshots=source_snapshots,
                destination_snapshots=destination_snapshots,
            )
        )
        return True
            
    # Генерация потока задач плана синхронизации
    def _make_plan(self, source_snapshots: list, destination_snapshots: list) -> Iterator[dict]:
        # Сборка плана синхронизации
        for src in source_snapshots:
            for dest in destination_snapshots:
                src_snap = self.file.load(src["path"])
                dest_snap = self.file.load(dest["path"])

                # Собираем множество кортежей (путь, тип, размер, хэш) из снимка
                src_set = { 
                    (
                        item["path"],
                        item["type"],
                        item.get("size"),
                        item.get("hash"),
                    )
                    for item in src_snap.get("structure", [])
                }
                
                dest_set = {
                    (
                        item["path"],
                        item["type"],
                        item.get("size"),
                        item.get("hash"),
                    )
                    for item in dest_snap.get("structure", [])
                }

                # Оставляем только элементы из источника, которых нет или которые отличаются в назначении
                diff = src_set - dest_set

                # Собираем файлы отдельно: относительный путь -> (размер, хэш)
                dest_files = {
                    rel_path: (item_size, item_hash)
                    for rel_path, item_type, item_size, item_hash in dest_set
                    if item_type == "file"
                }

                # Перебираем элементы из разницы множеств
                for rel_path, item_type, size, file_hash in diff:
                    # Пропускаем папку
                    if item_type != "file":
                        continue

                    action = None
                    backup = None

                    clean_rel = rel_path.replace("\\", "/").lstrip("/\\")

                    # Проверяем добавление нового файла
                    if "add" in self._actions and rel_path not in dest_files:
                        action = "add"

                    # Проверяем обновление существующего файла
                    if "update" in self._actions and rel_path in dest_files:
                        if self._priority == self._source:
                            dest_size, dest_hash = dest_files[rel_path]

                            if file_hash != dest_hash or size != dest_size:
                                action = "update"
                                
                                if self._backup:
                                    stamp = datetime.now().strftime("%d.%m.%Y_%H-%M-%S")
                                    backup_src = str(Path(dest_snap["path"]).expanduser() / clean_rel)
                                    raw_backup_dest = (
                                        Path(dest_snap["path"]).expanduser() / ".backup" / clean_rel
                                    )
                                    backup_dest = str(
                                        raw_backup_dest.with_stem(f"{raw_backup_dest.stem}_{stamp}")
                                    )
                                    backup = {
                                        "source": backup_src,
                                        "destination": backup_dest,
                                    }

                    if action is None:
                        continue

                    yield {
                        "action": action,
                        "backup": backup,
                        "source": str(Path(src_snap["path"]).expanduser() / clean_rel),
                        "destination": str(Path(dest_snap["path"]).expanduser() / clean_rel),
                    }
                                                     

class _Round:
    # Рекурсивное сканирование директории
    def scan(self, node_path: Path | str) -> Iterator[dict]:
        root = Path(node_path)

        for current_root, dirs, files in os.walk(root):
            current_path = Path(current_root)
            relative_path = current_path.relative_to(root)

            # Записываем найденные директории
            for directory in dirs:
                yield {
                    "path": (relative_path / directory).as_posix(),
                    "type": "directory",
                }

            # Записываем найденные файлы
            for filename in files:
                file_path = current_path / filename

                yield {
                    "path": file_path.relative_to(root).as_posix(),
                    "type": "file",
                    "size": file_path.stat().st_size,
                    "hash": FileIdentity.get_hash(str(file_path)),
                }


class Sync:
    def __init__(self):
        self.file = File()

    # Синхронизация данных
    def synchronize(self, plan: Path | str) -> bool:
        try:
            sync_plan = self.file.load(plan)

            if not sync_plan:
                return True

            for action in sync_plan:
                act = action["action"]
                backup = action["backup"]
                src = action["source"]
                dest = action["destination"]

                if act == "add":
                    self.file.copy(src, dest)

                if act == "update":
                    if backup is not None:
                        self.file.move(backup["source"], backup["destination"])

                    self.file.copy(src, dest)

            return True

        except:
            return False
        