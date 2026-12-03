"""Pinned external images and source-identified builds for the monitoring stack."""

import json

from scripts.platform.preflight import ROOT
from scripts.reliability.build_images_local import TELEMETRY_CONTEXTS, context_hash


def external_images():
    return json.loads((ROOT / "observability/images.lock.json").read_text(encoding="utf-8"))


def local_telemetry_image(name):
    return "opsproof-" + name + ":src-" + context_hash(TELEMETRY_CONTEXTS[name])[:16]


def runtime_images(*, grafana_image=None, tempo_image=None):
    return {
        **external_images(),
        "tempo": tempo_image or local_telemetry_image("tempo"),
        "grafana": grafana_image or local_telemetry_image("grafana"),
    }
