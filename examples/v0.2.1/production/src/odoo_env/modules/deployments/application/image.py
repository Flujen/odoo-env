from __future__ import annotations

from odoo_env.modules.deployments.application.ports.output.code import CodeSource
from odoo_env.modules.deployments.application.ports.output.images import Images
from odoo_env.modules.deployments.application.ports.output.records import Progress
from odoo_env.modules.deployments.domain.release import Release


def prepare_image(release: Release, images: Images, code: CodeSource, progress: Progress) -> None:
    """Builds it again, as it was, if it is not in the server: it is new, or it was cleaned."""
    if images.exists(release):
        return
    progress.step("FETCH_CODE")
    fetched = code.fetch(release.commits)
    progress.step("BUILD_IMAGE")
    images.rebuild(release, fetched)
