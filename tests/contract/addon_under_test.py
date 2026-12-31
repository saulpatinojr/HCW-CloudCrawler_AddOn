"""What the shared contract test (test_addon_contract.py) needs to know about this add-on. This file is its own."""

import json

from cloud_crawler_lab import ADDON_ID
from cloud_crawler_lab.app import create_app
from cloud_crawler_lab.config import TURNSTILE_ACTION
from cloud_crawler_lab.edition import EditionBoundaryError, assert_lab_cannot_reach_azure
from cloud_crawler_lab.routes import uploads

from ..conftest import ROOT, make_body, make_settings

UPLOAD_PATH = "/api/uploads"
ID_FIELD = "uploadId"
# Where the slow part of an upload is called from, so the test can hold it still and see what else keeps working.
EVALUATION = (uploads, "process_upload")
PANE_FILES = (ROOT / "web" / "index.html", ROOT / "web" / "app.js")


def upload_body(rows: int = 1) -> bytes:
    """A small upload this add-on accepts. Its text holds the marker the log test looks for."""
    group = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg/providers/Microsoft.Compute/disks/"
    names = [f"visitor-secret-{i}" for i in range(rows)]
    export = [{"id": group + name, "name": name, "type": "microsoft.compute/disks"} for name in names]
    return json.dumps(make_body(content=export)).encode()


__all__ = [
    "ADDON_ID",
    "EVALUATION",
    "ID_FIELD",
    "PANE_FILES",
    "ROOT",
    "TURNSTILE_ACTION",
    "UPLOAD_PATH",
    "EditionBoundaryError",
    "assert_lab_cannot_reach_azure",
    "create_app",
    "make_settings",
    "upload_body",
]
