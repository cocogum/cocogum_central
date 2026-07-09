#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path


def main():
    """Run administrative tasks with packages dir prepended to sys.path."""
    base_dir = Path(__file__).resolve().parent
    packages_dir = base_dir / 'packages'
    if packages_dir.exists():
        # Add the generic packages directory (in case of flat apps placed directly inside)
        if str(packages_dir) not in sys.path:
            sys.path.insert(0, str(packages_dir))
        # Support "src layout" style subprojects: each immediate child that contains a
        # package folder with the same name (e.g. packages/cocogum_geo/cocogum_geo/__init__.py)
        # should have its project root added to sys.path so that `import cocogum_geo` works.
        for child in packages_dir.iterdir():
            if child.is_dir():
                candidate = child / child.name / '__init__.py'
                if candidate.exists():
                    child_path = str(child)
                    if child_path not in sys.path:
                        sys.path.insert(0, child_path)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'central.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
