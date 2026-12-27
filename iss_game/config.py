"""Deployment settings, read from environment variables. Game rules live in data/rules.py."""
from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_PORT = 8080


@dataclass(frozen=True)
class Settings:
    cloud: bool = False          # Railway (and most hosts) set PORT
    port: int = DEFAULT_PORT
    host_key: str = ""           # instructor password; empty = make a random one
    class_code: str = ""         # when set, students must type it to join
    public_domain: str = ""
    debug: bool = False          # play a whole team alone; set by --debug, never from the environment

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        return cls(cloud=bool(env.get("PORT")),
                   port=int(env.get("PORT") or DEFAULT_PORT),
                   host_key=env.get("HOST_KEY", "").strip(),
                   class_code=env.get("CLASS_CODE", "").strip(),
                   public_domain=env.get("RAILWAY_PUBLIC_DOMAIN", "").strip())
