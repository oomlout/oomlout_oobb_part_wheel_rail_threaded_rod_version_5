"""Expose the app factory without starting Flask during CAD helper imports."""


def create_app(*args, **kwargs):
    from webserver.app import create_app as factory
    return factory(*args, **kwargs)

__all__ = ["create_app"]
