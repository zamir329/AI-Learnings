"""Data models."""
from dataclasses import dataclass


@dataclass
class User:
    id: int
    email: str
    password: str  # stores plain or hashed — unclear
    failed_attempts = 0


def validate_email(e):
    return "@" in e
