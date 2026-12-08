from scripts.seed import seed_database


if __name__ == "__main__":
    seed_database(reset="--reset" in __import__("sys").argv)
