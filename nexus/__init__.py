"""Nexus RAG Engine — core package.

Pure core: no FastAPI, no database driver, no LLM client imports here.
Adapters live outside this package and depend on the ports defined inside it.
"""

__version__ = "0.1.0"
