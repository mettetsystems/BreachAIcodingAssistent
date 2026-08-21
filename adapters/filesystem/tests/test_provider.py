from pathlib import Path
from unittest.mock import patch

from breach_config import APP_DIR_NAME, resolve_data_root
from breach_filesystem import PlatformPathProvider


def test_platform_provider_uses_platformdirs(tmp_path: Path) -> None:
    documents = tmp_path / "Docs"
    documents.mkdir()
    with patch(
        "breach_filesystem.provider.user_documents_dir",
        return_value=str(documents),
    ):
        provider = PlatformPathProvider()
        assert provider.documents_dir() == documents
        assert resolve_data_root(provider) == documents / APP_DIR_NAME
