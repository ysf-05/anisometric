"""Optional project routes around the unchanged reviewed scientific application."""

from pathlib import Path

from bandgap_engine.schemas import RequestError
from local_scientific_api.discovery_review import ReviewedApplication

from .store import Store

ROUTES = {'/projects/v1/'+name for name in ['list', 'get', 'create', 'save', 'rename', 'archive', 'restore', 'export', 'import', 'recovery', 'csv', 'summary']}


class ProjectApplication(ReviewedApplication):
    def __init__(self, service=None, project_path=None):
        super().__init__(service)
        self.projects = None
        self.project_failure = False
        if project_path is not None:
            try:
                root = Path(__file__).resolve().parents[2]
                if Path(project_path).resolve().is_relative_to(root):
                    raise RequestError('project_storage', 'Production projects must stay outside the repository/static workspace.')
                self.projects = Store(project_path)
            except (OSError, ValueError, RequestError):
                self.project_failure = True

    def dispatch(self, method, path, body=None):
        if path in ROUTES:
            if self.projects is None:
                raise RequestError('project_storage', 'Local project storage is unavailable; keep this draft and export a recovery backup before restarting.')
            if method != 'POST':
                raise RequestError('not_found', 'Use bounded project POST operations.')
            route = path.rsplit('/', 1)[1]
            try:
                value = self.projects.dispatch(route, body)
            except RequestError:
                raise
            except Exception:
                raise RequestError('project_storage', 'Local project operation failed. Your current draft and last committed project are retained.') from None
            if route == 'csv':
                import csv
                import io
                rows = list(csv.reader(io.StringIO(value)))
                output = io.StringIO(newline='')
                writer = csv.writer(output, lineterminator='\n')
                writer.writerow([*rows[0], 'snapshot_status'])
                writer.writerows([*row, 'historical_snapshot_not_reverified'] for row in rows[1:])
                value = output.getvalue()
            return value, 'text/csv' if route == 'csv' else 'text/markdown' if route == 'summary' else 'application/json'
        value, media = super().dispatch(method, path, body)
        if self.projects and media == 'application/json':
            try:
                self.projects.capture(value)
            except Exception:
                # Research predictions remain usable if storage fails. Save will
                # report the missing receipt rather than inventing verification.
                self.project_failure = True
        return value, media
