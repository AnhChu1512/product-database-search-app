from app.services.update_service import (
    run_database_update,
)


def run_test():

    summary = (
        run_database_update()
    )

    print("\nUPDATE SERVICE RESULT")
    print("=" * 60)

    for key, value in (
        summary.items()
    ):

        print(
            f"{key}: {value}"
        )


if __name__ == "__main__":
    run_test()