"""Local, versioned inference from frozen BandGapAtlas scientific artifacts."""

__version__ = '1.0.0'
__all__ = ['Engine', '__version__']


def __getattr__(name):
    if name == 'Engine':
        from .engine import Engine
        return Engine
    raise AttributeError(name)
