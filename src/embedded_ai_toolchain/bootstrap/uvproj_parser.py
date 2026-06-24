from pathlib import Path
from xml.etree import ElementTree


def parse_uvprojx_device(path: Path) -> str | None:
    metadata = parse_uvprojx_metadata(path)
    device = metadata.get("device")
    if device in (None, ""):
        return None
    return str(device)


def parse_uvprojx_metadata(path: Path) -> dict[str, str | bool | None]:
    try:
        root = ElementTree.fromstring(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ElementTree.ParseError):
        return {
            "device": None,
            "output_directory": None,
            "output_name": None,
            "create_hex_file": None,
        }

    def _text(xpath: str) -> str | None:
        value = root.findtext(xpath)
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    create_hex = _text(".//CreateHexFile")
    return {
        "device": _text(".//Device"),
        "output_directory": _text(".//OutputDirectory"),
        "output_name": _text(".//OutputName"),
        "create_hex_file": create_hex == "1" if create_hex is not None else None,
    }
