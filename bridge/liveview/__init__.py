"""Live view receiver facade.

Importing this package does not open a socket. Listening starts in Receiver.start.
"""
from .session import Receiver

__all__ = ['Receiver']
