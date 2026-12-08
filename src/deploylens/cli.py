
from deploylens.system import collect_system_info


def main():
    info = collect_system_info()

    print("\n========== DeployLens ==========")
    print("       SYSTEM HEALTH REPORT")
    print("================================")

    for key, value in info.items():
        print(f"{key.replace('_', ' ').title():30}: {value}")

    print("================================")


if __name__ == "__main__":
    main()
