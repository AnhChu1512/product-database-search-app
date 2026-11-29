import json

from importlib.resources import files


def load_field_config():
    """
    Load the Excel field mapping bundled with
    the application.
    """

    resource = (
        files("app.resources")
        .joinpath("excel_formats.json")
    )

    with resource.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def get_required_fields():
    """
    Return the internal fields that are required.
    """

    config = load_field_config()

    return [
        field_name
        for field_name, settings
        in config.items()
        if settings.get(
            "required",
            False
        )
    ]