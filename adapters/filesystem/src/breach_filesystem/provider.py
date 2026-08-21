from pathlib import Path

from platformdirs import user_documents_dir


class PlatformPathProvider:
    def documents_dir(self) -> Path:
        return Path(user_documents_dir())
