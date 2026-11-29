from app.utils.settings import (
    load_settings,
    set_source_folder,
    get_source_folder,
)

from pathlib import Path

def run_test():

    print("\nCURRENT SETTINGS")
    print("=" * 60)

    print(
        load_settings()
    )

    test_folder = str(
        Path("sample_data").resolve()
    )

    set_source_folder(
        test_folder
    )

    print("\nSOURCE FOLDER SAVED")
    print("=" * 60)

    print(
        get_source_folder()
    )


if __name__ == "__main__":
    run_test()