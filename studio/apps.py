from django.apps import AppConfig


class StudioConfig(AppConfig):
    name = "studio"

    def ready(self) -> None:
        # LiveKit plugins must load on the main thread, but runserver loads the views on another.
        import ai.services  # noqa: F401
