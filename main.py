from saba import Manager


class Main:
    def __init__(self):
        self.manager = Manager()

    def main(self):
        self.manager.run()


if __name__ == "__main__":
    Main().main()
