#!/usr/bin/env python3
"""
Shared tool decorator for marking functions as tools
"""


def tool(func):
    """
    Decorator to mark functions as tools that should be registered.
    
    Usage:
        @tool
        def my_function():
            pass
    """
    func._is_tool = True
    return func
