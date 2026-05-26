"""
Mini C to Python translator.

Not a full C compiler -- only a small, teachable subset. See MINI_C.md.
"""

from c2py.pipeline import compile_source

__all__ = ["compile_source"]
