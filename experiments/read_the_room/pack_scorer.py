"""Make a deterministic source-only archive for running on an unchanged Halo checkout."""

import hashlib
import sys
import zipfile
from pathlib import Path

SOURCES = (
    "action_key", "challenge", "challenge_cases", "challenge_protocol", "evaluation",
    "metrics", "score", "task", "transfer", "release", "blind_score", "banter_eval",
    "recount_banter", "recount", "audit_challenge",
)


def pack(output):
    with zipfile.ZipFile(output, "x") as archive:
        data = Path(__file__).with_name("banter_pairs.tsv")
        archive.writestr(zipfile.ZipInfo(data.name), data.read_bytes())
        for name in SOURCES:
            file = Path(__file__).with_name(name + ".py")
            archive.writestr(zipfile.ZipInfo("__main__.py" if name == "release" else file.name), file.read_bytes())
    return hashlib.sha256(output.read_bytes()).hexdigest()


if __name__ == "__main__":
    sys.stdout.write(pack(Path(sys.argv[1])) + "\n")
