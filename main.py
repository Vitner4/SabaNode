from saba import Manager
from saba.filesystem import *
from saba.lib.MicroLog.microlog import Logger


class Main:
    def __init__(self):
        self.manager = Manager()
        self.log = Logger()

    def main(self):
        self.manager.run()


if __name__ == "__main__":
    Main().main()
