from .app import create_default_app


def main() -> None:
    create_default_app().run()


if __name__ == "__main__":
    main()
