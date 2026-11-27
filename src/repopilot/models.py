from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileInfo:
    name: str
    path: Path
    relative_path: Path
    extension: str