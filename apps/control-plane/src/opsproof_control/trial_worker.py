"""Reliability trial coordinator.

Records source preflight and expires trial approvals and dispatches.
Kubernetes execution and independent verification run separately.
"""

import logging

from .config import settings
from .db import pool
from .shutdown import stopping
from .trial_access import require_application_role
from .trial_store import claim_preflight, expire_dispatched_trials, expire_uninjected_approvals

logger = logging.getLogger(__name__)


def tick() -> tuple[bool, int]:
    with pool().connection() as conn:
        trial_id = claim_preflight(conn)
        expired = expire_uninjected_approvals(conn)
        expire_dispatched_trials(conn)
    if trial_id:
        logger.info("Trial source preflight recorded: %s", trial_id)
    if expired:
        logger.warning("Trial approvals expired before fault injection: %s", expired)
    return trial_id is not None, expired


def run() -> None:
    if not settings().m6_enabled:
        raise RuntimeError("Trial coordinator is disabled")
    with pool().connection() as conn:
        require_application_role(conn)
    logger.info("Trial coordinator started in preflight and expiry mode")
    while not stopping.is_set():
        try:
            tick()
        except Exception:
            logger.exception("Trial coordinator processing error. Retrying.")
        stopping.wait(2)
